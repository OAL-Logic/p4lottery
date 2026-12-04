// Keep this file import-free and use only erasable TypeScript syntax: Node loads it directly (sync-draws.mjs).
/**
 * Single typed contract shared by UI, worker, storage and tests.
 * Every game is described by `DrawRulesV1`. Pool values use their real number
 * (`value`), while all bitset work uses the 0-based offset `value - pool.min`.
 */

export const LAUNCH_LOCALES = ['en-US', 'pt-BR', 'es', 'fr', 'de'] as const;
export type LaunchLocale = (typeof LAUNCH_LOCALES)[number];
export const DEFAULT_LOCALE: LaunchLocale = 'en-US';

/** Canonical internal slugs (`<cc>/<game>`) of the 10 launch adapters. */
export const LAUNCH_SLUGS = [
  'br/mega-sena',
  'br/lotofacil',
  'br/quina',
  'br/lotomania',
  'br/dupla-sena',
  'br/dia-de-sorte',
  'br/mais-milionaria',
  'us/powerball',
  'us/mega-millions',
  'eu/euro-millions',
] as const;
export type GameSlug = (typeof LAUNCH_SLUGS)[number];

/** Tool views routed through `?view=<tool>`. */
export const TOOL_VIEWS = ['dashboard', 'xray', 'wheels', 'ever-won', 'odds', 'vault', 'settings'] as const;
export type ToolView = (typeof TOOL_VIEWS)[number];

export interface PoolRules {
  min: number;
  max: number;
  drawCount: number;
  minPick: number;
  maxPick: number;
  zeroPad?: number;
}

export interface BonusPoolRules extends PoolRules {
  id: string;
  labelKey: string;
}

export interface CategoricalPoolRules {
  id: string;
  labelKey: string;
  values: { code: number; i18nKey: string }[];
}

export interface MatrixEra {
  id: string;
  /** ISO date (YYYY-MM-DD) from which this era applies. */
  effectiveFrom: string;
  mainMax: number;
  bonusMax?: number;
}

export interface DrawRulesV1 {
  slug: string;
  jurisdiction: string;
  displayName: string;
  mainPool: PoolRules;
  bonusPools: BonusPoolRules[];
  drawsPerEvent: number;
  categoricalPools: CategoricalPoolRules[];
  costMultiplier: 'binomial';
  currency: string;
  ticketCost: number;
  matrixEras: MatrixEra[];
  boardCols: number;
  density?: 'high' | 'sparse';
  supportsZeroMatchPrize?: boolean;
  drawDays?: string[];
}

export type Attributes = Record<string, string | number>;

/** One outcome (or one ticket): `pools[0]` is the main pool, `pools[1..]` the bonus pools. */
export interface DrawOutcome {
  pools: number[][];
  attributes?: Attributes;
}

export interface DrawRecord {
  contestId: number;
  /** ISO date YYYY-MM-DD. */
  date: string;
  draws: DrawOutcome[];
}

export interface DrawSnapshotV1 {
  slug: string;
  source: 'official' | 'import' | 'synthetic';
  generatedAt?: string;
  draws: DrawRecord[];
}

export interface Ticket {
  pools: number[][];
  attributes?: Attributes;
}

export type EraScope = 'active' | 'all';

export interface CoveringDesignV1 {
  schema: 'p4lottery.covering-design';
  version: 1;
  v: number;
  k: number;
  t: number;
  m: number;
  /** 0-based indices into the sorted primary-pool selection. */
  blocks: number[][];
  source: 'generated-verified' | 'mit-records';
  verified: true;
  /** Best published size from MIT `covering-design-records`, when known. */
  recordSize?: number;
}

export type SecondaryAttach = 'fixed' | 'round-robin' | 'cartesian';

export interface UrlPackPayloadV1 {
  v: 1;
  slug: string;
  tickets: Ticket[];
  /** Short non-PII alias label. */
  label?: string;
}

export type VaultPresetKind = 'ticket' | 'filter' | 'wheel' | 'paper-trade' | 'syndicate';

export interface VaultPreset {
  id: string;
  kind: VaultPresetKind;
  gameSlug: string;
  name: string;
  updatedAt: number;
  data: Record<string, unknown>;
}

export interface VaultSettings {
  locale?: string;
  theme?: 'light' | 'dark' | 'system';
  eraScope?: EraScope;
  mobileCap?: boolean;
}

export interface VaultExportV1 {
  schema: 'p4lottery.vault';
  version: 1;
  exportedAt: number;
  presets: VaultPreset[];
  settings: VaultSettings;
}

