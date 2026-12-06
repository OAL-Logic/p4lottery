---
id: SPEC-lottery-analytics-web-app-arch
parent: ./SPEC.md
type: architecture-companion
status: final
updated: 2026-11-28
---

# Stack & Architecture — Multi-Language Global Lottery Analytics Web App

This companion defines the verified technical stack, dual-mode Web Worker protocol, universal `DrawRulesV1` JSON contract, build-time SSG pipeline, and covering-design bundling for `p4lottery` Web Edition on GitHub Pages, aligned with [`ARCHITECTURE-SPINE.md`](../../planning-artifacts/architecture/architecture-lottery-engine-2026-11-27/ARCHITECTURE-SPINE.md) (`AD-1`–`AD-11`).

## 1. Verified Technology Stack

*Stack versions verified live on `2026-11-28`; next scheduled re-check: `2026-12-28`.*

| Layer | Choice | Version / Basis | Rationale |
|---|---|---|---|
| **Runtime & Package Manager** | Node.js + `npm` | `node >= 22.12.0` (`npm` canonical) | Runtime floor for `i18next@27` and `vite@8` across local dev and CI |
| **Build & Bundler** | Vite (ES modules + SSR/SSG) | `vite@8.4.0` | Native ES-module Web Workers, Vite 8 SSR + `react-dom/server` 56-route prerendering, KB-scale output |
| **UI Runtime & Types** | React + TypeScript | `react` / `react-dom@19.3.1`, `typescript@5.x` (strict) | Componentized UI with deterministic hydration and strict contract typing |
| **i18n & Localization** | `react-i18next` + `i18next` + `Intl` | `react-i18next@18.0.3`, `i18next@27.2.10` | Regional BCP-47 tags (`en-US`, `pt-BR`, `es`, `fr`, `de`), native `Intl.NumberFormat`/`DateTimeFormat`, `<html dir="rtl\|ltr">`, CSS Logical Properties |
| **Local Persistence** | Dexie (IndexedDB) + `Map` fallback | `dexie@4.4.7` | Single `web/src/storage/` facade over 6 stores (`games`, `presets`, `analyses`, `settings`, `cache`, `metadata`), `navigator.storage?.persist?.()`, `p4_theme` mirror, `BroadcastChannel` sync |
| **Offline PWA** | `vite-plugin-pwa` | `vite-plugin-pwa@2.0.0` | Supports `vite ^8.0`; tiered precache/`NetworkFirst`/`CacheFirst` caching + home-screen install to bypass iOS ITP 7-day cap |
| **Worker RPC** | Typed `postMessage` RPC wrapper | Zero-dep (custom) | Locked decision (`AD-2`): drop stale `comlink@4.4.2` in favor of a zero-dep typed `postMessage` wrapper with `(jobId, gameSlug, datasetRevision)` fencing, `~40 ms` macrotask yields, and lazy `import()` fallback |
| **Test & Parity Runner** | Vitest | `vitest@4.x` | Unit, multi-archetype, and Python-vs-TS golden-master parity CI suite |
| **Optional Hot-Loop Accel** | Rust → WASM (opt-in) | Phase 2 (deferred) | Deferred pending profiling; reserved strictly for 1M+ Monte Carlo loops or on-the-fly covering optimization if TS profiles show bottlenecks |
| **Optional ML Lab** | Pyodide (opt-in lazy worker) | `pyodide@314.0.8` (Phase 2) | Planned Phase 2 opt-in "ML Lab" lazy-loaded in an isolated worker; strictly excluded from default page load (`AD-9`) |
| **Visual System & Charts** | CSS Modules + `DESIGN.md` tokens + inline `<svg>` | Authoritative (`AD-10`, `AD-11`) | Adaptive Light (`#FAF4EA`) / Dark (`#15121F`) CSS custom properties (zero CSS-in-JS/Tailwind), self-hosted `.woff2` `Space Grotesk` / `Hanken Grotesk` / `JetBrains Mono` (`tabular-nums`, zero external font CDNs), isolated `@media print`, zero-dep accessible inline `<svg>` charts sharing one `Intl` formatting path + `View Data Table` toggle |

