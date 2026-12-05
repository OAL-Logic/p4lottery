import { renderToString } from 'react-dom/server';
import { I18nextProvider } from 'react-i18next';
import { describe, expect, it } from 'vitest';
import { LAUNCH_LOCALES } from '../src/contracts';
import { analyze, pairIndex } from '../src/engine/analyze';
import { RESOURCES, createI18n, makeFormatter } from '../src/i18n';
import { BarChart, BoardHeatmap, LineChart, MatrixChart, formatUnit, heatLevels } from '../src/ui/components';
import { frequencySource } from '../src/ui/views/dashboardData';
import { ARCHETYPES, fixtureDataset, loadFixture } from './helpers';

const fmt = makeFormatter('en-US');
const ui = (node: React.ReactNode, locale = 'en-US') => renderToString(<I18nextProvider i18n={createI18n(locale)}>{node}</I18nextProvider>);
const decode = (h: string) => h.replace(/&#x27;/g, "'").replace(/&quot;/g, '"').replace(/&gt;/g, '>').replace(/&lt;/g, '<').replace(/&amp;/g, '&');
const texts = (html: string, re: RegExp) => [...html.matchAll(re)].map((m) => decode(m[1]!));
const tickTexts = (html: string) => texts(html, /<text class="[^"]*axis[^"]*"[^>]*>([^<]*)<\/text>/g);
const cellTexts = (html: string) => texts(html, /<td[^>]*>([^<]*)<\/td>/g);

function expectAccessible(html: string) {
  expect(html).toContain('<svg');
  expect(html).toContain('role="img"');
  expect(html).toMatch(/<title id="[^"]+">[^<]+<\/title>/);
  expect(html).toMatch(/<desc id="[^"]+">[^<]+<\/desc>/);
  expect(html).toMatch(/aria-labelledby="[^"]+"/);
  expect(html).toMatch(/aria-describedby="[^"]+"/);
  expect(html).not.toMatch(/#[0-9a-fA-F]{6}/);
}

describe('formatUnit (one formatting path)', () => {
  it('formats every unit through the locale formatter', () => {
    expect(formatUnit(fmt, 'percent', 0.1234)).toBe(fmt.pct(0.1234, 1));
    expect(formatUnit(fmt, 'percent', 0.1234)).toBe('12.3%');
    expect(formatUnit(makeFormatter('pt-BR'), 'percent', 0.1234)).toBe(makeFormatter('pt-BR').pct(0.1234, 1));
    expect(formatUnit(fmt, 'count', 12345.6)).toBe('12,346');
    expect(formatUnit(fmt, 'z', 1.234)).toBe('+1.23');
    expect(formatUnit(fmt, 'z', 0)).toBe('0');
    expect(formatUnit(fmt, 'z', -0.5)).toBe('-0.5');
    expect(formatUnit(fmt, 'number', 1234.5)).toBe(fmt.n(1234.5));
    expect(formatUnit(fmt, 'id', 7, 2)).toBe('07');
    expect(formatUnit(fmt, 'id', 0, 2)).toBe('00');
    expect(formatUnit(fmt, 'id', 7)).toBe('7');
  });
});

describe('heatLevels', () => {
  it('gives level 0 to every cell of flat data without dividing by zero', () => {
    const r = heatLevels([5, 5, 5, 5, 5, 5]);
    expect(r.levels).toEqual([0, 0, 0, 0, 0, 0]);
    expect(Number.isFinite(r.low) && Number.isFinite(r.high)).toBe(true);
  });
  it('handles empty, single and non-finite input', () => {
    expect(heatLevels([])).toEqual({ levels: [], low: 0, high: 0 });
    expect(heatLevels([3]).levels).toEqual([0]);
    expect(heatLevels([1, Number.NaN, 9]).levels[1]).toBe(0);
  });
  it('splits a ramp into terciles with level 2 only above the high threshold', () => {
    const r = heatLevels([1, 2, 3, 4, 5, 6, 7, 8, 9]);
    expect(r.levels).toEqual([0, 0, 0, 0, 1, 1, 1, 2, 2]);
    expect(r.low).toBe(4);
    expect(r.high).toBe(7);
  });
});

describe('pairIndex and pairMatrix', () => {
  it('packs every pair (a < b) once in row-major order', () => {
    for (const n of [2, 25, 60, 69, 80, 100]) {
      let expected = 0;
      for (let a = 0; a < n; a++) for (let b = a + 1; b < n; b++) expect(pairIndex(a, b, n)).toBe(expected++);
      expect(expected).toBe((n * (n - 1)) / 2);
    }
  });
  for (const name of ARCHETYPES) {
    it(`matches the pair tallies on ${name}`, () => {
      const f = loadFixture(name);
      const ds = fixtureDataset(f);
      const a = analyze(ds, { eraScope: 'active' });
      const main = a.pools[0]!;
      const d = f.rules.mainPool.drawCount;
      expect(a.cooccurrence.pairMatrix.length).toBe((main.size * (main.size - 1)) / 2);
      const total = a.cooccurrence.pairMatrix.reduce((s, x) => s + x, 0);
      expect(total).toBe((a.observations * d * (d - 1)) / 2);
      for (const p of a.cooccurrence.pairs) {
        const [x, y] = p.numbers.map((v) => v - main.min) as [number, number];
        expect(a.cooccurrence.pairMatrix[pairIndex(x, y, main.size)]).toBe(p.count);
      }
      const maxCell = Math.max(...a.cooccurrence.pairMatrix);
      expect(maxCell).toBe(a.cooccurrence.pairs[0]!.count);
    });
  }
  it('is empty when co-occurrence is off', () => {
    const ds = fixtureDataset(loadFixture('br-mega-sena'));
    expect(analyze(ds, { cooccurrence: false }).cooccurrence.pairMatrix).toEqual([]);
  });
  it('ignores self-pairs if a dataset contains a duplicate number in one draw', () => {
    const ds = fixtureDataset(loadFixture('br-mega-sena'));
    const dupValues = new Int32Array(ds.values);
    dupValues[1] = dupValues[0]!;
    const a = analyze({ ...ds, values: dupValues }, { eraScope: 'active' });
    const expectedLen = (a.pools[0]!.size * (a.pools[0]!.size - 1)) / 2;
    expect(a.cooccurrence.pairMatrix.length).toBe(expectedLen);
    expect(Object.keys(a.cooccurrence.pairMatrix)).not.toContain('-1');
  });
});

describe('frequencySource', () => {
  const ds = fixtureDataset(loadFixture('br-mega-sena'));
  const a = analyze(ds, { eraScope: 'active', window: 20 });
  it('uses windowFreq for All weekdays', () => {
    const s = frequencySource(a, 'all');
    expect(s.freq).toBe(a.windowFreq);
    expect(s.draws).toBe(Math.min(20, a.observations));
    expect(s.freq.reduce((x, y) => x + y, 0)).toBe(s.draws * a.pools[0]!.drawCount);
  });
  it('follows the analysis series, not the live window parameter, while a new ANALYZE loads', () => {
    // the live window is now `all`, but the analysis in hand is still the 20-draw one
    const stale = frequencySource(a, 'all');
    expect(stale.draws).toBe(20);
    expect(stale.draws).not.toBe(a.observations);
    expect(stale.expected).toBe((20 * a.pools[0]!.drawCount) / a.pools[0]!.size);
    const all = analyze(ds, { eraScope: 'active', window: 'all' });
    expect(frequencySource(all, 'all').draws).toBe(all.observations);
  });
  it('uses weekdayFreq for a weekday and reports empty weekdays as zero draws', () => {
    for (let w = 0; w < 7; w++) {
      const s = frequencySource(a, w);
      expect(s.freq).toBe(a.weekdayFreq[w]);
      expect(s.draws).toBe(a.weekdayCounts[w]);
      expect(Number.isNaN(s.expected)).toBe(false);
    }
    expect(a.weekdayCounts.some((c) => c === 0)).toBe(true);
  });
});

describe('BarChart', () => {
  it('shares one format path between ticks and the data table (percent)', () => {
    const html = ui(<BarChart title="Share" desc="Fresh share" labels={['1/5', '2/5']} values={[0.1234, 0.5]} yUnit="percent" fmt={fmt} tableOpen />);
    expectAccessible(html);
    const cells = cellTexts(html);
    expect(cells).toContain(fmt.pct(0.1234, 1));
    for (const tick of tickTexts(html)) expect(cells, `tick ${tick}`).toContain(tick);
    expect(html).toContain('aria-expanded="true"');
  });
  it('renders zero-padded 00..99 labels and the reference row', () => {
    const xs = Array.from({ length: 100 }, (_, i) => i);
    const html = ui(<BarChart title="Freq" desc="Freq" xs={xs} xUnit="id" pad={2} values={xs.map((i) => i % 7)} yUnit="count" reference={3.5} fmt={fmt} tableOpen />);
    const cells = cellTexts(html);
    expect(cells).toContain('00');
    expect(cells).toContain('99');
    expect(cells).toContain('Expected under H₀');
    expect(cells).toContain('3.5');
    const ticks = tickTexts(html);
    expect(ticks).toContain('00');
    for (const tick of ticks) expect(cells, `tick ${tick}`).toContain(tick);
    expect(html).toContain('refLine');
  });
  it('keeps the table closed by default and the toggle is a button', () => {
    const html = ui(<BarChart title="T" desc="D" labels={['a']} values={[1]} fmt={fmt} />);
    expect(html).toContain('aria-expanded="false"');
    expect(html).toContain('<button');
    expect(html).not.toContain('<table');
  });
});

describe('BoardHeatmap', () => {
  it('renders one cell per number with glyph, numeral and value (Lotomania 00-99)', () => {
    const values = Array.from({ length: 100 }, (_, i) => i / 100);
    const html = ui(<BoardHeatmap title="Heat" desc="Heat desc" min={0} size={100} zeroPad={2} cols={10} values={values} unit="percent" fmt={fmt} tableOpen />);
    expectAccessible(html);
    expect((html.match(/data-level="/g) ?? []).length).toBe(100);
    expect(html).toContain('>00<');
    expect(html).toContain('>99<');
    for (const glyph of ['▢', '▤', '▦']) expect(html).toContain(glyph);
    const cells = cellTexts(html);
    expect(cells).toContain(fmt.pct(0.99, 1));
    expect(html).toContain('heat-legend');
    expect((html.match(/<tr>/g) ?? []).length).toBe(101);
  });
  it('shows level 0 on flat data and collapses duplicate legend thresholds', () => {
    const html = ui(<BoardHeatmap title="Heat" desc="d" min={1} size={25} cols={5} values={new Array(25).fill(0.6)} unit="percent" fmt={fmt} />);
    expect((html.match(/data-level="0"/g) ?? []).length).toBe(25);
    expect(html).not.toMatch(/data-level="[12]"/);
    expect(html).toContain('max-inline-size:240px');
    expect(html).not.toContain('▤');
  });
  it('formats z-scores with a sign and lists the same text in the table', () => {
    const values = Array.from({ length: 69 }, (_, i) => (i - 30) / 10);
    const html = ui(<BoardHeatmap title="Z" desc="d" min={1} size={69} cols={10} values={values} unit="z" fmt={fmt} tableOpen />);
    const cells = cellTexts(html);
    expect(cells).toContain(formatUnit(fmt, 'z', 3.8));
    expect(cells).toContain(formatUnit(fmt, 'z', -3));
  });
});

describe('MatrixChart', () => {
  it('draws one rect per pair with pattern fills and lists 20 pairs (N = 100)', () => {
    const n = 100;
    const len = (n * (n - 1)) / 2;
    const matrix = Array.from({ length: len }, (_, i) => (i * 7) % 31);
    const html = ui(<MatrixChart title="Pairs" desc="Pair grid" min={0} size={n} zeroPad={2} matrix={matrix} fmt={fmt} tableOpen />);
    expectAccessible(html);
    expect((html.match(/data-level="/g) ?? []).length).toBe(len);
    expect(html).toContain('<pattern ');
    expect(html).toContain('fill="url(#');
    expect(html).toContain('max-inline-size:');
    expect((html.match(/<tr>/g) ?? []).length).toBe(21);
    expect(cellTexts(html).some((c) => /^\d\d–\d\d$/.test(c))).toBe(true);
    expect(html).toContain('matrix-legend');
  });
  it('unpacks pairIndex in row-major order, sorts descending, and omits zero-count pairs', () => {
    const n = 6;
    const matrix = new Array<number>((n * (n - 1)) / 2).fill(0);
    matrix[pairIndex(0, 4, n)] = 5; // 1–5
    matrix[pairIndex(1, 3, n)] = 9; // 2–4
    matrix[pairIndex(2, 5, n)] = 5; // 3–6 (tie with 1–5 -> after 1–5)
    const html = ui(<MatrixChart title="Pairs" desc="Pair grid" min={1} size={n} matrix={matrix} fmt={fmt} tableOpen />);
    expect(cellTexts(html)).toEqual(['2–4', '9', '1–5', '5', '3–6', '5']);
    // sparse matrix where >= 2/3 of pairs are 0 collapses the empty middle legend threshold
    expect(html).not.toContain('▤');
  });
  it('prints counts inside cells on small boards only when formatted digits fit', () => {
    const n = 25;
    const small = Array.from({ length: (n * (n - 1)) / 2 }, (_, i) => i % 5);
    const htmlSmall = ui(<MatrixChart title="Pairs" desc="Pair grid" min={1} size={n} matrix={small} fmt={fmt} />);
    expect(htmlSmall).toMatch(/<text class="[^"]*cellSub[^"]*"/);
    expect(htmlSmall).toContain('<button');
    const large = Array.from({ length: (n * (n - 1)) / 2 }, (_, i) => 1200 + (i % 90));
    const htmlLarge = ui(<MatrixChart title="Pairs" desc="Pair grid" min={1} size={n} matrix={large} fmt={fmt} />);
    expect(htmlLarge).not.toMatch(/<text class="[^"]*cellSub[^"]*"/);
  });
});

describe('LineChart', () => {
  it('renders an accessible svg with shared formatUnit precision in ticks and data table', () => {
    const points = [
      { x: 0, y: 0 },
      { x: 10, y: 1.1234 },
      { x: 20, y: 1.25 },
      { x: 30, y: 1.3456 },
    ];
    const html = ui(<LineChart title="Convergence" desc="Mean hits" points={points} reference={1.2345} fmt={fmt} head={['Trials', 'Mean']} tableOpen />);
    expectAccessible(html);
    expect(html).toContain('viewBox="0 0 360 150"');
    expect(html).toContain('<path');
    expect(html).toContain('aria-expanded="true"');
    expect(html).toContain('<button');
    const ticks = tickTexts(html);
    const cells = cellTexts(html);
    for (const tick of ticks) expect(cells, `tick ${tick}`).toContain(tick);
    expect(cells).toContain(formatUnit(fmt, 'number', 1.1234));
    expect(cells).not.toContain('1.1234');
    expect(cells).toContain('Expected under H₀');
    expect(cells).toContain(formatUnit(fmt, 'number', 1.2345));
  });
});

describe('chart scroll regions', () => {
  it('wraps wide charts in one focusable region without duplicating region landmarks when table is open', () => {
    const html = ui(<BoardHeatmap title="Heat" desc="d" min={1} size={60} cols={10} values={new Array(60).fill(0.1)} unit="percent" fmt={fmt} tableOpen />);
    expect(html).toMatch(/<div class="[^"]*chartScroll[^"]*" tabindex="0" role="region" aria-label="Heat">/);
    expect((html.match(/role="region"/g) ?? []).length).toBe(1);
    expect(html).toMatch(/<div class="[^"]*chartTable[^"]*" id="[^"]+" tabindex="0" role="group" aria-label="Heat">/);
    expect(html).toMatch(/<svg[^>]*role="img"[^>]*style="min-inline-size:480px;max-inline-size:480px"/);
    // numeric column headers align end to match numeric cells
    expect(html).toMatch(/<th[^>]*style="text-align:end"/);
  });
  it('scrolls a BarChart only above 30 bars', () => {
    const bars = (n: number) => ui(<BarChart title="B" desc="d" values={new Array(n).fill(1)} fmt={fmt} />);
    expect(bars(31)).toContain('chartScroll');
    expect(bars(30)).not.toContain('chartScroll');
  });
});

describe('BarChart reference text', () => {
  it('keeps one decimal for a fractional count reference in tick and table row', () => {
    const html = ui(<BarChart title="F" desc="d" labels={['a', 'b']} values={[0, 1]} yUnit="count" reference={0.3} fmt={fmt} tableOpen />);
    expect(tickTexts(html)).toContain('0.3');
    expect(cellTexts(html)).toContain('Expected under H₀');
    expect(cellTexts(html)).toContain('0.3');
  });
  it('scales the integer ceiling above a fractional count reference that exceeds all bars', () => {
    const html = ui(<BarChart title="F" desc="d" labels={['a', 'b']} values={[1, 2]} yUnit="count" reference={3.5} fmt={fmt} tableOpen />);
    const ticks = tickTexts(html);
    expect(ticks).toContain('4');
    expect(ticks).toContain('3.5');
    expect(cellTexts(html)).toContain('Expected under H₀');
    expect(cellTexts(html)).toContain('3.5');
  });
});

describe('Dashboard locale keys', () => {
  const KEYS = [
    'dash.freqTitle',
    'dash.freqDesc',
    'dash.weekday',
    'dash.weekdayAll',
    'dash.weekdayHint',
    'dash.weekdayEmpty',
    'dash.root',
    'dash.matrixTitle',
    'dash.matrixDesc',
    'dash.heatLegend',
    'dash.heatDesc',
    'dash.delayNote',
    'chart.level',
    'chart.levelLow',
    'chart.levelMid',
    'chart.levelHigh',
    'chart.pair',
    'chart.reference',
    'chart.stage',
    'chart.share',
  ];
  it('defines every new key in all five locales with the same placeholders', () => {
    const ph = (s: string) => [...s.matchAll(/\{\{(\w+)\}\}/g)].map((m) => m[1]).sort().join();
    const en = createI18n('en-US');
    for (const loc of LAUNCH_LOCALES) {
      const t = createI18n(loc).t;
      expect(Object.keys(RESOURCES)).toContain(loc);
      for (const k of KEYS) {
        const v = t(k);
        expect(v, `${loc}:${k}`).toBeTruthy();
        expect(v, `${loc}:${k}`).not.toBe(k);
        expect(ph(v), `${loc}:${k}`).toBe(ph(en.t(k)));
      }
    }
  });
});

