/**
 * Shared Python-vs-TypeScript parity comparator.
 *
 * `parity.test.ts` (vitest) and `scripts/run-parity-ci.ts` (CI runner) both call this module,
 * so there is one comparison rule and one tolerance (read from the manifest).
 *
 * Golden values come from `scripts/export_web_data.py`. The manifest `parity-fixture.v1.json`
 * holds the tolerance, the SHA-256 of every per-game fixture and the chi-square / log-gamma grid.
 * Set `P4_PARITY_FIXTURES` to read another fixture directory (used to test drift detection).
 */
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { isDeepStrictEqual } from 'node:util';
import {
  analyze,
  backtest,
  buildDataset,
  chi2Sf,
  everWon,
  generate,
  lnGamma,
  monteCarlo,
  outcomeValues,
  rankTicket,
  SplitMix64,
  sampleK,
  tierOdds,
} from '../src/engine';
import { packDraws, type DrawRecord, type DrawRulesV1, type Ticket } from '../src/contracts';
import { ARCHETYPES, fixtureDataset, type Fixture } from './helpers';

export interface ParityManifest {
  schema: string;
  tolerance: number;
  games: { slug: string; file: string; draws: number; sha256: string }[];
  math: {
    chi2Sf: { df: number; x: number; sf: number }[];
    lgamma: { x: number; value: number }[];
  };
}

export interface ParityRow {
  /** Game fixture name (for example `us-powerball`) or `-` for game-independent pipelines. */
  game: string;
  pipeline: string;
  /** Label of the largest difference (or of the first failure). */
  label: string;
  maxDiff: number;
  ok: boolean;
  checks: number;
}

export const GAME_PIPELINES = [
  'splitmix',
  'analyze',
  'rank',
  'odds',
  'ever-won',
  'backtest',
  'generate',
  'monte-carlo',
  'slices.structure',
  'slices.weekday',
  'slices.window',
  'slices.cooccurrence',
  'slices.all-scope',
] as const;

const here = dirname(fileURLToPath(import.meta.url));

export function fixturesDir(): string {
  return process.env.P4_PARITY_FIXTURES ? resolve(process.env.P4_PARITY_FIXTURES) : join(here, 'fixtures');
}

export const MANIFEST_FILE = 'parity-fixture.v1.json';

/** Ever-won-only golden for the archetypes the four manifest fixtures cannot express. Not part of the manifest. */
export const ARCHETYPES_FILE = 'ever-won-archetypes.v1.json';
export const ARCHETYPES_SCHEMA = 'p4lottery.ever-won-archetypes.v1';
export const ARCHETYPE_PIPELINE = 'ever-won-archetypes';

interface EverWonGolden {
  eligible: number;
  skippedByEra: number;
  combined: Record<string, number>;
  hitsByTier: Record<string, [number, string, number][]>;
}

export interface ArchetypesFixture {
  schema: string;
  games: { slug: string; rules: DrawRulesV1; source: string; draws: DrawRecord[]; tickets: Ticket[]; golden: EverWonGolden[] }[];
}

export function loadManifest(dir = fixturesDir()): ParityManifest {
  return JSON.parse(readFileSync(join(dir, MANIFEST_FILE), 'utf-8')) as ParityManifest;
}

/** Fixture name from a manifest file name: `us-powerball.json` -> `us-powerball`. */
export function gameName(file: string): string {
  return file.replace(/\.json$/, '');
}

/** SHA-256 of the file bytes with CR removed (matches `file_sha256` in the exporter). */
export function fileSha256(path: string): string {
  const bytes = readFileSync(path);
  const kept = bytes.filter((b) => b !== 0x0d);
  return createHash('sha256').update(kept).digest('hex');
}

function loadGame(name: string, dir: string): Fixture {
  return JSON.parse(readFileSync(join(dir, `${name}.json`), 'utf-8')) as Fixture;
}

/** One pipeline accumulator: tracks the worst difference and the check count. */
class Pipe {
  maxDiff = 0;
  label = '';
  checks = 0;
  failed = false;

  constructor(
    readonly game: string,
    readonly pipeline: string,
    readonly tol: number,
  ) {}

