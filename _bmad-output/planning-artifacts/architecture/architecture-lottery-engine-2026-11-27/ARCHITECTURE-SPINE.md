---
name: 'lottery-analytics-web-pwa'
type: architecture-spine
purpose: build-substrate
altitude: feature
paradigm: 'Offline-First Static SSG + Off-Main-Thread Worker Engine + Shared DrawRules Contract'
scope: 'Multi-Language Global Lottery Analytics Web App (p4lottery Web Edition under web/)'
status: final
created: '2026-11-27'
updated: '2026-11-27'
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
---

# Architecture Spine — lottery-analytics-web-pwa

## Design Paradigm

**Offline-First Static SSG + Off-Main-Thread Worker Engine + Shared `DrawRules` Contract.**

A zero-backend static PWA hosted on GitHub Pages under `web/` inside the `p4lottery` monorepo. Build-time SSG emits real HTML per localized game route, pure TypeScript Web Workers execute all statistical/combinatorial workloads off the UI thread with main-thread fallback, and a universal `DrawRulesV1` JSON schema exported from Python `engine/` enforces numerical and archetype parity.

| Layer | Responsibility | Directory / Boundary |
|---|---|---|
| **Contract & Build Pipeline** | Export `DrawRulesV1`, verified draw snapshots, compiled covering tables, and golden-master parity fixtures | `engine/` (Python source of truth) → `web/scripts/` |
| **Static Delivery & Routing** | Pre-render `/<locale>/<game>/index.html` routes with localized metadata, `hreflang`, and PWA precache | `web/src/ssg/`, `web/dist/` → GitHub Pages |
| **Presentation & i18n Shell** | Observatory UI (`DESIGN.md` / `EXPERIENCE.md`), `react-i18next` + `Intl` formatting, RTL logical layout | `web/src/ui/`, `web/src/i18n/` |
| **Off-Main-Thread Compute** | Pure TS analytics, filtering, wheeling, backtesting, and Monte Carlo via typed `postMessage` RPC | `web/src/worker/`, `web/src/engine/` |
| **Client Persistence & Portability** | Dexie IndexedDB (6 stores) with `Map` fallback, Vault JSON export/import, and URL-hash packs | `web/src/storage/` |

## Invariants & Rules

```mermaid
flowchart TD
  Engine["Python engine/ (DrawRulesV1 + Fixtures)"] -->|"build-time export"| Contracts["web/src/contracts/ (DrawRulesV1 + Types)"]
  CDR["MIT covering-design-records"] -->|"build-time compile"| Assets["web/public/data/ (Rules, Draws, Wheels)"]
  UI["web/src/ui/ (React 19 + i18next + DESIGN.md)"] -->|"typed postMessage RPC"| Worker["web/src/worker/ (TS Worker + Main-Thread Fallback)"]
  UI -->|"read/write"| Storage["web/src/storage/ (Dexie 4 + Map + Vault)"]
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
- **Prevents:** UI thread freezes, stale `comlink@4.4.2` lock-in, un-cancellable long jobs, or stale cross-game responses during rapid route switches.
- **Rule:** Heavy compute (`INIT`, `ANALYZE`, `GENERATE`, `RANK`, `BACKTEST`, `MONTE_CARLO`, `WHEEL`, `CANCEL`) executes through a zero-dependency typed `postMessage` RPC wrapper returning discriminated worker→main envelopes (`PROGRESS`, `RESULT`, `ERROR`, `CANCELLED`). Every compute request and response carries `jobId` and `gameSlug`; mismatched-`gameSlug` responses are rejected/discarded. Long loops yield cooperatively every `~40 ms`, `Worker` construction failures fall back transparently to chunked main-thread execution, and UI components never import heavy `web/src/engine/` pipelines directly.

### AD-3 — Universal `DrawRulesV1` Contract ($N > 64$) & Python-vs-TS Parity CI [ADOPTED]

- **Binds:** `CAP-1`, `CAP-2`, `CAP-3`, `CAP-4`, `CAP-5`, `CAP-6`
- **Prevents:** Hardcoded pool limits ($N \le 64$), 1-based indexing assumptions, single-pool lock-in, or numerical drift between Python and TypeScript.
- **Rule:** All analytics, filters, wheel solvers, and UI views operate exclusively on `DrawRulesV1` JSON exported from `engine/`, representing number sets with `BigInt` or dynamically sized `Uint32Array` words to support all 6 archetypes (sparse, high-density, zero-indexed, multi-pool/bonus, multi-draw, categorical) and `matrixEras[]`. CI must pass golden-master parity assertions (`<= 1e-9` tolerance) between Python `engine/` and TypeScript across at least `br/mega-sena`, `br/lotofacil`, `us/powerball`, and `br/lotomania`.

### AD-4 — Build-Time MIT `covering-design-records` Compiler [ADOPTED]

- **Binds:** `CAP-4`
- **Prevents:** Exceeding GitHub Pages' 1 GB site limit with retired 2.7 GB LJCR archives or shipping unverified random wheel closures.
- **Rule:** Covering wheels ($C(v,k,t)$ and lottery coverings $C(v,k,t,m)$) compile at build time from MIT-licensed `WynandVStaden/covering-design-records` (~960 KB source) into compact static JSON tables served on demand; runtime wheeling instantiates verified designs and never substitutes unverified random closures for claimed guarantees.

### AD-5 — Build-Time SSG for 50 `/<locale>/<game>/` Routes & RTL/`Intl` Plumbing [ADOPTED]

- **Binds:** `CAP-7`, `CAP-9`
- **Prevents:** GitHub Pages `404.html` SPA hacks (HTTP 404 on deep links), `HashRouter` SEO degradation, or hardcoded `pt-BR`/LTR formatting.
- **Rule:** Vite SSG pre-renders real `index.html` files for every `/<locale>/<game>/` combination across the 5 launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`) and 10 launch adapters (50+ routes), emitting localized metadata, `hreflang`, and `<html lang="..." dir="ltr|rtl">`. All numbers, currencies, odds, and dates format via native `Intl` bound to active locale and `DrawRules.currency`; all layout spacing and rails use CSS Logical Properties.

