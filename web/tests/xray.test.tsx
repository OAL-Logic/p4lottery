import { renderToString } from 'react-dom/server';
import { I18nextProvider } from 'react-i18next';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { computeRevision, LAUNCH_LOCALES, packDraws, type Ticket } from '../src/contracts';
import { analyze, buildDataset, diversifyRanked, drain, generate, rankTicket, ticketKey, type DiverseRank, type RankResult } from '../src/engine';
import { createI18n, makeFormatter, RESOURCES } from '../src/i18n';
import { RpcClient } from '../src/worker/client';
import { fixtureDataset, fixtureRecords, loadFixture } from './helpers';

const ctx = vi.hoisted(() => ({ value: null as unknown }));
vi.mock('../src/ui/GameContext', () => ({ useGame: () => ctx.value }));

import { clampRange, isRecommendKey, RangeSlider } from '../src/ui/components';
import XRay, { MAX_CANDIDATES, OVERSAMPLE, defaultMaxShared, effectiveMaxShared, runGenerate, type GenerateRpc } from '../src/ui/views/XRay';

const tk = (...main: number[]): Ticket => ({ pools: [main] });
const scored = (score: number | null): RankResult => ({
  applicable: score !== null,
  score,
  pillars: null,
  reasons: [],
  warnings: [],
});
const run = (tickets: Ticket[], ranks: RankResult[], d: { maxShared: number; maxJaccard?: number; topN: number }) => drain(diversifyRanked(tickets, ranks, d));
const overlap = (a: Ticket, b: Ticket) => a.pools[0]!.filter((v) => b.pools[0]!.includes(v)).length;

