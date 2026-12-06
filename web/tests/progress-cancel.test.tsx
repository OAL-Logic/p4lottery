import { renderToString } from 'react-dom/server';
import { I18nextProvider } from 'react-i18next';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { computeRevision, packDraws } from '../src/contracts';
import { backtest, monteCarlo, observations } from '../src/engine';
import { createI18n, makeFormatter, RESOURCES } from '../src/i18n';
import { RpcClient, type WorkerLike } from '../src/worker/client';
import { createHost } from '../src/worker/host';
import type { Request, Response } from '../src/worker/protocol';
import { cancelOnKey, isCancelKey, Progress } from '../src/ui/components';
import { fixtureDataset, fixtureRecords, loadFixture } from './helpers';

const ctx = vi.hoisted(() => ({ value: null as unknown }));
vi.mock('../src/ui/GameContext', () => ({ useGame: () => ctx.value }));

import { Simulations } from '../src/ui/views/Dashboard';

/** Sparse single pool, high-density single pool, and a primary pool with a bonus pool. */
const GAMES = ['br-mega-sena', 'br-lotofacil', 'us-powerball'] as const;

/** Every read advances 50 ms, so each engine yield check passes and the yield cadence is deterministic. */
const fastClock = () => {
  let c = 0;
  return () => (c += 50);
};

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));
async function until(pred: () => boolean, timeoutMs = 3000) {
  const end = Date.now() + timeoutMs;
  while (!pred()) {
    if (Date.now() > end) throw new Error('timed out');
    await sleep(1);
  }
}

function hostFor(name: string, now?: () => number) {
  const f = loadFixture(name);
  const compact = packDraws(f.rules, fixtureRecords(f));
  const rev = computeRevision(compact);
  const frames: Response[] = [];
  const host = createHost((r) => frames.push(r), { now });
  const fence = (jobId: number) => ({ jobId, gameSlug: f.rules.slug, datasetRevision: rev });
  host.handle({ type: 'INIT', fence: fence(1), params: { rules: f.rules, draws: compact } });
  const progress = (jobId: number) => frames.filter((x): x is Extract<Response, { type: 'PROGRESS' }> => x.type === 'PROGRESS' && x.fence.jobId === jobId);
  const settled = (jobId: number) => frames.some((x) => x.type !== 'PROGRESS' && x.fence.jobId === jobId);
  return { f, host, frames, fence, progress, settled };
}

function checkFrames(frames: { fraction: number; processed?: number; total?: number }[], total: number) {
  expect(frames.length).toBeGreaterThan(1);
  let prev = 0;
  for (const fr of frames) {
    expect(Number.isInteger(fr.processed)).toBe(true);
    expect(Number.isInteger(fr.total)).toBe(true);
    expect(fr.total).toBe(total);
    expect(fr.processed!).toBeGreaterThan(prev);
    expect(fr.processed!).toBeLessThanOrEqual(total);
    expect(fr.fraction).toBe(fr.processed! / fr.total!);
    prev = fr.processed!;
  }
}

describe('R4-01 Monte Carlo PROGRESS frames carry processed / total', () => {
  for (const name of GAMES) {
    it(`${name}: 100,000 trials`, async () => {
      const { host, fence, progress, settled, frames } = hostFor(name, fastClock());
      host.handle({ type: 'MONTE_CARLO', fence: fence(2), params: { trials: 100_000, seed: 5 } });
      await until(() => settled(2));
      checkFrames(progress(2), 100_000);
      expect(frames.some((x) => x.type === 'RESULT' && x.fence.jobId === 2)).toBe(true);
    });
  }

  for (const name of GAMES) {
    it(`${name}: the engine result is bit-identical with and without hooks`, async () => {
      const ds = fixtureDataset(loadFixture(name));
      const p = { trials: 20_000, seed: 9 };
      const plain = await monteCarlo(ds, p);
      const hooked = await monteCarlo(ds, p, { onYield: () => undefined, now: fastClock() });
      expect(hooked).toEqual(plain);
    });
  }
});

