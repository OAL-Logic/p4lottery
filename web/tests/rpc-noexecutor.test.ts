import { afterEach, describe, expect, it, vi } from 'vitest';
import { computeRevision, packDraws } from '../src/contracts';
import { RpcClient, type WorkerLike } from '../src/worker/client';
import { createHost } from '../src/worker/host';
import type { Request, Response } from '../src/worker/protocol';
import { fixtureRecords, loadFixture } from './helpers';

// the lazily imported fallback chunk fails to load
vi.mock('../src/worker/executor', () => {
  throw new Error('chunk load failed');
});

class StubWorker implements WorkerLike {
  onmessage: ((e: { data: unknown }) => void) | null = null;
  onerror: ((e: unknown) => void) | null = null;
  onmessageerror: ((e: unknown) => void) | null = null;
  hold = false;
  readonly requests: Request[] = [];
  private readonly host: ReturnType<typeof createHost>;

  constructor() {
    this.host = createHost((r: Response) => {
      setTimeout(() => this.onmessage?.({ data: r }), 0);
    });
  }
  postMessage(msg: unknown): void {
    const req = msg as Request;
    this.requests.push(req);
    if (!this.hold) this.host.handle(req);
  }
  crash(): void {
    this.onerror?.(new Error('worker boom'));
  }
  terminate(): void {
    /* noop */
  }
}

let client: RpcClient | null = null;
afterEach(() => {
  client?.dispose();
  client = null;
});

describe('fallback executor unavailable', () => {
  it('init() rejects with a non-recoverable INTERNAL error instead of hanging', async () => {
    const f = loadFixture('br-mega-sena');
    const compact = packDraws(f.rules, fixtureRecords(f));
    client = new RpcClient({ forceFallback: true });
    await expect(client.init(f.rules, compact, computeRevision(compact))).rejects.toMatchObject({
      code: 'INTERNAL',
      recoverable: false,
    });
  });

  it('later calls also reject instead of hanging', async () => {
    const f = loadFixture('br-mega-sena');
    const compact = packDraws(f.rules, fixtureRecords(f));
    client = new RpcClient({ forceFallback: true });
    const rev = computeRevision(compact);
    await client.init(f.rules, compact, rev).catch(() => undefined);
    await expect(client.init(f.rules, compact, 'r2')).rejects.toMatchObject({ code: 'INTERNAL', recoverable: false });
    await expect(client.call('ANALYZE', {}).promise).rejects.toMatchObject({ code: 'INTERNAL', recoverable: false });
  });

  it('rejects in-flight jobs and clears initFlight when a runtime Worker crash fails to load fallback', async () => {
    const f = loadFixture('br-mega-sena');
    const compact = packDraws(f.rules, fixtureRecords(f));
    const rev = computeRevision(compact);
    let stub!: StubWorker;
    client = new RpcClient({ workerFactory: () => (stub = new StubWorker()) });
    await client.init(f.rules, compact, rev);
    stub.hold = true;
    const job = client.call('ANALYZE', {});
    await Promise.resolve(); // allow flush() to send ANALYZE to the Worker
    expect(stub.requests.some((r) => r.type === 'ANALYZE')).toBe(true);
    stub.crash();
    await expect(job.promise).rejects.toMatchObject({ code: 'INTERNAL', recoverable: false });
    expect((client as unknown as { pending: Map<number, unknown> }).pending.size).toBe(0);
    // repeat init() with the same revision must reject instead of returning the stale pre-crash resolved promise
    await expect(client.init(f.rules, compact, rev)).rejects.toMatchObject({ code: 'INTERNAL', recoverable: false });
  });
});
