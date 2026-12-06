/**
 * Request handler shared by the Web Worker and the lazy main-thread fallback.
 * This is the only module that imports `engine/`.
 */
import type { CoveringDesignV1, Fence, RpcError } from '../contracts';
import {
  analyze,
  backtest,
  buildDataset,
  buildWheelSteps,
  diversifyRanked,
  drive,
  everWonSteps,
  generate,
  monteCarlo,
  oddsTable,
  outcomeValues,
  rankTicketsSteps,
  simulateGuaranteeSteps,
  trimAnalysis,
  wheelUnavailable,
  type AnalysisResult,
  type Dataset,
} from '../engine';
import { LATEST_WINS, YIELD_MS, type Request, type Response, type WorkerKind } from './protocol';

interface GameState {
  ds: Dataset;
  revision: string;
  designs: Map<string, CoveringDesignV1>;
  analyses: Map<string, AnalysisResult>;
}

interface Job {
  fence: Fence;
  kind: WorkerKind;
  cancelled: boolean;
}

const yieldMacrotask = () => new Promise<void>((r) => setTimeout(r, 0));

/** Drive a cooperative engine generator with ~40 ms macrotask yields so CANCEL frames are serviced. */
const coop = <T>(g: Parameters<typeof drive<T>>[0], stop: () => boolean) => drive(g, { shouldStop: stop, yieldNow: yieldMacrotask, sliceMs: YIELD_MS });