describe('R4-02 backtest PROGRESS frames carry processed / total', () => {
  for (const name of GAMES) {
    for (const strategy of ['hot', 'overdue'] as const) {
      it(`${name}: ${strategy} total is observations minus warm-up`, async () => {
        const { host, f, fence, progress, settled, frames } = hostFor(name, fastClock());
        host.handle({ type: 'BACKTEST', fence: fence(2), params: { strategy, eraScope: 'all' } });
        await until(() => settled(2));
        const n = observations(fixtureDataset(f), 'all', 0).length;
        const total = n - Math.max(1, Math.floor(n * 0.5));
        checkFrames(progress(2), total);
        const res = frames.find((x) => x.type === 'RESULT' && x.fence.jobId === 2) as Extract<Response, { type: 'RESULT' }>;
        expect((res.result as { tested: number }).tested).toBe(total);
        expect(progress(2).at(-1)!.processed).toBe(total);
      });
    }
  }

  for (const name of GAMES) {
    it(`${name}: the engine result is bit-identical with and without hooks`, async () => {
      const ds = fixtureDataset(loadFixture(name));
      const plain = await backtest(ds, { strategy: 'hot', eraScope: 'all' });
      const hooked = await backtest(ds, { strategy: 'hot', eraScope: 'all' }, { onYield: () => undefined, now: fastClock() });
      expect(hooked).toEqual(plain);
    });
  }

  it('yields on the 40 ms clock, not every 200 draws', async () => {
    const ds = fixtureDataset(loadFixture('br-mega-sena'));
    const yields: number[] = [];
    let c = 0;
    // 10 ms per read: a yield needs more than one tested draw
    await backtest(ds, { strategy: 'hot', eraScope: 'all' }, { onYield: (_f, processed) => void yields.push(processed), now: () => (c += 10) });
    expect(yields.length).toBeGreaterThan(10);
    const gaps = yields.slice(1).map((y, i) => y - yields[i]!);
    expect(Math.max(...gaps)).toBeLessThan(200);
    // a frozen clock never yields
    const none: number[] = [];
    await backtest(ds, { strategy: 'hot', eraScope: 'all' }, { onYield: (_f, p) => void none.push(p), now: () => 0 });
    expect(none).toEqual([]);
  });
});

describe('RpcClient forwards processed / total end to end', () => {
  /** A Worker in front of the real host, with a fast clock. */
  class HostWorker implements WorkerLike {
    onmessage: ((e: { data: unknown }) => void) | null = null;
    onerror: ((e: unknown) => void) | null = null;
    private readonly host = createHost((r) => queueMicrotask(() => this.onmessage?.({ data: r })), { now: fastClock() });
    postMessage(msg: unknown): void {
      queueMicrotask(() => this.host.handle(msg as Request));
    }
    terminate(): void {
      this.host.cancelAll();
    }
  }
  let client: RpcClient | null = null;
  afterEach(() => client?.dispose());

  it('passes info to a two-argument callback and leaves a fraction-only frame at info undefined', async () => {
    const f = loadFixture('us-powerball');
    const compact = packDraws(f.rules, fixtureRecords(f));
    const rev = computeRevision(compact);
    let worker: HostWorker | null = null;
    client = new RpcClient({ workerFactory: () => (worker = new HostWorker()) });
    await client.init(f.rules, compact, rev);
    const seen: { fraction: number; processed?: number; total?: number }[] = [];
    await client.call('MONTE_CARLO', { trials: 30_000, seed: 2 }, { onProgress: (fraction, info) => seen.push({ fraction, ...info }) }).promise;
    checkFrames(seen, 30_000);
    // one-argument callers stay valid
    const fractions: number[] = [];
    await client.call('MONTE_CARLO', { trials: 30_000, seed: 2 }, { onProgress: (fr) => fractions.push(fr) }).promise;
    expect(fractions.length).toBe(seen.length);
    // a synthetic frame with `fraction` only gives `info === undefined`
    const got: unknown[] = [];
    const job = client.call('ANALYZE', {}, { onProgress: (fr, info) => got.push([fr, info]) });
    worker!.onmessage!({ data: { type: 'PROGRESS', fence: { jobId: job.jobId, gameSlug: f.rules.slug, datasetRevision: rev }, fraction: 0.25 } });
    expect(got).toEqual([[0.25, undefined]]);
    await job.promise;
  });
});

