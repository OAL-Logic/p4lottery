import { useCallback, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { Ticket, VaultPreset } from '../../contracts';
import { P4Storage, SchemaError, checkAliases, currencyFractionDigits, encodeUrlPack, normalizeShares, splitSheet, ticketBets } from '../../storage';
import { useGame } from '../GameContext';
import { Card, GameSlips, normalizePaper, paperForLocale, type Paper } from '../components';
import css from '../ui.module.css';

/** Delay before the object URL is released. Safari can need seconds to start the download. */
export const REVOKE_DELAY_MS = 40_000;

/**
 * Safari-safe download: the anchor is attached to the DOM, clicked, then removed.
 * The object URL is revoked after a delay, never on the same tick as the click.
 */
export function saveBlob(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  a.style.display = 'none';
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), REVOKE_DELAY_MS);
}

export function isIosSafari(): boolean {
  if (typeof navigator === 'undefined') return false;
  if (!/iP(hone|ad|od)/.test(navigator.userAgent)) return false;
  const standalone = (navigator as Navigator & { standalone?: boolean }).standalone === true || (typeof window !== 'undefined' && window.matchMedia?.('(display-mode: standalone)').matches);
  return !standalone;
}

interface Member {
  alias: string;
  shares: number;
}

/**
 * Highest tier (most main matches, then bonus, then categorical) with a positive count.
 * Zero-match tiers are not a best result. Returns `undefined` when nothing matches.
 */
export function bestTier(combined: Record<string, number>): string | undefined {
  const better = (a: number[], b: number[]) => {
    for (let i = 0; i < Math.max(a.length, b.length); i++) if ((a[i] ?? 0) !== (b[i] ?? 0)) return (a[i] ?? 0) > (b[i] ?? 0);
    return false;
  };
  let best: { key: string; parts: number[] } | undefined;
  for (const [key, count] of Object.entries(combined)) {
    if (!(count > 0)) continue;
    const parts = key.split('+').map(Number);
    if (parts.every((x) => !x)) continue;
    if (!best || better(parts, best.parts)) best = { key, parts };
  }
  return best?.key;
}

export function PaperLedger({
  presets,
  evals,
  onEvaluate,
  onLoad,
  onDelete,
}: {
  presets: VaultPreset[];
  evals: Record<string, string>;
  onEvaluate: (p: VaultPreset) => void;
  onLoad: (tickets: Ticket[]) => void;
  onDelete: (p: VaultPreset) => void;
}) {
  const { t } = useTranslation();
  if (!presets.length) return <p className={css.muted}>{t('vault.noTickets')}</p>;
  return (
    <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'grid', gap: 8 }}>
      {presets.map((p) => (
        <li key={p.id} className={css.panel} data-testid="ledger-row" data-kind={p.kind}>
          <div className={css.row} style={{ justifyContent: 'space-between' }}>
            <strong>{p.name}</strong>
            <span className={css.pill}>{p.kind}</span>
          </div>
          <div className={css.row}>
            {p.kind === 'paper-trade' ? <button type="button" className={css.btn} onClick={() => onEvaluate(p)}>{t('vault.evaluate')}</button> : null}
            {Array.isArray(p.data.tickets) ? <button type="button" className={css.btn} onClick={() => onLoad(p.data.tickets as Ticket[])}>{t('xray.checkHistory')}</button> : null}
            <button type="button" className={css.btn} onClick={() => onDelete(p)}>{t('vault.delete')}</button>
          </div>
          {evals[p.id] ? <p className={`${css.small} ${css.num}`} role="status" data-testid="ledger-eval">{evals[p.id]}</p> : null}
        </li>
      ))}
    </ul>
  );
}