describe('diversifyRanked (I/O matrix)', () => {
  it('keeps one of two identical tickets (pools in any order)', () => {
    const out = run([tk(1, 2, 3, 4, 5, 6), tk(6, 5, 4, 3, 2, 1)], [scored(50), scored(50)], { maxShared: 6, topN: 5 });
    expect(out.map((r) => r.index)).toEqual([0]);
  });

  it('deduplicates on every pool and attribute, not on the main pool alone', () => {
    const a: Ticket = { pools: [[1, 2, 3], [4]] };
    const b: Ticket = { pools: [[1, 2, 3], [5]] };
    const c: Ticket = { pools: [[1, 2, 3], [4]], attributes: { month: 3 } };
    expect(new Set([ticketKey(a), ticketKey(b), ticketKey(c)]).size).toBe(3);
    const out = run([a, b, c, { ...a }], [scored(1), scored(1), scored(1), scored(1)], { maxShared: 99, topN: 9 });
    expect(out.map((r) => r.index)).toEqual([0, 1, 2]);
    // delimiter characters in string attributes do not collide with separate keys
    const d1: Ticket = { pools: [[1, 2, 3]], attributes: { a: '1;b=2' } };
    const d2: Ticket = { pools: [[1, 2, 3]], attributes: { a: '1', b: '2' } };
    expect(ticketKey(d1)).not.toBe(ticketKey(d2));
  });

  it('drops a ticket sharing >= maxShared numbers and keeps one sharing fewer', () => {
    const ranks = [scored(50), scored(50), scored(50)];
    const out = run([tk(1, 2, 3, 4, 5, 6), tk(1, 2, 3, 4, 20, 21), tk(1, 2, 3, 30, 31, 32)], ranks, { maxShared: 4, topN: 9 });
    expect(out.map((r) => r.index)).toEqual([0, 2]); // overlap 4 dropped, overlap 3 kept
  });

  it('prunes a pair whose Jaccard index is >= maxJaccard', () => {
    const t = [tk(1, 2, 3, 4), tk(1, 2, 3, 9), tk(1, 2, 10, 11)];
    const ranks = [scored(3), scored(2), scored(1)];
    // J(0,1) = 3/5 = 0.6, J(0,2) = 2/6 = 0.33
    expect(run(t, ranks, { maxShared: 99, maxJaccard: 0.5, topN: 9 }).map((r) => r.index)).toEqual([0, 2]);
    expect(run(t, ranks, { maxShared: 99, maxJaccard: 0.6, topN: 9 }).map((r) => r.index)).toEqual([0, 2]);
    expect(run(t, ranks, { maxShared: 99, maxJaccard: 0.61, topN: 9 }).map((r) => r.index)).toEqual([0, 1, 2]);
    expect(run(t, ranks, { maxShared: 99, topN: 9 }).map((r) => r.index)).toEqual([0, 1, 2]);
  });

  it('returns the topN best by score from diverse tickets, ties by input index', () => {
    const t = Array.from({ length: 10 }, (_, i) => tk(i * 6 + 1, i * 6 + 2, i * 6 + 3, i * 6 + 4, i * 6 + 5, i * 6 + 6));
    const scores = [10, 90, 50, 90, 20, 70, 30, 80, 40, 60];
    const out = run(t, scores.map(scored), { maxShared: 2, topN: 3 });
    expect(out.map((r) => r.index)).toEqual([1, 3, 7]);
    expect(out.map((r) => r.score)).toEqual([90, 90, 80]);
    expect(run(t, scores.map(scored), { maxShared: 2, topN: 0 })).toEqual([]);
  });

  it('lets the best ticket win the overlap contest, not the first one', () => {
    const out = run([tk(1, 2, 3, 4, 5, 6), tk(1, 2, 3, 4, 5, 7)], [scored(10), scored(80)], { maxShared: 5, topN: 5 });
    expect(out.map((r) => r.index)).toEqual([1]);
  });

  it('keeps wrong-size tickets in input order, deduplicated, with applicable false', () => {
    const t = [tk(1, 2, 3), tk(4, 5, 6), tk(3, 2, 1), tk(7, 8, 9)];
    const ranks = t.map(() => ({ ...scored(null), warnings: [{ key: 'rankNeedsDrawSize' }] }));
    const out = run(t, ranks, { maxShared: 9, topN: 9 });
    expect(out.map((r) => r.index)).toEqual([0, 1, 3]);
    expect(out.every((r) => !r.applicable && r.score === null && r.warnings.length === 1)).toBe(true);
  });

  it('ranks unscored tickets after scored ones', () => {
    const out = run([tk(1, 2), tk(3, 4), tk(5, 6)], [scored(null), scored(5), scored(null)], { maxShared: 9, topN: 9 });
    expect(out.map((r) => r.index)).toEqual([1, 0, 2]);
  });

  it('matches Python same_number_reduction on equal scores (cross-check list)', () => {
    // Expected lists come from engine.modules.ticket_optimizer.same_number_reduction on the same input.
    const input = [
      [1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 9, 10], [1, 2, 3, 11, 12, 13], [6, 5, 4, 3, 2, 1],
      [20, 21, 22, 23, 24, 25], [20, 21, 22, 23, 30, 31], [20, 21, 40, 41, 42, 43], [2, 3, 4, 5, 50, 51],
      [7, 8, 9, 10, 11, 12], [1, 2, 3, 4, 5, 60], [33, 34, 35, 36, 37, 38], [33, 34, 35, 36, 37, 38],
      [8, 9, 10, 11, 45, 46], [2, 3, 44, 45, 46, 47],
    ];
    const python: Record<number, number[][]> = {
      3: [[1, 2, 3, 4, 5, 6], [20, 21, 22, 23, 24, 25], [20, 21, 40, 41, 42, 43], [7, 8, 9, 10, 11, 12], [33, 34, 35, 36, 37, 38], [2, 3, 44, 45, 46, 47]],
      4: [[1, 2, 3, 4, 5, 6], [1, 2, 3, 11, 12, 13], [20, 21, 22, 23, 24, 25], [20, 21, 40, 41, 42, 43], [7, 8, 9, 10, 11, 12], [33, 34, 35, 36, 37, 38], [2, 3, 44, 45, 46, 47]],
      5: [[1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 9, 10], [1, 2, 3, 11, 12, 13], [20, 21, 22, 23, 24, 25], [20, 21, 22, 23, 30, 31], [20, 21, 40, 41, 42, 43], [2, 3, 4, 5, 50, 51], [7, 8, 9, 10, 11, 12], [33, 34, 35, 36, 37, 38], [8, 9, 10, 11, 45, 46], [2, 3, 44, 45, 46, 47]],
    };
    const tickets = input.map((m) => tk(...m));
    for (const [m, expected] of Object.entries(python)) {
      const out = run(tickets, tickets.map(() => scored(50)), { maxShared: Number(m), topN: 99 });
      expect(out.map((r) => [...tickets[r.index]!.pools[0]!].sort((x, y) => x - y))).toEqual(expected);
    }
  });
});

