import { afterEach, describe, expect, it } from 'vitest';
import { packDraws, computeRevision } from '../src/contracts';
import { RpcClient, RpcClientError } from '../src/worker/rpcClient';
import { fixtureRecords, loadFixture } from './helpers';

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

  it('latest-wins: a newer RANK supersedes the older one', async () => {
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
});