### AD-6 — Zero-Bloat GitHub Pages Deployment, Pre-Lock Feed Probe & First-Class CSV/JSON Import [ADOPTED]

- **Binds:** `CAP-1`, `CAP-8`
- **Prevents:** `gh-pages` branch history bloat, Actions artifact quota exhaustion, silent WAF `HTTP 403` sync failures, or stale-feed lock-in.
- **Rule:** Deploy `web/` via `actions/configure-pages` → `actions/upload-pages-artifact` (`retention-days: 1`) → `actions/deploy-pages`, storing incremental draw snapshots in a single-commit force-pushed orphan `data` branch or Release asset within GitHub Pages' 1 GB site / 100 GB/month bandwidth envelope. Automated feeds must pass a live GitHub Actions feed-availability probe before locking; every game surfaces a **"Last Synced Draw"** freshness badge, enforces a monotonic contest-ID guard, and supports first-class client-side CSV/JSON import.

### AD-7 — Safari/iOS ITP 7-Day Storage Eviction & iOS Jetsam Memory Resilience [ADOPTED]

- **Binds:** `CAP-2`, `CAP-5`, `CAP-8`
- **Prevents:** Silent 7-day WebKit ITP wipe of saved user state, split store ownership between feature UI and Vault codecs, or iOS Safari Jetsam tab termination during heavy scans.
- **Rule:** All client persistence flows through a single repository facade in `web/src/storage/` backed by Dexie 4 (6 stores: `games`, `presets`, `analyses`, `settings`, `cache`, `metadata`) with transparent in-memory `Map` fallback. User-authored state (`presets` keyed by record type for ticket packs, filter presets, paper-trades, and syndicate sheets, plus `settings`) defines the exact `VaultV1` export/import scope, strictly separated from synced/derived stores (`games`, `analyses`, `cache`, `metadata`), paired with URL-hash shareable ticket packs and contextual iOS "Add to Home Screen" PWA guidance. Worker payloads strip raw draw arrays via `trimAnalysis()` before `postMessage`, and constrained mobile environments enforce adaptive Monte Carlo/batch memory caps.

### AD-8 — Inline Equal-Probability Honesty, Non-Commercial Compliance & Zero-PII Boundary [ADOPTED]

- **Binds:** `CAP-3`, `CAP-4`, `CAP-6`, `CAP-8`, `CAP-9`
- **Prevents:** Gambler's fallacy UX, Brazil Law 14,790/2023 (SPA/MF) or UKGC/ASA regulatory breaches, Google Ads `*.github.io` AUP violations, or PII leaks.
- **Rule:** Generator, filter, and wheel controls render an inline equal-probability notice directly inside the interactive control surface alongside localized responsible-play disclaimers. The web app contains zero ads, zero affiliate or operator links, zero wager/payment facilitation, zero user accounts, and zero PII in Vault JSON/URL-hash exports or tracked files (`python3 scripts/check_no_pii.py` must pass in CI).

