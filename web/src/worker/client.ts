/**
 * Main-thread side of the typed RPC. It never imports `engine/` statically:
 * heavy math lives in the worker or in the lazily imported `MainThreadChunkedExecutor`.
 *
 * Failure model: if the Worker cannot start or crashes at any time, the client switches to the executor,
 * replays the last `INIT`, and re-sends in-flight jobs. Every engine job is pure for a given
 * `(draws, params)` and `GENERATE`/`MONTE_CARLO` carry a `seed`, so a replay returns the same result.
 */
import type { CompactDraws, CoveringDesignV1, DrawRulesV1, Fence, RpcError } from '../contracts';
import type { ParamsMap, ProgressInfo, Request, ResponseOf, ResultMap, WorkerKind } from './protocol';

export class RpcClientError extends Error {
  constructor(
    readonly code: RpcError['code'] | 'CANCELLED' | 'SUPERSEDED',
    message: string,
    readonly recoverable = true,
  ) {
    super(message);
  }
}

/** The subset of `Worker` the client uses. Tests inject a fake through `workerFactory`. */
export interface WorkerLike {
  onmessage: ((e: { data: unknown }) => void) | null;
  onerror: ((e: unknown) => void) | null;
  /** Optional: a response that could not be deserialized. */
  onmessageerror?: ((e: unknown) => void) | null;
  postMessage(msg: unknown, transfer?: Transferable[]): void;
  terminate(): void;
}

export interface RpcClientOptions {
  forceFallback?: boolean;
  workerFactory?: () => WorkerLike;
}

/** `info` is `undefined` when the frame carries no `processed` / `total`; one-argument callers stay valid. */
export type ProgressCallback = (fraction: number, info?: ProgressInfo) => void;

interface Pending {
  fence: Fence;
  req: Request;
  transfer?: Transferable[];
  resolve: (v: unknown) => void;
  reject: (e: unknown) => void;
  onProgress?: ProgressCallback;
  /** Transport generation the request was last sent to; -1 while unsent. */
  sentGen: number;
  /** `cancel()` ran: never re-send this job after a crash. */
  cancelRequested: boolean;
}

/** Last hydration payload, kept uncloned so a fallback host can be hydrated after a crash. */
interface InitRecord {
  rules: DrawRulesV1;
  draws: CompactDraws;
  datasetRevision: string;
  designs?: CoveringDesignV1[];
}

export interface Job<T> {
  jobId: number;
  promise: Promise<T>;
  cancel: () => void;
}

type Sender = (req: Request, transfer?: Transferable[]) => void;

const sameDataset = (a: { gameSlug: string; datasetRevision: string }, b: { gameSlug: string; datasetRevision: string }) =>
  a.gameSlug === b.gameSlug && a.datasetRevision === b.datasetRevision;

const errMessage = (e: unknown) => (e instanceof Error ? e.message : String(e));

export class RpcClient {
  private nextId = 1;
  private pending = new Map<number, Pending>();
  private send: Sender | null = null;
  private ready: Promise<void>;
  private active: { gameSlug: string; datasetRevision: string } | null = null;
  private worker: WorkerLike | null = null;
  private executor: { handle: Sender; dispose: () => void } | null = null;
  private lastInit: InitRecord | null = null;
  private initFlight: { gameSlug: string; datasetRevision: string; promise: Promise<void> } | null = null;
  /** Bumped on every transport change; a request sent in an older generation was lost with it. */
  private gen = 0;
  private disposed = false;
  /** Number of dropped stale frames (diagnostics and tests). */
  droppedFrames = 0;
  mode: 'worker' | 'fallback' = 'worker';

  constructor(opts: RpcClientOptions = {}) {
    this.ready = this.start(!!opts.forceFallback, opts.workerFactory);
  }

  private async start(forceFallback: boolean, factory?: () => WorkerLike): Promise<void> {
    const make = factory ?? (typeof Worker !== 'undefined' ? defaultWorkerFactory : undefined);
    if (!forceFallback && make) {
      try {
        const w = make();
        w.onmessage = (e) => this.onResponse(e.data as ResponseOf);
        // a crash at any time (script load failure, uncaught error) moves the client to the fallback
        const crashed = () => {
          if (this.worker === w) this.ready = this.switchToFallback();
        };
        w.onerror = crashed;
        // an undeserializable response would leave its job pending forever
        w.onmessageerror = crashed;
        this.worker = w;
        this.send = (req, transfer) => w.postMessage(req, transfer ?? []);
        this.mode = 'worker';
        return;
      } catch {
        /* fall through to the main-thread fallback */
      }
    }
    await this.switchToFallback();
  }

