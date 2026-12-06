import { useEffect, useMemo, useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { CoveringDesignV1, DrawRulesV1, SecondaryAttach, Ticket } from '../../contracts';
import { fetchCoveringDesigns, fetchCoveringIndex, type CoveringIndexEntry } from '../../storage/loader';
import type { SecondaryOption, SimulateResult, WheelBuildResult } from '../../engine/wheels';
import type { Formatter } from '../../i18n';
import { useGame } from '../GameContext';
import { Ball, Card, HonestyNotice, PickGrid, PrintSlips } from '../components';
import { useStates } from './XRay';
import { isDesignUnavailable, pickDesign, wheelComparison, wheelPresets } from './wheelLab';
import css from '../ui.module.css';

export default function Wheels() {
  const { t } = useTranslation();
  const g = useGame();
  const { rules, fmt, rpc } = g;
  const sel = useStates();
  const bonus = [useStates(), useStates(), useStates()].slice(0, rules.bonusPools.length);
  const [index, setIndex] = useState<CoveringIndexEntry[] | null>(null);
  const [hashes, setHashes] = useState<Record<string, string>>({});
  const [keys, setKeys] = useState<number[]>([]);
  const [preset, setPreset] = useState('');
  const [budget, setBudget] = useState('');
  const [attach, setAttach] = useState<SecondaryAttach>('round-robin');
  const [cats, setCats] = useState<number[]>([]);
  const [wheel, setWheel] = useState<WheelBuildResult | null>(null);
  const [wheelDesign, setWheelDesign] = useState<CoveringDesignV1 | null>(null);
  const [error, setError] = useState('');
  const [simError, setSimError] = useState('');
  const [sim, setSim] = useState<SimulateResult | null>(null);
  const [simAll, setSimAll] = useState<SimulateResult | null>(null);
  const k = rules.mainPool.minPick;
  const size = rules.mainPool.max - rules.mainPool.min + 1;

  useEffect(() => {
    fetchCoveringIndex()
      .then((r) => {
        setIndex(r.designs);
        setHashes(r.hashes ?? {});
      })
      .catch(() => setIndex([]));
  }, []);

  const pool = sel.list('fixed');
  const poolNoKeys = pool.filter((v) => !keys.includes(v));
  const kPrime = k - keys.length;
  const vPrime = poolNoKeys.length;
  const tuples = useMemo(() => wheelPresets(index ?? [], kPrime, vPrime), [index, kPrime, vPrime]);
  const chosen = tuples.find((x) => `${x.t},${x.m}` === preset && x.entry);

  const poolKey = pool.join(',');
  const keyKey = keys.join(',');
  useEffect(() => {
    setWheel(null);
    setSim(null);
    setSimAll(null);
    setError('');
    setSimError('');
  }, [poolKey, keyKey, preset]);
  useEffect(() => {
    if (preset && !tuples.some((x) => `${x.t},${x.m}` === preset && x.entry)) setPreset('');
  }, [tuples, preset]);

  useEffect(() => {
    // "Wheel these numbers": seed the pool from the last generated tickets
    if (!pool.length && g.tickets.length) {
      const u = [...new Set(g.tickets.flatMap((tk) => tk.pools[0] ?? []))];
      if (u.length <= 20) u.forEach((v) => sel.set(v, 'fixed'));
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const bonusKey = bonus.map((b) => b.list('fixed').join(',')).join('|');
  const options = useMemo((): SecondaryOption[] => {
    const bonusChunks = rules.bonusPools.map((bp, i) => {
      const nums = bonus[i]!.list('fixed');
      const chunks: number[][] = [];
      for (let j = 0; j + bp.minPick <= nums.length; j += bp.minPick) chunks.push(nums.slice(j, j + bp.minPick));
      return chunks;
    });
    const n = Math.max(1, ...bonusChunks.map((c) => c.length), cats.length);
    const hasAny = bonusChunks.some((c) => c.length) || cats.length;
    if (!hasAny) return [];
    return Array.from({ length: n }, (_, j) => {
      const o: SecondaryOption = { bonus: bonusChunks.map((c) => c[j % Math.max(1, c.length)] ?? []) };
      if (cats.length && rules.categoricalPools[0]) o.attributes = { [rules.categoricalPools[0].id]: cats[j % cats.length]! };
      return o;
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [rules, bonusKey, cats]);

  const build = async () => {
    if (!rpc || !chosen?.entry) return;
    setError('');
    try {
      const file = await fetchCoveringDesigns(kPrime, hashes[String(kPrime)]);
      const design = pickDesign(file.designs, vPrime, chosen.t, chosen.m);
      const b = Number(budget);
      const res = (await rpc.call('WHEEL', {
        op: 'build',
        params: {
          design,
          pool: poolNoKeys,
          keyNumbers: keys,
          ticketCost: rules.ticketCost,
          budget: b > 0 ? b : undefined,
          attach: options.length ? { strategy: attach, options } : undefined,
        },
      }).promise) as WheelBuildResult;
      setWheelDesign(design);
      setWheel(res);
      g.setTickets(res.tickets);
    } catch (e) {
      const detail = e instanceof Error && e.message ? ` ${e.message}` : '';
      setError(isDesignUnavailable(e) ? t('wheels.unavailable') : `${t('wheels.buildFailed')}${detail}`);
    }
  };

  const simulate = async (trials: number) => {
    if (!rpc || !wheel || !wheelDesign) return;
    setSimError('');
    try {
      const res = (await rpc.call('WHEEL', {
        op: 'simulate',
        params: {
          tickets: wheel.tickets.map((tk) => tk.pools[0]!),
          pool: poolNoKeys,
          keyNumbers: keys,
          m: wheelDesign.m,
          t: wheelDesign.t,
          trials,
          seed: Math.floor(Math.random() * 2 ** 31),
        },
      }).promise) as SimulateResult;
      if (trials === 1) setSim(res);
      else setSimAll(res);
    } catch {
      setSimError(t('wheels.simulateFailed'));
    }
  };

  const text = (v: number) => (rules.mainPool.zeroPad ? String(v).padStart(rules.mainPool.zeroPad, '0') : fmt.n(v));

  return (
    <>
      <Card title={t('wheels.title')}>
        <HonestyNotice kind="wheel" />
        <h3 className={css.h3}>{t('wheels.step1')}</h3>
        <p className={css.muted}>{t('wheels.pickIntro')}</p>
        <PickGrid
          label={t('xray.mainPool')}
          min={rules.mainPool.min}
          size={size}
          zeroPad={rules.mainPool.zeroPad}
          cols={rules.boardCols}
          states={sel.states}
          onChange={sel.set}
          cycle={['variable', 'fixed']}
          tags={{ fixed: '●' }}
          fmt={fmt}
        />
        <p className={css.num}>{t('wheels.selected', { n: pool.length })}</p>
        {pool.length ? (
          <div className={css.row} role="group" aria-label={t('wheels.keys')}>
            <span className={css.label}>{t('wheels.keys')}</span>
            {pool.map((v) => (
              <button
                key={v}
                type="button"
                className={`${css.btn} ${keys.includes(v) ? css.btnPrimary : ''}`}
                aria-pressed={keys.includes(v)}
                style={{ minInlineSize: 40, padding: '2px 8px' }}
                onClick={() => setKeys((cur) => (cur.includes(v) ? cur.filter((x) => x !== v) : cur.length < k - 2 ? [...cur, v] : cur))}
              >
                {text(v)}
              </button>
            ))}
          </div>
        ) : null}
        {rules.bonusPools.map((bp, i) => (
          <div key={bp.id} className={css.tray}>
            <div className={css.label}>
              {t('wheels.secondary')} · {t(bp.labelKey, { defaultValue: bp.id })}
            </div>
            <PickGrid
              label={bp.id}
              min={bp.min}
              size={bp.max - bp.min + 1}
              cols={Math.min(12, bp.max - bp.min + 1)}
              states={bonus[i]!.states}
              onChange={bonus[i]!.set}
              cycle={['variable', 'fixed']}
              tags={{ fixed: '●' }}
              bonus
              fmt={fmt}
            />
          </div>
        ))}
        {rules.categoricalPools.map((cp) => (
          <div key={cp.id} className={css.tray}>
            <div className={css.label}>{t('xray.category')}</div>
            <div className={css.row}>
              {cp.values.map((v) => (
                <button
                  key={v.code}
                  type="button"
                  className={`${css.btn} ${cats.includes(v.code) ? css.btnPrimary : ''}`}
                  aria-pressed={cats.includes(v.code)}
                  onClick={() => setCats((c) => (c.includes(v.code) ? c.filter((x) => x !== v.code) : [...c, v.code]))}
                >
                  {t(v.i18nKey)}
                </button>
              ))}
            </div>
          </div>
        ))}
        {options.length ? (
          <label className={css.field}>
            <span className={css.label}>{t('wheels.secondary')}</span>
            <select className={css.select} value={attach} onChange={(e) => setAttach(e.target.value as SecondaryAttach)}>
              {(['fixed', 'round-robin', 'cartesian'] as const).map((s) => (
                <option key={s} value={s}>
                  {t(`wheels.attach.${s}`)}
                </option>
              ))}
            </select>
          </label>
        ) : null}
      </Card>

      <Card title={t('wheels.step2')}>
        <HonestyNotice kind="wheel" />
        <label className={css.field}>
          <span className={css.label}>{t('wheels.design')}</span>
          <select className={css.select} value={preset} onChange={(e) => setPreset(e.target.value)} style={{ maxInlineSize: '100%' }}>
            <option value="">—</option>
            {tuples.map((x) => (
              <option key={`${x.t},${x.m}`} value={`${x.t},${x.m}`} disabled={!x.entry}>
                {`C(${vPrime},${kPrime},${x.t},${x.m})`} {x.entry ? `· ${x.entry.size} ${t('wheels.tickets')}` : `· ${t('wheels.unavailablePreset')}`}
              </option>
            ))}
          </select>
        </label>
        {pool.length && index && !tuples.some((x) => x.entry) ? <p role="status">{t('wheels.unavailable')}</p> : null}
        {chosen ? <p className={css.small}>{t('wheels.designHelp', { m: chosen.m, v: vPrime, t: chosen.t })}</p> : null}
        <label className={css.field}>
          <span className={css.label}>
            {t('wheels.budget')} ({rules.currency})
          </span>
          <input className={css.input} inputMode="decimal" value={budget} onChange={(e) => setBudget(e.target.value.replace(/[^\d.]/g, ''))} />
        </label>
        <div className={css.row}>
          <button type="button" className={`${css.btn} ${css.btnPrimary}`} disabled={!chosen || !rpc} onClick={build}>
            {t('xray.generate')}
          </button>
        </div>
        {error ? <p role="alert">{error}</p> : null}
      </Card>

      {wheel ? (
        <Card title={t('wheels.step3')}>
          <WheelSummary wheel={wheel} keys={keys} rules={rules} fmt={fmt} />
          {wheel.recordSize ? <p className={css.small}>{t('wheels.recordSize', { n: wheel.recordSize })}</p> : null}
          <div className={css.row}>
            <button type="button" className={`${css.btn} ${css.btnPrimary}`} onClick={() => simulate(1)}>
              {t('wheels.simulate')}
            </button>
            <button type="button" className={css.btn} onClick={() => simulate(10000)}>
              {t('wheels.simulateMany')}
            </button>
            <button type="button" className={css.btn} onClick={() => window.print()}>
              {t('wheels.print')}
            </button>
          </div>
          {simError ? <p role="alert">{simError}</p> : null}
          {sim?.example ? (
            <div role="status" className={css.panel}>
              <p>{t('wheels.simResult', { drawn: sim.example.drawn.map(text).join(' '), ticket: sim.example.bestTicket + 1, hits: sim.example.bestHits })}</p>
              <div className={css.balls}>
                {sim.example.drawn.map((v) => (
                  <Ball key={v} value={v} pad={rules.mainPool.zeroPad} fmt={fmt} />
                ))}
              </div>
            </div>
          ) : null}
          {simAll ? (
            <p role="status" className={css.num}>
              {t('wheels.simSummary', { trials: fmt.n(simAll.trials), failures: simAll.failures })}
            </p>
          ) : null}
          <div className={css.scroll}>
            <table className={css.table}>
              <tbody>
                {wheel.tickets.slice(0, 200).map((tk: Ticket, i) => (
                  <tr key={i} className={sim?.example?.bestTicket === i ? css.tile : undefined}>
                    <td className="num">{i + 1}</td>
                    <td className="num">
                      {tk.pools[0]!.map(text).join(' ')}
                      {tk.pools.length > 1 ? ' + ' + tk.pools.slice(1).map((p) => p.join(' ')).join(' | ') : ''}
                      {tk.attributes ? ' · ' + Object.values(tk.attributes).join(',') : ''}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      ) : null}
      <PrintSlips tickets={g.tickets} rules={rules} title={rules.displayName} />
    </>
  );
}

/** Step 3 figures: ticket count, cost, exact savings against the full wheel, the conditional guarantee and the honesty notice. */
export function WheelSummary({ wheel, keys, rules, fmt }: { wheel: WheelBuildResult; keys: number[]; rules: DrawRulesV1; fmt: Formatter }) {
  const { t } = useTranslation();
  const text = (v: number) => (rules.mainPool.zeroPad ? String(v).padStart(rules.mainPool.zeroPad, '0') : fmt.n(v));
  const cmp = wheelComparison(wheel);
  const gt = wheel.guarantee;
  const guaranteeText = gt
    ? keys.length
      ? t('wheels.keyGuarantee', { keys: keys.map(text).join(', '), m: gt.m, t2: gt.t + keys.length })
      : t('wheels.guarantee', { m: gt.m, v: gt.v, t: gt.t })
    : '';
  const pct = cmp.fullCost > 0 ? (cmp.saving / cmp.fullCost) * 100 : 0;
  return (
    <>
      <HonestyNotice kind="wheel" />
      <table className={css.table}>
        <tbody>
          <tr>
            <th scope="row">{t('wheels.tickets')}</th>
            <td className="r">{fmt.n(wheel.tickets.length)}</td>
          </tr>
          <tr>
            <th scope="row">{t('wheels.cost')}</th>
            <td className="r">{fmt.cur(wheel.cost)}</td>
          </tr>
          <tr>
            <th scope="row">{t('wheels.fullWheel')}</th>
            <td className="r">
              {fmt.int(cmp.fullTickets)} · {fmt.cur(cmp.fullCost)}
            </td>
          </tr>
        </tbody>
      </table>
      <p>
        {t('wheels.savings', { pct: fmt.n(pct, { maximumFractionDigits: 1 }) })}{' '}
        {t('wheels.savingsAmount', { amount: fmt.cur(cmp.saving), full: fmt.cur(cmp.fullCost) })}
      </p>
      {wheel.guaranteeHolds ? (
        <p>
          <strong>{guaranteeText}</strong>
        </p>
      ) : (
        <p className={`${css.banner} ${css.bannerStale}`}>{t('wheels.budgetNote', { pct: fmt.n((wheel.coverageFraction || 0) * 100, { maximumFractionDigits: 1 }) })}</p>
      )}
    </>
  );
}
