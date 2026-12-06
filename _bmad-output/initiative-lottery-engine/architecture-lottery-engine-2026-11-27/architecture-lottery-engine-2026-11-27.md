---
title: "Architecture Spine — lottery-analytics-web-pwa"
name: 'lottery-analytics-web-pwa'
type: architecture-spine
purpose: build-substrate
altitude: feature
paradigm: 'Offline-First Static SSG + Off-Main-Thread Worker Engine + Shared DrawRules Contract'
scope: 'Multi-Language Global Lottery Analytics Web App (p4lottery Web Edition under web/)'
status: final
created: '2026-11-27'
updated: '2026-11-28'
binds:
  - CAP-1
  - CAP-2
  - CAP-3
  - CAP-4
  - CAP-5
  - CAP-6
  - CAP-7
  - CAP-8
  - CAP-9
sources:
  - ../../../specs/spec-lottery-analytics-web-app/SPEC.md
  - ../../../specs/spec-lottery-analytics-web-app/stack-and-architecture.md
  - ../../../specs/spec-lottery-analytics-web-app/game-archetypes-and-features.md
  - ../../../specs/spec-lottery-analytics-web-app/failure-modes-and-compliance.md
  - ../../../../AGENTS.md
companions:
  - ../../../../DESIGN.md
  - ../../../../EXPERIENCE.md
  - architecture-v11-1-prophet-synthesis.md
---

# Architecture Spine — lottery-analytics-web-pwa

> Companion: `architecture-v11-1-prophet-synthesis.md` holds the v6 architecture decision document for Epics 1–5 (desktop client, ML hub, swarm). This spine governs the web PWA (Epics 6+).

## Design Paradigm

**Offline-First Static SSG + Off-Main-Thread Worker Engine + Shared `DrawRules` Contract.**

A zero-backend static PWA hosted on GitHub Pages under `web/` inside the `p4lottery` monorepo. Build-time Vite 8 SSR + `react-dom/server` prerendering emits real HTML per localized landing route, pure TypeScript Web Workers execute all statistical/combinatorial workloads off the UI thread with lazy main-thread fallback, and a universal `DrawRulesV1` JSON schema exported from Python `engine/` enforces numerical and archetype parity.

| Layer | Responsibility | Directory / Boundary |
|---|---|---|
| **Contract & Build Pipeline** | Export `DrawRulesV1`, verified draw snapshots, compiled covering tables, and golden-master parity fixtures | `engine/` (Python source of truth) → `web/scripts/` |
| **Static Delivery & Routing** | Pre-render `/`, `/<locale>/`, and `/<locale>/<game>/index.html` (56 routes) with `BASE_URL`, `hreflang`, and tiered PWA cache | `web/src/ssg/`, `web/dist/` → GitHub Pages |
| **Presentation & i18n Shell** | Observatory UI (`DESIGN.md` / `EXPERIENCE.md`), self-hosted fonts, CSS Modules, inline SVG charts, `react-i18next` + `Intl` | `web/src/ui/`, `web/src/i18n/` |
| **Off-Main-Thread Compute** | Pure TS analytics, filtering, wheeling, backtesting, and Monte Carlo via typed `postMessage` RPC | `web/src/worker/`, `web/src/engine/` |
| **Client Persistence & Portability** | Single repository facade over Dexie 4 (6 stores) + `Map` fallback, `VaultExportV1` JSON, and `#v1=` URL packs | `web/src/storage/` |

## Invariants & Rules

```mermaid
flowchart TD
  Engine["Python engine/ (DrawRulesV1 + Fixtures)"] -->|"build-time export"| Contracts["web/src/contracts/ (DrawRulesV1 + Slug/RPC Types)"]
  CDR["build-covering-designs.mjs (Verified Covers + Optional MIT Records)"] -->|"build-time compile"| Assets["web/public/data/ (Rules, Draws, Covering)"]
  UI["web/src/ui/ (React 19 + Inline SVG + CSS Modules)"] -->|"typed postMessage RPC (jobId, gameSlug, datasetRevision)"| Worker["web/src/worker/ (TS Worker + Lazy Fallback)"]
  UI -->|"sole persistence facade"| Storage["web/src/storage/ (Dexie 4 + Map + VaultExportV1)"]
  Storage -->|"INIT once per datasetRevision"| Worker
  Worker -->|"pure math"| Core["web/src/engine/ (Archetype-Agnostic Math)"]
  UI --> Contracts
  Worker --> Contracts
  Core --> Contracts
  Storage --> Contracts
  UI -.->|"never imports directly"| Core
```

