---
id: SPEC-lottery-analytics-web-app-arch
parent: ./SPEC.md
type: architecture-companion
status: draft
updated: 2026-11-27
---

# Stack & Architecture — Multi-Language Global Lottery Analytics Web App

This companion defines the verified technical stack, dual-mode Web Worker protocol, universal `DrawRules` JSON contract, build-time SSG pipeline, and covering-design bundling for `p4lottery` Web Edition on GitHub Pages.

## 1. Verified Technology Stack

*Stack versions verified `2026-11-27`; earliest active version re-check: `2026-12-26`.*

| Layer | Choice | Version / Basis | Rationale |
|---|---|---|---|
| **Build & Bundler** | Vite (ES modules) | `vite@8.4.0` | Native ES-module Web Workers, fast static SSG prerendering, KB-scale output |
| **UI Runtime** | React + TypeScript | `react@19.3.1` | Componentized replacement for `bigfatalbear`'s 106.6 KB monolithic `ui.js` |
| **i18n & Localization** | `react-i18next` + `i18next` + `Intl` | `react-i18next@18.0.3`, `i18next@27.2.10` | Regional locale tags (`pt-BR`, `en-US`, `ar-SA`), native `Intl.NumberFormat`/`DateTimeFormat`, `<html dir="rtl\|ltr">`, CSS Logical Properties |
| **Local Persistence** | Dexie (IndexedDB) + `Map` fallback | `dexie@4.4.7` | 6 structured stores (`games`, `presets`, `analyses`, `settings`, `cache`, `metadata`), transparent memory fallback, monotonic draw-ID guard |
| **Offline PWA** | `vite-plugin-pwa` | `vite-plugin-pwa@2.0.0` | Supports `vite ^8.0`; offline app shell + home-screen install to bypass iOS ITP 7-day cap |
| **Worker RPC** | Typed `postMessage` RPC wrapper | Zero-dep (custom) | Locked decision: drop stale `comlink@4.4.2` (last published `2024-11-07`) in favor of a tiny zero-dep typed `postMessage` wrapper with native `CANCEL` and `PROGRESS` streaming |
| **Optional Hot-Loop Accel** | Rust → WASM (opt-in) | Phase 2 (deferred) | Deferred pending profiling; reserved strictly for 1M+ Monte Carlo loops or on-the-fly covering optimization if TS profiles show bottlenecks |
| **Optional ML Lab** | Pyodide (opt-in lazy worker) | `pyodide@314.0.8` (Phase 2) | Planned Phase 2 opt-in "ML Lab" lazy-loaded in an isolated worker; strictly excluded from default page load |
| **Visual System** | `DESIGN.md` tokens | Authoritative | Adaptive Light (`#FAF4EA`) / Dark (`#15121F`) CSS custom properties, `Space Grotesk` / `Hanken Grotesk` / `JetBrains Mono` (`tabular-nums`) |

### Repository Layout, Compute Exclusions & CLI/Web Boundary

- **Monorepo Layout (`web/`):** The web app lives inside the `p4lottery` monorepo under `web/`, directly sharing exported `DrawRules` JSON contracts, covering-design build scripts, and the Python-vs-TS golden-master parity CI suite with `engine/`.
- **No Pyodide in Default Bundle (Phase 2 Opt-In ML Lab):** `pyodide@314.0.8` incurs a ~6–10+ MB uncompressed core (plus multi-MB scientific wheels), 2–5s minimal / 5–10+s heavy cold start with no persistent compiled WASM cache across reloads, and a 32-bit 2–4 GB WASM ceiling. Default UX executes 100% in pure TypeScript Web Workers; the planned Phase 2 Pyodide ML Lab loads strictly on explicit user opt-in inside an isolated worker with zero default-bundle impact.
- **Single Canonical CLI Boundary:** `./p4lottery` (Python `engine/`) remains the sole CLI utility. The `web/` app is a static browser companion consuming exported JSON contracts—never a parallel CLI. Heavy ML/Deep pipelines (outside the opt-in Phase 2 lab) and human-in-the-loop Caixa browser dispatch (`scripts/playwright_caixa_universal.py`) remain in `./p4lottery` CLI/Desktop.

