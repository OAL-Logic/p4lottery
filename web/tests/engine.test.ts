import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';
import {
  analyze,
  buildDataset,
  buildWheel,
  everWon,
  chi2Sf,
  choose,
  digitRoot,
  generate,
  lnGamma,
  monteCarlo,
  oddsTable,
  simulateGuarantee,
  outcomeValues,
  SplitMix64,
  structureMetrics,
  tierOdds,
  trimAnalysis,
  verifyCovering,
} from '../src/engine';
import { packDraws, type CoveringDesignV1 } from '../src/contracts';
import { ARCHETYPES, fixtureDataset, loadFixture, publicJson } from './helpers';

const webDir = join(dirname(fileURLToPath(import.meta.url)), '..');

describe('math primitives', () => {
  it('chi-square survival function matches reference values', () => {
    expect(chi2Sf(10, 5)).toBeCloseTo(0.0752352461, 9);
    expect(chi2Sf(3.84145882069, 1)).toBeCloseTo(0.05, 9);
    expect(chi2Sf(0, 4)).toBe(1);
  });
  it('lnGamma(10) = ln(9!)', () => {
    expect(lnGamma(10)).toBeCloseTo(Math.log(362880), 12);
  });
  it('BigInt combinations avoid Number.MAX_SAFE_INTEGER overflow', () => {
    expect(choose(60, 6)).toBe(50063860n);
    expect(choose(100, 50)).toBe(100891344545564193334812497256n);
    expect(choose(5, 6)).toBe(0n);
  });
  it('32-bit limb SplitMix64 equals the BigInt reference for 10k outputs', () => {
    const MASK = (1n << 64n) - 1n;
    let s = 123456789n;
    const r = new SplitMix64(123456789);
    for (let i = 0; i < 10000; i++) {
      s = (s + 0x9e3779b97f4a7c15n) & MASK;
      let z = s;
      z = ((z ^ (z >> 30n)) * 0xbf58476d1ce4e5b9n) & MASK;
      z = ((z ^ (z >> 27n)) * 0x94d049bb133111ebn) & MASK;
      z ^= z >> 31n;
      expect(r.nextBig()).toBe(z);
    }
  });
});

describe('odds (exact)', () => {
  it('Mega-Sena jackpot is 1 in 50,063,860', () => {
    const rules = publicJson<any>('rules/br-mega-sena.json');
    const t = tierOdds(rules, 6);
    expect(t[0]!.oneIn).toBe('50063860');
    expect(t.find((x) => x.main === 4)!.oneIn).toBe('2332');
  });
  it('Powerball jackpot is 1 in 292,201,338 and multi-pick table scales', () => {
    const rules = publicJson<any>('rules/us-powerball.json');
    expect(tierOdds(rules, 5)[0]!.oneIn).toBe('292201338');
  });
  it('Lotofacil multi-pick: 16 numbers cost 16x and raise the jackpot odds 16-fold', () => {
    const rules = publicJson<any>('rules/br-lotofacil.json');
    const rows = oddsTable(rules);
    expect(rows[0]!.jackpot.oneIn).toBe('3268760');
    expect(rows[1]!.bets).toBe('16');
    expect(rows[1]!.cost).toBeCloseTo(16 * 3.5, 9);
  });
  it('Lotomania includes the zero-match tier', () => {
    const rules = publicJson<any>('rules/br-lotomania.json');
    const t = tierOdds(rules, 50);
    expect(t.some((x) => x.main === 0)).toBe(true);
    expect(rules.supportsZeroMatchPrize).toBe(true);
  });
  it('Dia de Sorte includes the month-of-luck categorical factor', () => {
    const rules = publicJson<any>('rules/br-dia-de-sorte.json');
    const t = tierOdds(rules, 7);
    expect(t[0]!.cat).toBe(1);
    expect(t[0]!.total).toBe((choose(31, 7) * 12n).toString());
  });
});

