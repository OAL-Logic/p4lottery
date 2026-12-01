import { useId, useMemo, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import type { DrawRulesV1, Ticket } from '../contracts';
import type { Formatter } from '../i18n';
import css from './ui.module.css';

export function Ball({ value, bonus, tag, pad = 0, fmt }: { value: number; bonus?: boolean; tag?: string; pad?: number; fmt?: Formatter }) {
  const text = pad ? String(value).padStart(pad, '0') : fmt ? fmt.n(value) : String(value);
  return (
    <span className={css.ballWrap}>
      <span className={`${css.ball} ${bonus ? css.ballBonus : ''}`}>{text}</span>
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

export function Progress({ fraction, onCancel, label }: { fraction: number; onCancel?: () => void; label?: string }) {
  const { t } = useTranslation();
  const pct = Math.round(Math.min(1, Math.max(0, fraction)) * 100);
  return (
    <div className={css.progress} role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={pct} aria-label={label ?? 'Progress'}>
      <div className={css.track}>
        <div className={css.fill} style={{ inlineSize: `${pct}%` }} />
      </div>
      <span className={css.num}>{pct}%</span>
      {onCancel ? (
        <button type="button" className={css.btn} onClick={onCancel}>
          {t('dash.cancel')}
        </button>
      ) : null}
    </div>
  );
}

/** Accessible inline SVG chart wrapper with a keyboard-accessible data table toggle. */
function ChartFrame({
  title,
  desc,
  head,
  rows,
  children,
}: {
  title: string;
  desc: string;
  head: [string, string];
  rows: [string, string][];
  children: ReactNode;
}) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const id = useId();
  return (
    <figure style={{ margin: 0 }}>
      <div role="img" aria-labelledby={`${id}-t`} aria-describedby={`${id}-d`}>
        <span id={`${id}-t`} className="sr-only">
          {title}
        </span>
        <span id={`${id}-d`} className="sr-only">
          {desc}
        </span>
        {children}
      </div>
      <button type="button" className={css.btn} style={{ minBlockSize: 28, padding: '2px 10px', fontSize: 12 }} aria-expanded={open} aria-controls={`${id}-tbl`} onClick={() => setOpen(!open)}>
        {open ? t('chart.hideTable') : t('chart.viewTable')}
      </button>
      {open ? (
        <div className={css.scroll} id={`${id}-tbl`}>
          <table className={css.table}>
            <caption className="sr-only">{title}</caption>
            <thead>
              <tr>
                <th scope="col">{head[0]}</th>
                <th scope="col" className={css.num + ' r'}>
                  {head[1]}
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map(([a, b]) => (
                <tr key={a}>
                  <td>{a}</td>
                  <td className="r num" style={{ textAlign: 'end' }}>
                    {b}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </figure>
  );
}

export function BarChart({
  title,
  desc,
  labels,
  values,
  fmt,
  band,
  highlight,
  head,
  height = 130,
}: {
  title: string;
  desc: string;
  labels: string[];
  values: number[];
  fmt: Formatter;
  /** Band in bar-index units (fractional allowed). */
  band?: [number, number];
  highlight?: number[];
  head?: [string, string];
  height?: number;
}) {
  const { t } = useTranslation();
  const n = values.length;
  const max = Math.max(1, ...values);
  const W = Math.max(320, n * 14);
  const H = height;
  const pad = { l: 4, r: 4, t: 8, b: 22 };
  const bw = (W - pad.l - pad.r) / Math.max(1, n);
  const step = Math.max(1, Math.ceil(n / 12));
  const hl = new Set(highlight ?? []);
  return (
    <ChartFrame
      title={title}
      desc={desc}
      head={head ?? [t('chart.number'), t('chart.count')]}
      rows={labels.map((l, i) => [l, fmt.n(values[i] ?? 0)])}
    >
      <svg className={css.chart} viewBox={`0 0 ${W} ${H}`} focusable="false">
        <title>{title}</title>
        <desc>{desc}</desc>
        <line className={css.gridLine} x1={pad.l} x2={W - pad.r} y1={H - pad.b} y2={H - pad.b} />
        <line className={css.gridLine} x1={pad.l} x2={W - pad.r} y1={pad.t} y2={pad.t} />
        {band ? (
          <>
            <rect className={css.band} x={pad.l + band[0] * bw} y={pad.t} width={Math.max(2, (band[1] - band[0]) * bw)} height={H - pad.b - pad.t} />
            <line className={css.bandEdge} x1={pad.l + band[0] * bw} x2={pad.l + band[0] * bw} y1={pad.t} y2={H - pad.b} />
            <line className={css.bandEdge} x1={pad.l + band[1] * bw} x2={pad.l + band[1] * bw} y1={pad.t} y2={H - pad.b} />
          </>
        ) : null}
        {values.map((v, i) => {
          const h = ((H - pad.b - pad.t) * v) / max;
          return <rect key={i} className={hl.has(i) ? css.barHi : css.barFill} x={pad.l + i * bw + 1} y={H - pad.b - h} width={Math.max(1, bw - 2)} height={h} />;
        })}
        {labels.map((l, i) =>
          i % step === 0 ? (
            <text key={i} className={css.axis} x={pad.l + i * bw + bw / 2} y={H - 8} textAnchor="middle">
              {l}
            </text>
          ) : null,
        )}
        <text className={css.axis} x={W - pad.r} y={pad.t + 8} textAnchor="end">
          {fmt.n(max)}
        </text>
      </svg>
    </ChartFrame>
  );
}

export function LineChart({
  title,
  desc,
  points,
  reference,
  fmt,
  head,
}: {
  title: string;
  desc: string;
  points: { x: number; y: number }[];
  reference?: number;
  fmt: Formatter;
  head: [string, string];
}) {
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
  const rows = points.filter((_, i) => i % Math.max(1, Math.ceil(points.length / 10)) === 0).map((p): [string, string] => [fmt.n(p.x), fmt.n(p.y, { maximumFractionDigits: 4 })]);
  return (
    <ChartFrame title={title} desc={desc} head={head} rows={rows}>
      <svg className={css.chart} viewBox={`0 0 ${W} ${H}`} focusable="false">
        <title>{title}</title>
        <desc>{desc}</desc>
        <line className={css.gridLine} x1={pad.l} x2={W - pad.r} y1={H - pad.b} y2={H - pad.b} />
        {reference !== undefined ? <line className={css.refLine} x1={pad.l} x2={W - pad.r} y1={Y(reference)} y2={Y(reference)} /> : null}
        <path className={css.lineStroke} d={d} />
        <text className={css.axis} x={pad.l - 4} y={Y(hi) + 8} textAnchor="end">
          {fmt.n(hi, { maximumFractionDigits: 3 })}
        </text>
        <text className={css.axis} x={pad.l - 4} y={Y(lo)} textAnchor="end">
          {fmt.n(lo, { maximumFractionDigits: 3 })}
        </text>
        <text className={css.axis} x={W - pad.r} y={H - 6} textAnchor="end">
          {fmt.n(xMax)}
        </text>
      </svg>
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

/** Plain-paper A4 cut-out slips. Visible only in print. */
export function PrintSlips({ tickets, rules, title }: { tickets: Ticket[]; rules: DrawRulesV1; title: string }) {
  const { t } = useTranslation();
  if (!tickets.length) return null;
  const pools = [rules.mainPool, ...rules.bonusPools];
  return (
    <div className={`print-only ${css.slips}`} aria-hidden="true" data-testid="print-slips">
      {tickets.slice(0, 40).map((tk, ti) => (
        <div key={ti} className={css.slip}>
          <strong>{title}</strong>
          <div>{t('print.ticket', { n: ti + 1 })}</div>
          {pools.map((p, pi) => {
            const size = p.max - p.min + 1;
            const on = new Set(tk.pools[pi] ?? []);
            return (
              <div key={pi} style={{ marginBlockStart: '2mm' }}>
                <div className={css.slipGrid} style={{ ['--cols' as string]: pi === 0 ? rules.boardCols : Math.min(size, 10) }}>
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
            <div key={cp.id} style={{ marginBlockStart: '2mm' }}>
              {cp.values.map((v) => (
                <span key={v.code} className={`${css.slipCell} ${Number(tk.attributes?.[cp.id]) === v.code ? css.slipCellOn : ''}`} style={{ display: 'inline-block', minInlineSize: '7mm', marginInlineEnd: '1mm' }}>
                  {v.code}
                </span>
              ))}
            </div>
          ))}
          <div style={{ fontSize: '8pt', marginBlockStart: '2mm' }}>{t('print.mark')}</div>
        </div>
      ))}
    </div>
  );
}
