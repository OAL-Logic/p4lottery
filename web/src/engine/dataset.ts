import { maxAcrossEras } from '../contracts';
import type { CompactDraws, DrawRulesV1, EraScope, MatrixEra } from '../contracts';
import { poolDrawCounts } from '../contracts';

/** Engine-side view over a compact snapshot. Values are real numbers (not offsets). */
export interface Dataset {
  rules: DrawRulesV1;
  n: number;
  contestIds: Int32Array;
  days: Int32Array;
  values: Int32Array;
  attrs: Int32Array;
  counts: number[];
  perOutcome: number;
  perDraw: number;
  poolStart: number[];
  eras: MatrixEra[];
  eraDays: number[];
  eraIdx: Int16Array;
  activeEra: number;
}

export interface Obs {
  i: number;
  o: number;
}

export function buildDataset(rules: DrawRulesV1, c: CompactDraws): Dataset {
  const counts = poolDrawCounts(rules);
  const perOutcome = counts.reduce((a, b) => a + b, 0);
  const poolStart: number[] = [];
  let acc = 0;
  for (const cnt of counts) {
    poolStart.push(acc);
    acc += cnt;
  }
  const eras: MatrixEra[] = rules.matrixEras.length
    ? [...rules.matrixEras].sort((a, b) => a.effectiveFrom.localeCompare(b.effectiveFrom))
    : [
        {
          id: 'era-0',
          effectiveFrom: '0000-01-01',
          mainMax: rules.mainPool.max,
          bonusMax: rules.bonusPools[0]?.max,
        },
      ];
  const eraDays = eras.map((e) => (e.effectiveFrom.startsWith('0000') ? -1e9 : Math.round(Date.parse(e.effectiveFrom) / 86400000)));
  const eraIdx = new Int16Array(c.n);
  for (let i = 0; i < c.n; i++) {
    let e = 0;
    for (let j = 0; j < eras.length; j++) if (c.days[i]! >= eraDays[j]!) e = j;
    eraIdx[i] = e;
  }
  return {
    rules,
    n: c.n,
    contestIds: c.contestIds,
    days: c.days,
    values: c.values,
    attrs: c.attrs,
    counts,
    perOutcome,
    perDraw: perOutcome * rules.drawsPerEvent,
    poolStart,
    eras,
    eraDays,
    eraIdx,
    activeEra: eras.length - 1,
  };
}

/** Numbers of pool `p` for outcome `o` of draw `i`. */
export function outcomeValues(ds: Dataset, i: number, o: number, p: number): Int32Array {
  const s = i * ds.perDraw + o * ds.perOutcome + ds.poolStart[p]!;
  return ds.values.subarray(s, s + ds.counts[p]!);
}

export function poolDef(rules: DrawRulesV1, p: number) {
  return p === 0 ? rules.mainPool : rules.bonusPools[p - 1]!;
}

/** Maximum value of pool `p` under era `e`. */
export function poolMaxAt(ds: Dataset, e: number, p: number): number {
  const era = ds.eras[e]!;
  if (p === 0) return era.mainMax;
  if (p === 1) return era.bonusMax ?? ds.rules.bonusPools[0]!.max;
  return ds.rules.bonusPools[p - 1]!.max;
}

/** Pool size under the active (latest) era. */
export function activePoolSize(ds: Dataset, p: number): number {
  return poolMaxAt(ds, ds.activeEra, p) - poolDef(ds.rules, p).min + 1;
}

/** Pool size covering every era; use to size per-number arrays when scanning all eras. */
export function poolCapacity(ds: Dataset, p: number): number {
  return maxAcrossEras(ds.rules, p) - poolDef(ds.rules, p).min + 1;
}

export type OutcomeSel = number | 'combined';

/** Ordered observation list honoring era scope and the Draw 1 / Draw 2 / Combined selector. */
export function observations(ds: Dataset, eraScope: EraScope = 'active', outcome: OutcomeSel = 0): Obs[] {
  const res: Obs[] = [];
  for (let i = 0; i < ds.n; i++) {
    if (eraScope === 'active' && ds.eraIdx[i] !== ds.activeEra) continue;
    if (outcome === 'combined') for (let o = 0; o < ds.rules.drawsPerEvent; o++) res.push({ i, o });
    else if (outcome < ds.rules.drawsPerEvent) res.push({ i, o: outcome });
  }
  return res;
}

export function weekdayOf(days: number): number {
  return (((days + 4) % 7) + 7) % 7; // 0 = Sunday
}
