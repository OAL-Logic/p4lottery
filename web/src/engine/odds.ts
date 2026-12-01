import type { DrawRulesV1 } from '../contracts';
import { bigGcd, bigRatio, choose, log10Big } from './math';

export interface TierOdds {
  key: string;
  main: number;
  bonus: number;
  cat?: number;
  /** Exact counts as decimal strings (BigInt-safe across `postMessage`/JSON). */
  ways: string;
  total: string;
  /** Rounded integer N of "1 in N". */
  oneIn: string;
  /** Reduced exact fraction total/ways. */
  oneInExact: string;
  p: number;
  log10P: number;
}

export interface OddsRow {
  picks: number;
  bets: string;
  cost: number;
  jackpot: TierOdds;
  tiers: TierOdds[];
}

/** Active pool size for a main/bonus pool taken from the latest matrix era. */
export function poolSizes(rules: DrawRulesV1): { main: number; bonus: number[] } {
  const era = rules.matrixEras[rules.matrixEras.length - 1];
  const main = (era?.mainMax ?? rules.mainPool.max) - rules.mainPool.min + 1;
  const bonus = rules.bonusPools.map((b, i) => (i === 0 && era?.bonusMax ? era.bonusMax : b.max) - b.min + 1);
  return { main, bonus };
}

function hyperWays(N: number, d: number, n: number): Map<number, bigint> {
  const m = new Map<number, bigint>();
  for (let j = 0; j <= d; j++) {
    const w = choose(n, j) * choose(N - n, d - j);
    if (w > 0n) m.set(j, w);
  }
  return m;
}

/** Exact tier distribution for a ticket with `picks` main numbers and the minimum bonus picks. */
export function tierOdds(rules: DrawRulesV1, picks: number, bonusPicks?: number[]): TierOdds[] {
  const sizes = poolSizes(rules);
  const dMain = rules.mainPool.drawCount;
  const mainWays = hyperWays(sizes.main, dMain, picks);
  const mainTotal = choose(sizes.main, dMain);

  // convolve bonus pools: Map<totalBonusHits, ways>
  let bonusWays = new Map<number, bigint>([[0, 1n]]);
  let bonusTotal = 1n;
  rules.bonusPools.forEach((bp, i) => {
    const n = bonusPicks?.[i] ?? bp.minPick;
    const w = hyperWays(sizes.bonus[i]!, bp.drawCount, n);
    bonusTotal *= choose(sizes.bonus[i]!, bp.drawCount);
    const next = new Map<number, bigint>();
    for (const [a, wa] of bonusWays) for (const [b, wb] of w) next.set(a + b, (next.get(a + b) ?? 0n) + wa * wb);
    bonusWays = next;
  });

  // categorical: one value per pool, match probability 1/|values|
  const cats = rules.categoricalPools;
  let catStates: { hits: number; ways: bigint }[] = [{ hits: 0, ways: 1n }];
  let catTotal = 1n;
  for (const c of cats) {
    const m = BigInt(c.values.length);
    catTotal *= m;
    const next: { hits: number; ways: bigint }[] = [];
    const agg = new Map<number, bigint>();
    for (const s of catStates) {
      agg.set(s.hits + 1, (agg.get(s.hits + 1) ?? 0n) + s.ways);
      agg.set(s.hits, (agg.get(s.hits) ?? 0n) + s.ways * (m - 1n));
    }
    for (const [hits, ways] of agg) next.push({ hits, ways });
    catStates = next;
  }

  const total = mainTotal * bonusTotal * catTotal;
  const out: TierOdds[] = [];
  for (const [j, wj] of mainWays)
    for (const [b, wb] of bonusWays)
      for (const cs of catStates) {
        const ways = wj * wb * cs.ways;
        const g = bigGcd(total, ways);
        const key = cats.length ? `${j}+${b}+${cs.hits}` : `${j}+${b}`;
        out.push({
          key,
          main: j,
          bonus: b,
          cat: cats.length ? cs.hits : undefined,
          ways: ways.toString(),
          total: total.toString(),
          oneIn: ((total + ways / 2n) / ways).toString(),
          oneInExact: `${(total / g).toString()}/${(ways / g).toString()}`,
          p: bigRatio(ways, total),
          log10P: log10Big(ways) - log10Big(total),
        });
      }
  out.sort((a, b) => b.main - a.main || b.bonus - a.bonus || (b.cat ?? 0) - (a.cat ?? 0));
  return out;
}

export function jackpotOf(tiers: TierOdds[]): TierOdds {
  return tiers[0]!;
}

/** Multi-pick odds and cost table from `minPick` to `maxPick`. */
export function oddsTable(rules: DrawRulesV1): OddsRow[] {
  const rows: OddsRow[] = [];
  const base = rules.mainPool.minPick;
  for (let n = rules.mainPool.minPick; n <= rules.mainPool.maxPick; n++) {
    const bets = choose(n, base);
    const tiers = tierOdds(rules, n);
    rows.push({
      picks: n,
      bets: bets.toString(),
      cost: Number(bets) * rules.ticketCost,
      jackpot: jackpotOf(tiers),
      tiers,
    });
  }
  return rows;
}
