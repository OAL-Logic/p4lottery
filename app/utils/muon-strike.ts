// Pure helpers for Cosmic Ray Muon Strike simulation, API parsing, banner text,
// and Fibonacci-sphere shockwave coordinates/timing (Story 2.4).

import type { MuonStrikeDetails } from '../stores/useResonanceStore';

export const MUON_SHOCKWAVE_DURATION_S = 1.5;
export const MAX_FRAME_DELTA_S = 0.1;

export interface GameTicketRules {
  pickCount: number;
  lo: number;
  hi: number;
}

const GAME_RULES_MAP: Record<string, GameTicketRules> = {
  'br/mega-sena': { pickCount: 6, lo: 1, hi: 60 },
  'br/lotofacil': { pickCount: 15, lo: 1, hi: 25 },
  'br/quina': { pickCount: 5, lo: 1, hi: 80 },
  'br/lotomania': { pickCount: 50, lo: 0, hi: 99 },
  'br/dupla-sena': { pickCount: 6, lo: 1, hi: 50 },
  'br/dia-de-sorte': { pickCount: 7, lo: 1, hi: 31 },
  'us/powerball': { pickCount: 5, lo: 1, hi: 69 },
  'us/mega-millions': { pickCount: 5, lo: 1, hi: 70 },
  'eu/euro-millions': { pickCount: 5, lo: 1, hi: 50 },
};

const DEFAULT_GAME_RULES: GameTicketRules = { pickCount: 6, lo: 1, hi: 60 };

export function getGameTicketRules(activeGame: string): GameTicketRules {
  return GAME_RULES_MAP[activeGame] ?? DEFAULT_GAME_RULES;
}

function defaultBaseTicket(rules: GameTicketRules): number[] {
  const { pickCount, lo, hi } = rules;
  const span = hi - lo + 1;
  const count = Math.min(pickCount, span);
  const ticket: number[] = [];
  for (let i = 0; i < count; i++) {
    const val = lo + Math.floor(((i + 0.5) * span) / count);
    ticket.push(val);
  }
  return ticket;
}

/**
 * Simulate a single-event upset (XOR bit-flip) on a valid ticket for `game`.
 * `game` is a registry slug or explicit `GameTicketRules`.
 * Clamps into [lo, hi], guarantees uniqueness, and preserves accurate mutatedIndex
 * and originalValue even after sorting.
 * When the ticket already holds every number of the pool, no flip can change it:
 * the result reports no strike (`bitFlipValue: 0`, unchanged ticket and value).
 */
export function buildSimulatedMuonStrike(
  game: string | GameTicketRules,
  rng: () => number = Math.random,
  nowIso: string = new Date().toISOString(),
  baseTicket?: readonly number[],
): MuonStrikeDetails {
  const rules = typeof game === 'string' ? getGameTicketRules(game) : game;
  const { lo, hi } = rules;
  const originalTicket = (
    baseTicket && baseTicket.length > 0 ? [...baseTicket] : defaultBaseTicket(rules)
  ).sort((a, b) => a - b);

  const originalIndex = Math.min(
    originalTicket.length - 1,
    Math.max(0, Math.floor(rng() * originalTicket.length)),
  );
  const originalValue = originalTicket[originalIndex];

  // Full pool: every value in [lo, hi] is taken, so a flip is a no-op. Report no strike.
  const inRange = new Set(originalTicket.filter((n) => n >= lo && n <= hi));
  if (inRange.size >= hi - lo + 1) {
    return {
      originalTicket,
      mutatedTicket: [...originalTicket],
      mutatedIndex: originalIndex,
      bitFlipValue: 0,
      originalValue,
      mutatedValue: originalValue,
      timestamp: nowIso,
    };
  }

  // Bitwise XOR flip: bit_flip = 1 << rand(0, maxBit) (0..5 for Mega-Sena 1..60)
  const maxBit = hi > 0 ? Math.floor(Math.log2(hi)) : 0;
  const bitPos = Math.min(maxBit, Math.max(0, Math.floor(rng() * (maxBit + 1))));
  const bitFlipValue = 1 << bitPos;

  let mutatedValue = originalValue ^ bitFlipValue;
  if (mutatedValue < lo) mutatedValue = lo;
  if (mutatedValue > hi) mutatedValue = hi;

  const existing = new Set(originalTicket);
  if (existing.has(mutatedValue)) {
    const span = hi - lo + 1;
    let found = false;
    for (let step = 1; step <= span; step++) {
      const candidate = lo + (((mutatedValue - lo + step) % span) + span) % span;
      if (!existing.has(candidate)) {
        mutatedValue = candidate;
        found = true;
        break;
      }
    }
    if (!found) {
      mutatedValue = originalValue;
    }
  }

  const mutatedTicket = [...originalTicket];
  mutatedTicket[originalIndex] = mutatedValue;
  mutatedTicket.sort((a, b) => a - b);
  const mutatedIndex = mutatedTicket.indexOf(mutatedValue);

  return {
    originalTicket,
    mutatedTicket,
    mutatedIndex,
    bitFlipValue,
    originalValue,
    mutatedValue,
    timestamp: nowIso,
  };
}

