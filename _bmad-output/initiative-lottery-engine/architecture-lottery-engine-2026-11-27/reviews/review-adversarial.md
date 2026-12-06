---
reviewer: adversarial-divergence
target: ../architecture-lottery-engine-2026-11-27.md
date: '2026-11-28'
verdict: NEEDS FIXES
summary:
  critical: 3
  high: 4
  medium: 4
  low: 2
---

# Adversarial Divergence Review — `lottery-analytics-web-pwa`

**Target Spine:** [ARCHITECTURE-SPINE.md](../architecture-lottery-engine-2026-11-27.md)
**Verdict:** **NEEDS FIXES**
**Counts:** 3 Critical · 4 High · 4 Medium · 2 Low

Every finding below constructs a concrete pair of downstream units (**Unit A** vs. **Unit B**) that each obey every AD and Consistency Convention in `ARCHITECTURE-SPINE.md` to the letter yet still fail when integrated. Each finding includes an exact AD patch to close the hole at spine altitude.

---

## Critical Findings

### C-1 — Split Ownership of Draw Hydration, Caching & Same-Game Revision Fencing

- **Adversarial Unit Pair:**
  - **Unit A (`CAP-1` / `web/src/storage/` — Ingestion & CSV/JSON Override):** Stores fetched draw snapshots and user CSV/JSON overrides in Dexie `games`, expecting the Worker to read `games` from IndexedDB (or fetch `/data/<game>.json`) during `INIT`.
  - **Unit B (`CAP-2`, `CAP-5` / `web/src/worker/` — Compute Worker):** Keeps the Worker Dexie-free and fetch-free (so main-thread fallback and unit tests run identically), expecting UI to pass `draws[]` inside `INIT` via `postMessage` and caching them in Worker RAM per `gameSlug`.
- **Failure Mode:**
  1. **Startup / Override Breakage:** Unit A and Unit B disagree on the `INIT` payload shape (`{ gameSlug, dataUrl }` vs. `{ gameSlug, rules, draws }`). Even if both agree on pushing `draws[]`, `AD-7` only mandates `trimAnalysis()` on *worker→main* responses, not *main→worker* requests — repeatedly sending raw draw arrays on `ANALYZE`/`BACKTEST` triggers iOS Safari Jetsam.
  2. **Same-Game Race Condition:** `AD-2` discards responses only when `gameSlug` mismatches the active game. If a user imports a custom CSV (overriding the monotonic guard per `AD-6`) while an `ANALYZE` or `BACKTEST` job for the **same** `gameSlug` is still in flight, the stale response passes the `gameSlug` check and overwrites Dexie `analyses` with pre-import metrics.
- **Root Hole:** `AD-2`, `AD-7`, and Consistency Conventions do not name the single draw-hydration owner or require dataset-revision fencing.
- **Exact AD Patch:**
  - **Tighten `AD-2`:** Add: *"Every RPC request and response carries `(jobId, gameSlug, datasetRevision)`; responses whose `gameSlug` or `datasetRevision` mismatches the active dataset are discarded. `web/src/storage/` is the sole loader of draw snapshots and CSV/JSON overrides; draws transfer to the Worker once per `(gameSlug, datasetRevision)` via `INIT` (using compact typed arrays / Transferables where supported) and are never re-sent on `ANALYZE`/`BACKTEST`/`MONTE_CARLO`."*
  - **Tighten `AD-7`:** Add: *"Dexie `analyses` cache keys include `(gameSlug, datasetRevision)` and are invalidated whenever a newer snapshot or user CSV/JSON override bumps `datasetRevision`."*

---

### C-2 — Cross-Archetype Data Shape, Bitset Indexing & `matrixEras[]` Scoping Clash

- **Adversarial Unit Pair:**
  - **Unit A (`CAP-3`, `CAP-8` / Generator & `UrlPackPayloadV1`):** Models tickets/draws as `{ main: number[], bonus?: number[], category?: string }`, encodes `BigInt` bitsets using raw ball value (`1n << BigInt(n)`), and filters historical stats to the **active** `matrixEra`.
  - **Unit B (`CAP-2`, `CAP-5` / Analytics, `EVER_WON` & Backtester):** Models draws as `{ pools: number[][] }`, encodes `Uint32Array` bitsets using 0-offset indexing (`n - pool.minNumber`), models `br/dupla-sena` (2 draws per contest) as two separate rows sharing the same `contestId`, and scans **all** `matrixEras[]` uniformly.