  private record(label: string, diff: number) {
    this.checks++;
    if (!Number.isFinite(diff) || !(diff <= this.tol)) this.failed = true;
    if (this.checks === 1 || diff > this.maxDiff || Number.isNaN(diff)) {
      this.maxDiff = Number.isNaN(diff) ? Infinity : diff;
      this.label = label;
    }
  }

  /** Numeric check: absolute difference, relative once the expected magnitude exceeds 1. */
  num(label: string, actual: number, expected: number) {
    if (!Number.isFinite(actual) || !Number.isFinite(expected)) return this.record(label, Infinity);
    if (Object.is(actual, expected)) return this.record(label, 0);
    this.record(label, Math.abs(actual - expected) / Math.max(1, Math.abs(expected)));
  }

  /** Relative check, `|a - e| / |e|` (absolute when `e` is 0). Use it for values that can be tiny, such as tail p-values. */
  rel(label: string, actual: number, expected: number) {
    if (!Number.isFinite(actual) || !Number.isFinite(expected)) return this.record(label, Infinity);
    if (Object.is(actual, expected)) return this.record(label, 0);
    this.record(label, Math.abs(actual - expected) / (expected === 0 ? 1 : Math.abs(expected)));
  }

  /** Numeric array check; a length mismatch is a failure. */
  arr(label: string, actual: ArrayLike<number>, expected: ArrayLike<number>) {
    if (actual.length !== expected.length) return this.record(`${label}.length ${actual.length} != ${expected.length}`, Infinity);
    let worst = 0;
    let at = 0;
    for (let i = 0; i < expected.length; i++) {
      const a = actual[i]!;
      const e = expected[i]!;
      const d = !Number.isFinite(a) || !Number.isFinite(e)
        ? Infinity
        : Object.is(a, e)
          ? 0
          : Math.abs(a - e) / Math.max(1, Math.abs(e));
      if (!(d <= worst)) {
        worst = Number.isNaN(d) ? Infinity : d;
        at = i;
      }
    }
    this.record(expected.length ? `${label}[${at}]` : label, worst);
  }

  /** Exact check (integers, strings, nested structures). A mismatch has difference `Infinity`. */
  exact(label: string, actual: unknown, expected: unknown) {
    this.record(label, actual !== undefined && isDeepStrictEqual(actual, expected) ? 0 : Infinity);
  }

  row(): ParityRow {
    return { game: this.game, pipeline: this.pipeline, label: this.label, maxDiff: this.maxDiff, ok: !this.failed && this.checks > 0, checks: this.checks };
  }
}

/** Engine hits as the golden's `[contestId, date, outcome]` rows. */
function rowsOf(hits: Record<string, { contestId: number; date: string; outcome: number }[]>): Record<string, [number, string, number][]> {
  return Object.fromEntries(Object.entries(hits).map(([k, v]) => [k, v.map((h) => [h.contestId, h.date, h.outcome] as [number, string, number])]));
}

const BAND_KEYS = ['p10', 'p90', 'mean', 'sd'] as const;