const isNumberArray = (v: unknown): v is number[] =>
  Array.isArray(v) && v.every((n) => typeof n === 'number' && Number.isFinite(n));

/**
 * Parse a suggest API response into `MuonStrikeDetails` when the engine reports a
 * cosmic-ray muon strike. Uses structured `_last_muon_strike` when present and falls
 * back to multiset diffing on `original_ticket` vs `tickets` (safe for sorted arrays).
 */
export function parseMuonStrikeFromSuggestResponse(
  data: any,
  nowIso: string = new Date().toISOString(),
): MuonStrikeDetails | null {
  const meta = data?.metadata;
  if (!meta || !(meta.cosmic_ray_detected || meta.muon_strike || meta._last_muon_strike)) {
    return null;
  }

  const rawStrike = meta._last_muon_strike;
  if (rawStrike && typeof rawStrike === 'object') {
    const origTicket = isNumberArray(rawStrike.original_ticket)
      ? [...rawStrike.original_ticket]
      : null;
    const mutTicket = isNumberArray(rawStrike.mutated_ticket)
      ? [...rawStrike.mutated_ticket]
      : null;
    if (origTicket && mutTicket && mutTicket.length > 0) {
      const mutatedIndex =
        typeof rawStrike.mutated_index === 'number' &&
        Number.isInteger(rawStrike.mutated_index) &&
        rawStrike.mutated_index >= 0 &&
        rawStrike.mutated_index < mutTicket.length
          ? rawStrike.mutated_index
          : 0;
      const originalValue =
        typeof rawStrike.original_value === 'number' && Number.isFinite(rawStrike.original_value)
          ? rawStrike.original_value
          : origTicket[mutatedIndex];
      const mutatedValue =
        typeof rawStrike.mutated_value === 'number' && Number.isFinite(rawStrike.mutated_value)
          ? rawStrike.mutated_value
          : mutTicket[mutatedIndex];
      const bitFlipValue =
        typeof rawStrike.bit_flip_value === 'number' && Number.isFinite(rawStrike.bit_flip_value)
          ? rawStrike.bit_flip_value
          : (originalValue ?? 0) ^ (mutatedValue ?? 0);

      return {
        originalTicket: origTicket,
        mutatedTicket: mutTicket,
        mutatedIndex,
        bitFlipValue,
        originalValue,
        mutatedValue,
        timestamp: nowIso,
      };
    }
  }

  const tickets = Array.isArray(data?.tickets) ? data.tickets : [];
  if (tickets.length === 0 || !isNumberArray(tickets[0])) {
    return null;
  }

  const mutatedTicket = [...tickets[0]];
  const originalTicket = isNumberArray(meta.original_ticket)
    ? [...meta.original_ticket]
    : [...mutatedTicket];

  // Multiset diff handles sorted tickets where mutation moved the element's index
  const origCounts = new Map<number, number>();
  for (const n of originalTicket) origCounts.set(n, (origCounts.get(n) ?? 0) + 1);
  const mutCounts = new Map<number, number>();
  for (const n of mutatedTicket) mutCounts.set(n, (mutCounts.get(n) ?? 0) + 1);

  let originalValue: number | undefined;
  let mutatedValue: number | undefined;
  for (const n of originalTicket) {
    if ((origCounts.get(n) ?? 0) > (mutCounts.get(n) ?? 0)) {
      originalValue = n;
      break;
    }
  }
  for (const n of mutatedTicket) {
    if ((mutCounts.get(n) ?? 0) > (origCounts.get(n) ?? 0)) {
      mutatedValue = n;
      break;
    }
  }

  const mutatedIndex =
    mutatedValue !== undefined ? Math.max(0, mutatedTicket.indexOf(mutatedValue)) : 0;
  const resolvedOriginal = originalValue ?? originalTicket[mutatedIndex] ?? 0;
  const resolvedMutated = mutatedValue ?? mutatedTicket[mutatedIndex] ?? resolvedOriginal;

  return {
    originalTicket,
    mutatedTicket,
    mutatedIndex,
    bitFlipValue: resolvedOriginal ^ resolvedMutated,
    originalValue: resolvedOriginal,
    mutatedValue: resolvedMutated,
    timestamp: nowIso,
  };
}