describe.each(['br-mega-sena', 'br-lotofacil', 'us-powerball'])('diversifyRanked on real fixtures (%s)', (name) => {
  it('returns a diverse, best-first, complete greedy Top-N', async () => {
    const f = loadFixture(name);
    const ds = fixtureDataset(f);
    const k = f.rules.mainPool.drawCount;
    const a = analyze(ds, { eraScope: 'active', cooccurrence: false });
    const last = Array.from({ length: k }, (_, j) => ds.values[(ds.n - 1) * ds.perDraw + ds.poolStart[0]! + j]!);
    const gen = await generate(ds, { pickCount: k, fixed: [], excluded: [], count: 120, seed: 11, lastDraw: last });
    const tickets = gen.tickets;
    expect(tickets.length).toBe(120);
    const ranks = tickets.map((t) => rankTicket(a, t, last, k, f.rules.mainPool.min));
    const maxShared = Math.max(2, Math.round(k * 0.6));
    const topN = 8;
    const out = run(tickets, ranks, { maxShared, topN });
    expect(out.length).toBeGreaterThan(0);
    expect(out.length).toBeLessThanOrEqual(topN);
    expect(new Set(out.map((r) => r.index)).size).toBe(out.length);
    for (let i = 0; i < out.length; i++) {
      expect(out[i]).toEqual({ ...ranks[out[i]!.index], index: out[i]!.index });
      if (i) expect(out[i]!.score!).toBeLessThanOrEqual(out[i - 1]!.score!);
      for (let j = 0; j < i; j++) expect(overlap(tickets[out[i]!.index]!, tickets[out[j]!.index]!)).toBeLessThan(maxShared);
    }
    // the first kept ticket is the best one; every other unique ticket clashes with a kept one
    const best = Math.max(...ranks.map((r) => r.score!));
    expect(out[0]!.score).toBe(best);
    if (out.length < topN) {
      const keptIdx = new Set(out.map((r) => r.index));
      const keys = new Set(out.map((r) => ticketKey(tickets[r.index]!)));
      tickets.forEach((t, i) => {
        if (keptIdx.has(i) || keys.has(ticketKey(t))) return;
        expect(out.some((r) => overlap(t, tickets[r.index]!) >= maxShared)).toBe(true);
      });
    }
  });
});

describe('diversifyRanked on br-lotomania (00-99, unscored minPick !== drawCount)', () => {
  it('deduplicates and prunes unscored 50-ball tickets in input order', async () => {
    const f = loadFixture('br-lotomania');
    const ds = fixtureDataset(f);
    const a = analyze(ds, { eraScope: 'active', cooccurrence: false });
    const k = f.rules.mainPool.drawCount;
    const last = Array.from({ length: k }, (_, j) => ds.values[(ds.n - 1) * ds.perDraw + ds.poolStart[0]! + j]!);
    const gen = await generate(ds, { pickCount: f.rules.mainPool.minPick, fixed: [], excluded: [], count: 30, seed: 7, lastDraw: last });
    const tickets = [gen.tickets[0]!, gen.tickets[0]!, ...gen.tickets.slice(1)];
    const ranks = tickets.map((t) => rankTicket(a, t, last, k, f.rules.mainPool.min));
    expect(ranks.every((r) => !r.applicable && r.score === null)).toBe(true);
    const out = run(tickets, ranks, { maxShared: defaultMaxShared(f.rules.mainPool.minPick), topN: 5 });
    expect(out.length).toBeGreaterThan(0);
    expect(out.map((r) => r.index)).not.toContain(1);
    for (let i = 1; i < out.length; i++) expect(out[i]!.index).toBeGreaterThan(out[i - 1]!.index);
  });
});

let client: RpcClient | null = null;
afterEach(() => client?.dispose());

