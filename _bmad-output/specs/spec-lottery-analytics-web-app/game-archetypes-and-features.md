# Game Archetypes, Feature Catalog & Design/i18n Alignment

Companion to [`SPEC.md`](./SPEC.md), [`DESIGN.md`](../../../DESIGN.md), and [`ARCHITECTURE-SPINE.md`](../../planning-artifacts/architecture/architecture-lottery-engine-2026-11-27/ARCHITECTURE-SPINE.md) (`AD-3`, `AD-4`, `AD-5`, `AD-8`, `AD-10`, `AD-11`). Defines the universal game-archetype contract, absorbed competitive and `p4lottery` capabilities, and visual/i18n bindings for the `p4lottery` Web Edition.

---

## 1. Global Game Archetype Matrix

All core analytics, filters, wheels, and UI components operate exclusively against the universal `DrawRulesV1` JSON schema (ported from `p4lottery`). Zero hardcoded assumptions for pool size $N$, pick count $k$, 1-based indexing, single-draw events, or absence of bonus pools. Bitmask operations use `BigInt` or dynamic multi-word `Uint32Array` indexed strictly by 0-based pool offset (`value - pool.minNumber`).

| Archetype | Reference Games | `DrawRulesV1` Contract Fields | Bitmask & Math Handling | Pluggable UI & Feature Overrides |
|---|---|---|---|---|
| **Sparse Single-Pool** | BR Mega-Sena (`6/60`), BR Quina (`5/80`) | `mainPool: { min: 1, max: N, drawCount: k, minPick, maxPick }`, `bonusPools: []`, `drawsPerEvent: 1` | Dynamic `Uint32Array` / `BigInt` ($N > 64$, 0-based offset); primes & Fibonacci generated dynamically up to $N$; `BigInt`/log-gamma hypergeometric $\binom{N}{k}$ tables | 2D spatial grid (`6×10`, `8×10`), full co-occurrence (pairs/triples/quads), 0-based `CoveringDesignV1` $C(v,k,t,m)$ wheels |
| **High-Density Single-Pool** | BR Lotofácil (`15/25`) | `mainPool: { min: 1, max: 25, drawCount: 15, minPick: 15, maxPick: 20 }`, `density: "high"` | Exact $\chi^2$ & previous-draw repeat distribution; co-occurrence auto-capped to pairs/top-K triples to prevent combinatorial/Jetsam blowup | `5×5` spatial heatmap; 3-state grid emphasizes Fixed/Excluded anchors; dense-pool `CoveringDesignV1` tables |
| **Zero-Indexed High-Volume** | BR Lotomania (`20/100` drawn, `50/100` played, `00–99`) | `mainPool: { min: 0, max: 99, zeroPad: 2, drawCount: 20, minPick: 50, maxPick: 50 }`, `supportsZeroMatchPrize: true` | 4-word `Uint32Array` / `BigInt` (`value - minNumber` = `0..99`); zero-hit prize tier included in odds & `EVER_WON` checker; co-occurrence capped to pairs only | `10×10` grid (`00`–`99`); pluggable *mirror-ticket* (`aposta espelho`) generator hook; strict worker chunk cap for 50-pick scoring |
| **Multi-Pool / Bonus Ball** | US Powerball (`5/69+1/26`), US Mega Millions (`5/70+1/25`), EU EuroMillions (`5/50+2/12`), BR +Milionária (`6/50+2/6`) | `mainPool` + `bonusPools: [{ id, min, max, drawCount, minPick, maxPick, labelKey }]`, `matrixEras[]` | Separate primary & bonus bitmasks (`pools: number[][]`); joint `BigInt`/log-gamma hypergeometric odds across `(mainMatch, bonusMatch)`; `eraScope: 'active'` default, per-draw `matrixEra` lookup in `EVER_WON`/backtests | 3-state pick grid renders primary & bonus sections; Specimen Balls distinguish primary vs. bonus (`specimen-ball-bonus`); wheels cover primary pool + explicit secondary attachment (`fixed`/`round-robin`/`cartesian`) |
| **Multi-Draw Single Event** | BR Dupla Sena (`2 × 6/50` per contest) | `drawsPerEvent: 2`; canonical contest uses single monotonic `contestId` with `draws: DrawOutcome[]` (each outcome has ordered `pools: number[][]` + optional `attributes`) | Monotonic `contestId` guard; analytics toggleable across `Draw 1`, `Draw 2`, or `Combined` | `EVER_WON` evaluates tickets against every `DrawOutcome` per contest and aggregates per-draw vs. combined hit counts |
| **Categorical Attributes** | BR Dia de Sorte (`7/31` + `1/12` Month of Luck) | `mainPool` + `categoricalPools: [{ id, values: [{ code, i18nKey }] }]`; outcomes/tickets carry `attributes: Record<string, string \| number>` | Independent $\chi^2$ uniformity and delay Z-scores on categorical distribution; combined prize-tier calculation | Categorical selector rendered as localized chips via `react-i18next`; wheels attach categorical picks via `fixed`/`round-robin`/`cartesian`; A4 printable slip adds categorical mark row |

