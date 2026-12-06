import type { EraScope } from '../contracts';
import { delayZ } from './analyze';
import { observations, outcomeValues, poolMaxAt, type Dataset, poolCapacity } from './dataset';

export type BacktestStrategy = 'hot' | 'overdue';

/** Cooperative yield interval in milliseconds. */
const YIELD_MS = 40;

export interface BacktestParams {
  strategy: BacktestStrategy;
  pickCount?: number;
  /** Share of observations used as warm-up history (default 0.5). */
  warmup?: number;
  eraScope?: EraScope;
}

export interface BacktestResult {
  strategy: BacktestStrategy;
  tested: number;
  pickCount: number;
  hitHistogram: number[];
  meanHits: number;
  expectedMeanHits: number;
  zScore: number;
  series: { t: number; meanHits: number }[];
  note: 'noEdgeClaim';
}

/**
 * Walk-forward replay. For each tested draw the ticket is chosen only from earlier draws.
 * Each draw is evaluated under its own matrix-era pool range.
 */
export async function backtest(
  ds: Dataset,
  p: BacktestParams,
  hooks: { shouldStop?: () => boolean; onYield?: (frac: number, processed: number, total: number) => Promise<void> | void; slice?: () => boolean; now?: () => number } = {},
): Promise<BacktestResult> {
  const rules = ds.rules;
  const main = rules.mainPool;
  const obs = observations(ds, p.eraScope ?? 'all', 0);
  const n = obs.length;
  const pick = p.pickCount ?? main.drawCount;
  const W = Math.max(1, Math.floor(n * (p.warmup ?? 0.5)));
  const maxSize = poolCapacity(ds, 0);
  const freq = new Array<number>(maxSize).fill(0);
  const last = new Array<number>(maxSize).fill(-1);
  const feed = (idx: number) => {
    const vals = outcomeValues(ds, obs[idx]!.i, obs[idx]!.o, 0);
    for (let j = 0; j < vals.length; j++) {
      const off = vals[j]! - main.min;
      if (off >= 0 && off < maxSize) {
        freq[off]!++;
        last[off] = idx;
      }
    }
  };
  for (let idx = 0; idx < W && idx < n; idx++) feed(idx);

  const hist = new Array<number>(pick + 1).fill(0);
  let total = 0;
  let tested = 0;
  let varSum = 0;
  let expSum = 0;
  const series: { t: number; meanHits: number }[] = [];
  const stride = Math.max(1, Math.floor((n - W) / 200));
  /** Tested-draw count: observations after the warm-up. */
  const testedTotal = Math.max(0, n - W);
  const now = hooks.now ?? (() => performance.now());
  let lastYield = now();
  for (let idx = W; idx < n; idx++) {
    const ob = obs[idx]!;
    const e = ds.eraIdx[ob.i]!;
    const poolSize = poolMaxAt(ds, e, 0) - main.min + 1;
    const cand: number[] = [];
    for (let off = 0; off < poolSize; off++) cand.push(off);
    if (p.strategy === 'hot') cand.sort((a, b) => freq[b]! - freq[a]! || a - b);
    else cand.sort((a, b) => idx - last[b]! - (idx - last[a]!) || a - b);
    const ticket = new Set(cand.slice(0, pick));
    const vals = outcomeValues(ds, ob.i, ob.o, 0);
    let hits = 0;
    for (let j = 0; j < vals.length; j++) if (ticket.has(vals[j]! - main.min)) hits++;
    hist[hits]!++;
    total += hits;
    tested++;
    const d = main.drawCount;
    const mu = (pick * d) / poolSize;
    expSum += mu;
    varSum += mu * (1 - d / poolSize) * ((poolSize - pick) / Math.max(1, poolSize - 1));
    feed(idx);
    if ((tested - 1) % stride === 0) series.push({ t: tested, meanHits: total / tested });
    if (now() - lastYield >= YIELD_MS) {
      await hooks.onYield?.(tested / testedTotal, tested, testedTotal);
      lastYield = now();
      if (hooks.shouldStop?.()) break;
    }
  }
  void delayZ;
  const meanHits = tested ? total / tested : 0;
  const expectedMeanHits = tested ? expSum / tested : 0;
  const se = tested ? Math.sqrt(varSum) / tested : 0;
  return {
    strategy: p.strategy,
    tested,
    pickCount: pick,
    hitHistogram: hist,
    meanHits,
    expectedMeanHits,
    zScore: se > 0 ? (meanHits - expectedMeanHits) / se : 0,
    series,
    note: 'noEdgeClaim',
  };
}