### Repository Layout, Compute Exclusions & CLI/Web Boundary (`AD-1`, `AD-9`)

- **Monorepo Layout (`web/`):** All web application source, build scripts, and parity tests live inside the `p4lottery` monorepo under `web/`, sharing exported `DrawRulesV1` JSON contracts, covering-design build scripts, and the Python-vs-TS golden-master parity CI suite with `engine/`.
- **No Pyodide in Default Bundle (Phase 2 Opt-In ML Lab):** `pyodide@314.0.8` incurs a ~6–10+ MB uncompressed core (plus multi-MB scientific wheels), 2–5s minimal / 5–10+s heavy cold start with no persistent compiled WASM cache across reloads, and a 32-bit 2–4 GB WASM ceiling. Default UX executes 100% in pure TypeScript Web Workers without `SharedArrayBuffer` or `coi-serviceworker`; the planned Phase 2 Pyodide ML Lab loads strictly on explicit user opt-in inside an isolated worker.
- **Single Canonical CLI Boundary:** `./p4lottery` (Python `engine/`) remains the sole CLI utility. `web/` consumes exported JSON contracts and never exposes a competing CLI or embeds desktop Playwright bet-slip dispatch (`scripts/playwright_caixa_universal.py`).

## 2. System Architecture

```mermaid
flowchart LR
  subgraph Build["Build-Time CI (GitHub Actions)"]
    Probe["Live Feed-Availability Probe (FeedProbeReportV1)"] --> Feeds["Verified Open-Data Feeds"]
    P4["p4lottery Python Engine"] -->|"Export DrawRulesV1 + Fixtures"| Parity["CI Parity Test (Python vs TS)"]
    Feeds --> Data["Single-Commit Orphan data Branch"]
    P4 --> Data
    CDR["build-covering-designs.mjs (Verified Covers)"] -->|"0-Based CoveringDesignV1 JSON"| SSG["Vite 8 SSR/SSG Build (web/)"]
    Data -->|"CI-time ingest into web/public/data/"| SSG
    SSG -->|"actions/deploy-pages (retention-days: 1)"| Pages["GitHub Pages (56 Static Routes)"]
  end

  subgraph Browser["Client Browser (Zero-Backend PWA)"]
    Pages --> UI["React 19 + CSS Modules + Inline SVG + Self-Hosted Fonts"]
    Import["User CSV / JSON Import (Validated)"] --> DB["web/src/storage/ (Dexie 4 + Map Fallback)"]
    UI <--> DB
    DB -->|"INIT once per datasetRevision"| Worker["TS Web Worker (Lazy import() Fallback)"]
    UI <-->|"Typed RPC (jobId, gameSlug, datasetRevision)"| Worker
    DB <--> Vault["VaultExportV1 JSON + #v1= URL Pack"]
  end
```

## 3. Dual-Mode Web Worker Protocol & Persistence (`AD-2`, `AD-7`)

Heavy analytics, filtering, wheel generation, and simulations run off the UI thread in a dedicated ES-module Web Worker, with automatic transparent fallback to chunked main-thread execution if `Worker` construction fails.

### Message Contract

Every request and response carries `(jobId, gameSlug, datasetRevision)`. Responses whose `gameSlug` or `datasetRevision` mismatches the active dataset are discarded. Worker→Main responses use discriminated envelopes: `PROGRESS`, `RESULT`, `ERROR` (structured `RpcError`: `{ code, message, recoverable }`), and `CANCELLED`.