### AD-9 — Pure TS Default Bundle & Phase 2 Opt-In Lazy Pyodide ML Lab [ADOPTED]

- **Binds:** `CAP-2`, `CAP-5`, `CAP-8`
- **Prevents:** Multi-megabyte WASM initial load, 5–10s cold starts, or `SharedArrayBuffer`/COEP header breakage on header-free GitHub Pages.
- **Rule:** The default web bundle executes 100% in pure TypeScript Web Workers without `SharedArrayBuffer` or `coi-serviceworker`. Pyodide is strictly excluded from the default bundle and initial load; the planned Phase 2 Pyodide ML Lab loads exclusively on explicit user opt-in inside an isolated lazy worker.

### AD-10 — Observatory Visual & UX Contract Parity [ADOPTED]

- **Binds:** `CAP-9`
- **Prevents:** Cool-white/casino visual drift, illegible variable-width numbers, or color-only accessibility failures.
- **Rule:** All UI surfaces conform to root `DESIGN.md` (Light `#FAF4EA` / Dark `#15121F` tokens, `Space Grotesk` / `Hanken Grotesk` / `JetBrains Mono` with `tabular-nums`, printmaker offset shadows, WCAG 2.2 AA+, color paired with icon/text labels) and `EXPERIENCE.md` interaction flows.

## Consistency Conventions

| Concern | Convention |
|---|---|
| **Naming** | Game slugs use `<cc>/<game>` in `DrawRulesV1` (e.g. `us/powerball`) and `<cc>-<game>` in URL paths (`/en-US/us-powerball/`); worker message types use `UPPER_SNAKE_CASE`; TS files use `kebab-case.ts`. |
| **Data & Formats** | Schema versioned via `DrawRulesV1` and `VaultV1`; dates ISO-8601 (`YYYY-MM-DD`) in storage and `Intl.DateTimeFormat` in UI; number sets stored as sorted integer arrays in JSON and `BigInt`/`Uint32Array` in hot worker paths; monotonic contest-ID guard rejects regressions unless user CSV/JSON import explicitly overrides. |
| **State & Cross-Cutting** | Worker RPC requests and worker→main responses (`PROGRESS`, `RESULT`, `ERROR`, `CANCELLED`) carry `jobId`, `gameSlug`, `type`, and `payload` (or structured `RpcError` with `code`, `message`, `recoverable`), discarding responses whose `gameSlug` mismatches the active game; `trimAnalysis()` runs before returning worker payloads; all persistence routes through `web/src/storage/` where `VaultV1` serializes only `presets` (ticket packs, filter presets, paper-trades, syndicates) and `settings` and rejects/strips PII fields; zero external telemetry or ad scripts. |
| **i18n & Styling** | Locale tags follow BCP-47 (`en-US`, `pt-BR`, `es`, `fr`, `de`); CSS uses Logical Properties (`margin-inline-start`, `border-inline-start`) exclusively; theme tokens resolve from `DESIGN.md` CSS custom properties with `prefers-color-scheme` default + persisted override. |

## Stack

| Name | Version |
|---|---|
| `vite` | `8.4.0` |
| `react` | `19.3.1` |
| `react-i18next` | `18.0.3` |
| `i18next` | `27.2.10` |
| `dexie` | `4.4.7` |
| `vite-plugin-pwa` | `2.0.0` |
| `pyodide` (Phase 2 opt-in lazy worker only) | `314.0.8` |

## Structural Seed

```mermaid
flowchart LR
  subgraph CI["GitHub Actions (Build & Sync)"]
    Probe["Live Feed-Availability Probe"] --> Feeds["Verified Open-Data Feeds"]
    P4["p4lottery engine/"] -->|"DrawRulesV1 + Fixtures"| Parity["Python-vs-TS Parity CI"]
    Feeds --> Data["Orphan data Branch / Release Asset"]
    P4 --> Data
    CDR["MIT covering-design-records"] --> Build["Vite 8 SSG Build (web/)"]
    Data --> Build
    Build -->|"actions/deploy-pages (retention-days: 1)"| Pages["GitHub Pages (50+ Static Routes)"]
  end

  subgraph Client["Zero-Backend Browser PWA"]
    Pages --> App["React 19 + i18next + DESIGN.md"]
    CSV["User CSV / JSON Import"] --> App
    App <-->|"Typed postMessage RPC"| Worker["TS Web Worker (Main-Thread Fallback)"]
    App <--> DB["Dexie 4 IndexedDB (Map Fallback)"]
    App <--> Vault["Vault JSON + URL-Hash Share"]
  end
```

