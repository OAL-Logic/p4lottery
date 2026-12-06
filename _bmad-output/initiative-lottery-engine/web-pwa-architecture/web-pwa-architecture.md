---
type: architecture
title: "Architecture Decision Document — `p4lottery` Web Edition (Static Multi-Language PWA)"
created: 2026-12-06
stepsCompleted: [1, 2, 3, 4, 5, 6, 7, 8]
inputDocuments:
  - _bmad-output/initiative-lottery-engine/spec-lottery-analytics-web-app/SPEC.md
  - _bmad-output/initiative-lottery-engine/spec-lottery-analytics-web-app/stack-and-architecture.md
  - _bmad-output/initiative-lottery-engine/spec-lottery-analytics-web-app/game-archetypes-and-features.md
  - _bmad-output/initiative-lottery-engine/spec-lottery-analytics-web-app/failure-modes-and-compliance.md
  - DESIGN.md
  - EXPERIENCE.md
  - _bmad-output/initiative-lottery-engine/competitive-lottery-analytics-web-app-2026-11-27/competitive-lottery-analytics-web-app-2026-11-27.md
  - AGENTS.md
workflowType: 'architecture'
project_name: 'lottery-engine'
user_name: 'oalsysd'
date: '2026-11-27'
---

# Architecture Decision Document — `p4lottery` Web Edition (Static Multi-Language PWA)

> [!IMPORTANT]
> **Precedence Notice (Course Correction `2026-12-05`):** Where this document differs from [`ARCHITECTURE-SPINE.md`](../architecture-lottery-engine-2026-11-27/architecture-lottery-engine-2026-11-27.md) or shipped `web/src/contracts/index.ts` (for example `web/scripts/` build scripts, 6 Dexie stores `games`/`presets`/`analyses`/`settings`/`cache`/`metadata`, 56 SSG routes with `?view=<tool>`, `draws[].pools[][]`, `latestContestId: 0` for empty snapshots, and `web/public/data/covering/` verified covering designs), `ARCHITECTURE-SPINE.md` and `web/src/contracts/index.ts` govern until **Story 12.6** completes full line-by-line reconciliation.

> **Contract Cross-Reference:** All exact TypeScript interfaces, JSON Schemas (`DrawRulesV1`, `parity-fixture.v1.json`, `VaultExportV1`, `CoveringDesignV1`, `DrawHistoryV1`, `FeedProbeReportV1`), discriminated Worker RPC unions (`WorkerRequest`, `WorkerResponse`, `WorkerProgress`), and Dexie 4 store definitions live in [`web-pwa-contracts.md`](../web-pwa-contracts/web-pwa-contracts.md). Visual tokens and interaction contracts are governed by [`DESIGN.md`](../../../DESIGN.md) and [`EXPERIENCE.md`](../../../EXPERIENCE.md).

---

## 1. Project Context & Requirements Summary

`p4lottery` Web Edition is a utility-first, multi-language, zero-backend static Progressive Web Application (PWA) hosted on GitHub Pages under the `web/` directory of the `lottery-engine` monorepo. It extends `p4lottery`'s universal multi-archetype engine into an offline-capable browser and mobile experience grounded in radical mathematical honesty, verifiable combinatorial wheeling, and empirical statistical diagnostics—with zero servers, zero user accounts, zero ads, and zero PII persistence.

### 1.1 Functional Capabilities (`CAP-1`..`CAP-9`)

| ID | Capability Summary | Primary Architectural Pillar |
|---|---|---|
| **CAP-1** | Global game selection across all 6 archetypes (10 launch adapters) + first-class client-side CSV/JSON draw import with freshness badges and monotonic contest guard | `DrawRulesV1`, `DrawHistoryV1`, `src/storage/csvJsonImport.ts`, Dexie `datasets` store |
| **CAP-2** | Exact statistical diagnostics ($\chi^2$ uniformity p-values, delay Z-scores, 5-bucket cycles, p10–p90 bands, 2D spatial heatmaps, co-occurrence, matrix-era/weekday/rolling-window/AC-value slices) matching `p4lottery` Python golden-master fixtures (`<= 1e-9`) | Pure-TS Worker `ANALYZE` pipeline + Python-vs-TS parity CI |
| **CAP-3** | Interactive 3-state pick grid (`Variable` / `Fixed` / `Excluded`) for main & bonus pools, histogram-overlaid filter sliders with 1-click `Recommended` (`p10–p90`) snap, 4-pillar heuristic adherence scoring (`reasons[]`/`warnings[]`), and inline equal-probability honesty badge | Worker `GENERATE` & `RANK` + `BetSlipXRay` + `HonestyBadge` |
| **CAP-4** | Verified combinatorial covering wheels ($C(v,k,t)$ and $C(v,k,t,m)$), key-number & budget-constrained modes, cost savings vs. full wheel, and 3-step live conditional-guarantee simulator (`Pick → Generate → Check`) | Build-time MIT `covering-design-records` compiler (`CoveringDesignV1`) + Worker `WHEEL` |
| **CAP-5** | 1-click *"Have My Numbers Ever Won?"* full-history scan since Draw #1, historical strategy backtests, and Monte Carlo EV convergence simulations with cooperative cancellation and mobile memory caps | Worker `EVER_WON`, `BACKTEST`, `MONTE_CARLO`, `CANCEL` + `PROGRESS` |
| **CAP-6** | Hypergeometric multi-pick odds & cost tables with expandable formula explainers, Cash-vs-Annuity + Federal/State tax calculator, zero-money paper-trading ledger, syndicate split sheet, and plain-paper A4 cut-out printable slips | `math/hypergeometric.ts`, `features/odds/`, `features/vault/`, `@media print` |
| **CAP-7** | Multi-language UI across 5 launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`), native `Intl` formatting, full LTR/RTL CSS Logical Properties plumbing, and SEO-indexable static `/<locale>/<game>/` routes returning HTTP 200 | Vite 8 build-time SSG + `react-i18next@18.0.3` + `i18next@27.2.10` |
| **CAP-8** | Full offline operation for cached games/tools + storage-eviction protection via one-click Vault JSON export/import, compressed URL-hash shareable ticket packs, and iOS PWA install guidance | `vite-plugin-pwa@2.0.0`, Dexie 4 + `Map` fallback, `VaultExportV1`, URL-hash codec |
| **CAP-9** | `p4lottery Observatory` visual identity across adaptive Light (`#FAF4EA`) and Dark (`#15121F`) themes, WCAG 2.2 AA+, colorblind-safe semantics, tabular monospace figures, and localized responsible-play framing | `DESIGN.md` CSS custom properties, inline SVG chart contract, jurisdiction disclaimers |