| Type | Direction | Purpose |
|---|---|---|
| `INIT` | Main → Worker | Hydrate `DrawRulesV1`, compact typed-array / Transferable draw history snapshot, and optional precomputed `CoveringDesignV1` table once per `(gameSlug, datasetRevision)` |
| `ANALYZE` | Main → Worker | Exact $\chi^2$ uniformity p-values, delay Z-scores, 5-bucket cycles, p10–p90 bands, co-occurrence, spatial heatmap (`eraScope: 'active'` default) |
| `GENERATE` | Main → Worker | Filtered ticket generation (3-state `Variable/Fixed/Excluded` grid, histogram filter bands, deterministic/statistical presets); latest-wins superseding |
| `RANK` | Main → Worker | 4-pillar heuristic adherence scoring (`cycle`, `repetition`, `delay`, `structure`) + per-ticket `reasons[]`/`warnings[]`; latest-wins superseding |
| `EVER_WON` | Main → Worker | 1-click *"Have My Numbers Ever Won?"* full-history scan since Draw #1, evaluating each draw against its own `matrixEra` ruleset |
| `BACKTEST` | Main → Worker | Historical strategy/filter replay across draw archives (per-draw `matrixEra` lookup); cancellable by `jobId` or `gameSlug` change |
| `MONTE_CARLO` | Main → Worker | Honest EV, hit-distribution, and bankroll convergence trials using bounded streaming chunks and `O(1)` running accumulators |
| `WHEEL` | Main → Worker | 0-based `CoveringDesignV1` ($C(v,k,t)$ / $C(v,k,t,m)$) instantiation with secondary/categorical attachment (`fixed`/`round-robin`/`cartesian`), budget reduction, and guarantee simulation |
| `CANCEL` | Main → Worker | Abort active `jobId` cleanly at the next macrotask yield boundary |
| `PROGRESS` / `RESULT` / `ERROR` / `CANCELLED` | Worker → Main | Discriminated streaming telemetry, trimmed results, structured `RpcError`, or cancellation confirmation |

### Worker Resilience & Storage Facade Rules

- **Sole Draw Loader (`web/src/storage/`):** `web/src/storage/` is the sole loader of draw snapshots and CSV/JSON overrides. Draws transfer to the Worker once per `(gameSlug, datasetRevision)` via `INIT` (compact typed arrays / Transferables) and are never re-sent on subsequent compute messages.
- **Cooperative Macrotask Yielding & Cancellation:** Long loops MUST yield to the macrotask queue (`setTimeout(resolve, 0)` or `MessageChannel`) every `~40 ms` so `CANCEL` frames are serviced promptly. Interactive requests (`RANK`, `GENERATE`) use latest-wins superseding per operation type; long jobs (`BACKTEST`, `MONTE_CARLO`, `WHEEL`) cancel by `jobId` or `gameSlug` change.
- **Lazy Main-Thread Fallback Boundary:** When `Worker` construction fails, the chunked main-thread fallback loads `web/src/engine/` via lazy dynamic `import()` so heavy math never bloats the initial UI chunk; UI components never import `web/src/engine/` directly.
- **`trimAnalysis()` & `O(1)` Streaming Monte Carlo:** Strip raw draw-series arrays via `trimAnalysis()` before crossing `postMessage`. Monte Carlo executes with bounded streaming chunk sizes and `O(1)` running accumulators so 100,000 trials complete safely within iOS Jetsam limits (capping above-100k stress runs on constrained devices with an inline notice).
- **Dexie 4 + `Map` Fallback, Vault & Theme Mirror:** All client persistence flows through `web/src/storage/` backed by Dexie 4 (6 stores: `games`, `presets`, `analyses`, `settings`, `cache`, `metadata`) with transparent in-memory `Map` fallback and `navigator.storage?.persist?.()` on init. `analyses` cache keys include `(gameSlug, datasetRevision)` and invalidate on revision bumps. `web/src/storage/` mirrors the resolved theme token to `localStorage['p4_theme']` on `settings`/Vault writes for a single pre-paint inline `<script>` in the SSG shell (zero FOUC). User-authored stores (`presets` + `settings`) define `VaultExportV1`, separated from synced/derived stores; Vault import defaults to non-destructive `merge` (UUID upsert, `updatedAt` LWW) with explicit user-confirmed `replace` mode and `BroadcastChannel` multi-tab sync (graceful no-op fallback). `UrlPackPayloadV1` uses `#v1=<base64url>` with a `<= 4 KB` cap (prompting Vault JSON download when exceeded). Monotonic `contestId` guard rejects regressions unless user CSV/JSON import explicitly overrides.

