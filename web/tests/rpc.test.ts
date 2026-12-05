import { afterEach, describe, expect, it } from 'vitest';
import { packDraws, computeRevision } from '../src/contracts';
import { RpcClient, RpcClientError } from '../src/worker/client';
import { MainThreadChunkedExecutor } from '../src/worker/executor';
import { createHost } from '../src/worker/host';
import type { Response } from '../src/worker/protocol';
import { analyze, rankTicket } from '../src/engine';
import { fixtureDataset, fixtureRecords, loadFixture } from './helpers';

let client: RpcClient | null = null;
afterEach(() => client?.dispose());

async function setup(name = 'br-mega-sena') {
  const f = loadFixture(name);
  const compact = packDraws(f.rules, fixtureRecords(f));
  const rev = computeRevision(compact);
  client = new RpcClient({ forceFallback: true });
  await client.init(f.rules, compact, rev);
  return { f, client, rev, compact };
}

describe('typed RPC (main-thread fallback host)', () => {
  it('INIT once, then ANALYZE returns a trimmed result', async () => {
    const { client } = await setup();
    const r = await client.call('ANALYZE', { eraScope: 'active' }).promise;
    expect(r.observations).toBe(500);
    expect((r as any).series).toBeUndefined();
    expect(client.mode).toBe('fallback');
  });

  it('latest-wins: a newer GENERATE supersedes the older one', async () => {
    const { client, f } = await setup();
    const slow = { pickCount: 6, fixed: [], excluded: [], count: 5, seed: 1, filters: { sum: [-9, -1] as [number, number] }, maxAttempts: 400000 };
    const a = client.call('GENERATE', slow);
    await new Promise((r) => setTimeout(r, 30));
    const b = client.call('GENERATE', { pickCount: 6, fixed: [], excluded: [], count: 3, seed: 2 });
    const res = await Promise.allSettled([a.promise, b.promise]);
    expect(res[0].status).toBe('rejected');
    expect((res[0] as PromiseRejectedResult).reason).toBeInstanceOf(RpcClientError);
    expect((res[0] as PromiseRejectedResult).reason.code).toBe('CANCELLED');
    expect(res[1].status).toBe('fulfilled');
    expect((res[1] as PromiseFulfilledResult<any>).value.tickets.length).toBe(3);
    void f;
  });

  it('latest-wins: a newer RANK pre-empts the running one (cooperative)', async () => {
    const { client } = await setup();
    const t = { pools: [[3, 11, 19, 27, 35, 53]] };
    const many = Array.from({ length: 2_000_000 }, () => t);
    const a = client.call('RANK', { tickets: many });
    await new Promise((r) => setTimeout(r, 120));
    const b = client.call('RANK', { tickets: [t, { pools: [[1, 2, 3, 4, 5, 6]] }] });
    const res = await Promise.allSettled([a.promise, b.promise]);
    expect(res[0].status).toBe('rejected');
    expect((res[0] as PromiseRejectedResult).reason.code).toBe('CANCELLED');
    expect(res[1].status).toBe('fulfilled');
    expect((res[1] as PromiseFulfilledResult<any>).value).toHaveLength(2);
  });

  for (const name of ['br-mega-sena', 'br-lotofacil', 'us-powerball']) {
    it(`RANK through the host equals rankTicket per ticket (${name})`, async () => {
      const { client, f } = await setup(name);
      const rules = f.rules;
      const k = rules.mainPool.drawCount;
      const span = rules.mainPool.max - rules.mainPool.min + 1;
      const gcd = (x: number, y: number): number => (y ? gcd(y, x % y) : x);
      let stride = 2;
      while (gcd(stride, span) !== 1) stride++; // distinct numbers within one ticket
      // 130 tickets cross the (i & 63) === 63 yield boundary twice; every 10th has the wrong size
      const tickets = Array.from({ length: 130 }, (_, i) => {
        const main = Array.from({ length: i % 10 === 9 ? k - 1 : k }, (_, j) => rules.mainPool.min + ((i * 7 + j * stride) % span));
        return { pools: [main] };
      });
      const ds = fixtureDataset(f);
      const a = analyze(ds, { eraScope: 'active', cooccurrence: false });
      const last = Array.from({ length: k }, (_, j) => ds.values[(ds.n - 1) * ds.perDraw + ds.poolStart[0]! + j]!);
      const expected = tickets.map((t) => rankTicket(a, t, last, k, rules.mainPool.min));
      const got = await client.call('RANK', { tickets }).promise;
      expect(got).toHaveLength(130);
      expect(got).toEqual(expected);
      expect(got.some((r) => r.applicable)).toBe(true);
    });
  }

  it('discards frames after a datasetRevision bump (fence)', async () => {
    const { client, f, compact } = await setup();
    const job = client.call('BACKTEST', { strategy: 'hot', eraScope: 'all' });
    const next = { ...compact, n: compact.n - 1 };
    const outcome = expect(job.promise).rejects.toMatchObject({ code: 'SUPERSEDED' });
    await client.init(f.rules, next, 'r-new');
    await outcome;
    const ok = await client.call('ANALYZE', {}).promise;
    expect(ok.observations).toBeGreaterThan(0);
  });

  it('CANCEL stops a 5M-trial Monte Carlo within 100 ms', async () => {
    const { client } = await setup('br-lotomania');
    const job = client.call('MONTE_CARLO', { trials: 5_000_000, seed: 1 });
    await new Promise((r) => setTimeout(r, 120));
    const t0 = performance.now();
    job.cancel();
    await expect(job.promise).rejects.toMatchObject({ code: 'CANCELLED' });
    expect(performance.now() - t0).toBeLessThan(100 + 40);
  });

  it('unsupported wheel tuple returns recoverable WHEEL_DESIGN_UNAVAILABLE', async () => {
    const { client } = await setup();
    const job = client.call('WHEEL', {
      op: 'build',
      params: { designKey: '40,6,4,6', pool: [], ticketCost: 6 },
    });
    await expect(job.promise).rejects.toMatchObject({ code: 'WHEEL_DESIGN_UNAVAILABLE', recoverable: true });
  });

  it('EVER_WON runs through RPC for a Powerball ticket (per-draw era)', async () => {
    const { client } = await setup('us-powerball');
    const r = await client.call('EVER_WON', { ticket: { pools: [[1, 2, 3, 4, 65], [1]] } }).promise;
    expect(r.eligibleDraws + r.skippedByEra).toBe(1200);
    expect(r.skippedByEra).toBe(504);
  });

  it('CANCEL interrupts a long synchronous-style job (simulate wheel) within 100 ms', async () => {
    const { client } = await setup();
    const pool = Array.from({ length: 12 }, (_, i) => i + 1);
    const tickets = [pool.slice(0, 6), pool.slice(3, 9), pool.slice(6, 12)];
    const job = client.call('WHEEL', { op: 'simulate', params: { tickets, pool, m: 6, t: 3, trials: 400_000_000, seed: 3 } });
    await new Promise((r) => setTimeout(r, 120));
    const t0 = performance.now();
    job.cancel();
    await expect(job.promise).rejects.toMatchObject({ code: 'CANCELLED' });
    expect(performance.now() - t0).toBeLessThan(100 + 40);
  });

  it('CANCEL interrupts EVER_WON on a large history', async () => {
    const { client, f } = await setup();
    // re-init with a very large synthetic history so the scan is long enough to cancel
    const recs = fixtureRecords(f);
    const big = Array.from({ length: 400 }, (_, k) => recs.map((r) => ({ ...r, contestId: r.contestId + k * 10000 }))).flat();
    const compact = packDraws(f.rules, big);
    await client!.init(f.rules, compact, computeRevision(compact));
    const job = client!.call('EVER_WON', { ticket: { pools: [[1, 2, 3, 4, 5, 6]] } });
    job.cancel();
    await expect(job.promise).rejects.toMatchObject({ code: 'CANCELLED' });
  });

  it('MainThreadChunkedExecutor.dispose() stops active cooperative work and emits no further frames', async () => {
    const f = loadFixture('br-lotomania');
    const compact = packDraws(f.rules, fixtureRecords(f));
    const rev = computeRevision(compact);
    const frames: Response[] = [];
    const exec = new MainThreadChunkedExecutor((r) => frames.push(r));
    exec.handle({ type: 'INIT', fence: { jobId: 1, gameSlug: f.rules.slug, datasetRevision: rev }, params: { rules: f.rules, draws: compact } });
    await new Promise((r) => setTimeout(r, 20));
    expect(frames.some((fr) => fr.type === 'RESULT' && fr.fence.jobId === 1)).toBe(true);
    exec.handle({ type: 'MONTE_CARLO', fence: { jobId: 2, gameSlug: f.rules.slug, datasetRevision: rev }, params: { trials: 5_000_000, seed: 1 } });
    await new Promise((r) => setTimeout(r, 60));
    exec.dispose();
    const countAfterDispose = frames.length;
    await new Promise((r) => setTimeout(r, 120));
    expect(frames.length).toBe(countAfterDispose);
    expect((exec as unknown as { host: { activeJobs: () => number } }).host.activeJobs()).toBe(0);
  });

  it('createHost.cancelAll() stops running cooperative work and clears activeJobs', async () => {
    const f = loadFixture('br-lotomania');
    const compact = packDraws(f.rules, fixtureRecords(f));
    const rev = computeRevision(compact);
    const frames: Response[] = [];
    const host = createHost((r) => frames.push(r));
    host.handle({ type: 'INIT', fence: { jobId: 1, gameSlug: f.rules.slug, datasetRevision: rev }, params: { rules: f.rules, draws: compact } });
    host.handle({ type: 'MONTE_CARLO', fence: { jobId: 2, gameSlug: f.rules.slug, datasetRevision: rev }, params: { trials: 5_000_000, seed: 1 } });
    expect(host.activeJobs()).toBeGreaterThanOrEqual(1);
    host.cancelAll();
    await new Promise((r) => setTimeout(r, 100));
    expect(host.activeJobs()).toBe(0);
    expect(frames.some((fr) => fr.type === 'CANCELLED' && fr.fence.jobId === 2)).toBe(true);
  });

  it('RpcClient.dispose() cancels active fallback work cleanly', async () => {
    const { client } = await setup('br-lotomania');
    const job = client.call('MONTE_CARLO', { trials: 5_000_000, seed: 1 });
    await new Promise((r) => setTimeout(r, 60));
    const exec = (client as unknown as { executor: { host: { activeJobs: () => number } } | null }).executor!;
    client.dispose();
    await expect(job.promise).rejects.toMatchObject({ code: 'CANCELLED' });
    await new Promise((r) => setTimeout(r, 100));
    expect(exec.host.activeJobs()).toBe(0);
  });
});
