import type { CoveringDesignV1 } from '../../contracts';
import type { CoveringIndexEntry } from '../../storage/loader';
import type { WheelBuildResult } from '../../engine/wheels';

export interface WheelPreset {
  t: number;
  m: number;
  /** The shipped design for the current pool size, or undefined when this `(t, m)` has none (preset disabled). */
  entry: CoveringIndexEntry | undefined;
}

/**
 * Presets offered for `k'`-number tickets: every `(t, m)` shipped for that `k'`,
 * each tied to the entry matching the pool size `v'`. Presets without an entry are listed but unsupported.
 */
export function wheelPresets(index: readonly CoveringIndexEntry[], kPrime: number, vPrime: number): WheelPreset[] {
  const all = index.filter((e) => e.k === kPrime);
  const combos = new Map<string, { t: number; m: number }>();
  for (const e of all) combos.set(`${e.t},${e.m}`, { t: e.t, m: e.m });
  return [...combos.values()]
    .sort((a, b) => a.m - b.m || b.t - a.t)
    .map((c) => ({ ...c, entry: all.find((e) => e.v === vPrime && e.t === c.t && e.m === c.m) }));
}

/** Finds the design for `(v, t, m)` in a loaded table; throws a recoverable `WHEEL_DESIGN_UNAVAILABLE` when absent. */
export function pickDesign(designs: readonly CoveringDesignV1[], v: number, t: number, m: number): CoveringDesignV1 {
  const d = designs.find((x) => x.v === v && x.t === t && x.m === m);
  if (!d) throw Object.assign(new Error('unavailable'), { code: 'WHEEL_DESIGN_UNAVAILABLE', recoverable: true });
  return d;
}

/** True when the error is the recoverable "no verified design" response (from the worker or from {@link pickDesign}). */
export function isDesignUnavailable(e: unknown): boolean {
  return typeof e === 'object' && e !== null && (e as { code?: unknown }).code === 'WHEEL_DESIGN_UNAVAILABLE';
}

export interface WheelComparison {
  /** Ticket count of the full wheel carrying the same secondary attachments as the built wheel. */
  fullTickets: string;
  fullCost: number;
  /** Exact money saved against that full wheel, in the game's currency, never negative. */
  saving: number;
}

/**
 * Compares the built wheel with the full wheel on equal terms. A `cartesian` attachment multiplies every
 * main-pool block by the secondary options, so the full wheel is scaled by the same factor.
 */
export function wheelComparison(w: Pick<WheelBuildResult, 'cost' | 'fullWheelCost' | 'fullWheelBlocks' | 'blocks' | 'tickets'>): WheelComparison {
  const mult = w.blocks > 0 ? Math.max(1, Math.round(w.tickets.length / w.blocks)) : 1;
  const fullCost = w.fullWheelCost * mult;
  return { fullTickets: (BigInt(w.fullWheelBlocks) * BigInt(mult)).toString(), fullCost, saving: Math.max(0, fullCost - w.cost) };
}
