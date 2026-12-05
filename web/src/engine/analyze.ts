import type { EraScope } from '../contracts';
import { chi2Sf, mean, percentile, sortedCopy, stdev } from './math';
import {
  activePoolSize,
  poolCapacity,
  poolMaxAt,
  observations,
  outcomeValues,
  poolDef,
  weekdayOf,
  type Dataset,
  type Obs,
  type OutcomeSel,
} from './dataset';

export interface AnalyzeParams {
  eraScope?: EraScope;
  outcome?: OutcomeSel;
  /** Rolling window over the latest observations (default all). */
  window?: number | 'all';
  /** Skip the co-occurrence tables (cheap mode). */
  cooccurrence?: boolean;
}

export interface PoolAnalysis {
  id: string;
  size: number;
  min: number;
  drawCount: number;
  freq: number[];
  expected: number;
  chi2: number;
  df: number;
  pValue: number;
  delay: number[];
  delayZ: number[];
}

export interface Band {
  p10: number;
  p90: number;
  min: number;
  max: number;
  mean: number;
  sd: number;
}

export interface Hist {
  lo: number;
  hi: number;
  bins: number[];
}

export interface CycleInfo {
  completed: number;
  bucketFreshShare: number[];
  current: { length: number; seen: number; remaining: number[] };
}

export interface AnalysisResult {
  slug: string;
  datasetRevision?: string;
  eraScope: EraScope;
  outcome: OutcomeSel;
  observations: number;
  lastContestId: number | null;
  lastDate: string | null;
  pools: PoolAnalysis[];
  bands: Record<'sum' | 'odd' | 'span' | 'ac' | 'consecutive' | 'repeats' | 'digit' | 'root', Band>;
  hist: Record<'sum' | 'odd' | 'span' | 'ac' | 'consecutive' | 'repeats' | 'digit' | 'root', Hist>;
  repetition: { mean: number; sd: number };
  cycle: CycleInfo;
  eraCounts: { id: string; draws: number }[];
  weekdayCounts: number[];
  weekdayFreq: number[][];
  windowFreq: number[];
  cooccurrence: { depth: number; pairs: CoItem[]; triples: CoItem[]; quads: CoItem[]; pairMatrix: number[] };
  /** Raw per-observation series: removed by `trimAnalysis()` before `postMessage`. */
  series?: { sums: number[] };
}

export interface CoItem {
  numbers: number[];
  count: number;
}

/**
 * Index of the pair `(a, b)` with `0 <= a < b < size` in a packed upper triangle (row-major).
 * `a` and `b` are 0-based pool offsets (`value - pool.min`). The triangle holds `size * (size - 1) / 2` cells.
 */
export function pairIndex(a: number, b: number, size: number): number {
  return a * size - (a * (a + 1)) / 2 + (b - a - 1);
}

export function acValue(sortedVals: ArrayLike<number>): number {
  const diffs = new Set<number>();
  for (let i = 0; i < sortedVals.length; i++)
    for (let j = i + 1; j < sortedVals.length; j++) diffs.add(sortedVals[j]! - sortedVals[i]!);
  return diffs.size - (sortedVals.length - 1);
}

export function digitSumOf(n: number): number {
  let s = 0;
  for (let x = Math.abs(n); x > 0; x = Math.floor(x / 10)) s += x % 10;
  return s;
}

/** Digital root of a ticket sum (Asia-style "digit-root sum"): `0` for `0`, else `1 + (n - 1) % 9`. */
export function digitRoot(n: number): number {
  const k = Math.trunc(n);
  return k === 0 ? 0 : 1 + ((((k - 1) % 9) + 9) % 9);
}

export function structureMetrics(sortedVals: ArrayLike<number>) {
  let sum = 0;
  let odd = 0;
  let consecutive = 0;
  let digit = 0;
  for (let i = 0; i < sortedVals.length; i++) {
    digit += digitSumOf(sortedVals[i]!);
    sum += sortedVals[i]!;
    if (sortedVals[i]! % 2 !== 0) odd++;
    if (i > 0 && sortedVals[i]! - sortedVals[i - 1]! === 1) consecutive++;
  }
  const span = sortedVals.length ? sortedVals[sortedVals.length - 1]! - sortedVals[0]! : 0;
  return { sum, odd, span, ac: acValue(sortedVals), consecutive, digit, root: digitRoot(sum) };
}