**Multi-Archetype Verification Bar:** Every worker module, filter, wheel solver, and UI view must pass automated tests against at least 3 distinct archetypes (Mega-Sena `6/60`, Lotofácil `15/25`, Powerball `5/69+1/26`) plus Lotomania `00–99` for $N > 64$ and zero-index coverage.

---

## 2. Core Feature & Regional Utility Catalog

### 2.1 Absorbed Capabilities by Source

| Source | Capability | Specification & Behavioral Contract |
|---|---|---|
| **`bigfatalbear/lottery-analytics-engine`** | **Exact $\chi^2$ Uniformity Test** | Upper-tail $\chi^2$ p-value computed via Lanczos `lnGamma` + regularized incomplete gamma per pool (and per matrix era). |
| **`bigfatalbear`** | **Delay Z-Scores & p10–p90 Bands** | Per-number gap/delay Z-scores and empirical 10th–90th percentile central bands for structural metrics. |
| **`bigfatalbear`** | **5-Bucket Cycle-Stage Tracking** | Tracks fresh-share progression across 5 cycle buckets until full pool exhaustion. |
| **`bigfatalbear`** | **4-Pillar 0–100 Adherence Scorer** | Transparent heuristic blend (`cycle` 30%, `repetition` 25%, `delay` 20%, `structure` 25%) using Gaussian/band decay, emitting per-ticket `reasons[]` and `warnings[]`. |
| **`bigfatalbear`** | **2D Spatial Heatmap & Inline SVG Charts (`AD-11`)** | Zero-dependency inline `<svg>` charts (frequency, delay, sum histogram, parity, cycle, co-occurrence, Monte Carlo EV convergence) + 2D spatial heatmap styled with `DESIGN.md` CSS custom properties and `tabular-nums`, sharing one `Intl` formatting path between `<svg>` ticks and a keyboard-accessible **`View Data Table`** toggle (`role="img"`, `<title>`, `<desc>`). |
| **`bigfatalbear`** | **Anti-Gambler's-Fallacy UX** | Prominent localized non-prediction disclaimers (*"No prediction. No guarantee of prize."*) and neutral baseline framing. |
| **LotoSport** | **3-State Pick Grid (`Variable / Fixed / Excluded`)** | Single-tap/keyboard cycle (`Variable` → `Fixed` → `Excluded`) with ARIA labels and colorblind-safe icons/borders; generalizes across primary and bonus pools. |
| **LotoSport** | **Histogram-Overlaid Filter Sliders + 1-Click Recommended Band** | Range sliders (Sum, Parity, Consecutives, Repeats, AC Value, Span) drawn directly over empirical historical histograms with a 1-click `"Recommended"` p10–p90 snap. |
| **LotoSport** | **3-Step Live Wheel Walkthrough & Guarantee Simulator (`AD-4`)** | Guided `Pick → Generate → Check` flow displaying cost savings vs. full wheel, exhaustively verified 0-based `CoveringDesignV1` ($C(v,k,t,m)$ via `build-covering-designs.mjs`, `source: 'mit-records' | 'generated-verified'`) with explicit secondary/categorical attachment (`fixed`/`round-robin`/`cartesian`), disabled unsupported presets (`WHEEL_DESIGN_UNAVAILABLE`), and a `"Draw another simulated result"` button proving the conditional guarantee live. |
| **Só Matemática** | **1-Click *"Have My Numbers Ever Won?"* Checker (`AD-2`, `AD-3`)** | Dedicated `EVER_WON` Worker RPC scanning any single or multi-number ticket against full draw history since Draw #1 (including multi-draw outcomes, bonus pools, and per-draw `matrixEra` rulesets), reporting every historical prize-tier hit. |
| **Só Matemática** | **Hypergeometric Multi-Pick Odds & Cost Table + Explainer (`AD-3`)** | Interactive table scaling pick count ($k$ to `maxPick`) with exact `BigInt`/log-gamma combinatorial odds, ticket cost, and an expandable *"How it's calculated"* formula breakdown. |
| **Só Matemática** | **Co-Occurrence Analytics** | Most-drawn pairs, triples, and quads with automatic depth capping on high-density/high-volume archetypes. |
| **Só Matemática** | **Paper-Trading Simulator** | Virtual ticket packs stored in IndexedDB/Vault and scored automatically against newly synced or imported draws before real-money spend. |
| **Só Matemática** | **Plain-Paper A4/Letter Cut-Out Printable Slips (`AD-10`)** | Isolated `@media print` stylesheet generating clean cut-out bet slips with exact grid marks, game/contest metadata, and syndicate aliases—no pre-printed official card calibration needed. |
| **Só Matemática** | **Inline Equal-Probability Honesty (`AD-8`)** | Non-dismissible contextual notice (*"All combinations have equal probability"*) rendered directly inside generator, filter, and wheel controls, never hidden in a footer. |
| **Regional — US** | **Matrix-Era Filtering & Cash-vs-Annuity Tax Calculator** | Filter statistics by official pool-change eras (`eraScope: 'active'` default; per-draw era lookup in `EVER_WON`/backtests); calculate lump-sum cash vs. 30-year annuity payouts net of configurable federal/state tax rates. |
| **Regional — EU** | **Day-of-Week Splits & Custom Rolling Windows** | Split draw analytics by weekday (e.g., EuroMillions Tue vs. Fri), inspect dual-bonus distributions, and switch rolling windows (`20 / 50 / 100 / All` draws). |
| **Regional — Asia** | **AC Value, Span & Digit/Root-Sum Filters** | Compute and filter by Arithmetic Complexity (AC value), number span (`max - min`), and digit/root sums across any numeric pool. |
| **Regional — Global** | **Syndicate Split Sheet (`AD-8`)** | Multi-member pool tracker calculating cost per share and proportional prize splits; exportable as `VaultExportV1` JSON, `#v1=` URL hash, or printable sheet. Stores only short non-PII alias labels (e.g., `Seat 1`, `Member A`) with an inline no-PII reminder. |
| **Regional — Global** | **First-Class CSV/JSON Import & Vault Portability (`AD-7`)** | Client-side draw history import (resilient against upstream WAFs) + merge-default `VaultExportV1` JSON backup and `#v1=` URL-hash shareable ticket packs (`<= 4 KB` cap). |