describe.each(ARCHETYPES)('4-archetype smoke: %s', (name) => {
  const f = loadFixture(name);
  const ds = fixtureDataset(f);
  it('analysis runs without pool-size or index errors and trims raw series', () => {
    const a = analyze(ds);
    expect(a.observations).toBeGreaterThan(0);
    expect(a.pools[0]!.freq.length).toBe(a.pools[0]!.size);
    expect(a.pools[0]!.freq.every((x) => x >= 0)).toBe(true);
    expect(Number.isFinite(a.pools[0]!.pValue)).toBe(true);
    expect(a.series).toBeDefined();
    expect('series' in trimAnalysis(a)).toBe(false);
  });
  it('generation respects fixed/excluded anchors and filters', async () => {
    const a = analyze(ds);
    const mn = f.rules.mainPool.min;
    const r = await generate(ds, {
      pickCount: f.rules.mainPool.drawCount,
      fixed: [mn],
      excluded: [mn + 1],
      count: 10,
      seed: 5,
      filters: { sum: [Math.floor(a.bands.sum.p10), Math.ceil(a.bands.sum.p90)] },
    });
    expect(r.tickets.length).toBeGreaterThan(0);
    for (const t of r.tickets) {
      const s = t.pools[0]!.reduce((x, y) => x + y, 0);
      expect(s).toBeGreaterThanOrEqual(Math.floor(a.bands.sum.p10));
      expect(s).toBeLessThanOrEqual(Math.ceil(a.bands.sum.p90));
      expect(t.pools[0]).toContain(mn);
      expect(t.pools[0]).not.toContain(mn + 1);
    }
  });
  it('impossible filters report an empty, exhausted result instead of looping', async () => {
    const r = await generate(ds, { pickCount: f.rules.mainPool.minPick, fixed: [], excluded: [], count: 3, seed: 1, filters: { sum: [-5, -1] }, maxAttempts: 3000 });
    expect(r.tickets.length).toBe(0);
    expect(r.exhausted).toBe(true);
    expect(r.survivalRate).toBe(0);
  });
  it('100k Monte Carlo keeps O(1) memory state and honors cancellation within 100 ms of a yield', async () => {
    let stop = false;
    let yields = 0;
    let t0 = 0;
    let clock = 0;
    const res = await monteCarlo(
      ds,
      { trials: 100000, seed: 3 },
      {
        now: () => (clock += 50),
        shouldStop: () => stop,
        onYield: () => {
          yields++;
          if (yields === 2) {
            stop = true;
            t0 = performance.now();
          }
        },
      },
    );
    expect(res.completed).toBe(false);
    expect(performance.now() - t0).toBeLessThan(100);
    expect(res.convergence.length).toBeLessThanOrEqual(201);
    const full = await monteCarlo(ds, { trials: 100000, seed: 3 });
    expect(full.completed).toBe(true);
    expect(full.trials).toBe(100000);
    expect(Object.keys(full.histogram).length).toBeLessThan(200);
    expect(Math.abs(full.meanHits - full.expectedMeanHits)).toBeLessThan(0.05);
  });
});