export function createHost(post: (r: Response) => void, hooks: { now?: () => number } = {}) {
  let state: GameState | null = null;
  const jobs = new Map<number, Job>();

  const fail = (fence: Fence, error: RpcError) => post({ type: 'ERROR', fence, error });

  function cancelJob(id: number) {
    const j = jobs.get(id);
    if (j) j.cancelled = true;
  }

  async function run(job: Job, work: () => Promise<unknown> | unknown, kind: WorkerKind) {
    try {
      const result = await work();
      if (job.cancelled) post({ type: 'CANCELLED', fence: job.fence });
      else post({ type: 'RESULT', fence: job.fence, kind, result });
    } catch (e) {
      const rpc = (e as { rpc?: RpcError }).rpc;
      fail(job.fence, rpc ?? { code: 'INTERNAL', message: e instanceof Error ? e.message : String(e), recoverable: true });
    } finally {
      jobs.delete(job.fence.jobId);
    }
  }

  /** A throwing request must settle its job with ERROR instead of crashing the worker or the main thread. */
  function handle(req: Request): void {
    try {
      dispatch(req);
    } catch (e) {
      if (!req || req.type === 'CANCEL' || !req.fence) return;
      jobs.delete(req.fence.jobId);
      fail(req.fence, { code: 'INTERNAL', message: e instanceof Error ? e.message : String(e), recoverable: true });
    }
  }

  function dispatch(req: Request): void {
    if (!req || !req.fence) return;
    if (req.type === 'CANCEL') {
      if (req.targetJobId !== undefined) cancelJob(req.targetJobId);
      else for (const [id, j] of jobs) if (j.fence.gameSlug === req.fence.gameSlug) cancelJob(id);
      return;
    }
    const fence = req.fence;
    const job: Job = { fence, kind: req.type, cancelled: false };

    if (req.type === 'INIT') {
      const { rules, draws, designs } = req.params;
      const ds = buildDataset(rules, draws);
      // a different game or revision invalidates every running job
      for (const [id, j] of jobs) if (j.fence.gameSlug !== fence.gameSlug || j.fence.datasetRevision !== fence.datasetRevision) cancelJob(id);
      state = {
        ds,
        revision: fence.datasetRevision,
        designs: new Map((designs ?? []).map((d) => [`${d.v},${d.k},${d.t},${d.m}`, d])),
        analyses: new Map(),
      };
      jobs.set(fence.jobId, job);
      void run(job, () => ({ n: draws.n }), 'INIT');
      return;
    }

    if (!state || state.revision !== fence.datasetRevision || state.ds.rules.slug !== fence.gameSlug) {
      fail(fence, { code: 'NOT_INITIALIZED', message: 'Dataset revision not initialized.', recoverable: true });
      return;
    }
    const st = state;
    if (LATEST_WINS.includes(req.type)) {
      for (const [id, j] of jobs) if (j.kind === req.type) cancelJob(id);
    }
    jobs.set(fence.jobId, job);
    const stop = () => job.cancelled;
    const progress = async (fraction: number, processed: number, total: number) => {
      post({ type: 'PROGRESS', fence, fraction, processed, total });
      await yieldMacrotask();
    };

    switch (req.type) {
      case 'ANALYZE':
        void run(job, () => {
          const a = analyze(st.ds, req.params);
          a.datasetRevision = st.revision;
          return trimAnalysis(a);
        }, 'ANALYZE');
        break;
      case 'GENERATE':
        void run(job, async () => {
          const last = lastMain(st.ds);
          return generate(st.ds, { ...req.params, lastDraw: last }, { shouldStop: stop, onYield: async () => yieldMacrotask() });
        }, 'GENERATE');
        break;
      case 'RANK':
        void run(job, () => {
          const a = ensureAnalysis(st, 'active');
          const last = lastMain(st.ds);
          const rules = st.ds.rules;
          const { tickets, diversity } = req.params;
          return coop(
            (function* () {
              const ranks = yield* rankTicketsSteps(a, tickets, last, rules.mainPool.drawCount, rules.mainPool.min);
              return diversity ? yield* diversifyRanked(tickets, ranks, diversity) : ranks;
            })(),
            stop,
          );
        }, 'RANK');
        break;
      case 'EVER_WON':
        void run(job, () => coop(everWonSteps(st.ds, req.params), stop), 'EVER_WON');
        break;
      case 'BACKTEST':
        void run(job, () => backtest(st.ds, req.params, { shouldStop: stop, onYield: progress, now: hooks.now }), 'BACKTEST');
        break;
      case 'MONTE_CARLO':
        void run(job, () => monteCarlo(st.ds, req.params, { shouldStop: stop, onYield: progress, now: hooks.now }), 'MONTE_CARLO');
        break;
      case 'ODDS':
        void run(job, () => oddsTable(st.ds.rules), 'ODDS');
        break;
      case 'WHEEL':
        void run(job, async () => {
          if (req.params.op === 'simulate') return coop(simulateGuaranteeSteps(req.params.params), stop);
          const p = req.params.params;
          const design = p.design ?? (p.designKey ? st.designs.get(p.designKey) : undefined);
          if (!design) {
            const [v, k, t, m] = (p.designKey ?? '0,0,0,0').split(',').map(Number);
            throw Object.assign(new Error('unavailable'), { rpc: wheelUnavailable(v!, k!, t!, m!) });
          }
          const r = await coop(buildWheelSteps({ ...p, design }), stop);
          if (!r) return undefined; // cancelled; run() reports CANCELLED
          if ('code' in r) throw Object.assign(new Error(r.message), { rpc: r });
          return r;
        }, 'WHEEL');
        break;
    }
  }

  /** Cancel every running job; a disposed executor calls this so no work outlives it. */
  function cancelAll(): void {
    for (const id of jobs.keys()) cancelJob(id);
  }

  return { handle, cancelAll, activeJobs: () => jobs.size, yieldMs: YIELD_MS };
}

function lastMain(ds: Dataset): number[] | null {
  if (!ds.n) return null;
  return Array.from(outcomeValues(ds, ds.n - 1, 0, 0));
}

function ensureAnalysis(st: GameState, scope: 'active' | 'all'): AnalysisResult {
  const key = `${scope}`;
  let a = st.analyses.get(key);
  if (!a) {
    a = analyze(st.ds, { eraScope: scope, cooccurrence: false });
    st.analyses.set(key, a);
  }
  return a;
}