### 2.2 `p4lottery` CLI / TUI / Desktop Parity Contract

| Capability Tier | Web App (TS Web Worker) | `p4lottery` Python CLI / TUI / Desktop | Sync / Parity Rule |
|---|---|---|---|
| **Game Registry & Draw Data** | Consumes static `DrawRulesV1` + draw snapshots exported by `p4lottery` | Canonical source of truth (`engine/adapters/<cc>/<game>.py`) | CI golden-master parity test compares Python vs. TS outputs on identical fixtures |
| **Statistical & Diagnostic Modules** | Exact $\chi^2$, delay Z-scores, 5-bucket cycles, `frequency`, `skips`, `sum_range`, `patterns`, `correlation`, `deviation`, `geometry`, `weekday`, `regime`, AC value, Observatory 3-altitude Ticket X-Ray | Full 40+ module suite + `popperian_governance` | Deterministic pipelines (`ANALYZE`, `RANK`, `EVER_WON`, deterministic `BACKTEST`, `BigInt`/log-gamma odds) match within `<= 1e-9` (`AD-3`) |
| **Wheeling & Covering Designs** | `full_wheel`, `abbreviated` (0-based `CoveringDesignV1` $C(v,k,t,m)$), `key_wheel`, `budget_wheel`, `evaluator`, `unfolded_bets` | Same algorithms + `wheels_wrg` batch scripts | Shared JSON ticket/wheel schema allows import/export between Web and `./p4lottery` |
| **Strategies & Simulation** | Deterministic/statistical presets, 4-pillar adherence scorer, historical backtester, `O(1)` streaming 100k Monte Carlo EV convergence (`AD-7`); **Phase 2:** opt-in lazy-loaded Pyodide (`314.0.8`) ML Lab in an isolated worker (`AD-9`) | All 5 families (`foundation`, `statistical`, `ml`, `deep`), `expert-suggest`, `replay` | Stochastic pipelines (`GENERATE`, `MONTE_CARLO`) validate parity via shared `SplitMix64` PRNG or bounded convergence tolerances (`AD-3`); default bundle stays pure TS |
| **Dispatch & Local Personal Profiles** | Plain-paper A4 printable slips, `VaultExportV1` JSON/CSV/`#v1=` URL-hash export; **zero PII** | Assisted Playwright Caixa dispatcher (`scripts/playwright_caixa_universal.py` for `br/*`); git-ignored local numerology (`personal.local.yaml`) | Browser automation and personal PII profiles never enter the static web app |

