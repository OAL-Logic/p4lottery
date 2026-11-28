---
id: ARCH-web-pwa-contracts
parent: ./web-pwa-architecture.md
type: interface-and-schema-contract
status: canonical
updated: 2026-11-27
---

# Web PWA Contracts — TypeScript Interfaces & JSON Schemas

This document is the **single source of truth** for all wire formats, TypeScript interfaces, JSON Schemas (Draft 2020-12), persistence stores, and static data contracts for `p4lottery` Web Edition (`web/`).

All coding agents implementing `web/` workers, UI components, Dexie persistence, CI parity tests, and GitHub Actions data pipelines **must** import or match these exact types and schemas verbatim to prevent implementation drift.

> [!IMPORTANT]
> **Non-Negotiable Contract Invariants**
> 1. **Zero Hardcoded Game Assumptions:** Every worker, filter, wheel, and UI module consumes `DrawRulesV1`. Never hardcode pool size $N$, pick count $k$, 1-based indexing, single-draw events, or absence of bonus/categorical pools.
> 2. **Arbitrary Pool Width ($N > 64$):** Number sets use `BigInt` or dynamically sized multi-word `Uint32Array` (`Math.ceil((max - min + 1) / 32)` words). Never cap bitmasks at 60–64 bits.
> 3. **Zero PII Anywhere:** No personal identifiers (names, birth dates, CPF/SSN, emails, phone numbers, addresses, GPS, account IDs) may exist in IndexedDB stores, `VaultExportV1`, URL-hash packs, or static JSON feeds.
> 4. **Zero-Dependency Worker RPC:** Native typed `postMessage` discriminated unions only (no `comlink`).

---

## 1. Universal `DrawRulesV1` & Golden-Master Parity Contracts

### 1.1 Alignment with `p4lottery` Python `engine/adapters/`

`DrawRulesV1` generalizes `engine/adapters/__init__.py` (`DrawRules`) and `engine/adapters/registry.py` (`GameDefinition`) across all 6 global lottery archetypes without breaking Python CLI parity.

| `p4lottery` Python (`DrawRules` / `GameDefinition`) | `DrawRulesV1` (TypeScript / JSON) | Notes |
|---|---|---|
| `GameDefinition.id` | `slug` | Canonical `<cc>/<game-slug>` (e.g., `br/mega-sena`, `us/powerball`) |
| `GameDefinition.id.split("/")[0]` | `jurisdiction` | Lowercase ISO-3166-1 alpha-2 / region code (`br`, `us`, `eu`) |
| `DrawRules.name` | `displayName` | Official proper noun (preserved across locales) |
| `DrawRules.number_range` (`(min, max)`) | `mainPool.min`, `mainPool.max` | Inclusive bounds; `min === 0` sets `zeroIndexed: true` |
| `DrawRules.pick_count` | `mainPool.drawCount`, `mainPool.minPick` | Separate in `DrawRulesV1` to support Lotomania (`drawCount: 20`, `minPick: 50`) |
| `DrawRules.max_picks` | `mainPool.maxPick` | Defaults to `minPick` when single-pick only |
| `DrawRules.bonus_count`, `DrawRules.bonus_range` | `bonusPools[]` | Array of independent bonus pools (`0..N` pools) |
| `DrawRules.prize_tiers`, `DrawRules.odds` | `prizeTiers[]` | Structured `(mainMatch, bonusMatches, categoricalMatch, zeroMatch)` tiers |
| `DrawRules.board_cols` | `boardGeometry.cols` | Paired with computed `rows`, `layout`, and `zeroPad` |
| `DrawRules.ticket_price` | `costPerBet` | Base ticket cost in `currency` |
| `DrawRules.currency` | `currency` | ISO-4217 currency code (`BRL`, `USD`, `EUR`, etc.) |
| `GameDefinition.draw_days` | `drawDays` | Canonical weekday identifiers (`MON`..`SUN`) |

### 1.2 `DrawRulesV1` TypeScript Interfaces

```ts
export type GameArchetype =
  | 'sparse-single-pool'
  | 'high-density-single-pool'
  | 'zero-indexed-high-volume'
  | 'multi-pool-bonus'
  | 'multi-draw-single-event'
  | 'categorical-attribute';

export type WeekdayCode = 'MON' | 'TUE' | 'WED' | 'THU' | 'FRI' | 'SAT' | 'SUN';

export type PoolDensity = 'sparse' | 'medium' | 'high';

export type CostMultiplierMode = 'binomial' | 'fixed' | 'table';

export interface MainPoolSpec {
  /** Lowest valid integer in pool (0 for zero-indexed games such as Lotomania). */
  min: number;
  /** Highest valid integer in pool (inclusive). */
  max: number;
  /** Count of numbers drawn by the operator per sub-draw. */
  drawCount: number;
  /** Minimum numbers a player must mark on a valid bet. */
  minPick: number;
  /** Maximum numbers a player may mark on a multiple bet (>= minPick). */
  maxPick: number;
  /** Minimum digit width for display formatting (e.g., 2 renders 00..99). */
  zeroPad: number;
  /** Heuristic density class driving auto-capping of co-occurrence tuples. */
  density: PoolDensity;
}

export interface BonusPoolSpec {
  /** Stable pool identifier (e.g., "powerball", "lucky-stars", "trevos"). */
  id: string;
  min: number;
  max: number;
  drawCount: number;
  minPick: number;
  maxPick: number;
  zeroPad: number;
  /** True when drawn from a separate drum; false if drawn without replacement from main pool. */
  independentFromMain: boolean;
  /** i18n key for localized pool display name. */
  labelKey: string;
}

export interface CategoricalOption {
  /** Stable machine code (e.g., "01".."12" for months). */
  code: string;
  /** i18n key resolved via react-i18next (never hardcoded locale text). */
  i18nKey: string;
}

export interface CategoricalPoolSpec {
  /** Stable pool identifier (e.g., "month-of-luck"). */
  id: string;
  labelKey: string;
  drawCount: number;
  minPick: number;
  maxPick: number;
  values: CategoricalOption[];
}

export interface MatrixEraSpec {
  /** Stable era identifier (e.g., "era-2015-10"). */
  id: string;
  /** ISO-8601 date (YYYY-MM-DD) when rule change took effect. */
  effectiveFrom: string;
  /** Inclusive ISO-8601 end date, or null if currently active. */
  effectiveUntil: string | null;
  /** First contest ID under this matrix era, if known. */
  firstContestId: number | null;
  mainMin: number;
  mainMax: number;
  drawCount: number;
  bonusPools: Array<{
    id: string;
    min: number;
    max: number;
    drawCount: number;
  }>;
  /** Optional i18n key describing the historical rule change. */
  noteKey?: string;
}

export interface BoardGeometrySpec {
  /** Columns on the bet slip (aligned with Python DrawRules.board_cols). */
  cols: number;
  /** Rows on the bet slip (Math.ceil(poolSize / cols)). */
  rows: number;
  /** Numbering progression across the 2D bet slip. */
  layout: 'row-major' | 'col-major';
  /** Zero-padding width on specimen balls and printable slips. */
  zeroPad: number;
}

export interface PrizeTierSpec {
  /** Stable tier ID (e.g., "jackpot", "5+0", "quina", "0-hits"). */
  id: string;
  /** i18n key for localized tier label. */
  labelKey: string;
  /** Required main-pool matches. */
  mainMatch: number;
  /** Required matches per bonus pool ID (empty record when no bonus pools). */
  bonusMatches: Record<string, number>;
  /** Optional required categorical pool matches. */
  categoricalMatches?: Record<string, number>;
  /** True for special zero-hit prize tiers (e.g., Lotomania 0/20). */
  zeroMatch?: boolean;
  /** Exact denominator X in "1 in X" base-bet odds (null if computed dynamically). */
  exactOdds: number | null;
  /** Payout structure for EV / cash-vs-annuity modeling. */
  payoutType: 'pari-mutuel' | 'fixed' | 'annuity';
  /** Fixed base payout in game currency when payoutType === 'fixed'. */
  fixedPayout?: number;
}

export interface GameFeatureHooks {
  /** Enables mirror-ticket ("aposta espelho") complement generator (Lotomania). */
  mirrorTicket: boolean;
  /** Enables zero-hit prize tier evaluation (Lotomania). */
  supportsZeroMatchPrize: boolean;
  /** Maximum tuple size for co-occurrence analytics (2 = pairs, 3 = triples, 4 = quads). */
  maxCoOccurrenceTuple: 2 | 3 | 4;
  /** Enables US cash-vs-annuity tax calculator module. */
  supportsAnnuityCalculator: boolean;
  /** Enables EU/global weekday split tabs when multiple draw days exist. */
  supportsWeekdaySplit: boolean;
}

export interface DrawRulesV1 {
  schemaVersion: 'draw-rules.v1';
  /** Canonical registry slug: "<jurisdiction>/<game-slug>". */
  slug: string;
  /** Lowercase jurisdiction code (e.g., "br", "us", "eu"). */
  jurisdiction: string;
  /** Official proper-noun display name. */
  displayName: string;
  archetype: GameArchetype;
  /** Primary numeric pool specification. */
  mainPool: MainPoolSpec;
  /** Convenience mirror of mainPool.drawCount for flat consumers. */
  drawCount: number;
  /** Convenience mirror of mainPool.minPick for flat consumers. */
  minPick: number;
  /** Convenience mirror of mainPool.maxPick for flat consumers. */
  maxPick: number;
  /** True iff mainPool.min === 0. */
  zeroIndexed: boolean;
  /** Independent or dependent bonus ball pools (empty array if none). */
  bonusPools: BonusPoolSpec[];
  /** Number of sub-draws executed per contest event (1 normally; 2 for Dupla Sena). */
  drawsPerEvent: number;
  /** Non-numeric categorical pools (e.g., Dia de Sorte Month of Luck). */
  categoricalPools: CategoricalPoolSpec[];
  /** Historical matrix rule eras for era-isolated statistical filtering. */
  matrixEras: MatrixEraSpec[];
  /** 2D bet-slip geometry for spatial heatmaps and printable A4 slips. */
  boardGeometry: BoardGeometrySpec;
  /** Ordered highest-to-lowest prize tiers. */
  prizeTiers: PrizeTierSpec[];
  /** ISO-4217 currency code. */
  currency: string;
  /** Base single-bet price in currency units (maps from Python ticket_price). */
  costPerBet: number;
  /** Multi-pick cost scaling formula. */
  costMultiplier: CostMultiplierMode;
  /** Optional explicit lookup table (pickCount -> price) when costMultiplier === 'table'. */
  multiPickCostTable?: Record<string, number>;
  /** Scheduled official draw weekdays. */
  drawDays: WeekdayCode[];
  /** Pluggable archetype-specific feature overrides. */
  featureHooks: GameFeatureHooks;
}
```