### AD-1 — Monorepo `web/` Layout & Single Canonical CLI Boundary [ADOPTED]

- **Binds:** `all`
- **Prevents:** Split-repo `DrawRules` schema drift or creation of parallel shadow CLIs competing with `./p4lottery`.
- **Rule:** All web application source, build scripts, and parity tests live under `web/` in the `p4lottery` monorepo. `./p4lottery` (`engine/`) remains the sole CLI utility; `web/` consumes exported JSON contracts and never exposes a competing CLI or embeds desktop Playwright bet-slip dispatch (`scripts/playwright_caixa_universal.py`).

### AD-2 — Zero-Dependency Typed `postMessage` Worker RPC with Main-Thread Fallback [ADOPTED]

- **Binds:** `CAP-2`, `CAP-3`, `CAP-4`, `CAP-5`
- **Prevents:** UI thread freezes, stale `comlink@4.4.2` lock-in, un-cancellable microtask loops, split draw-hydration ownership, or stale same-game/cross-game responses.
- **Rule:** Heavy compute (`INIT`, `ANALYZE`, `GENERATE`, `RANK`, `EVER_WON`, `BACKTEST`, `MONTE_CARLO`, `WHEEL`, `CANCEL`) executes through a zero-dependency typed `postMessage` RPC wrapper returning discriminated worker→main envelopes (`PROGRESS`, `RESULT`, `ERROR`, `CANCELLED`). Every request and response carries `(jobId, gameSlug, datasetRevision)`; responses whose `gameSlug` or `datasetRevision` mismatches the active dataset are discarded. `web/src/storage/` is the sole loader of draw snapshots and CSV/JSON overrides — draws transfer to the Worker once per `(gameSlug, datasetRevision)` via `INIT` (compact typed arrays / Transferables) and are never re-sent on subsequent compute messages. Long loops MUST yield to the macrotask queue (`setTimeout(resolve, 0)` or `MessageChannel`) every `~40 ms` so `CANCEL` frames are serviced promptly; interactive requests (`RANK`, `GENERATE`) use latest-wins superseding per operation type, while long jobs (`BACKTEST`, `MONTE_CARLO`, `WHEEL`) cancel by `jobId` or `gameSlug` change. When `Worker` construction fails, the chunked main-thread fallback loads `web/src/engine/` via lazy dynamic `import()` so heavy math never bloats the initial UI chunk, and UI components never import `web/src/engine/` directly.

### AD-3 — Universal `DrawRulesV1` Contract ($N > 64$) & Python-vs-TS Parity CI [ADOPTED]

- **Binds:** `CAP-1`, `CAP-2`, `CAP-3`, `CAP-4`, `CAP-5`, `CAP-6`
- **Prevents:** Hardcoded pool limits ($N \le 64$), 1-based indexing assumptions, multi-draw `contestId` collisions, `matrixEras[]` overflow, `Number.MAX_SAFE_INTEGER` combinatorics overflow, or Python-vs-TS numerical drift.
- **Rule:** All analytics, filters, wheel solvers, and UI views operate exclusively on `DrawRulesV1` JSON exported from `engine/`. Canonical contest records use a single monotonic `contestId` containing `draws: DrawOutcome[]` (length 1 for single-draw, $\ge 2$ for multi-draw like `br/dupla-sena`), where each outcome and ticket uses ordered `pools: number[][]` plus optional `attributes: Record<string, string | number>`. Hot-path `BigInt`/`Uint32Array` bitsets always index by 0-based pool offset (`value - pool.minNumber`). Analytics, filters, and heatmaps default to `eraScope: 'active'` (current `matrixEra`), while `EVER_WON` and multi-era backtests evaluate each draw against its own `matrixEra` ruleset. CI asserts `<= 1e-9` golden-master parity across `br/mega-sena`, `br/lotofacil`, `us/powerball`, and `br/lotomania` for deterministic pipelines (`ANALYZE`, `RANK`, `EVER_WON`, deterministic `BACKTEST`, and `BigInt`/log-gamma hypergeometric odds); stochastic pipelines (`GENERATE`, `MONTE_CARLO`) validate parity via a shared deterministic PRNG (`SplitMix64`) or bounded statistical convergence tolerances.

