import type { Attributes, Ticket } from '../contracts';
import { structureMetrics } from './analyze';
import { activePoolSize, poolDef, type Dataset } from './dataset';
import { SplitMix64, sampleK } from './rng';

export type Range = [number, number];

export interface GenFilters {
  sum?: Range;
  odd?: Range;
  span?: Range;
  ac?: Range;
  consecutive?: Range;
  repeats?: Range;
  digit?: Range;
}

export interface GenParams {
  pickCount: number;
  fixed: number[];
  excluded: number[];
  bonusFixed?: number[][];
  bonusExcluded?: number[][];
  bonusPicks?: number[];
  filters?: GenFilters;
  count: number;
  seed: number;
  maxAttempts?: number;
  attributes?: Attributes;
  /** Previous-draw main numbers (needed by the `repeats` filter). */
  lastDraw?: number[] | null;
}

export interface GenResult {
  tickets: Ticket[];
  attempts: number;
  rejected: Record<string, number>;
  exhausted: boolean;
  /** Share of 2,000 sampled candidates that survive the filters. */
  survivalRate: number;
  /** Set when fixed/excluded anchors cannot form a ticket. */
  invalid?: string;
}

const inRange = (v: number, r?: Range) => !r || (v >= r[0] && v <= r[1]);

export function filterReason(main: number[], f: GenFilters | undefined, last?: number[] | null): string | null {
  if (!f) return null;
  const s = structureMetrics(main);
  if (!inRange(s.sum, f.sum)) return 'sum';
  if (!inRange(s.odd, f.odd)) return 'odd';
  if (!inRange(s.span, f.span)) return 'span';
  if (!inRange(s.ac, f.ac)) return 'ac';
  if (!inRange(s.consecutive, f.consecutive)) return 'consecutive';
  if (!inRange(s.digit, f.digit)) return 'digit';
  if (f.repeats && last) {
    const set = new Set(last);
    let r = 0;
    for (const v of main) if (set.has(v)) r++;
    if (!inRange(r, f.repeats)) return 'repeats';
  }
  return null;
}

/** Seeded, filter-pruned ticket generation. Rejection sampling on the full combination space. */
export function generate(
  ds: Dataset,
  p: GenParams,
  hooks: { shouldStop?: () => boolean; onYield?: (attempts: number) => Promise<void> | void } = {},
): GenResult | Promise<GenResult> {
  return run(ds, p, hooks);
}

async function run(ds: Dataset, p: GenParams, hooks: { shouldStop?: () => boolean; onYield?: (a: number) => Promise<void> | void }): Promise<GenResult> {
  const rules = ds.rules;
  const main = rules.mainPool;
  const size = activePoolSize(ds, 0);
  const all: number[] = [];
  for (let v = main.min; v < main.min + size; v++) all.push(v);
  const excluded = new Set(p.excluded);
  const fixed = [...new Set(p.fixed)].filter((v) => !excluded.has(v));
  const variable = all.filter((v) => !excluded.has(v) && !fixed.includes(v));
  const need = p.pickCount - fixed.length;
  const empty: GenResult = { tickets: [], attempts: 0, rejected: {}, exhausted: false, survivalRate: 0 };
  if (need < 0) return { ...empty, invalid: 'tooManyFixed' };
  if (need > variable.length) return { ...empty, invalid: 'tooFewVariable' };

  const rng = new SplitMix64(p.seed);
  const rejected: Record<string, number> = {};
  const maxAttempts = p.maxAttempts ?? 200000;

  const makeBonus = (): number[][] =>
    rules.bonusPools.map((bp, i) => {
      const bsize = activePoolSize(ds, i + 1);
      const ex = new Set(p.bonusExcluded?.[i] ?? []);
      const fx = [...new Set(p.bonusFixed?.[i] ?? [])].filter((v) => !ex.has(v));
      const pool: number[] = [];
      for (let v = bp.min; v < bp.min + bsize; v++) if (!ex.has(v) && !fx.includes(v)) pool.push(v);
      const n = (p.bonusPicks?.[i] ?? bp.minPick) - fx.length;
      return [...fx, ...sampleK(rng, pool, Math.max(0, n))].sort((a, b) => a - b);
    });

  const candidate = (): number[] => [...fixed, ...sampleK(rng, variable, need)].sort((a, b) => a - b);

  // survival estimate on its own PRNG stream so tickets stay reproducible
  const estRng = new SplitMix64(p.seed ^ 0x5bd1e995);
  let surv = 0;
  const S = 2000;
  for (let i = 0; i < S; i++) {
    const c = [...fixed, ...sampleK(estRng, variable, need)].sort((a, b) => a - b);
    if (!filterReason(c, p.filters, p.lastDraw)) surv++;
  }

  const tickets: Ticket[] = [];
  let attempts = 0;
  while (tickets.length < p.count && attempts < maxAttempts) {
    attempts++;
    if (attempts % 2048 === 0) {
      await hooks.onYield?.(attempts);
      if (hooks.shouldStop?.()) break;
    }
    const c = candidate();
    const why = filterReason(c, p.filters, p.lastDraw);
    if (why) {
      rejected[why] = (rejected[why] ?? 0) + 1;
      continue;
    }
    const t: Ticket = { pools: [c, ...makeBonus()] };
    if (p.attributes) t.attributes = { ...p.attributes };
    else if (rules.categoricalPools.length)
      t.attributes = Object.fromEntries(rules.categoricalPools.map((cp) => [cp.id, cp.values[rng.int(cp.values.length)]!.code]));
    tickets.push(t);
  }
  void poolDef;
  return { tickets, attempts, rejected, exhausted: tickets.length < p.count, survivalRate: surv / S };
}
