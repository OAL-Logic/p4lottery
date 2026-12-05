/**
 * Main-thread fallback for the Web Worker. The client loads this module with a dynamic `import()` only
 * when `Worker` is missing or has crashed, so the initial UI chunk carries no engine code.
 *
 * It wraps the same request handler the Worker runs. The handler already yields to the macrotask queue
 * about every `YIELD_MS`; each request and each response frame also crosses one macrotask hop, so the UI
 * thread paints and services input between chunks and a `CANCEL` request can pre-empt a running job.
 */
import { createHost } from './host';
import type { Request, Response } from './protocol';

export class MainThreadChunkedExecutor {
  private readonly host: ReturnType<typeof createHost>;
  private disposed = false;

  /** `post` receives every response frame (one macrotask after the host produced it). */
  constructor(post: (frame: Response) => void) {
    this.host = createHost((frame) => this.hop(() => post(frame)));
  }

  /** Deliver a request to the host on a later macrotask. */
  handle(req: Request): void {
    this.hop(() => this.host.handle(req));
  }

  /** Stop delivering frames and cancel running jobs. */
  dispose(): void {
    this.disposed = true;
    this.host.cancelAll();
  }

  private hop(fn: () => void): void {
    if (this.disposed) return;
    setTimeout(() => {
      if (!this.disposed) fn();
    }, 0);
  }
}