export type RpcErrorCode =
  | 'WHEEL_DESIGN_UNAVAILABLE'
  | 'NOT_INITIALIZED'
  | 'INVALID_PARAMS'
  | 'UNKNOWN_TYPE'
  | 'INTERNAL';

export interface RpcError {
  code: RpcErrorCode;
  message: string;
  recoverable: boolean;
}

export type ProbeVerdict = 'LOCKED_AUTOMATED' | 'MANUAL_IMPORT_ONLY' | 'DEGRADED';

/** One probed endpoint (contracts §5.2). */
export interface FeedProbeEndpointResult {
  gameSlug: string;
  provider: string;
  url: string;
  httpStatus: number | null;
  latencyMs: number | null;
  wafBlocked: boolean;
  /** Detected WAF signature (`akamai-403`, `http-429`, `timeout`, `network`) or `null`. */
  wafSignature: string | null;
  parseValid: boolean;
  latestContestId: number | null;
  latestDrawDate: string | null;
  verdict: ProbeVerdict;
  notes: string;
}

/** Pre-lock feed probe report written by `web/scripts/probe-feeds.mjs` (contracts §5.2). */
export interface FeedProbeReportV1 {
  schemaVersion: 'feed-probe-report.v1';
  runId: string;
  probedAt: string;
  runnerOs: string;
  summary: { totalProbed: number; lockedAutomated: number; manualImportOnly: number; degraded: number };
  endpoints: FeedProbeEndpointResult[];
}

/** `freshness` metadata stamped on draw snapshots by `sync-draws.mjs` (contracts §5.1). */
export interface SnapshotFreshness {
  lastSyncedAt: string;
  latestContestId: number;
  latestDrawDate: string | null;
  totalDraws: number;
  staleThresholdDays: number;
}

/** `integrity` metadata stamped on draw snapshots by `sync-draws.mjs` (contracts §5.1). */
export interface SnapshotIntegrity {
  sha256: string;
  monotonicVerified: boolean;
  minContestId: number;
  maxContestId: number;
  gapCount: number;
}

/** Fence carried by every request and response. */
export interface Fence {
  jobId: number;
  gameSlug: string;
  datasetRevision: string;
}

// ---------------------------------------------------------------------------
// Slug helpers
// ---------------------------------------------------------------------------

/** True when `x` is a registered canonical `<cc>/<game>` slug. */
export function isGameSlug(x: unknown): x is GameSlug {
  return typeof x === 'string' && (LAUNCH_SLUGS as readonly string[]).includes(x);
}

/** Lookup table built once from the registered list: `<cc>/<game>` -> `<cc>-<game>`. */
const URL_SLUGS: ReadonlyMap<string, string> = new Map(
  LAUNCH_SLUGS.map((s) => {
    const i = s.indexOf('/');
    return [s, `${s.slice(0, i)}-${s.slice(i + 1)}`] as const;
  }),
);

/**
 * `us/powerball` -> `us-powerball` (URL segments and flat filenames only).
 * Throws an `Error` that names the slug when the slug is not registered.
 */
export function toUrlSlug(slug: string): string {
  const u = URL_SLUGS.get(slug);
  if (u === undefined) throw new Error(`Unregistered game slug: ${JSON.stringify(slug)}`);
  return u;
}

/** `us-powerball` -> `us/powerball`, matched against the registered adapter list. Unknown input -> `null`. */
export function fromUrlSlug(urlSlug: string): GameSlug | null {
  for (const s of LAUNCH_SLUGS) if (URL_SLUGS.get(s) === urlSlug) return s;
  return null;
}

const isInt = (v: unknown): v is number => typeof v === 'number' && Number.isInteger(v);

function checkPool(label: string, p: unknown, errors: string[]): void {
  if (typeof p !== 'object' || p === null) {
    errors.push(`${label}: missing pool object`);
    return;
  }
  const { min, max, drawCount, minPick, maxPick } = p as Record<string, unknown>;
  for (const [k, v] of Object.entries({ min, max, drawCount, minPick, maxPick })) {
    if (!isInt(v)) errors.push(`${label}.${k}: expected an integer`);
  }
  if (!isInt(min) || !isInt(max) || !isInt(drawCount) || !isInt(minPick) || !isInt(maxPick)) return;
  if (min < 0) errors.push(`${label}: min ${min} < 0`);
  if (min > max) {
    errors.push(`${label}: min ${min} > max ${max}`);
    return;
  }
  const size = max - min + 1;
  if (drawCount < 1) errors.push(`${label}: drawCount ${drawCount} < 1`);
  if (drawCount > size) errors.push(`${label}: drawCount ${drawCount} > pool size ${size}`);
  if (minPick < 1) errors.push(`${label}: minPick ${minPick} < 1`);
  if (minPick > maxPick) errors.push(`${label}: minPick ${minPick} > maxPick ${maxPick}`);
  if (maxPick > size) errors.push(`${label}: maxPick ${maxPick} > pool size ${size}`);
}

