import { renderToString } from 'react-dom/server';
import { I18nextProvider } from 'react-i18next';
import { describe, expect, it, vi } from 'vitest';
import { analyze, trimAnalysis, type AnalysisResult } from '../src/engine/analyze';
import { createI18n, makeFormatter } from '../src/i18n';
import { ARCHETYPES, fixtureDataset, loadFixture } from './helpers';

const ctx = vi.hoisted(() => ({ value: null as unknown }));
vi.mock('../src/ui/GameContext', () => ({ useGame: () => ctx.value }));

import Dashboard from '../src/ui/views/Dashboard';
import type { WeekdaySel } from '../src/ui/views/dashboardData';

function render(
  name: (typeof ARCHETYPES)[number],
  over: Record<string, unknown> = {},
  initialWeekday?: WeekdaySel,
  mutate?: (a: AnalysisResult) => void,
  window: 'all' | number = 'all',
) {
  const f = loadFixture(name);
  const ds = fixtureDataset(f);
  const analysis = trimAnalysis(analyze(ds, { eraScope: 'active', window }));
  mutate?.(analysis);
  ctx.value = {
    status: 'ready',
    analysis,
    fmt: makeFormatter('en-US'),
    rules: f.rules,
    params: { eraScope: 'active', outcome: 0, window },
    setParams: () => undefined,
    setView: () => undefined,
    rpc: null,
    tickets: [],
    prizes: {},
    ...over,
  };
  return renderToString(
    <I18nextProvider i18n={createI18n('en-US')}>
      <Dashboard initialWeekday={initialWeekday} />
    </I18nextProvider>,
  );
}

const win = (html: string) => /<select[^>]*>(?:(?!<\/select>).)*<option value="20"/s.exec(html)?.[0] ?? '';
const svgByTitle = (html: string, title: string) =>
  new RegExp(`<svg[^>]*><title[^>]*>${title}</title>.*?</svg>`, 's').exec(html)?.[0] ?? '';

describe('Dashboard weekday states', () => {
  const name = 'br-mega-sena';
  const f = loadFixture(name);
  const a = analyze(fixtureDataset(f), { eraScope: 'active', window: 'all' });
  const busy = a.weekdayCounts.findIndex((c) => c > 0);
  const free = a.weekdayCounts.findIndex((c) => c === 0);

  it('shows neither empty state for All days and keeps the window select enabled', () => {
    const html = render(name);
    expect(html).not.toContain('freq-empty');
    expect(html).not.toContain('heat-empty');
    expect(html).not.toContain('dash-window-hint');
    expect(win(html)).not.toContain('disabled');
  });
  it('disables the window select with a hint and charts weekdayFreq for a weekday with draws', () => {
    const html = render(name, {}, busy);
    const fmt = makeFormatter('en-US');
    expect(win(html)).toContain('disabled');
    expect(html).toContain('id="dash-window-hint"');
    expect(html).toContain('Weekday split is active');
    expect(html).not.toContain('freq-empty');
    expect(html).not.toContain('heat-empty');
    // the reference line is the expected count for this weekday's draws
    const expected = (a.weekdayCounts[busy]! * f.rules.mainPool.drawCount) / a.pools[0]!.size;
    expect(html).toContain(`Draw count for each number across ${fmt.n(a.weekdayCounts[busy]!)} draws`);
    expect(html).toContain(fmt.n(expected, { maximumFractionDigits: 1 }));
    // verify plotted series actually uses weekdayFreq[busy], not full-scope main.freq
    const dayMax = Math.max(...a.weekdayFreq[busy]!);
    const allMax = Math.max(...a.pools[0]!.freq);
    expect(dayMax).not.toBe(allMax);
    const freqSvg = svgByTitle(html, 'Frequency per number');
    expect(freqSvg).toContain(`>${fmt.n(dayMax)}<`);
    expect(freqSvg).not.toContain(`>${fmt.n(allMax)}<`);
    const heatSvg = svgByTitle(html, 'Board heatmap');
    expect(heatSvg).toContain(`>${fmt.pct(dayMax / a.weekdayCounts[busy]!, 1)}<`);
  });
  it('charts windowFreq in frequency and heatmap when a rolling window is active', () => {
    const html = render(name, {}, 'all', undefined, 20);
    const fmt = makeFormatter('en-US');
    const a20 = analyze(fixtureDataset(f), { eraScope: 'active', window: 20 });
    const winMax = Math.max(...a20.windowFreq);
    const allMax = Math.max(...a.pools[0]!.freq);
    expect(winMax).not.toBe(allMax);
    const freqSvg = svgByTitle(html, 'Frequency per number');
    expect(freqSvg).toContain(`>${fmt.n(winMax)}<`);
    expect(freqSvg).not.toContain(`>${fmt.n(allMax)}<`);
    const heatSvg = svgByTitle(html, 'Board heatmap');
    expect(heatSvg).toContain(`>${fmt.pct(winMax / Math.min(20, a20.observations), 1)}<`);
  });
  it('shows the weekday empty states without NaN when the weekday has no draws', () => {
    expect(free).toBeGreaterThanOrEqual(0);
    const html = render(name, {}, free);
    expect(html).toContain('data-testid="freq-empty"');
    expect(html).toContain('data-testid="heat-empty"');
    expect(html).toContain('No draws on this weekday');
    expect(html).not.toContain('NaN');
  });
  it('uses the no-draws text for All days when the series is empty', () => {
    const html = render(name, {}, 'all', (x) => {
      x.windowFreq = x.windowFreq.map(() => 0);
    });
    expect(html).toContain('data-testid="freq-empty"');
    expect(html).toContain('No draws are bundled');
    expect(html).not.toContain('No draws on this weekday');
  });
});

