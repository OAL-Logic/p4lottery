# Web Edition requirement detail (R25-R39)

Original wording of R25-R39 before the 2026-12-06 EARS rewrite. The EARS lines in `initiative-lottery-engine.md` state the clause; this file holds the schemas, names, thresholds and counts that the children build and verify against.

## R25

R25 (FR25): Universal 6-Archetype Game Selection & `DrawRulesV1`: Select any of `p4lottery`'s 10 launch adapters across all 6 global archetypes (sparse single-pool, high-density single-pool, zero-indexed `00–99`, multi-pool/bonus ball, multi-draw, categorical attributes) using `<cc>/<game>` canonical internal keys (mapped to `<cc>-<game>` URLs/filenames via `toUrlSlug()`/`fromUrlSlug()`), canonical `contestId` records (`draws: DrawOutcome[]`, ordered `pools: number[][]` + optional `attributes`), and 0-based `BigInt`/multi-word `Uint32Array` bitmasks (`value - pool.minNumber`, $N > 64$).

## R26

R26 (FR26): Resilient Draw Ingestion & First-Class CSV/JSON Import: Load pre-synced static draw snapshots (CI-ingested from the single-commit force-pushed orphan `data` branch into `web/public/data/`, never browser-fetched from GitHub Releases) with visible `Last Synced: Draw #N (YYYY-MM-DD)` freshness badges, cadence-derived stale-feed alerts, `workflow_dispatch` manual sync triggers, monotonic `contestId` guard rejecting stale regressions, and client-side manual CSV/JSON draw import.

## R27

R27 (FR27): Exact Statistical Diagnostics & Spatial Heatmap: Compute exact upper-tail $\chi^2$ uniformity p-values (Lanczos `lnGamma` + incomplete gamma), delay/gap Z-scores, p10–p90 bands, 5-bucket cycle-stage tracking, co-occurrence tables (pairs/triples/quads, depth-capped on high-density games), and 2D spatial board heatmaps (defaulting to `eraScope: 'active'`).

## R28

R28 (FR28): Regional Analytical Slices: Support US matrix-era date filtering, EU day-of-week splits (e.g., Tue vs. Fri) & rolling windows (`20/50/100/All`), and Asia combinatorial metrics (AC value, span, digit/root sums).

## R29

R29 (FR29): 3-State Pick Grid & Dual-Pool Anchors: Cycle numbers across main and bonus pools through `Variable → Fixed → Excluded` (plus categorical chips for Dia de Sorte and mirror-ticket hook for Lotomania `00–99`).

## R30

R30 (FR30): Histogram-Overlaid Filter Sliders & 4-Pillar Adherence Scorer: Adjust dual-thumb combinatorial filter bounds overlaid on empirical historical histograms with a 1-click `"Recommended"` p10–p90 snap, and rank/score candidates via the transparent 4-pillar scorer (`cycle 30%`, `repetition 25%`, `delay 20%`, `structure 25%`) emitting per-ticket `reasons[]`/`warnings[]`.

## R31

R31 (FR31): Verified $C(v,k,t,m)$ Covering Wheels & Budget/Key Modes: Construct mathematically verified covering wheels (`full`, `abbreviated`, `key`, `budget`) from build-compiled exhaustively verified `CoveringDesignV1` tables (`web/public/data/covering/`, `source: 'mit-records' | 'generated-verified'`, with optional MIT `WynandVStaden/covering-design-records` component ingest and `recordSize` annotation) storing 0-based indices (`0..v-1`), explicit secondary/categorical attachment (`fixed`/`round-robin`/`cartesian`), recoverable `WHEEL_DESIGN_UNAVAILABLE` errors, and exact ticket counts/cost savings vs. full wheels.

## R32

R32 (FR32): 3-Step Live Wheel Walkthrough & Guarantee Simulator: Execute `Pick → Generate → Check` with a `"Draw another simulated result"` button proving the conditional $t$-if-$m$ guarantee live on highlighted wheel tickets.

## R33

R33 (FR33): *"Have My Numbers Ever Won?"* Full-History Checker: Scan any single or multi-pick ticket (including bonus pools, categorical attributes, and multi-draw sub-draws) against every draw since Draw #1 using per-draw `matrixEra` ruleset lookup, reporting exact tier-by-tier hit counts and draw dates.

