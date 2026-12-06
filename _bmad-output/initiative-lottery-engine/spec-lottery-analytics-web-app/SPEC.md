---
id: SPEC-lottery-analytics-web-app
companions:
  - stack-and-architecture.md
  - game-archetypes-and-features.md
  - failure-modes-and-compliance.md
  - ../../../DESIGN.md
  - ../../../EXPERIENCE.md
  - ../../planning-artifacts/architecture/architecture-lottery-engine-2026-11-27/ARCHITECTURE-SPINE.md
sources:
  - ../../planning-artifacts/research/competitive-lottery-analytics-web-app-2026-11-27/research.md
  - ../../planning-artifacts/research/competitive-lottery-analytics-web-app-2026-11-27/research-briefing.html
---

> **Canonical contract.** This SPEC and the files in `companions:` are the complete, preservation-validated contract for what to build, test, and validate. Source documents listed in frontmatter are for traceability — consult them only if you need narrative rationale or prose color this contract intentionally omits.

# Multi-Language Global Lottery Analytics Web App (`p4lottery` Web Edition)

## Why

Global lottery players and `p4lottery` users face a fragmented landscape: commercial tools lock basic wheeling and draw histories behind legacy Windows UIs, recurring paywalls, or hype-driven "odds improvement" claims, while existing open-source web apps are locked to single countries, pool ceilings of 60, and hardcoded single languages, and `p4lottery` itself has no browser or mobile PWA surface. This spec defines a utility-first, multi-language, zero-backend static web application hosted on GitHub Pages that pairs radical mathematical honesty with verifiable combinatorial and statistical utilities across global lottery archetypes—serving informed casual and analytical players as an open-source web companion to `p4lottery`.

## Capabilities

- **CAP-1**
  - **intent:** Users can select any supported global lottery across all six game archetypes (sparse single-pool, high-density single-pool, zero-indexed, multi-pool with bonus balls, multi-draw, and categorical attributes) or load custom historical draw files to inspect official or personal draw histories without hardcoded game limits.
  - **success:** Loading draw histories for at least three distinct archetypes (Mega-Sena 6/60, Lotofácil 15/25, Powerball 5/69+1/26) across the 10 launch adapters plus a user-supplied CSV/JSON file succeeds with visible last-synced draw freshness badges, rejects stale contest payloads, and produces zero pool-size or indexing errors.

- **CAP-2**
  - **intent:** Users can run exact statistical diagnostics—uniformity tests, delay metrics, cycle-stage tracking, spatial board heatmaps, co-occurrence tables, and regional analytical slices (matrix-era filtering, weekday splits, rolling windows, and arithmetic complexity)—to evaluate historical draw distributions transparently.
  - **success:** Running diagnostics on any supported game completes without blocking UI interaction, supports cooperative cancellation mid-run, and matches `p4lottery` Python golden-master fixtures on exact $\chi^2$ p-values, delay Z-scores, and regional filter counts within defined numerical tolerance.

- **CAP-3**
  - **intent:** Users can classify numbers across main and bonus pools as variable, fixed, or excluded, adjust combinatorial filter bounds overlaid on empirical historical histograms with a one-click recommended band, and generate or score candidate tickets with transparent heuristic rationales.
  - **success:** Applying fixed/excluded anchors and histogram-overlaid filter bounds prunes out-of-band tickets, outputs per-ticket adherence scores with explicit reasons and warnings, and displays an inline equal-probability notice directly inside the generator controls.

- **CAP-4**
  - **intent:** Users can construct mathematically verified combinatorial covering wheels ($C(v,k,t)$ and lottery coverings $C(v,k,t,m)$), including budget-constrained and key-number modes, compare ticket counts and costs against full wheels, and verify conditional win guarantees interactively.
  - **success:** Completing the 3-step wheel workflow (pick pool, generate covering set, draw simulated results) demonstrates the stated $t$-if-$m$ guarantee across repeated simulated draws and reports exact ticket and cost savings versus a full wheel.

- **CAP-5**
  - **intent:** Users can back-check any single or multi-pick ticket against every historical draw since Draw #1 ("Have My Numbers Ever Won?"), run historical strategy backtests, and execute Monte Carlo expected-value simulations to inspect long-run return distributions.
  - **success:** Checking a ticket returns exact prize-tier hit counts across the full draw archive since Draw #1, and running a 100,000-trial Monte Carlo simulation streams progress, honors cancellation, and completes within mobile memory limits without terminating the browser tab.