## 4. Universal `DrawRulesV1` JSON Contract (`AD-3`)

All web calculations operate strictly against `DrawRulesV1` JSON exported from `p4lottery` (`engine/`), banning hardcoded assumptions ($N=60$, $k=6$, 1-based indexing, single draw, fixed cost, or no bonus ball).

```json
{
  "slug": "us/powerball",
  "jurisdiction": "us",
  "displayName": "Powerball",
  "mainPool": { "min": 1, "max": 69, "drawCount": 5, "minPick": 5, "maxPick": 5 },
  "bonusPools": [
    { "id": "powerball", "min": 1, "max": 26, "drawCount": 1, "minPick": 1, "maxPick": 1, "labelKey": "games.powerball.bonus" }
  ],
  "drawsPerEvent": 1,
  "categoricalPools": [],
  "costMultiplier": "binomial",
  "currency": "USD",
  "ticketCost": 2.0,
  "matrixEras": [
    { "id": "era-2015", "effectiveFrom": "2015-10-07", "mainMax": 69, "bonusMax": 26 }
  ]
}
```

- **Canonical Contest & Ticket Representation:** Each contest record uses a single monotonic `contestId` containing `draws: DrawOutcome[]` (length 1 for single-draw, $\ge 2$ for multi-draw like `br/dupla-sena`), where each outcome and ticket uses ordered `pools: number[][]` plus optional `attributes: Record<string, string | number>`.
- **Arbitrary Pool Sizes ($N > 64$) & 0-Based Bitset Offset:** Hot-path `BigInt` or dynamically sized `Uint32Array` bitsets (`Math.ceil((max - min + 1) / 32)`) always index by 0-based pool offset (`value - pool.minNumber`). Supports Quina (`1..80`), Powerball (`1..69 + 1..26`), Mega Millions (`1..70 + 1..25`), and zero-indexed Lotomania (`00..99`, `drawCount: 20`, `minPick: 50`, `maxPick: 50`).
- **Matrix-Era Scoping:** Analytics, filters, and heatmaps default to `eraScope: 'active'` (current `matrixEra`), while `EVER_WON` and multi-era backtests evaluate each draw against its own `matrixEra` ruleset.
- **Canonical Slug Convention:** `<cc>/<game>` (e.g., `us/powerball`) is the sole canonical internal key across `DrawRulesV1`, Worker RPC (`gameSlug`), Dexie stores, `VaultExportV1`, and `UrlPackPayloadV1`. `<cc>-<game>` is restricted strictly to URL path segments and flat filenames under `web/public/data/`, converted exclusively via `toUrlSlug()` / `fromUrlSlug()` in `web/src/contracts/` (matching against the registered adapter list, never blind regex).
- **Python-vs-TS Golden-Master Parity CI & Combinatorics:** CI asserts `<= 1e-9` golden-master parity across `br/mega-sena`, `br/lotofacil`, `us/powerball`, and `br/lotomania` for deterministic pipelines (`ANALYZE`, `RANK`, `EVER_WON`, deterministic `BACKTEST`, and `BigInt`/log-gamma hypergeometric odds preventing `Number.MAX_SAFE_INTEGER` overflow). Stochastic pipelines (`GENERATE`, `MONTE_CARLO`) validate parity via a shared deterministic PRNG (`SplitMix64`) or bounded statistical convergence tolerances.

