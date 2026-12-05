import { afterEach, describe, expect, it } from 'vitest';
import { computeRevision, packDraws } from '../src/contracts';
import { RpcClient, type WorkerLike } from '../src/worker/client';
import { createHost } from '../src/worker/host';
import type { Request, Response } from '../src/worker/protocol';
import { fixtureRecords, loadFixture } from './helpers';

/** Fake `Worker`: a MessageChannel in front of the real request handler. */
class FakeWorker implements WorkerLike {
  onmessage: ((e: { data: unknown }) => void) | null = null;
  onerror: ((e: unknown) => void) | null = null;
  onmessageerror: ((e: unknown) => void) | null = null;
  readonly requests: Request[] = [];
  readonly transfers: Transferable[][] = [];
  terminated = false;
  /** Swallow requests (a hung or crashing worker). */
  hold = false;
  throwOnPost: Error | null = null;
  private readonly ch = new MessageChannel();
  private readonly host: ReturnType<typeof createHost>;

  constructor() {
    this.host = createHost((r: Response) => this.ch.port2.postMessage(r));
    this.ch.port2.onmessage = (e) => {
      if (!this.hold) this.host.handle(e.data as Request);
    };
    this.ch.port1.onmessage = (e) => this.onmessage?.({ data: e.data });
  }
  postMessage(msg: unknown, transfer: Transferable[] = []): void {
    if (this.throwOnPost) throw this.throwOnPost;
    this.requests.push(msg as Request);
    this.transfers.push(transfer);
    this.ch.port1.postMessage(msg, transfer);
  }
  /** Deliver a frame as if the worker sent it. */
  inject(frame: Response): void {
    this.onmessage?.({ data: frame });
  }
  crash(): void {
    this.onerror?.(new Error('boom'));
  }
  terminate(): void {
    this.terminated = true;
    this.ch.port1.close();
    this.ch.port2.close();
  }
  /** Wait until `pred()` holds without hard-coded sleeps. */
  async waitFor(pred: () => boolean, timeoutMs = 500): Promise<void> {
    const end = Date.now() + timeoutMs;
    while (!pred()) {
      if (Date.now() > end) throw new Error('Timed out waiting for FakeWorker condition');
      await new Promise((r) => setTimeout(r, 2));
    }
  }
  count(type: string) {
    return this.requests.filter((r) => r.type === type).length;
  }
}

let client: RpcClient | null = null;
let fake: FakeWorker | null = null;
afterEach(() => {
  client?.dispose();
  fake?.terminate();
  client = null;
  fake = null;
});

function make(opts: { factory?: () => WorkerLike } = {}) {
  const f = loadFixture('br-mega-sena');
  const compact = packDraws(f.rules, fixtureRecords(f));
  const rev = computeRevision(compact);
  client = new RpcClient({ workerFactory: opts.factory ?? (() => (fake = new FakeWorker())) });
  return { f, compact, rev, client };
}