describe('covering wheels', () => {
  const index = publicJson<{ designs: { v: number; k: number; t: number; m: number }[] }>('covering/index.json').designs;
  const files = new Map<number, CoveringDesignV1[]>();
  const load = (k: number) => {
    if (!files.has(k)) files.set(k, publicJson<{ designs: CoveringDesignV1[] }>(`covering/k${k}.json`).designs);
    return files.get(k)!;
  };

  it('every shipped design verifies exhaustively', () => {
    let n = 0;
    for (const e of index) {
      const d = load(e.k).find((x) => x.v === e.v && x.t === e.t && x.m === e.m)!;
      const r = verifyCovering(d, 1_000_000);
      expect(r.ok, `C(${d.v},${d.k},${d.t},${d.m})`).toBe(true);
      expect(r.exhaustive).toBe(true);
      n++;
    }
    expect(n).toBe(index.length);
  });

  it('index.json hashes version every table by content (sha256 prefix)', () => {
    const { hashes } = publicJson<{ hashes: Record<string, string> }>('covering/index.json');
    const ks = [...new Set(index.map((e) => e.k))];
    for (const k of ks) expect(hashes[String(k)], `k${k}`).toMatch(/^[a-f0-9]{16}$/);
    for (const [k, h] of Object.entries(hashes)) {
      const text = readFileSync(join(webDir, 'public/data/covering', `k${k}.json`));
      expect(createHash('sha256').update(text).digest('hex').slice(0, 16), `k${k}`).toBe(h);
    }
  });

  it('verifier rejects a broken design (no unverified closures)', () => {
    const d = load(6).find((x) => x.v === 12 && x.t === 5 && x.m === 6)!;
    expect(verifyCovering({ ...d, blocks: d.blocks.slice(1) }).ok).toBe(false);
  });

  it('t-if-m guarantee holds in every simulated trial and savings are reported', () => {
    const d = load(6).find((x) => x.v === 12 && x.t === 4 && x.m === 6)!;
    const pool = [3, 5, 8, 11, 17, 21, 24, 30, 36, 41, 48, 55];
    const w = buildWheel({ design: d, pool, ticketCost: 6 });
    if ('code' in w) throw new Error('unexpected');
    expect(w.guaranteeHolds).toBe(true);
    expect(w.fullWheelBlocks).toBe('924');
    expect(w.blocks).toBe(d.blocks.length);
    expect(w.savingsPct).toBeGreaterThan(95);
    const sim = simulateGuarantee({ tickets: w.tickets.map((t) => t.pools[0]!), pool, m: 6, t: 4, trials: 5000, seed: 11 });
    expect(sim.failures).toBe(0);
  });

  it('key-number wheel guarantees t + keys when keys are drawn', () => {
    const d = load(5).find((x) => x.v === 9 && x.t === 3 && x.m === 5)!;
    const keys = [7];
    const pool = [1, 2, 3, 4, 5, 6, 8, 9, 10];
    const w = buildWheel({ design: d, pool, keyNumbers: keys, ticketCost: 1 });
    if ('code' in w) throw new Error('unexpected');
    expect(w.tickets.every((t) => t.pools[0]!.includes(7))).toBe(true);
    const sim = simulateGuarantee({ tickets: w.tickets.map((t) => t.pools[0]!), pool, keyNumbers: keys, m: 5, t: 3, trials: 3000, seed: 2 });
    expect(sim.failures).toBe(0);
  });

  it('budget reduction drops the guarantee flag and reports coverage', () => {
    const d = load(6).find((x) => x.v === 12 && x.t === 5 && x.m === 6)!;
    const pool = Array.from({ length: 12 }, (_, i) => i + 1);
    const w = buildWheel({ design: d, pool, ticketCost: 6, budget: 6 * 10 });
    if ('code' in w) throw new Error('unexpected');
    expect(w.blocks).toBe(10);
    expect(w.guaranteeHolds).toBe(false);
    expect(w.coverageFraction).toBeGreaterThan(0);
    expect(w.coverageFraction).toBeLessThan(1);
  });

  it('secondary attachment strategies', () => {
    const d = load(5).find((x) => x.v === 8 && x.t === 3 && x.m === 5)!;
    const pool = Array.from({ length: 8 }, (_, i) => i + 1);
    const options = [{ bonus: [[1]] }, { bonus: [[2]] }, { bonus: [[3]] }];
    const mk = (strategy: 'fixed' | 'round-robin' | 'cartesian') => {
      const w = buildWheel({ design: d, pool, ticketCost: 2, attach: { strategy, options } });
      if ('code' in w) throw new Error('unexpected');
      return w;
    };
    expect(mk('fixed').tickets.every((t) => t.pools[1]![0] === 1)).toBe(true);
    expect(new Set(mk('round-robin').tickets.map((t) => t.pools[1]![0])).size).toBe(Math.min(3, d.blocks.length));
    expect(mk('cartesian').tickets.length).toBe(d.blocks.length * 3);
  });

  it('absent tuples are not in the table (UI disables them)', () => {
    expect(index.find((e) => e.v === 40 && e.k === 6 && e.t === 4 && e.m === 6)).toBeUndefined();
  });
});

import { canMirror, mirrorTicket } from '../src/contracts';

