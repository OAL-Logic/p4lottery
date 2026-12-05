import type { Ticket } from '../contracts';
import { structureMetrics, type AnalysisResult } from './analyze';
import type { Steps } from './cooperative';

export const PILLAR_WEIGHTS = { cycle: 0.3, repetition: 0.25, delay: 0.2, structure: 0.25 } as const;

export interface Msg {
  key: string;
  params?: Record<string, number | string>;
}

export interface RankResult {
  applicable: boolean;
  score: number | null;
  pillars: { cycle: number; repetition: number; delay: number; structure: number } | null;
  reasons: Msg[];
  warnings: Msg[];
}

const gauss = (z: number) => Math.exp(-0.5 * z * z);

function bandScore(v: number, p10: number, p90: number): number {
  if (v >= p10 && v <= p90) return 1;
  const scale = Math.max(p90 - p10, 1) / 2.56;
  const dist = v < p10 ? p10 - v : v - p90;
  return gauss(dist / scale);
}

/**
 * 4-pillar heuristic adherence score. It describes how typical a ticket looks next to the
 * history. It does not change the draw probability of the ticket.
 */
export function rankTicket(
  a: AnalysisResult,
  ticket: Ticket,
  lastDraw: number[] | null,
  drawCount: number,
  min: number,
): RankResult {
  const main = [...(ticket.pools[0] ?? [])].sort((x, y) => x - y);
  if (main.length !== drawCount || a.observations === 0) {
    return {
      applicable: false,
      score: null,
      pillars: null,
      reasons: [],
      warnings: [{ key: main.length !== drawCount ? 'rankNeedsDrawSize' : 'rankNoHistory', params: { drawCount } }],
    };
  }
  const pool = a.pools[0]!;
  const reasons: Msg[] = [];
  const warnings: Msg[] = [];

  // cycle: fresh share of the ticket vs share of unseen numbers left in the current cycle
  const remaining = new Set(a.cycle.current.remaining);
  const fresh = main.filter((v) => remaining.has(v)).length / main.length;
  const target = remaining.size / pool.size;
  const cycle = gauss((fresh - target) / 0.25);
  reasons.push({ key: 'cycleShare', params: { fresh: Math.round(fresh * 100), target: Math.round(target * 100) } });
  if (Math.abs(fresh - target) > 0.35) warnings.push({ key: 'cycleOff' });

  // repetition: overlap with the previous draw vs historical mean and sd
  let overlap = 0;
  if (lastDraw) {
    const s = new Set(lastDraw);
    overlap = main.filter((v) => s.has(v)).length;
  }
  const sdRep = Math.max(a.repetition.sd, 0.5);
  const repetition = gauss((overlap - a.repetition.mean) / sdRep);
  reasons.push({ key: 'repeatCount', params: { overlap, mean: Number(a.repetition.mean.toFixed(2)) } });
  if (repetition < 0.2) warnings.push({ key: 'repeatOff' });

  // delay: mean delay z-score of the ticket numbers
  let zSum = 0;
  for (const v of main) zSum += pool.delayZ[v - min] ?? 0;
  const meanZ = zSum / main.length;
  const delay = gauss(meanZ);
  reasons.push({ key: 'delayMean', params: { z: Number(meanZ.toFixed(2)) } });
  if (Math.abs(meanZ) > 1.5) warnings.push({ key: 'delayOff' });

  // structure: sum, odd count, span and AC against the p10-p90 bands
  const s = structureMetrics(main);
  const parts = [
    bandScore(s.sum, a.bands.sum.p10, a.bands.sum.p90),
    bandScore(s.odd, a.bands.odd.p10, a.bands.odd.p90),
    bandScore(s.span, a.bands.span.p10, a.bands.span.p90),
    bandScore(s.ac, a.bands.ac.p10, a.bands.ac.p90),
  ];
  const structure = (parts[0]! + parts[1]! + parts[2]! + parts[3]!) / 4;
  const inBand = parts.filter((p) => p === 1).length;
  reasons.push({ key: 'structureBands', params: { inBand, total: 4 } });
  if (parts[0]! < 1) warnings.push({ key: 'sumOff', params: { sum: s.sum } });
  if (parts[1]! < 1) warnings.push({ key: 'oddOff', params: { odd: s.odd } });

  const score =
    100 *
    (PILLAR_WEIGHTS.cycle * cycle +
      PILLAR_WEIGHTS.repetition * repetition +
      PILLAR_WEIGHTS.delay * delay +
      PILLAR_WEIGHTS.structure * structure);
  return { applicable: true, score, pillars: { cycle, repetition, delay, structure }, reasons, warnings };
}

/** Cooperative form of ranking many tickets: yields every 64 tickets so a host can service CANCEL. */
export function* rankTicketsSteps(
  a: AnalysisResult,
  tickets: readonly Ticket[],
  lastDraw: number[] | null,
  drawCount: number,
  min: number,
): Steps<RankResult[]> {
  const out: RankResult[] = [];
  for (let i = 0; i < tickets.length; i++) {
    if ((i & 63) === 63) yield;
    out.push(rankTicket(a, tickets[i]!, lastDraw, drawCount, min));
  }
  return out;
}
