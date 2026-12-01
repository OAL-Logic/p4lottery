import type { Attributes, CoveringDesignV1, RpcError, SecondaryAttach, Ticket } from '../contracts';
import { popcount32 } from './bitset';
import { drain, type Steps } from './cooperative';
import { choose } from './math';
import { SplitMix64, sampleK } from './rng';

export interface SecondaryOption {
  bonus: number[][];
  attributes?: Attributes;
}

export interface WheelBuildParams {
  design: CoveringDesignV1;
  /** Selected primary-pool numbers (v values, or v - keys when key numbers are used). */
  pool: number[];
  keyNumbers?: number[];
  attach?: { strategy: SecondaryAttach; options: SecondaryOption[] };
  ticketCost: number;
  budget?: number;
}

export interface WheelBuildResult {
  tickets: Ticket[];
  blocks: number;
  fullWheelBlocks: string;
  cost: number;
  fullWheelCost: number;
  savingsPct: number;
  guarantee: { v: number; k: number; t: number; m: number; keys: number } | null;
  /** True when the full verified design is used (not budget-reduced). */
  guaranteeHolds: boolean;
  coverageFraction: number;
  recordSize?: number;
}

export function wheelUnavailable(v: number, k: number, t: number, m: number): RpcError {
  return {
    code: 'WHEEL_DESIGN_UNAVAILABLE',
    message: `No verified covering design for C(${v},${k},${t},${m}).`,
    recoverable: true,
  };
}

function masksOf(blocks: number[][]): number[] {
  return blocks.map((b) => b.reduce((acc, i) => acc | (1 << i), 0));
}

/** Iterate all m-subsets of 0..v-1 as bitmasks (v <= 31). */
function* subsetsMask(v: number, m: number): Generator<number> {
  if (m === 0) {
    yield 0;
    return;
  }
  const idx = Array.from({ length: m }, (_, i) => i);
  for (;;) {
    let mask = 0;
    for (const i of idx) mask |= 1 << i;
    yield mask;
    let i = m - 1;
    while (i >= 0 && idx[i] === v - m + i) i--;
    if (i < 0) return;
    idx[i]!++;
    for (let j = i + 1; j < m; j++) idx[j] = idx[j - 1]! + 1;
  }
}

export interface VerifyResult {
  ok: boolean;
  exhaustive: boolean;
  checked: number;
  uncovered: number;
}

/** Verify every m-subset meets some block in at least t points. Exhaustive when C(v,m) <= limit. */
export function verifyCovering(d: Pick<CoveringDesignV1, 'v' | 'k' | 't' | 'm' | 'blocks'>, limit = 400000): VerifyResult {
  if (d.blocks.some((b) => b.length !== d.k || b.some((x) => x < 0 || x >= d.v) || new Set(b).size !== d.k))
    return { ok: false, exhaustive: true, checked: 0, uncovered: -1 };
  if (d.v > 31 || choose(d.v, d.m) > BigInt(limit)) {
    // bounded randomized check
    const rng = new SplitMix64(12345);
    const items = Array.from({ length: d.v }, (_, i) => i);
    let bad = 0;
    for (let i = 0; i < 20000; i++) {
      const s = new Set(sampleK(rng, items, d.m));
      if (!d.blocks.some((b) => b.reduce((c, x) => c + (s.has(x) ? 1 : 0), 0) >= d.t)) bad++;
    }
    return { ok: bad === 0, exhaustive: false, checked: 20000, uncovered: bad };
  }
  const masks = masksOf(d.blocks);
  let checked = 0;
  let bad = 0;
  for (const M of subsetsMask(d.v, d.m)) {
    checked++;
    let ok = false;
    for (let i = 0; i < masks.length; i++)
      if (popcount32(masks[i]! & M) >= d.t) {
        ok = true;
        break;
      }
    if (!ok) bad++;
  }
  return { ok: bad === 0, exhaustive: true, checked, uncovered: bad };
}

/** Greedy max-coverage subset of blocks, used for budget-reduced wheels. */
function* reduceToBudget(d: CoveringDesignV1, count: number): Steps<{ blocks: number[][]; coverage: number }> {
  if (d.v > 31 || choose(d.v, d.m) > 200000n) return { blocks: d.blocks.slice(0, count), coverage: NaN };
  const masks = masksOf(d.blocks);
  const subs = Array.from(subsetsMask(d.v, d.m));
  const covered = new Uint8Array(subs.length);
  const used = new Set<number>();
  let cov = 0;
  const chosen: number[][] = [];
  while (chosen.length < count && used.size < masks.length) {
    let best = -1;
    let bestGain = -1;
    for (let b = 0; b < masks.length; b++) {
      if ((b & 7) === 7) yield;
      if (used.has(b)) continue;
      let g = 0;
      for (let s = 0; s < subs.length; s++) if (!covered[s] && popcount32(masks[b]! & subs[s]!) >= d.t) g++;
      if (g > bestGain) {
        bestGain = g;
        best = b;
      }
    }
    used.add(best);
    chosen.push(d.blocks[best]!);
    for (let s = 0; s < subs.length; s++) if (!covered[s] && popcount32(masks[best]! & subs[s]!) >= d.t) covered[s] = 1;
    cov += bestGain;
  }
  return { blocks: chosen, coverage: cov / subs.length };
}