describe('RANK through the host', () => {
  it('returns the plain per-ticket array without diversity and a Top-N with index when set', async () => {
    const f = loadFixture('br-mega-sena');
    const compact = packDraws(f.rules, fixtureRecords(f));
    client = new RpcClient({ forceFallback: true });
    await client.init(f.rules, compact, computeRevision(compact));
    const tickets = [tk(1, 2, 3, 4, 5, 6), tk(6, 5, 4, 3, 2, 1), tk(1, 2, 3, 4, 5, 7), tk(10, 20, 30, 40, 50, 60), tk(1, 2, 3)];
    const plain = await client.call('RANK', { tickets }).promise;
    expect(plain).toHaveLength(tickets.length);
    for (const r of plain) expect('index' in r).toBe(false);

    const out = (await client.call('RANK', { tickets, diversity: { maxShared: 5, topN: 10 } }).promise) as DiverseRank[];
    // duplicate (index 1) removed; 1-2-3-4-5-7 shares 5 with a better-or-equal ticket or the reverse
    expect(out.map((r) => r.index)).not.toContain(1);
    expect(out.length).toBeLessThan(tickets.length);
    const idx = new Set(out.map((r) => r.index));
    expect(idx.size).toBe(out.length);
    for (const r of out) expect(r).toEqual({ ...plain[r.index], index: r.index });
    const one = (await client.call('RANK', { tickets, diversity: { maxShared: 5, topN: 1 } }).promise) as DiverseRank[];
    expect(one).toHaveLength(1);
    expect(one[0]!.index).toBe(out[0]!.index);
    const empty = (await client.call('RANK', { tickets: [], diversity: { maxShared: 5, topN: 5 } }).promise) as DiverseRank[];
    expect(empty).toEqual([]);
  });
});

describe('fixed-anchor clamp', () => {
  it('raises the limit to fixedCount + 1 and keeps the user value otherwise', () => {
    expect(effectiveMaxShared(5, 14)).toBe(15); // Lotofacil: 14 fixed of 15
    expect(effectiveMaxShared(5, 0)).toBe(5);
    expect(effectiveMaxShared(4, 3)).toBe(4);
    expect(effectiveMaxShared(3, 3)).toBe(4);
  });
  it('derives a default from the ticket size without assuming k', () => {
    expect(defaultMaxShared(6)).toBe(5);
    expect(defaultMaxShared(15)).toBe(11);
    expect(defaultMaxShared(5)).toBe(4);
    expect(defaultMaxShared(1)).toBe(1);
  });
});

describe('isRecommendKey', () => {
  const ev = (over: Record<string, unknown> = {}) => ({ key: 'r', target: { tagName: 'DIV' }, ...over });
  it('accepts a plain r on a non-editable target', () => {
    expect(isRecommendKey(ev())).toBe(true);
    expect(isRecommendKey(ev({ key: 'R' }))).toBe(true);
    expect(isRecommendKey(ev({ target: { tagName: 'BUTTON' } }))).toBe(true);
    expect(isRecommendKey(ev({ target: null }))).toBe(true);
  });
  it('ignores editable targets', () => {
    for (const tagName of ['INPUT', 'input', 'TEXTAREA', 'SELECT']) expect(isRecommendKey(ev({ target: { tagName } }))).toBe(false);
    expect(isRecommendKey(ev({ target: { tagName: 'DIV', isContentEditable: true } }))).toBe(false);
  });
  it('ignores modifiers and other keys', () => {
    for (const m of ['ctrlKey', 'metaKey', 'altKey', 'shiftKey']) expect(isRecommendKey(ev({ [m]: true }))).toBe(false);
    expect(isRecommendKey(ev({ key: 'e' }))).toBe(false);
    expect(isRecommendKey(ev({ key: 'Enter' }))).toBe(false);
  });
  it('returns false when the event has no key (autofill keydown)', () => {
    expect(isRecommendKey({ key: undefined as unknown as string, target: { tagName: 'DIV' } })).toBe(false);
    expect(isRecommendKey({} as { key: string })).toBe(false);
  });
});