- **CAP-6**
  - **intent:** Users can inspect interactive multi-pick hypergeometric odds and cost tables with mathematical explainers, calculate jackpot cash-vs-annuity tax payouts, track virtual paper-traded tickets across subsequent draws, coordinate syndicate splits, and print plain-paper A4 cut-out bet slips.
  - **success:** Multi-pick odds/cost tables match exact hypergeometric values, tax and syndicate calculators produce verified net shares in localized currency, paper-traded tickets auto-evaluate when new draws load, and A4 cut-out print output renders cleanly to standard paper.

- **CAP-7**
  - **intent:** Users worldwide can access localized interfaces, region-appropriate number/currency/date formatting, and right-to-left layouts on directly linkable, search-indexable per-locale and per-game routes.
  - **success:** Navigating directly to any pre-rendered `/<locale>/<game>/` URL across all 5 launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`) returns HTTP 200 with localized metadata, formats numbers/currencies/dates per the active regional locale tag, and switches layout direction cleanly between LTR and RTL using logical spacing.

- **CAP-8**
  - **intent:** Users can operate previously loaded games and tools offline while safeguarding saved tickets, presets, paper-trades, and syndicates against browser storage eviction via portable backups and shareable links.
  - **success:** Disconnecting from the network preserves access to cached games and analytical tools, and exporting/importing a Vault JSON file or opening a shareable URL-hash ticket pack reproduces identical saved state in a clean browser profile with zero server storage.

- **CAP-9**
  - **intent:** Users experience the `p4lottery` Observatory visual identity and interaction flows across adaptive Light and Dark modes with colorblind-safe semantics, tabular numeric legibility, and calm, non-commercial responsible-play framing.
  - **success:** Both Light and Dark themes meet WCAG 2.2 AA+ contrast, every color-coded metric pairs with a text label or icon, all lottery numbers and odds render in tabular monospace, and localized regulatory disclaimers appear without ads or operator links.

## Constraints

- **Monorepo `web/` Layout & Static GitHub Pages Hosting (`AD-1`, `AD-6`):** Lives under `web/` in the `p4lottery` monorepo (sharing `DrawRulesV1` JSON and Python-vs-TS golden-master parity CI; `./p4lottery` remains the sole CLI) and deploys as a pure static site via `actions/deploy-pages` (`retention-days: 1`) within GitHub Pages' 1 GB site and 100 GB/month bandwidth limits, ingesting draw snapshots from a single-commit orphan `data` branch at build time (never browser-fetched from Releases) and ruling out backend servers or custom HTTP headers (see `stack-and-architecture.md` and `ARCHITECTURE-SPINE.md`).
- **Pure TypeScript Client Compute & Zero-Dependency Worker RPC (`AD-2`, `AD-9`):** Heavy compute (`INIT`, `ANALYZE`, `GENERATE`, `RANK`, `EVER_WON`, `BACKTEST`, `MONTE_CARLO`, `WHEEL`, `CANCEL`) executes in pure TypeScript Web Workers over a zero-dependency typed `postMessage` wrapper with `(jobId, gameSlug, datasetRevision)` fencing, `~40 ms` macrotask yields, latest-wins `RANK`/`GENERATE`, sole draw hydration via `web/src/storage/` (`INIT` once per revision), and lazy dynamic `import()` main-thread fallback. Optional Rust/WASM acceleration is deferred pending profiling, and Pyodide (`314.0.8`) is excluded from the default bundle (Phase 2 opt-in lazy worker only) (see `stack-and-architecture.md`).
- **Universal `DrawRulesV1` Parity, Verified Wheels & Launch Roster (`AD-3`, `AD-4`):** All engine pipelines operate on `DrawRulesV1` supporting arbitrary pool sizes ($N > 64$, 0-based bitset offset `value - pool.minNumber`), canonical `contestId` with `draws: DrawOutcome[]` (ordered `pools: number[][]` + `attributes`), `eraScope: 'active'` default (per-draw era lookup in `EVER_WON`/backtests), `BigInt`/log-gamma combinatorics, and 0-based exhaustively verified `CoveringDesignV1` wheel tables (`web/scripts/build-covering-designs.mjs` -> `web/public/data/covering/`, `source: 'mit-records' | 'generated-verified'`, optional MIT `WynandVStaden/covering-design-records` component ingest and `recordSize` annotation, zero unverified closures) with explicit secondary/categorical attachment (`fixed`/`round-robin`/`cartesian`) and recoverable `WHEEL_DESIGN_UNAVAILABLE`. Launches with `p4lottery`'s 10 existing BR/US/EU adapters validated by Python-vs-TS parity CI (`<= 1e-9` deterministic; `SplitMix64`/bounded convergence stochastic) (see `stack-and-architecture.md` and `game-archetypes-and-features.md`).
- **Build-Time Vite 8 SSG (56 Routes) & Query-Param Tool Routing (`AD-5`):** Vite 8 SSR + `react-dom/server` pre-renders 56 real `index.html` routes (`/`, 5 `/<locale>/`, 50 `/<locale>/<game>/`) across 5 launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`) with `import.meta.env.BASE_URL`, deterministic `dashboard` hydration, `?view=<tool>` tool navigation (`dashboard`, `xray`, `wheels`, `ever-won`, `odds`, `vault`, `settings`) reserving `window.location.hash` exclusively for `#v1=` `UrlPackPayloadV1`, and full `Intl` + RTL/CSS Logical Properties plumbing—ruling out `404.html` SPA hacks and `HashRouter` (see `stack-and-architecture.md`).
- **WAF-Resilient Data Sourcing, Tiered PWA Cache & Pre-Lock Feed Probe (`AD-6`):** Automated draw updates must rely only on curated, non-WAF-blocked official open-data feeds verified by a live GitHub Actions `FeedProbeReportV1` probe before locking, paired with `workflow_dispatch` manual sync, monotonic `contestId` guard, cadence-derived stale-feed alerts, tiered `vite-plugin-pwa@2.0.0` caching, and first-class client-side CSV/JSON import (see `failure-modes-and-compliance.md`).
- **Storage Eviction & Mobile Memory Resilience (`AD-7`):** All persistence routes through `web/src/storage/` (Dexie 4 6 stores with `analyses` keyed by `(gameSlug, datasetRevision)` + `Map` fallback, `navigator.storage?.persist?.()`, `p4_theme` pre-paint mirror, merge-default `VaultExportV1` + `BroadcastChannel`, `#v1=` 4 KB cap, and iOS home-screen install guidance), while `trimAnalysis()` and `O(1)` streaming 100k Monte Carlo accumulators guard against iOS Jetsam tab kills (see `failure-modes-and-compliance.md`).
- **Radical Mathematical Honesty & Regulatory Compliance (`AD-8`):** Generator, filter, and wheel controls render non-dismissible inline equal-probability notices alongside responsible-gambling disclaimers resolved by `(game.jurisdiction, locale)` (Brazil Law 14,790/2023 SPA/MF, UKGC/ASA), with zero paid ads, zero affiliate or operator links, zero external telemetry, zero accounts, and zero odds-improvement claims (see `failure-modes-and-compliance.md`).
- **Zero PII, Observatory Visual/UX Parity & Accessible Inline Charts (`AD-8`, `AD-10`, `AD-11`):** Strict PII allowlist in exports/URL packs, short non-PII syndicate seat aliases, and passing `scripts/check_no_pii.py` in CI; UI conforms to adopted `../../../DESIGN.md` and `../../../EXPERIENCE.md` via CSS Modules + `DESIGN.md` tokens, self-hosted `.woff2` fonts (zero external font CDNs), isolated `@media print` slips, and zero-dependency accessible inline `<svg>` charts sharing one `Intl` formatting path with a `View Data Table` toggle.