export function buildWheel(p: WheelBuildParams): WheelBuildResult | RpcError {
  return drain(buildWheelSteps(p));
}

/** Cooperative form of {@link buildWheel}; the budget reduction yields between blocks. */
export function* buildWheelSteps(p: WheelBuildParams): Steps<WheelBuildResult | RpcError> {
  const d = p.design;
  const pool = [...p.pool].sort((a, b) => a - b);
  const keys = [...(p.keyNumbers ?? [])].sort((a, b) => a - b);
  if (pool.length !== d.v)
    return { code: 'INVALID_PARAMS', message: `Pool has ${pool.length} numbers, design expects ${d.v}.`, recoverable: true };

  let blocks = d.blocks;
  let guaranteeHolds = true;
  let coverage = 1;
  if (p.budget !== undefined && p.budget > 0) {
    const maxTickets = Math.floor(p.budget / p.ticketCost);
    if (maxTickets < 1) return { code: 'INVALID_PARAMS', message: 'Budget buys no ticket.', recoverable: true };
    if (maxTickets < blocks.length) {
      const r = yield* reduceToBudget(d, maxTickets);
      blocks = r.blocks;
      coverage = r.coverage;
      guaranteeHolds = false;
    }
  }

  const main = blocks.map((b) => [...b.map((i) => pool[i]!), ...keys].sort((a, c) => a - c));
  let tickets: Ticket[] = main.map((m) => ({ pools: [m] }));

  if (p.attach && p.attach.options.length) {
    const opts = p.attach.options;
    const out: Ticket[] = [];
    const mk = (m: number[], o: SecondaryOption): Ticket => {
      const t: Ticket = { pools: [m, ...o.bonus.map((b) => [...b])] };
      if (o.attributes) t.attributes = { ...o.attributes };
      return t;
    };
    main.forEach((m, i) => {
      if (p.attach!.strategy === 'fixed') out.push(mk(m, opts[0]!));
      else if (p.attach!.strategy === 'round-robin') out.push(mk(m, opts[i % opts.length]!));
      else for (const o of opts) out.push(mk(m, o));
    });
    tickets = out;
  }

  const k = d.k + keys.length;
  const full = choose(d.v + keys.length, k);
  const fullCost = Number(full) * p.ticketCost;
  const cost = tickets.length * p.ticketCost;
  return {
    tickets,
    blocks: blocks.length,
    fullWheelBlocks: full.toString(),
    cost,
    fullWheelCost: fullCost,
    savingsPct: fullCost > 0 ? Math.max(0, (1 - cost / fullCost) * 100) : 0,
    guarantee: { v: d.v, k: d.k, t: d.t, m: d.m, keys: keys.length },
    guaranteeHolds,
    coverageFraction: coverage,
    recordSize: d.recordSize,
  };
}

export interface SimulateParams {
  /** Main-pool part of each wheel ticket. */
  tickets: number[][];
  pool: number[];
  keyNumbers?: number[];
  m: number;
  t: number;
  trials: number;
  seed: number;
}

export interface SimulateResult {
  trials: number;
  failures: number;
  /** Example of the last trial, for the "draw another result" UI. */
  example: { drawn: number[]; bestTicket: number; bestHits: number } | null;
}

/** Simulate draws whose m numbers fall inside the pool; check the t-if-m guarantee each trial. */
export function simulateGuarantee(p: SimulateParams): SimulateResult {
  return drain(simulateGuaranteeSteps(p));
}

/** Cooperative form of {@link simulateGuarantee}: yields every 256 trials. */
export function* simulateGuaranteeSteps(p: SimulateParams): Steps<SimulateResult> {
  const rng = new SplitMix64(p.seed);
  const keys = p.keyNumbers ?? [];
  const sets = p.tickets.map((t) => new Set(t));
  let failures = 0;
  let example: SimulateResult['example'] = null;
  for (let i = 0; i < p.trials; i++) {
    if ((i & 255) === 255) yield;
    const drawn = [...keys, ...sampleK(rng, p.pool, p.m)];
    let best = -1;
    let bestHits = -1;
    sets.forEach((s, ti) => {
      let h = 0;
      for (const v of drawn) if (s.has(v)) h++;
      if (h > bestHits) {
        bestHits = h;
        best = ti;
      }
    });
    if (bestHits < p.t + keys.length) failures++;
    example = { drawn: drawn.sort((a, b) => a - b), bestTicket: best, bestHits };
  }
  return { trials: p.trials, failures, example };
}
