import { useEffect, useMemo, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { canMirror, mirrorTicket, type Ticket } from '../../contracts';
import { encodeUrlPack } from '../../storage';
import type { GenResult } from '../../engine/generate';
import type { DiverseRank, RankResult, Msg } from '../../engine/rank';
import type { ParamsMap, ResultMap } from '../../worker/protocol';
import { useGame } from '../GameContext';
import { Ball, Card, HonestyNotice, PickGrid, PrintSlips, RangeSlider, isRecommendKey, type PickState } from '../components';
import { useOdds } from './hooks';
import css from '../ui.module.css';

type FilterKey = 'sum' | 'odd' | 'span' | 'ac' | 'consecutive' | 'repeats' | 'digit';
const FILTERS: FilterKey[] = ['sum', 'odd', 'span', 'ac', 'consecutive', 'repeats', 'digit'];

/** Candidates drawn per kept ticket, so the diversity pruning has room to choose. */
export const OVERSAMPLE = 5;
export const MAX_CANDIDATES = 200;

/** Default overlap limit: prune tickets that share about three quarters of their numbers. */
export const defaultMaxShared = (pickCount: number) => Math.min(pickCount, Math.max(2, Math.round(pickCount * 0.75)));

/** Fixed numbers sit in every ticket, so the limit must stay above their count or the set collapses to one ticket. */
export const effectiveMaxShared = (wanted: number, fixedCount: number) => Math.max(wanted, fixedCount + 1);

/** The two calls `runGenerate` makes. `RpcClient` satisfies it; a test can pass a stub. */
export interface GenerateRpc {
  call<K extends 'GENERATE' | 'RANK'>(kind: K, params: ParamsMap[K]): { promise: Promise<ResultMap[K]> };
}

export interface GenerateOutcome {
  res: GenResult;
  /** The diverse Top-N, in rank order. */
  tickets: Ticket[];
  /** One entry per kept ticket, aligned with `tickets`. */
  ranks: DiverseRank[];
  /** Number of candidates drawn before pruning. */
  candidates: number;
}

/**
 * Draw `count * OVERSAMPLE` candidates (at most `MAX_CANDIDATES`), then ask `RANK` for a diverse Top-N.
 * With no candidate it skips `RANK` and returns empty lists.
 */
export async function runGenerate(
  rpc: GenerateRpc,
  input: { gen: Omit<ParamsMap['GENERATE'], 'count'>; count: number; sharedLimit: number },
): Promise<GenerateOutcome> {
  const { gen, count, sharedLimit } = input;
  const res = await rpc.call('GENERATE', { ...gen, count: Math.min(MAX_CANDIDATES, count * OVERSAMPLE) }).promise;
  if (!res.tickets.length) return { res, tickets: [], ranks: [], candidates: 0 };
  const ranks = (await rpc.call('RANK', { tickets: res.tickets, diversity: { maxShared: sharedLimit, topN: count } }).promise) as DiverseRank[];
  return { res, tickets: ranks.map((r) => res.tickets[r.index]!), ranks, candidates: res.tickets.length };
}

export function useStates() {
  const [states, setStates] = useState<Record<number, PickState>>({});
  const set = (v: number, s: PickState) => setStates((cur) => ({ ...cur, [v]: s }));
  const list = (st: PickState) => Object.entries(states).filter(([, s]) => s === st).map(([v]) => Number(v)).sort((a, b) => a - b);
  return { states, set, list, reset: () => setStates({}) };
}

export default function XRay() {
  const { t } = useTranslation();
  const g = useGame();
  const { rules, analysis: a, fmt, rpc } = g;
  const odds = useOdds();
  const main = useStates();
  const bonus = [useStates(), useStates(), useStates()].slice(0, rules.bonusPools.length);
  const [pickCount, setPickCount] = useState(rules.mainPool.minPick);
  const [count, setCount] = useState(5);
  const [seed, setSeed] = useState(2026);
  const [category, setCategory] = useState<Record<string, number>>({});
  const [bounds, setBounds] = useState<Partial<Record<FilterKey, [number, number]>>>({});
  const [enabled, setEnabled] = useState<Partial<Record<FilterKey, boolean>>>({});
  const [result, setResult] = useState<GenResult | null>(null);
  const [ranks, setRanks] = useState<RankResult[]>([]);
  const [candidates, setCandidates] = useState(0);
  const [maxSharedInput, setMaxSharedInput] = useState<number | null>(null);
  const [heat, setHeat] = useState(false);
  const [msg, setMsg] = useState('');
  const genSeqRef = useRef(0);
  const d = rules.mainPool.drawCount;
  const canRecommend = pickCount === d;
  const size = a?.pools[0]?.size ?? rules.mainPool.max - rules.mainPool.min + 1;

  useEffect(() => {
    genSeqRef.current++;
    setPickCount(rules.mainPool.minPick);
    setMaxSharedInput(null);
    setBounds({});
    setEnabled({});
    setResult(null);
    setRanks([]);
    setCandidates(0);
  }, [rules.slug, rules.mainPool.minPick]);

  const domain = (k: FilterKey): [number, number] => {
    const h = a?.hist[k];
    return h ? [h.lo, h.hi] : [0, d];
  };
  const fixedCount = main.list('fixed').length;
  const avail = Math.max(0, size - main.list('excluded').length);
  // keep default above the pigeonhole overlap floor (e.g. Lotofacil 20/25), and re-clamp stored values to pickCount
  const defaultShared = Math.min(pickCount, Math.max(defaultMaxShared(pickCount), 2 * pickCount - avail + 1));
  const wantedShared = Math.max(1, Math.min(pickCount, maxSharedInput ?? defaultShared));
  const sharedLimit = effectiveMaxShared(wantedShared, Math.min(fixedCount, pickCount));
  const recommend = () => {
    if (!a || !canRecommend || a.observations === 0) return;
    const nb: Partial<Record<FilterKey, [number, number]>> = {};
    const en: Partial<Record<FilterKey, boolean>> = {};
    for (const k of FILTERS) {
      if (k === 'repeats' && a.observations < 2) continue;
      if (!Number.isFinite(a.bands[k].p10) || !Number.isFinite(a.bands[k].p90)) continue;
      nb[k] = [Math.floor(a.bands[k].p10), Math.ceil(a.bands[k].p90)];
      en[k] = true;
    }
    setBounds(nb);
    setEnabled(en);
  };

  // the `r` shortcut must see the latest closure without re-binding the window listener on every render
  const recommendRef = useRef({ run: recommend, ready: false });
  recommendRef.current = { run: recommend, ready: !!a && a.observations > 0 && canRecommend };
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.defaultPrevented || e.isComposing || document.querySelector('dialog[open]')) return;
      if (!recommendRef.current.ready || !isRecommendKey(e)) return;
      e.preventDefault();
      recommendRef.current.run();
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const filters = useMemo(() => {
    const f: Partial<Record<FilterKey, [number, number]>> = {};
    for (const k of FILTERS) if (enabled[k] && bounds[k]) f[k] = bounds[k];
    return f;
  }, [enabled, bounds]);

  const generate = async () => {
    if (!rpc) return;
    const seq = ++genSeqRef.current;
    setMsg('');
    const bonusFixed = bonus.map((b) => b.list('fixed'));
    const bonusExcluded = bonus.map((b) => b.list('excluded'));
    const attributes = Object.keys(category).length ? category : undefined;
    try {
      const out = await runGenerate(rpc, {
        gen: { pickCount, fixed: main.list('fixed'), excluded: main.list('excluded'), bonusFixed, bonusExcluded, filters, seed, attributes },
        count,
        sharedLimit,
      });
      if (seq !== genSeqRef.current) return;
      setResult(out.res);
      setRanks(out.ranks);
      setCandidates(out.candidates);
      g.setTickets(out.tickets);
    } catch (e) {
      if (seq !== genSeqRef.current) return;
      const code = (e as { code?: string }).code;
      if (code !== 'CANCELLED' && code !== 'SUPERSEDED') setMsg(String(e));
    }
  };

  const share = async () => {
    const pack = encodeUrlPack({ v: 1, slug: rules.slug, tickets: g.tickets });
    if (!pack.ok) {
      setMsg(pack.reason === 'TOO_LARGE' ? t('xray.tooLarge') : 'PII');
      return;
    }
    const url = `${window.location.origin}${window.location.pathname}${pack.hash}`;
    try {
      await navigator.clipboard.writeText(url);
      setMsg(t('xray.copied'));
    } catch {
      window.location.hash = pack.hash;
    }
  };
  const save = async () => {
    if (!g.storage) return;
    await g.storage.putPreset({ id: crypto.randomUUID(), kind: 'ticket', gameSlug: rules.slug, name: `${rules.displayName} ${g.tickets.length}`, data: { tickets: g.tickets } });
    setMsg(t('xray.saved'));
  };

  const heatCfg = useMemo(() => {
    if (!heat || !a) return null;
    const m = a.pools[0]!;
    const sorted = [...m.freq].sort((x, y) => x - y);
    const q1 = sorted[Math.floor(sorted.length / 3)] ?? 0;
    const q2 = sorted[Math.floor((2 * sorted.length) / 3)] ?? 0;
    return {
      level: (v: number): 0 | 1 | 2 => ((m.freq[v - m.min] ?? 0) <= q1 ? 0 : (m.freq[v - m.min] ?? 0) <= q2 ? 1 : 2),
      sub: (v: number) => `Z${fmt.n(m.delayZ[v - m.min] ?? 0, { maximumFractionDigits: 1, signDisplay: 'exceptZero' })}`,
    };
  }, [heat, a, fmt]);

  const oddsRow = odds?.find((r) => r.picks === pickCount) ?? odds?.[0];
  const zeroPad = rules.mainPool.zeroPad;
  const msgText = (m: Msg, kind: 'reasons' | 'warnings') => t(`xray.${kind}.${m.key}`, m.params ?? {});

  return (
    <>
      <Card title={t('xray.title')}>
        <p className={css.muted}>{t('xray.intro')}</p>
        <HonestyNotice kind="equal" />
        <div className={css.label}>{t('xray.mainPool')}</div>
        <PickGrid label={t('xray.mainPool')} min={rules.mainPool.min} size={size} zeroPad={zeroPad} cols={rules.boardCols} states={main.states} onChange={main.set} heat={heatCfg} fmt={fmt} />
        <label className={css.row}>
          <input type="checkbox" checked={heat} onChange={(e) => setHeat(e.target.checked)} /> {t('xray.heat')}
        </label>
        {rules.bonusPools.map((bp, i) => {
          const bsize = a?.pools[i + 1]?.size ?? bp.max - bp.min + 1;
          return (
            <div key={bp.id} className={css.tray}>
              <div className={css.label}>{t('xray.bonusPool')} · {t(bp.labelKey, { defaultValue: bp.id })}</div>
              <PickGrid label={bp.id} min={bp.min} size={bsize} cols={Math.min(bsize, 12)} states={bonus[i]!.states} onChange={bonus[i]!.set} bonus fmt={fmt} />
            </div>
          );
        })}
        {rules.categoricalPools.map((cp) => (
          <div key={cp.id} className={css.tray}>
            <div className={css.label}>{t('xray.category')}</div>
            <div className={css.row} role="group" aria-label={t('xray.category')}>
              {cp.values.map((v) => (
                <button key={v.code} type="button" className={`${css.btn} ${category[cp.id] === v.code ? css.btnPrimary : ''}`} aria-pressed={category[cp.id] === v.code} onClick={() => setCategory((c) => ({ ...c, [cp.id]: v.code }))}>
                  {t(v.i18nKey)}
                </button>
              ))}
            </div>
          </div>
        ))}
      </Card>

      <Card title={t('xray.filters')} actions={
        <button type="button" className={css.btn} disabled={!canRecommend || !a || a.observations === 0} onClick={recommend} aria-keyshortcuts="r">
          {t('xray.recommended')}
        </button>
      }>
        <HonestyNotice kind="equal" />
        {!canRecommend ? <p className={`${css.small} ${css.muted}`}>{t('xray.recommendedNA', { n: d })}</p> : a && a.observations > 0 ? <p className={`${css.small} ${css.muted}`}>{t('xray.recommendedKey')}</p> : null}
        <div className={css.grid}>
          {FILTERS.map((k) => {
            const h = a?.hist[k];
            if (!h) return null;
            const [lo, hi] = domain(k);
            const raw = bounds[k] ?? [lo, hi];
            const b0 = Math.max(lo, Math.min(hi, raw[0]));
            const bnd: [number, number] = [b0, Math.max(b0, Math.min(hi, raw[1]))];
            const integer = k === 'odd' || k === 'ac' || k === 'consecutive' || k === 'repeats';
            const w = integer ? 1 : (h.hi - h.lo + 1) / h.bins.length;
            const labels = h.bins.map((_, i) => fmt.n(integer ? h.lo + i : Math.round(h.lo + i * w)));
            const name = t(`dash.${k}`);
            const hasRec = Number.isFinite(a.bands[k].p10) && Number.isFinite(a.bands[k].p90);
            const rec: [number, number] | null = hasRec ? [Math.floor(a.bands[k].p10), Math.ceil(a.bands[k].p90)] : null;
            const selected = enabled[k] ? h.bins.flatMap((_, i) => (h.lo + (i + 1) * w > bnd[0] && h.lo + i * w <= bnd[1] ? [i] : [])) : undefined;
            return (
              <div key={k} className={css.panel}>
                <label className={css.row}>
                  <input type="checkbox" checked={!!enabled[k]} onChange={(e) => { setEnabled((x) => ({ ...x, [k]: e.target.checked })); setBounds((b) => ({ ...b, [k]: b[k] ?? [lo, hi] })); }} />
                  <strong>{name}</strong>
                </label>
                <RangeSlider
                  title={name}
                  desc={rec ? t('chart.band', { lo: fmt.n(rec[0]), hi: fmt.n(rec[1]) }) : name}
                  labels={labels}
                  values={h.bins}
                  fmt={fmt}
                  lo={lo}
                  hi={hi}
                  value={[bnd[0], bnd[1]]}
                  band={rec ? [(rec[0] - h.lo) / w, (rec[1] + 1 - h.lo) / w] : undefined}
                  highlight={selected}
                  minLabel={t('xray.rangeMin', { name })}
                  maxLabel={t('xray.rangeMax', { name })}
                  onChange={(next) => {
                    setBounds((b) => ({ ...b, [k]: next }));
                    setEnabled((x) => ({ ...x, [k]: true }));
                  }}
                />
                <span className={`${css.num} ${css.small}`}>{fmt.n(bnd[0])}–{fmt.n(bnd[1])}</span>
              </div>
            );
          })}
        </div>
        <div className={css.row}>
          <label className={css.field}>
            <span className={css.label}>{t('xray.picks')}</span>
            <input className={css.input} type="number" min={rules.mainPool.minPick} max={rules.mainPool.maxPick} value={pickCount} onChange={(e) => setPickCount(Math.max(rules.mainPool.minPick, Math.min(rules.mainPool.maxPick, Number(e.target.value) || rules.mainPool.minPick)))} />
          </label>
          <label className={css.field}>
            <span className={css.label}>{t('xray.count')}</span>
            <input className={css.input} type="number" min={1} max={50} value={count} onChange={(e) => setCount(Math.max(1, Math.min(50, Number(e.target.value) || 1)))} />
          </label>
          <label className={css.field}>
            <span className={css.label}>{t('xray.maxShared')}</span>
            <input className={css.input} type="number" min={1} max={pickCount} value={wantedShared} aria-describedby="xray-maxshared-help" onChange={(e) => setMaxSharedInput(Math.max(1, Math.min(pickCount, Math.trunc(Number(e.target.value)) || 1)))} />
          </label>
          <label className={css.field}>
            <span className={css.label}>{t('xray.seed')}</span>
            <input className={css.input} type="number" value={seed} onChange={(e) => setSeed(Number(e.target.value) || 0)} />
          </label>
          <button type="button" className={`${css.btn} ${css.btnPrimary}`} onClick={generate} disabled={!rpc || !g.workerRev}>
            {t('xray.generate')}
          </button>
          <button type="button" className={css.btn} onClick={() => { setBounds({}); setEnabled({}); }}>{t('xray.relax')}</button>
        </div>
        <p id="xray-maxshared-help" className={`${css.small} ${css.muted}`}>
          {t('xray.maxSharedHelp')}
          {sharedLimit !== wantedShared ? <> <span data-testid="maxshared-clamp">{t('xray.maxSharedClamp', { n: sharedLimit })}</span></> : null}
        </p>
        {result ? <p className={`${css.small} ${css.muted}`}>{t('xray.survive', { pct: fmt.pct(result.survivalRate, 1) })}</p> : null}
        {candidates > 0 && g.tickets.length ? <p className={`${css.small} ${css.muted}`} data-testid="diverse-note">{t('xray.diverseNote', { kept: fmt.n(g.tickets.length), total: fmt.n(candidates) })}</p> : null}
        {result?.invalid ? <p role="alert">{t(`xray.${result.invalid}`)}</p> : null}
        {result && !result.tickets.length && !result.invalid ? (
          <div className={`${css.banner} ${css.bannerStale}`} role="status">
            {t('xray.allPruned')}
            <button type="button" className={css.btn} onClick={() => { setBounds({}); setEnabled({}); }}>{t('xray.relax')}</button>
          </div>
        ) : null}
        {msg ? <p role="status">{msg}</p> : null}
      </Card>

      {g.tickets.map((tk: Ticket, i) => {
        const r = ranks[i];
        return (
          <article key={i} className={css.xray} aria-label={`${t('print.ticket', { n: i + 1 })}`}>
            <div className={css.row} style={{ justifyContent: 'space-between' }}>
              <strong>{rules.displayName}</strong>
              <span className={css.pill}>{rules.jurisdiction.toUpperCase()} · {rules.mainPool.drawCount}/{size}</span>
            </div>
            <div className={css.balls}>
              {tk.pools[0]!.map((v) => (
                <Ball key={v} value={v} pad={zeroPad} fmt={fmt} tag={v % 2 === 0 ? 'EVN' : 'ODD'} />
              ))}
              {tk.pools.slice(1).flatMap((p, pi) => p.map((v) => <Ball key={`b${pi}-${v}`} value={v} bonus fmt={fmt} tag="★" />))}
              {tk.attributes ? Object.values(tk.attributes).map((v, ai) => <span key={ai} className={css.pill}>{t(`months.${v}`, { defaultValue: String(v) })}</span>) : null}
            </div>
            <div className={css.strip}>
              {r?.applicable && r.pillars ? (
                <>
                  <div className={css.tile}><div className={css.label}>{t('xray.score')}</div><strong className={css.num}>{fmt.n(r.score ?? 0, { maximumFractionDigits: 0 })}/100</strong></div>
                  {(['cycle', 'repetition', 'delay', 'structure'] as const).map((p) => (
                    <div key={p} className={css.tile}><div className={css.label}>{t(`xray.pillar.${p}`)}</div><span className={css.num}>{fmt.n(r.pillars![p] * 100, { maximumFractionDigits: 0 })}</span></div>
                  ))}
                </>
              ) : r ? (
                <div className={css.tile}>{r.warnings.map((w) => msgText(w, 'warnings')).join(' ')}</div>
              ) : null}
            </div>
            {r?.applicable ? (
              <ul className={`${css.small} ${css.muted}`}>
                {r.reasons.map((m, j) => <li key={`r${j}`}>✓ {msgText(m, 'reasons')}</li>)}
                {r.warnings.map((m, j) => <li key={`w${j}`}>! {msgText(m, 'warnings')}</li>)}
              </ul>
            ) : null}
            <span className={`${css.small} ${css.muted}`}>{t('xray.scoreNote')}</span>
          </article>
        );
      })}

      {oddsRow ? (
        <Card>
          <p className={css.num}>{t('xray.oddsFooter', { odds: fmt.int(oddsRow.jackpot.oneIn) })}</p>
        </Card>
      ) : null}

      {g.tickets.length ? (
        <div className={css.row}>
          <button type="button" className={css.btn} onClick={save}>{t('xray.save')}</button>
          <button type="button" className={css.btn} onClick={share}>{t('xray.share')}</button>
          <button type="button" className={css.btn} onClick={() => g.setView('ever-won')}>{t('xray.checkHistory')}</button>
          <button type="button" className={css.btn} onClick={() => g.setView('wheels')}>{t('xray.wheelThese')}</button>
          <button type="button" className={css.btn} onClick={() => window.print()}>{t('vault.print')}</button>
          {canMirror(rules) ? (
            <button
              type="button"
              className={css.btn}
              onClick={() => {
                g.setTickets([...g.tickets, ...g.tickets.map((tk) => mirrorTicket(rules, tk))]);
                setRanks((rs) => [...rs, ...rs]);
                setCandidates(0);
              }}
            >
              {t('xray.mirror')}
            </button>
          ) : null}
        </div>
      ) : null}
      {canMirror(rules) && g.tickets.length ? <p className={`${css.small} ${css.muted}`}>{t('xray.mirrorNote')}</p> : null}
      <PrintSlips tickets={g.tickets} rules={rules} title={rules.displayName} />
    </>
  );
}