### 1.2 Architectural Constraints (8) & Explicit Non-Goals (5)

**Constraints:**
1. **Monorepo `web/` Layout & Static GitHub Pages Hosting:** Hosted inside `web/` in the `p4lottery` monorepo; deploys purely as static artifacts via `actions/deploy-pages` (`retention-days: 1`) within GitHub Pages' 1 GB site and 100 GB/month soft bandwidth limits, with zero backend servers, zero server databases, and zero custom HTTP headers.
2. **Pure TypeScript Client Compute & Zero-Dependency Worker RPC:** Default execution runs 100% in pure TypeScript Web Workers over a custom zero-dependency typed `postMessage` wrapper (no `comlink`) with automatic main-thread fallback and mobile memory caps. Optional Rust/WASM acceleration is deferred pending profiling; Pyodide (`314.0.8`) is strictly excluded from the default bundle and reserved for an opt-in lazy-loaded Phase 2 ML Lab.
3. **Universal `DrawRulesV1` Parity & 10-Adapter Launch Roster:** Zero hardcoded pool-size ($N=60$), pick-count ($k=6$), 1-based indexing, single-draw, or bonus-pool assumptions. Supports $N > 64$ via `BigInt` / dynamic `Uint32Array` words across all 6 archetypes, launching with `p4lottery`'s 10 existing BR/US/EU adapters and guarded by Python-vs-TS golden-master parity CI.
4. **Build-Time SSG & 5-Locale Launch:** Pre-renders real `index.html` files for every `/<locale>/<game>/` route across `en-US`, `pt-BR`, `es`, `fr`, `de` (with full RTL & CSS Logical Properties plumbing ready for future locales such as `ar-SA`), banning GitHub Pages `404.html` SPA hacks and `HashRouter`.
5. **WAF-Resilient Data Sourcing & Pre-Lock Feed Probe:** Automated sync endpoints are locked only after passing a live GitHub Actions feed-availability probe (`FeedProbeReportV1`); every game surfaces a visible freshness badge (`Last Synced`) alongside first-class client-side CSV/JSON import.
6. **Storage Eviction & Mobile Memory Resilience:** Neutralizes Safari/iOS WebKit ITP's 7-day inactivity IndexedDB wipe via Vault JSON export/import, compressed URL-hash sharing, and PWA "Add to Home Screen" prompts; bounds worker batch sizes and payload clones against iOS Jetsam tab kills.
7. **Radical Mathematical Honesty & Regulatory Compliance:** Enforces non-dismissible inline equal-probability notices inside every generator/filter/wheel surface, localized responsible-gambling & non-affiliation disclaimers (Brazil Law 14,790/2023 SPA/MF, UKGC/ASA), zero ads (`*.github.io` Google Ads ban), and zero operator/affiliate links.
8. **Zero PII Persistence & Observatory Visual/UX Parity:** Zero real PII in tracked files, browser storage, Vault JSON, or URL hashes (`python3 scripts/check_no_pii.py` CI gate); strict compliance with `DESIGN.md` and `EXPERIENCE.md`.

**Explicit Non-Goals:**
1. **No Prediction or Odds-Improvement Claims:** Never predicts winning numbers or claims to improve draw odds.
2. **No Default-Bundle Python or Heavy ML Execution:** Excludes Pyodide and `ml`/`deep` training from initial load (Phase 2 opt-in lazy ML Lab only; heavy ML remains in `./p4lottery` CLI/Desktop).
3. **No Browser-Based Automated Bet Placement:** Assisted Caixa Playwright dispatch (`scripts/playwright_caixa_universal.py`) remains strictly desktop-local.
4. **No Commercial Monetization, Paid Ads, or Operator Referrals:** Zero subscriptions, paywalls, ad scripts, or operator checkout links.
5. **No User Accounts, Cloud Sync, or Uncurated Scraper Farms:** Zero auth, zero backend DB, zero scraping of WAF-blocked portals.

### 1.3 Non-Functional Requirements (NFRs)