/** Run every pipeline of one game fixture and return one row per pipeline. */
export async function runParity(name: string, dir = fixturesDir()): Promise<ParityRow[]> {
  const tol = loadManifest(dir).tolerance;
  const f = loadGame(name, dir);
  const ds = fixtureDataset(f);
  const g = f.golden;
  const rows: ParityRow[] = [];
  const pipe = (pipeline: string) => new Pipe(name, pipeline, tol);

  {
    const p = pipe('splitmix');
    const r = new SplitMix64(g.splitmix.seed);
    p.exact('hex', g.splitmix.hex.map(() => r.nextBig().toString(16).padStart(16, '0')), g.splitmix.hex);
    const r2 = new SplitMix64(g.splitmix.seed);
    p.arr('floats', g.splitmix.floats.map(() => r2.float()), g.splitmix.floats);
    const mn = f.rules.mainPool.min;
    const items = Array.from({ length: 20 }, (_, i) => mn + i);
    p.exact('sampleK', sampleK(new SplitMix64(7), items, 5), g.splitmix.sample);
    rows.push(p.row());
  }

  const a = analyze(ds, { eraScope: 'active', outcome: 0 });
  {
    const p = pipe('analyze');
    const ga = g.analyze;
    p.exact('observations', a.observations, ga.observations);
    p.exact('pools.length', a.pools.length, ga.pools.length);
    a.pools.forEach((pl, i) => {
      const gp = ga.pools[i];
      if (!gp) return;
      p.exact(`pools[${i}].size`, pl.size, gp.size);
      p.exact(`pools[${i}].freq`, pl.freq, gp.freq);
      p.num(`pools[${i}].chi2`, pl.chi2, gp.chi2);
      p.num(`pools[${i}].pValue`, pl.pValue, gp.pValue);
      p.arr(`pools[${i}].delayZ`, pl.delayZ, gp.delayZ);
    });
    for (const k of ['sum', 'odd', 'span', 'ac', 'consecutive', 'repeats'] as const)
      for (const s of BAND_KEYS) p.num(`bands.${k}.${s}`, a.bands[k][s], ga.bands[k][s]);
    p.exact('cycle.completed', a.cycle.completed, ga.cycle.completed);
    p.exact('cycle.current.length', a.cycle.current.length, ga.cycle.currentLength);
    p.exact('cycle.current.seen', a.cycle.current.seen, ga.cycle.currentSeen);
    p.exact('cycle.current.remaining', a.cycle.current.remaining, ga.cycle.remaining);
    p.arr('cycle.bucketFreshShare', a.cycle.bucketFreshShare, ga.cycle.bucketFreshShare);
    p.exact('eraCounts', a.eraCounts.map((e) => e.draws), ga.eraCounts);
    p.exact('weekdayCounts', a.weekdayCounts, ga.weekdayCounts);
    rows.push(p.row());
  }

  {
    const p = pipe('rank');
    const ac = analyze(ds, { cooccurrence: false });
    const last = Array.from(outcomeValues(ds, ds.n - 1, 0, 0));
    const r = rankTicket(ac, { pools: [g.rank.ticket] }, last, f.rules.mainPool.drawCount, f.rules.mainPool.min);
    p.exact('applicable', r.applicable, true);
    p.num('score', r.score ?? NaN, g.rank.score);
    for (const k of ['cycle', 'repetition', 'delay', 'structure'] as const) p.num(`pillars.${k}`, r.pillars?.[k] ?? NaN, g.rank.pillars[k]);
    rows.push(p.row());
  }

  {
    const p = pipe('odds');
    for (const [picks, golden] of Object.entries(g.odds) as [string, { key: string; ways: string; total: string }[]][]) {
      const map = new Map(tierOdds(f.rules, Number(picks)).map((x) => [x.key, x]));
      p.exact(`picks=${picks}.tiers`, map.size, golden.length);
      for (const row of golden) {
        const x = map.get(row.key);
        p.exact(`picks=${picks}.${row.key}`, x ? [x.ways, x.total] : null, [row.ways, row.total]);
      }
    }
    rows.push(p.row());
  }

  {
    const p = pipe('ever-won');
    [g.ticketPools, g.seqPools].forEach((pools: number[][], i: number) => {
      const r = everWon(ds, { ticket: { pools } });
      p.exact(`ticket[${i}].combined`, r.combined, g.everWon[i].combined);
      p.exact(`ticket[${i}].eligibleDraws`, r.eligibleDraws, g.everWon[i].eligible);
      p.exact(`ticket[${i}].skippedByEra`, r.skippedByEra, g.everWon[i].skippedByEra);
      p.exact(`ticket[${i}].hitsByTier`, rowsOf(r.hitsByTier), g.everWon[i].hitsByTier);
    });
    rows.push(p.row());
  }

  {
    const p = pipe('backtest');
    for (const gb of g.backtest) {
      const r = await backtest(ds, { strategy: gb.strategy, eraScope: 'all' });
      p.exact(`${gb.strategy}.tested`, r.tested, gb.tested);
      p.exact(`${gb.strategy}.hitHistogram`, r.hitHistogram, gb.hitHistogram);
      p.num(`${gb.strategy}.meanHits`, r.meanHits, gb.meanHits);
    }
    rows.push(p.row());
  }

  {
    const p = pipe('generate');
    const gg = g.generate;
    const r = await generate(ds, {
      pickCount: f.rules.mainPool.minPick,
      fixed: gg.fixed,
      excluded: gg.excluded,
      count: gg.count,
      seed: gg.seed,
    });
    p.exact('tickets', r.tickets.map((t) => t.pools), gg.tickets);
    p.exact('fixed kept', r.tickets.every((t) => t.pools[0]!.includes(gg.fixed[0])), true);
    p.exact('excluded absent', r.tickets.every((t) => !t.pools[0]!.includes(gg.excluded[0])), true);
    rows.push(p.row());
  }

  {
    const p = pipe('monte-carlo');
    const r = await monteCarlo(ds, { trials: g.monteCarlo.trials, seed: 99, ticket: { pools: g.ticketPools } });
    p.exact('histogram', r.histogram, g.monteCarlo.histogram);
    p.num('meanHits', r.meanHits, g.monteCarlo.meanHits);
    rows.push(p.row());
  }

  const s = g.slices;

  {
    const p = pipe('slices.structure');
    p.exact('hist.keys', Object.keys(a.hist).sort(), Object.keys(s.hist).sort());
    for (const k of ['digit', 'root'] as const) for (const b of [...BAND_KEYS, 'min', 'max'] as const) p.num(`bands.${k}.${b}`, a.bands[k][b], s.bands[k][b]);
    for (const k of Object.keys(s.hist) as (keyof typeof a.hist)[]) {
      const ah = a.hist[k];
      if (!ah) continue;
      p.exact(`hist.${k}.range`, [ah.lo, ah.hi], [s.hist[k].lo, s.hist[k].hi]);
      p.exact(`hist.${k}.bins`, ah.bins, s.hist[k].bins);
    }
    rows.push(p.row());
  }

  {
    const p = pipe('slices.weekday');
    p.exact('days', a.weekdayFreq.length, s.weekdayFreq.length);
    s.weekdayFreq.forEach((row: number[], w: number) => p.exact(`weekdayFreq[${w}]`, a.weekdayFreq[w], row));
    rows.push(p.row());
  }

  {
    const p = pipe('slices.window');
    for (const w of s.windows as { window: number | 'all'; freq: number[] }[]) {
      const r = analyze(ds, { eraScope: 'active', outcome: 0, window: w.window, cooccurrence: false });
      p.exact(`window=${w.window}.freq`, r.windowFreq, w.freq);
      p.exact(`window=${w.window}.picks`, r.windowFreq.reduce((x, y) => x + y, 0), w.freq.reduce((x: number, y: number) => x + y, 0));
    }
    rows.push(p.row());
  }

  {
    const p = pipe('slices.cooccurrence');
    const c = a.cooccurrence;
    p.exact('depth', c.depth, s.cooccurrence.depth);
    p.exact('pairs', c.pairs, s.cooccurrence.pairs);
    p.exact('triples', c.triples, s.cooccurrence.triples);
    p.exact('quads', c.quads, s.cooccurrence.quads);
    if (c.depth === 2) {
      p.exact('dense.triples empty', c.triples.length, 0);
      p.exact('dense.quads empty', c.quads.length, 0);
    }
    rows.push(p.row());
  }

  {
    const p = pipe('slices.all-scope');
    const r = analyze(ds, { eraScope: 'all', outcome: 0, cooccurrence: false });
    p.exact('observations', r.observations, s.allScope.observations);
    p.exact('pools.length', r.pools.length, s.allScope.pools.length);
    r.pools.forEach((pl, i) => {
      const gp = s.allScope.pools[i];
      if (!gp) return;
      p.exact(`pools[${i}].size`, pl.size, gp.size);
      p.exact(`pools[${i}].freq`, pl.freq, gp.freq);
      p.num(`pools[${i}].chi2`, pl.chi2, gp.chi2);
      p.num(`pools[${i}].pValue`, pl.pValue, gp.pValue);
      p.arr(`pools[${i}].delayZ`, pl.delayZ, gp.delayZ);
    });
    rows.push(p.row());
  }

  return rows;
}

