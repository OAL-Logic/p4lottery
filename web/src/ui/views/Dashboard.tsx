import { useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useGame } from '../GameContext';
import { BarChart, BoardHeatmap, Card, HonestyNotice, LineChart, MatrixChart, Progress, formatUnit } from '../components';
import { useOdds } from './hooks';
import { frequencySource, type WeekdaySel } from './dashboardData';
import type { BacktestResult } from '../../engine/backtest';
import type { MonteCarloResult } from '../../engine/montecarlo';
import css from '../ui.module.css';

export default function Dashboard({ initialWeekday = 'all' }: { initialWeekday?: WeekdaySel } = {}) {
  const { t } = useTranslation();
  const g = useGame();
  const { analysis: a, fmt, rules, params, setParams } = g;
  const [weekday, setWeekday] = useState<WeekdaySel>(initialWeekday);
  if (g.status === 'empty')
    return (
      <Card title={t('nav.dashboard')}>
        <p>{t('fresh.noDraws')}</p>
        <button type="button" className={`${css.btn} ${css.btnPrimary}`} onClick={() => g.setView('settings')}>
          {t('fresh.importCta')}
        </button>
      </Card>
    );
  if (!a) return <p className={css.muted}>{t('app.loading')}</p>;
  const main = a.pools[0]!;
  const weekdays = t('dash.weekdays').split(',');
  const topDelay = main.delayZ
    .map((z, i) => ({ v: i + main.min, z, d: main.delay[i]! }))
    .sort((x, y) => y.z - x.z)
    .slice(0, 8);
  const hist = a.hist;
  const bandIdx = (lo: number, hi: number, h: { lo: number; hi: number; bins: number[] }, integer: boolean): [number, number] => {
    const w = integer ? 1 : (h.hi - h.lo + 1) / h.bins.length;
    return [(lo - h.lo) / w + 0, (hi - h.lo) / w + (integer ? 1 : 0)];
  };
  const structure: { key: 'sum' | 'odd' | 'span' | 'ac' | 'consecutive' | 'repeats' | 'digit' | 'root'; integer: boolean }[] = [
    { key: 'sum', integer: false },
    { key: 'odd', integer: true },
    { key: 'span', integer: false },
    { key: 'ac', integer: true },
    { key: 'consecutive', integer: true },
    { key: 'repeats', integer: true },
    { key: 'digit', integer: false },
    { key: 'root', integer: true },
  ];
  const xsFor = (h: { lo: number; hi: number; bins: number[] }, integer: boolean) =>
    h.bins.map((_, i) => (integer ? h.lo + i : Math.round(h.lo + (i * (h.hi - h.lo + 1)) / h.bins.length)));
  // frequency source: one weekday bucket, or the rolling window (all draws when the window is `all`)
  const { freq, draws: freqObs, expected: freqExpected } = frequencySource(a, weekday);
  const co = a.cooccurrence;
  const coRows = [
    ['dash.pairs', co.pairs],
    ['dash.triples', co.triples],
    ['dash.quads', co.quads],
  ] as const;

  return (
    <>
      <div className={css.row}>
        <label className={css.field}>
          <span className={css.label}>{t('dash.scope')}</span>
          <select className={css.select} value={params.eraScope} onChange={(e) => setParams({ eraScope: e.target.value as 'active' | 'all' })}>
            <option value="active">{t('dash.scopeActive')}</option>
            <option value="all">{t('dash.scopeAll')}</option>
          </select>
        </label>
        {rules.drawsPerEvent > 1 ? (
          <label className={css.field}>
            <span className={css.label}>{t('dash.drawSel')}</span>
            <select className={css.select} value={String(params.outcome)} onChange={(e) => setParams({ outcome: e.target.value === 'combined' ? 'combined' : (Number(e.target.value) as 0 | 1) })}>
              <option value="0">{t('dash.draw1')}</option>
              <option value="1">{t('dash.draw2')}</option>
              <option value="combined">{t('dash.combined')}</option>
            </select>
          </label>
        ) : null}
        <label className={css.field}>
          <span className={css.label}>{t('dash.weekday')}</span>
          <select className={css.select} value={String(weekday)} onChange={(e) => setWeekday(e.target.value === 'all' ? 'all' : Number(e.target.value))}>
            <option value="all">{t('dash.weekdayAll')}</option>
            {weekdays.map((w, i) => (
              <option key={i} value={i}>
                {w}
              </option>
            ))}
          </select>
        </label>
        <label className={css.field}>
          <span className={css.label}>{t('dash.window')}</span>
          <select className={css.select} value={String(params.window)} disabled={weekday !== 'all'} aria-describedby={weekday !== 'all' ? 'dash-window-hint' : undefined} onChange={(e) => setParams({ window: e.target.value === 'all' ? 'all' : Number(e.target.value) })}>
            {[20, 50, 100].map((w) => (
              <option key={w} value={w}>
                {w}
              </option>
            ))}
            <option value="all">{t('dash.all')}</option>
          </select>
        </label>
        {weekday !== 'all' ? (
          <span id="dash-window-hint" className={`${css.small} ${css.muted}`}>
            {t('dash.weekdayHint')}
          </span>
        ) : null}
        <span className={css.pill}>
          {t('dash.observations')}: {fmt.n(a.observations)}
        </span>
      </div>

      <div className={css.grid}>
        <Card title={t('dash.uniformity')}>
          {a.pools.map((p) => (
            <div key={p.id} className={css.uni}>
              <strong>{p.id === 'main' ? t('xray.mainPool') : p.id}</strong>
              <span className={css.num}>{`${t('dash.chi2')} ${fmt.n(p.chi2, { maximumFractionDigits: 2 })} · ${t('dash.df')} ${p.df} · ${t('dash.pValue')} ${fmt.p(p.pValue)}`}</span>
              <span className={css.badgePass} style={{ inlineSize: 'fit-content' }}>{p.pValue < 0.05 ? `✗ ${t('dash.h0reject')}` : `✓ ${t('dash.h0pass')}`}</span>
            </div>
          ))}
          <p className={`${css.small} ${css.muted}`}>{t('dash.h0', { n: fmt.n(a.observations) })}</p>
        </Card>

        <Card title={t('dash.cycleTitle')}>
          <p>{t('dash.cycleBody', { length: a.cycle.current.length, seen: a.cycle.current.seen, size: main.size, completed: a.cycle.completed })}</p>
          <BarChart
            title={t('dash.bucketShare')}
            desc={t('dash.bucketShare')}
            labels={a.cycle.bucketFreshShare.map((_, i) => `${fmt.n(i + 1)}/${fmt.n(a.cycle.bucketFreshShare.length)}`)}
            values={a.cycle.bucketFreshShare}
            yUnit="percent"
            fmt={fmt}
            head={[t('chart.stage'), t('chart.share')]}
            height={100}
          />
        </Card>

        <Card title={t('dash.delayTitle')}>
          <table className={css.table}>
            <thead>
              <tr>
                <th scope="col">{t('chart.number')}</th>
                <th scope="col" className="r">{t('dash.delay')}</th>
                <th scope="col" className="r">{t('dash.zScore')}</th>
              </tr>
            </thead>
            <tbody>
              {topDelay.map((d) => (
                <tr key={d.v}>
                  <td className="num">{main.min === 0 ? String(d.v).padStart(2, '0') : fmt.n(d.v)}</td>
                  <td className="r">{fmt.n(d.d)}</td>
                  <td className="r">{fmt.n(d.z, { maximumFractionDigits: 2, signDisplay: 'exceptZero' })}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </div>

      <Card title={t('dash.freqTitle')}>
        {freqObs > 0 ? (
          <BarChart
            title={t('dash.freqTitle')}
            desc={t('dash.freqDesc', { draws: fmt.n(freqObs), expected: fmt.n(freqExpected, { maximumFractionDigits: 1 }) })}
            xs={freq.map((_, i) => main.min + i)}
            xUnit="id"
            pad={rules.mainPool.zeroPad}
            values={freq}
            yUnit="count"
            reference={freqExpected}
            fmt={fmt}
            height={150}
          />
        ) : (
          <p className={css.muted} data-testid="freq-empty">
            {t(weekday === 'all' ? 'fresh.noDraws' : 'dash.weekdayEmpty')}
          </p>
        )}
      </Card>

      <HeatCard freq={freq} freqObs={freqObs} weekday={weekday} />

      <Card title={t('dash.structureTitle')}>
        <div className={css.grid}>
          {structure.map(({ key, integer }) => {
            const h = hist[key];
            const b = a.bands[key];
            return (
              <div key={key}>
                <div className={css.label}>
                  {t(`dash.${key === 'consecutive' ? 'consecutive' : key}`)}
                </div>
                <BarChart
                  title={t(`dash.${key}`)}
                  desc={t('chart.band', { lo: formatUnit(fmt, 'number', b.p10), hi: formatUnit(fmt, 'number', b.p90) })}
                  xs={xsFor(h, integer)}
                  yUnit="count"
                  values={h.bins}
                  fmt={fmt}
                  band={bandIdx(b.p10, b.p90, h, integer)}
                  head={[t(`dash.${key}`), t('chart.count')]}
                  height={110}
                />
                <span className={`${css.small} ${css.muted} ${css.num}`}>{t('chart.band', { lo: formatUnit(fmt, 'number', b.p10), hi: formatUnit(fmt, 'number', b.p90) })}</span>
              </div>
            );
          })}
        </div>
      </Card>

      <div className={css.grid}>
        <Card title={t('dash.weekdayTitle')}>
          <BarChart title={t('dash.weekdayTitle')} desc={t('dash.weekdayTitle')} labels={weekdays} values={a.weekdayCounts} fmt={fmt} yUnit="count" head={[t('dash.weekday'), t('chart.count')]} height={100} />
        </Card>
        <Card title={t('dash.eraTitle')}>
          <table className={css.table}>
            <tbody>
              {a.eraCounts.map((e, i) => (
                <tr key={e.id}>
                  <th scope="row">{e.id}</th>
                  <td className="r">{fmt.n(e.draws)}</td>
                  <td>{i === a.eraCounts.length - 1 ? '✓' : ''}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
        {co.pairMatrix.length > 0 && a.observations > 0 ? (
          <Card title={t('dash.matrixTitle')}>
            <MatrixChart
              title={t('dash.matrixTitle')}
              desc={t('dash.matrixDesc', { max: fmt.n(co.pairMatrix.reduce((m, x) => (x > m ? x : m), 0)) })}
              min={main.min}
              size={main.size}
              zeroPad={rules.mainPool.zeroPad}
              matrix={co.pairMatrix}
              fmt={fmt}
            />
          </Card>
        ) : null}
        <Card title={t('dash.coocTitle')}>
          {coRows.map(([key, list]) =>
            list.length ? (
              <div key={key}>
                <div className={css.label}>{t(key)}</div>
                <p className={`${css.num} ${css.small}`}>
                  {list.slice(0, 6).map((c) => `${c.numbers.map((n) => (main.min === 0 ? String(n).padStart(2, '0') : n)).join('-')} (${c.count})`).join(' · ')}
                </p>
              </div>
            ) : null,
          )}
          {co.depth < 3 ? <p className={`${css.small} ${css.muted}`}>{t('dash.depthCap', { depth: co.depth })}</p> : null}
        </Card>
      </div>

      <Simulations />
    </>
  );
}

function HeatCard({ freq, freqObs, weekday }: { freq: number[]; freqObs: number; weekday: WeekdaySel }) {
  const { t } = useTranslation();
  const { analysis: a, fmt, rules } = useGame();
  const [mode, setMode] = useState<'freq' | 'delay'>('freq');
  if (!a) return null;
  const main = a.pools[0]!;
  const empty = mode === 'freq' ? freqObs === 0 : a.observations === 0;
  const values = mode === 'freq' ? freq.map((c) => c / Math.max(1, freqObs)) : main.delayZ;
  return (
    <Card
      title={t('dash.heatmapTitle')}
      actions={
        <div className={css.seg} role="group" aria-label={t('dash.heatmapTitle')}>
          <button type="button" aria-pressed={mode === 'freq'} onClick={() => setMode('freq')}>
            {t('dash.heatFreq')}
          </button>
          <button type="button" aria-pressed={mode === 'delay'} onClick={() => setMode('delay')}>
            {t('dash.heatDelay')}
          </button>
        </div>
      }
    >
      {empty ? (
        <p className={css.muted} data-testid="heat-empty">
          {t(weekday === 'all' ? 'fresh.noDraws' : 'dash.weekdayEmpty')}
        </p>
      ) : (
        <BoardHeatmap
          title={t('dash.heatmapTitle')}
          desc={t('dash.heatDesc', { metric: t(mode === 'freq' ? 'dash.heatFreq' : 'dash.heatDelay') })}
          min={main.min}
          size={main.size}
          zeroPad={rules.mainPool.zeroPad}
          cols={rules.boardCols}
          values={values}
          unit={mode === 'freq' ? 'percent' : 'z'}
          head={[t('chart.number'), t(mode === 'freq' ? 'dash.heatFreq' : 'dash.heatDelay')]}
          fmt={fmt}
        />
      )}
      {mode === 'delay' && weekday !== 'all' ? (
        <p className={`${css.small} ${css.muted}`} data-testid="heat-delay-note">
          {t('dash.delayNote')}
        </p>
      ) : null}
    </Card>
  );
}

function Simulations() {
  const { t } = useTranslation();
  const g = useGame();
  const { rpc, fmt, rules, trialCap } = g;
  const [trials, setTrials] = useState(100000);
  const [mc, setMc] = useState<MonteCarloResult | null>(null);
  const [mcProg, setMcProg] = useState<number | null>(null);
  const jobRef = useRef<{ cancel: () => void } | null>(null);
  const [bt, setBt] = useState<BacktestResult | null>(null);
  const [btBusy, setBtBusy] = useState(false);
  const odds = useOdds();
  const [strategy, setStrategy] = useState<'hot' | 'overdue'>('hot');
  if (!rpc || g.status !== 'ready') return null;
  const effective = trialCap ? Math.min(trials, trialCap) : trials;
  const picks = g.tickets[0]?.pools[0]?.length ?? rules.mainPool.minPick;
  const evRow = odds?.find((r) => r.picks === picks) ?? odds?.[0];
  const exactEv = evRow ? evRow.tiers.reduce((acc, x) => acc + x.p * (g.prizes[x.key] ?? 0), 0) - evRow.cost : 0;

  const runMc = async () => {
    setMc(null);
    setMcProg(0);
    const ticket = g.tickets[0] ?? undefined;
    const job = rpc.call('MONTE_CARLO', { trials: effective, seed: Date.now() % 2 ** 31, ticket, maxTrials: trialCap ?? undefined, prizes: Object.keys(g.prizes).length ? g.prizes : undefined }, { onProgress: setMcProg });
    jobRef.current = job;
    try {
      setMc(await job.promise);
    } catch {
      /* cancelled or superseded */
    } finally {
      setMcProg(null);
    }
  };
  const runBt = async () => {
    setBtBusy(true);
    try {
      setBt(await rpc.call('BACKTEST', { strategy, eraScope: 'all' }).promise);
    } catch {
      /* cancelled */
    } finally {
      setBtBusy(false);
    }
  };
  return (
    <Card title={t('dash.simTitle')}>
      <div className={css.grid}>
        <div className={css.panel}>
          <h3 className={css.h3}>{t('dash.mcTitle')}</h3>
          <p className={css.small}>{t('dash.mcBody')}</p>
          <div className={css.row}>
            <label className={css.field}>
              <span className={css.label}>{t('dash.trials')}</span>
              <select className={css.select} value={trials} onChange={(e) => setTrials(Number(e.target.value))}>
                {[1000, 10000, 100000].map((n) => (
                  <option key={n} value={n}>
                    {fmt.n(n)}
                  </option>
                ))}
              </select>
            </label>
            <button type="button" className={`${css.btn} ${css.btnPrimary}`} disabled={mcProg !== null} onClick={runMc}>
              {t('dash.run')}
            </button>
          </div>
          {trialCap && trials > trialCap ? <p className={`${css.small} ${css.muted}`}>{t('dash.mobileGuard', { cap: fmt.n(trialCap) })}</p> : null}
          {mcProg !== null ? <Progress fraction={mcProg} onCancel={() => jobRef.current?.cancel()} label={t('dash.mcTitle')} /> : null}
          {mc ? (
            <>
              <p className={css.num}>
                {t('dash.meanHits')}: {fmt.n(mc.meanHits, { maximumFractionDigits: 4 })} · {t('dash.expectedHits')}: {fmt.n(mc.expectedMeanHits, { maximumFractionDigits: 4 })} · n = {fmt.n(mc.trials)}
              </p>
              {mc.netPerTrial !== null && mc.netStdErr !== null ? (
                <p className={css.num}>{t('dash.mcNet', { net: fmt.cur(mc.netPerTrial), se: fmt.cur(mc.netStdErr), ev: fmt.cur(exactEv) })}</p>
              ) : null}
              <LineChart title={t('dash.mcTitle')} desc={t('dash.mcBody')} points={mc.convergence.map((c) => ({ x: c.trial, y: c.value }))} reference={mc.expectedMeanHits} fmt={fmt} head={[t('dash.trials'), t('dash.meanHits')]} />
              {!mc.completed ? <p className={css.small}>{t('dash.cancelled', { n: fmt.n(mc.trials) })}</p> : null}
            </>
          ) : null}
        </div>
        <div className={css.panel}>
          <h3 className={css.h3}>{t('dash.btTitle')}</h3>
          <p className={css.small}>{t('dash.btBody')}</p>
          <div className={css.row}>
            <label className={css.field}>
              <span className={css.label}>{t('dash.strategy')}</span>
              <select className={css.select} value={strategy} onChange={(e) => setStrategy(e.target.value as 'hot' | 'overdue')}>
                <option value="hot">{t('dash.hot')}</option>
                <option value="overdue">{t('dash.overdue')}</option>
              </select>
            </label>
            <button type="button" className={`${css.btn} ${css.btnPrimary}`} disabled={btBusy} onClick={runBt}>
              {t('dash.run')}
            </button>
          </div>
          {bt ? (
            <p className={css.num}>
              {t('dash.btResult', {
                tested: fmt.n(bt.tested),
                mean: fmt.n(bt.meanHits, { maximumFractionDigits: 4 }),
                expected: fmt.n(bt.expectedMeanHits, { maximumFractionDigits: 4 }),
                z: fmt.n(bt.zScore, { maximumFractionDigits: 2 }),
              })}
            </p>
          ) : null}
          {bt ? <p className={`${css.small} ${css.muted}`}>{t('dash.btNote')}</p> : null}
          <HonestyNotice kind="odds" />
        </div>
      </div>
      <span className="sr-only">{rules.slug}</span>
    </Card>
  );
}