## Non-goals

- **Prediction or Odds-Improvement Claims:** The app will not predict future winning numbers, claim a statistical edge over independent random draws, or use hype-driven winning-system marketing.
- **Default-Bundle Python or Heavy ML Execution:** Default-bundle Pyodide and heavy machine-learning/deep-learning strategies (`ml`, `deep` families) are excluded from the MVP initial load (an opt-in lazy-loaded Pyodide ML Lab is planned for Phase 2; heavy ML/deep training remains in `p4lottery` CLI/Desktop).
- **Browser-Based Automated Bet Placement:** Assisted Caixa Loterias Playwright bet-slip dispatch remains exclusively in `p4lottery` desktop scripts (`scripts/playwright_caixa_universal.py`).
- **Commercial Monetization, Paid Ads, or Operator Referrals:** No subscriptions, paywalls, Google Ads (incompatible with `*.github.io` gambling policy), affiliate links, or ticket-purchase redirections.
- **User Accounts, Cloud Sync, or Uncurated Global Scraper Farms:** No backend authentication, cloud user storage, or automated scraping of WAF-protected lottery portals across dozens of unsupported jurisdictions.

## Success signal

- A user on desktop or mobile opens a pre-rendered localized route across the 5 launch locales (e.g., `/en-US/us-powerball/` or `/pt-BR/br-lotofacil/`), runs diagnostics, builds and simulates a verified $(v,k,t,m)$ covering wheel, back-checks a ticket against every draw since Draw #1, and exports a portable Vault JSON—all offline-capable, matching `p4lottery` Python golden-master outputs, passing WCAG 2.2 AA+ and No-PII checks, and deploying cleanly from `web/` to GitHub Pages within its 1 GB site limit.