/** Ever-won pipeline over every game of the archetype fixture: one row per game. */
export function runArchetypesParity(dir = fixturesDir()): ParityRow[] {
  const tol = loadManifest(dir).tolerance;
  const fx = JSON.parse(readFileSync(join(dir, ARCHETYPES_FILE), 'utf-8')) as ArchetypesFixture;
  const head = new Pipe('-', `${ARCHETYPE_PIPELINE}.schema`, 0);
  head.exact('schema', fx.schema, ARCHETYPES_SCHEMA);
  head.exact('games not empty', fx.games.length > 0, true);
  const rows = [head.row()];
  for (const game of fx.games) {
    const p = new Pipe(game.slug.replace('/', '-'), ARCHETYPE_PIPELINE, tol);
    const ds = buildDataset(game.rules, packDraws(game.rules, game.draws));
    p.exact('tickets === golden', game.tickets.length, game.golden.length);
    game.tickets.forEach((ticket, i) => {
      const r = everWon(ds, { ticket });
      const gold = game.golden[i]!;
      p.exact(`ticket[${i}].combined`, r.combined, gold.combined);
      p.exact(`ticket[${i}].eligibleDraws`, r.eligibleDraws, gold.eligible);
      p.exact(`ticket[${i}].skippedByEra`, r.skippedByEra, gold.skippedByEra);
      p.exact(`ticket[${i}].hitsByTier`, rowsOf(r.hitsByTier), gold.hitsByTier);
      // the chance baseline sums to one scored outcome per eligible draw outcome
      p.num(`ticket[${i}].expected.total`, Object.values(r.expected).reduce((x, y) => x + y, 0), gold.eligible * game.rules.drawsPerEvent);
    });
    rows.push(p.row());
  }
  return rows;
}