### AD-4 — Build-Time Verified Covering-Design Compiler [ADOPTED]

- **Binds:** `CAP-4`
- **Prevents:** Exceeding GitHub Pages' 1 GB site limit with retired 2.7 GB LJCR archives, 1-based index off-by-one bugs, missing multi-pool attachments, or shipping unverified random wheel closures.
- **Rule:** Build-time compilation via `web/scripts/build-covering-designs.mjs` emits a bounded catalog of exhaustively verified `CoveringDesignV1` JSON tables (`web/public/data/covering/index.json` + `<id>.json`, $C(v,k,t)$ and $C(v,k,t,m)$) storing 0-based block indices (`0..v-1`) mapping into the sorted user selection of the primary pool, with `verified: true` and `source: 'mit-records' | 'generated-verified'`. Because MIT-licensed `WynandVStaden/covering-design-records` publishes record sizes and recipes without redistributing La Jolla block lists, the compiler ingests verified component files as `source: 'mit-records'` when `COVERING_RECORDS_DIR` is supplied, annotates `recordSize` from MIT `data/*.tsv` when known, and otherwise constructs exhaustively verified greedy covers with redundancy removal (`source: 'generated-verified'`). For multi-pool or categorical games, `WHEEL` covers the primary pool and attaches secondary/categorical picks via an explicit user-selected strategy (`fixed`, `round-robin`, or `cartesian`). When no verified design exists for a requested `(v, k, t, m)` tuple, the UI disables unsupported presets and the Worker returns a recoverable `RpcError` (`code: 'WHEEL_DESIGN_UNAVAILABLE'`) rather than substituting an unverified random closure.

### AD-5 — Build-Time Vite 8 SSG (56 Routes), Query-Param Tool Views & RTL/`Intl` Plumbing [ADOPTED]

- **Binds:** `CAP-7`, `CAP-9`
- **Prevents:** GitHub Pages `404.html` SPA hacks, `HashRouter` SEO degradation, `/<repo>/` project-site subpath 404s, React 19 hydration mismatches on deep links, or hardcoded `pt-BR`/LTR formatting.
- **Rule:** A zero-extra-framework Vite 8 SSR (`vite build --ssr`) + `react-dom/server` prerender script in `web/src/ssg/` emits 56 real `index.html` files: `/` (site root locale chooser/redirect), 5 `/<locale>/` locale hubs, and 50 `/<locale>/<game>/index.html` routes across the 5 launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`) and 10 launch adapters, with localized metadata, `hreflang`, and `<html lang="..." dir="ltr|rtl">`. *(Planned extension: Epic 15 Story `15.3` adds 50 pre-rendered `/<locale>/<game>/flow/index.html` routes for the Longitudinal Cycle & Flow Matrix + Hypothesis Chat Workbench under the same `BASE_URL` / `hreflang` / offline cache rules.)* All internal links, canonical/`hreflang` URLs, PWA `start_url`/`scope`, and static data fetches resolve relative to `import.meta.env.BASE_URL` (supporting both root custom domains and `/<repo>/` GitHub Pages paths). Tool views (`dashboard` default, `xray`, `wheels`, `ever-won`, `odds`, `vault`, `settings`) route strictly via `?view=<tool>`, reserving `window.location.hash` exclusively for `UrlPackPayloadV1`. Pre-rendered HTML hydrates deterministically on the default `dashboard` shell before activating non-default `?view=` or `#v1=` overlays inside a client-only boundary. All numbers, currencies, odds, and dates format via native `Intl` bound to active locale and `DrawRules.currency`; layout spacing uses CSS Logical Properties.

### AD-6 — Zero-Bloat GitHub Pages Deployment, Tiered PWA Caching & Resilient Draw Ingestion [ADOPTED]