## 5. Static Pre-Rendering (SSG), Hosting, PWA Caching & Data Pipeline (`AD-4`, `AD-5`, `AD-6`)

- **Vite 8 SSR/SSG Prerenderer (56 Routes):** A zero-extra-framework Vite 8 SSR (`vite build --ssr`) + `react-dom/server` prerender script in `web/src/ssg/` emits 56 real `index.html` files: `/` (root locale chooser/redirect), 5 `/<locale>/` locale hubs, and 50 `/<locale>/<game>/index.html` routes across 5 launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`) and 10 launch adapters, with localized metadata, `hreflang`, and `<html lang="..." dir="ltr|rtl">`. Never rely on GitHub Pages `404.html` SPA hacks or `HashRouter`.
- **`BASE_URL`, `?view=<tool>` Routing & Hydration Boundary:** All internal links, canonical/`hreflang` URLs, PWA `start_url`/`scope`, and static data fetches resolve relative to `import.meta.env.BASE_URL` (supporting custom domains and `/<repo>/` project sites). Tool views (`dashboard` default, `xray`, `wheels`, `ever-won`, `odds`, `vault`, `settings`) route strictly via `?view=<tool>`, reserving `window.location.hash` exclusively for `#v1=` `UrlPackPayloadV1`. Pre-rendered HTML hydrates deterministically on the default `dashboard` shell before activating non-default `?view=` or `#v1=` overlays inside a client-only boundary.
- **Zero-Bloat GitHub Pages Deployment & Orphan `data` Branch:** Deploy `web/` via `actions/configure-pages` → `actions/upload-pages-artifact` (`retention-days: 1`) → `actions/deploy-pages` within GitHub Pages' 1 GB site / 100 GB/month bandwidth envelope. Incremental draw snapshots persist exclusively in a **single-commit force-pushed orphan `data` branch** ingested into `web/public/data/` at Pages build time (never browser-fetched directly from GitHub Releases).
- **Feed Probe, `workflow_dispatch` & Tiered PWA Cache:** Automated feeds must pass a live GitHub Actions feed-availability probe (`FeedProbeReportV1`) before locking, include a `workflow_dispatch` manual sync trigger (countering GitHub's 60-day cron auto-disable), enforce the monotonic `contestId` guard, surface a **"Last Synced Draw"** freshness badge with cadence-derived stale-feed alerts, and support first-class client-side CSV/JSON import. `vite-plugin-pwa@2.0.0` separates caching tiers: precache only shared JS/CSS app shell, self-hosted `.woff2` fonts, and `DrawRulesV1`; `NetworkFirst` (falling back to cache/Dexie) for mutable draw snapshots; `CacheFirst` for immutable versioned `CoveringDesignV1` tables; plus a non-disruptive SW update prompt.
- **Build-Time `CoveringDesignV1` Compiler (`AD-4`):** Compile compact, exhaustively verified `CoveringDesignV1` JSON tables (`web/scripts/build-covering-designs.mjs` -> `web/public/data/covering/index.json` + `<id>.json`, $C(v,k,t)$ and $C(v,k,t,m)$) storing 0-based block indices (`0..v-1`) mapping into the sorted primary-pool selection. Because MIT-licensed `WynandVStaden/covering-design-records` publishes record sizes and recipes without redistributing La Jolla block lists, the compiler ingests verified component files as `source: 'mit-records'` when `COVERING_RECORDS_DIR` is supplied, annotates `recordSize` from MIT `data/*.tsv` when known, and otherwise builds exhaustively verified greedy covers with redundancy removal (`source: 'generated-verified'`). Multi-pool/categorical games attach secondary/categorical picks via an explicit user-selected strategy (`fixed`, `round-robin`, or `cartesian`). Unsupported `(v,k,t,m)` tuples are disabled in UI and return a recoverable `RpcError` (`code: 'WHEEL_DESIGN_UNAVAILABLE'`) rather than substituting an unverified random closure.