export function SyndicateSheet({
  initialMembers,
  initialPrize = 0,
  onSaved,
}: {
  initialMembers?: Member[];
  initialPrize?: number;
  onSaved?: () => void;
}) {
  const { t } = useTranslation();
  const g = useGame();
  const { rules, fmt, storage } = g;
  const [members, setMembers] = useState<Member[]>(
    initialMembers ?? [
      { alias: 'Seat 1', shares: 1 },
      { alias: 'Seat 2', shares: 1 },
    ],
  );
  const [prize, setPrize] = useState(initialPrize);
  const digits = currencyFractionDigits(fmt.locale, rules.currency);
  const split = splitSheet({
    unitCost: rules.ticketCost,
    tickets: g.tickets.map((tk) => ticketBets(rules, tk)),
    prize,
    members,
    fractionDigits: digits,
  });
  const aliasProblem = checkAliases(members) !== 'ok';
  const addMember = () => setMembers((m) => [...m, { alias: `Seat ${m.length + 1}`, shares: 1 }]);
  const saveSheet = async () => {
    if (!storage || aliasProblem) return;
    const clean = members.map((m) => ({ alias: m.alias.trim(), shares: normalizeShares(m.shares) }));
    await storage.putPreset({
      id: crypto.randomUUID(),
      kind: 'syndicate',
      gameSlug: rules.slug,
      name: `${rules.displayName} · ${t('vault.sheetName')}`,
      data: { members: clean, ticketCost: split.totalCost, tickets: g.tickets, sharesTotal: split.totalShares },
    });
    onSaved?.();
  };

  return (
    <Card title={t('vault.syndicate')}>
      <p className={`${css.small} ${css.muted}`}>{t('vault.syndicateNote')}</p>
      {members.map((m, i) => (
        <div key={i} className={css.row} data-testid="seat-row">
          <label className={css.field}>
            <span className={css.label}>{t('vault.alias')}</span>
            <input className={css.input} maxLength={16} value={m.alias} onChange={(e) => setMembers((cur) => cur.map((x, j) => (j === i ? { ...x, alias: e.target.value } : x)))} />
          </label>
          <label className={css.field}>
            <span className={css.label}>{t('vault.shares')}</span>
            <input className={css.input} type="number" min={1} step={1} value={m.shares} onChange={(e) => setMembers((cur) => cur.map((x, j) => (j === i ? { ...x, shares: normalizeShares(e.target.value) } : x)))} />
          </label>
          <span className={css.num}>
            <span className={`${css.small} ${css.muted}`}>{t('vault.seatCost')}</span> <span data-testid="seat-cost">{fmt.cur(split.seats[i]!.cost)}</span>
          </span>
          <span className={css.num}>
            <span className={`${css.small} ${css.muted}`}>{t('vault.seatPrize')}</span> <span data-testid="seat-prize">{fmt.cur(split.seats[i]!.prize)}</span>
          </span>
        </div>
      ))}
      {aliasProblem ? <p role="alert" data-testid="alias-alert">{t('vault.aliasInvalid')}</p> : null}
      {!g.tickets.length ? <p className={`${css.small} ${css.muted}`} data-testid="sheet-no-tickets">{t('vault.noTicketsYet')}</p> : null}
      <label className={css.field}>
        <span className={css.label}>{t('vault.prize')}</span>
        <input className={css.input} type="number" min={0} value={prize} onChange={(e) => setPrize(Math.max(0, Number(e.target.value) || 0))} />
      </label>
      <p className={css.num}>
        {t('vault.ticketCount')}: <span data-testid="sheet-tickets">{g.tickets.length}</span> · {t('vault.totalCost')}: <span data-testid="sheet-total-cost">{fmt.cur(split.totalCost)}</span> · {t('vault.totalPrize')}: <span data-testid="sheet-total-prize">{fmt.cur(split.prizeTotal)}</span>
      </p>
      <div className={css.row}>
        <button type="button" className={css.btn} onClick={addMember}>{t('vault.addMember')}</button>
        <button type="button" className={css.btn} onClick={saveSheet}>{t('vault.saveSheet')}</button>
      </div>
    </Card>
  );
}