### 1.3 `DrawRulesV1` JSON Schema (Draft 2020-12)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://p4lottery.dev/schemas/draw-rules.v1.json",
  "title": "DrawRulesV1",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "schemaVersion",
    "slug",
    "jurisdiction",
    "displayName",
    "archetype",
    "mainPool",
    "drawCount",
    "minPick",
    "maxPick",
    "zeroIndexed",
    "bonusPools",
    "drawsPerEvent",
    "categoricalPools",
    "matrixEras",
    "boardGeometry",
    "prizeTiers",
    "currency",
    "costPerBet",
    "costMultiplier",
    "drawDays",
    "featureHooks"
  ],
  "properties": {
    "schemaVersion": { "const": "draw-rules.v1" },
    "slug": { "type": "string", "pattern": "^[a-z]{2}/[a-z0-9-]+$" },
    "jurisdiction": { "type": "string", "pattern": "^[a-z]{2}$" },
    "displayName": { "type": "string", "minLength": 1, "maxLength": 80 },
    "archetype": {
      "enum": [
        "sparse-single-pool",
        "high-density-single-pool",
        "zero-indexed-high-volume",
        "multi-pool-bonus",
        "multi-draw-single-event",
        "categorical-attribute"
      ]
    },
    "mainPool": {
      "type": "object",
      "additionalProperties": false,
      "required": ["min", "max", "drawCount", "minPick", "maxPick", "zeroPad", "density"],
      "properties": {
        "min": { "type": "integer", "minimum": 0, "maximum": 1 },
        "max": { "type": "integer", "minimum": 1, "maximum": 999 },
        "drawCount": { "type": "integer", "minimum": 1 },
        "minPick": { "type": "integer", "minimum": 1 },
        "maxPick": { "type": "integer", "minimum": 1 },
        "zeroPad": { "type": "integer", "minimum": 1, "maximum": 4 },
        "density": { "enum": ["sparse", "medium", "high"] }
      }
    },
    "drawCount": { "type": "integer", "minimum": 1 },
    "minPick": { "type": "integer", "minimum": 1 },
    "maxPick": { "type": "integer", "minimum": 1 },
    "zeroIndexed": { "type": "boolean" },
    "bonusPools": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["id", "min", "max", "drawCount", "minPick", "maxPick", "zeroPad", "independentFromMain", "labelKey"],
        "properties": {
          "id": { "type": "string", "pattern": "^[a-z0-9-]+$" },
          "min": { "type": "integer", "minimum": 0 },
          "max": { "type": "integer", "minimum": 1 },
          "drawCount": { "type": "integer", "minimum": 1 },
          "minPick": { "type": "integer", "minimum": 1 },
          "maxPick": { "type": "integer", "minimum": 1 },
          "zeroPad": { "type": "integer", "minimum": 1, "maximum": 4 },
          "independentFromMain": { "type": "boolean" },
          "labelKey": { "type": "string", "minLength": 1 }
        }
      }
    },
    "drawsPerEvent": { "type": "integer", "minimum": 1, "maximum": 5 },
    "categoricalPools": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["id", "labelKey", "drawCount", "minPick", "maxPick", "values"],
        "properties": {
          "id": { "type": "string", "pattern": "^[a-z0-9-]+$" },
          "labelKey": { "type": "string", "minLength": 1 },
          "drawCount": { "type": "integer", "minimum": 1 },
          "minPick": { "type": "integer", "minimum": 1 },
          "maxPick": { "type": "integer", "minimum": 1 },
          "values": {
            "type": "array",
            "minItems": 2,
            "items": {
              "type": "object",
              "additionalProperties": false,
              "required": ["code", "i18nKey"],
              "properties": {
                "code": { "type": "string", "minLength": 1 },
                "i18nKey": { "type": "string", "minLength": 1 }
              }
            }
          }
        }
      }
    },
    "matrixEras": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["id", "effectiveFrom", "effectiveUntil", "firstContestId", "mainMin", "mainMax", "drawCount", "bonusPools"],
        "properties": {
          "id": { "type": "string", "pattern": "^[a-z0-9-]+$" },
          "effectiveFrom": { "type": "string", "format": "date" },
          "effectiveUntil": { "type": ["string", "null"], "format": "date" },
          "firstContestId": { "type": ["integer", "null"], "minimum": 1 },
          "mainMin": { "type": "integer", "minimum": 0 },
          "mainMax": { "type": "integer", "minimum": 1 },
          "drawCount": { "type": "integer", "minimum": 1 },
          "bonusPools": {
            "type": "array",
            "items": {
              "type": "object",
              "additionalProperties": false,
              "required": ["id", "min", "max", "drawCount"],
              "properties": {
                "id": { "type": "string" },
                "min": { "type": "integer", "minimum": 0 },
                "max": { "type": "integer", "minimum": 1 },
                "drawCount": { "type": "integer", "minimum": 1 }
              }
            }
          },
          "noteKey": { "type": "string" }
        }
      }
    },
    "boardGeometry": {
      "type": "object",
      "additionalProperties": false,
      "required": ["cols", "rows", "layout", "zeroPad"],
      "properties": {
        "cols": { "type": "integer", "minimum": 1, "maximum": 20 },
        "rows": { "type": "integer", "minimum": 1, "maximum": 20 },
        "layout": { "enum": ["row-major", "col-major"] },
        "zeroPad": { "type": "integer", "minimum": 1, "maximum": 4 }
      }
    },
    "prizeTiers": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["id", "labelKey", "mainMatch", "bonusMatches", "exactOdds", "payoutType"],
        "properties": {
          "id": { "type": "string", "minLength": 1 },
          "labelKey": { "type": "string", "minLength": 1 },
          "mainMatch": { "type": "integer", "minimum": 0 },
          "bonusMatches": {
            "type": "object",
            "additionalProperties": { "type": "integer", "minimum": 0 }
          },
          "categoricalMatches": {
            "type": "object",
            "additionalProperties": { "type": "integer", "minimum": 0 }
          },
          "zeroMatch": { "type": "boolean" },
          "exactOdds": { "type": ["number", "null"], "minimum": 1 },
          "payoutType": { "enum": ["pari-mutuel", "fixed", "annuity"] },
          "fixedPayout": { "type": "number", "minimum": 0 }
        }
      }
    },
    "currency": { "type": "string", "pattern": "^[A-Z]{3}$" },
    "costPerBet": { "type": "number", "minimum": 0 },
    "costMultiplier": { "enum": ["binomial", "fixed", "table"] },
    "multiPickCostTable": {
      "type": "object",
      "additionalProperties": { "type": "number", "minimum": 0 }
    },
    "drawDays": {
      "type": "array",
      "items": { "enum": ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"] }
    },
    "featureHooks": {
      "type": "object",
      "additionalProperties": false,
      "required": [
        "mirrorTicket",
        "supportsZeroMatchPrize",
        "maxCoOccurrenceTuple",
        "supportsAnnuityCalculator",
        "supportsWeekdaySplit"
      ],
      "properties": {
        "mirrorTicket": { "type": "boolean" },
        "supportsZeroMatchPrize": { "type": "boolean" },
        "maxCoOccurrenceTuple": { "enum": [2, 3, 4] },
        "supportsAnnuityCalculator": { "type": "boolean" },
        "supportsWeekdaySplit": { "type": "boolean" }
      }
    }
  }
}
```

### 1.4 Python-to-TS Golden-Master Parity Fixture (`parity-fixture.v1.json`)

CI exports canonical golden-master fixtures from Python `engine/` covering at least 4 archetypes (`br/mega-sena`, `br/lotofacil`, `us/powerball`, `br/lotomania`) and verifies TypeScript worker parity within `<= 1e-9` absolute tolerance on every floating-point metric.

```ts
export interface TicketInput {
  /** Sorted unique main-pool numbers. */
  main: number[];
  /** Sorted unique bonus-pool numbers keyed by BonusPoolSpec.id. */
  bonus?: Record<string, number[]>;
  /** Selected categorical option codes keyed by CategoricalPoolSpec.id. */
  categorical?: Record<string, string[]>;
}