---

## 3. Design System & i18n Alignment

### 3.1 `DESIGN.md` Token & Adaptive Light/Dark Parity (`AD-10`, `AD-11`)

The web app adopts `p4lottery Observatory` (`DESIGN.md` is authoritative on all visual tokens; styled with **CSS Modules (`*.module.css`) + `DESIGN.md` CSS custom properties**—zero CSS-in-JS/Tailwind, zero cool-white/lavender drift, zero casino gold/neon glows, zero heavy Gaussian drop shadows):

- **Light Mode (*Archival Research Paper*):** Canvas `#FAF4EA`, Card `#FFFDF9`, Recessed Panel `#F3EAD9`, Ink `#1E1726` / `#655972`, Hairline `#E5D9C5`, Primary Indigo `#3730A3`, Accent Vermilion `#D9531E`, Hygiene Teal `#0F766E`, Warning `#B45309`, Error `#B91C1C`.
- **Dark Mode (*Starlight Chamber*):** Canvas `#15121F`, Card `#1E1A2C`, Recessed Panel `#272138`, Ink `#FAF5EE` / `#B2A6C4`, Hairline `#332B47`, Primary `#93A5FD`, Accent `#FF8254`, Hygiene `#4AD6C5`, Warning `#FBBF24`, Error `#F87171`.
- **Theme Switching (`AD-7`):** Defaults to `prefers-color-scheme`, supports manual toggle persisted in `web/src/storage/` and mirrored to `localStorage['p4_theme']` for a single pre-paint inline `<script>` in the SSG shell (zero FOUC), using tonal paper layering + printmaker offset shadow (`2px 3px 0px`).
- **Self-Hosted Typography (`AD-10`):** Self-hosted `.woff2` `Space Grotesk` (display, headlines, `label-caps`), `Hanken Grotesk` (analytical body, formula explainers, responsible-play notices), and `JetBrains Mono` with mandatory `font-variant-numeric: tabular-nums` on every specimen ball, odds ratio (`1 in 50,063,860`), $\chi^2$ p-value, AC score, and payout figure. Zero external font CDNs.
- **Core Components:**
  - *Specimen Balls:* `36px` desktop / `32px` mobile circular tokens; primary indigo border vs. bonus vermilion wash (`specimen-ball-bonus`), with colorblind-safe micro-labels (`ODD`/`EVN`, decade) in X-Ray mode.
  - *3-Second Ticket X-Ray:* `4px` accent inline-start rail, Specimen Balls, Lens/Preset pill, 3-tile Hygiene strip (Sum/Parity, AC Score, Contrarian/Adherence), and Honest Odds footer.
  - *Odds Reality & Fun-Budget Card* + *Dome Shutter Cool-Down Card:* Calm warm panels surfacing exact odds, session budget progress, and non-alarmist pause prompts.