/** Chi-square tail and log-gamma grid against scipy / `math.lgamma`. */
export function runMathParity(m: ParityManifest = loadManifest()): ParityRow[] {
  const sf = new Pipe('-', 'math.chi2Sf', m.tolerance);
  for (const r of m.math.chi2Sf) sf.rel(`df=${r.df} x=${r.x}`, chi2Sf(r.x, r.df), r.sf);
  const lg = new Pipe('-', 'math.lgamma', m.tolerance);
  for (const r of m.math.lgamma) lg.num(`x=${r.x}`, lnGamma(r.x), r.value);
  return [sf.row(), lg.row()];
}

/** Manifest integrity: one row per fixture file (hash and draw count). */
export function verifyManifest(dir = fixturesDir()): ParityRow[] {
  const m = loadManifest(dir);
  const rows: ParityRow[] = [];
  const head = new Pipe('-', 'manifest', 0);
  head.exact('schema', m.schema, 'p4lottery.parity-fixture.v1');
  head.exact('tolerance <= 1e-9', typeof m.tolerance === 'number' && Number.isFinite(m.tolerance) && m.tolerance <= 1e-9 && m.tolerance > 0, true);
  head.exact('games', m.games.map((g) => gameName(g.file)).sort(), [...ARCHETYPES].sort());
  head.exact('games not empty', m.games.length > 0, true);
  rows.push(head.row());
  for (const g of m.games) {
    const name = gameName(g.file);
    const p = new Pipe(name, 'manifest.sha256', 0);
    try {
      p.exact(`${g.file} sha256`, fileSha256(join(dir, g.file)), g.sha256);
      const fx = loadGame(name, dir);
      p.exact(`${g.file} slug`, fx.rules.slug, g.slug);
      p.exact(`${g.file} draws`, fx.draws.length, g.draws);
      rows.push(p.row());
    } catch (err) {
      const label = err instanceof Error ? err.message : String(err);
      rows.push({ game: name, pipeline: 'manifest.sha256', label: `${g.file}: ${label}`, maxDiff: Infinity, ok: false, checks: 0 });
    }
  }
  return rows;
}

/** Every pipeline of every manifest game plus manifest integrity and the math grid. */
export async function runParityAll(dir = fixturesDir()): Promise<ParityRow[]> {
  const m = loadManifest(dir);
  const rows = [...verifyManifest(dir), ...runMathParity(m)];
  for (const g of m.games) {
    const name = gameName(g.file);
    try {
      rows.push(...(await runParity(name, dir)));
    } catch (err) {
      const label = err instanceof Error ? err.message : String(err);
      rows.push({ game: name, pipeline: '<error>', label, maxDiff: Infinity, ok: false, checks: 0 });
    }
  }
  try {
    rows.push(...runArchetypesParity(dir));
  } catch (err) {
    const label = err instanceof Error ? err.message : String(err);
    rows.push({ game: '-', pipeline: ARCHETYPE_PIPELINE, label, maxDiff: Infinity, ok: false, checks: 0 });
  }
  return rows;
}
