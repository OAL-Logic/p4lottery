/**
 * Pure helpers for the Vault syndicate split sheet (no I/O, no engine value imports).
 * Money is allocated in integer minor units (largest remainder) so seat amounts always add up.
 */
import type { DrawRulesV1, Ticket } from '../contracts';
import { isSafeAlias } from './pii';

/** Largest share count one seat can hold; keeps the integer arithmetic far from overflow. */
export const MAX_SHARES = 1_000_000;

/** Multiplicative binomial. Exact in `Number` for the pick counts a game allows. */
function choose(n: number, k: number): number {
  if (k < 0 || k > n) return 0;
  let r = 1;
  for (let i = 1; i <= Math.min(k, n - k); i++) r = (r * (n - i + 1)) / i;
  return Math.round(r);
}

/** Bets one ticket holds: `C(picks, minPick)`. A ticket below `minPick` counts as one bet. */
export function ticketBets(rules: Pick<DrawRulesV1, 'mainPool'>, ticket: Ticket): number {
  const base = rules.mainPool.minPick;
  const picks = ticket.pools[0]?.length ?? base;
  return picks <= base ? 1 : choose(picks, base);
}

/** Price of one ticket: `C(picks, minPick) x ticketCost` (the odds table row cost). */
export function ticketPrice(rules: Pick<DrawRulesV1, 'mainPool' | 'ticketCost'>, ticket: Ticket): number {
  return ticketBets(rules, ticket) * rules.ticketCost;
}

/** Fraction digits of a currency in a locale (for example 2 for USD, 0 for JPY). */
export function currencyFractionDigits(locale: string, currency: string): number {
  try {
    const d = new Intl.NumberFormat(locale, { style: 'currency', currency }).resolvedOptions().maximumFractionDigits;
    return typeof d === 'number' ? d : 2;
  } catch {
    return 2;
  }
}

/** A share count is an integer of at least 1. NaN and infinities become 1. */
export function normalizeShares(x: unknown): number {
  const n = Number(x);
  if (!Number.isFinite(n)) return 1;
  return Math.min(MAX_SHARES, Math.max(1, Math.round(n)));
}

export interface SeatInput {
  alias: string;
  shares: number;
}

export interface SeatSplit {
  alias: string;
  shares: number;
  /** Cost and prize in minor units (integers). */
  costMinor: number;
  prizeMinor: number;
  /** Cost and prize in major units: `minor / 10^fractionDigits`. */
  cost: number;
  prize: number;
}

export interface SheetSplit {
  seats: SeatSplit[];
  totalShares: number;
  fractionDigits: number;
  /** Bets across all tickets. */
  bets: number;
  totalCostMinor: number;
  prizeTotalMinor: number;
  totalCost: number;
  prizeTotal: number;
}

/** Split `total` minor units by integer `weights`; the largest remainders get the leftover units (ties: first seat). */
function allocate(total: number, weights: number[]): number[] {
  const sum = weights.reduce((a, w) => a + BigInt(w), 0n);
  const T = BigInt(total);
  const base = weights.map((w) => (T * BigInt(w)) / sum);
  const rem = weights.map((w) => (T * BigInt(w)) % sum);
  let left = Number(T - base.reduce((a, b) => a + b, 0n));
  const order = weights.map((_, i) => i).sort((a, b) => (rem[a]! === rem[b]! ? a - b : rem[a]! > rem[b]! ? -1 : 1));
  const out = base.map(Number);
  for (const i of order) {
    if (left <= 0) break;
    out[i]! += 1;
    left--;
  }
  return out;
}

function toMinor(x: number, digits: number): number {
  return Number.isFinite(x) && x > 0 ? Math.round(x * 10 ** digits) : 0;
}

/**
 * Split the cost of the tickets and a prize between seats by shares.
 * `unitCost` is the price of one bet, `tickets` the bet count of each ticket (see `ticketBets`).
 */
export function splitSheet(input: {
  unitCost: number;
  tickets: readonly number[];
  prize: number;
  members: readonly SeatInput[];
  fractionDigits?: number;
}): SheetSplit {
  const digits = Number.isInteger(input.fractionDigits) ? Math.min(6, Math.max(0, input.fractionDigits!)) : 2;
  const factor = 10 ** digits;
  const bets = input.tickets.reduce((a, b) => a + (Number.isFinite(b) && b > 0 ? Math.round(b) : 0), 0);
  const totalCostMinor = toMinor(input.unitCost, digits) * bets;
  const prizeTotalMinor = toMinor(input.prize, digits);
  const shares = input.members.map((m) => normalizeShares(m.shares));
  const costs = shares.length ? allocate(totalCostMinor, shares) : [];
  const prizes = shares.length ? allocate(prizeTotalMinor, shares) : [];
  const seats = input.members.map((m, i) => ({
    alias: m.alias,
    shares: shares[i]!,
    costMinor: costs[i]!,
    prizeMinor: prizes[i]!,
    cost: costs[i]! / factor,
    prize: prizes[i]! / factor,
  }));
  return {
    seats,
    totalShares: shares.reduce((a, b) => a + b, 0),
    fractionDigits: digits,
    bets,
    totalCostMinor,
    prizeTotalMinor,
    totalCost: totalCostMinor / factor,
    prizeTotal: prizeTotalMinor / factor,
  };
}

/** `ok`, or why the sheet may not be saved: an unsafe alias, or an alias that repeats another (case-insensitive). */
export function checkAliases(members: readonly SeatInput[]): 'ok' | 'invalid' | 'duplicate' {
  const seen = new Set<string>();
  for (const m of members) {
    const a = m.alias.trim();
    if (!isSafeAlias(a)) return 'invalid';
    const key = a.toLowerCase();
    if (seen.has(key)) return 'duplicate';
    seen.add(key);
  }
  return 'ok';
}
