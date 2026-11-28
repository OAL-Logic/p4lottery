---
id: SPEC-lottery-analytics-web-app
companions:
  - stack-and-architecture.md
  - game-archetypes-and-features.md
  - failure-modes-and-compliance.md
  - ../../../DESIGN.md
  - ../../../EXPERIENCE.md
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

- **Monorepo `web/` Layout & Static GitHub Pages Hosting:** Lives under `web/` in the `p4lottery` monorepo (sharing `DrawRules` JSON and Python-vs-TS golden-master parity CI) and deploys as a pure static site via artifact-based publishing (`actions/deploy-pages` with `retention-days: 1`) within GitHub Pages' 1 GB site and 100 GB/month bandwidth limits, ruling out backend servers, server-side databases, or custom HTTP response headers (see `stack-and-architecture.md`).
- **Pure TypeScript Client Compute & Zero-Dependency Worker RPC:** Core analytics, filtering, wheeling, backtesting, and simulation run in client-side TypeScript Web Workers over a zero-dependency typed `postMessage` wrapper (native cancellation and progress; no `comlink`) with main-thread fallback and mobile memory caps. Optional Rust/WASM acceleration is deferred pending profiling, and Pyodide is excluded from the default bundle (an opt-in lazy-loaded Pyodide ML Lab is planned for Phase 2) (see `stack-and-architecture.md`).
- **Universal `DrawRules` Parity & Launch Roster:** All engine pipelines operate on a game-agnostic `DrawRules` contract supporting arbitrary pool sizes ($N > 64$), zero-indexing, bonus pools, multi-draw events, categorical attributes, and matrix-change eras, launching with `p4lottery`'s 10 existing BR/US/EU adapters and validated via Python-vs-TypeScript golden-master parity CI (see `stack-and-architecture.md` and `game-archetypes-and-features.md`).
- **Build-Time Static Pre-Rendering (SSG) & 5-Locale Launch:** Every `/<locale>/<game>/` route is pre-rendered at build time into real HTML files across 5 launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`) with full `Intl` and RTL/CSS Logical Properties plumbing, ruling out GitHub Pages `404.html` SPA hacks and `HashRouter` URLs that degrade multi-language SEO (see `stack-and-architecture.md`).
- **WAF-Resilient Data Sourcing & Pre-Lock Feed Probe:** Automated draw updates must rely only on curated, non-WAF-blocked official open-data feeds verified by a live GitHub Actions feed-availability probe across global lotteries before locking automated sync feeds, paired with visible freshness badges and first-class client-side CSV/JSON import (see `failure-modes-and-compliance.md`).
- **Storage Eviction & Mobile Memory Resilience:** Saved state must support one-click Vault JSON export/import, URL-hash sharing, and PWA home-screen install guidance to counter Safari/iOS WebKit ITP 7-day IndexedDB eviction, while worker batch sizes remain bounded against iOS Jetsam tab kills (see `failure-modes-and-compliance.md`).
- **Radical Mathematical Honesty & Regulatory Compliance:** Generator and analytical surfaces must include inline equal-probability notices and localized responsible-gambling disclaimers (Brazil Law 14,790/2023 SPA/MF, UKGC/ASA), with zero paid ads, zero affiliate or operator links, and zero claims of improving winning odds (see `failure-modes-and-compliance.md`).
- **Zero PII Persistence & Observatory Visual/UX Parity:** No real Personal Identifiable Information may be persisted in tracked files or unredacted exports (`scripts/check_no_pii.py` must pass), and all UI surfaces and flows must conform to the adopted `../../../DESIGN.md` and `../../../EXPERIENCE.md` contracts (warm archival Light / starlight Dark, WCAG 2.2 AA+, tabular monospace numerics, no casino/finance styling).

## Non-goals

- **Prediction or Odds-Improvement Claims:** The app will not predict future winning numbers, claim a statistical edge over independent random draws, or use hype-driven winning-system marketing.
- **Default-Bundle Python or Heavy ML Execution:** Default-bundle Pyodide and heavy machine-learning/deep-learning strategies (`ml`, `deep` families) are excluded from the MVP initial load (an opt-in lazy-loaded Pyodide ML Lab is planned for Phase 2; heavy ML/deep training remains in `p4lottery` CLI/Desktop).
- **Browser-Based Automated Bet Placement:** Assisted Caixa Loterias Playwright bet-slip dispatch remains exclusively in `p4lottery` desktop scripts (`scripts/playwright_caixa_universal.py`).
- **Commercial Monetization, Paid Ads, or Operator Referrals:** No subscriptions, paywalls, Google Ads (incompatible with `*.github.io` gambling policy), affiliate links, or ticket-purchase redirections.
- **User Accounts, Cloud Sync, or Uncurated Global Scraper Farms:** No backend authentication, cloud user storage, or automated scraping of WAF-protected lottery portals across dozens of unsupported jurisdictions.

## Success signal

- A user on desktop or mobile opens a pre-rendered localized route across the 5 launch locales (e.g., `/en-US/us-powerball/` or `/pt-BR/br-lotofacil/`), runs diagnostics, builds and simulates a verified $(v,k,t,m)$ covering wheel, back-checks a ticket against every draw since Draw #1, and exports a portable Vault JSON—all offline-capable, matching `p4lottery` Python golden-master outputs, passing WCAG 2.2 AA+ and No-PII checks, and deploying cleanly from `web/` to GitHub Pages within its 1 GB site limit.