/**
 * Structural check of a `DrawRulesV1` value. Returns a list of error strings (empty when valid).
 * It never throws. It checks the slug registration, the pool bounds, `drawCount <= pool size`,
 * `minPick <= maxPick`, `drawsPerEvent >= 1` and unique categorical codes.
 */
export function validateDrawRules(x: unknown): string[] {
  const errors: string[] = [];
  if (typeof x !== 'object' || x === null || Array.isArray(x)) return ['rules: expected an object'];
  const r = x as Record<string, unknown>;
  if (!isGameSlug(r.slug)) errors.push(`slug: ${JSON.stringify(r.slug)} is not a registered game slug`);
  else if (r.jurisdiction !== r.slug.slice(0, r.slug.indexOf('/'))) {
    errors.push(`jurisdiction: ${JSON.stringify(r.jurisdiction)} does not match slug ${r.slug}`);
  }
  checkPool('mainPool', r.mainPool, errors);
  if (!Array.isArray(r.bonusPools)) errors.push('bonusPools: expected an array');
  else r.bonusPools.forEach((p, i) => checkPool(`bonusPools[${i}]`, p, errors));
  if (!isInt(r.drawsPerEvent) || r.drawsPerEvent < 1) {
    errors.push(`drawsPerEvent: ${JSON.stringify(r.drawsPerEvent)} must be an integer >= 1`);
  }
  if (!Array.isArray(r.categoricalPools)) errors.push('categoricalPools: expected an array');
  else {
    r.categoricalPools.forEach((cp, i) => {
      const values = (cp as { values?: unknown } | null)?.values;
      if (!Array.isArray(values) || values.length === 0) {
        errors.push(`categoricalPools[${i}].values: expected a non-empty array`);
        return;
      }
      const seen = new Set<unknown>();
      for (const v of values) {
        const code = (v as { code?: unknown } | null)?.code;
        if (!isInt(code)) errors.push(`categoricalPools[${i}]: code ${JSON.stringify(code)} is not an integer`);
        else if (seen.has(code)) errors.push(`categoricalPools[${i}]: duplicate code ${code}`);
        seen.add(code);
      }
    });
  }
  if (typeof r.ticketCost !== 'number' || !(r.ticketCost >= 0)) errors.push('ticketCost: expected a number >= 0');
  if (!Array.isArray(r.matrixEras)) errors.push('matrixEras: expected an array');
  return errors;
}

export function isLaunchLocale(x: string): x is LaunchLocale {
  return (LAUNCH_LOCALES as readonly string[]).includes(x);
}

// ---------------------------------------------------------------------------
// Compact draw encoding (typed arrays / Transferables)
// ---------------------------------------------------------------------------

export interface CompactDraws {
  n: number;
  contestIds: Int32Array;
  /** Days since 1970-01-01. */
  days: Int32Array;
  /** Per draw: drawsPerEvent * sum(pool.drawCount) values, outcome-major then pool-major. */
  values: Int32Array;
  /** Per draw: drawsPerEvent * categoricalPools.length category codes. */
  attrs: Int32Array;
}

export function poolDrawCounts(rules: DrawRulesV1): number[] {
  return [rules.mainPool.drawCount, ...rules.bonusPools.map((p) => p.drawCount)];
}

export function isoToDays(iso: string): number {
  const [y, m, d] = iso.split('-').map(Number);
  return Math.round(Date.UTC(y!, (m ?? 1) - 1, d ?? 1) / 86400000);
}

export function daysToIso(days: number): string {
  return new Date(days * 86400000).toISOString().slice(0, 10);
}

