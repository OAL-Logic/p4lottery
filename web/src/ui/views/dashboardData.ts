import type { AnalysisResult } from '../../engine/analyze';

export type WeekdaySel = 'all' | number;

/**
 * Frequency series behind the frequency chart and the board heatmap.
 * A weekday uses `weekdayFreq[w]` with `weekdayCounts[w]` draws. `all` uses the rolling window series `windowFreq`.
 * The draw count of `all` comes from that series, so it stays consistent with `freq` while a new ANALYZE loads.
 * `draws === 0` means an empty state: callers must not divide by it.
 */
export function frequencySource(a: AnalysisResult, weekday: WeekdaySel): { freq: number[]; draws: number; expected: number } {
  const main = a.pools[0]!;
  const freq = weekday === 'all' ? a.windowFreq : (a.weekdayFreq[weekday] ?? []);
  const draws = weekday === 'all' ? Math.round(a.windowFreq.reduce((s, x) => s + x, 0) / Math.max(1, main.drawCount)) : (a.weekdayCounts[weekday] ?? 0);
  return { freq, draws, expected: (draws * main.drawCount) / Math.max(1, main.size) };
}