export interface ParityExpectedMetrics {
  /** Exact upper-tail chi-square test per pool ("main" plus each bonus/categorical pool ID). */
  chiSquare: Record<
    string,
    {
      statistic: number;
      degreesOfFreedom: number;
      pValue: number;
    }
  >;
  /** Per-number delay Z-score for the main pool, keyed by stringified number (e.g., "00", "01"). */
  delayZScores: Record<string, number>;
  /** 5-bucket cycle stage summary for the latest draw window. */
  cycleSummary: {
    currentCycleNumber: number;
    remainingPoolCount: number;
    freshShareByBucket: [number, number, number, number, number];
  };
  /** Exact base-bet and multi-pick hypergeometric odds ("1 in X") keyed by "<pickCount>:<tierId>". */
  hypergeometricOdds: Record<string, number>;
  /** Deterministic 4-pillar adherence scores for each ticket in testTickets (same index order). */
  adherenceScores: Array<{
    total: number;
    pillars: {
      cycle: number;
      repetition: number;
      delay: number;
      structure: number;
    };
  }>;
  /** Exact historical hit counts per prize tier for each ticket in testTickets. */
  everWonHits: Array<Record<string, number>>;
  /** Optional covering-design guarantee verification for a sample wheel. */
  wheelVerification?: {
    designId: string;
    selectedPool: number[];
    blockCount: number;
    guaranteedMinMatches: number;
    verified: boolean;
  };
}

export interface ParityFixtureV1 {
  schemaVersion: 'parity-fixture.v1';
  generatedBy: {
    engine: 'p4lottery-python';
    gitSha: string;
    generatedAt: string;
  };
  /** Floating-point comparison tolerance (default 1e-9). */
  tolerance: number;
  rules: DrawRulesV1;
  /** Slice of canonical historical draws fed identically to Python and TS. */
  draws: DrawRecordV1[];
  /** Optional era filter ID; null means all draws in fixture. */
  eraId: string | null;
  /** Synthetic test tickets evaluated by both Python and TS. */
  testTickets: TicketInput[];
  expected: ParityExpectedMetrics;
}
```

---

## 2. Zero-Dependency Typed `postMessage` Web Worker RPC Protocol

Heavy computation runs in a dedicated ES-module Web Worker (`web/src/worker/analytics.worker.ts`) with transparent chunked main-thread fallback (`MainThreadChunkedExecutor` via `web/src/worker/client.ts`) implementing the identical `WorkerTransport` interface.

### 2.1 Error Codes & Compute Profiles

```ts
export type WorkerErrorCode =
  | 'WORKER_NOT_INITIALIZED'
  | 'INVALID_RULES'
  | 'INVALID_TICKET'
  | 'DRAW_HISTORY_EMPTY'
  | 'MONOTONIC_GUARD_VIOLATION'
  | 'CANCELLED'
  | 'MEMORY_CAP_EXCEEDED'
  | 'WHEEL_TABLE_UNAVAILABLE'
  | 'PARSE_ERROR'
  | 'INTERNAL_ERROR';

export type ComputeProfile = 'desktop' | 'mobile-constrained';