- **Failure Mode:**
  1. **Bitset Off-by-One on 0-Indexed vs. 1-Indexed Games:** Value-based vs. offset-normalized bit positions silently corrupt `br/lotomania` (`00–99`) or shift `br/mega-sena` (`1–60`) by 1 bit across module boundaries.
  2. **Monotonic Guard Self-Rejection on Multi-Draw Games:** `AD-6`'s monotonic `contestId` guard rejects Draw 2 of every `br/dupla-sena` contest if Unit B stores 2 rows per `contestId`.
  3. **Era Overflow Crash & Parity Drift:** Scanning pre-2015 `us/powerball` draws (where bonus balls reached `35`) against the current `DrawRulesV1` bonus pool (`1–26`) causes out-of-bounds bitset indexing or wrong prize-tier matching, and silently breaks Python-vs-TS parity (`AD-3`).
- **Root Hole:** `AD-3` mandates 6 archetypes and `matrixEras[]` but leaves the canonical draw/ticket shape, bitset offset rule, multi-draw nesting, and era-scoping defaults unspecified.
- **Exact AD Patch:**
  - **Tighten `AD-3`:** Add: *"Canonical JSON contracts represent every contest as a single monotonic `contestId` record containing `draws: DrawOutcome[]` (length 1 for single-draw, $\ge 2$ for multi-draw like `br/dupla-sena`), where each outcome and ticket uses ordered `pools: number[][]` plus optional `attributes: Record<string, string | number>` for categorical pools. Hot-path `BigInt`/`Uint32Array` bitsets always index by 0-based pool offset (`value - pool.minNumber`). Analytics, filters, and heatmaps default to `eraScope: 'active'` (current `matrixEra`), while `EVER_WON` and multi-era backtests evaluate each historical draw against its own `matrixEra` ruleset."*

---

### C-3 — SSG Pre-Rendered HTML vs. Client Hydration Mismatch (`?view=`, Theme, `#hash`) & GitHub Pages Base Path

- **Adversarial Unit Pair:**
  - **Unit A (`CAP-7` / `web/src/ssg/` — Vite 8 SSG Builder):** Pre-renders `/<locale>/<game>/index.html` with `dashboard` as the static HTML body and emits root-relative links `/<locale>/<game>/` and `/data/...` (following `AD-5` literally).
  - **Unit B (`CAP-9` / `web/src/ui/` — Shell, Deep-Link Router & Theme):** Calls `ReactDOM.hydrateRoot()` while reading `?view=wheels` synchronously on initial render, and loads the persisted Light/Dark theme override asynchronously from Dexie `settings` (following `AD-7` literally) — OR injects a rogue `localStorage` script that diverges from Dexie `settings`.
- **Failure Mode:**
  1. **React 19 Hydration Crash on Every Deep Link:** Opening `/en-US/us-powerball/?view=wheels` loads pre-rendered `dashboard` HTML, while client initial render outputs `wheels` → hydration mismatch warning/forced client re-render and layout jump.
  2. **Theme FOUC or Dual-Owner Drift:** Async Dexie theme lookup flashes the wrong theme on every reload; ad-hoc `localStorage` bypasses `web/src/storage/` (`AD-7`) and drifts on Vault import.
  3. **GitHub Pages Project-Site 404s:** Without a custom domain, GitHub Pages serves the site under `/<repo>/` (e.g., `/lottery/en-US/us-powerball/`). Root-relative `/en-US/...` and `/data/...` paths pass local `vite dev` but 404 in production Pages.
- **Root Hole:** `AD-5`, `AD-7`, and `AD-10` do not specify `BASE_URL` prefixing, SSG-to-client `?view=` hydration boundaries, or synchronous pre-paint theme bootstrapping.
- **Exact AD Patch:**
  - **Tighten `AD-5`:** Add: *"All internal route links, `<link rel="alternate" hreflang>`, canonical URLs, PWA `start_url`/`scope`, and static data fetches resolve relative to Vite's `import.meta.env.BASE_URL` (supporting both root custom domains and `/<repo>/` GitHub Pages project paths). Pre-rendered SSG HTML hydrates deterministically on the default `dashboard` shell before activating non-default `?view=<tool>` or `#hash` overlays (or mounts the dynamic tool pane inside a client-only hydration boundary) so deep links never trigger React hydration mismatches."*
  - **Tighten `AD-7` & `AD-10`:** Add: *"To prevent Light/Dark theme FOUC without violating single-facade persistence, `web/src/storage/` mirrors the resolved theme token to a single `localStorage` key (`p4_theme`) on every `settings` write/Vault import, read once by an inline pre-paint `<script>` in the SSG HTML shell."*

