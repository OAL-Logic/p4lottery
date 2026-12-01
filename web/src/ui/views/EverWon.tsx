import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { Ticket } from '../../contracts';
import type { EverWonResult } from '../../engine/everWon';
import { useGame } from '../GameContext';
import { Card, HonestyNotice, PickGrid, tierKeyLabel } from '../components';
import { useStates } from './XRay';
import css from '../ui.module.css';

export default function EverWon() {
  const { t } = useTranslation();
  const g = useGame();
  const { rules, fmt, rpc } = g;
  const main = useStates();
  const bonus = [useStates(), useStates(), useStates()].slice(0, rules.bonusPools.length);
  const [cat, setCat] = useState<Record<string, number>>({});
  const [res, setRes] = useState<EverWonResult | null>(null);
  const [busy, setBusy] = useState(false);
  const size = rules.mainPool.max - rules.mainPool.min + 1;
  const text = (v: number) => (rules.mainPool.zeroPad ? String(v).padStart(rules.mainPool.zeroPad, '0') : fmt.n(v));

  const fromTicket = (tk: Ticket | undefined) => {
    if (!tk) return;
    tk.pools[0]?.forEach((v) => main.set(v, 'fixed'));
    tk.pools.slice(1).forEach((p, i) => p.forEach((v) => bonus[i]?.set(v, 'fixed')));
    if (tk.attributes) setCat(Object.fromEntries(Object.entries(tk.attributes).map(([k, v]) => [k, Number(v)])));
  };

  const run = async () => {
    if (!rpc) return;
    setBusy(true);
    const ticket: Ticket = { pools: [main.list('fixed'), ...bonus.map((b) => b.list('fixed'))] };
    if (Object.keys(cat).length) ticket.attributes = cat;
    try {
      setRes(await rpc.call('EVER_WON', { ticket }).promise);
    } finally {
      setBusy(false);
    }
  };
  const keys = res ? Object.keys(res.combined).sort((a, b) => Number(b.split('+')[0]) - Number(a.split('+')[0]) || Number(b.split('+')[1]) - Number(a.split('+')[1])) : [];
  const nMain = main.list('fixed').length;

  return (
    <>
      <Card title={t('everWon.title')}>
        <p className={css.muted}>{t('everWon.intro')}</p>
        {g.tickets[0] ? (
          <button type="button" className={css.btn} onClick={() => fromTicket(g.tickets[0])}>
            {t('xray.checkHistory')} ←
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
        {!g.game ? <p className={css.muted}>{t('everWon.noHistory')}</p> : null}
      </Card>

      {res ? (
        <Card title={t('everWon.title')}>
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
              {keys.map((k) => (
                <tr key={k}>
                  <td>{tierKeyLabel(k, t)}</td>
                  <td className="r">{fmt.n(res.combined[k]!)}</td>
                  <td className="r">{fmt.n(res.expected[k] ?? 0, { maximumFractionDigits: 2 })}</td>
                </tr>
              ))}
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
          <span className="sr-only">{text(0)}</span>
        </Card>
      ) : null}
    </>
  );
}