export interface WorkerRuntimeLimits {
  profile: ComputeProfile;
  /** Cooperative yield slice duration in milliseconds (~40 ms target). */
  yieldIntervalMs: number;
  /** Minimum interval between PROGRESS messages to avoid main-thread flooding. */
  progressThrottleMs: number;
  /** Maximum Monte Carlo trials permitted per request. */
  maxMonteCarloTrials: number;
  /** Maximum tickets generated per GENERATE call. */
  maxGenerateBatch: number;
  /** Maximum serialized byte length allowed after trimAnalysis(). */
  maxAnalysisPayloadBytes: number;
  /** Maximum co-occurrence tuple size (further clamped by rules.featureHooks.maxCoOccurrenceTuple). */
  maxCoOccurrenceTuple: 2 | 3 | 4;
}

export const WORKER_RUNTIME_LIMITS: Record<ComputeProfile, WorkerRuntimeLimits> = {
  desktop: {
    profile: 'desktop',
    yieldIntervalMs: 40,
    progressThrottleMs: 80,
    maxMonteCarloTrials: 100_000, // default desktop cap (aligned with EXPERIENCE.md)
    maxGenerateBatch: 500,
    maxAnalysisPayloadBytes: 2 * 1024 * 1024, // 2 MB
    maxCoOccurrenceTuple: 4,
  },
  'mobile-constrained': {
    profile: 'mobile-constrained',
    yieldIntervalMs: 40,
    progressThrottleMs: 120,
    maxMonteCarloTrials: 25_000, // mobile Jetsam cap (aligned with EXPERIENCE.md)
    maxGenerateBatch: 100,
    maxAnalysisPayloadBytes: 512 * 1024, // 512 KB (iOS Jetsam guardrail)
    maxCoOccurrenceTuple: 2,
  },
};
```

### 2.2 Discriminated Unions (`WorkerRequest`, `WorkerProgress`, `WorkerResponse`)

```ts
export type PickState = 'variable' | 'fixed' | 'excluded';

export interface FilterRange {
  min: number;
  max: number;
}

export interface GeneratorFilters {
  sum?: FilterRange;
  evenCount?: FilterRange;
  consecutivePairs?: FilterRange;
  repeatFromLastDraw?: FilterRange;
  acValue?: FilterRange;
  span?: FilterRange;
  digitRootSum?: FilterRange;
}

export interface GeneratorConfig {
  /** Number of tickets to generate (clamped to WorkerRuntimeLimits.maxGenerateBatch). */
  count: number;
  /** Pick count per ticket (must satisfy rules.minPick <= pickCount <= rules.maxPick). */
  pickCount: number;
  /** Optional deterministic PRNG seed (Mulberry32 / xoshiro128**) for reproducible output. */
  seed?: number;
  /** 3-state grid selections for main pool (number -> state; omitted numbers default to 'variable'). */
  mainPoolStates: Record<number, PickState>;
  /** 3-state grid selections per bonus pool ID. */
  bonusPoolStates?: Record<string, Record<number, PickState>>;
  /** Optional categorical selections per categorical pool ID. */
  categoricalStates?: Record<string, Record<string, PickState>>;
  /** Histogram-backed structural filter bands. */
  filters: GeneratorFilters;
  /** Strategy preset ID (deterministic/statistical only; zero odds-boost claims). */
  presetId: 'uniform-random' | 'balanced-band' | 'cycle-aware' | 'contrarian-spread' | 'mirror-pair';
  /** Maximum rejection-sampling attempts before returning partial result with warning. */
  maxAttempts?: number;
}

export interface AnalyzeOptions {
  /** Optional matrix era ID; null analyzes full loaded history. */
  eraId: string | null;
  /** Rolling window size (20, 50, 100, or null for all draws in era). */
  rollingWindow: number | null;
  /** Optional weekday filter (e.g., "TUE" vs "FRI" for EuroMillions). */
  weekdayFilter?: WeekdayCode | null;
  /** For multi-draw events (Dupla Sena): 0 = Draw 1, 1 = Draw 2, 'combined' = all sub-draws. */
  subDrawScope?: number | 'combined';
}

export type WorkerRequest =
  | {
      type: 'INIT';
      requestId: string;
      payload: {
        rules: DrawRulesV1;
        history: DrawHistoryV1;
        profile: ComputeProfile;
      };
    }
  | {
      type: 'ANALYZE';
      requestId: string;
      payload: AnalyzeOptions;
    }
  | {
      type: 'GENERATE';
      requestId: string;
      payload: GeneratorConfig;
    }
  | {
      type: 'RANK';
      requestId: string;
      payload: {
        tickets: TicketInput[];
        eraId: string | null;
      };
    }
  | {
      type: 'BACKTEST';
      requestId: string;
      payload: {
        config: Omit<GeneratorConfig, 'count'> & { ticketsPerDraw: number };
        eraId: string | null;
        startContestId?: number;
        endContestId?: number;
      };
    }
  | {
      type: 'EVER_WON';
      requestId: string;
      payload: {
        tickets: TicketInput[];
        eraId: string | null;
      };
    }
  | {
      type: 'MONTE_CARLO';
      requestId: string;
      payload: {
        tickets: TicketInput[];
        trials: number;
        seed?: number;
        /** Optional payout overrides per prizeTier.id for EV convergence modeling. */
        payoutOverrides?: Record<string, number>;
      };
    }
  | {
      type: 'WHEEL';
      requestId: string;
      payload: {
        mode: 'full' | 'abbreviated' | 'key' | 'budget';
        selectedMain: number[];
        fixedKeys?: number[];
        pickCount: number;
        guaranteeTier?: number;
        minHitsInPool?: number;
        budgetLimit?: number;
        /** Pre-loaded compact covering design when mode === 'abbreviated'. */
        coveringDesign?: CoveringDesignV1;
        /** Optional live guarantee simulation count (0 to skip). */
        simulateDraws?: number;
        seed?: number;
      };
    }
  | {
      type: 'CANCEL';
      requestId: string;
      payload: {
        targetRequestId: string;
      };
    };

export type WorkerCommandType = Exclude<WorkerRequest['type'], 'CANCEL'>;

export interface WorkerProgress {
  type: 'PROGRESS';
  requestId: string;
  command: WorkerCommandType;
  /** Completion percentage 0..100. */
  percent: number;
  /** Machine-readable phase key for i18n status display. */
  phase: string;
  processed: number;
  total: number;
  partialTelemetry?: Record<string, number>;
}

export interface TrimmedAnalysisResult {
  gameSlug: string;
  eraId: string | null;
  drawCountAnalyzed: number;
  latestContestId: number;
  latestDrawDate: string;
  chiSquare: Record<
    string,
    {
      statistic: number;
      degreesOfFreedom: number;
      pValue: number;
      uniformAtAlpha05: boolean;
    }
  >;
  /** Compact per-number stats (no raw per-draw boolean arrays). */
  numberStats: Array<{
    value: number;
    frequency: number;
    expectedFrequency: number;
    currentDelay: number;
    meanDelay: number;
    delayZScore: number;
  }>;
  /** 2D spatial density grid [row][col] normalized 0..1. */
  spatialHeatmap: number[][];
  /** Empirical p10..p90 central bands + binned histograms (max 32 bins each). */
  histograms: Record<
    'sum' | 'evenCount' | 'consecutivePairs' | 'repeatFromLastDraw' | 'acValue' | 'span',
    {
      p10: number;
      p50: number;
      p90: number;
      bins: Array<{ lo: number; hi: number; count: number }>;
    }
  >;
  cycleStages: {
    currentCycleNumber: number;
    remainingNumbers: number[];
    freshShareByBucket: [number, number, number, number, number];
  };
  /** Top-K co-occurrence tuples only (capped at top 25 per tuple size). */
  coOccurrence: {
    maxTupleSize: 2 | 3 | 4;
    pairs: Array<{ tuple: [number, number]; count: number }>;
    triples?: Array<{ tuple: [number, number, number]; count: number }>;
    quads?: Array<{ tuple: [number, number, number, number]; count: number }>;
  };
}

