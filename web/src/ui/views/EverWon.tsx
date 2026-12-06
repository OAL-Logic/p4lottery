import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { DrawRulesV1, Ticket } from '../../contracts';
import type { EverWonResult } from '../../engine/everWon';
import type { Formatter } from '../../i18n';
import { useGame } from '../GameContext';
import { Card, HonestyNotice, PickGrid, tierKeyLabel } from '../components';
import { useStates } from './XRay';
import css from '../ui.module.css';

const tierParts = (key: string) => key.split('+').map(Number);

/** Tier keys (`main+bonus[+cat]`) best first: most main hits, then most bonus hits, then most category hits. */
export function orderTierKeys(keys: string[]): string[] {
  return [...keys].sort((a, b) => {
    const pa = tierParts(a);
    const pb = tierParts(b);
    return (pb[0] ?? 0) - (pa[0] ?? 0) || (pb[1] ?? 0) - (pa[1] ?? 0) || (pb[2] ?? 0) - (pa[2] ?? 0);
  });
}

/** True for the no-match tier of a game that pays for zero main hits (`supportsZeroMatchPrize`, e.g. Lotomania). */
export function isPrizeTier(rules: Pick<DrawRulesV1, 'supportsZeroMatchPrize'>, key: string): boolean {
  if (!rules.supportsZeroMatchPrize) return false;
  const [main, bonus] = tierParts(key);
  return main === 0 && (bonus ?? 0) === 0;
}

/** True when a ticket can be played under the rules: pool count, main pick count and every value in range. */
export function ticketFits(rules: DrawRulesV1, ticket: Ticket): boolean {
  const pools = [rules.mainPool, ...rules.bonusPools];
  if (ticket.pools.length !== pools.length) return false;
  const picks = ticket.pools[0]!.length;
  if (picks < rules.mainPool.minPick || picks > rules.mainPool.maxPick) return false;
  return pools.every((pool, i) => ticket.pools[i]!.every((v) => Number.isInteger(v) && v >= pool.min && v <= pool.max));
}

/** Minimal RPC surface the scan needs. */
export type EverWonRpc = { call: (type: 'EVER_WON', params: { ticket: Ticket }) => { promise: Promise<EverWonResult> } };

/** Run one scan. A failed scan resolves to `{ failed: true }` instead of rejecting, so the view never leaves a stale busy state. */
export async function scanTicket(rpc: EverWonRpc, ticket: Ticket): Promise<{ res: EverWonResult } | { failed: true }> {
  try {
    return { res: await rpc.call('EVER_WON', { ticket }).promise };
  } catch {
    return { failed: true };
  }
}

