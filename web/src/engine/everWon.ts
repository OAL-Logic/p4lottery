import type { Ticket } from '../contracts';
import { Bitset } from './bitset';
import { drain, type Steps } from './cooperative';
import { activePoolSize, outcomeValues, poolCapacity, poolDef, poolMaxAt, type Dataset } from './dataset';
import { tierOdds } from './odds';

export interface EverWonParams {
  ticket: Ticket;
  /** Only evaluate draws with contestId greater than this (paper-trading). */
  afterContestId?: number;
  maxNotable?: number;
}

export interface Notable {
  contestId: number;
  date: string;
  outcome: number;
  main: number;
  bonus: number;
  cat: number;
  key: string;
}

/** One scored outcome of one draw, listed under its tier key. `outcome` is the sub-draw index (0 for single-draw games). */
export interface DrawHit {
  contestId: number;
  date: string;
  outcome: number;
}

export interface EverWonResult {
  drawsScanned: number;
  eligibleDraws: number;
  skippedByEra: number;
  byOutcome: Record<string, number>[];
  combined: Record<string, number>;
  /** Every hit per tier key, chronological and uncapped: `hitsByTier[key].length === combined[key]`. */
  hitsByTier: Record<string, DrawHit[]>;
  expected: Record<string, number>;
  notable: Notable[];
}

function tierKey(main: number, bonus: number, cat: number, hasCat: boolean): string {
  return hasCat ? `${main}+${bonus}+${cat}` : `${main}+${bonus}`;
}

/**
 * Scan a ticket against every draw. Each draw is evaluated under its own matrix-era ruleset:
 * a ticket holding numbers outside that era's range could not have been played, so the draw is skipped.
 */
export function everWon(ds: Dataset, params: EverWonParams): EverWonResult {
  return drain(everWonSteps(ds, params));
}

/** Cooperative form of {@link everWon}: yields every 1024 draws so a host can service CANCEL. */
export function* everWonSteps(ds: Dataset, params: EverWonParams): Steps<EverWonResult> {
  const rules = ds.rules;
  const t = params.ticket;
  const hasCat = rules.categoricalPools.length > 0;
  const nPools = 1 + rules.bonusPools.length;
  const maxNotable = params.maxNotable ?? 25;
  const byOutcome: Record<string, number>[] = Array.from({ length: rules.drawsPerEvent }, () => ({}));
  const combined: Record<string, number> = {};
  const hitsByTier: Record<string, DrawHit[]> = {};
  const notable: Notable[] = [];
  let eligible = 0;
  let skipped = 0;
  let scanned = 0;

  // one mask per pool, indexed by `value - pool.min`; sized for the widest era so eligible tickets always fit
  const mins = Array.from({ length: nPools }, (_, p) => poolDef(rules, p).min);
  const ticketBits = mins.map((min, p) => Bitset.fromValues(t.pools[p] ?? [], min, poolCapacity(ds, p)));
  const drawBits = ticketBits.map((b) => new Bitset(b.size));
  for (let i = 0; i < ds.n; i++) {
    if ((i & 1023) === 1023) yield;
    if (params.afterContestId !== undefined && ds.contestIds[i]! <= params.afterContestId) continue;
    scanned++;
    const e = ds.eraIdx[i]!;
    let ok = true;
    for (let p = 0; p < nPools && ok; p++)
      for (const v of t.pools[p] ?? []) if (v > poolMaxAt(ds, e, p) || v < poolDef(rules, p).min) ok = false;
    if (!ok) {
      skipped++;
      continue;
    }
    eligible++;
    const contestId = ds.contestIds[i]!;
    const date = new Date(ds.days[i]! * 86400000).toISOString().slice(0, 10);
    for (let o = 0; o < rules.drawsPerEvent; o++) {
      let main = 0;
      let bonus = 0;
      for (let p = 0; p < nPools; p++) {
        const vals = outcomeValues(ds, i, o, p);
        const db = drawBits[p]!;
        db.clear();
        db.setValues(vals, mins[p]!);
        const h = ticketBits[p]!.andCount(db);
        if (p === 0) main = h;
        else bonus += h;
      }
      let cat = 0;
      if (hasCat) {
        const nCat = rules.categoricalPools.length;
        rules.categoricalPools.forEach((cp, ci) => {
          const drawn = ds.attrs[i * nCat * rules.drawsPerEvent + o * nCat + ci];
          if (Number(t.attributes?.[cp.id]) === drawn) cat++;
        });
      }
      const key = tierKey(main, bonus, cat, hasCat);
      byOutcome[o]![key] = (byOutcome[o]![key] ?? 0) + 1;
      combined[key] = (combined[key] ?? 0) + 1;
      (hitsByTier[key] ??= []).push({ contestId, date, outcome: o });
      notable.push({
        contestId,
        date,
        outcome: o,
        main,
        bonus,
        cat,
        key,
      });
    }
  }
  notable.sort((a, b) => b.main - a.main || b.bonus - a.bonus || b.cat - a.cat || b.contestId - a.contestId);
  // baseline expectation under the active ruleset
  const picks = t.pools[0]?.length ?? rules.mainPool.minPick;
  const bonusPicks = rules.bonusPools.map((_, i) => t.pools[i + 1]?.length ?? rules.bonusPools[i]!.minPick);
  const expected: Record<string, number> = {};
  void activePoolSize;
  for (const tier of tierOdds(rules, picks, bonusPicks)) expected[tier.key] = tier.p * eligible * rules.drawsPerEvent;
  return {
    drawsScanned: scanned,
    eligibleDraws: eligible,
    skippedByEra: skipped,
    byOutcome,
    combined,
    hitsByTier,
    expected,
    notable: notable.slice(0, maxNotable),
  };
}