/**
 * Format AC 2.4.3 banner text:
 * ⚡ COSMIC RAY DETECTED: SINGLE-EVENT UPSET (BIT FLIP) MUTATED TICKET AT INDEX X [VAL ^ Y]
 */
export function formatMuonStrikeBanner(strike: MuonStrikeDetails): {
  headline: string;
  detail: string;
  fullText: string;
} {
  const val = strike.originalValue ?? strike.originalTicket[strike.mutatedIndex] ?? 0;
  const headline = '⚡ COSMIC RAY DETECTED: SINGLE-EVENT UPSET (BIT FLIP)';
  const detail = `MUTATED TICKET AT INDEX ${strike.mutatedIndex} [${val} ^ ${strike.bitFlipValue}]`;
  return {
    headline,
    detail,
    fullText: `${headline} ${detail}`,
  };
}

/**
 * Map a mutated ticket node onto well-distributed golden-spiral coordinates on the
 * Fibonacci sphere of radius `baseRadius`. Safe for any `particleCount` / index.
 */
export function muonStrikeOrigin(
  mutatedIndex: number,
  mutatedValue: number | undefined,
  particleCount: number,
  baseRadius: number = 7.0,
): [number, number, number] {
  if (!Number.isFinite(particleCount) || particleCount <= 0 || !Number.isFinite(baseRadius)) {
    return [0, 0, Number.isFinite(baseRadius) ? baseRadius : 7.0];
  }
  const safeIndex = Number.isFinite(mutatedIndex) ? Math.abs(Math.trunc(mutatedIndex)) : 0;
  const safeVal =
    typeof mutatedValue === 'number' && Number.isFinite(mutatedValue)
      ? Math.abs(Math.trunc(mutatedValue))
      : safeIndex + 1;
  // Golden-ratio fractional stride distributes small indices/balls across the whole sphere
  const GOLDEN_CONJUGATE = 0.6180339887498949;
  const seed = safeVal * 17 + safeIndex + 1;
  const u = (seed * GOLDEN_CONJUGATE) % 1;
  const nodeIdx = Math.min(particleCount - 1, Math.floor(u * particleCount));
  const cosPhi = Math.max(-1, Math.min(1, -1 + (2 * (nodeIdx + 0.5)) / particleCount));
  const phi = Math.acos(cosPhi);
  const theta = Math.sqrt(particleCount * Math.PI) * phi;

  return [
    baseRadius * Math.sin(phi) * Math.cos(theta),
    baseRadius * Math.sin(phi) * Math.sin(theta),
    baseRadius * Math.cos(phi),
  ];
}

/**
 * Advance the shockwave elapsed timer (seconds) by clamped `delta`.
 * Returns `0` when inactive or once the animation exceeds `duration` (1.5s).
 */
export function stepMuonShockwave(
  currentTime: number,
  delta: number,
  duration: number = MUON_SHOCKWAVE_DURATION_S,
): number {
  if (!Number.isFinite(currentTime) || currentTime <= 0) return 0;
  const dt = Number.isFinite(delta) && delta > 0 ? Math.min(delta, MAX_FRAME_DELTA_S) : 0;
  const next = currentTime + dt;
  return next > duration ? 0 : next;
}