## 2. System Architecture

```mermaid
flowchart LR
  subgraph Build["Build-Time CI (GitHub Actions)"]
    P4["p4lottery Python Engine"] -->|"Export DrawRules + Draws JSON"| Data["Orphan data Branch / Release Asset"]
    P4 -->|"Golden-Master Fixtures"| Parity["CI Parity Test (Python vs TS)"]
    CDR["WynandVStaden covering-design-records (MIT)"] -->|"Compact C(v,k,t,m) JSON"| SSG["Vite 8 SSG Build"]
    Feeds["Tier-1 Open-Data Feeds"] --> Data
    Data --> SSG
    SSG -->|"actions/deploy-pages (retention-days: 1)"| Pages["GitHub Pages (/<locale>/<game>/index.html)"]
  end

  subgraph Browser["Client Browser (Zero-Backend PWA)"]
    Pages --> UI["React 19 + i18next + DESIGN.md UI"]
    Import["User CSV / JSON Import"] --> UI
    UI <-->|"Typed RPC (PROGRESS / CANCEL)"| Worker["Dual-Mode TS Web Worker (Main-Thread Fallback)"]
    UI <--> DB["Dexie 4 IndexedDB (Memory Map Fallback)"]
    UI <--> Vault["Vault JSON Export & URL-Hash Share"]
  end
```

## 3. Dual-Mode Web Worker Protocol

Heavy analytics, filtering, wheel generation, and simulations run off the UI thread in a dedicated ES-module Web Worker, with automatic transparent fallback to chunked main-thread execution if `Worker` construction fails.

### Message Contract

| Type | Direction | Purpose |
|---|---|---|
| `INIT` | Main → Worker | Load `DrawRules`, draw history snapshot, and optional precomputed covering table |
| `ANALYZE` | Main → Worker | Exact $\chi^2$ uniformity p-values, delay Z-scores, 5-bucket cycles, p10–p90 bands, co-occurrence, spatial heatmap |
| `GENERATE` | Main → Worker | Filtered ticket generation (3-state `Variable/Fixed/Excluded` grid, histogram filter bands, deterministic/statistical presets) |
| `RANK` | Main → Worker | 4-pillar heuristic adherence scoring (`cycle`, `repetition`, `delay`, `structure`) + per-ticket `reasons[]`/`warnings[]` |
| `BACKTEST` | Main → Worker | 1-click *"Have My Numbers Ever Won?"* full-history scan since Draw #1 and strategy/filter historical replay |
| `MONTE_CARLO` | Main → Worker | Honest EV, hit-distribution, and bankroll convergence trials (adaptive trial cap on mobile) |
| `WHEEL` | Main → Worker | $(v,k,t)$ and lottery $(v,k,t,m)$ covering-design instantiation, budget reduction, and live conditional-guarantee simulation |
| `CANCEL` | Main → Worker | Abort active job ID cleanly at the next cooperative yield boundary |
| `PROGRESS` | Worker → Main | Incremental completion percentage, phase label, and partial telemetry |

### Worker Resilience & Persistence Rules

- **Cooperative Chunk Yielding:** Long loops yield every `~40 ms` to check pending `CANCEL` flags, emit `PROGRESS`, and prevent UI freezes (in main-thread fallback) or watchdog kills.
- **`trimAnalysis()` Payload Stripping:** Strip raw draw-series arrays and intermediate scratch buffers before crossing `postMessage` so structured-clone overhead and mobile heap spikes stay bounded.
- **Adaptive Mobile Memory Caps:** Detect constrained mobile environments and cap concurrent worker batch sizes / Monte Carlo trial counts to avoid iOS Jetsam tab termination.
- **IndexedDB + Memory Fallback & Monotonic Guard:** Persist `games`, `presets`, `analyses`, `settings`, `cache`, and `metadata` in Dexie 4; transparently fall back to an in-memory `Map` when IndexedDB is unavailable (private browsing / quota errors). Reject incoming draw payloads whose latest contest ID is lower than the stored contest ID (monotonic guard) unless explicitly forced by a user CSV/JSON import.