```text
web/
  scripts/            # DrawRulesV1 export, covering-design-records compiler, parity runner
  public/data/        # Static DrawRules JSON, draw snapshots, compiled wheel tables
  src/
    contracts/        # DrawRulesV1, VaultV1, Worker RPC envelope types
    engine/           # Pure TS archetype-agnostic math, filters, wheels, backtest, Monte Carlo
    worker/           # Dedicated TS Web Worker + cooperative chunked main-thread fallback
    storage/          # Dexie 4 (6 stores), Map fallback, monotonic guard, Vault/URL-hash codec
    i18n/             # 5 launch locale bundles (en-US, pt-BR, es, fr, de), Intl & RTL helpers
    ssg/              # Build-time route generator for /<locale>/<game>/index.html
    ui/               # Observatory components (DESIGN.md tokens, 3-state grid, X-Ray, A4 print)
```

## Capability → Architecture Map

| Capability / Area | Lives in | Governed by |
|---|---|---|
| `CAP-1` Universal game selection & resilient draw ingestion | `web/src/contracts/`, `web/src/storage/`, `web/public/data/` | `AD-1`, `AD-3`, `AD-6` |
| `CAP-2` Statistical diagnostics & regional analytical slices | `web/src/engine/`, `web/src/worker/` | `AD-2`, `AD-3`, `AD-7`, `AD-9` |
| `CAP-3` 3-state pick grid, histogram filters & adherence scorer | `web/src/ui/`, `web/src/engine/`, `web/src/worker/` | `AD-2`, `AD-3`, `AD-8`, `AD-10` |
| `CAP-4` Verified $C(v,k,t,m)$ covering wheels & simulator | `web/scripts/`, `web/src/engine/`, `web/src/worker/` | `AD-2`, `AD-3`, `AD-4`, `AD-8` |
| `CAP-5` Full-history checker, backtesting & Monte Carlo EV | `web/src/engine/`, `web/src/worker/` | `AD-2`, `AD-3`, `AD-7`, `AD-9` |
| `CAP-6` Hypergeometric odds, tax/syndicate tools, paper-trading & A4 print | `web/src/engine/`, `web/src/storage/`, `web/src/ui/` | `AD-3`, `AD-7`, `AD-8`, `AD-10` |
| `CAP-7` 5-locale SSG routes, `Intl` formatting & RTL plumbing | `web/src/ssg/`, `web/src/i18n/` | `AD-5` |
| `CAP-8` Offline PWA, Dexie/Map fallback, Vault JSON & URL-hash | `web/src/storage/`, `vite-plugin-pwa` | `AD-6`, `AD-7`, `AD-8`, `AD-9` |
| `CAP-9` Observatory Light/Dark UI, WCAG 2.2 AA+ & disclaimers | `web/src/ui/`, `DESIGN.md`, `EXPERIENCE.md` | `AD-5`, `AD-8`, `AD-10` |

## Deferred

- **Rust/WASM hot-loop acceleration:** Deferred pending pure-TypeScript Web Worker profiling on 1M+ Monte Carlo trials or on-the-fly covering optimization; revisit only if profiling demonstrates an actionable client bottleneck.
- **Phase 2 opt-in Pyodide ML Lab protocol & model subset:** Excluded from MVP initial load (`AD-9`); worker isolation boundary and selectable model list wait for Phase 2 epic planning.
- **Additional jurisdictions & locales beyond launch roster:** Expansion beyond `p4lottery`'s 10 existing BR/US/EU adapters and 5 launch locales (including RTL locales such as `ar-SA`) waits for post-MVP rollout; `DrawRulesV1` and RTL/CSS Logical Properties plumbing land in MVP.
- **Component-level React state, CSS module granularity & CI workflow YAML mechanics:** Owned by downstream epic/story implementation and `web-pwa-contracts.md`, not fixed at feature-spine altitude.