export interface RankedTicket {
  ticket: TicketInput;
  /** 0..100 heuristic structural adherence score (never a win-probability score). */
  adherenceScore: number;
  pillars: {
    cycle: number;
    repetition: number;
    delay: number;
    structure: number;
  };
  /** i18n keys + interpolation params explaining structural alignment. */
  reasons: Array<{ key: string; params?: Record<string, number | string> }>;
  /** i18n keys + interpolation params for anomaly warnings (e.g., all-even, sum outlier). */
  warnings: Array<{ key: string; params?: Record<string, number | string> }>;
  metrics: {
    sum: number;
    evenCount: number;
    consecutivePairs: number;
    acValue: number;
    span: number;
  };
}

export interface EverWonResult {
  totalDrawsScanned: number;
  subDrawsScanned: number;
  perTicket: Array<{
    ticketIndex: number;
    tierCounts: Record<string, number>;
    /** Capped to top 50 highest-tier historical matches to bound payload size. */
    bestMatches: Array<{
      contestId: number;
      subDrawIndex: number;
      date: string;
      tierId: string;
      mainHits: number;
      bonusHits: Record<string, number>;
    }>;
  }>;
}

export interface MonteCarloResult {
  trialsExecuted: number;
  trialsRequested: number;
  cappedByMobileLimit: boolean;
  totalCostPerTrial: number;
  meanReturnPerTrial: number;
  expectedValueRatio: number;
  tierHitRates: Record<string, number>;
  /** Downsampled convergence curve (max 100 points) for inline SVG plotting. */
  convergenceCurve: Array<{ trial: number; cumulativeRoi: number }>;
}

export interface WheelResult {
  mode: 'full' | 'abbreviated' | 'key' | 'budget';
  designId: string | null;
  tickets: TicketInput[];
  blockCount: number;
  fullWheelCount: number;
  savingsRatio: number;
  totalCost: number;
  conditionalGuarantee: {
    minHitsInPool: number;
    guaranteedTier: number;
    verified: boolean;
  } | null;
  simulationSample?: {
    simulatedDraw: number[];
    poolHits: number;
    bestTicketMatch: number;
    winningTicketCount: number;
  };
}

export interface WorkerResultMap {
  INIT: {
    gameSlug: string;
    drawCount: number;
    latestContestId: number;
    bitmaskWords: number;
  };
  ANALYZE: TrimmedAnalysisResult;
  GENERATE: {
    tickets: RankedTicket[];
    attemptsUsed: number;
    partial: boolean;
  };
  RANK: {
    ranked: RankedTicket[];
  };
  BACKTEST: {
    drawsEvaluated: number;
    totalTicketsSimulated: number;
    totalCost: number;
    tierHits: Record<string, number>;
    filterPassRate: number;
  };
  EVER_WON: EverWonResult;
  MONTE_CARLO: MonteCarloResult;
  WHEEL: WheelResult;
}

export type WorkerResponse<K extends WorkerCommandType = WorkerCommandType> =
  | {
      type: 'OK';
      requestId: string;
      command: K;
      durationMs: number;
      payload: WorkerResultMap[K];
    }
  | {
      type: 'ERROR';
      requestId: string;
      command: K;
      error: {
        code: WorkerErrorCode;
        message: string;
        details?: Record<string, number | string | boolean>;
      };
    }
  | {
      type: 'CANCELLED';
      requestId: string;
      command: K;
    };

export interface WorkerTransport {
  readonly mode: 'web-worker' | 'main-thread-fallback';
  request<K extends WorkerCommandType>(
    msg: Extract<WorkerRequest, { type: K }>,
    onProgress?: (progress: WorkerProgress) => void
  ): Promise<WorkerResponse<K>>;
  cancel(targetRequestId: string): void;
  dispose(): void;
}
```

### 2.3 `trimAnalysis()` Payload Bounds & Yielding Rules

1. **Mandatory Stripping Before `postMessage`:** `trimAnalysis()` **must** strip raw draw-series matrices, per-draw bitmask buffers, full co-occurrence hash maps, and unbinned Monte Carlo trial arrays before returning a `WorkerResponse`.
2. **Hard Size Ceilings:**
   - Histogram bins: `<= 32` bins per metric.
   - Co-occurrence tuples: top `25` entries per tuple arity; arity clamped to `Math.min(rules.featureHooks.maxCoOccurrenceTuple, limits.maxCoOccurrenceTuple)`.
   - `EVER_WON` `bestMatches`: capped to top `50` records per ticket (aggregate `tierCounts` remains exact across all draws).
   - `MONTE_CARLO` `convergenceCurve`: downsampled to `<= 100` log/linear checkpoints.
   - Total serialized `ANALYZE` payload: `<= 512 KB` (`mobile-constrained`), `<= 2 MB` (`desktop`). If exceeded, worker returns `ERROR` with `MEMORY_CAP_EXCEEDED`.
3. **Cooperative Chunk Yielding:** Every inner loop (`ANALYZE`, `GENERATE`, `BACKTEST`, `EVER_WON`, `MONTE_CARLO`, `WHEEL`) checks `performance.now() - sliceStart >= limits.yieldIntervalMs` (`40 ms`), yields via `setTimeout(0)` / macrotask boundary, checks the `cancelledRequestIds` set (aborting with `CANCELLED` within `< 100 ms`), and emits throttled `PROGRESS` frames.

---

## 3. IndexedDB (`Dexie 4`) + Memory Fallback Schema & `VaultExportV1`

### 3.1 Dexie 4 Store Definitions (`p4lottery-web-v1`)

The client database defines 7 canonical stores. When IndexedDB is unavailable (private browsing, quota error, or Safari ITP failure), `StorageAdapter` transparently delegates to an in-memory `Map`-backed fallback implementing the same async CRUD API.

```ts
export const DEXIE_DB_NAME = 'p4lottery-web';
export const DEXIE_SCHEMA_VERSION = 1;

/**
 * Exact Dexie 4.x version(1).stores(...) definition.
 * Primary key is first; subsequent entries are secondary indexes.
 */
export const DEXIE_STORES_V1 = {
  games: 'slug, jurisdiction, archetype, updatedAt',
  presets: 'id, gameSlug, updatedAt',
  tickets: 'id, gameSlug, packId, createdAt',
  paperTrades: 'id, gameSlug, targetContestId, status, createdAt',
  syndicates: 'id, gameSlug, updatedAt',
  datasets: 'gameSlug, latestContestId, sha256, syncedAt',
  settings: 'key',
} as const;
```

### 3.2 Store Row TypeScript Interfaces

```ts
export interface GameRecordRow {
  slug: string;
  jurisdiction: string;
  archetype: GameArchetype;
  rules: DrawRulesV1;
  updatedAt: string; // ISO-8601 UTC
}

export interface PresetRow {
  id: string; // UUIDv4
  gameSlug: string;
  /** Non-PII user label (e.g., "Balanced 6/60 Band"). */
  label: string;
  config: GeneratorConfig;
  createdAt: string;
  updatedAt: string;
}