---

## High Findings

### H-1 — Dual Game-Slug Format Leakage (`<cc>/<game>` vs. `<cc>-<game>`)

- **Adversarial Unit Pair:**
  - **Unit A (`CAP-7`, `CAP-8` / Router, Static Data & URL-Hash):** Uses the URL path format `us-powerball` / `br-mega-sena` as the key for static JSON paths, Dexie `games`, and `UrlPackPayloadV1`.
  - **Unit B (`CAP-1`, `CAP-2` / Worker RPC & Vault):** Uses the `DrawRulesV1` format `us/powerball` / `br/mega-sena` in Worker RPC `gameSlug` and `VaultExportV1`.
- **Failure Mode:** `AD-2`'s mismatched-`gameSlug` guard compares `'us/powerball' !== 'us-powerball'` and silently discards **100% of worker responses**. Worse, naive reverse conversion (`slug.replaceAll('-', '/')`) turns `br-mega-sena` into `br/mega/sena`.
- **Root Hole:** Consistency Conventions define two slug formats without declaring which format is canonical across Storage, Worker RPC, Vault, URL-hash, and `public/data/`.
- **Exact AD Patch:**
  - **Tighten Consistency Conventions (Naming):** Add: *"`<cc>/<game>` is the sole canonical internal key across `DrawRulesV1`, Worker RPC (`gameSlug`), Dexie stores, `VaultExportV1`, and `UrlPackPayloadV1`. `<cc>-<game>` is restricted strictly to URL path segments and flat filenames under `web/public/data/`, converted exclusively via a shared `toUrlSlug()` / `fromUrlSlug()` utility in `web/src/contracts/` (matching against the registered adapter list rather than blind regex replacement)."*

---

### H-2 — PWA Service Worker Cache Staleness vs. Daily Draw Freshness & GitHub Release CORS Trap

- **Adversarial Unit Pair:**
  - **Unit A (`CAP-8` / `vite-plugin-pwa` Config):** Precaches `web/public/data/**` (or applies `CacheFirst`) for offline resilience.
  - **Unit B (`CAP-1` / Draw Sync Client):** Fetches daily draw updates at runtime from a GitHub Release asset (per `AD-6`: *"orphan `data` branch or Release asset"*).
- **Failure Mode:**
  1. **CORS Block in All Browsers:** GitHub Release download URLs redirect to `objects.githubusercontent.com` without permissive browser CORS headers — client-side `fetch()` fails in production.
  2. **Stale Draw Lock-In:** If `vite-plugin-pwa` precaches or `CacheFirst`-caches draw JSONs, returning users remain stuck on old draws after daily deploys, contradicting `AD-6`'s "Last Synced Draw" freshness guarantee.
- **Root Hole:** `AD-6` conflates CI-time data storage with runtime client fetch endpoints and leaves Workbox cache strategies per asset class unspecified.
- **Exact AD Patch:**
  - **Tighten `AD-6`:** Clarify: *"The orphan `data` branch or Release asset is a CI-time snapshot store ingested into `web/public/data/` during the Pages build (never browser-fetched directly from GitHub Releases). `vite-plugin-pwa` must separate caching tiers: precache app shell + `DrawRulesV1`; `NetworkFirst` (falling back to cache/Dexie) for mutable draw snapshots; `CacheFirst` for immutable versioned `CoveringDesignV1` wheel tables."*

---

### H-3 — Worker Macrotask `CANCEL` Starvation & Concurrency Policy Mismatch

- **Adversarial Unit Pair:**
  - **Unit A (`CAP-2`, `CAP-5` / `web/src/engine/` Loops):** Yields cooperatively every ~40 ms using `await Promise.resolve()` (microtask) and executes requests strictly FIFO.
  - **Unit B (`CAP-3`, `CAP-5` / `web/src/ui/` Interactive Controls):** Fires `RANK` on filter-slider drags and sends `{ type: 'CANCEL', jobId }` when the user cancels a Monte Carlo run or adjusts a slider.
- **Failure Mode:**
  1. **Uncancellable Loops:** Microtask yields never return control to the Worker's macrotask event loop, so incoming `CANCEL` `postMessage` frames sit unprocessed until the entire loop finishes.
  2. **Queue Backlog vs. Unintended Cancellation:** Without a concurrency policy, slider drags either pile up 20 stale `RANK` jobs in FIFO order or cancel an unrelated background `ANALYZE` job.
