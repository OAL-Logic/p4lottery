import { useEffect, useId, useMemo, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import type { DrawRulesV1, Ticket } from '../contracts';
import { makeFormatter, type Formatter } from '../i18n';
import { ticketPrice } from '../storage';
import { useGame } from './GameContext';
import css from './ui.module.css';

export function Ball({ value, bonus, tag, pad = 0, fmt }: { value: number; bonus?: boolean; tag?: string; pad?: number; fmt?: Formatter }) {
  const text = pad ? String(value).padStart(pad, '0') : fmt ? fmt.n(value) : String(value);
  return (
    <span className={css.ballWrap}>
      <span className={`${css.ball} ${bonus ? css.ballBonus : ''}`} data-testid="ball" data-value={value}>
        {text}
      </span>
      {tag ? <span className={css.ballTag}>{tag}</span> : null}
    </span>
  );
}

export function HonestyNotice({ kind = 'equal', odds }: { kind?: 'equal' | 'wheel' | 'odds'; odds?: string }) {
  const { t } = useTranslation();
  return (
    <p className={css.honesty} role="note" data-testid={`honesty-${kind}`}>
      <span aria-hidden="true">⚖</span>
      <span>
        {t(`honesty.${kind}`)} <strong>{t('honesty.noPrediction')}</strong>
        {odds ? <> {odds}</> : null}
      </span>
    </p>
  );
}

export function Card({ title, children, actions, id }: { title?: ReactNode; children: ReactNode; actions?: ReactNode; id?: string }) {
  return (
    <section className={css.card} id={id}>
      {title || actions ? (
        <div className={css.row} style={{ justifyContent: 'space-between' }}>
          {title ? <h2 className={css.h3}>{title}</h2> : <span />}
          {actions}
        </div>
      ) : null}
      {children}
    </section>
  );
}

/** A plain `Escape` key press (modifier keys are not checked), not composing, and not already handled by another widget (a native `<dialog>` keeps its own). */
export function isCancelKey(e: { key: string; defaultPrevented?: boolean; isComposing?: boolean }): boolean {
  return e.key === 'Escape' && !e.defaultPrevented && !e.isComposing;
}

/** Runs `onCancel` once for a cancel key; a bar without a handler ignores every key. Returns whether it ran. */
export function cancelOnKey(e: { key: string; defaultPrevented?: boolean; isComposing?: boolean }, onCancel?: () => void): boolean {
  if (!onCancel || !isCancelKey(e)) return false;
  onCancel();
  return true;
}

export function Progress({
  fraction,
  processed,
  total,
  onCancel,
  label,
}: {
  fraction: number;
  /** Work done so far and the work total (trials or draws); shown as `processed / total` when both are given. */
  processed?: number;
  total?: number;
  onCancel?: () => void;
  label?: string;
}) {
  const { t, i18n } = useTranslation();
  const pct = Math.round(Math.min(1, Math.max(0, fraction)) * 100);
  const counts = processed !== undefined && total !== undefined;
  const fmt = makeFormatter(i18n.language);
  // the listener exists only while a handler does and reads the latest one without re-binding on every frame
  const cancelRef = useRef(onCancel);
  cancelRef.current = onCancel;
  const cancellable = !!onCancel;
  useEffect(() => {
    if (!cancellable) return;
    const onKey = (e: globalThis.KeyboardEvent) => {
      if (document.querySelector('dialog[open]')) return;
      cancelOnKey(e, cancelRef.current);
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [cancellable]);
  return (
    <div className={css.progress} role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct} aria-label={label ?? 'Progress'}>
      <div className={css.track}>
        <div className={css.fill} style={{ inlineSize: `${pct}%` }} />
      </div>
      <span className={css.num}>{pct}%</span>
      {counts ? (
        <span className={css.num} data-testid="progress-count">
          {t('dash.progressCount', { processed: fmt.n(processed, { maximumFractionDigits: 0 }), total: fmt.n(total, { maximumFractionDigits: 0 }) })}
        </span>
      ) : null}
      {onCancel ? (
        <button type="button" className={css.btn} onClick={onCancel} aria-keyshortcuts="Escape">
          {t('dash.cancel')}
        </button>
      ) : null}
    </div>
  );
}

export type ChartUnit = 'count' | 'percent' | 'z' | 'number' | 'id';

/**
 * The one formatting path for chart ticks, bands, legends and data-table cells.
 * `id` values are pool numbers: zero-padded when `pad` is set, otherwise plain locale numerals.
 */
export function formatUnit(fmt: Formatter, unit: ChartUnit, v: number, pad = 0): string {
  switch (unit) {
    case 'count':
      return fmt.n(v, { maximumFractionDigits: 0 });
    case 'percent':
      return fmt.pct(v, 1);
    case 'z':
      return fmt.n(v, { maximumFractionDigits: 2, signDisplay: 'exceptZero' });
    case 'id':
      return pad ? fmt.pad(v, pad) : fmt.n(v);
    default:
      return fmt.n(v);
  }
}

export type HeatLevel = 0 | 1 | 2;
export const HEAT_GLYPHS = ['▢', '▤', '▦'] as const;

/**
 * Heat levels from approximate terciles; ties fall to the lower level.
 * Level `0` is `v <= low`, level `1` is `v <= high`, level `2` is above.
 * Flat data gives level `0` everywhere. Non-finite values count as level `0`.
 */
export function heatLevels(values: ArrayLike<number>): { levels: HeatLevel[]; low: number; high: number } {
  const n = values.length;
  const sorted = Array.from(values)
    .filter((x) => Number.isFinite(x))
    .sort((x, y) => x - y);
  const m = sorted.length;
  const low = sorted[Math.floor(m / 3)] ?? 0;
  const high = sorted[Math.floor((2 * m) / 3)] ?? 0;
  const levels: HeatLevel[] = [];
  for (let i = 0; i < n; i++) {
    const x = values[i]!;
    levels.push(!Number.isFinite(x) || x <= low ? 0 : x <= high ? 1 : 2);
  }
  return { levels, low, high };
}

/** Accessible inline SVG chart wrapper with a keyboard-accessible data table toggle. */
function ChartFrame({
  title,
  desc,
  viewBox,
  head,
  rows,
  tableOpen = false,
  scroll = false,
  maxWidth,
  overlay,
  children,
}: {
  title: string;
  desc: string;
  viewBox: string;
  /** Interactive layer stacked over the svg (for example the thumbs of a `RangeSlider`). */
  overlay?: ReactNode;
  /** Wrap the svg in a keyboard-focusable horizontal scroll region so small screens keep readable text. */
  scroll?: boolean;
  /** Cap the SVG's rendered width so compact grids do not stretch across wide cards. */
  maxWidth?: number;
  head: string[];
  rows: string[][];
  /** Initial state of the data table toggle. */
  tableOpen?: boolean;
  children: ReactNode;
}) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(tableOpen);
  const id = useId();
  const vbWidth = Number(viewBox.split(/\s+/)[2]) || 0;
  const svgStyle =
    (scroll && vbWidth) || maxWidth
      ? {
          ...(scroll && vbWidth ? { minInlineSize: vbWidth } : {}),
          ...(maxWidth ? { maxInlineSize: maxWidth } : {}),
        }
      : undefined;
  const svg = (
    <svg className={css.chart} viewBox={viewBox} role="img" aria-labelledby={`${id}-t`} aria-describedby={`${id}-d`} focusable="false" style={svgStyle}>
      <title id={`${id}-t`}>{title}</title>
      <desc id={`${id}-d`}>{desc}</desc>
      {children}
    </svg>
  );
  return (
    <figure style={{ margin: 0 }}>
      {scroll ? (
        <div className={css.chartScroll} tabIndex={0} role="region" aria-label={title}>
          {overlay ? (
            <div className={css.chartOverlay} style={vbWidth ? { minInlineSize: vbWidth } : undefined}>
              {svg}
              {overlay}
            </div>
          ) : (
            svg
          )}
        </div>
      ) : overlay ? (
        <div className={css.chartOverlay}>
          {svg}
          {overlay}
        </div>
      ) : (
        svg
      )}
      <button type="button" className={css.btn} style={{ minBlockSize: 28, padding: '2px 10px', fontSize: 12 }} aria-expanded={open} aria-controls={`${id}-tbl`} onClick={() => setOpen(!open)}>
        {open ? t('chart.hideTable') : t('chart.viewTable')}
      </button>
      {open ? (
        <div className={css.chartTable} id={`${id}-tbl`} tabIndex={0} role="group" aria-label={title}>
          <table className={css.table}>
            <caption className="sr-only">{title}</caption>
            <thead>
              <tr>
                {head.map((h, i) => (
                  <th key={i} scope="col" className={i ? `${css.num} ${css.r}` : undefined} style={i ? { textAlign: 'end' } : undefined}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r, ri) => (
                <tr key={ri}>
                  {r.map((c, ci) => (
                    <td key={ci} className={ci ? 'r num' : 'num'} style={ci ? { textAlign: 'end' } : undefined}>
                      {c}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </figure>
  );
}

/** `BarChart` plot margins in svg units. Extra bottom margin with `overlay` keeps x-axis ticks clear of 24px thumbs. */
const BAR_CHART_MARGIN = { l: 4, r: 4, t: 8, b: 22 } as const;
const BAR_CHART_OVERLAY_B = 34;

export function BarChart({
  title,
  desc,
  labels,
  xs,
  xUnit = 'number',
  yUnit = 'number',
  pad,
  values,
  fmt,
  band,
  reference,
  highlight,
  head,
  height = 130,
  tableOpen,
  overlay,
}: {
  title: string;
  desc: string;
  /** Interactive layer stacked over the chart. */
  overlay?: ReactNode;
  /** Categorical x labels (already localised text). Overrides `xs`. */
  labels?: string[];
  /** Typed x values, formatted through `formatUnit(fmt, xUnit, x, pad)`. Defaults to the bar index. */
  xs?: number[];
  xUnit?: ChartUnit;
  yUnit?: ChartUnit;
  /** Zero-pad width for `xs` when `xUnit` is `id`. */
  pad?: number;
  values: number[];
  fmt: Formatter;
  /** Band in bar-index units (fractional allowed). */
  band?: [number, number];
  /** Horizontal reference line in y units, for example the expected value. */
  reference?: number;
  highlight?: number[];
  head?: [string, string];
  height?: number;
  tableOpen?: boolean;
}) {
  const { t } = useTranslation();
  const n = values.length;
  const max = Math.max(yUnit === 'percent' ? 1e-9 : 1, ...values, yUnit === 'count' ? Math.ceil(reference ?? 0) : (reference ?? 0));
  const W = Math.max(320, n * 14);
  const H = height;
  const m = BAR_CHART_MARGIN;
  const mb = overlay ? BAR_CHART_OVERLAY_B : m.b;
  const bw = (W - m.l - m.r) / Math.max(1, n);
  const step = Math.max(1, Math.ceil(n / 12));
  const hl = new Set(highlight ?? []);
  const xLabel = (i: number) => labels?.[i] ?? formatUnit(fmt, xUnit, xs?.[i] ?? i, pad);
  const yText = (v: number) => formatUnit(fmt, yUnit, v);
  // a fractional reference (an expected count) keeps one decimal in the tick and the table row
  const refText = (v: number) => (yUnit === 'count' ? fmt.n(v, { maximumFractionDigits: 1 }) : yText(v));
  const yOf = (v: number) => H - mb - ((H - mb - m.t) * v) / max;
  const rows: string[][] = values.map((v, i) => [xLabel(i), yText(v)]);
  if (reference !== undefined) rows.push([t('chart.reference'), refText(reference)]);
  return (
    <ChartFrame title={title} desc={desc} viewBox={`0 0 ${W} ${H}`} head={head ?? [t('chart.number'), t('chart.count')]} rows={rows} tableOpen={tableOpen} scroll={n > 30} overlay={overlay}>
      <line className={css.gridLine} x1={m.l} x2={W - m.r} y1={H - mb} y2={H - mb} />
      <line className={css.gridLine} x1={m.l} x2={W - m.r} y1={m.t} y2={m.t} />
      {band ? (
        <>
          <rect className={css.band} x={m.l + band[0] * bw} y={m.t} width={Math.max(2, (band[1] - band[0]) * bw)} height={H - mb - m.t} />
          <line className={css.bandEdge} x1={m.l + band[0] * bw} x2={m.l + band[0] * bw} y1={m.t} y2={H - mb} />
          <line className={css.bandEdge} x1={m.l + band[1] * bw} x2={m.l + band[1] * bw} y1={m.t} y2={H - mb} />
        </>
      ) : null}
      {values.map((v, i) => {
        const h = ((H - mb - m.t) * v) / max;
        return <rect key={i} className={hl.has(i) ? css.barHi : css.barFill} x={m.l + i * bw + 1} y={H - mb - h} width={Math.max(1, bw - 2)} height={h} />;
      })}
      {reference !== undefined ? <line className={css.refLine} x1={m.l} x2={W - m.r} y1={yOf(reference)} y2={yOf(reference)} /> : null}
      {values.map((_, i) =>
        i % step === 0 ? (
          <text key={i} className={css.axis} x={m.l + i * bw + bw / 2} y={H - 8} textAnchor="middle">
            {xLabel(i)}
          </text>
        ) : null,
      )}
      <text className={css.axis} x={W - m.r} y={m.t + 8} textAnchor="end">
        {yText(max)}
      </text>
      {reference !== undefined ? (
        <text className={css.axis} x={m.l} y={Math.max(m.t + 8, yOf(reference) - 3)} textAnchor="start">
          {refText(reference)}
        </text>
      ) : null}
    </ChartFrame>
  );
}

/**
 * Move one thumb of a range pair. The result is always ordered: the minimum thumb stops at the
 * maximum value and the maximum thumb stops at the minimum value, so the thumbs never cross.
 */
export function clampRange(thumb: 'min' | 'max', v: number, pair: [number, number]): [number, number] {
  if (!Number.isFinite(v)) return pair;
  return thumb === 'min' ? [Math.min(v, pair[1]), pair[1]] : [pair[0], Math.max(v, pair[0])];
}

/**
 * Dual-thumb range control laid over an empirical histogram.
 * The histogram carries the p10-p90 recommended band (`band`, in bar-index units).
 * Two native range inputs sit on the chart baseline, so arrow keys, Home and End work on each thumb.
 * `onChange` always receives an ordered pair inside `[lo, hi]`.
 */
export function RangeSlider({
  title,
  desc,
  labels,
  values,
  fmt,
  lo,
  hi,
  value,
  onChange,
  band,
  highlight,
  minLabel,
  maxLabel,
  height = 102,
}: {
  title: string;
  desc: string;
  labels: string[];
  values: number[];
  fmt: Formatter;
  lo: number;
  hi: number;
  value: [number, number];
  onChange: (next: [number, number]) => void;
  band?: [number, number];
  highlight?: number[];
  minLabel: string;
  maxLabel: string;
  height?: number;
}) {
  const clamp = (x: number) => (Number.isFinite(x) ? Math.max(lo, Math.min(hi, x)) : lo);
  const c0 = clamp(value[0]);
  const cur: [number, number] = [c0, Math.max(c0, clamp(value[1]))];
  // when both thumbs sit on the right half the minimum thumb goes on top, so it can still move left
  const minOnTop = cur[0] >= (lo + hi) / 2;
  return (
    <BarChart
      title={title}
      desc={desc}
      labels={labels}
      values={values}
      fmt={fmt}
      band={band}
      highlight={highlight}
      height={height}
      overlay={
        <div className={css.rangeStack} dir="ltr" data-testid="range-slider" style={{ insetBlockEnd: `${(BAR_CHART_OVERLAY_B / height) * 100}%` }}>
          <input
            type="range"
            className={`${css.rangeInput} ${minOnTop ? css.rangeTop : ''}`}
            aria-label={minLabel}
            aria-valuetext={fmt.n(cur[0])}
            min={lo}
            max={hi}
            value={cur[0]}
            onChange={(e) => onChange(clampRange('min', clamp(Number(e.target.value)), cur))}
          />
          <input
            type="range"
            className={css.rangeInput}
            aria-label={maxLabel}
            aria-valuetext={fmt.n(cur[1])}
            min={lo}
            max={hi}
            value={cur[1]}
            onChange={(e) => onChange(clampRange('max', clamp(Number(e.target.value)), cur))}
          />
        </div>
      }
    />
  );
}

/** Key event fields that `isRecommendKey` reads. A DOM `KeyboardEvent` satisfies it. */
export interface RecommendKeyEvent {
  key: string;
  ctrlKey?: boolean;
  metaKey?: boolean;
  altKey?: boolean;
  shiftKey?: boolean;
  /** A DOM `EventTarget` or a plain `{ tagName, isContentEditable }` object. */
  target?: object | null;
}

/** True for a plain `r` press outside any editable element. The `Recommended` shortcut uses it. */
export function isRecommendKey(e: RecommendKeyEvent): boolean {
  if (typeof e.key !== 'string' || e.key.toLowerCase() !== 'r') return false;
  if (e.ctrlKey || e.metaKey || e.altKey || e.shiftKey) return false;
  const el = (e.target ?? {}) as { tagName?: string; isContentEditable?: boolean };
  const tag = el.tagName?.toUpperCase();
  if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return false;
  return !el.isContentEditable;
}

/** Board-shaped heatmap: one SVG cell per number. Each cell pairs a fill with a level glyph, the number and its value. */
export function BoardHeatmap({
  title,
  desc,
  min,
  size,
  zeroPad,
  cols,
  values,
  unit,
  fmt,
  head,
  tableOpen,
}: {
  title: string;
  desc: string;
  min: number;
  size: number;
  zeroPad?: number;
  cols: number;
  /** One value per pool offset (`values[v - min]`). */
  values: number[];
  unit: ChartUnit;
  fmt: Formatter;
  head?: [string, string];
  tableOpen?: boolean;
}) {
  const { t } = useTranslation();
  const nCols = Math.max(1, Math.min(cols || 10, size));
  const nRows = Math.ceil(size / nCols);
  const cw = 48;
  const ch = 46;
  const W = nCols * cw;
  const H = nRows * ch;
  const { levels, low, high } = heatLevels(Array.from({ length: size }, (_, i) => values[i] ?? 0));
  const num = (v: number) => formatUnit(fmt, 'id', v, zeroPad);
  const val = (i: number) => formatUnit(fmt, unit, values[i] ?? 0);
  const levelName = (l: HeatLevel) => t(l === 0 ? 'chart.levelLow' : l === 1 ? 'chart.levelMid' : 'chart.levelHigh');
  const rows = levels.map((l, i): string[] => [num(min + i), val(i), `${HEAT_GLYPHS[l]} ${levelName(l)}`]);
  const loText = formatUnit(fmt, unit, low);
  const hiText = formatUnit(fmt, unit, high);
  return (
    <>
      <ChartFrame title={title} desc={desc} viewBox={`0 0 ${W} ${H}`} head={[head?.[0] ?? t('chart.number'), head?.[1] ?? t('chart.value'), t('chart.level')]} rows={rows} tableOpen={tableOpen} scroll maxWidth={W}>
        {levels.map((l, i) => {
          const x = (i % nCols) * cw;
          const y = Math.floor(i / nCols) * ch;
          return (
            <g key={i} data-level={l}>
              <rect className={css[`cellHeat${l}`]} x={x + 1} y={y + 1} width={cw - 2} height={ch - 2} rx={3} />
              <text className={css.cellGlyph} x={x + cw / 2} y={y + 11} textAnchor="middle">
                {HEAT_GLYPHS[l]}
              </text>
              <text className={css.cellNum} x={x + cw / 2} y={y + 26} textAnchor="middle">
                {num(min + i)}
              </text>
              <text className={css.cellSub} x={x + cw / 2} y={y + 39} textAnchor="middle">
                {val(i)}
              </text>
            </g>
          );
        })}
      </ChartFrame>
      <p className={`${css.small} ${css.muted} ${css.num}`} data-testid="heat-legend">
        {low === high || loText === hiText
          ? `${t('dash.heatLegend')}: ${HEAT_GLYPHS[0]} ≤ ${loText} · ${HEAT_GLYPHS[2]} > ${hiText}`
          : `${t('dash.heatLegend')}: ${HEAT_GLYPHS[0]} ≤ ${loText} · ${HEAT_GLYPHS[1]} ≤ ${hiText} · ${HEAT_GLYPHS[2]} > ${hiText}`}
      </p>
    </>
  );
}

/**
 * Pair co-occurrence matrix: SVG upper triangle with one cell per pair `(a < b)`.
 * `matrix` is packed row-major: the index of `(a, b)` is `a * size - a * (a + 1) / 2 + (b - a - 1)`.
 * The data table lists the `topRows` most frequent pairs.
 */
export function MatrixChart({
  title,
  desc,
  min,
  size,
  zeroPad,
  matrix,
  fmt,
  topRows = 20,
  tableOpen,
}: {
  title: string;
  desc: string;
  min: number;
  size: number;
  zeroPad?: number;
  matrix: ArrayLike<number>;
  fmt: Formatter;
  topRows?: number;
  tableOpen?: boolean;
}) {
  const { t } = useTranslation();
  const pid = useId();
  const cs = Math.max(4, Math.min(24, Math.floor(480 / Math.max(1, size))));
  const L = 28;
  const T = 16;
  const W = L + size * cs + 4;
  const H = T + size * cs + 4;
  const step = Math.max(1, Math.ceil(size / 10));
  const num = (off: number) => formatUnit(fmt, 'id', min + off, zeroPad);
  const cells = useMemo(() => {
    const out: { a: number; b: number; c: number }[] = [];
    let idx = 0;
    for (let a = 0; a < size; a++) for (let b = a + 1; b < size; b++) out.push({ a, b, c: matrix[idx++] ?? 0 });
    return out;
  }, [matrix, size]);
  const { levels, low, high } = useMemo(() => heatLevels(cells.map((c) => c.c)), [cells]);
  const top = useMemo(
    () =>
      cells
        .filter((c) => c.c > 0)
        .sort((x, y) => y.c - x.c || x.a - y.a || x.b - y.b)
        .slice(0, topRows),
    [cells, topRows],
  );
  const rows = top.map((c): string[] => [`${num(c.a)}–${num(c.b)}`, formatUnit(fmt, 'count', c.c)]);
  const maxCount = cells.reduce((m, c) => (c.c > m ? c.c : m), 0);
  const showNums = cs >= 16 && formatUnit(fmt, 'count', maxCount).length * 6 <= cs - 2;
  const loText = formatUnit(fmt, 'count', low);
  const hiText = formatUnit(fmt, 'count', high);
  return (
    <>
      <ChartFrame title={title} desc={desc} viewBox={`0 0 ${W} ${H}`} head={[t('chart.pair'), t('chart.count')]} rows={rows} tableOpen={tableOpen} scroll maxWidth={W}>
        <defs>
          <pattern id={`${pid}-1`} width="4" height="4" patternUnits="userSpaceOnUse">
            <rect width="4" height="4" className={css.cellHeat1} />
            <path d="M0 2H4" className={css.matrixPat1} />
          </pattern>
          <pattern id={`${pid}-2`} width="4" height="4" patternUnits="userSpaceOnUse">
            <rect width="4" height="4" className={css.cellHeat2} />
            <path d="M0 2H4M2 0V4" className={css.matrixPat2} />
          </pattern>
        </defs>
        {cells.map((c, i) => {
          const l = levels[i]!;
          return (
            <rect
              key={i}
              className={l === 0 ? `${css.cellHeat0} ${css.matrixCell}` : l === 1 ? css.matrixCell : css.matrixHi}
              fill={l > 0 ? `url(#${pid}-${l})` : undefined}
              data-level={l}
              x={L + c.b * cs}
              y={T + c.a * cs}
              width={cs}
              height={cs}
            />
          );
        })}
        {showNums
          ? cells.map((c) => (
              <text key={`${c.a}-${c.b}`} className={css.cellSub} x={L + c.b * cs + cs / 2} y={T + c.a * cs + cs / 2 + 3} textAnchor="middle">
                {formatUnit(fmt, 'count', c.c)}
              </text>
            ))
          : null}
        {Array.from({ length: size }, (_, i) =>
          i % step === 0 ? (
            <g key={i}>
              <text className={css.axis} x={L + i * cs + cs / 2} y={T - 4} textAnchor="middle">
                {num(i)}
              </text>
              <text className={css.axis} x={L - 3} y={T + i * cs + cs / 2 + 3} textAnchor="end">
                {num(i)}
              </text>
            </g>
          ) : null,
        )}
      </ChartFrame>
      <p className={`${css.small} ${css.muted} ${css.num}`} data-testid="matrix-legend">
        {low === high || loText === hiText
          ? `${t('dash.heatLegend')}: ${HEAT_GLYPHS[0]} ≤ ${loText} · ${HEAT_GLYPHS[2]} > ${hiText}`
          : `${t('dash.heatLegend')}: ${HEAT_GLYPHS[0]} ≤ ${loText} · ${HEAT_GLYPHS[1]} ≤ ${hiText} · ${HEAT_GLYPHS[2]} > ${hiText}`}
      </p>
    </>
  );
}

export function LineChart({
  title,
  desc,
  points,
  reference,
  fmt,
  head,
  tableOpen,
}: {
  title: string;
  desc: string;
  points: { x: number; y: number }[];
  reference?: number;
  fmt: Formatter;
  head: [string, string];
  tableOpen?: boolean;
}) {
  const { t } = useTranslation();
  const W = 360;
  const H = 150;
  const pad = { l: 40, r: 8, t: 8, b: 20 };
  const ys = points.map((p) => p.y).concat(reference !== undefined ? [reference] : []);
  const lo = Math.min(...ys, 0);
  const hi = Math.max(...ys, 0.0001);
  const xMax = Math.max(1, ...points.map((p) => p.x));
  const X = (x: number) => pad.l + ((W - pad.l - pad.r) * x) / xMax;
  const Y = (y: number) => H - pad.b - ((H - pad.b - pad.t) * (y - lo)) / (hi - lo || 1);
  const d = points.map((p, i) => `${i ? 'L' : 'M'}${X(p.x).toFixed(1)} ${Y(p.y).toFixed(1)}`).join(' ');
  const yText = (v: number) => formatUnit(fmt, 'number', v);
  const rows = points.filter((_, i) => i % Math.max(1, Math.ceil(points.length / 10)) === 0).map((p): string[] => [formatUnit(fmt, 'number', p.x), yText(p.y)]);
  if (reference !== undefined) rows.push([t('chart.reference'), yText(reference)]);
  return (
    <ChartFrame title={title} desc={desc} viewBox={`0 0 ${W} ${H}`} head={head} rows={rows} tableOpen={tableOpen}>
      <line className={css.gridLine} x1={pad.l} x2={W - pad.r} y1={H - pad.b} y2={H - pad.b} />
      {reference !== undefined ? <line className={css.refLine} x1={pad.l} x2={W - pad.r} y1={Y(reference)} y2={Y(reference)} /> : null}
      <path className={css.lineStroke} d={d} />
      <text className={css.axis} x={pad.l - 4} y={Y(hi) + 8} textAnchor="end">
        {yText(hi)}
      </text>
      <text className={css.axis} x={pad.l - 4} y={Y(lo)} textAnchor="end">
        {yText(lo)}
      </text>
      <text className={css.axis} x={W - pad.r} y={H - 6} textAnchor="end">
        {formatUnit(fmt, 'number', xMax)}
      </text>
    </ChartFrame>
  );
}

export type PickState = 'variable' | 'fixed' | 'excluded';
const NEXT: Record<PickState, PickState> = { variable: 'fixed', fixed: 'excluded', excluded: 'variable' };

export function nextPickState(s: PickState): PickState {
  return NEXT[s];
}

/** 3-state pick grid with roving tabindex and arrow-key navigation. */
export function PickGrid({
  label,
  min,
  size,
  zeroPad,
  cols,
  states,
  onChange,
  bonus,
  heat,
  fmt,
  disabledSet,
  cycle,
  tags,
}: {
  label: string;
  min: number;
  size: number;
  zeroPad?: number;
  cols: number;
  states: Record<number, PickState>;
  onChange: (value: number, next: PickState) => void;
  bonus?: boolean;
  heat?: { level: (v: number) => 0 | 1 | 2; sub: (v: number) => string } | null;
  fmt: Formatter;
  disabledSet?: Set<number>;
  /** Allowed states in click order (default: variable, fixed, excluded). */
  cycle?: PickState[];
  tags?: Partial<Record<PickState, string>>;
}) {
  const { t } = useTranslation();
  const [focus, setFocus] = useState(0);
  const refs = useRef<(HTMLButtonElement | null)[]>([]);
  const move = (i: number) => {
    const j = Math.min(size - 1, Math.max(0, i));
    setFocus(j);
    refs.current[j]?.focus();
  };
  const onKey = (e: KeyboardEvent, i: number) => {
    const rtl = typeof document !== 'undefined' && document.documentElement.dir === 'rtl';
    const k = e.key;
    const dx = k === 'ArrowRight' ? (rtl ? -1 : 1) : k === 'ArrowLeft' ? (rtl ? 1 : -1) : 0;
    if (dx) move(i + dx);
    else if (k === 'ArrowDown') move(i + cols);
    else if (k === 'ArrowUp') move(i - cols);
    else if (k === 'Home') move(0);
    else if (k === 'End') move(size - 1);
    else return;
    e.preventDefault();
  };
  const cells = useMemo(() => Array.from({ length: size }, (_, i) => min + i), [min, size]);
  const tagOf = (s: PickState) => tags?.[s] ?? (s === 'fixed' ? t('xray.state.fixed') : s === 'excluded' ? t('xray.state.excluded') : '');
  const nextOf = (s: PickState): PickState => (cycle ? (cycle[(cycle.indexOf(s) + 1) % cycle.length] ?? 'variable') : nextPickState(s));
  return (
    <div role="group" aria-label={label}>
      <div className={css.pickGrid} style={{ ['--cols' as string]: cols }}>
        {cells.map((v, i) => {
          const s = states[v] ?? 'variable';
          const cls = [css.pick, bonus ? css.pickBonus : '', s === 'fixed' ? css.pickFixed : '', s === 'excluded' ? css.pickExcluded : '', !bonus && heat ? css[`heat${heat.level(v)}`] : '']
            .filter(Boolean)
            .join(' ');
          const text = zeroPad ? String(v).padStart(zeroPad, '0') : fmt.n(v);
          return (
            <button
              key={v}
              ref={(el) => {
                refs.current[i] = el;
              }}
              type="button"
              className={cls}
              tabIndex={i === focus ? 0 : -1}
              disabled={disabledSet?.has(v)}
              aria-label={`${text}, ${t(`xray.stateLong.${s}`)}`}
              onFocus={() => setFocus(i)}
              onKeyDown={(e) => onKey(e, i)}
              onClick={() => onChange(v, nextOf(s))}
            >
              {heat && !bonus ? <span className={css.sub}>{heat.sub(v)}</span> : null}
              <span>{s === 'excluded' ? `×${text}` : text}</span>
              {s !== 'variable' ? <span className={css.pickTag}>{tagOf(s)}</span> : null}
            </button>
          );
        })}
      </div>
    </div>
  );
}

export function tierKeyLabel(key: string, t: (k: string) => string): string {
  const [m, b, c] = key.split('+');
  return `${m} ${t('everWon.mainHits')}${b && b !== '0' ? ` + ${b} ${t('everWon.bonusHits')}` : ''}${c && c !== '0' ? ' + ✓' : ''}`;
}

/** Paper sizes the print stylesheet supports. */
export type Paper = 'a4' | 'letter';

/** Hard cap of slips per print job. The slip sheet states the cap when it applies. */
export const MAX_SLIPS = 200;

/** US English prints on Letter paper. Every other locale prints on A4. */
export function paperForLocale(locale: string | undefined): Paper {
  return locale === 'en-US' ? 'letter' : 'a4';
}

/** Unknown values fall back to A4. */
export function normalizePaper(x: unknown): Paper {
  return x === 'letter' ? 'letter' : 'a4';
}

/** The `@page` rule for a paper size. The injected `<style>` owns the page size. */
export function pageRule(paper: Paper): string {
  return `@page { size: ${paper === 'letter' ? 'Letter' : 'A4'}; margin: 12mm; }`;
}

export interface SlipMeta {
  /** Game slug, for example `us/powerball`. */
  slug?: string;
  /** Next contest id (`lastContestId + 1`). The contest line is omitted without it. */
  nextContestId?: number;
  /** Formatted real cost of each ticket (same order as `tickets`). */
  costs?: string[];
}

/**
 * Plain-paper cut-out slips (A4 or Letter). Visible only in print.
 * One dashed slip per ticket: fixed square cells, marks by border and weight (no background graphics).
 */
export function PrintSlips({
  tickets,
  rules,
  title,
  paper,
  meta,
}: {
  tickets: Ticket[];
  rules: DrawRulesV1;
  title: string;
  paper?: Paper;
  meta?: SlipMeta;
}) {
  const { t } = useTranslation();
  if (!tickets.length) return null;
  const pools = [rules.mainPool, ...rules.bonusPools];
  const shown = tickets.slice(0, MAX_SLIPS);
  const total = tickets.length;
  return (
    <div className="print-only" aria-hidden="true" data-testid="print-slips" data-paper={normalizePaper(paper)}>
      <style>{pageRule(normalizePaper(paper))}</style>
      <div className={css.slips}>
        {shown.map((tk, ti) => (
          <div key={ti} className={css.slip} data-testid="print-slip">
            <div className={css.slipHead}>
              <strong>{title}</strong>
              {meta?.slug ? <span className={css.slipSlug}>{meta.slug}</span> : null}
            </div>
            <div className={css.slipMeta}>
              <span>{t('print.ticketOf', { n: ti + 1, total })}</span>
              {meta?.costs?.[ti] ? <span>{t('print.price', { cost: meta.costs[ti] })}</span> : null}
              {meta?.nextContestId != null ? <span>{t('print.next', { id: meta.nextContestId })}</span> : null}
            </div>
            {pools.map((p, pi) => {
              const size = p.max - p.min + 1;
              const on = new Set(tk.pools[pi] ?? []);
              return (
                <div key={pi} className={css.slipPool}>
                  <div className={css.slipGrid} style={{ ['--cols' as string]: Math.min(pi === 0 ? rules.boardCols : size, 10) }}>
                    {Array.from({ length: size }, (_, i) => p.min + i).map((v) => (
                      <span key={v} className={`${css.slipCell} ${on.has(v) ? css.slipCellOn : ''}`}>
                        {p.zeroPad ? String(v).padStart(p.zeroPad, '0') : v}
                      </span>
                    ))}
                  </div>
                </div>
              );
            })}
            {rules.categoricalPools.map((cp) => (
              <div key={cp.id} className={css.slipPool}>
                <div className={css.slipGrid} style={{ ['--cols' as string]: Math.min(cp.values.length, 10) }}>
                  {cp.values.map((v) => (
                    <span key={v.code} className={`${css.slipCell} ${Number(tk.attributes?.[cp.id]) === v.code ? css.slipCellOn : ''}`}>
                      {v.code}
                    </span>
                  ))}
                </div>
              </div>
            ))}
            <div className={css.slipFoot}>{t('print.mark')}</div>
          </div>
        ))}
      </div>
      {total > shown.length ? (
        <p className={css.slipNote} data-testid="print-truncated">
          {t('print.truncated', { shown: shown.length, total })}
        </p>
      ) : null}
    </div>
  );
}

/**
 * `PrintSlips` bound to the current game: locale paper default, real ticket cost and next contest id.
 * The element is memoized, so context updates that leave tickets, rules, paper and locale alone
 * (worker progress, for example) do not rebuild up to 200 hidden slips.
 */
export function GameSlips({ paper }: { paper?: Paper }) {
  const { rules, fmt, tickets, game, locale } = useGame();
  const nextContestId = game ? game.lastContestId + 1 : undefined;
  return useMemo(() => {
    const costs = tickets.slice(0, MAX_SLIPS).map((tk) => fmt.cur(ticketPrice(rules, tk)));
    const meta: SlipMeta = { slug: rules.slug, costs, ...(nextContestId != null ? { nextContestId } : {}) };
    return <PrintSlips tickets={tickets} rules={rules} title={rules.displayName} paper={paper ?? paperForLocale(locale)} meta={meta} />;
  }, [tickets, rules, fmt, nextContestId, paper, locale]);
}