describe('RpcClient with an injected Worker', () => {
  it('transfers a copy on INIT and discards stale frames', async () => {
    const { f, compact, rev, client } = make();
    await client.init(f.rules, compact, rev);
    expect(client.mode).toBe('worker');
    const w = fake!;
    // the worker got the copy's buffers (detached); the caller's arrays are intact
    expect(w.transfers[0]).toHaveLength(4);
    for (const t of w.transfers[0]!) expect((t as ArrayBuffer).byteLength).toBe(0);
    expect(compact.values.byteLength).toBeGreaterThan(0);
    expect(compact.contestIds.buffer.byteLength).toBeGreaterThan(0);

    const ok = await client.call('ANALYZE', { eraScope: 'active' }).promise;
    expect(ok.observations).toBe(500);

    // a late frame from an older revision and one from another game are dropped
    w.inject({ type: 'RESULT', fence: { jobId: 999, gameSlug: f.rules.slug, datasetRevision: 'old' }, kind: 'ANALYZE', result: {} });
    w.inject({ type: 'PROGRESS', fence: { jobId: 999, gameSlug: 'xx/other', datasetRevision: rev }, fraction: 0.5 });
    expect(client.droppedFrames).toBe(2);
  });

  it('starts the fallback when the Worker constructor throws', async () => {
    const { f, compact, rev, client } = make({
      factory: () => {
        throw new Error('no workers here');
      },
    });
    await client.init(f.rules, compact, rev);
    expect(client.mode).toBe('fallback');
    expect((await client.call('ANALYZE', {}).promise).observations).toBe(500);
  });

  it('a crash after INIT hydrates the fallback and later calls succeed', async () => {
    const { f, compact, rev, client } = make();
    await client.init(f.rules, compact, rev);
    fake!.crash();
    expect(client.mode).toBe('fallback');
    expect(fake!.terminated).toBe(true);
    const r = await client.call('ANALYZE', { eraScope: 'active' }).promise;
    expect(r.observations).toBe(500);
    // a second crash event from the dead worker is ignored
    fake!.crash();
    expect((await client.call('ODDS', {}).promise).length).toBeGreaterThan(0);
  });

  it('a crash with an in-flight job re-sends it to the fallback', async () => {
    const { f, compact, rev, client } = make();
    await client.init(f.rules, compact, rev);
    fake!.hold = true; // the worker never answers
    const a = client.call('ANALYZE', {});
    const b = client.call('ODDS', {});
    await fake!.waitFor(() => fake!.count('ANALYZE') === 1 && fake!.count('ODDS') === 1);
    fake!.crash();
    const [ra, rb] = await Promise.all([a.promise, b.promise]);
    expect(ra.observations).toBe(500);
    expect(rb.length).toBeGreaterThan(0);
  });

  it('a crash while INIT is in flight still hydrates the fallback', async () => {
    const { f, compact, rev, client } = make();
    fake!.hold = true;
    const init = client.init(f.rules, compact, rev);
    await fake!.waitFor(() => fake!.count('INIT') === 1);
    fake!.crash();
    await init;
    expect((await client.call('ANALYZE', {}).promise).observations).toBe(500);
    // caller arrays survive: replay rebuilt the request from the uncloned record
    expect(compact.values.byteLength).toBeGreaterThan(0);
  });

  it('a crash before INIT lets a later init() hydrate the fallback', async () => {
    const { f, compact, rev, client } = make();
    await Promise.resolve();
    fake!.crash();
    await client.init(f.rules, compact, rev);
    expect(client.mode).toBe('fallback');
    expect((await client.call('ANALYZE', {}).promise).observations).toBe(500);
  });

  it('cancel right after a crash cancels the replayed job', async () => {
    const { f, compact, rev, client } = make();
    await client.init(f.rules, compact, rev);
    fake!.hold = true;
    const job = client.call('MONTE_CARLO', { trials: 5_000_000, seed: 1 });
    await fake!.waitFor(() => fake!.count('MONTE_CARLO') === 1);
    fake!.crash();
    job.cancel();
    await expect(job.promise).rejects.toMatchObject({ code: 'CANCELLED' });
  });

  it('cancel then crash settles an already-sent job CANCELLED instead of replaying it', async () => {
    const { f, compact, rev, client } = make();
    await client.init(f.rules, compact, rev);
    fake!.hold = true; // the CANCEL frame is never handled
    const job = client.call('MONTE_CARLO', { trials: 5_000_000, seed: 1 });
    await fake!.waitFor(() => fake!.count('MONTE_CARLO') === 1);
    job.cancel();
    await fake!.waitFor(() => fake!.count('CANCEL') === 1);
    fake!.crash();
    await expect(job.promise).rejects.toMatchObject({ code: 'CANCELLED' });
    expect((client as unknown as { pending: Map<number, unknown> }).pending.size).toBe(0);
  });

  it('synchronous cancel before flush settles CANCELLED without sending to the Worker', async () => {
    const { f, compact, rev, client } = make();
    await client.init(f.rules, compact, rev);
    const job = client.call('ANALYZE', {});
    job.cancel();
    await expect(job.promise).rejects.toMatchObject({ code: 'CANCELLED' });
    expect(fake!.count('ANALYZE')).toBe(0);
  });

  it('a messageerror switches to the fallback and settles in-flight jobs', async () => {
    const { f, compact, rev, client } = make();
    await client.init(f.rules, compact, rev);
    fake!.hold = true;
    const job = client.call('ANALYZE', {});
    await fake!.waitFor(() => fake!.count('ANALYZE') === 1);
    fake!.onmessageerror?.(new Error('could not deserialize'));
    expect(client.mode).toBe('fallback');
    expect((await job.promise).observations).toBe(500);
  });

  it('a request that throws in the host becomes an INTERNAL error and init() rejects', async () => {
    const { f, compact, rev, client } = make();
    const bad = { ...compact, n: -1 }; // new Int16Array(-1) throws inside buildDataset
    await expect(client.init(f.rules, bad, 'bad-rev')).rejects.toMatchObject({ code: 'INTERNAL', recoverable: true });
    // the worker survived and a valid INIT still works
    await client.init(f.rules, compact, rev);
    expect((await client.call('ANALYZE', {}).promise).observations).toBe(500);
  });

  it('a throwing postMessage rejects only that job with INTERNAL', async () => {
    const { f, compact, rev, client } = make();
    await client.init(f.rules, compact, rev);
    fake!.throwOnPost = Object.assign(new Error('could not be cloned'), { name: 'DataCloneError' });
    const job = client.call('ANALYZE', {});
    await expect(job.promise).rejects.toMatchObject({ code: 'INTERNAL', recoverable: true });
    expect((client as unknown as { pending: Map<number, unknown> }).pending.size).toBe(0);
    fake!.throwOnPost = null;
    expect((await client.call('ANALYZE', {}).promise).observations).toBe(500);
  });

  it('a throwing postMessage on INIT rejects init() and allows a retry', async () => {
    const { f, compact, rev, client } = make();
    fake!.throwOnPost = new Error('clone failed');
    await expect(client.init(f.rules, compact, rev)).rejects.toMatchObject({ code: 'INTERNAL' });
    fake!.throwOnPost = null;
    await client.init(f.rules, compact, rev);
    expect(fake!.count('INIT')).toBe(1);
  });

  it('sends one INIT for an unchanged (gameSlug, datasetRevision)', async () => {
    const { f, compact, rev, client } = make();
    await Promise.all([client.init(f.rules, compact, rev), client.init(f.rules, compact, rev)]);
    await client.init(f.rules, compact, rev);
    expect(fake!.count('INIT')).toBe(1);
    // a bumped revision sends a new INIT and supersedes older jobs
    const old = client.call('BACKTEST', { strategy: 'hot', eraScope: 'all' });
    const superseded = expect(old.promise).rejects.toMatchObject({ code: 'SUPERSEDED' });
    await client.init(f.rules, { ...compact, n: compact.n - 1 }, 'r-new');
    await superseded;
    expect(fake!.count('INIT')).toBe(2);
    await client.init(f.rules, { ...compact, n: compact.n - 1 }, 'r-new');
    expect(fake!.count('INIT')).toBe(2);
  });

  it('overlapping init() for a newer revision preserves dedupe and crash replay for the winning revision', async () => {
    const { f, compact, client } = make();
    fake!.hold = true;
    const first = client.init(f.rules, compact, 'r1');
    await fake!.waitFor(() => fake!.count('INIT') === 1);
    fake!.hold = false;
    const second = client.init(f.rules, { ...compact, n: compact.n - 1 }, 'r2');
    await expect(first).rejects.toMatchObject({ code: 'SUPERSEDED' });
    await second;
    // winning revision stays cached: repeat init sends no third INIT
    await client.init(f.rules, { ...compact, n: compact.n - 1 }, 'r2');
    expect(fake!.count('INIT')).toBe(2);
    // and crash replay still hydrates r2
    fake!.crash();
    const res = await client.call('ANALYZE', { eraScope: 'active' }).promise;
    expect(res.observations).toBe(499);
  });

  it('re-sends INIT when newly supplied designs are passed for the same revision', async () => {
    const { f, compact, rev, client } = make();
    await client.init(f.rules, compact, rev);
    expect(fake!.count('INIT')).toBe(1);
    const designs = [
      {
        schema: 'p4lottery.covering-design' as const,
        version: 1 as const,
        v: 7,
        k: 6,
        t: 5,
        m: 6,
        blocks: [[0, 1, 2, 3, 4, 5]],
        source: 'generated-verified' as const,
        verified: true as const,
      },
    ];
    await client.init(f.rules, compact, rev, designs);
    expect(fake!.count('INIT')).toBe(2);
    const built = await client.call('WHEEL', {
      op: 'build',
      params: { designKey: '7,6,5,6', pool: [1, 2, 3, 4, 5, 6, 7], ticketCost: 6 },
    }).promise;
    expect('tickets' in built ? built.tickets : []).toHaveLength(1);
  });

  it('dispose() while init() awaits fallback startup rejects CANCELLED instead of hanging', async () => {
    const f = loadFixture('br-mega-sena');
    const compact = packDraws(f.rules, fixtureRecords(f));
    const rev = computeRevision(compact);
    client = new RpcClient({ forceFallback: true });
    const p = client.init(f.rules, compact, rev);
    client.dispose();
    await expect(p).rejects.toMatchObject({ code: 'CANCELLED' });
  });

  it('dispose() tolerates a throwing worker.terminate() and detaches handlers', async () => {
    const { f, compact, rev, client } = make();
    await client.init(f.rules, compact, rev);
    fake!.hold = true;
    const job = client.call('ANALYZE', {});
    await fake!.waitFor(() => fake!.count('ANALYZE') === 1);
    const w = fake!;
    const realTerminate = w.terminate.bind(w);
    w.terminate = () => {
      throw new Error('terminate failed');
    };
    expect(() => client.dispose()).not.toThrow();
    w.terminate = realTerminate;
    await expect(job.promise).rejects.toMatchObject({ code: 'CANCELLED' });
    expect(w.onmessage).toBeNull();
    expect(w.onerror).toBeNull();
    expect(w.onmessageerror).toBeNull();
  });

  it('forwards onProgress frames in Worker mode', async () => {
    const { f, compact, rev, client } = make();
    await client.init(f.rules, compact, rev);
    const seen: number[] = [];
    await client.call('MONTE_CARLO', { trials: 50_000, seed: 1 }, { onProgress: (p) => seen.push(p) }).promise;
    expect(seen.length).toBeGreaterThanOrEqual(0);
    // synthetic PROGRESS frame delivered for an active job reaches onProgress
    fake!.hold = true;
    const got: number[] = [];
    const job = client.call('ANALYZE', {}, { onProgress: (p) => got.push(p) });
    await fake!.waitFor(() => fake!.count('ANALYZE') === 1);
    fake!.inject({ type: 'PROGRESS', fence: { jobId: job.jobId, gameSlug: f.rules.slug, datasetRevision: rev }, fraction: 0.42 });
    expect(got).toEqual([0.42]);
    job.cancel();
    fake!.crash();
    await expect(job.promise).rejects.toMatchObject({ code: 'CANCELLED' });
  });
});

describe('createHost error handling', () => {
  it('reports a throwing INIT as ERROR/INTERNAL with the request fence', async () => {
    const f = loadFixture('br-mega-sena');
    const compact = packDraws(f.rules, fixtureRecords(f));
    const frames: Response[] = [];
    const host = createHost((r) => frames.push(r));
    const fence = { jobId: 7, gameSlug: f.rules.slug, datasetRevision: 'x' };
    host.handle({ type: 'INIT', fence, params: { rules: f.rules, draws: { ...compact, n: -1 } } });
    await new Promise((r) => setTimeout(r, 5));
    expect(frames).toHaveLength(1);
    expect(frames[0]).toMatchObject({ type: 'ERROR', fence, error: { code: 'INTERNAL', recoverable: true } });
    expect(host.activeJobs()).toBe(0);
  });

  it('ignores malformed messages lacking req or fence without throwing', () => {
    const frames: Response[] = [];
    const host = createHost((r) => frames.push(r));
    expect(() => host.handle(null as unknown as Request)).not.toThrow();
    expect(() => host.handle({ type: 'ANALYZE' } as unknown as Request)).not.toThrow();
    expect(frames).toHaveLength(0);
  });
});