## R34

R34 (FR34): Historical Strategy Backtesting & Monte Carlo EV Simulation: Run multi-era historical backtests (per-draw `matrixEra` lookup) and `O(1)` streaming 100,000-trial Monte Carlo EV convergence simulations safely on desktop and mobile (capping above-100k stress runs on constrained devices with an inline notice) off-main-thread with streaming `PROGRESS`, macrotask `~40 ms` cooperative `CANCEL`, and `SplitMix64` stochastic parity.

## R35

R35 (FR35): Interactive Hypergeometric Odds/Cost Table & Tax Calculator: Render multi-pick (`minPick` to `maxPick`) exact `BigInt`/log-gamma hypergeometric odds and localized costs with expandable *"How it's calculated"* formula explainers, plus a Cash-vs-Annuity + Federal/State tax calculator.

## R36

R36 (FR36): Paper-Trading Ledger & Syndicate Split Sheet: Store virtual paper-traded ticket packs (auto-evaluated when new draws load) and multi-member syndicate share/prize split sheets using short non-PII seat aliases (e.g., `Seat 1`, `Member A`) with strict PII allowlist enforcement.

## R37

R37 (FR37): Plain-Paper A4 Cut-Out Printable Slips: Generate ink-efficient isolated `@media print` A4/Letter cut-out bet slips with exact grid marks, tabular numerals, and game/contest metadata.

## R38

R38 (FR38): 5-Locale SSG Routes, `?view=` Query Routing, `Intl` & RTL Plumbing: Serve 56 pre-rendered Vite 8 SSR + `react-dom/server` routes (`/`, 5 `/<locale>/` hubs, 50 `/<locale>/<game>/` routes) across 5 launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`) with `import.meta.env.BASE_URL` resolution, `?view=<tool>` query routing (`dashboard`, `xray`, `wheels`, `ever-won`, `odds`, `vault`, `settings`) reserving `window.location.hash` exclusively for `#v1=` `UrlPackPayloadV1`, deterministic `dashboard` hydration, `Intl.NumberFormat`/`Intl.DateTimeFormat`, localized prize tiers/disclaimers, and `<html dir="rtl|ltr">` logical-layout plumbing.

## R39

R39 (FR39): Offline PWA & Portable Vault Backup: Operate cached games and tools 100% offline via tiered `vite-plugin-pwa@2.0.0` caching (`Precache` shell/fonts/rules, `NetworkFirst` draws, `CacheFirst` wheels) + Dexie 4 (6 stores + `Map` fallback + `navigator.storage?.persist?.()`), and export/import merge-default `VaultExportV1` JSON (with `BroadcastChannel` multi-tab sync) and PII-free compressed `#v1=` URL-hash ticket packs (`UrlPackPayloadV1`, `<= 4 KB` cap).

# Non-functional requirement detail (NFR1-NFR16)

Original wording of NFR1-NFR16 before the 2026-12-06 EARS rewrite. The EARS lines in `initiative-lottery-engine.md` state the clause; this file keeps the full detail.

## NFR1

NFR1: Distilled inferences must complete in < 500ms (P99).

## NFR2

NFR2: Gateway PQC/MCP overhead must not exceed 20ms per request.

## NFR3

NFR3: 99.9% uptime for Astro-Quantum sidecar integration.

## NFR4

NFR4: 100% of agentic reasoning trajectories must be encrypted via PQC tunnels.

## NFR5

NFR5: Support up to 1,000 parallel MARL agents within a single Ray cluster.

## NFR6

NFR6: 3D visualization must handle 100k+ historical nodes with 60 FPS fluidity.

## NFR7

NFR7: 100% compatibility with Model Context Protocol 2.1 (JSON-RPC 2.0).

## NFR8

NFR8: Static Hosting Envelope: Published site strictly `< 1 GB` (`< 50 MB` initial artifact budget) and fits GitHub Pages' `100 GB/month` soft bandwidth envelope; zero backend servers, zero custom HTTP headers (`SharedArrayBuffer`/`coi-serviceworker` not required for default bundle; `AD-9`).

## NFR9