describe('Dashboard SVG charts', () => {
  for (const name of ARCHETYPES) {
    it(`renders frequency, heatmap, histograms and matrix on ${name}`, () => {
      const f = loadFixture(name);
      const a = analyze(fixtureDataset(f), { eraScope: 'active', window: 'all' });
      const fmt = makeFormatter('en-US');
      const html = render(name);
      const svgs = (html.match(/<svg/g) ?? []).length;
      expect(svgs).toBeGreaterThanOrEqual(12);
      expect((html.match(/role="img"/g) ?? []).length).toBe(svgs);
      expect(html).toContain('Frequency per number');
      expect(html).toContain('Digit root of sum');
      expect(html).toContain('Pair co-occurrence matrix');
      expect(html).toContain('data-testid="heat-legend"');
      expect(html).toContain('All days');
      // cycle-stage chart formats raw 0..1 shares as percentages
      const cycleSvg = svgByTitle(html, 'Fresh-number share per cycle fifth');
      expect(cycleSvg).toContain(`>${fmt.pct(Math.max(...a.cycle.bucketFreshShare), 1)}<`);
      expect(html).not.toContain('NaN');
      expect(html).not.toContain('undefined');
    });
  }
  it('hides the co-occurrence matrix card when pairMatrix is empty or observations is 0', () => {
    const noCooc = render('br-mega-sena', {}, 'all', (x) => {
      x.cooccurrence.pairMatrix = [];
    });
    expect(noCooc).not.toContain('Pair co-occurrence matrix');
    const zeroObs = render('br-mega-sena', {}, 'all', (x) => {
      x.observations = 0;
      x.windowFreq = x.windowFreq.map(() => 0);
    });
    expect(zeroObs).not.toContain('Pair co-occurrence matrix');
    expect(zeroObs).toContain('data-testid="freq-empty"');
    expect(zeroObs).toContain('data-testid="heat-empty"');
    expect(zeroObs).not.toContain('NaN');
  });
  it('zero-pads Lotomania labels in the heatmap', () => {
    const html = render('br-lotomania');
    expect(html).toContain('>00<');
    expect(html).toContain('>99<');
  });
});