function band(vals: number[]): Band {
  const s = sortedCopy(vals);
  return {
    p10: percentile(s, 10),
    p90: percentile(s, 90),
    min: s.length ? s[0]! : 0,
    max: s.length ? s[s.length - 1]! : 0,
    mean: mean(s),
    sd: stdev(s),
  };
}

function hist(vals: number[], lo: number, hi: number, nb: number): Hist {
  const bins = new Array<number>(nb).fill(0);
  const w = (hi - lo + 1) / nb;
  for (const v of vals) bins[Math.min(nb - 1, Math.max(0, Math.floor((v - lo) / w)))]!++;
  return { lo, hi, bins };
}

function intHist(vals: number[], lo: number, hi: number): Hist {
  const bins = new Array<number>(hi - lo + 1).fill(0);
  for (const v of vals) if (v >= lo && v <= hi) bins[v - lo]!++;
  return { lo, hi, bins };
}

/** Delay Z-score: geometric gap model with p = drawCount / size. */
export function delayZ(delay: number, drawCount: number, size: number): number {
  const p = drawCount / size;
  if (p >= 1) return 0;
  const mu = (1 - p) / p;
  const sd = Math.sqrt(1 - p) / p;
  return (delay - mu) / sd;
}

export function analyze(ds: Dataset, params: AnalyzeParams = {}): AnalysisResult {
  const eraScope = params.eraScope ?? 'active';
  const outcome = params.outcome ?? 0;
  const rules = ds.rules;
  const obs = observations(ds, eraScope, outcome);
  const nObs = obs.length;
  const nPools = 1 + rules.bonusPools.length;

  const pools: PoolAnalysis[] = [];
  for (let p = 0; p < nPools; p++) {
    const def = poolDef(rules, p);
    const activeSize = activePoolSize(ds, p);
    // scanning every era: size arrays to the largest era so no historical value is silently dropped
    const size = eraScope === 'all' ? Math.max(activeSize, poolCapacity(ds, p)) : activeSize;
    const freq = new Array<number>(size).fill(0);
    const last = new Array<number>(size).fill(-1);
    obs.forEach((ob, idx) => {
      const vals = outcomeValues(ds, ob.i, ob.o, p);
      for (let j = 0; j < vals.length; j++) {
        const off = vals[j]! - def.min;
        if (off >= 0 && off < size) {
          freq[off]!++;
          last[off] = idx;
        }
      }
    });
    // expected count per number: each draw contributes drawCount/size_of_its_own_era to numbers inside that era's range
    const expArr = new Array<number>(size).fill(0);
    for (const ob of obs) {
      const e = ds.eraIdx[ob.i]!;
      const eSize = eraScope === 'all' ? poolMaxAt(ds, e, p) - def.min + 1 : size;
      for (let k = 0; k < Math.min(eSize, size); k++) expArr[k]! += def.drawCount / eSize;
    }
    const expected = (nObs * def.drawCount) / size;
    let chi2 = 0;
    for (let k = 0; k < size; k++) if (expArr[k]! > 0) chi2 += (freq[k]! - expArr[k]!) ** 2 / expArr[k]!;
    const df = size - 1;
    const delay = last.map((l) => (l < 0 ? nObs : nObs - 1 - l));
    pools.push({
      id: p === 0 ? 'main' : rules.bonusPools[p - 1]!.id,
      size,
      min: def.min,
      drawCount: def.drawCount,
      freq,
      expected,
      chi2,
      df,
      pValue: nObs > 0 ? chi2Sf(chi2, df) : 1,
      delay,
      delayZ: delay.map((d) => delayZ(d, def.drawCount, activeSize)),
    });
  }

  // structure metrics over main pool
  const m = { sum: [] as number[], odd: [] as number[], span: [] as number[], ac: [] as number[], consecutive: [] as number[], repeats: [] as number[], digit: [] as number[], root: [] as number[] };
  let prev: Set<number> | null = null;
  for (const ob of obs) {
    const vals = Array.from(outcomeValues(ds, ob.i, ob.o, 0)).sort((a, b) => a - b);
    const s = structureMetrics(vals);
    m.sum.push(s.sum);
    m.odd.push(s.odd);
    m.span.push(s.span);
    m.ac.push(s.ac);
    m.consecutive.push(s.consecutive);
    m.digit.push(s.digit);
    m.root.push(s.root);
    if (prev) {
      let r = 0;
      for (const v of vals) if (prev.has(v)) r++;
      m.repeats.push(r);
    }
    prev = new Set(vals);
  }
  const mainDef = rules.mainPool;
  const dMain = mainDef.drawCount;
  const sizeMain = pools[0]!.size;
  const sumLo = mainDef.min * dMain;
  const sumHi = (mainDef.min + sizeMain - 1) * dMain;
  const bands = {
    sum: band(m.sum),
    odd: band(m.odd),
    span: band(m.span),
    ac: band(m.ac),
    consecutive: band(m.consecutive),
    repeats: band(m.repeats),
    digit: band(m.digit),
    root: band(m.root),
  };
  const hists = {
    sum: hist(m.sum, sumLo, sumHi, 24),
    odd: intHist(m.odd, 0, dMain),
    span: hist(m.span, 0, sizeMain - 1, 20),
    ac: intHist(m.ac, 0, Math.max(0, (dMain * (dMain - 1)) / 2 - (dMain - 1))),
    consecutive: intHist(m.consecutive, 0, Math.max(0, dMain - 1)),
    repeats: intHist(m.repeats, 0, dMain),
    digit: hist(m.digit, 0, dMain * 9 * String(mainDef.max).length - 1, 20),
    root: intHist(m.root, 0, 9),
  };

  // cycles (main pool)
  const cycle = cycles(ds, obs, sizeMain);

  // era and weekday counts
  const eraCounts = ds.eras.map((e, idx) => {
    let draws = 0;
    for (let i = 0; i < ds.n; i++) if (ds.eraIdx[i] === idx) draws++;
    return { id: e.id, draws };
  });
  const weekdayCounts = new Array<number>(7).fill(0);
  const weekdayFreq = Array.from({ length: 7 }, () => new Array<number>(sizeMain).fill(0));
  for (const ob of obs) {
    const w = weekdayOf(ds.days[ob.i]!);
    weekdayCounts[w]!++;
    const vals = outcomeValues(ds, ob.i, ob.o, 0);
    for (let j = 0; j < vals.length; j++) {
      const off = vals[j]! - mainDef.min;
      if (off >= 0 && off < sizeMain) weekdayFreq[w]![off]!++;
    }
  }

  // rolling window frequency
  const wsize = params.window === undefined || params.window === 'all' ? nObs : Math.min(params.window, nObs);
  const windowFreq = new Array<number>(sizeMain).fill(0);
  for (let idx = nObs - wsize; idx < nObs; idx++) {
    const ob = obs[idx]!;
    const vals = outcomeValues(ds, ob.i, ob.o, 0);
    for (let j = 0; j < vals.length; j++) {
      const off = vals[j]! - mainDef.min;
      if (off >= 0 && off < sizeMain) windowFreq[off]!++;
    }
  }

  const lastObs = obs[nObs - 1];
  return {
    slug: rules.slug,
    eraScope,
    outcome,
    observations: nObs,
    lastContestId: lastObs ? ds.contestIds[lastObs.i]! : null,
    lastDate: lastObs ? new Date(ds.days[lastObs.i]! * 86400000).toISOString().slice(0, 10) : null,
    pools,
    bands,
    hist: hists,
    repetition: { mean: bands.repeats.mean, sd: bands.repeats.sd },
    cycle,
    eraCounts,
    weekdayCounts,
    weekdayFreq,
    windowFreq,
    cooccurrence: params.cooccurrence === false ? { depth: 0, pairs: [], triples: [], quads: [], pairMatrix: [] } : cooccurrence(ds, obs, sizeMain),
    series: { sums: m.sum },
  };
}