  /** The synchronous part detaches the dead Worker so no new request reaches it. */
  private async switchToFallback(): Promise<void> {
    this.mode = 'fallback';
    const w = this.worker;
    this.worker = null;
    this.send = null;
    if (w) {
      w.onmessage = null;
      w.onerror = null;
      w.onmessageerror = null;
      try {
        w.terminate();
      } catch {
        /* already dead */
      }
    }
    if (this.disposed) return;
    let exec: { handle: Sender; dispose: () => void };
    try {
      const { MainThreadChunkedExecutor } = await import('./executor');
      exec = new MainThreadChunkedExecutor((r) => this.onResponse(r));
    } catch (e) {
      // no engine at all: every job fails with a non-recoverable error instead of hanging
      const err = new RpcClientError('INTERNAL', `Fallback executor unavailable: ${errMessage(e)}`, false);
      this.initFlight = null;
      this.lastInit = null;
      this.send = () => {
        throw err;
      };
      for (const [id, p] of [...this.pending]) this.settle(id, p, err);
      return;
    }
    if (this.disposed) {
      exec.dispose();
      return;
    }
    this.executor = exec;
    this.gen++;
    this.send = (req) => exec.handle(req);
    this.replay();
  }

  /** Hydrate the new host, then re-send what the dead transport lost, in submission order. */
  private replay(): void {
    const init = this.lastInit;
    const hasInitJob = [...this.pending.values()].some(
      (p) => p.req.type === 'INIT' && !p.cancelRequested && (!this.active || sameDataset(p.fence, this.active)),
    );
    if (init && !hasInitJob) {
      const { req } = this.initRequest(init, this.nextId++);
      this.sendQuiet(req); // internal job: its RESULT has no pending entry and is ignored
    }
    for (const [id, p] of [...this.pending]) {
      if (this.active && !sameDataset(p.fence, this.active)) this.settle(id, p, new RpcClientError('SUPERSEDED', 'Dataset changed'));
      else if (p.cancelRequested) this.settle(id, p, new RpcClientError('CANCELLED', 'Cancelled'));
      else {
        if (p.sentGen >= 0 && p.sentGen !== this.gen && p.req.type === 'INIT' && init) {
          const rebuilt = this.initRequest(init, id);
          p.req = rebuilt.req;
          p.transfer = rebuilt.transfer;
        }
        this.flush(id);
      }
    }
  }

  private settle(id: number, p: Pending, err: unknown): void {
    this.pending.delete(id);
    p.reject(err);
  }

  /** Send one pending request to the live transport; a throwing send rejects only that job. */
  private flush(id: number): void {
    const p = this.pending.get(id);
    if (!p) return;
    if (p.cancelRequested) {
      this.settle(id, p, new RpcClientError('CANCELLED', 'Cancelled'));
      return;
    }
    if (!this.send || p.sentGen === this.gen) return;
    p.sentGen = this.gen;
    try {
      this.send(p.req, p.transfer);
    } catch (e) {
      this.settle(id, p, e instanceof RpcClientError ? e : new RpcClientError('INTERNAL', `postMessage failed: ${errMessage(e)}`, true));
    }
  }

  private sendQuiet(req: Request): void {
    try {
      this.send?.(req);
    } catch {
      /* best effort: CANCEL and replay hydration need no reply */
    }
  }

  private initRequest(init: InitRecord, jobId: number): { req: Request; transfer: Transferable[] } {
    const d = init.draws;
    // the Worker receives a copy it may own; the caller's arrays stay intact
    const copy: CompactDraws = {
      n: d.n,
      contestIds: d.contestIds.slice(),
      days: d.days.slice(),
      values: d.values.slice(),
      attrs: d.attrs.slice(),
    };
    const fence: Fence = { jobId, gameSlug: init.rules.slug, datasetRevision: init.datasetRevision };
    const transfer =
      this.mode === 'worker' ? [copy.contestIds.buffer, copy.days.buffer, copy.values.buffer, copy.attrs.buffer] : [];
    return { req: { type: 'INIT', fence, params: { rules: init.rules, draws: copy, designs: init.designs } }, transfer };
  }