- **Binds:** `CAP-1`, `CAP-8`
- **Prevents:** `gh-pages` history bloat, GitHub Release browser CORS failures, stale SW draw lock-in, 60-day Actions cron-rot, or silent WAF `HTTP 403` failures.
- **Rule:** Deploy `web/` via `actions/configure-pages` → `actions/upload-pages-artifact` (`retention-days: 1`) → `actions/deploy-pages` within GitHub Pages' 1 GB site / 100 GB/month bandwidth envelope. Incremental draw snapshots persist exclusively in a **single-commit force-pushed orphan `data` branch** ingested into `web/public/data/` at Pages build time (never browser-fetched directly from GitHub Releases). Automated feeds must pass a live GitHub Actions feed-availability probe (`FeedProbeReportV1`) before locking, include a `workflow_dispatch` manual sync trigger to counter GitHub's 60-day cron auto-disable, enforce a monotonic `contestId` guard, surface a **"Last Synced Draw"** freshness badge with cadence-derived stale-feed alerts, and support first-class client-side CSV/JSON import. `vite-plugin-pwa@2.0.0` separates caching tiers: precache only the shared JS/CSS app shell, self-hosted `.woff2` fonts, and `DrawRulesV1`; use `NetworkFirst` (falling back to cache/Dexie) for mutable draw snapshots; use `CacheFirst` for immutable versioned `CoveringDesignV1` tables; and surface a non-disruptive SW update prompt.

### AD-7 — Safari/iOS ITP 7-Day Storage Eviction & iOS Jetsam Memory Resilience [ADOPTED]

- **Binds:** `CAP-2`, `CAP-5`, `CAP-8`
- **Prevents:** Silent 7-day WebKit ITP wipes, destructive Vault overwrites, multi-tab drift, theme FOUC, or iOS Safari Jetsam tab kills during 100,000-trial Monte Carlo runs.
- **Rule:** All client persistence flows through a single repository facade in `web/src/storage/` backed by Dexie 4 (6 stores: `games`, `presets`, `analyses`, `settings`, `cache`, `metadata`) with transparent in-memory `Map` fallback, invoking `navigator.storage?.persist?.()` on initialization alongside contextual iOS "Add to Home Screen" guidance. Dexie `analyses` cache keys include `(gameSlug, datasetRevision)` and invalidate on revision bumps. To prevent theme FOUC without violating single-facade ownership, `web/src/storage/` mirrors the resolved theme token to `localStorage['p4_theme']` on `settings`/Vault writes, read once by an inline pre-paint `<script>` in the SSG HTML shell. User-authored stores (`presets` keyed by record type + `settings`) define `VaultExportV1`, separated from synced/derived stores (`games`, `analyses`, `cache`, `metadata`); Vault import defaults to non-destructive `merge` (UUID upsert, `updatedAt` LWW) with explicit user-confirmed `replace` mode and `BroadcastChannel` multi-tab sync (graceful no-op fallback). `UrlPackPayloadV1` uses `#v1=<base64url>`, decodes globally on any route via a non-destructive import banner, and enforces a `<= 4 KB` cap (prompting Vault JSON download when exceeded). Worker payloads strip raw draw arrays via `trimAnalysis()` before `postMessage`, and Monte Carlo executes with bounded streaming chunk sizes and `O(1)` running accumulators so 100,000 trials complete safely within mobile Jetsam limits (capping above-100k stress runs on constrained devices with an inline notice).

### AD-8 — Inline Equal-Probability Honesty, Non-Commercial Compliance & Zero-PII Boundary [ADOPTED]

- **Binds:** `CAP-3`, `CAP-4`, `CAP-6`, `CAP-8`, `CAP-9`
- **Prevents:** Gambler's fallacy UX, Brazil Law 14,790/2023 (SPA/MF) or UKGC/ASA regulatory breaches, Google Ads `*.github.io` AUP violations, or PII leaks via syndicate sheets or exports.
- **Rule:** Generator, filter, and wheel controls render a non-dismissible inline equal-probability notice inside the interactive control surface alongside responsible-play disclaimers resolved by `(game.jurisdiction, active locale)` with a universal baseline. The web app contains zero ads, zero affiliate or operator links, zero wager/payment facilitation, zero external telemetry, and zero user accounts. `VaultExportV1` and `UrlPackPayloadV1` enforce a strict schema allowlist rejecting/stripping PII fields (`fullName`, `email`, `phone`, `birthDate`, government IDs); syndicate sheets store only short non-PII alias labels (e.g., `Seat 1`, `Member A`) paired with an inline no-PII reminder, and `python3 scripts/check_no_pii.py` must pass in CI.