describe('clampRange', () => {
  it('moves the minimum thumb up to the maximum value and no further', () => {
    expect(clampRange('min', 3, [1, 8])).toEqual([3, 8]);
    expect(clampRange('min', 8, [1, 8])).toEqual([8, 8]);
    expect(clampRange('min', 20, [1, 8])).toEqual([8, 8]);
  });
  it('moves the maximum thumb down to the minimum value and no further', () => {
    expect(clampRange('max', 5, [1, 8])).toEqual([1, 5]);
    expect(clampRange('max', 1, [1, 8])).toEqual([1, 1]);
    expect(clampRange('max', -4, [1, 8])).toEqual([1, 1]);
  });
  it('always returns an ordered pair and never moves the other thumb', () => {
    for (let lo = -2; lo <= 6; lo++)
      for (let hi = lo; hi <= 6; hi++)
        for (let v = -3; v <= 9; v++) {
          const a = clampRange('min', v, [lo, hi]);
          const b = clampRange('max', v, [lo, hi]);
          expect(a[0]).toBeLessThanOrEqual(a[1]);
          expect(b[0]).toBeLessThanOrEqual(b[1]);
          expect(a[1]).toBe(hi);
          expect(b[0]).toBe(lo);
        }
    expect(clampRange('min', Number.NaN, [1, 8])).toEqual([1, 8]);
    expect(clampRange('max', Number.POSITIVE_INFINITY, [1, 8])).toEqual([1, 8]);
  });
});

describe('RangeSlider SSR', () => {
  const fmt = makeFormatter('en-US');
  const renderSlider = (over: Partial<Parameters<typeof RangeSlider>[0]> = {}) =>
    renderToString(
      <I18nextProvider i18n={createI18n('en-US')}>
        <RangeSlider
          title="Sum"
          desc="Recommended band 2–8"
          labels={Array.from({ length: 11 }, (_, i) => String(i))}
          values={Array.from({ length: 11 }, (_, i) => i + 1)}
          fmt={fmt}
          lo={0}
          hi={10}
          value={[2, 8]}
          onChange={() => undefined}
          band={[2, 9]}
          highlight={[2, 3]}
          minLabel="Sum minimum"
          maxLabel="Sum maximum"
          {...over}
        />
      </I18nextProvider>,
    );

  it('sets min/max/value/aria-valuetext, dir="ltr", highlight bars, and omits rangeTop on the left half', () => {
    const html = renderSlider({ value: [2, 8] });
    expect(html).toContain('dir="ltr" data-testid="range-slider"');
    expect(html).toContain('aria-label="Sum minimum" aria-valuetext="2" min="0" max="10" value="2"');
    expect(html).toContain('aria-label="Sum maximum" aria-valuetext="8" min="0" max="10" value="8"');
    expect(html).not.toContain('rangeTop');
    expect((html.match(/class="barHi"/g) ?? []).length).toBe(2);
  });

  it('places the minimum thumb on top (rangeTop) when value[0] reaches the midpoint', () => {
    const html = renderSlider({ value: [5, 9] });
    expect(html).toContain('class="rangeInput rangeTop" aria-label="Sum minimum" aria-valuetext="5"');
  });

  it('clamps out-of-range values to [lo, hi] for both value and aria-valuetext', () => {
    const html = renderSlider({ value: [-5, 99] });
    expect(html).toContain('aria-label="Sum minimum" aria-valuetext="0" min="0" max="10" value="0"');
    expect(html).toContain('aria-label="Sum maximum" aria-valuetext="10" min="0" max="10" value="10"');
  });

  it('sizes .chartOverlay to the full scrolled viewBox width when n > 30', () => {
    const n = 40;
    const html = renderSlider({
      labels: Array.from({ length: n }, (_, i) => String(i)),
      values: Array.from({ length: n }, () => 1),
      lo: 0,
      hi: n - 1,
      value: [0, n - 1],
    });
    expect(html).toContain(`class="chartOverlay" style="min-inline-size:${n * 14}px"`);
    expect(html).toContain(`viewBox="0 0 ${n * 14} 102"`);
  });
});