export default function Vault() {
  const { t } = useTranslation();
  const g = useGame();
  const { rules, storage } = g;
  const [presets, setPresets] = useState<VaultPreset[]>([]);
  const [msg, setMsg] = useState('');
  const [mode, setMode] = useState<'merge' | 'replace'>('merge');
  const [evals, setEvals] = useState<Record<string, string>>({});
  // Vault-only paper override (in memory). XRay and Wheels print with the locale default.
  const [paperPick, setPaperPick] = useState<Paper | null>(null);
  const paper = paperPick ?? paperForLocale(g.locale);

  const refresh = useCallback(async () => {
    if (storage) setPresets(await storage.listPresets(rules.slug));
  }, [storage, rules.slug]);
  useEffect(() => {
    void refresh();
    return storage?.onSync(() => void refresh());
  }, [refresh, storage]);

  const download = async () => {
    if (!storage) return;
    const blob = new Blob([JSON.stringify(await storage.exportVault(), null, 2)], { type: 'application/json' });
    saveBlob(blob, 'p4lottery-vault.json');
  };

  const onImport = async (file: File | undefined) => {
    if (!file || !storage) return;
    if (mode === 'replace' && !window.confirm(t('vault.replaceConfirm'))) return;
    try {
      const r = await storage.importVault(await file.text(), mode);
      setMsg(t('vault.imported', r) + (r.stripped.length ? ' ' + t('vault.stripped', { fields: r.stripped.join(', ') }) : ''));
      await refresh();
    } catch (e) {
      if (e instanceof SchemaError) setMsg(e.findings.length ? t('vault.rejected', { paths: e.findings.map((f) => f.path).join(', ') }) : t('vault.schemaError', { message: e.message }));
      else setMsg(t('vault.schemaError', { message: String(e) }));
    }
  };

  const saveTickets = async () => {
    if (!storage || !g.tickets.length || !g.game) return;
    await storage.putPreset({
      id: crypto.randomUUID(),
      kind: 'paper-trade',
      gameSlug: rules.slug,
      name: `${rules.displayName} · ${g.tickets.length}`,
      data: { tickets: g.tickets, startContestId: g.game.lastContestId },
    });
    await refresh();
  };

  const evaluate = async (p: VaultPreset) => {
    if (!g.rpc || !g.workerRev) return;
    const tickets = (p.data.tickets as Ticket[] | undefined) ?? [];
    const start = Number(p.data.startContestId ?? 0);
    let checked = 0;
    const lines: string[] = [];
    for (const [i, tk] of tickets.entries()) {
      const r = await g.rpc.call('EVER_WON', { ticket: tk, afterContestId: start }).promise;
      checked = r.drawsScanned;
      lines.push(`#${i + 1}: ${bestTier(r.combined) ?? '-'}`);
    }
    setEvals((e) => ({ ...e, [p.id]: `${t('vault.evaluated', { n: checked })} ${lines.join(' · ')}` }));
  };

  // paper-trade tickets are scored automatically against draws that arrive after they were saved
  const workerRev = g.workerRev;
  useEffect(() => {
    if (!workerRev || !g.rpc) return;
    for (const p of presets) if (p.kind === 'paper-trade') void evaluate(p);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [presets, workerRev]);

  const share = async () => {
    const pack = encodeUrlPack({ v: 1, slug: rules.slug, tickets: g.tickets });
    if (!pack.ok) return setMsg(pack.reason === 'TOO_LARGE' ? t('xray.tooLarge') : 'PII');
    const url = `${window.location.origin}${window.location.pathname}${pack.hash}`;
    try {
      await navigator.clipboard.writeText(url);
      setMsg(t('xray.copied'));
    } catch {
      window.location.hash = pack.hash;
    }
  };

  return (
    <>
      <Card title={t('vault.title')}>
        {isIosSafari() ? <div className={`${css.banner} ${css.bannerStale}`} role="status">{t('vault.itp')} <span className={`${css.pill} ${css.pillWrap}`}>{t('app.installIos')}</span></div> : <p className={`${css.small} ${css.muted}`}>{t('vault.itp')}</p>}
        <div className={css.row}>
          <button type="button" className={`${css.btn} ${css.btnPrimary}`} onClick={download}>{t('vault.export')}</button>
          <label className={css.btn}>
            {t('vault.import')}
            <input type="file" accept="application/json,.json" className="sr-only" onChange={(e) => void onImport(e.target.files?.[0])} />
          </label>
          <div className={css.seg} role="group" aria-label={t('vault.mode')}>
            <button type="button" aria-pressed={mode === 'merge'} onClick={() => setMode('merge')}>{t('vault.merge')}</button>
            <button type="button" aria-pressed={mode === 'replace'} onClick={() => setMode('replace')}>{t('vault.replace')}</button>
          </div>
        </div>
        {msg ? <p role="status">{msg}</p> : null}
      </Card>

      <Card title={t('vault.paper')}>
        <p className={css.muted}>{t('vault.paperIntro')}</p>
        <div className={css.row}>
          <button type="button" className={css.btn} disabled={!g.tickets.length || !g.game} onClick={saveTickets}>{t('vault.saveTickets')}</button>
          <button type="button" className={css.btn} disabled={!g.tickets.length} onClick={share}>{t('xray.share')}</button>
          <button type="button" className={css.btn} disabled={!g.tickets.length} onClick={() => window.print()}>{t('vault.print')}</button>
          <div className={css.seg} role="group" aria-label={t('print.paper')} data-testid="paper-switch">
            {(['a4', 'letter'] as const).map((p) => (
              <button key={p} type="button" aria-pressed={normalizePaper(paper) === p} onClick={() => setPaperPick(p)}>{t(`print.${p}`)}</button>
            ))}
          </div>
        </div>
        {!g.game ? <p className={`${css.small} ${css.muted}`} data-testid="paper-no-game">{t('vault.needGame')}</p> : null}
        <PaperLedger
          presets={presets}
          evals={evals}
          onEvaluate={(p) => void evaluate(p)}
          onLoad={(tk) => g.setTickets(tk)}
          onDelete={(p) => void (async () => { await storage?.deletePreset(p.id); await refresh(); })()}
        />
      </Card>

      <SyndicateSheet onSaved={() => void refresh()} />
      <GameSlips paper={paper} />
    </>
  );
}

export { P4Storage };