### AD-9 — Pure TS Default Bundle & Phase 2 Opt-In Lazy Pyodide ML Lab [ADOPTED]

- **Binds:** `CAP-2`, `CAP-5`, `CAP-8`
- **Prevents:** Multi-megabyte WASM initial load, 5–10s cold starts, or `SharedArrayBuffer`/COEP header breakage on header-free GitHub Pages.
- **Rule:** The default web bundle executes 100% in pure TypeScript Web Workers without `SharedArrayBuffer` or `coi-serviceworker`. Pyodide is strictly excluded from the default bundle and initial load; the planned Phase 2 Pyodide ML Lab loads exclusively on explicit user opt-in inside an isolated lazy worker.

### AD-10 — Observatory Visual & UX Contract Parity [ADOPTED]

- **Binds:** `CAP-6`, `CAP-9`
- **Prevents:** Cool-white/casino visual drift, external font CDN telemetry/offline breaks, illegible variable-width numbers, or print-slip regressions.
- **Rule:** All UI surfaces conform to root `DESIGN.md` (Light `#FAF4EA` / Dark `#15121F` tokens, self-hosted `.woff2` `Space Grotesk` / `Hanken Grotesk` / `JetBrains Mono` with `tabular-nums` and zero external font CDNs, printmaker offset shadows, WCAG 2.2 AA+, color paired with icon/text labels), `EXPERIENCE.md` interaction flows, and isolated `@media print` stylesheets for plain-paper A4/Letter cut-out bet slips.

### AD-11 — Zero-Dependency Accessible Inline SVG Charts [ADOPTED]

- **Binds:** `CAP-2`, `CAP-3`, `CAP-5`, `CAP-9`
- **Prevents:** Heavy third-party charting bundle bloat (`Chart.js`, `Recharts`, `D3`, `ECharts`), inconsistent `Intl` formatting, or accessibility regressions across Dashboard, Filter Studio, and Monte Carlo views.
- **Rule:** All analytical visualizations (frequency bars, 2D spatial board heatmaps, empirical filter histograms, cycle-stage progress, co-occurrence matrices, and Monte Carlo EV convergence plots) render as zero-dependency inline `<svg>` styled exclusively with `DESIGN.md` CSS custom properties and `tabular-nums`. Chart primitives accept raw typed data series plus locale/unit metadata so `<svg>` ticks and the keyboard-accessible **`View Data Table`** toggle share a single `Intl` formatting path, with `role="img"`, `<title>`, `<desc>`, and colorblind-safe text/icon pairings.

## Consistency Conventions

| Concern | Convention |
|---|---|
| **Naming** | `<cc>/<game>` (e.g., `us/powerball`) is the sole canonical internal key across `DrawRulesV1`, Worker RPC (`gameSlug`), Dexie stores, `VaultExportV1`, and `UrlPackPayloadV1`. `<cc>-<game>` is restricted strictly to URL path segments (`/en-US/us-powerball/?view=wheels`) and flat filenames under `web/public/data/`, converted exclusively via `toUrlSlug()` / `fromUrlSlug()` in `web/src/contracts/` (matching against the registered adapter list, never blind regex). Worker message types use `UPPER_SNAKE_CASE`; TS files use `kebab-case.ts`. |
| **Data & Formats** | Versioned contracts use `DrawRulesV1`, `CoveringDesignV1`, `FeedProbeReportV1`, `VaultExportV1`, and `UrlPackPayloadV1`; dates ISO-8601 (`YYYY-MM-DD`) in storage and `Intl.DateTimeFormat` in UI; untrusted CSV/JSON, Vault, and `#v1=` URL-hash imports enforce strict schema validation and file/row size bounds; Dexie uses forward-compatible `version(n)` migrations; monotonic `contestId` guard rejects regressions unless user CSV/JSON import explicitly overrides. |
| **State & Cross-Cutting** | Worker RPC requests (`INIT`, `ANALYZE`, `GENERATE`, `RANK`, `EVER_WON`, `BACKTEST`, `MONTE_CARLO`, `WHEEL`, `CANCEL`) and responses (`PROGRESS`, `RESULT`, `ERROR`, `CANCELLED`) carry `(jobId, gameSlug, datasetRevision)` and `payload` or structured `RpcError` (`code`, `message`, `recoverable`); `trimAnalysis()` runs before worker→main responses; all persistence routes through `web/src/storage/`; `?view=<tool>` owns tool navigation and `window.location.hash` owns `#v1=` `UrlPackPayloadV1` exclusively; zero external telemetry, font CDNs, or ad scripts. |
| **i18n & Styling** | Locale tags follow BCP-47 (`en-US`, `pt-BR`, `es`, `fr`, `de`); styling uses **CSS Modules (`*.module.css`) + `DESIGN.md` CSS custom properties** (zero CSS-in-JS or Tailwind) and CSS Logical Properties (`margin-inline-start`, `border-inline-start`) exclusively; theme resolves via `prefers-color-scheme` default + persisted override mirrored to `localStorage['p4_theme']`. |