describe('runGenerate (Generate orchestration)', () => {
  const gen = { pickCount: 3, fixed: [], excluded: [], filters: {}, seed: 9 };
  const cand = [tk(1, 2, 3), tk(4, 5, 6), tk(7, 8, 9), tk(10, 11, 12)];
  function stub(genTickets: Ticket[], kept: number[]) {
    const calls: { kind: string; params: any }[] = [];
    const rpc: GenerateRpc = {
      call(kind, params) {
        calls.push({ kind, params });
        const out =
          kind === 'GENERATE'
            ? { tickets: genTickets, attempts: 1, rejected: {}, exhausted: false, survivalRate: 1 }
            : kept.map((index) => ({ ...scored(50 + index), index }));
        return { promise: Promise.resolve(out as never) };
      },
    };
    return { rpc, calls };
  }

  it('oversamples count * OVERSAMPLE and caps at MAX_CANDIDATES', async () => {
    const a = stub(cand, [0]);
    await runGenerate(a.rpc, { gen, count: 4, sharedLimit: 2 });
    expect(a.calls[0]!.kind).toBe('GENERATE');
    expect(a.calls[0]!.params.count).toBe(4 * OVERSAMPLE);
    expect(a.calls[0]!.params.seed).toBe(9);
    const b = stub(cand, [0]);
    await runGenerate(b.rpc, { gen, count: 50, sharedLimit: 2 });
    expect(b.calls[0]!.params.count).toBe(MAX_CANDIDATES);
  });

  it('passes maxShared = sharedLimit and topN = count to RANK, with every candidate', async () => {
    const a = stub(cand, [0]);
    await runGenerate(a.rpc, { gen, count: 3, sharedLimit: 7 });
    expect(a.calls[1]!.kind).toBe('RANK');
    expect(a.calls[1]!.params.diversity).toEqual({ maxShared: 7, topN: 3 });
    expect(a.calls[1]!.params.tickets).toBe(cand);
  });

  it('maps kept entries to tickets by index, in the rank order returned (not input order)', async () => {
    const a = stub(cand, [2, 0, 3]);
    const out = await runGenerate(a.rpc, { gen, count: 3, sharedLimit: 2 });
    expect(out.tickets).toEqual([cand[2], cand[0], cand[3]]);
    expect(out.ranks.map((r) => r.index)).toEqual([2, 0, 3]);
    expect(out.candidates).toBe(cand.length);
    expect(out.res.tickets).toBe(cand);
  });

  it('skips RANK and returns empty lists when no candidate survives the filters', async () => {
    const a = stub([], [0]);
    const out = await runGenerate(a.rpc, { gen, count: 3, sharedLimit: 2 });
    expect(a.calls.map((c) => c.kind)).toEqual(['GENERATE']);
    expect(out).toMatchObject({ tickets: [], ranks: [], candidates: 0 });
    expect(out.res.tickets).toEqual([]);
  });
});

function render(name: string, takeDraws?: number) {
  const f = loadFixture(name);
  const recs = takeDraws === undefined ? fixtureRecords(f) : fixtureRecords(f).slice(0, takeDraws);
  const ds = buildDataset(f.rules, packDraws(f.rules, recs));
  const analysis = analyze(ds, { eraScope: 'active' });
  ctx.value = {
    status: 'ready',
    analysis,
    fmt: makeFormatter('en-US'),
    rules: f.rules,
    params: { eraScope: 'active', outcome: 0, window: 'all' },
    setParams: () => undefined,
    setView: () => undefined,
    setTickets: () => undefined,
    rpc: null,
    workerRev: null,
    storage: null,
    tickets: [],
    prizes: {},
  };
  return { f, analysis, html: renderToString(<I18nextProvider i18n={createI18n('en-US')}><XRay /></I18nextProvider>) };
}

