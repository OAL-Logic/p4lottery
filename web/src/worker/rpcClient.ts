/**
 * Main-thread side of the typed RPC. It never imports `engine/` statically:
 * heavy math lives in the worker or in the lazily imported fallback host.
 */
import type { CompactDraws, CoveringDesignV1, DrawRulesV1, Fence, RpcError } from '../contracts';
import type { ParamsMap, Request, ResponseOf, ResultMap, WorkerKind } from './protocol';

export class RpcClientError extends Error {
  constructor(
    readonly code: RpcError['code'] | 'CANCELLED' | 'SUPERSEDED',
    message: string,
    readonly recoverable = true,
  ) {
    super(message);
  }
}

interface Pending {
  fence: Fence;
  resolve: (v: unknown) => void;
  reject: (e: unknown) => void;
  onProgress?: (f: number) => void;
}

export interface Job<T> {
  jobId: number;
  promise: Promise<T>;
  cancel: () => void;
}

type Sender = (req: Request, transfer?: Transferable[]) => void;

export class RpcClient {
  private nextId = 1;
  private pending = new Map<number, Pending>();
  private send: Sender | null = null;
  private ready: Promise<void>;
  private active: { gameSlug: string; datasetRevision: string } | null = null;
  private worker: Worker | null = null;
  /** Number of dropped stale frames (diagnostics and tests). */
  droppedFrames = 0;
  mode: 'worker' | 'fallback' = 'worker';

  constructor(opts: { forceFallback?: boolean } = {}) {
    this.ready = this.start(!!opts.forceFallback);
  }

  private async start(forceFallback: boolean): Promise<void> {
    if (!forceFallback && typeof Worker !== 'undefined') {
      try {
        const w = new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' });
        w.onmessage = (e: MessageEvent) => this.onResponse(e.data);
        w.onerror = () => {
          if (this.mode === 'worker' && this.pending.size) void this.switchToFallback();
        };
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

  private async switchToFallback(): Promise<void> {
    this.mode = 'fallback';
    this.worker?.terminate();
    this.worker = null;
    const { createHost } = await import('./host');
    const host = createHost((r) => setTimeout(() => this.onResponse(r), 0));
    this.send = (req) => setTimeout(() => host.handle(req), 0);
  }

  private onResponse(msg: ResponseOf): void {
    const p = this.pending.get(msg.fence.jobId);
    if (!p) return;
    // revision fence: frames for another game or an older dataset are discarded silently
    if (
      this.active &&
      (msg.fence.gameSlug !== this.active.gameSlug || msg.fence.datasetRevision !== this.active.datasetRevision)
    ) {
      this.droppedFrames++;
      if (msg.type !== 'PROGRESS') {
        this.pending.delete(msg.fence.jobId);
        p.reject(new RpcClientError('SUPERSEDED', 'Dataset changed'));
      }
      return;
    }
    if (msg.type === 'PROGRESS') {
      p.onProgress?.(msg.fraction);
      return;
    }
    this.pending.delete(msg.fence.jobId);
    if (msg.type === 'RESULT') p.resolve(msg.result);
    else if (msg.type === 'CANCELLED') p.reject(new RpcClientError('CANCELLED', 'Cancelled'));
    else p.reject(new RpcClientError(msg.error.code, msg.error.message, msg.error.recoverable));
  }

  /** Hydrate the worker once per `(gameSlug, datasetRevision)`. */
  async init(rules: DrawRulesV1, draws: CompactDraws, datasetRevision: string, designs?: CoveringDesignV1[]): Promise<void> {
    await this.ready;
    this.active = { gameSlug: rules.slug, datasetRevision };
    // jobs from an older game or revision are superseded
    for (const [id, p] of this.pending) {
      if (p.fence.gameSlug !== rules.slug || p.fence.datasetRevision !== datasetRevision) {
        this.pending.delete(id);
        p.reject(new RpcClientError('SUPERSEDED', 'Dataset changed'));
      }
    }
    const copy: CompactDraws = {
      n: draws.n,
      contestIds: draws.contestIds.slice(),
      days: draws.days.slice(),
      values: draws.values.slice(),
      attrs: draws.attrs.slice(),
    };
    const transfer = this.mode === 'worker' ? [copy.contestIds.buffer, copy.days.buffer, copy.values.buffer, copy.attrs.buffer] : [];
    await this.dispatch('INIT', { rules, draws: copy, designs }, { transfer });
  }

  call<K extends Exclude<WorkerKind, 'INIT'>>(
    type: K,
    params: ParamsMap[K],
    opts: { onProgress?: (f: number) => void } = {},
  ): Job<ResultMap[K]> {
    return this.dispatchJob(type, params, opts) as Job<ResultMap[K]>;
  }

  private dispatch<K extends WorkerKind>(type: K, params: ParamsMap[K], opts: { transfer?: Transferable[] } = {}) {
    return this.dispatchJob(type, params, opts).promise as Promise<ResultMap[K]>;
  }

  private dispatchJob(
    type: WorkerKind,
    params: unknown,
    opts: { onProgress?: (f: number) => void; transfer?: Transferable[] },
  ): Job<unknown> {
    if (!this.active) throw new RpcClientError('NOT_INITIALIZED', 'Call init() first');
    const jobId = this.nextId++;
    const fence: Fence = { jobId, gameSlug: this.active.gameSlug, datasetRevision: this.active.datasetRevision };
    const promise = new Promise<unknown>((resolve, reject) => {
      this.pending.set(jobId, { fence, resolve, reject, onProgress: opts.onProgress });
    });
    void this.ready.then(() => this.send!({ type, fence, params } as Request, opts.transfer));
    return { jobId, promise, cancel: () => this.cancel(jobId) };
  }

  cancel(targetJobId: number): void {
    const p = this.pending.get(targetJobId);
    if (!p) return;
    void this.ready.then(() =>
      this.send!({ type: 'CANCEL', fence: { ...p.fence, jobId: this.nextId++ }, targetJobId }),
    );
  }

  dispose(): void {
    this.worker?.terminate();
    for (const p of this.pending.values()) p.reject(new RpcClientError('CANCELLED', 'Disposed'));
    this.pending.clear();
  }
}