NFR9: UI Responsiveness & Cooperative Cancellation: All heavy compute (`INIT`, `ANALYZE`, `GENERATE`, `RANK`, `EVER_WON`, `BACKTEST`, `MONTE_CARLO`, `WHEEL`, `CANCEL`) runs in pure-TS Web Workers (with lazy dynamic `import()` chunked main-thread fallback; UI never imports `web/src/engine/` directly), fencing every request/response with `(jobId, gameSlug, datasetRevision)`, loading draws solely via `web/src/storage/` (`INIT` once per revision), yielding to the macrotask queue (`setTimeout(resolve, 0)` / `MessageChannel`) every `~40 ms` for prompt `CANCEL`, and using latest-wins superseding on `RANK`/`GENERATE` (`AD-2`).

## NFR10

NFR10: Python-vs-TS Numerical Parity: Deterministic math (`ANALYZE`, `RANK`, `EVER_WON`, deterministic `BACKTEST`, and `BigInt`/log-gamma hypergeometric odds) matches `p4lottery` Python golden-master fixtures within `<= 1e-9` tolerance across `br/mega-sena`, `br/lotofacil`, `us/powerball`, and `br/lotomania`; stochastic pipelines (`GENERATE`, `MONTE_CARLO`) validate parity via shared `SplitMix64` PRNG or bounded statistical convergence tolerances (`AD-3`).

## NFR11

NFR11: Mobile Memory / iOS Jetsam Safety: Worker strips raw draw arrays via `trimAnalysis()` before `postMessage` and executes Monte Carlo with bounded streaming chunk sizes and `O(1)` running accumulators so `100,000` trials complete safely within mobile iOS Safari Jetsam limits (capping above-100k stress runs on constrained devices with an inline stability notice; `AD-7`).

## NFR12

NFR12: Safari/iOS 7-Day ITP Eviction Resilience: `web/src/storage/` invokes `navigator.storage?.persist?.()` on initialization, and non-installed Safari/WebKit sessions with saved Vault data surface a non-blocking portability banner offering 1-click Vault JSON export, `#v1=` URL-hash copy (`<= 4 KB`), and "Add to Home Screen" PWA guidance (`AD-7`).

## NFR13

NFR13: SEO-Safe Pre-Rendering: Vite 8 SSR + `react-dom/server` pre-renders all 56 static routes (`/`, 5 `/<locale>/` hubs, 50 `/<locale>/<game>/index.html` routes) returning HTTP `200` with `import.meta.env.BASE_URL` resolution, localized `<title>`, `<meta>`, and `hreflang` tags, `?view=<tool>` query routing, and deterministic `dashboard` hydration—zero `404.html` SPA redirect hacks or `HashRouter` URLs (`AD-5`).

## NFR14

NFR14: Accessibility Floor: Both adaptive Light and Dark themes meet WCAG 2.2 AA+ (`>= 4.5:1` body, `>= 3:1` UI boundaries), keyboard/roving-`tabindex` pick grids, `aria-live="polite"` job status, zero-dependency inline `<svg>` charts (`AD-11`) with `<title>`/`<desc>` + shared-`Intl` `View Data Table` toggle, and `prefers-reduced-motion` support.

## NFR15

NFR15: Radical Math Honesty & Regulatory Compliance: Non-dismissible inline equal-probability notice inside generator/filter/wheel controls, responsible-play disclaimers resolved by `(game.jurisdiction, active locale)` with universal baseline (including Brazil Law 14,790/2023 SPA/MF & UKGC/ASA), strictly zero ads, zero affiliate/operator links, zero wager/payment facilitation, zero external telemetry/font CDNs, zero user accounts, and zero odds-improvement claims (`AD-8`, `AD-10`).

## NFR16

NFR16: Zero PII & Single Canonical CLI: Strict schema allowlist rejecting/stripping PII fields (`fullName`, `email`, `phone`, `birthDate`, government IDs) in `VaultExportV1` and `UrlPackPayloadV1`, short non-PII syndicate seat aliases only, `python3 scripts/check_no_pii.py` passes in CI, and `web/` never creates a competing CLI or embeds desktop Playwright dispatch (`AD-1`, `AD-8`).