export interface TicketRow {
  id: string; // UUIDv4
  gameSlug: string;
  /** Optional grouping ID for wheeled or generated packs. */
  packId: string | null;
  ticket: TicketInput;
  adherenceScore: number | null;
  source: 'manual' | 'generator' | 'wheel' | 'url-import' | 'vault-import';
  createdAt: string;
}

export interface PaperTradeRow {
  id: string; // UUIDv4
  gameSlug: string;
  /** Optional target contest ID; null evaluates against next newly synced contest. */
  targetContestId: number | null;
  tickets: TicketInput[];
  virtualCost: number;
  currency: string;
  status: 'pending' | 'scored';
  scoredContestId: number | null;
  tierHits: Record<string, number> | null;
  createdAt: string;
  scoredAt: string | null;
}

export interface SyndicateSeat {
  /** 1-based anonymous seat index. */
  slotIndex: number;
  /** Strictly non-identifying alias (e.g., "Seat 1", "Member A"). Zero PII allowed. */
  alias: string;
  /** Integer share units owned by this seat (>= 1). */
  shares: number;
}

export interface SyndicateRow {
  id: string; // UUIDv4
  gameSlug: string;
  /** Non-PII pool title (e.g., "Saturday Pool #12"). */
  title: string;
  tickets: TicketInput[];
  totalCost: number;
  currency: string;
  seats: SyndicateSeat[];
  createdAt: string;
  updatedAt: string;
}

export interface DatasetRow {
  gameSlug: string;
  latestContestId: number;
  latestDrawDate: string;
  sha256: string;
  source: 'bundled-static' | 'remote-snapshot' | 'user-import';
  syncedAt: string;
  /** Full canonical draw history stored locally for offline worker hydration. */
  history: DrawHistoryV1;
  /** Optional cached trimmed analysis keyed by eraId/window to avoid recomputation on reload. */
  cachedAnalysis?: TrimmedAnalysisResult;
}

export interface SettingRow {
  key:
    | 'theme'
    | 'locale'
    | 'activeGameSlug'
    | 'funBudgetLimit'
    | 'funBudgetPeriod'
    | 'dismissedIosInstallBanner'
    | 'lastVaultExportAt';
  value: string | number | boolean | null;
  updatedAt: string;
}
```

**Monotonic Contest Guard (`datasets.put`):** Before writing a `DatasetRow`, `StorageAdapter.upsertDataset(row, { forceReplace })` **must** check any existing row for `row.gameSlug`. If `existing && row.latestContestId < existing.latestContestId`, reject the write with `MONOTONIC_GUARD_VIOLATION` unless `row.source === 'user-import' && forceReplace === true`.

### 3.3 `VaultExportV1` JSON Schema & TypeScript Interface

Mitigates Safari/iOS 7-day ITP storage eviction by providing a 1-click portable, zero-PII JSON snapshot of all user state.

```ts
export interface VaultExportV1 {
  schemaVersion: 'vault-export.v1';
  exportedAt: string; // ISO-8601 UTC
  appVersion: string;
  /** SHA-256 hex digest of canonical JSON.stringify(payload) for corruption detection. */
  checksumSha256: string;
  payload: {
    presets: PresetRow[];
    tickets: TicketRow[];
    paperTrades: PaperTradeRow[];
    syndicates: SyndicateRow[];
    settings: SettingRow[];
  };
}
```

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://p4lottery.dev/schemas/vault-export.v1.json",
  "title": "VaultExportV1",
  "type": "object",
  "additionalProperties": false,
  "required": ["schemaVersion", "exportedAt", "appVersion", "checksumSha256", "payload"],
  "properties": {
    "schemaVersion": { "const": "vault-export.v1" },
    "exportedAt": { "type": "string", "format": "date-time" },
    "appVersion": { "type": "string", "minLength": 1, "maxLength": 32 },
    "checksumSha256": { "type": "string", "pattern": "^[a-f0-9]{64}$" },
    "payload": {
      "type": "object",
      "additionalProperties": false,
      "required": ["presets", "tickets", "paperTrades", "syndicates", "settings"],
      "properties": {
        "presets": { "type": "array" },
        "tickets": { "type": "array" },
        "paperTrades": { "type": "array" },
        "syndicates": {
          "type": "array",
          "items": {
            "type": "object",
            "additionalProperties": false,
            "required": ["id", "gameSlug", "title", "tickets", "totalCost", "currency", "seats", "createdAt", "updatedAt"],
            "properties": {
              "id": { "type": "string" },
              "gameSlug": { "type": "string", "pattern": "^[a-z]{2}/[a-z0-9-]+$" },
              "title": { "type": "string", "maxLength": 80 },
              "tickets": { "type": "array" },
              "totalCost": { "type": "number", "minimum": 0 },
              "currency": { "type": "string", "pattern": "^[A-Z]{3}$" },
              "seats": {
                "type": "array",
                "items": {
                  "type": "object",
                  "additionalProperties": false,
                  "required": ["slotIndex", "alias", "shares"],
                  "properties": {
                    "slotIndex": { "type": "integer", "minimum": 1 },
                    "alias": { "type": "string", "minLength": 1, "maxLength": 32 },
                    "shares": { "type": "integer", "minimum": 1 }
                  }
                }
              },
              "createdAt": { "type": "string", "format": "date-time" },
              "updatedAt": { "type": "string", "format": "date-time" }
            }
          }
        },
        "settings": { "type": "array" }
      }
    }
  }
}
```

> [!CAUTION]
> **Strict No-PII Enforcement:** `additionalProperties: false` on `VaultExportV1` and `SyndicateRow`/`SyndicateSeat` prevents accidental injection of personal fields (`email`, `phone`, `birthDate`, `cpf`, `ssn`, `fullName`, `address`). Import validation rejects any unknown keys.

### 3.4 Compressed URL-Hash Shareable Ticket-Pack Specification

Enables zero-backend sharing and bookmarkable ticket backup across iOS Safari, desktop browsers, and QR codes.

- **Hash Format:** `#pack=<codec>.<base64url-payload>.<crc32-hex8>`
  - `codec`:
    - `v1z`: UTF-8 JSON compressed with browser-native `CompressionStream('deflate-raw')` and base64url-encoded (no `=` padding).
    - `v1u`: Uncompressed UTF-8 JSON base64url-encoded (fallback when `CompressionStream` is unavailable or payload is `< 120` bytes).
  - `crc32-hex8`: 8-character lowercase hex CRC-32 checksum over the raw UTF-8 JSON bytes prior to compression.
- **Length Budget:** Target `<= 2048` characters total URL length (guarantees compatibility with iOS Safari, messaging apps, and Version-40 QR codes). If a pack exceeds 2048 chars, the UI automatically prompts the user to use `VaultExportV1` JSON download instead.
- **Wire Payload (`UrlPackPayloadV1`):**

```ts
export interface UrlPackPayloadV1 {
  /** Wire version (1). */
  v: 1;
  /** Canonical game slug (e.g., "br/mega-sena"). */
  g: string;
  /** Compact ticket array: [mainNumbers, bonusMap?, categoricalMap?]. */
  t: Array<
    | [number[]]
    | [number[], Record<string, number[]>]
    | [number[], Record<string, number[]>, Record<string, string[]>]
  >;
  /** Optional anonymous syndicate split metadata: [totalShares, totalCost]. */
  s?: [number, number];
}
```