describe.each(['br-mega-sena', 'br-lotofacil', 'us-powerball', 'br-lotomania'])('X-Ray surface SSR (%s)', (name) => {
  const { f, analysis, html } = render(name);
  const fmt = makeFormatter('en-US');
  const filters = ['Sum', 'Odd', 'Span', 'AC', 'Consecutive', 'Repeats', 'Digit'];

  it('shows the equal-probability notice inside the generator and filter surface', () => {
    const notes = html.match(/data-testid="honesty-equal"/g) ?? [];
    expect(notes.length).toBe(2);
    expect(html).toContain('All combinations have equal probability');
    const filterCard = html.slice(html.indexOf('Filters</h2>'));
    expect(filterCard).toContain('honesty-equal');
  });

  it('marks the Recommended button with the r shortcut', () => {
    expect(html).toMatch(/<button[^>]*aria-keyshortcuts="r"[^>]*>Recommended<\/button>/);
    // the band needs a ticket of drawCount numbers; Lotomania's default ticket is larger, so the hint gives way to the note
    const applies = f.rules.mainPool.minPick === f.rules.mainPool.drawCount;
    expect(html.includes('Press R to apply the recommended band.')).toBe(applies);
    expect(html.includes('The recommended band applies to tickets with')).toBe(!applies);
  });

  it('renders two thumbs per filter laid over each histogram with p10-p90 bands and <desc>', () => {
    const thumbs = html.match(/type="range"/g) ?? [];
    expect(thumbs.length).toBe(filters.length * 2);
    expect((html.match(/data-testid="range-slider"/g) ?? []).length).toBe(filters.length);
    expect(html).toContain('aria-label="Sum minimum"');
    expect(html).toContain('aria-label="Sum maximum"');
    // thumbs share the chart wrapper with the svg and stay LTR
    expect(html).toMatch(/<svg[^>]*role="img"[\s\S]*?<\/svg><div class="rangeStack" dir="ltr" data-testid="range-slider"/);
    // every filter histogram renders the shaded p10-p90 band and boundary lines
    expect((html.match(/class="band"/g) ?? []).length).toBe(filters.length);
    expect((html.match(/class="bandEdge"/g) ?? []).length).toBe(filters.length * 2);
    for (const k of ['sum', 'odd', 'span', 'ac', 'consecutive', 'repeats', 'digit'] as const) {
      const lo = fmt.n(Math.floor(analysis.bands[k].p10));
      const hi = fmt.n(Math.ceil(analysis.bands[k].p90));
      expect(html).toContain(`p10–p90 band: ${lo}–${hi}`);
    }
    // wide AC histograms (> 30 bins on Lotofacil and Lotomania) match .chartOverlay width to the scrolled SVG
    const acBins = analysis.hist.ac.bins.length;
    if (acBins > 30) expect(html).toContain(`class="chartOverlay" style="min-inline-size:${acBins * 14}px"`);
  });

  it('renders the max-shared control with game-agnostic default and help text', () => {
    const pick = f.rules.mainPool.minPick;
    const def = defaultMaxShared(pick);
    expect(html).toContain(`type="number" min="1" max="${pick}" aria-describedby="xray-maxshared-help" value="${def}"`);
    expect(html).toContain('<p id="xray-maxshared-help"');
  });

  it('renders the 3-state main grid cells and the bonus tray when the game has one', () => {
    const first = f.rules.mainPool.min;
    const label = f.rules.mainPool.zeroPad ? String(first).padStart(f.rules.mainPool.zeroPad, '0') : String(first);
    expect(html).toContain(`aria-label="${label}, variable"`);
    expect(html).toContain('Bet-Slip X-Ray');
    expect(html.includes('Bonus numbers')).toBe(f.rules.bonusPools.length > 0);
    if (f.rules.bonusPools.length) expect(html).toContain(`aria-label="${f.rules.bonusPools[0]!.id}"`);
    if (name === 'br-lotomania') expect(html).toContain('aria-label="99, variable"');
  });
});

describe('X-Ray short-history SSR', () => {
  it('omits NaN bands and disables Recommended when observations are 0 or 1', () => {
    const empty = render('br-mega-sena', 0).html;
    expect(empty).not.toContain('NaN');
    expect(empty).not.toContain('class="band"');
    expect(empty).toMatch(/<button[^>]*disabled=""[^>]*aria-keyshortcuts="r"[^>]*>Recommended<\/button>/);

    const single = render('br-mega-sena', 1).html;
    expect(single).not.toContain('NaN');
    // 6 filters have 1 observation; repeats has 0 observations so its band is omitted
    expect((single.match(/class="band"/g) ?? []).length).toBe(6);
  });
});

describe('X-Ray i18n keys across all 5 locales', () => {
  const keys = ['maxShared', 'maxSharedHelp', 'maxSharedClamp', 'diverseNote', 'recommendedKey', 'rangeMin', 'rangeMax'] as const;
  const placeholders = (s: string) => [...s.matchAll(/\{\{(\w+)\}\}/g)].map((m) => m[1]).sort().join(',');
  const en = RESOURCES['en-US'].translation.xray;

  it.each(LAUNCH_LOCALES)('%s defines every new xray.* key with matching placeholders', (loc) => {
    const bundle = RESOURCES[loc].translation.xray as Record<string, unknown>;
    for (const k of keys) {
      const val = bundle[k];
      expect(typeof val === 'string' && val.length > 0, `${loc} missing xray.${k}`).toBe(true);
      expect(placeholders(String(val)), `${loc}:xray.${k}`).toBe(placeholders(en[k]));
    }
  });
});
