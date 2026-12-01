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

export interface FeedProbeReportV1 {
  schema: 'p4lottery.feed-probe';
  version: 1;
  probedAt: string;
  feeds: { slug: string; url: string; status: number; ok: boolean; wafBlocked: boolean }[];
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

/** `us/powerball` -> `us-powerball` (URL segments and flat filenames only). */
export function toUrlSlug(slug: string): string {
  return slug.replace('/', '-');
}

/** `us-powerball` -> `us/powerball`, matched against the registered adapter list. */
export function fromUrlSlug(urlSlug: string): GameSlug | null {
  for (const s of LAUNCH_SLUGS) if (toUrlSlug(s) === urlSlug) return s;
  return null;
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
