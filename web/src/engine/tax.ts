export interface TaxInput {
  jackpot: number;
  /** Cash option as a percent of the advertised jackpot. */
  cashShare: number;
  /** Federal or national rate in percent. */
  federal: number;
  /** State or local rate in percent. */
  state: number;
  years: number;
  /** Annual payment growth in percent. */
  growth: number;
}

export interface TaxEstimate {
  cashNet: number;
  annuityNet: number;
  firstPaymentNet: number;
}

const MAX_YEARS = 1000;

/** NaN, infinity and negatives become 0; the result never exceeds `max`. */
function clamp(x: number, max = Number.POSITIVE_INFINITY): number {
  return Number.isFinite(x) && x > 0 ? Math.min(x, max) : 0;
}

const finite = (x: number): number => (Number.isFinite(x) ? x : 0);

/**
 * Net lump sum and growing annuity for an advertised jackpot. Pure arithmetic on user-entered rates.
 * Rates clamp to 0-100 and the combined tax rate to 100, so no result is negative or `NaN`.
 * Years round to an integer of at least 1 (capped at 1000 to keep the sum finite).
 */
export function taxEstimate(p: TaxInput): TaxEstimate {
  const jackpot = clamp(p.jackpot);
  const cashShare = clamp(p.cashShare, 100);
  const combined = Math.min(100, clamp(p.federal, 100) + clamp(p.state, 100));
  const net = 1 - combined / 100;
  const g = 1 + clamp(p.growth, 100) / 100;
  const rounded = Number.isFinite(p.years) ? Math.round(p.years) : 1;
  const years = Math.min(MAX_YEARS, Math.max(1, rounded));
  let weights = 0;
  for (let i = 0; i < years; i++) weights += g ** i;
  const first = jackpot / weights;
  return {
    cashNet: finite(jackpot * (cashShare / 100) * net),
    annuityNet: finite(jackpot * net),
    firstPaymentNet: finite(first * net),
  };
}