function cycles(ds: Dataset, obs: Obs[], size: number): CycleInfo {
  const min = ds.rules.mainPool.min;
  let seen = new Uint8Array(size);
  let seenCount = 0;
  let freshInDraw: number[] = [];
  let completed = 0;
  const bucketSum = [0, 0, 0, 0, 0];
  for (const ob of obs) {
    const vals = outcomeValues(ds, ob.i, ob.o, 0);
    let fresh = 0;
    for (let j = 0; j < vals.length; j++) {
      const off = vals[j]! - min;
      if (off >= 0 && off < size && !seen[off]) {
        seen[off] = 1;
        seenCount++;
        fresh++;
      }
    }
    freshInDraw.push(fresh);
    if (seenCount === size) {
      const L = freshInDraw.length;
      freshInDraw.forEach((f, pos) => {
        bucketSum[Math.min(4, Math.floor((pos * 5) / L))]! += f / size;
      });
      completed++;
      seen = new Uint8Array(size);
      seenCount = 0;
      freshInDraw = [];
    }
  }
  const remaining: number[] = [];
  for (let off = 0; off < size; off++) if (!seen[off]) remaining.push(off + min);
  return {
    completed,
    bucketFreshShare: bucketSum.map((b) => (completed ? b / completed : 0)),
    current: { length: freshInDraw.length, seen: seenCount, remaining },
  };
}