## Environments & CI Gates

| Environment | Purpose | Verification & Operational Envelope |
|---|---|---|
| **`local`** | Developer & contributor authoring (`vite dev` in `web/`) | Reads local `DrawRulesV1` and fixture snapshots from `web/public/data/` exported via `web/scripts/`; `VITE_BASE_PATH=/`; zero backend required. |
| **`ci`** | Pull-request & release verification (GitHub Actions, `node >= 22.12.0`, `npm`) | Runs TypeScript `tsc --noEmit`, `vitest` unit/archetype tests, Python-vs-TS golden-master parity (`<= 1e-9`), `python3 scripts/check_no_pii.py`, 56-route Vite SSG build, `< 50 MB` initial artifact budget check, and Playwright E2E + WCAG 2.2 AA+ gate. |
| **`production`** | Public zero-backend PWA on GitHub Pages (`main` branch) | Published via `actions/deploy-pages` (`retention-days: 1`) using `VITE_BASE_PATH=/<repo>/` (or `/` on custom domain), ingesting snapshots from orphan `data` branch with scheduled + `workflow_dispatch` syncs. |

## Stack

*Versions verified live on `2026-11-28`; next scheduled re-check `2026-12-28`.*

| Name | Version |
|---|---|
| `node` (runtime floor for `i18next@27` + `vite@8`) | `>= 22.12.0` (`npm` canonical) |
| `vite` | `8.4.0` |
| `react` / `react-dom` | `19.3.1` |
| `typescript` | `5.x` (strict mode) |
| `react-i18next` | `18.0.3` |
| `i18next` | `27.2.10` |
| `dexie` | `4.4.7` |
| `vite-plugin-pwa` | `2.0.0` |
| `vitest` (unit + Python-vs-TS parity runner) | `4.x` |
| `pyodide` (Phase 2 opt-in lazy worker only) | `314.0.8` |

## Structural Seed

```mermaid
flowchart LR
  subgraph CI["GitHub Actions (Build & Sync)"]
    Probe["Live Feed-Availability Probe (FeedProbeReportV1)"] --> Feeds["Verified Open-Data Feeds"]
    P4["p4lottery engine/"] -->|"DrawRulesV1 + Fixtures"| Parity["Python-vs-TS Parity CI"]
    Feeds --> Data["Single-Commit Orphan data Branch"]
    P4 --> Data
    CDR["build-covering-designs.mjs (Verified Covers)"] --> Build["Vite 8 SSR/SSG Build (web/)"]
    Data -->|"CI-time ingest into public/data/"| Build
    Build -->|"actions/deploy-pages (retention-days: 1)"| Pages["GitHub Pages (56 Static Routes)"]
  end

  subgraph Client["Zero-Backend Browser PWA"]
    Pages --> App["React 19 + CSS Modules + Inline SVG + Self-Hosted Fonts"]
    CSV["User CSV / JSON Import (Validated)"] --> DB["web/src/storage/ (Dexie 4 + Map Fallback)"]
    App <--> DB
    DB -->|"INIT once per datasetRevision"| Worker["TS Web Worker (Lazy Fallback)"]
    App <-->|"Typed postMessage RPC"| Worker
    DB <--> Vault["VaultExportV1 JSON + #v1= URL Pack"]
  end
```