- **Root Hole:** `AD-2` requires ~40 ms cooperative yielding and `CANCEL` messages without mandating macrotask yields or per-job-type superseding rules.
- **Exact AD Patch:**
  - **Tighten `AD-2`:** Add: *"Cooperative yields every `~40 ms` MUST yield to the macrotask queue (`setTimeout(resolve, 0)` or `MessageChannel`) so incoming `CANCEL` messages are serviced promptly. Interactive requests (`RANK`, `GENERATE`) use latest-wins superseding per operation type (auto-cancelling prior in-flight jobs of the same type), while long jobs (`BACKTEST`, `MONTE_CARLO`, `WHEEL`) cancel explicitly by `jobId` or on `gameSlug` change."*

---

### H-4 — Covering Wheel Index Base, Multi-Pool Attachment & Missing-Design Contract (`AD-4`)

- **Adversarial Unit Pair:**
  - **Unit A (`CAP-4` / `web/scripts/` Wheel Compiler):** Emits raw 1-based indices `1..v` directly from `covering-design-records` and compiles only available $(v,k,t,m)$ tuples (which do not cover high-$k$ games like `br/lotomania` $k=50$).
  - **Unit B (`CAP-4`, `CAP-3` / `web/src/engine/` & UI):** Indexes `selectedNumbers[idx]` assuming 0-based `0..v-1`, expects `WHEEL` to output complete multi-pool tickets for `us/powerball`, and has no defined error/fallback state when a verified table does not exist.
- **Failure Mode:** Off-by-one `undefined` ball values on every generated wheel ticket, missing bonus balls on `us/powerball`, and unhandled runtime crashes on `br/lotomania` or unsupported $(v,k,t,m)$ presets.
- **Root Hole:** `AD-4` forbids unverified random closures but omits the `CoveringDesignV1` index base, multi-pool attachment rule, and unavailable-design contract.
- **Exact AD Patch:**
  - **Tighten `AD-4`:** Add: *"`CoveringDesignV1` stores 0-based block indices (`0..v-1`) mapping into the sorted user selection of the primary pool. For multi-pool/categorical games, `WHEEL` covers the primary pool and attaches secondary/categorical picks via an explicit user-selected strategy (`fixed`, `round-robin`, or `cartesian`). When no verified design exists for a requested `(v, k, t, m)` tuple, the UI disables unsupported presets and the Worker returns a recoverable `RpcError` (`code: 'WHEEL_DESIGN_UNAVAILABLE'`) rather than substituting an unverified closure."*

---

## Medium Findings

### M-1 — `VaultExportV1` Import Semantics (Replace vs. Merge) & Multi-Tab Dexie Divergence

- **Adversarial Unit Pair:**
  - **Unit A (`CAP-8` / Vault Importer):** Implements import as `db.presets.clear()` + `bulkPut()`, wiping user presets created on another device or open tab.
  - **Unit B (`CAP-6` / Syndicate & Paper-Trade Persistence):** Assumes additive upsert by UUID and holds local React state that becomes stale when another tab imports a Vault or changes `settings`.
- **Root Hole:** `AD-7` defines the Vault store scope (`presets`, `settings`) but omits merge/conflict semantics and multi-tab synchronization.
- **Exact AD Patch:**
  - **Tighten `AD-7`:** Add: *"Vault import defaults to non-destructive `merge` (upsert by stable UUID using `updatedAt` last-write-wins), with explicit user-confirmed `replace` mode; `web/src/storage/` broadcasts mutation events via `BroadcastChannel` (with graceful no-op fallback) so open tabs refresh `presets`/`settings`."*

---

### M-2 — Python-vs-TS Parity Scope for Stochastic Workloads & BigInt Combinatorics (`AD-3`)

- **Adversarial Unit Pair:**
  - **Unit A (`web/scripts/` Parity Fixture Exporter):** Exports golden-master fixtures for `MONTE_CARLO` / `GENERATE` using Python's `random.Random(seed)` (MT19937) and exact Python `math.comb(100, 20)`.
  - **Unit B (`web/src/engine/` TS Math & Monte Carlo):** Uses JS `Mulberry32` for Monte Carlo and IEEE-754 `number` factorials for combinatorics (overflowing `Number.MAX_SAFE_INTEGER` on `br/lotomania` $\binom{100}{20} \approx 5.35 \times 10^{20}$).