describe('R4-03 cancel by job', () => {
  for (const name of GAMES) {
    it(`${name}: a Monte Carlo job rejects CANCELLED within 140 ms and posts no RESULT`, async () => {
      const f = loadFixture(name);
      const compact = packDraws(f.rules, fixtureRecords(f));
      const client = new RpcClient({ forceFallback: true });
      try {
        await client.init(f.rules, compact, computeRevision(compact));
        const job = client.call('MONTE_CARLO', { trials: 5_000_000, seed: 1 });
        await sleep(120);
        const t0 = performance.now();
        job.cancel();
        await expect(job.promise).rejects.toMatchObject({ code: 'CANCELLED' });
        expect(performance.now() - t0).toBeLessThan(140);
      } finally {
        client.dispose();
      }
    });

    it(`${name}: a backtest cancelled after the first frame ends in CANCELLED, never RESULT`, async () => {
      const { host, fence, progress, frames } = hostFor(name, fastClock());
      host.handle({ type: 'BACKTEST', fence: fence(2), params: { strategy: 'hot', eraScope: 'all' } });
      await until(() => progress(2).length >= 1);
      const t0 = performance.now();
      host.handle({ type: 'CANCEL', fence: fence(3), targetJobId: 2 });
      await until(() => frames.some((x) => x.type === 'CANCELLED' && x.fence.jobId === 2));
      expect(performance.now() - t0).toBeLessThan(140);
      await sleep(30);
      expect(frames.some((x) => x.type === 'RESULT' && x.fence.jobId === 2)).toBe(false);
      expect(progress(2).length).toBeLessThan(10);
    });

    it(`${name}: a cancelled Monte Carlo emits no RESULT frame`, async () => {
      const { host, fence, progress, frames } = hostFor(name, fastClock());
      host.handle({ type: 'MONTE_CARLO', fence: fence(2), params: { trials: 5_000_000, seed: 1 } });
      await until(() => progress(2).length >= 1);
      host.handle({ type: 'CANCEL', fence: fence(3), targetJobId: 2 });
      await until(() => frames.some((x) => x.type === 'CANCELLED' && x.fence.jobId === 2));
      await sleep(30);
      expect(frames.some((x) => x.type === 'RESULT' && x.fence.jobId === 2)).toBe(false);
    });
  }
});

describe('R4-04 cancel by game change', () => {
  for (const name of GAMES) {
    it(`${name}: init() for another game ends the running job and spares the new game's job`, async () => {
      const other = name === 'br-lotofacil' ? 'br-mega-sena' : 'br-lotofacil';
      const a = loadFixture(name);
      const b = loadFixture(other);
      const ca = packDraws(a.rules, fixtureRecords(a));
      const cb = packDraws(b.rules, fixtureRecords(b));
      const client = new RpcClient({ forceFallback: true });
      try {
        await client.init(a.rules, ca, computeRevision(ca));
        const old = client.call('MONTE_CARLO', { trials: 5_000_000, seed: 1 });
        const oldOutcome = old.promise.then(
          () => 'resolved',
          (e: { code: string }) => e.code,
        );
        await sleep(60);
        await client.init(b.rules, cb, computeRevision(cb));
        expect(['CANCELLED', 'SUPERSEDED']).toContain(await oldOutcome);
        const fresh = await client.call('MONTE_CARLO', { trials: 2_000, seed: 3 }).promise;
        expect(fresh.completed).toBe(true);
        expect(fresh.trials).toBe(2_000);
      } finally {
        client.dispose();
      }
    });
  }
});

describe('R4-05 Escape and the progress bar', () => {
  const html = (node: React.ReactElement, locale = 'en-US') => renderToString(<I18nextProvider i18n={createI18n(locale)}>{node}</I18nextProvider>);

  it('isCancelKey accepts a plain Escape only', () => {
    expect(isCancelKey({ key: 'Escape' })).toBe(true);
    expect(isCancelKey({ key: 'Escape', defaultPrevented: true })).toBe(false);
    expect(isCancelKey({ key: 'Escape', isComposing: true })).toBe(false);
    expect(isCancelKey({ key: 'Enter' })).toBe(false);
    expect(isCancelKey({ key: 'a' })).toBe(false);
  });

  it('cancelOnKey runs onCancel once, ignores a bar without a handler, and ignores a handled event', () => {
    const onCancel = vi.fn();
    expect(cancelOnKey({ key: 'Escape' }, onCancel)).toBe(true);
    expect(onCancel).toHaveBeenCalledTimes(1);
    expect(cancelOnKey({ key: 'Escape' }, undefined)).toBe(false);
    expect(cancelOnKey({ key: 'Escape', defaultPrevented: true }, onCancel)).toBe(false);
    expect(cancelOnKey({ key: 'x' }, onCancel)).toBe(false);
    expect(onCancel).toHaveBeenCalledTimes(1);
  });

  it('a bar with onCancel renders processed / total and a Cancel button that announces Escape', () => {
    const out = html(<Progress fraction={0.25} processed={25_000} total={100_000} onCancel={() => undefined} label="MC" />);
    expect(out).toContain('25,000 / 100,000');
    expect(out).toContain('25%');
    expect(out).toMatch(/<button[^>]*aria-keyshortcuts="Escape"[^>]*>Cancel<\/button>/);
  });

  it('a bar without onCancel has no button; a bar without counts shows the percentage only', () => {
    expect(html(<Progress fraction={0.5} processed={1} total={2} />)).not.toContain('<button');
    const bare = html(<Progress fraction={0.5} />);
    expect(bare).not.toContain('progress-count');
    expect(bare).toContain('50%');
  });

  it('uses locale numerals and every locale defines the new keys', () => {
    expect(html(<Progress fraction={0.5} processed={25_000} total={100_000} />, 'de')).toContain('25.000 / 100.000');
    for (const [tag, res] of Object.entries(RESOURCES)) {
      const dash = (res.translation as { dash: Record<string, string> }).dash;
      for (const key of ['progressCount', 'btCancelled', 'cancelled'])
        expect(dash[key], `${tag} dash.${key}`).toBeTruthy();
      expect(dash.progressCount).toContain('{{processed}}');
      expect(dash.progressCount).toContain('{{total}}');
      expect(dash.btCancelled).toContain('{{n}}');
      expect(dash.btCancelled).toContain('{{total}}');
    }
  });
});

