import type { Ticket } from '../contracts';
import { activePoolSize, type Dataset } from './dataset';
import { SplitMix64 } from './rng';
import { tierOdds } from './odds';

/** Cooperative yield interval in milliseconds. */
const YIELD_MS = 40;

export interface MonteCarloParams {
  trials: number;
  seed: number;
  /** Fixed ticket; when absent a fresh random ticket is drawn each trial. */
  ticket?: Ticket;
  /** Prize per tier key (`main+bonus`). Unlisted tiers pay 0. */
  prizes?: Record<string, number>;
  ticketCost?: number;
  /** Device cap applied by the host (mobile guard). */
  maxTrials?: number;
}

export interface MonteCarloResult {
  trials: number;
  requestedTrials: number;
  capped: boolean;
  histogram: Record<string, number>;
  meanHits: number;
  expectedMeanHits: number;
  netPerTrial: number | null;
  netStdErr: number | null;
  convergence: { trial: number; value: number }[];
  completed: boolean;
}

/** Partial Fisher-Yates over a reusable index buffer: no allocation inside the trial loop. */
function drawInto(rng: SplitMix64, buf: Int32Array, n: number, k: number, out: Int32Array): void {
  for (let i = 0; i < k; i++) {
    const j = i + rng.int(n - i);
    const t = buf[i]!;
    buf[i] = buf[j]!;
    buf[j] = t;
    out[i] = buf[i]!;
  }
}

/**
 * Streaming Monte Carlo with O(1) accumulators (Welford). Memory does not grow with `trials`.
 * Only the tier histogram (bounded by tiers) and <= 200 convergence points are kept.
 */
export async function monteCarlo(
  ds: Dataset,
  p: MonteCarloParams,
  hooks: { shouldStop?: () => boolean; onYield?: (frac: number, processed: number, total: number) => Promise<void> | void; now?: () => number } = {},
): Promise<MonteCarloResult> {
  const rules = ds.rules;
  const cap = p.maxTrials ?? Infinity;
  const trials = Math.min(p.trials, cap);
  const rng = new SplitMix64(p.seed);
  const now = hooks.now ?? (() => performance.now());
  const nPools = 1 + rules.bonusPools.length;
  const sizes = Array.from({ length: nPools }, (_, i) => activePoolSize(ds, i));
  const draws = [rules.mainPool.drawCount, ...rules.bonusPools.map((b) => b.drawCount)];
  const picks = [
    p.ticket?.pools[0]?.length ?? rules.mainPool.minPick,
    ...rules.bonusPools.map((b, i) => p.ticket?.pools[i + 1]?.length ?? b.minPick),
  ];
  const mins = [rules.mainPool.min, ...rules.bonusPools.map((b) => b.min)];
  const bufs = sizes.map((s) => Int32Array.from({ length: s }, (_, i) => i));
  const drawn = draws.map((d) => new Int32Array(d));
  const tick = picks.map((k) => new Int32Array(k));
  const marks = sizes.map((s) => new Uint8Array(s));
  const fixedMarks = p.ticket
    ? sizes.map((s, pi) => {
        const m = new Uint8Array(s);
        for (const v of p.ticket!.pools[pi] ?? []) m[v - mins[pi]!] = 1;
        return m;
      })
    : null;

  const histogram: Record<string, number> = {};
  const hasPrizes = !!p.prizes;
  const cost = p.ticketCost ?? rules.ticketCost;
  let n = 0;
  let meanNet = 0;
  let m2 = 0;
  let totalHits = 0;
  const convergence: { trial: number; value: number }[] = [];
  const stride = Math.max(1, Math.floor(trials / 200));
  let lastYield = now();

  for (let t = 1; t <= trials; t++) {
    let mainHits = 0;
    let bonusHits = 0;
    for (let pi = 0; pi < nPools; pi++) {
      let mk: Uint8Array;
      if (fixedMarks) mk = fixedMarks[pi]!;
      else {
        mk = marks[pi]!;
        mk.fill(0);
        drawInto(rng, bufs[pi]!, sizes[pi]!, picks[pi]!, tick[pi]!);
        for (let j = 0; j < picks[pi]!; j++) mk[tick[pi]![j]!] = 1;
      }
      drawInto(rng, bufs[pi]!, sizes[pi]!, draws[pi]!, drawn[pi]!);
      let h = 0;
      for (let j = 0; j < draws[pi]!; j++) h += mk[drawn[pi]![j]!]!;
      if (pi === 0) mainHits = h;
      else bonusHits += h;
    }
    const key = `${mainHits}+${bonusHits}`;
    histogram[key] = (histogram[key] ?? 0) + 1;
    totalHits += mainHits;
    const net = (hasPrizes ? (p.prizes![key] ?? 0) : 0) - cost;
    n++;
    const delta = net - meanNet;
    meanNet += delta / n;
    m2 += delta * (net - meanNet);
    if (t % stride === 0) convergence.push({ trial: t, value: hasPrizes ? meanNet : totalHits / n });
    if ((t & 1023) === 0 && now() - lastYield >= YIELD_MS) {
      await hooks.onYield?.(t / trials, t, trials);
      lastYield = now();
      if (hooks.shouldStop?.()) {
        return finish(false);
      }
    }
  }
  return finish(true);

  function finish(completed: boolean): MonteCarloResult {
    const expected = (picks[0]! * draws[0]!) / sizes[0]!;
    void tierOdds;
    return {
      trials: n,
      requestedTrials: p.trials,
      capped: trials < p.trials,
      histogram,
      meanHits: n ? totalHits / n : 0,
      expectedMeanHits: expected,
      netPerTrial: hasPrizes ? meanNet : null,
      netStdErr: hasPrizes && n > 1 ? Math.sqrt(m2 / (n - 1) / n) : null,
      convergence,
      completed,
    };
  }
}