/** Tier table with the exact contest, date and sub-draw of every hit, collapsed per tier. */
export function EverWonResults({ res, rules, fmt }: { res: EverWonResult; rules: DrawRulesV1; fmt: Formatter }) {
  const { t } = useTranslation();
  const keys = orderTierKeys(Object.keys(res.combined));
  return (
    <>
      <p>{t('everWon.summary', { n: fmt.n(res.eligibleDraws) })}</p>
      {res.skippedByEra ? <p className={css.small}>{t('everWon.skipped', { n: fmt.n(res.skippedByEra) })}</p> : null}
      <table className={css.table}>
        <thead>
          <tr>
            <th scope="col">{t('everWon.tier')}</th>
            <th scope="col" className="r">{t('everWon.times')}</th>
            <th scope="col" className="r">{t('everWon.expected')}</th>
          </tr>
        </thead>
        <tbody>
          {keys.map((k) => {
            const hits = res.hitsByTier?.[k] ?? [];
            return (
              <tr key={k} data-tier={k}>
                <td>
                  {tierKeyLabel(k, t)}
                  {isPrizeTier(rules, k) ? (
                    <>
                      {' '}
                      <span className={css.pill} data-testid="prize-tier">
                        <span aria-hidden="true">★</span> {t('everWon.prizeTier')}
                      </span>
                    </>
                  ) : null}
                  {hits.length ? (
                    <details>
                      <summary>{t('everWon.datesToggle', { n: fmt.n(hits.length) })}</summary>
                      <ul className={css.small}>
                        {hits.map((h, i) => (
                          <li key={i} className="num">
                            #{h.contestId} · {fmt.date(h.date)}
                            {rules.drawsPerEvent > 1 ? ` · ${h.outcome + 1}/${rules.drawsPerEvent}` : ''}
                          </li>
                        ))}
                      </ul>
                    </details>
                  ) : null}
                </td>
                <td className="r">{fmt.n(res.combined[k]!)}</td>
                <td className="r">{fmt.n(res.expected[k] ?? 0, { maximumFractionDigits: 2 })}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      {res.notable.length ? (
        <>
          <h3 className={css.h3}>{t('everWon.notable')}</h3>
          <ul className={css.small}>
            {res.notable.slice(0, 8).map((n, i) => (
              <li key={i} className="num">
                #{n.contestId} · {fmt.date(n.date)} · {tierKeyLabel(n.key, t)}
              </li>
            ))}
          </ul>
        </>
      ) : null}
      <HonestyNotice kind="odds" />
    </>
  );
}

export default function EverWon() {
  const { t } = useTranslation();
  const g = useGame();
  const { rules, fmt, rpc } = g;
  const main = useStates();
  const bonus = [useStates(), useStates(), useStates()].slice(0, rules.bonusPools.length);
  const [cat, setCat] = useState<Record<string, number>>({});
  const [res, setRes] = useState<EverWonResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const size = rules.mainPool.max - rules.mainPool.min + 1;
  const text = (v: number) => (rules.mainPool.zeroPad ? String(v).padStart(rules.mainPool.zeroPad, '0') : fmt.n(v));

  const scan = async (ticket: Ticket) => {
    if (!rpc) return;
    setBusy(true);
    setError('');
    const out = await scanTicket(rpc, ticket);
    if ('res' in out) setRes(out.res);
    else {
      setRes(null);
      setError(t('everWon.error'));
    }
    setBusy(false);
  };

  const run = () => {
    const ticket: Ticket = { pools: [main.list('fixed'), ...bonus.map((b) => b.list('fixed'))] };
    if (Object.keys(cat).length) ticket.attributes = cat;
    return scan(ticket);
  };

  /** Replace the grid with a saved ticket and scan it at once. */
  const runSaved = (tk: Ticket | undefined) => {
    if (!tk || !rpc) return;
    main.reset();
    bonus.forEach((b) => b.reset());
    tk.pools[0]?.forEach((v) => main.set(v, 'fixed'));
    tk.pools.slice(1).forEach((p, i) => p.forEach((v) => bonus[i]?.set(v, 'fixed')));
    setCat(tk.attributes ? Object.fromEntries(Object.entries(tk.attributes).map(([k, v]) => [k, Number(v)])) : {});
    return scan(tk);
  };
  const nMain = main.list('fixed').length;

  return (
    <>
      <Card title={t('everWon.title')}>
        <p className={css.muted}>{t('everWon.intro')}</p>
        {g.tickets[0] && ticketFits(rules, g.tickets[0]) ? (
          <button type="button" className={css.btn} disabled={busy || !g.game} onClick={() => runSaved(g.tickets[0])}>
            {t('everWon.runSaved')}
          </button>
        ) : null}
        <PickGrid label={t('xray.mainPool')} min={rules.mainPool.min} size={size} zeroPad={rules.mainPool.zeroPad} cols={rules.boardCols} states={main.states} onChange={main.set} cycle={['variable', 'fixed']} tags={{ fixed: '●' }} fmt={fmt} />
        {rules.bonusPools.map((bp, i) => (
          <div key={bp.id} className={css.tray}>
            <div className={css.label}>{t('xray.bonusPool')}</div>
            <PickGrid label={bp.id} min={bp.min} size={bp.max - bp.min + 1} cols={Math.min(12, bp.max - bp.min + 1)} states={bonus[i]!.states} onChange={bonus[i]!.set} cycle={['variable', 'fixed']} tags={{ fixed: '●' }} bonus fmt={fmt} />
          </div>
        ))}
        {rules.categoricalPools.map((cp) => (
          <div key={cp.id} className={css.row} role="group" aria-label={t('xray.category')}>
            {cp.values.map((v) => (
              <button key={v.code} type="button" className={`${css.btn} ${cat[cp.id] === v.code ? css.btnPrimary : ''}`} aria-pressed={cat[cp.id] === v.code} onClick={() => setCat((c) => ({ ...c, [cp.id]: v.code }))}>
                {t(v.i18nKey)}
              </button>
            ))}
          </div>
        ))}
        <p className={css.num}>
          {nMain} / {rules.mainPool.minPick}-{rules.mainPool.maxPick}
        </p>
        <button type="button" className={`${css.btn} ${css.btnPrimary}`} disabled={busy || !g.game || nMain < rules.mainPool.minPick || nMain > rules.mainPool.maxPick} onClick={run}>
          {t('everWon.run')}
        </button>
        {error ? <p role="alert">{error}</p> : null}
        {!g.game ? <p className={css.muted}>{t('everWon.noHistory')}</p> : null}
      </Card>

      {res ? (
        <Card title={t('everWon.title')}>
          <EverWonResults res={res} rules={rules} fmt={fmt} />
          <span className="sr-only">{text(0)}</span>
        </Card>
      ) : null}
    </>
  );
}
