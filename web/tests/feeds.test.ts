import { describe, expect, it } from 'vitest';
import { classifyProbe, isStale, mergeDraws, sodaRow } from '../scripts/feeds-lib.mjs';

describe('feed probe and sync helpers (AD-6)', () => {
  it('classifies WAF blocks and healthy feeds', () => {
    expect(classifyProbe({ slug: 'a', url: 'u', status: 200, body: '[{"x":1}]' })).toMatchObject({ ok: true, wafBlocked: false });
    expect(classifyProbe({ slug: 'a', url: 'u', status: 403, body: 'Access Denied by Akamai' })).toMatchObject({ ok: false, wafBlocked: true });
    expect(classifyProbe({ slug: 'a', url: 'u', status: 200, body: '<html>captcha</html>' })).toMatchObject({ ok: false });
    expect(classifyProbe({ slug: 'a', url: 'u', status: 200, body: '[]' }).ok).toBe(false);
  });
  it('maps Powerball and Mega Millions rows', () => {
    expect(sodaRow('soda-powerball', { draw_date: '2026-11-30T00:00:00.000', winning_numbers: '01 04 32 51 68 23' })).toEqual({ date: '2026-11-30', pools: [[1, 4, 32, 51, 68], [23]] });
    expect(sodaRow('soda-megamillions', { draw_date: '2026-11-27T00:00:00.000', winning_numbers: '08 16 18 33 48', mega_ball: '19' })).toEqual({ date: '2026-11-27', pools: [[8, 16, 18, 33, 48], [19]] });
    expect(sodaRow('soda-powerball', { draw_date: '2026-11-30', winning_numbers: 'bad' })).toBeNull();
  });
  it('merge only appends strictly newer draws and never lowers contest ids', () => {
    const snap = { draws: [[1, '2020-01-01', [[[1, 2, 3, 4, 5], [1]]]], [2, '2020-01-04', [[[2, 3, 4, 5, 6], [2]]]]] as [number, string, number[][][]][] };
    const rows = [
      { draw_date: '2020-01-01T00:00:00.000', winning_numbers: '01 02 03 04 05 01' },
      { draw_date: '2020-01-04T00:00:00.000', winning_numbers: '02 03 04 05 06 02' },
      { draw_date: '2020-01-08T00:00:00.000', winning_numbers: '10 11 12 13 14 03' },
      { draw_date: '2020-01-11T00:00:00.000', winning_numbers: '20 21 22 23 24 04' },
    ];
    const r = mergeDraws(snap, 'soda-powerball', rows);
    expect(r.added).toBe(2);
    expect(r.snapshot.draws.map((d) => d[0])).toEqual([1, 2, 3, 4]);
    expect(mergeDraws(r.snapshot, 'soda-powerball', rows).added).toBe(0);
  });
  it('cadence-derived stale alert', () => {
    const now = Date.parse('2026-12-01T00:00:00Z');
    expect(isStale('2026-11-30', 3, now)).toBe(false);
    expect(isStale('2026-05-02', 3, now)).toBe(true);
  });
});
