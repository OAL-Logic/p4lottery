import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { poolSizes } from '../../engine/odds';
import { taxEstimate } from '../../engine/tax';
import { useGame } from '../GameContext';
import { Card, HonestyNotice, tierKeyLabel } from '../components';
import { useOdds } from './hooks';
import css from '../ui.module.css';

export default function Odds() {
  const { t } = useTranslation();
  const { rules, fmt, prizes, setPrizes } = useGame();
  const rows = useOdds();
  const [sel, setSel] = useState(rules.mainPool.minPick);
  const [tax, setTax] = useState({ jackpot: 100000000, cashShare: 50, federal: 24, state: 0, years: 30, growth: 5 });
  const row = rows?.find((r) => r.picks === sel) ?? rows?.[0];
  const est = taxEstimate(tax);
  const ev = row ? row.tiers.reduce((a, x) => a + x.p * (prizes[x.key] ?? 0), 0) - row.cost : 0;
  const upd = (k: keyof typeof tax) => (e: { target: { value: string } }) => setTax((c) => ({ ...c, [k]: Math.max(0, Number(e.target.value) || 0) }));
  const sizes = poolSizes(rules);

  return (
    <>
      <Card title={t('odds.title')}>
        <HonestyNotice kind="odds" />
        {rows ? (
          <div className={css.scroll}>
            <table className={css.table} data-testid="odds-table">
              <thead>
                <tr>
                  <th scope="col">{t('odds.picks')}</th>
                  <th scope="col" className="r">{t('odds.bets')}</th>
                  <th scope="col" className="r">{t('odds.cost')}</th>
                  <th scope="col" className="r">{t('odds.jackpot')}</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.picks} aria-selected={r.picks === sel}>
                    <td>
                      <button type="button" className={css.btn} style={{ minBlockSize: 28, padding: '0 10px' }} aria-pressed={r.picks === sel} onClick={() => setSel(r.picks)}>
                        {r.picks}
                      </button>
                    </td>
                    <td className="r">{fmt.int(r.bets)}</td>
                    <td className="r">{fmt.cur(r.cost)}</td>
                    <td className="r">{t('odds.oneIn', { n: fmt.int(r.jackpot.oneIn) })}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className={css.muted}>{t('app.loading')}</p>
        )}
      </Card>

      {row ? (
        <Card title={t('odds.tiers', { n: row.picks })}>
          <div className={css.scroll}>
            <table className={css.table} data-testid="tier-table">
              <tbody>
                {row.tiers.map((x) => (
                  <tr key={x.key}>
                    <td>{tierKeyLabel(x.key, t)}</td>
                    <td className="r">{t('odds.oneIn', { n: fmt.int(x.oneIn) })}</td>
                    <td className="r">{x.oneInExact}</td>
                    <td className="r">
                      <input
                        className={css.input}
                        style={{ inlineSize: '7rem' }}
                        type="number"
                        min={0}
                        aria-label={`${t('odds.prize')} ${tierKeyLabel(x.key, t)}`}
                        value={prizes[x.key] ?? ''}
                        onChange={(e) => setPrizes({ ...prizes, [x.key]: Math.max(0, Number(e.target.value) || 0) })}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <details data-testid="explainer">
            <summary>{t('odds.how')}</summary>
            <p className={css.small}>{t('odds.formula')}</p>
            <ul className={`${css.small} ${css.num}`}>
              <li>
                {t('odds.formulaPool', { pool: t('xray.mainPool'), N: fmt.int(sizes.main), d: fmt.int(rules.mainPool.drawCount), n: fmt.int(row.picks) })}
              </li>
              {rules.bonusPools.map((bp, i) => (
                <li key={bp.id}>
                  {t('odds.formulaPool', {
                    pool: `${t('xray.bonusPool')} · ${t(bp.labelKey, { defaultValue: bp.id })}`,
                    N: fmt.int(sizes.bonus[i]!),
                    d: fmt.int(bp.drawCount),
                    n: fmt.int(bp.minPick),
                  })}
                </li>
              ))}
              {rules.categoricalPools.map((cp) => (
                <li key={cp.id}>
                  {t('odds.formulaPool', { pool: t(cp.labelKey, { defaultValue: cp.id }), N: fmt.int(cp.values.length), d: 1, n: 1 })}
                </li>
              ))}
              <li>{t('odds.formulaJackpot', { ways: fmt.int(row.jackpot.ways), total: fmt.int(row.jackpot.total), oneIn: fmt.int(row.jackpot.oneIn) })}</li>
            </ul>
          </details>
          <h3 className={css.h3}>{t('odds.evTitle')}</h3>
          <p className={css.small}>{t('odds.evHint')}</p>
          <p className={css.num} data-testid="ev">{t('odds.evBody', { ev: fmt.cur(ev) })}</p>
          <p className={`${css.small} ${css.muted}`}>{t('odds.evNote')}</p>
        </Card>
      ) : null}

      <Card title={t('odds.taxTitle')}>
        <p className={`${css.small} ${css.muted}`}>{t('odds.taxNote')}</p>
        <div className={css.row}>
          {(
            [
              ['jackpot', 'odds.jackpotAmount'],
              ['cashShare', 'odds.cashShare'],
              ['federal', 'odds.federal'],
              ['state', 'odds.state'],
              ['years', 'odds.years'],
              ['growth', 'odds.growth'],
            ] as const
          ).map(([k, label]) => (
            <label key={k} className={css.field}>
              <span className={css.label}>{t(label)}</span>
              <input className={css.input} type="number" min={0} value={tax[k]} onChange={upd(k)} />
            </label>
          ))}
        </div>
        <table className={css.table} data-testid="tax-result">
          <tbody>
            <tr><th scope="row">{t('odds.cashNet')}</th><td className="r">{fmt.cur(est.cashNet)}</td></tr>
            <tr><th scope="row">{t('odds.annuityNet')}</th><td className="r">{fmt.cur(est.annuityNet)}</td></tr>
            <tr><th scope="row">{t('odds.firstPayment')}</th><td className="r">{fmt.cur(est.firstPaymentNet)}</td></tr>
          </tbody>
        </table>
      </Card>
    </>
  );
}