  private onResponse(msg: ResponseOf): void {
    const a = this.active;
    // revision fence: frames for another game or an older dataset are discarded
    if (a && !sameDataset(msg.fence, a)) {
      this.droppedFrames++;
      const p = this.pending.get(msg.fence.jobId);
      if (p && msg.type !== 'PROGRESS') this.settle(msg.fence.jobId, p, new RpcClientError('SUPERSEDED', 'Dataset changed'));
      return;
    }
    const p = this.pending.get(msg.fence.jobId);
    if (!p) return;
    if (msg.type === 'PROGRESS') {
      const { processed, total } = msg;
      // a frame without both counters (an older host) reports the fraction only
      p.onProgress?.(msg.fraction, Number.isInteger(processed) && Number.isInteger(total) ? { processed: processed!, total: total! } : undefined);
      return;
    }
    this.pending.delete(msg.fence.jobId);
    if (msg.type === 'RESULT') p.resolve(msg.result);
    else if (msg.type === 'CANCELLED') p.reject(new RpcClientError('CANCELLED', 'Cancelled'));
    else p.reject(new RpcClientError(msg.error.code, msg.error.message, msg.error.recoverable));
  }

  /** Hydrate the host once per `(gameSlug, datasetRevision)`; a repeat call with the same pair sends nothing. */
  async init(rules: DrawRulesV1, draws: CompactDraws, datasetRevision: string, designs?: CoveringDesignV1[]): Promise<void> {
    for (let r = this.ready; ; r = this.ready) {
      await r;
      if (r === this.ready) break;
    }
    if (this.disposed) throw new RpcClientError('CANCELLED', 'Disposed');
    const key = { gameSlug: rules.slug, datasetRevision };
    if (this.initFlight && sameDataset(this.initFlight, key) && (!designs || designs === this.lastInit?.designs)) {
      return this.initFlight.promise;
    }
    this.active = key;
    // jobs from an older game or revision are superseded
    for (const [id, p] of [...this.pending]) {
      if (!sameDataset(p.fence, key)) this.settle(id, p, new RpcClientError('SUPERSEDED', 'Dataset changed'));
    }
    const record: InitRecord = { rules, draws, datasetRevision, designs };
    this.lastInit = record;
    const { req, transfer } = this.initRequest(record, this.nextId++);
    const job = this.enqueue(req, transfer, {});
    const flight = {
      ...key,
      promise: (job.promise as Promise<unknown>).then(
        () => undefined,
        (e) => {
          // a failed or superseded INIT leaves the host unhydrated for this pair
          if (this.initFlight === flight) {
            this.initFlight = null;
            this.lastInit = null;
          }
          throw e;
        },
      ),
    };
    this.initFlight = flight;
    return flight.promise;
  }

  call<K extends Exclude<WorkerKind, 'INIT'>>(
    type: K,
    params: ParamsMap[K],
    opts: { onProgress?: ProgressCallback } = {},
  ): Job<ResultMap[K]> {
    if (!this.active) throw new RpcClientError('NOT_INITIALIZED', 'Call init() first');
    const fence: Fence = { jobId: this.nextId++, gameSlug: this.active.gameSlug, datasetRevision: this.active.datasetRevision };
    return this.enqueue({ type, fence, params } as Request, undefined, opts) as Job<ResultMap[K]>;
  }

  private enqueue(req: Request, transfer: Transferable[] | undefined, opts: { onProgress?: ProgressCallback }): Job<unknown> {
    const fence = req.fence;
    const promise = new Promise<unknown>((resolve, reject) => {
      this.pending.set(fence.jobId, { fence, req, transfer, resolve, reject, onProgress: opts.onProgress, sentGen: -1, cancelRequested: false });
    });
    void this.ready.then(() => this.flush(fence.jobId));
    return { jobId: fence.jobId, promise, cancel: () => this.cancel(fence.jobId) };
  }

  cancel(targetJobId: number): void {
    if (!this.pending.has(targetJobId)) return;
    this.pending.get(targetJobId)!.cancelRequested = true; // a crash before CANCEL is handled must not replay the job
    // queued behind the job's own send, and behind a fallback switch when one is running
    void this.ready.then(() => {
      const p = this.pending.get(targetJobId);
      if (p) this.sendQuiet({ type: 'CANCEL', fence: { ...p.fence, jobId: this.nextId++ }, targetJobId });
    });
  }

  dispose(): void {
    this.disposed = true;
    const w = this.worker;
    const exec = this.executor;
    this.worker = null;
    this.executor = null;
    this.send = null;
    this.initFlight = null;
    this.lastInit = null;
    if (w) {
      w.onmessage = null;
      w.onerror = null;
      w.onmessageerror = null;
      try {
        w.terminate();
      } catch {
        /* already dead */
      }
    }
    exec?.dispose();
    for (const p of this.pending.values()) p.reject(new RpcClientError('CANCELLED', 'Disposed'));
    this.pending.clear();
  }
}

function defaultWorkerFactory(): WorkerLike {
  return new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' }) as unknown as WorkerLike;
}