- **Root Hole:** `AD-3` applies a single `<= 1e-9` parity tolerance without distinguishing deterministic vs. stochastic workloads or mandating `BigInt`/log-space combinatorics.
- **Exact AD Patch:**
  - **Tighten `AD-3`:** Add: *"Exact `<= 1e-9` golden-master parity applies to deterministic pipelines (`ANALYZE`, `RANK`, `EVER_WON`, deterministic `BACKTEST`, and hypergeometric odds, which must use `BigInt` or log-gamma combinatorics to avoid `Number.MAX_SAFE_INTEGER` overflow on games like `br/lotomania`). Stochastic pipelines (`GENERATE`, `MONTE_CARLO`) validate parity via either a shared deterministic PRNG algorithm (e.g., `SplitMix64`) or bounded statistical convergence tolerances."*

---

### M-3 — `AD-8` Zero-PII Stripping vs. `CAP-6` Syndicate Sheet Participant Labels

- **Adversarial Unit Pair:**
  - **Unit A (`CAP-6` / Syndicate Sheet UI & A4 Print):** Stores participant names/emails (`{ name, email, shares }`) inside `presets` for A4 syndicate tracking.
  - **Unit B (`CAP-8` / Vault PII Guard):** Strips or rejects any record containing `name`/`email` fields during `VaultExportV1` serialization to satisfy `AD-8`.
- **Root Hole:** `AD-7` includes syndicate sheets in `VaultExportV1` while `AD-8` forbids PII in Vault exports without defining the syndicate schema boundary.
- **Exact AD Patch:**
  - **Tighten `AD-8`:** Add: *"`VaultExportV1` and `UrlPackPayloadV1` enforce a strict schema allowlist (no `fullName`, `email`, `phone`, `birthDate`, or government ID fields). Syndicate sheets store only short non-PII alias labels (e.g., `Seat 1`, `Member A`) paired with an inline no-PII reminder."*

---

### M-4 — `UrlPackPayloadV1` Hash Framing, Landing View & Size Limit

- **Adversarial Unit Pair:**
  - **Unit A (`CAP-8` / Shareable Pack Encoder):** Encodes a 300-ticket wheeled pack into `#pack=<base64url>` without `?view=`, producing a ~12 KB URL that truncates in messaging apps and browsers.
  - **Unit B (`CAP-7`, `CAP-3` / Route Consumer):** Parses `#v1=<lz>` only when `?view=vault` is active, silently ignoring `#pack=...` on the default `dashboard` route.
- **Root Hole:** `AD-5` and `AD-7` reserve `window.location.hash` for `UrlPackPayloadV1` without pinning the hash prefix, target view handling, or maximum URL size.
- **Exact AD Patch:**
  - **Tighten `AD-5` / `AD-7`:** Add: *"`UrlPackPayloadV1` hashes use the canonical `#v1=<base64url>` prefix, are decoded globally on any `/<locale>/<game>/` route via a non-destructive import banner/drawer, and enforce a `<= 4 KB` encoded cap (automatically prompting Vault JSON download when exceeded)."*

---

## Low Findings

### L-1 — `AD-11` Missing `[ADOPTED]` Status Tag & Chart Prop Formatting Contract

- **Adversarial Unit Pair:**
  - **Unit A (`web/src/ui/` Chart Primitives):** Accepts raw numeric/ISO-date series and formats both `<svg>` labels and `View Data Table` cells via `Intl`.
  - **Unit B (`CAP-2`/`CAP-5` Views):** Passes pre-formatted localized strings, breaking numeric sorting or double-formatting in the data table — and treats `AD-11` as provisional because it lacks `[ADOPTED]`.
- **Exact AD Patch:**
  - **Tighten `AD-11`:** Append `[ADOPTED]` to the heading and add: *"Chart primitives accept raw typed data series plus locale/unit metadata so `<svg>` ticks and `View Data Table` cells share a single `Intl` formatting path and RTL-safe layout."*

---

### L-2 — Main-Thread Fallback Static Import Bundling (`AD-2` vs. `AD-9`)

- **Adversarial Unit Pair:**
  - **Unit A (`web/src/worker/` RPC Client):** Statically imports `web/src/engine/` inside the `catch` fallback branch.
  - **Unit B (`CAP-8` PWA Bundle Budget):** Expects `web/src/engine/` to stay out of the main UI chunk so initial TTI stays fast.
- **Exact AD Patch:**
  - **Tighten `AD-2`:** Add: *"The chunked main-thread fallback loads `web/src/engine/` exclusively via lazy dynamic `import()` when `Worker` construction fails, keeping heavy compute modules out of the initial main-thread bundle."*