function cooccurrence(ds: Dataset, obs: Obs[], size: number) {
  const d = ds.rules.mainPool.drawCount;
  const dense = d / size > 0.3 || d >= 15;
  const depth = dense ? 2 : d <= 8 ? 4 : 3;
  const min = ds.rules.mainPool.min;
  const maps: Map<number, number>[] = [new Map(), new Map(), new Map()];
  const bump = (m: Map<number, number>, key: number) => m.set(key, (m.get(key) ?? 0) + 1);
  for (const ob of obs) {
    const v = Array.from(outcomeValues(ds, ob.i, ob.o, 0))
      .map((x) => x - min)
      .filter((x) => x >= 0 && x < size)
      .sort((a, b) => a - b);
    for (let a = 0; a < v.length; a++)
      for (let b = a + 1; b < v.length; b++) {
        bump(maps[0]!, v[a]! * size + v[b]!);
        if (depth >= 3)
          for (let c = b + 1; c < v.length; c++) {
            bump(maps[1]!, (v[a]! * size + v[b]!) * size + v[c]!);
            if (depth >= 4) for (let e = c + 1; e < v.length; e++) bump(maps[2]!, ((v[a]! * size + v[b]!) * size + v[c]!) * size + v[e]!);
          }
      }
  }
  const top = (m: Map<number, number>, width: number): CoItem[] =>
    [...m.entries()]
      .sort((x, y) => y[1] - x[1] || x[0] - y[0])
      .slice(0, 20)
      .map(([key, count]) => {
        const nums: number[] = [];
        let k = key;
        for (let i = 0; i < width; i++) {
          nums.unshift((k % size) + min);
          k = Math.floor(k / size);
        }
        return { numbers: nums, count };
      });
  const pairMatrix = new Array<number>((size * (size - 1)) / 2).fill(0);
  for (const [key, count] of maps[0]!) {
    const a = Math.floor(key / size);
    const b = key % size;
    if (a < b) pairMatrix[pairIndex(a, b, size)] = count;
  }
  return { depth, pairs: top(maps[0]!, 2), triples: depth >= 3 ? top(maps[1]!, 3) : [], quads: depth >= 4 ? top(maps[2]!, 4) : [], pairMatrix };
}

/** Strip raw per-observation series before the result crosses `postMessage` or is stored. */
export function trimAnalysis(a: AnalysisResult): AnalysisResult {
  const { series: _series, ...rest } = a;
  void _series;
  return rest;
}