---

## 4. Compact Covering Design Table Schema (`CoveringDesignV1`)

Static JSON tables compiled at build time from MIT-licensed `WynandVStaden/covering-design-records` covering standard designs $C(v,k,t)$ (where $m=t$) and lottery coverings $L(v,k,t,m)$ (where $m \ge t$).

### 4.1 TypeScript Interfaces

```ts
export interface CoveringDesignParams {
  /** Pool size chosen by the player (v). */
  v: number;
  /** Numbers per generated ticket/block (k). */
  k: number;
  /** Guaranteed minimum matches on at least one ticket (t). */
  t: number;
  /** Condition: minimum winning numbers that must fall within the player's v-pool (m >= t). */
  m: number;
}

export interface CoveringDesignV1 {
  schemaVersion: 'covering-design.v1';
  /** Canonical ID: "L-<v>-<k>-<t>-<m>" (or "C-<v>-<k>-<t>" when m === t). */
  id: string;
  params: CoveringDesignParams;
  /** Number of tickets/blocks in this covering design (b). */
  blockCount: number;
  /** Equivalent full-wheel ticket count C(v, k). */
  fullWheelCount: number;
  /** Fractional cost reduction vs. full wheel: 1 - (blockCount / fullWheelCount). */
  savingsRatio: number;
  source: {
    repository: 'WynandVStaden/covering-design-records';
    license: 'MIT';
    recordPath: string;
    upstreamCommit: string;
  };
  /**
   * 1-indexed canonical positions in [1..v].
   * Each block is sorted ascending; blocks array is lexicographically sorted.
   * Instantiation maps position p -> sortedSelectedNumbers[p - 1].
   */
  blocks: number[][];
  verification: {
    verified: boolean;
    method: 'exhaustive' | 'sampled';
    verifiedAt: string; // ISO-8601 UTC
    sampleCount: number | null;
    /** SHA-256 hex digest of JSON.stringify(blocks). */
    checksumSha256: string;
  };
  conditionalGuarantee: {
    /** i18n key explaining the exact conditional guarantee (never unconditional win claim). */
    guaranteeKey: string;
    minHitsInPool: number; // m
    guaranteedTier: number; // t
    /** Minimum number of blocks guaranteed to hit >= t when m numbers fall in the v-pool. */
    minimumWinningBlocks: number;
    /** Exact conditional coverage ratio at m hits (1.0 for 100% covering designs). */
    coverageProbabilityAtM: number;
  };
}

export interface CoveringDesignIndexV1 {
  schemaVersion: 'covering-design-index.v1';
  generatedAt: string;
  designs: Array<{
    id: string;
    params: CoveringDesignParams;
    blockCount: number;
    savingsRatio: number;
    /** Relative static asset path served under /data/wheels/<id>.json. */
    assetPath: string;
    bytes: number;
  }>;
}
```

### 4.2 `CoveringDesignV1` JSON Schema (Draft 2020-12)

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://p4lottery.dev/schemas/covering-design.v1.json",
  "title": "CoveringDesignV1",
  "type": "object",
  "additionalProperties": false,
  "required": [
    "schemaVersion",
    "id",
    "params",
    "blockCount",
    "fullWheelCount",
    "savingsRatio",
    "source",
    "blocks",
    "verification",
    "conditionalGuarantee"
  ],
  "properties": {
    "schemaVersion": { "const": "covering-design.v1" },
    "id": { "type": "string", "pattern": "^[CL]-[0-9]+-[0-9]+-[0-9]+(-[0-9]+)?$" },
    "params": {
      "type": "object",
      "additionalProperties": false,
      "required": ["v", "k", "t", "m"],
      "properties": {
        "v": { "type": "integer", "minimum": 2 },
        "k": { "type": "integer", "minimum": 1 },
        "t": { "type": "integer", "minimum": 1 },
        "m": { "type": "integer", "minimum": 1 }
      }
    },
    "blockCount": { "type": "integer", "minimum": 1 },
    "fullWheelCount": { "type": "integer", "minimum": 1 },
    "savingsRatio": { "type": "number", "minimum": 0, "maximum": 1 },
    "source": {
      "type": "object",
      "additionalProperties": false,
      "required": ["repository", "license", "recordPath", "upstreamCommit"],
      "properties": {
        "repository": { "const": "WynandVStaden/covering-design-records" },
        "license": { "const": "MIT" },
        "recordPath": { "type": "string", "minLength": 1 },
        "upstreamCommit": { "type": "string", "pattern": "^[a-f0-9]{7,40}$" }
      }
    },
    "blocks": {
      "type": "array",
      "minItems": 1,
      "items": {
        "type": "array",
        "minItems": 1,
        "items": { "type": "integer", "minimum": 1 }
      }
    },
    "verification": {
      "type": "object",
      "additionalProperties": false,
      "required": ["verified", "method", "verifiedAt", "sampleCount", "checksumSha256"],
      "properties": {
        "verified": { "type": "boolean" },
        "method": { "enum": ["exhaustive", "sampled"] },
        "verifiedAt": { "type": "string", "format": "date-time" },
        "sampleCount": { "type": ["integer", "null"], "minimum": 1 },
        "checksumSha256": { "type": "string", "pattern": "^[a-f0-9]{64}$" }
      }
    },
    "conditionalGuarantee": {
      "type": "object",
      "additionalProperties": false,
      "required": ["guaranteeKey", "minHitsInPool", "guaranteedTier", "minimumWinningBlocks", "coverageProbabilityAtM"],
      "properties": {
        "guaranteeKey": { "type": "string", "minLength": 1 },
        "minHitsInPool": { "type": "integer", "minimum": 1 },
        "guaranteedTier": { "type": "integer", "minimum": 1 },
        "minimumWinningBlocks": { "type": "integer", "minimum": 1 },
        "coverageProbabilityAtM": { "type": "number", "minimum": 0, "maximum": 1 }
      }
    }
  }
}
```

---

## 5. Static Draw Feed & Pre-Lock Probe Schemas

### 5.1 `DrawHistoryV1` TypeScript Interfaces & JSON Schema

Consumed from the single-commit orphan `data` branch / GitHub Release asset at SSG build time and optionally refreshed or overridden via client-side CSV/JSON import.

```ts
export interface DrawRecordV1 {
  /** Strictly increasing official contest / draw number. */
  contestId: number;
  /** ISO-8601 draw date (YYYY-MM-DD). */
  date: string;
  /**
   * Array of sorted main-pool draws for this contest.
   * Length === rules.drawsPerEvent (1 for standard games, 2 for Dupla Sena).
   */
  subDraws: number[][];
  /** Bonus-pool results keyed by BonusPoolSpec.id (empty object if none). */
  bonus: Record<string, number[]>;
  /** Optional categorical results keyed by CategoricalPoolSpec.id. */
  categorical?: Record<string, string[]>;
  /** Optional MatrixEraSpec.id matched at export time. */
  eraId?: string;
}