```text
web/
  scripts/            # DrawRulesV1 export, covering-design-records compiler, feed probe, parity runner
  public/data/        # Static DrawRulesV1 JSON, CI-ingested draw snapshots, compiled wheel tables
  src/
    contracts/        # DrawRulesV1, CoveringDesignV1, FeedProbeReportV1, VaultExportV1, UrlPackPayloadV1, slug & RPC types
    engine/           # Pure TS archetype-agnostic math, filters, wheels, backtest, Monte Carlo (lazy-imported on fallback)
    worker/           # Dedicated TS Web Worker + cooperative macrotask-yielding main-thread fallback
    storage/          # Single facade: Dexie 4 (6 stores), Map fallback, BroadcastChannel, p4_theme mirror, Vault/URL-hash codec
    i18n/             # 5 launch locale bundles (en-US, pt-BR, es, fr, de), Intl & RTL helpers
    ssg/              # Vite 8 SSR + react-dom/server prerenderer for 56 routes (/, /<locale>/, /<locale>/<game>/)
    ui/               # Observatory components (DESIGN.md tokens, CSS Modules, self-hosted fonts, inline SVG charts, A4 print)
```

## Capability → Architecture Map

| Capability / Area | Lives in | Governed by |
|---|---|---|
| `CAP-1` Universal game selection & resilient draw ingestion | `web/src/contracts/`, `web/src/storage/`, `web/public/data/` | `AD-1`, `AD-3`, `AD-6` |
| `CAP-2` Statistical diagnostics & regional analytical slices | `web/src/engine/`, `web/src/worker/`, `web/src/ui/` | `AD-2`, `AD-3`, `AD-7`, `AD-9`, `AD-11` |
| `CAP-3` 3-state pick grid, histogram filters & adherence scorer | `web/src/ui/`, `web/src/engine/`, `web/src/worker/` | `AD-2`, `AD-3`, `AD-8`, `AD-10`, `AD-11` |
| `CAP-4` Verified $C(v,k,t,m)$ covering wheels & simulator | `web/scripts/`, `web/src/engine/`, `web/src/worker/` | `AD-2`, `AD-3`, `AD-4`, `AD-8` |
| `CAP-5` Full-history checker, backtesting & Monte Carlo EV | `web/src/engine/`, `web/src/worker/`, `web/src/ui/` | `AD-2`, `AD-3`, `AD-7`, `AD-9`, `AD-11` |
| `CAP-6` Hypergeometric odds, tax/syndicate tools, paper-trading & A4 print | `web/src/engine/`, `web/src/storage/`, `web/src/ui/` | `AD-3`, `AD-7`, `AD-8`, `AD-10` |
| `CAP-7` 5-locale SSG routes, `Intl` formatting & RTL plumbing | `web/src/ssg/`, `web/src/i18n/` | `AD-5` |
| `CAP-8` Offline PWA, Dexie/Map fallback, Vault JSON & URL-hash | `web/src/storage/`, `vite-plugin-pwa` | `AD-6`, `AD-7`, `AD-8`, `AD-9` |
| `CAP-9` Observatory Light/Dark UI, WCAG 2.2 AA+ & disclaimers | `web/src/ui/`, `DESIGN.md`, `EXPERIENCE.md` | `AD-5`, `AD-8`, `AD-10`, `AD-11` |

## Deferred

- **Rust/WASM hot-loop acceleration:** Deferred pending pure-TypeScript Web Worker profiling on 1M+ Monte Carlo trials or on-the-fly covering optimization; revisit only if profiling demonstrates an actionable client bottleneck.
- **Phase 2 opt-in Pyodide ML Lab protocol & model subset:** Excluded from MVP initial load (`AD-9`); worker isolation boundary and selectable model list wait for Phase 2 epic planning.
- **Additional jurisdictions & locales beyond launch roster:** Expansion beyond `p4lottery`'s 10 existing BR/US/EU adapters and 5 launch locales (including RTL locales such as `ar-SA`) waits for post-MVP rollout; `DrawRulesV1` and RTL/CSS Logical Properties plumbing land in MVP.
- **PR preview deployment environments:** Deferred; PRs validate via CI build, parity, No-PII, and Playwright E2E gates against local/ephemeral builds rather than per-PR preview URLs.
- **Component-level React state, fine-grained CSS Module decomposition & CI workflow YAML mechanics:** Owned by downstream epic/story implementation and `web/src/contracts/`, not fixed at feature-spine altitude.