- **Numerical Determinism:** TypeScript worker math (`ANALYZE`, hypergeometric odds, wheel guarantee verification) must match Python `engine/` golden-master fixtures within `<= 1e-9` absolute/relative tolerance.
- **Responsiveness & Cancellation:** Worker jobs yield cooperatively every `~40 ms`; `CANCEL` aborts active runs within `< 100 ms`; main thread remains interactive (`>= 60 fps` input responsiveness) during analytics, wheeling, and simulations.
- **Bundle & Artifact Footprint:** Published static artifact `< 50 MB` (well within GitHub Pages' 1 GB limit and Free Actions 500 MB quota with `retention-days: 1`); initial JS payload KB-scale (no Pyodide or heavy charting library in default bundle).
- **Accessibility:** WCAG 2.2 AA+ (`>= 4.5:1` body text, `>= 3:1` UI boundaries and SVG chart strokes), full keyboard navigation (roving `tabindex` on pick grids), `aria-live="polite"` status announcements, `prefers-reduced-motion: reduce` compliance, and zero color-only encodings.
- **Offline & Eviction Durability:** 100% of previously loaded game views, covering tables, and analytics function offline via Service Worker + IndexedDB (with transparent in-memory `Map` fallback).

### 1.4 Resolved Walkthrough Decisions (Locked)

| # | Decision Topic | Locked Choice |
|---|---|---|
| **D1** | Repository Layout | **Monorepo `web/`** inside `/mnt/c/ws/lottery`, sharing `DrawRulesV1` JSON exports and Python-vs-TS parity CI directly with `engine/` |
| **D2** | Web Worker RPC Layer | **Zero-dependency typed `postMessage` RPC wrapper** (`web/src/worker/client.ts`) with native `PROGRESS` and `CANCEL`; `comlink@4.4.2` explicitly excluded |
| **D3** | In-Browser Python / ML | **Pure TypeScript MVP** for default bundle; **Phase 2 opt-in lazy-loaded Pyodide (`314.0.8`) ML Lab** in an isolated worker (`ml-lab.worker.ts`) |
| **D4** | Launch Games & Locales | **10 existing `p4lottery` BR/US/EU adapters** × **5 launch locales** (`en-US`, `pt-BR`, `es`, `fr`, `de`) = **50 localized game roots** (+ 7 sub-views each), with full `Intl` and RTL/CSS Logical Properties plumbing ready for additional locales |
| **D5** | Upstream Data Sync Gate | **Pre-lock live GitHub Actions feed-availability probe** (`scripts/probe_feeds.py` → `FeedProbeReportV1`) run before locking any automated sync endpoint, paired with first-class client CSV/JSON import |

---

## 2. Starter Template & Monorepo Integration (`web/`)

### 2.1 Verified Stack & Package Manifest

All versions verified `2026-11-27` (earliest active version re-check: `2026-12-26`). Scaffold `web/` using Vite's TypeScript React template (`npm create vite@latest web -- --template react-ts`) and pin verified versions:

| Package / Tool | Version | Role |
|---|---|---|
| `vite` | `8.4.0` | ES-module bundler, native ES-module Web Workers (`new Worker(new URL(..., import.meta.url), { type: 'module' })`), build-time SSG pipeline |
| `react` / `react-dom` | `19.3.1` | Componentized UI runtime replacing monolithic template strings |
| `typescript` | `5.x` (`strict: true`) | End-to-end compile-time type safety across UI, Worker RPC, and `DrawRulesV1` |
| `react-i18next` | `18.0.3` | React hooks & `<Trans>` bindings for versioned locale JSON bundles |
| `i18next` | `27.2.10` | BCP-47 regional locale resolution (`en-US`, `pt-BR`, `es`, `fr`, `de`, fallback `en-US`) |
| `dexie` | `4.4.7` | Structured IndexedDB persistence with schema versioning and `Map` fallback wrapper |
| `vite-plugin-pwa` | `2.0.0` | Workbox Service Worker generation (`vite ^8.0` compatible), Web App Manifest, offline app shell & iOS standalone install support |
| `vitest` + `@testing-library/react` | Latest compatible | Unit tests, multi-archetype math tests, and Python-vs-TS golden-master parity runner |
| `pyodide` *(Phase 2 opt-in only)* | `314.0.8` | Strictly dynamic CDN/lazy-loaded inside `ml-lab.worker.ts` only when user explicitly activates Phase 2 ML Lab; never imported by default entrypoints |

### 2.2 `DESIGN.md` Token Compilation & CSS Logical Properties

- **Zero CSS Framework Bloat / Authoritative Tokens:** Author `web/src/styles/tokens.css` directly from `DESIGN.md`'s YAML frontmatter (`--color-surface-base`, `--color-surface-card`, `--color-surface-panel`, `--color-ink-primary`, `--color-ink-muted`, `--color-border-hairline`, `--color-primary`, `--color-accent`, `--color-pass`, `--color-warning`, `--color-error`, `--color-heatmap-*`, `--color-chart-*`, plus matching `[data-theme="dark"]` and `@media (prefers-color-scheme: dark)` overrides).
- **Mandatory Typography & Tabular Numerics:** Load `Space Grotesk`, `Hanken Grotesk`, and `JetBrains Mono` (self-hosted WOFF2 subsets in `web/public/fonts/` for offline PWA reliability and zero third-party font tracking). Enforce `font-variant-numeric: tabular-nums` globally on `.mono`, specimen balls, odds tables, SVG axis labels, and freshness pills.
- **Strict CSS Logical Properties:** Every horizontal margin, padding, border rail, and position uses logical properties (`margin-inline-start`, `padding-inline-end`, `border-inline-start`, `inset-inline-start`). Numeric specimen balls, odds (`1 in 50,063,860`), and mathematical formulas wrap in `<span dir="ltr">` so RTL locales mirror chrome cleanly without reversing digits.
- **Print Stylesheet (`web/src/styles/print.css`):** Dedicated `@media print` sheet hides topbar/sidebar/bottom-nav and renders plain-paper A4/Letter cut-out bet slips using crisp `1px solid` hairline borders, tabular numerals, and game/contest metadata with zero PII.

### 2.3 Single Canonical CLI Policy Enforcement

Per `AGENTS.md` (Single Canonical CLI Policy):
- `./p4lottery` (`engine/cli/main.py`) remains the **sole CLI utility** in the repository.
- `web/` MUST NOT declare a `bin` entry in `web/package.json`, MUST NOT create standalone root-level CLI wrappers, and MUST NOT duplicate Python `engine/` adapters as a competing backend.
- Build-time asset generators (`scripts/export_web_rules.py`, `scripts/build_covering_tables.py`, `scripts/generate_parity_fixtures.py`, `scripts/probe_feeds.py`) live strictly under `scripts/` (or as subcommands of `./p4lottery` if promoted to core engine features) and consume `engine.adapters.registry` as the single source of truth.

---

## 3. Core Architectural Decisions (ADRs)

### ADR-W1: Dual-Mode Pure-TS Web Worker + Zero-Dep Typed `postMessage` RPC

- **Decision:** Run all compute-intensive pipelines (`INIT`, `ANALYZE`, `GENERATE`, `RANK`, `BACKTEST`, `MONTE_CARLO`, `WHEEL`, `EVER_WON`) inside a dedicated ES-module Web Worker (`web/src/worker/analytics.worker.ts`) controlled by a zero-dependency typed `postMessage` RPC client (`web/src/worker/client.ts`), with automatic transparent fallback to chunked main-thread execution if `Worker` instantiation fails (e.g., restricted WebViews or CSP sandboxes).
- **Rationale:** `comlink@4.4.2` has been dormant since `2024-11-07` and lacks first-class cooperative cancellation and streaming progress primitives. A ~120-line discriminated-union RPC wrapper (`WorkerRequest` / `WorkerResponse` / `WorkerProgress` defined in `web-pwa-contracts.md`) gives compile-time exhaustiveness, request-ID correlation, native `CANCEL`, and zero third-party runtime overhead.
- **Operational Invariants:**
  1. **Cooperative `~40 ms` Chunk Yielding:** Every long loop (`ANALYZE`, `GENERATE`, `BACKTEST`, `MONTE_CARLO`, `WHEEL`, `EVER_WON`) checks `performance.now() - sliceStart >= 40`, yields via `setTimeout(0)` / macrotask turn, checks the active `cancelledJobIds` set, and emits `WorkerProgress` (`percent`, `phase`, `processed`, `total`).
  2. **`trimAnalysis()` Payload Stripping:** Before posting results across `postMessage`, the worker invokes `trimAnalysis()` to strip raw draw-history matrices and intermediate scratch buffers, bounding structured-clone serialization time and mobile heap spikes.
  3. **No `SharedArrayBuffer` Requirement:** Operates purely on structured-cloned typed arrays / compact JSON objects so GitHub Pages (which disallows custom `COOP`/`COEP` headers) requires zero `coi-serviceworker` hacks.
  4. **Deferred WASM Seam:** All hot loops (`math/chiSquare.ts`, `math/combinatorics.ts`, `worker/handlers/monteCarlo.ts`) sit behind pure functional TypeScript interfaces so an optional Rust/WASM module can be swapped in during Phase 2 if profiling identifies a bottleneck.

### ADR-W2: Universal `DrawRulesV1` Contract, Arbitrary Pool Bitmasks ($N > 64$) & Golden-Master Parity CI

- **Decision:** Export `p4lottery`'s 10 existing BR/US/EU game adapters (`engine/adapters/registry.py` + `engine/adapters/{br,us,eu}/`) at build time into canonical `DrawRulesV1` JSON manifests (`web/public/data/rules/<game-slug>.json`), and enforce numerical equivalence between Python `engine/` and TypeScript worker modules via a CI Golden-Master Parity Suite (`parity-fixture.v1.json`).
- **Launch Roster (10 Existing `p4lottery` Adapters Across All 6 Archetypes):**

| Registry ID | URL Slug | Jurisdiction | Pool Signature | Archetype |
|---|---|---|---|---|
| `br/mega-sena` | `br-mega-sena` | `br` | `6/60` (`1..60`, pick `6..20`) | Sparse Single-Pool |
| `br/lotofacil` | `br-lotofacil` | `br` | `15/25` (`1..25`, pick `15..20`) | High-Density Single-Pool |
| `br/quina` | `br-quina` | `br` | `5/80` (`1..80`, pick `5..15`) | Sparse Single-Pool ($N > 64$) |
| `br/lotomania` | `br-lotomania` | `br` | `20/100` drawn, `50/100` played (`00..99`) | Zero-Indexed High-Volume ($N > 64$) |
| `br/dupla-sena` | `br-dupla-sena` | `br` | `2 × 6/50` (`drawsPerEvent: 2`) | Multi-Draw Single Event |
| `br/dia-de-sorte` | `br-dia-de-sorte` | `br` | `7/31` + `1/12` Month of Luck | Categorical Attributes |
| `br/mais-milionaria` | `br-mais-milionaria` | `br` | `6/50` + `2/6` Clovers | Multi-Pool / Bonus Ball |
| `us/powerball` | `us-powerball` | `us` | `5/69` + `1/26` Powerball | Multi-Pool / Bonus Ball ($N > 64$) |
| `us/mega-millions` | `us-mega-millions` | `us` | `5/70` + `1/25` Mega Ball | Multi-Pool / Bonus Ball ($N > 64$) |
| `eu/euro-millions` | `eu-euro-millions` | `eu` | `5/50` + `2/12` Lucky Stars | Multi-Pool / Bonus Ball |

- **Arbitrary Pool Representation ($N > 64$):** Number sets use a dedicated `NumberBitset` abstraction backed by dynamically sized `Uint32Array` words (`Math.ceil((max - min + 1) / 32)` words, with `BigInt` interop for exact combinatorial IDs). Zero-indexed pools (`zeroIndexed: true`, `min: 0`) offset cleanly by `value - pool.min`. Primes and Fibonacci sequences are generated dynamically up to `mainPool.max`—never hardcoded to 60.
- **Pluggable Archetype Hooks:** Game-specific behaviors register via a typed `ArchetypeHookRegistry` keyed by `DrawRulesV1` capabilities rather than scattered `if (slug === ...)` checks:
  - High-density co-occurrence depth cap (e.g., pairs/top-K triples for `15/25`, pairs-only for `50/100`).
  - Zero-hit prize tier & mirror-ticket (`aposta espelho`) generator hook for `supportsZeroMatchPrize` (`br/lotomania`).
  - Sub-draw selector (`Draw 1` / `Draw 2` / `Combined`) when `drawsPerEvent > 1` (`br/dupla-sena`).
  - Localized chip selector + A4 print categorical row when `categoricalPools.length > 0` (`br/dia-de-sorte`).
  - Matrix-era cutoff selector when `matrixEras.length > 1` (`us/powerball`, `us/mega-millions`).
- **Python-vs-TS Golden-Master Parity CI:** `scripts/generate_parity_fixtures.py` runs `engine/` against deterministic synthetic draw slices for `br/mega-sena`, `br/lotofacil`, `us/powerball`, and `br/lotomania` (covering all required verification archetypes + $N>64$ + zero-indexing) and emits `parity-fixture.v1.json`. `vitest` in CI executes the TS worker math against the same fixtures and fails if any $\chi^2$ p-value, delay Z-score, hypergeometric probability, AC value, or wheel guarantee check drifts by `> 1e-9`.

### ADR-W3: Build-Time MIT Covering Design Compiler (`CoveringDesignV1`)

- **Decision:** Compile compact, pre-verified static JSON covering tables (`CoveringDesignV1`, see `web-pwa-contracts.md`) at build time from **`WynandVStaden/covering-design-records`** (MIT license, ~960 KB source, 600+ TSV records covering $C(v,k,t)$ and lottery coverings $C(v,k,t,m)$) via `scripts/build_covering_tables.py`, rather than bundling the retired 2.7 GB CC BY 4.0 `dmgordo/LJCR` archive or running slow on-the-fly NP-hard solvers on mobile.
- **Runtime Behavior:**
  - Static tables are indexed via `CoveringDesignIndexV1` (`web/public/data/wheels/index.json` + per-design `<id>.json` files) and lazy-fetched + cached by the Service Worker when a user opens `/wheels`.
  - Every compiled table embeds a SHA-256 verification checksum and explicit conditional guarantee metadata (`v`, `k`, `t`, `m`, `blockCount`, `fullWheelCount`, `savingsRatio`).
  - Key-number wheels (`fixed[]` anchors) reduce the covering problem to $C(v - f, k - f, t - f, m - f)$ and merge fixed anchors onto each block. Budget-constrained wheels greedily select maximum-coverage subsets under `maxTickets` / `maxBudget` and report exact empirical coverage rather than claiming a 100% guarantee when truncated.
  - Step 3 (`Check`) of the 3-step Wheel Walkthrough runs an in-worker Monte Carlo subset sampler (`"Draw another simulated result"`) that samples $m$ numbers from the user's $v$-number pool and highlights the exact ticket(s) achieving $\ge t$ hits in Botanical Teal (`{colors.pass}`).

### ADR-W4: Build-Time Static Pre-Rendering (SSG) for 50 Localized Game Roots × 7 Sub-Views

- **Decision:** Pre-render real static HTML files at Vite build time (`web/scripts/ssg-prerender.ts`) for every combination of the **5 launch locales** (`en-US`, `pt-BR`, `es`, `fr`, `de`) and **10 launch games** = **50 localized game roots**, each with **7 canonical sub-views** (`/` Dashboard, `/xray`, `/wheels`, `/ever-won`, `/odds`, `/vault`, `/settings` = **350 static `index.html` routes**), plus a root locale-detector landing page (`/`).
- **Rationale:** GitHub Pages serves `404.html` with HTTP status `404` on unknown paths (blocking search engine indexing), and `HashRouter` collapses multi-language URLs into a single crawlable root. Static SSG guarantees HTTP `200` on every deep link with localized `<title>`, `<meta name="description">`, `<link rel="canonical">`, `<link rel="alternate" hreflang="...">` across all 5 locales, and static `<html lang="..." dir="ltr|rtl">`.
- **RTL & Future Locale Readiness:** Although the 5 launch locales are LTR, `<html dir>` is driven by a locale metadata registry (`isRtl: boolean`), all layout CSS uses Logical Properties, and CI includes an automated RTL snapshot/layout test using a synthetic `ar-SA` test harness so adding RTL locales later requires zero CSS refactoring.

### ADR-W5: Zero-Bloat GitHub Pages Pipeline, Pre-Lock Feed Probe & First-Class Import

- **Decision:** Deploy `web/dist` via official GitHub Actions artifact publishing (`actions/configure-pages` → `actions/upload-pages-artifact` with **`retention-days: 1`** → `actions/deploy-pages`) with zero `gh-pages` branch commits. Gate all automated draw-history syncs behind a live GitHub Actions feed-availability probe (`scripts/probe_feeds.py` → `FeedProbeReportV1`), and elevate manual client-side CSV/JSON import to a first-class workflow.
- **Data Flow & WAF Resilience:**
  1. **Pre-Lock Feed Probe:** Before enabling any scheduled draw sync, run `.github/workflows/feed-probe.yml` (`workflow_dispatch`) from GitHub's cloud runners to test candidate official open-data endpoints (e.g., NY Open Data / Socrata for US Powerball & Mega Millions, official public CSV/JSON feeds) for non-WAF-blocked HTTP 200 responses, latency, and schema validity, emitting `FeedProbeReportV1`.
  2. **Orphan `data` Branch / Release Asset Storage:** Verified draw snapshots (`DrawHistoryV1` with SHA-256 hash, monotonic contest ID, and `lastSyncedAt`) are stored on a single-commit force-pushed orphan `data` branch (or GitHub Release asset) fetched during `web/` SSG builds—eliminating git history bloat on `main`.
  3. **60-Day Cron Rot & Stale Feed Transparency:** Scheduled workflows support manual `workflow_dispatch` and emit a freshness timestamp; if a game's latest synced draw ages past its expected draw cadence (`DrawRulesV1.drawDays`), the UI displays `{components.status-banner-stale}` with a direct 1-click **"Import CSV/JSON"** CTA.
  4. **Monotonic Contest Guard:** Both Dexie persistence and manual CSV/JSON import verify `incoming.latestContestId >= stored.latestContestId` before overwriting local draw history (rejecting stale/truncated feeds unless the user explicitly checks *"Replace local dataset"* on a manual import).

### ADR-W6: Safari/iOS ITP 7-Day Storage Mitigation & iOS Jetsam Memory Caps

- **Decision:** Protect user state against WebKit ITP's 7-day inactivity eviction and prevent silent iOS Jetsam tab kills through layered client-side safeguards.
- **ITP 7-Day Storage Eviction Mitigation:**
  1. **Dexie 4 + Transparent `Map` Fallback:** `web/src/storage/db.ts` wraps Dexie 4 (`games`, `presets`, `tickets`, `paperTrades`, `syndicates`, `datasets`, `settings` — exact schemas in `web-pwa-contracts.md`) inside a `StorageAdapter` that transparently degrades to an in-memory `Map` if IndexedDB throws `SecurityError` or `QuotaExceededError`.
  2. **One-Click `VaultExportV1` JSON Backup:** Exports/imports all saved tickets, presets, paper-trades, and non-PII syndicate sheets as a versioned, checksummed JSON file (`VaultExportV1`), strictly stripping/rejecting any PII fields.
  3. **Shareable URL-Hash Ticket Packs:** Encodes compact ticket packs into a compressed, base64url-encoded `#pack=...` fragment (zero server round-trip) that opens cleanly offline in any browser.
  4. **Contextual iOS PWA Install Banner:** Detects non-standalone Safari/WebKit (`!window.matchMedia('(display-mode: standalone)').matches`) when the user has saved items and displays the calm `{components.status-banner-stale}` Vault Portability Banner with **"Export Vault JSON"**, **"Copy Share Link"**, and **"Add to Home Screen"** (installed PWAs escape ITP's 7-day cap).
- **iOS Jetsam Memory Guard:**
  - Detect constrained mobile environments (`navigator.deviceMemory <= 4`, iOS/iPadOS UA, or touch-primary small viewport) and apply adaptive worker caps: Monte Carlo default cap `25,000` trials (vs. `100,000` desktop; user-overridable with inline warning), co-occurrence depth capped on high-density/100-ball games, and `trimAnalysis()` enforced before every `postMessage`.

### ADR-W7: Phase 2 Opt-In Lazy Pyodide (`314.0.8`) ML Lab

- **Decision:** Keep the default MVP bundle 100% pure TypeScript. Reserve `pyodide@314.0.8` strictly for a Phase 2 opt-in **"ML Lab"** panel that loads lazily inside a separate isolated Web Worker (`web/src/worker/ml-lab.worker.ts`) only after an explicit user click displaying download size (`~10+ MB`) and cold-start notice.
- **Isolation Rules:**
  - Zero static `import` of `pyodide` anywhere in the main bundle or `analytics.worker.ts`.
  - Runs in its own worker lifecycle so terminating or resetting the ML Lab never disturbs the core `analytics.worker.ts` state or Dexie cache.
  - Consumes the exact same `DrawRulesV1` and `DrawHistoryV1` JSON payloads and returns scored candidate tickets conforming to the shared `RankedTicket` contract.

---

## 4. Implementation Patterns & Consistency Rules

All AI coding agents implementing `web/` MUST adhere to these binding conventions to prevent cross-module drift:

### 4.1 Naming & File Conventions
- **Directories:** `kebab-case` (`src/features/bet-slip-xray/`, `src/worker/handlers/`).
- **React Components:** `PascalCase.tsx` (`SpecimenBall.tsx`, `HonestyBadge.tsx`, `FilterHistogramSlider.tsx`) with co-located `*.module.css` using `DESIGN.md` CSS custom properties exclusively.
- **Pure Math / Worker Modules:** `camelCase.ts` (`chiSquare.ts`, `hypergeometric.ts`, `numberBitset.ts`, `trimAnalysis.ts`), zero DOM or `window` imports inside `src/math/` and `src/worker/` so every module runs identically in Web Workers, main-thread fallback, and Vitest Node environments.
- **Route & Game Slugs:** Locale tags use canonical BCP-47 (`en-US`, `pt-BR`, `es`, `fr`, `de`); game URL slugs use hyphenated `<cc>-<game>` (`br-mega-sena`, `us-powerball`, `eu-euro-millions`) mapped 1:1 to `DrawRulesV1.slug` (`br/mega-sena`, `us/powerball`, `eu/euro-millions`).

### 4.2 State Management & Data Flow
- **No Heavy Global Store Libraries:** Use React 19 Context + `useReducer` split by domain (`GameContext`, `WorkerContext`, `VaultContext`, `ThemeContext`) so static bundle size stays minimal.
- **Single Source of Truth for Worker Jobs:** Only `WorkerContext` instantiates `AnalyticsWorkerClient`. Views dispatch typed `WorkerRequest` calls and subscribe to `WorkerProgress` and `cancel(jobId)` via hooks (`useWorkerJob()`). Every route unmount automatically triggers `CANCEL` for any in-flight job owned by that view.
- **Dexie Reactivity:** Use `useLiveQuery` (from `dexie-react-hooks` or a tiny subscription wrapper on `StorageAdapter`) so paper-trade auto-evaluation immediately updates UI badges when new draws load or import.

### 4.3 Error Boundaries & Resilient Degradation
- Wrap each of the 7 route views in a `RouteErrorBoundary` that preserves topbar navigation and offers a one-click **"Reset View"** and **"Export Vault JSON"** escape hatch (never trapping user data behind a white screen).
- Wrap all `Worker` creation in `try/catch`; on failure, seamlessly switch `AnalyticsWorkerClient` to `MainThreadChunkedExecutor` (emitting identical `PROGRESS` callbacks and honoring `CANCEL` at every `40 ms` boundary) and log a quiet diagnostic note in Settings.

### 4.4 Inline SVG Charts & Accessibility Floor
- **Zero Heavy Charting Dependencies:** All 7+ analytical charts (frequency bars, delay Z-score bars, sum/metric histograms with `p10–p90` band shading, parity split, 5-bucket cycle progression, 2D spatial heatmap, Monte Carlo EV convergence) are built as lightweight inline SVG components in `src/components/charts/`.
- **Mandatory Chart Accessibility:** Every SVG chart MUST declare `role="img"`, `<title>`, `<desc>`, `>= 3:1` stroke contrast using `--color-chart-*` tokens, solid-vs-dashed series differentiation, and a keyboard-focusable **"View Data Table"** toggle rendering the underlying tabular `JetBrains Mono` values.
- **3-State Pick Grid (`role="grid"`):** Implements roving `tabindex` (`↑↓←→` navigation, `Space`/`Enter` cycles `Variable → Fixed → Excluded`), explicit `aria-label` (`"Ball 07, Fixed, Main Pool"`), and colorblind-safe micro-labels (`VAR`/`FIX`/`EXC`, `ODD`/`EVN`).

### 4.5 Mandatory Mathematical Honesty & No-PII Enforcement
- **Non-Dismissible `HonestyBadge`:** `<HonestyBadge />` (`{components.honesty-badge}`) MUST be rendered inline inside `/xray` (generator & filter controls), `/wheels` (covering builder), and `/odds` (calculator)—never hidden in a collapsed accordion or page footer.
- **Jurisdiction Disclaimers:** Every pre-rendered route renders a localized, calm responsible-play and non-affiliation notice matched to the active locale/jurisdiction (Brazil Law 14,790/2023 SPA/MF, UKGC/ASA, US/EU equivalents), with zero ad scripts, zero affiliate parameters, and zero external operator/betting URLs.
- **Strict No-PII Gate:**
  - Syndicate sheets allow only non-identifying slot labels (`"Member 1"`, `"Slot A"`, or short anonymous aliases)—explicitly warning users not to enter real names, emails, or government IDs.
  - `VaultExportV1` serializer validates outgoing payloads against a strict allowlist schema (stripping unknown fields).
  - CI runs `python3 scripts/check_no_pii.py web/` alongside `pytest` and `vitest`.

---

## 5. Complete `web/` Project Directory Structure, Module Boundaries & System Diagram

### 5.1 System Architecture & Module Boundary Diagram

```mermaid
flowchart TB
  subgraph Repo["Monorepo Root (/mnt/c/ws/lottery)"]
    PyEngine["engine/ (Canonical Python p4lottery)"]
    Scripts["scripts/ (export_web_rules, build_covering_tables, generate_parity_fixtures, probe_feeds, check_no_pii)"]
    PyEngine --> Scripts
  end

  subgraph CI["GitHub Actions CI / CD"]
    Probe["feed-probe.yml (Pre-Lock Feed Probe)"] -->|"FeedProbeReportV1"| Feeds["Verified Open-Data Feeds"]
    Scripts -->|"DrawRulesV1 + parity-fixture.v1.json"| ParityCI["Parity CI (Python vs Vitest <= 1e-9)"]
    CDR["WynandVStaden/covering-design-records (MIT)"] -->|"CoveringDesignV1 JSON"| SSGBuild["Vite 8 Build + SSG Prerender (350 Routes)"]
    Feeds -->|"DrawHistoryV1 (Orphan data Branch)"| SSGBuild
    Scripts --> SSGBuild
    SSGBuild -->|"actions/deploy-pages (retention-days: 1)"| GHPages["GitHub Pages (/<locale>/<game>/)"]
  end

  subgraph Client["Browser Static PWA (Zero-Backend)"]
    GHPages --> Shell["App Shell + Service Worker (vite-plugin-pwa)"]
    Shell --> UI["React 19 UI + i18next + DESIGN.md Tokens (LTR/RTL)"]
    CSVImport["User CSV / JSON Import"] -->|"Monotonic Contest Guard"| Storage["StorageAdapter (Dexie 4 + Map Fallback)"]
    UI <--> Storage
    UI <--> Vault["VaultExportV1 JSON & URL-Hash Codec"]
    UI <-->|"Zero-Dep Typed RPC (PROGRESS / CANCEL / 40ms chunks)"| WorkerClient["AnalyticsWorkerClient"]
    WorkerClient -->|"Primary"| TSWorker["analytics.worker.ts (Pure TS + NumberBitset + trimAnalysis)"]
    WorkerClient -.->|"Fallback"| MainFallback["MainThreadChunkedExecutor"]
    UI -.->|"Phase 2 Opt-In Lazy Load"| PyWorker["ml-lab.worker.ts (Pyodide 314.0.8 Isolated)"]
  end
```

### 5.2 Complete `web/` Directory Structure

```text
/mnt/c/ws/lottery/
├── engine/                                  # Canonical Python p4lottery engine & CLI (unchanged boundary)
├── scripts/
│   ├── check_no_pii.py                      # Existing No-PII guardrail (extended to scan web/)
│   ├── export_web_rules.py                  # Exports 10 registry adapters -> DrawRulesV1 JSON
│   ├── build_covering_tables.py             # Compiles MIT covering-design-records -> CoveringDesignV1 JSON
│   ├── generate_parity_fixtures.py          # Generates parity-fixture.v1.json from Python engine/
│   └── probe_feeds.py                       # Pre-lock GitHub Actions feed probe -> FeedProbeReportV1
├── .github/workflows/
│   ├── web-ci.yml                           # Lint, typecheck, Vitest, Python-vs-TS parity, check_no_pii
│   ├── web-deploy.yml                       # Vite 8 SSG build -> actions/deploy-pages (retention-days: 1)
│   └── feed-probe.yml                       # Manual/scheduled live feed availability probe
└── web/                                     # Monorepo static PWA workspace (NO standalone CLI binary)
    ├── index.html                           # Vite SPA/SSG shell template
    ├── package.json                         # Verified stack pins; no "bin" field
    ├── tsconfig.json                        # strict: true, path aliases (@contracts, @math, @ui)
    ├── vite.config.ts                       # Vite 8 + React 19 + vite-plugin-pwa@2.0.0
    ├── vitest.config.ts                     # Unit + multi-archetype + golden-master parity runner
    ├── scripts/
    │   └── ssg-prerender.ts                 # Emits 350 static HTML files (5 locales x 10 games x 7 views)
    ├── public/
    │   ├── fonts/                           # Self-hosted Space Grotesk, Hanken Grotesk, JetBrains Mono WOFF2
    │   ├── icons/                           # PWA manifest icons (192, 512, maskable, apple-touch-icon)
    │   └── data/
    │       ├── rules/                       # Generated DrawRulesV1 JSON per game (<slug>.json + index.json)
    │       ├── draws/                       # Verified DrawHistoryV1 snapshots fetched at build time
    │       └── wheels/                      # Compiled CoveringDesignIndexV1 (index.json) + CoveringDesignV1 (<id>.json)
    └── src/
        ├── main.tsx                         # Hydration / client mount + SW registration
        ├── App.tsx                          # Route table for 7 sub-views + ErrorBoundaries + Providers
        ├── contracts/                       # Canonical TS types matching web-pwa-contracts.md
        │   ├── drawRules.ts                 # DrawRulesV1, MatrixEraSpec, PrizeTierSpec, GameFeatureHooks
        │   ├── workerProtocol.ts            # WorkerRequest, WorkerResponse, WorkerProgress, WorkerErrorCode
        │   ├── storage.ts                   # Dexie record interfaces, VaultExportV1, UrlPackPayloadV1
        │   ├── coveringDesign.ts            # CoveringDesignV1, CoveringDesignIndexV1, CoveringDesignParams, WheelResult
        │   └── drawHistory.ts               # DrawHistoryV1, FeedProbeReportV1, ParityFixtureV1
        ├── styles/
        │   ├── tokens.css                   # DESIGN.md Light & Dark CSS custom properties
        │   ├── logical-layout.css           # 4px/8px grid, RTL-safe CSS Logical Properties
        │   └── print.css                    # @media print plain-paper A4/Letter cut-out slips
        ├── i18n/
        │   ├── index.ts                     # i18next@27.2.10 setup, Intl formatters, dir="rtl|ltr" sync
        │   └── locales/
        │       ├── en-US/                   # common.json, games.json, math.json, compliance.json
        │       ├── pt-BR/
        │       ├── es/
        │       ├── fr/
        │       └── de/
        ├── math/                            # Pure, deterministic, DOM-free math (tested against Python parity)
        │   ├── numberBitset.ts              # Dynamic Uint32Array / BigInt bitmasks (N > 64, zero-indexed)
        │   ├── chiSquare.ts                 # Lanczos lnGamma + regularized incomplete gamma p-values
        │   ├── hypergeometric.ts            # Exact multi-pool & multi-pick combinatorial odds + formula steps
        │   ├── statistics.ts                # Delay Z-scores, p10-p90 bands, 5-bucket cycles, co-occurrence
        │   ├── complexity.ts                # AC Value, span, digit/root sums, weekday & matrix-era slicing
        │   ├── adherenceScorer.ts           # 4-pillar scorer (cycle 30%, rep 25%, delay 20%, struct 25%)
        │   ├── covering.ts                  # CoveringDesignV1 instantiation, key/budget reduction, verifier
        │   └── hooks/
        │       └── archetypeHooks.ts        # Pluggable overrides (Lotomania mirror, Dupla Sena sub-draws, etc.)
        ├── worker/
        │   ├── client.ts                    # Zero-dep typed postMessage RPC + MainThreadChunkedExecutor
        │   ├── analytics.worker.ts          # ES-module Worker entry + cooperative 40ms chunk scheduler
        │   ├── trimAnalysis.ts              # Strips raw draw arrays/scratch buffers pre-postMessage
        │   ├── mobileGuard.ts               # Adaptive mobile Jetsam batch/trial caps
        │   ├── handlers/
        │   │   ├── analyze.ts               # ANALYZE handler
        │   │   ├── generate.ts              # GENERATE + RANK handlers
        │   │   ├── backtest.ts              # BACKTEST + EVER_WON handlers
        │   │   ├── monteCarlo.ts            # MONTE_CARLO handler
        │   │   └── wheel.ts                 # WHEEL handler + live guarantee simulator
        │   └── ml-lab.worker.ts             # Phase 2 stub: isolated lazy-loaded Pyodide 314.0.8 worker
        ├── storage/
        │   ├── db.ts                        # Dexie 4 schema (7 stores) + transparent Map fallback
        │   ├── monotonicGuard.ts            # Rejects stale contest payloads unless force-imported
        │   ├── vaultCodec.ts                # VaultExportV1 JSON serializer/validator (strict No-PII allowlist)
        │   ├── urlHashCodec.ts              # Compressed base64url #pack= encoder/decoder
        │   └── csvJsonImport.ts             # First-class user CSV/JSON parser & validator
        ├── state/
        │   ├── GameContext.tsx              # Active DrawRulesV1, DrawHistoryV1, matrix-era & locale state
        │   ├── WorkerContext.tsx            # Shared AnalyticsWorkerClient + active job progress/cancel
        │   ├── VaultContext.tsx             # Reactive paper-trades, tickets, presets, syndicates
        │   └── ThemeContext.tsx             # prefers-color-scheme + persisted Light/Dark toggle
        ├── components/
        │   ├── shell/                       # PwaTopbar, PwaSidebar, PwaBottomNav, FreshnessPill, RouteErrorBoundary
        │   ├── observatory/                 # SpecimenBall, TicketXRayCard, HonestyBadge, OddsRealityCard, StatusBanners
        │   ├── pickers/                     # ThreeStatePickGrid, CategoricalPoolPicker, MatrixEraSelector
        │   ├── charts/                      # Inline SVG histograms, FilterHistogramSlider, SpatialHeatmap, CycleChart
        │   └── print/                       # A4CutoutSlipSheet
        ├── features/                        # 7 canonical sub-view modules
        │   ├── dashboard/                   # /<locale>/<game>/
        │   ├── bet-slip-xray/               # /<locale>/<game>/xray
        │   ├── wheel-lab/                   # /<locale>/<game>/wheels
        │   ├── ever-won/                    # /<locale>/<game>/ever-won
        │   ├── odds-tax/                    # /<locale>/<game>/odds
        │   ├── vault/                       # /<locale>/<game>/vault
        │   └── settings/                    # /<locale>/<game>/settings
        └── tests/
            ├── parity/                      # Python-vs-TS golden-master parity suite (parity-fixture.v1.json)
            ├── archetypes/                  # Mega-Sena, Lotofácil, Powerball, Lotomania multi-archetype tests
            ├── storage/                     # Vault round-trip, URL-hash round-trip, Map fallback, monotonic guard
            └── a11y/                        # WCAG contrast, ARIA pick-grid, RTL logical-layout checks
```

### 5.3 Strict Module Boundary Rules

1. **`src/math/` has zero React, DOM, or Dexie imports.** It imports only `src/contracts/`.
2. **`src/worker/` has zero React or DOM imports.** It imports only `src/contracts/` and `src/math/`.
3. **`src/features/*` never instantiate `new Worker()` directly.** All compute flows through `WorkerContext` (`src/worker/client.ts`).
4. **`src/storage/` is the sole boundary touching `indexedDB` / Dexie.** UI components read/write via `VaultContext` and `StorageAdapter`.
5. **No cross-feature circular imports:** Shared UI lives in `src/components/`; cross-route handoffs (e.g., `/xray` → `/wheels` *"Wheel These Numbers"*, `/wheels` → `/vault` *"Save to Vault"*) pass strictly typed state via `VaultContext` or router state.

---

## 6. Architecture Readiness Validation Checklist

### 6.1 Capability-to-Module Traceability (`CAP-1`..`CAP-9`)

| Capability | Architectural Modules & Contracts | Verification Gate |
|---|---|---|
| **CAP-1** (Global Games & Import) | `scripts/export_web_rules.py`, `DrawRulesV1`, `DrawHistoryV1`, `src/storage/csvJsonImport.ts`, `src/storage/monotonicGuard.ts`, `FreshnessPill` | Multi-archetype load tests (`br/mega-sena`, `br/lotofacil`, `us/powerball`, `br/lotomania`) + stale-contest rejection + custom CSV/JSON import |
| **CAP-2** (Exact Diagnostics) | `src/math/chiSquare.ts`, `statistics.ts`, `complexity.ts`, `src/worker/handlers/analyze.ts`, `src/features/dashboard/` | Golden-master parity CI (`<= 1e-9` vs. Python `engine/`), cooperative `CANCEL` `< 100 ms`, non-blocking UI |
| **CAP-3** (3-State X-Ray & Filters) | `ThreeStatePickGrid`, `FilterHistogramSlider`, `adherenceScorer.ts`, `HonestyBadge`, `src/worker/handlers/generate.ts`, `src/features/bet-slip-xray/` | Anchor pruning, `Recommended` (`p10–p90`) snap, `reasons[]`/`warnings[]` output, inline `HonestyBadge` presence |
| **CAP-4** (Covering Wheels) | `scripts/build_covering_tables.py`, `CoveringDesignV1`, `src/math/covering.ts`, `src/worker/handlers/wheel.ts`, `src/features/wheel-lab/` | 3-step `Pick → Generate → Check` guarantee proof across simulated draws + full-wheel savings ratio |
| **CAP-5** (*"Ever Won?"* & Monte Carlo) | `src/worker/handlers/backtest.ts`, `monteCarlo.ts`, `mobileGuard.ts`, `trimAnalysis.ts`, `src/features/ever-won/` | Exact Draw #1 tier hit counts, 100k desktop / 25k mobile Monte Carlo streaming `PROGRESS` & `CANCEL` within memory bounds |
| **CAP-6** (Odds, Tax, Paper-Trade, Print) | `src/math/hypergeometric.ts`, `src/features/odds-tax/`, `src/features/vault/`, `A4CutoutSlipSheet`, `src/styles/print.css` | Exact hypergeometric & tax math unit tests, paper-trade auto-scoring on draw sync, `@media print` A4 snapshot |
| **CAP-7** (i18n, `Intl`, RTL & SSG) | `web/scripts/ssg-prerender.ts`, `src/i18n/`, `src/styles/logical-layout.css`, `web-deploy.yml` | HTTP 200 verification on all 50 `/<locale>/<game>/` routes + 7 sub-views, `Intl` formatting, RTL layout check |
| **CAP-8** (Offline PWA & Vault Portability) | `vite-plugin-pwa@2.0.0`, `src/storage/db.ts`, `vaultCodec.ts`, `urlHashCodec.ts`, `StatusBanners` | Offline network-disabled test, Vault JSON & URL-hash clean-profile round-trip, `Map` fallback test |
| **CAP-9** (Observatory Visuals & Compliance) | `src/styles/tokens.css`, `src/components/charts/`, `src/i18n/locales/*/compliance.json`, `scripts/check_no_pii.py` | WCAG 2.2 AA+ contrast check, colorblind label audit, zero ad/operator link audit, `check_no_pii.py` zero violations |

### 6.2 Final Architecture Gate Checklist

- [x] All 9 capabilities (`CAP-1`..`CAP-9`), 8 constraints, and 5 non-goals from `SPEC.md` are mapped to concrete modules.
- [x] All 5 resolved walkthrough decisions (monorepo `web/`, zero-dep typed `postMessage` RPC, Phase 2 opt-in lazy Pyodide `314.0.8` ML Lab, 10 existing BR/US/EU adapters × 5 launch locales + RTL plumbing, pre-lock GitHub Actions feed probe) are locked into ADRs.
- [x] Every contract identifier (`DrawRulesV1`, `parity-fixture.v1.json`, `WorkerRequest`..`WorkerProgress`, `VaultExportV1`, `CoveringDesignV1`, `DrawHistoryV1`, `FeedProbeReportV1`, and 7 Dexie stores) aligns cleanly with [`web-pwa-contracts.md`](../web-pwa-contracts/web-pwa-contracts.md).
- [x] Honors `AGENTS.md`: Global Game Compatibility ($N>64$, zero-index, all 6 archetypes), Single Canonical CLI Policy (zero competing CLI in `web/`), and Strict No-PII Policy.
- [x] Zero time estimates anywhere in this document.