export interface DrawHistoryV1 {
  schemaVersion: 'draw-history.v1';
  gameSlug: string;
  jurisdiction: string;
  source: {
    tier: 'tier-1-open-data' | 'p4lottery-cli-export' | 'user-import';
    provider: string;
    /** Reference identifier (never contains API keys or credentials). */
    endpointRef: string;
    license: string;
  };
  freshness: {
    lastSyncedAt: string; // ISO-8601 UTC
    latestContestId: number;
    latestDrawDate: string; // YYYY-MM-DD
    totalDraws: number;
    /** Threshold after which the UI freshness badge transitions to warning state. */
    staleThresholdDays: number;
  };
  integrity: {
    /** SHA-256 hex digest of canonical JSON.stringify(draws). */
    sha256: string;
    /** True iff draws[] is strictly ascending by contestId with zero duplicates. */
    monotonicVerified: boolean;
    minContestId: number;
    maxContestId: number;
    /** Count of missing contest IDs between minContestId and maxContestId (0 if contiguous). */
    gapCount: number;
  };
  /** Ordered strictly ascending by contestId. */
  draws: DrawRecordV1[];
}
```

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://p4lottery.dev/schemas/draw-history.v1.json",
  "title": "DrawHistoryV1",
  "type": "object",
  "additionalProperties": false,
  "required": ["schemaVersion", "gameSlug", "jurisdiction", "source", "freshness", "integrity", "draws"],
  "properties": {
    "schemaVersion": { "const": "draw-history.v1" },
    "gameSlug": { "type": "string", "pattern": "^[a-z]{2}/[a-z0-9-]+$" },
    "jurisdiction": { "type": "string", "pattern": "^[a-z]{2}$" },
    "source": {
      "type": "object",
      "additionalProperties": false,
      "required": ["tier", "provider", "endpointRef", "license"],
      "properties": {
        "tier": { "enum": ["tier-1-open-data", "p4lottery-cli-export", "user-import"] },
        "provider": { "type": "string", "minLength": 1 },
        "endpointRef": { "type": "string", "minLength": 1 },
        "license": { "type": "string", "minLength": 1 }
      }
    },
    "freshness": {
      "type": "object",
      "additionalProperties": false,
      "required": ["lastSyncedAt", "latestContestId", "latestDrawDate", "totalDraws", "staleThresholdDays"],
      "properties": {
        "lastSyncedAt": { "type": "string", "format": "date-time" },
        "latestContestId": { "type": "integer", "minimum": 1 },
        "latestDrawDate": { "type": "string", "format": "date" },
        "totalDraws": { "type": "integer", "minimum": 0 },
        "staleThresholdDays": { "type": "integer", "minimum": 1 }
      }
    },
    "integrity": {
      "type": "object",
      "additionalProperties": false,
      "required": ["sha256", "monotonicVerified", "minContestId", "maxContestId", "gapCount"],
      "properties": {
        "sha256": { "type": "string", "pattern": "^[a-f0-9]{64}$" },
        "monotonicVerified": { "type": "boolean" },
        "minContestId": { "type": "integer", "minimum": 1 },
        "maxContestId": { "type": "integer", "minimum": 1 },
        "gapCount": { "type": "integer", "minimum": 0 }
      }
    },
    "draws": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": ["contestId", "date", "subDraws", "bonus"],
        "properties": {
          "contestId": { "type": "integer", "minimum": 1 },
          "date": { "type": "string", "format": "date" },
          "subDraws": {
            "type": "array",
            "minItems": 1,
            "items": {
              "type": "array",
              "minItems": 1,
              "items": { "type": "integer", "minimum": 0 }
            }
          },
          "bonus": {
            "type": "object",
            "additionalProperties": {
              "type": "array",
              "items": { "type": "integer", "minimum": 0 }
            }
          },
          "categorical": {
            "type": "object",
            "additionalProperties": {
              "type": "array",
              "items": { "type": "string", "minLength": 1 }
            }
          },
          "eraId": { "type": "string" }
        }
      }
    }
  }
}
```

**Monotonic Contest Guard Rules:**
1. Every `draws[i].contestId` must strictly satisfy `draws[i].contestId > draws[i - 1].contestId`.
2. `integrity.maxContestId === freshness.latestContestId === draws[draws.length - 1].contestId`.
3. CI build scripts and client `StorageAdapter` reject any automated update whose `latestContestId < previousLatestContestId` to prevent upstream cache-rollback corruption.

### 5.2 `FeedProbeReportV1` (GitHub Actions Pre-Lock Gate)

Executed on a GitHub Actions runner before locking automated sync endpoints to detect Akamai/Cloudflare WAF blocks (`HTTP 403`) from datacenter IPs.

```ts
export type ProbeVerdict = 'LOCKED_AUTOMATED' | 'MANUAL_IMPORT_ONLY' | 'DEGRADED';

export interface FeedProbeEndpointResult {
  gameSlug: string;
  provider: string;
  url: string;
  httpStatus: number | null;
  latencyMs: number | null;
  wafBlocked: boolean;
  /** Optional detected WAF signature (e.g., "cloudflare-403", "akamai-ghost", "timeout"). */
  wafSignature: string | null;
  parseValid: boolean;
  latestContestId: number | null;
  latestDrawDate: string | null;
  verdict: ProbeVerdict;
  notes: string;
}

export interface FeedProbeReportV1 {
  schemaVersion: 'feed-probe-report.v1';
  runId: string;
  probedAt: string; // ISO-8601 UTC
  runnerOs: string;
  summary: {
    totalProbed: number;
    lockedAutomated: number;
    manualImportOnly: number;
    degraded: number;
  };
  endpoints: FeedProbeEndpointResult[];
}
```

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "https://p4lottery.dev/schemas/feed-probe-report.v1.json",
  "title": "FeedProbeReportV1",
  "type": "object",
  "additionalProperties": false,
  "required": ["schemaVersion", "runId", "probedAt", "runnerOs", "summary", "endpoints"],
  "properties": {
    "schemaVersion": { "const": "feed-probe-report.v1" },
    "runId": { "type": "string", "minLength": 1 },
    "probedAt": { "type": "string", "format": "date-time" },
    "runnerOs": { "type": "string", "minLength": 1 },
    "summary": {
      "type": "object",
      "additionalProperties": false,
      "required": ["totalProbed", "lockedAutomated", "manualImportOnly", "degraded"],
      "properties": {
        "totalProbed": { "type": "integer", "minimum": 0 },
        "lockedAutomated": { "type": "integer", "minimum": 0 },
        "manualImportOnly": { "type": "integer", "minimum": 0 },
        "degraded": { "type": "integer", "minimum": 0 }
      }
    },
    "endpoints": {
      "type": "array",
      "items": {
        "type": "object",
        "additionalProperties": false,
        "required": [
          "gameSlug",
          "provider",
          "url",
          "httpStatus",
          "latencyMs",
          "wafBlocked",
          "wafSignature",
          "parseValid",
          "latestContestId",
          "latestDrawDate",
          "verdict",
          "notes"
        ],
        "properties": {
          "gameSlug": { "type": "string", "pattern": "^[a-z]{2}/[a-z0-9-]+$" },
          "provider": { "type": "string", "minLength": 1 },
          "url": { "type": "string", "format": "uri" },
          "httpStatus": { "type": ["integer", "null"] },
          "latencyMs": { "type": ["number", "null"], "minimum": 0 },
          "wafBlocked": { "type": "boolean" },
          "wafSignature": { "type": ["string", "null"] },
          "parseValid": { "type": "boolean" },
          "latestContestId": { "type": ["integer", "null"], "minimum": 1 },
          "latestDrawDate": { "type": ["string", "null"], "format": "date" },
          "verdict": { "enum": ["LOCKED_AUTOMATED", "MANUAL_IMPORT_ONLY", "DEGRADED"] },
          "notes": { "type": "string" }
        }
      }
    }
  }
}
```