describe('R4-06 mobile cap', () => {
  const render = (name: (typeof GAMES)[number], over: Record<string, unknown>, props: Parameters<typeof Simulations>[0] = {}) => {
    const f = loadFixture(name);
    ctx.value = {
      status: 'ready',
      fmt: makeFormatter('en-US'),
      rules: f.rules,
      rpc: {},
      trialCap: 25_000,
      tickets: [],
      prizes: {},
      workerRev: null,
      ...over,
    };
    return renderToString(
      <I18nextProvider i18n={createI18n('en-US')}>
        <Simulations {...props} />
      </I18nextProvider>,
    );
  };

  for (const name of GAMES) {
    it(`${name}: the bar total equals the cap and the cap notice shows`, async () => {
      // a 100,000-trial request under a 25,000 cap runs 25,000 trials in the engine
      const ds = fixtureDataset(loadFixture(name));
      const total: number[] = [];
      const res = await monteCarlo(ds, { trials: 25_000, seed: 1, maxTrials: 25_000 }, { onYield: (_f, _p, t) => void total.push(t), now: fastClock() });
      expect(total.length).toBeGreaterThan(0);
      expect(new Set(total)).toEqual(new Set([25_000]));
      expect(res.trials).toBe(25_000);
      const capped = await monteCarlo(ds, { trials: 100_000, seed: 1, maxTrials: 25_000 }, { onYield: (_f, _p, t) => void total.push(t), now: fastClock() });
      expect(new Set(total)).toEqual(new Set([25_000]));
      expect(capped.capped).toBe(true);
      expect(capped.trials).toBe(25_000);

      const out = render(name, {}, { initialMc: { fraction: 0.1, info: { processed: 2_500, total: 25_000 } } });
      expect(out).toContain('2,500 / 25,000');
      expect(out).not.toContain('/ 100,000');
      expect(out).toContain('capped at 25,000 trials');
      expect(out).toMatch(/aria-keyshortcuts="Escape"/);
    });
  }

  it('no cap: no cap notice, and the default 100,000 request shows in the bar', () => {
    const out = render('br-mega-sena', { trialCap: null }, { initialMc: { fraction: 0, info: { processed: 0, total: 100_000 } } });
    expect(out).not.toContain('capped at');
    expect(out).toContain('0 / 100,000');
  });
});

describe('R4-07 cancelled partial', () => {
  it('the backtest card renders a bar with Cancel while running and no result claim', () => {
    const f = loadFixture('br-lotofacil');
    ctx.value = { status: 'ready', fmt: makeFormatter('en-US'), rules: f.rules, rpc: {}, trialCap: null, tickets: [], prizes: {}, workerRev: null };
    const out = renderToString(
      <I18nextProvider i18n={createI18n('en-US')}>
        <Simulations initialBt={{ fraction: 0.4, info: { processed: 100, total: 250 } }} />
      </I18nextProvider>,
    );
    expect(out).toContain('100 / 250');
    expect(out.match(/aria-keyshortcuts="Escape"/g)).toHaveLength(1);
    expect(out).not.toContain('data-testid="bt-cancelled"');
    expect(out).not.toContain('data-testid="mc-cancelled"');
  });

  it('a cancelled run shows the cancelled note with the processed count and no result claim', () => {
    const f = loadFixture('us-powerball');
    ctx.value = { status: 'ready', fmt: makeFormatter('en-US'), rules: f.rules, rpc: {}, trialCap: null, tickets: [], prizes: {}, workerRev: null };
    const out = renderToString(
      <I18nextProvider i18n={createI18n('en-US')}>
        <Simulations initialMcCancelled={2048} initialBtCancelled={{ n: 100, total: 250 }} />
      </I18nextProvider>,
    );
    expect(out).toContain('Cancelled after 2,048 trials.');
    expect(out).toContain('Backtest cancelled after 100 of 250 draws.');
    expect(out).not.toContain('aria-valuenow');
    expect(out).not.toContain('Mean main hits');
    expect(out).not.toMatch(/z = /);
  });
});
