import { describe, expect, it } from 'vitest';
import {
  analyze,
  backtest,
  everWon,
  generate,
  monteCarlo,
  outcomeValues,
  rankTicket,
  SplitMix64,
  sampleK,
  tierOdds,
} from '../src/engine';
import { ARCHETYPES, fixtureDataset, loadFixture } from './helpers';

const TOL = 1e-9;

describe.each(ARCHETYPES)('Python golden master parity: %s', (name) => {
  const f = loadFixture(name);
  const ds = fixtureDataset(f);
  const g = f.golden;

  it('SplitMix64 stream and sampler match Python', () => {
    const r = new SplitMix64(g.splitmix.seed);
    const hex = g.splitmix.hex.map(() => r.nextBig().toString(16).padStart(16, '0'));
    expect(hex).toEqual(g.splitmix.hex);
    const r2 = new SplitMix64(g.splitmix.seed);
    g.splitmix.floats.forEach((x: number) => expect(Math.abs(r2.float() - x)).toBeLessThanOrEqual(TOL));
    const mn = f.rules.mainPool.min;
    const items = Array.from({ length: 20 }, (_, i) => mn + i);
    expect(sampleK(new SplitMix64(7), items, 5)).toEqual(g.splitmix.sample);
  });

  it('ANALYZE: chi-square, delay Z, bands, cycles, era and weekday counts', () => {
    const a = analyze(ds, { eraScope: 'active', outcome: 0 });
    const ga = g.analyze;
    expect(a.observations).toBe(ga.observations);
    a.pools.forEach((p, i) => {
      const gp = ga.pools[i];
      expect(p.size).toBe(gp.size);
      expect(p.freq).toEqual(gp.freq);
      expect(Math.abs(p.chi2 - gp.chi2)).toBeLessThanOrEqual(TOL * Math.max(1, gp.chi2));
      expect(Math.abs(p.pValue - gp.pValue)).toBeLessThanOrEqual(TOL);
      p.delayZ.forEach((z, j) => expect(Math.abs(z - gp.delayZ[j])).toBeLessThanOrEqual(TOL));
    });
    for (const k of ['sum', 'odd', 'span', 'ac', 'consecutive', 'repeats'] as const) {
      expect(Math.abs(a.bands[k].p10 - ga.bands[k].p10)).toBeLessThanOrEqual(TOL);
      expect(Math.abs(a.bands[k].p90 - ga.bands[k].p90)).toBeLessThanOrEqual(TOL);
      expect(Math.abs(a.bands[k].mean - ga.bands[k].mean)).toBeLessThanOrEqual(TOL);
      expect(Math.abs(a.bands[k].sd - ga.bands[k].sd)).toBeLessThanOrEqual(TOL);
    }
    expect(a.cycle.completed).toBe(ga.cycle.completed);
    expect(a.cycle.current.length).toBe(ga.cycle.currentLength);
    expect(a.cycle.current.seen).toBe(ga.cycle.currentSeen);
    expect(a.cycle.current.remaining).toEqual(ga.cycle.remaining);
    a.cycle.bucketFreshShare.forEach((b, i) => expect(Math.abs(b - ga.cycle.bucketFreshShare[i])).toBeLessThanOrEqual(TOL));
    expect(a.eraCounts.map((e) => e.draws)).toEqual(ga.eraCounts);
    expect(a.weekdayCounts).toEqual(ga.weekdayCounts);
  });

  it('RANK matches Python within 1e-9', () => {
    const a = analyze(ds, { cooccurrence: false });
    const last = Array.from(outcomeValues(ds, ds.n - 1, 0, 0));
    const r = rankTicket(a, { pools: [g.rank.ticket] }, last, f.rules.mainPool.drawCount, f.rules.mainPool.min);
    expect(r.applicable).toBe(true);
    expect(Math.abs(r.score! - g.rank.score)).toBeLessThanOrEqual(TOL);
    for (const k of ['cycle', 'repetition', 'delay', 'structure'] as const)
      expect(Math.abs(r.pillars![k] - g.rank.pillars[k])).toBeLessThanOrEqual(TOL);
  });

  it('exact hypergeometric odds match Python integers', () => {
    for (const [picks, rows] of Object.entries(g.odds) as [string, { key: string; ways: string; total: string }[]][]) {
      const t = tierOdds(f.rules, Number(picks));
      const map = new Map(t.map((x) => [x.key, x]));
      expect(map.size).toBe(rows.length);
      for (const row of rows) {
        const x = map.get(row.key)!;
        expect(x.ways).toBe(row.ways);
        expect(x.total).toBe(row.total);
      }
    }
  });

  it('EVER_WON matches Python (per-draw era lookup)', () => {
    [g.ticketPools, g.seqPools].forEach((pools: number[][], i: number) => {
      const r = everWon(ds, { ticket: { pools } });
      expect(r.combined).toEqual(g.everWon[i].combined);
      expect(r.eligibleDraws).toBe(g.everWon[i].eligible);
      expect(r.skippedByEra).toBe(g.everWon[i].skippedByEra);
    });
  });

  it('deterministic BACKTEST matches Python', async () => {
    for (const gb of g.backtest) {
      const r = await backtest(ds, { strategy: gb.strategy, eraScope: 'all' });
      expect(r.tested).toBe(gb.tested);
      expect(r.hitHistogram).toEqual(gb.hitHistogram);
      expect(Math.abs(r.meanHits - gb.meanHits)).toBeLessThanOrEqual(TOL);
    }
  });

  it('GENERATE (SplitMix64) reproduces Python tickets', async () => {
    const gg = g.generate;
    const r = await generate(ds, {
      pickCount: f.rules.mainPool.minPick,
      fixed: gg.fixed,
      excluded: gg.excluded,
      count: gg.count,
      seed: gg.seed,
    });
    expect(r.tickets.map((t) => t.pools)).toEqual(gg.tickets);
    for (const t of r.tickets) {
      expect(t.pools[0]).toContain(gg.fixed[0]);
      expect(t.pools[0]).not.toContain(gg.excluded[0]);
    }
  });

  it('MONTE_CARLO (fixed ticket) reproduces Python histogram', async () => {
    const r = await monteCarlo(ds, { trials: g.monteCarlo.trials, seed: 99, ticket: { pools: g.ticketPools } });
    expect(r.histogram).toEqual(g.monteCarlo.histogram);
    expect(Math.abs(r.meanHits - g.monteCarlo.meanHits)).toBeLessThanOrEqual(TOL);
  });
});