- **Accessibility, Inline SVG Charts & Responsive Grid:** Strict WCAG 2.2 AA+ (`≥ 4.5:1` body, `≥ 3:1` UI boundaries, `2px` primary focus rings with `2px` offset). Color is never the sole carrier of meaning (3-state pick grid pairs color with distinct icons/borders/ARIA states; metrics pair with `✓`, `ODD`/`EVN`, `H₀`). All charts render as zero-dependency inline `<svg>` with `role="img"`, `<title>`, `<desc>`, and a keyboard-accessible **`View Data Table`** toggle sharing one `Intl` formatting path (`AD-11`). Responsive `4px`/`8px` grid: Desktop `≥1024px` (12-col, `1280px` max, `220px` sidebar), Tablet `768–1023px` (8-col, drawer), Mobile `<768px` (4-col, single-column X-Ray cards + sticky bottom bar), plus isolated `@media print` bet-slip layout.

### 3.2 Global i18n, `Intl` & RTL Rules (`AD-5`, `AD-8`)

- **Library, Launch Locales & 56 SSG Routes:** `react-i18next@18.0.3` + `i18next@27.2.10` launching with **5 initial locales** (`en-US`, `pt-BR`, `es`, `fr`, `de`) and Vite 8 SSR + `react-dom/server` build-time pre-rendering for 56 routes (`/`, 5 `/<locale>/`, 50 `/<locale>/<game>/index.html`) resolving via `import.meta.env.BASE_URL`, with full BCP-47 regional tag and RTL/`Intl` plumbing ready for future locales (e.g., `ar-SA`).
- **Tool View Query Routing & Hydration Boundary:** Tool views (`dashboard` default, `xray`, `wheels`, `ever-won`, `odds`, `vault`, `settings`) route strictly via `?view=<tool>`, reserving `window.location.hash` exclusively for `#v1=` `UrlPackPayloadV1`. Pre-rendered HTML hydrates deterministically on `dashboard` before activating non-default `?view=` or `#v1=` overlays in a client-only boundary.
- **Zero Hardcoded Formatting:** All numbers, currencies, odds, percentages, draw dates, and weekday names format through native `Intl.NumberFormat` and `Intl.DateTimeFormat` bound to active locale + `DrawRulesV1.currency`.
- **RTL & CSS Logical Properties:** `<html dir="rtl|ltr" lang="...">` set statically per pre-rendered route and updated dynamically on locale switch. All spacing, alignment, and border rails use CSS Logical Properties (`margin-inline-start`, `padding-inline-end`, `border-inline-start`, `inset-inline-start`) so RTL locales mirror cleanly without duplicate stylesheets.
- **Localized Domain Content & Disclaimers:** Game categorical pools (e.g., Dia de Sorte months), prize-tier names, and math explainers resolve via versioned locale JSON bundles with fallback to `en-US`; responsible-gambling disclaimers resolve by `(game.jurisdiction, active locale)` with a universal baseline (`AD-8`).