export function packDraws(rules: DrawRulesV1, draws: DrawRecord[]): CompactDraws {
  const counts = poolDrawCounts(rules);
  const per = counts.reduce((a, b) => a + b, 0) * rules.drawsPerEvent;
  const nCat = rules.categoricalPools.length * rules.drawsPerEvent;
  const n = draws.length;
  const out: CompactDraws = {
    n,
    contestIds: new Int32Array(n),
    days: new Int32Array(n),
    values: new Int32Array(n * per),
    attrs: new Int32Array(n * nCat),
  };
  draws.forEach((d, i) => {
    out.contestIds[i] = d.contestId;
    out.days[i] = isoToDays(d.date);
    let w = i * per;
    for (let o = 0; o < rules.drawsPerEvent; o++) {
      const oc = d.draws[o];
      counts.forEach((c, p) => {
        const arr = oc?.pools[p] ?? [];
        for (let j = 0; j < c; j++) out.values[w++] = arr[j] ?? -1;
      });
      rules.categoricalPools.forEach((cp, ci) => {
        out.attrs[i * nCat + o * rules.categoricalPools.length + ci] = Number(oc?.attributes?.[cp.id] ?? -1);
      });
    }
  });
  return out;
}

export function unpackDraws(rules: DrawRulesV1, c: CompactDraws): DrawRecord[] {
  const counts = poolDrawCounts(rules);
  const per = counts.reduce((a, b) => a + b, 0) * rules.drawsPerEvent;
  const nCat = rules.categoricalPools.length * rules.drawsPerEvent;
  const res: DrawRecord[] = [];
  for (let i = 0; i < c.n; i++) {
    let w = i * per;
    const draws: DrawOutcome[] = [];
    for (let o = 0; o < rules.drawsPerEvent; o++) {
      const pools = counts.map((cnt) => {
        const a: number[] = [];
        for (let j = 0; j < cnt; j++) a.push(c.values[w++]!);
        return a;
      });
      let attributes: Attributes | undefined;
      if (rules.categoricalPools.length) {
        attributes = {};
        rules.categoricalPools.forEach((cp, ci) => {
          attributes![cp.id] = c.attrs[i * nCat + o * rules.categoricalPools.length + ci]!;
        });
      }
      draws.push(attributes ? { pools, attributes } : { pools });
    }
    res.push({ contestId: c.contestIds[i]!, date: daysToIso(c.days[i]!), draws });
  }
  return res;
}

/** Cheap deterministic revision id of a snapshot (FNV-1a over ids, days and values). */
export function computeRevision(c: CompactDraws): string {
  let h = 0x811c9dc5;
  const mix = (x: number) => {
    h ^= x & 0xff;
    h = Math.imul(h, 0x01000193);
    h ^= (x >>> 8) & 0xff;
    h = Math.imul(h, 0x01000193);
    h ^= (x >>> 16) & 0xff;
    h = Math.imul(h, 0x01000193);
  };
  for (let i = 0; i < c.n; i++) {
    mix(c.contestIds[i]!);
    mix(c.days[i]!);
  }
  for (let i = 0; i < c.values.length; i++) mix(c.values[i]!);
  const last = c.n ? c.contestIds[c.n - 1]! : 0;
  return `r${last}-${c.n}-${(h >>> 0).toString(16)}`;
}

// ---------------------------------------------------------------------------
// Pluggable game hooks (capability-driven, never slug conditionals)
// ---------------------------------------------------------------------------

/** Mirror tickets exist when the pick count is exactly half of the pool (Lotomania 50 of 00-99). */
export function canMirror(rules: DrawRulesV1): boolean {
  const size = rules.mainPool.max - rules.mainPool.min + 1;
  return rules.mainPool.minPick === rules.mainPool.maxPick && rules.mainPool.minPick * 2 === size;
}

/** The complementary ticket of the main pool. Bonus pools and attributes are kept. */
export function mirrorTicket(rules: DrawRulesV1, t: Ticket): Ticket {
  const picked = new Set(t.pools[0] ?? []);
  const main: number[] = [];
  for (let v = rules.mainPool.min; v <= rules.mainPool.max; v++) if (!picked.has(v)) main.push(v);
  return { ...t, pools: [main, ...t.pools.slice(1)] };
}

/** Largest value pool `p` (0 = main, 1.. = bonus) ever had across all matrix eras and the current rules. */
export function maxAcrossEras(rules: DrawRulesV1, p: number): number {
  let m = p === 0 ? rules.mainPool.max : rules.bonusPools[p - 1]!.max;
  for (const e of rules.matrixEras) {
    const v = p === 0 ? e.mainMax : p === 1 ? e.bonusMax : undefined;
    if (v !== undefined && v > m) m = v;
  }
  return m;
}
