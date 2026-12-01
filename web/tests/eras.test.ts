import { describe, expect, it } from 'vitest';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { analyze, backtest, buildDataset } from '../src/engine';
import { maxAcrossEras, packDraws } from '../src/contracts';
import { parseCsv } from '../src/storage/importers';

const rules = (slug: string) => JSON.parse(readFileSync(join(__dirname, '..', 'public', 'data', 'rules', `${slug}.json`), 'utf-8'));

/** 40 Mega Millions draws: first 20 in era-2013 (main up to 75), last 20 in era-2017 (main up to 70). */
function megaMillionsDraws() {
  return Array.from({ length: 40 }, (_, i) => {
    const old = i < 20;
    const base = old ? 71 : 1;
    return {
      contestId: i + 1,
      date: old ? `2014-01-${String(i + 1).padStart(2, '0')}` : `2018-01-${String(i - 19).padStart(2, '0')}`,
      draws: [{ pools: [[base, base + 1, base + 2, base + 3, old ? 75 : 10 + (i % 50)], [1 + (i % 15)]] }],
    };
  });
}

describe('matrix eras: pools that shrank or grew over time', () => {
  it('maxAcrossEras reports the widest historical pool', () => {
    const mm = rules('us-mega-millions');
    const pb = rules('us-powerball');
    expect(maxAcrossEras(mm, 0)).toBe(75);
    expect(maxAcrossEras(pb, 1)).toBe(42);
    expect(maxAcrossEras(pb, 0)).toBe(69);
  });
  it('backtest over all eras yields finite results with out-of-range legacy numbers', async () => {
    const r = rules('us-mega-millions');
    const ds = buildDataset(r, packDraws(r, megaMillionsDraws()));
    for (const strategy of ['hot', 'overdue'] as const) {
      const res = await backtest(ds, { strategy, eraScope: 'all' });
      expect(res.tested).toBeGreaterThan(0);
      expect(Number.isFinite(res.meanHits)).toBe(true);
      expect(Number.isFinite(res.zScore)).toBe(true);
      expect(res.hitHistogram.reduce((a, b) => a + b, 0)).toBe(res.tested);
    }
  });
  it("analyze with eraScope 'all' keeps numbers 71-75 from the older era", () => {
    const r = rules('us-mega-millions');
    const ds = buildDataset(r, packDraws(r, megaMillionsDraws()));
    const a = analyze(ds, { eraScope: 'all' });
    const main = a.pools[0]!;
    expect(main.size).toBe(75);
    expect(main.freq[74]).toBeGreaterThan(0);
    expect(main.freq.reduce((x, y) => x + y, 0)).toBe(40 * 5);
    expect(Number.isFinite(main.chi2)).toBe(true);
    expect(analyze(ds, { eraScope: 'active' }).pools[0]!.size).toBe(70);
  });
  it('CSV import accepts a pre-2015 Powerball bonus number above the current 26', () => {
    const r = rules('us-powerball');
    const ok = parseCsv('draw_date,n1,n2,n3,n4,n5,pb\n2010-03-03,1,2,3,4,5,40\n', r);
    expect(ok.errors).toEqual([]);
    expect(ok.records.length).toBe(1);
    const bad = parseCsv('draw_date,n1,n2,n3,n4,n5,pb\n2010-03-03,1,2,3,4,5,43\n', r);
    expect(bad.records.length).toBe(0);
    expect(bad.errors.length).toBeGreaterThan(0);
  });
});