## 4. Universal `DrawRules` JSON Contract

All web calculations operate strictly against a game-agnostic `DrawRules` JSON schema exported from `p4lottery`, banning hardcoded assumptions ($N=60$, $k=6$, 1-based indexing, single draw, fixed cost, or no bonus ball).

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

- **Arbitrary Pool Sizes ($N > 64$):** Represent number sets using `BigInt` bitmasks or dynamically sized `Uint32Array` words (`Math.ceil((max - min + 1) / 32)`). Never cap pools at 60–64 bits—supports Quina (`1..80`), Powerball (`1..69 + 1..26`), Mega Millions (`1..70 + 1..25`), and zero-indexed Lotomania (`00..99`, `drawCount: 20`, `minPick: 50`, `maxPick: 50`).
- **Archetype Coverage:** Supports zero-indexed pools (`min: 0`), distinct `drawCount` vs. `minPick`/`maxPick` ranges (Lotomania `20` drawn / `50` played, Lotofácil `15` drawn / `15..20` played), multiple independent `bonusPools[]` (EuroMillions `2/12`, +Milionária `2/6`), multi-draw events (`drawsPerEvent: 2` for Dupla Sena), categorical pools (`categoricalPools[]` for Dia de Sorte Month of Luck `1..12`), and `matrixEras[]` so historical filters isolate post-rule-change draws.
- **Python-vs-TS Golden-Master Parity CI:** CI exports canonical fixtures covering at least three distinct archetypes (`br/mega-sena`, `br/lotofacil`, `us/powerball`, plus `br/lotomania` for zero-indexing) and asserts parity between Python `engine/` and TypeScript worker outputs (exact $\chi^2$ p-values, delay Z-scores, hypergeometric odds, wheel guarantee checks) within `<= 1e-9` tolerance.

## 5. Static Pre-Rendering (SSG), Hosting & Data Pipeline

- **Build-Time SSG per `/<locale>/<game>/` Route (5 Launch Locales):** Pre-render real `index.html` files for every combination of the 5 launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`) and `p4lottery`'s 10 existing BR/US/EU game adapters (50+ localized game routes), with localized metadata, `<html lang="..." dir="ltr|rtl">` (full RTL/CSS Logical Properties plumbing ready for future RTL locales), and `hreflang` links. Never rely on GitHub Pages `404.html` SPA hacks (emits HTTP 404) or `HashRouter` (degrades crawlability).
- **Zero-Bloat GitHub Pages Deployment:** Deploy `web/` via `actions/configure-pages` → `actions/upload-pages-artifact` → `actions/deploy-pages` (waives the 10 builds/hr soft limit and avoids `gh-pages` branch history bloat). Explicitly set **`retention-days: 1`** on uploaded artifacts to stay safely under GitHub Actions storage quotas (500 MB Free / 2 GB Team).
- **Header-Free Compatibility:** GitHub Pages serves `Access-Control-Allow-Origin: *` and `Cache-Control: max-age=600` but disallows custom HTTP headers. Default TS Workers require no `SharedArrayBuffer`, avoiding `coi-serviceworker` COEP cross-origin asset breakage.
- **Live Feed-Availability Probe Gate & First-Class Import:** Before locking automated sync endpoints, run a live GitHub Actions runner probe across candidate global lottery feeds to verify non-WAF-blocked HTTP 200 availability. Store verified incremental draw snapshots in a single-commit force-pushed orphan `data` branch or GitHub Release asset fetched at build time (e.g., NY Open Data / Socrata for US Powerball & Mega Millions, official public CSV/JSON feeds, and `p4lottery` CLI exports), display a visible **"Last Synced Draw"** freshness badge per game, and provide **first-class client-side CSV/JSON import** so users are never blocked by upstream WAFs.
- **Covering-Design Asset Bundling:** Bundle compact, pre-verified static JSON wheel tables generated at build time from **`WynandVStaden/covering-design-records`** (MIT license, ~960 KB source, 600+ TSV records covering $C(v,k,t)$ and lottery coverings $C(v,k,t,m)$), avoiding the retired 2.7 GB CC BY 4.0 `dmgordo/LJCR` archive.