describe('capability hooks and extra filters', () => {
  it('mirror ticket exists only when the pick count is half of the pool (Lotomania)', () => {
    const lm = publicJson<any>('rules/br-lotomania.json');
    expect(canMirror(lm)).toBe(true);
    for (const slug of ['br-mega-sena', 'br-lotofacil', 'us-powerball', 'br-dupla-sena']) expect(canMirror(publicJson<any>(`rules/${slug}.json`))).toBe(false);
    const t = { pools: [Array.from({ length: 50 }, (_, i) => i * 2)] };
    const m = mirrorTicket(lm, t);
    expect(m.pools[0]!.length).toBe(50);
    expect(new Set([...t.pools[0]!, ...m.pools[0]!]).size).toBe(100);
  });
  it('digit-sum band feeds the generator filter', async () => {
    const f = loadFixture('br-mega-sena');
    const ds = fixtureDataset(f);
    const a = analyze(ds);
    expect(a.bands.digit.p90).toBeGreaterThan(a.bands.digit.p10);
    const r = await generate(ds, { pickCount: 6, fixed: [], excluded: [], count: 5, seed: 9, filters: { digit: [Math.floor(a.bands.digit.p10), Math.ceil(a.bands.digit.p90)] } });
    expect(r.tickets.length).toBe(5);
  });
  it('digital root of the ticket sum follows 1 + (n - 1) % 9', () => {
    expect([0, 9, 10, 60].map(digitRoot)).toEqual([0, 9, 1, 6]);
    expect(digitRoot(183)).toBe(3);
    expect(digitRoot(-5)).toBe(4);
    expect(digitRoot(10.7)).toBe(1);
  });
  it('root band and histogram cover Mega-Sena 6/60, Lotofacil 15/25 and Powerball 5/69+1/26', () => {
    for (const name of ['br-mega-sena', 'br-lotofacil', 'us-powerball'] as const) {
      const f = loadFixture(name);
      const ds = fixtureDataset(f);
      const a = analyze(ds, { cooccurrence: false });
      expect(a.hist.root.bins.length).toBe(10);
      expect(a.hist.root.bins.reduce((x, y) => x + y, 0)).toBe(a.observations);
      expect(a.bands.root.min).toBeGreaterThanOrEqual(1);
      expect(a.bands.root.max).toBeLessThanOrEqual(9);
      // only checks that the digit-sum band is non-degenerate; golden parity of `digit` lives in parity-core
      expect(a.bands.digit.p90).toBeGreaterThan(a.bands.digit.p10);
      const last = Array.from(outcomeValues(ds, ds.n - 1, 0, 0)).sort((x, y) => x - y);
      expect(structureMetrics(last).root).toBe(digitRoot(last.reduce((x, y) => x + y, 0)));
    }
  });
  it('rolling window larger than the data clamps to all observations', () => {
    const ds = fixtureDataset(loadFixture('br-lotofacil'));
    const all = analyze(ds, { window: 'all', cooccurrence: false });
    expect(analyze(ds, { window: all.observations + 500, cooccurrence: false }).windowFreq).toEqual(all.windowFreq);
    const w20 = analyze(ds, { window: 20, cooccurrence: false });
    expect(w20.windowFreq.reduce((x, y) => x + y, 0)).toBe(20 * 15);
  });
  it('dense games cap co-occurrence at pairs (Lotofacil 15/25, Lotomania 20/100)', () => {
    for (const name of ['br-lotofacil', 'br-lotomania'] as const) {
      const a = analyze(fixtureDataset(loadFixture(name)));
      expect(a.cooccurrence.depth).toBe(2);
      expect(a.cooccurrence.pairs.length).toBe(20);
      expect(a.cooccurrence.triples).toEqual([]);
      expect(a.cooccurrence.quads).toEqual([]);
    }
  });
  it('Dupla Sena combined analysis counts both outcomes of each contest', () => {
    const rules = publicJson<any>('rules/br-dupla-sena.json');
    const draws = Array.from({ length: 30 }, (_, i) => ({
      contestId: i + 1,
      date: `2024-01-${String((i % 28) + 1).padStart(2, '0')}`,
      draws: [
        { pools: [[1, 2, 3, 4, 5, 6 + (i % 40)]] },
        { pools: [[7, 8, 9, 10, 11, 12 + (i % 38)]] },
      ],
    }));
    const ds = buildDataset(rules, packDraws(rules, draws));
    expect(analyze(ds, { outcome: 0 }).observations).toBe(30);
    expect(analyze(ds, { outcome: 'combined' }).observations).toBe(60);
    const ew = everWon(ds, { ticket: { pools: [[1, 2, 3, 4, 5, 6]] } });
    expect(ew.byOutcome.length).toBe(2);
    expect(ew.drawsScanned).toBe(30);
    expect(Object.values(ew.combined).reduce((x, y) => x + y, 0)).toBe(60);
  });
  it('Dia de Sorte categorical month of luck is scored in EVER_WON', () => {
    const rules = publicJson<any>('rules/br-dia-de-sorte.json');
    const draws = [
      { contestId: 1, date: '2024-01-02', draws: [{ pools: [[1, 2, 3, 4, 5, 6, 7]], attributes: { month: 3 } }] },
      { contestId: 2, date: '2024-01-09', draws: [{ pools: [[1, 2, 3, 4, 5, 6, 7]], attributes: { month: 5 } }] },
    ];
    const ds = buildDataset(rules, packDraws(rules, draws));
    const r = everWon(ds, { ticket: { pools: [[1, 2, 3, 4, 5, 6, 7]], attributes: { month: 3 } } });
    expect(r.combined).toEqual({ '7+0+1': 1, '7+0+0': 1 });
  });
});
