---
title: 'Competitive Research: Multi-Language Global Lottery Analytics Web App'
type: 'competitive'
topic: 'lottery-analytics-web-app'
decision: 'Scope and architect a multi-language, global-game GitHub Pages web app inspired by bigfatalbear/lottery-analytics-engine, combining its client-side UX with p4lottery capabilities and competitive features.'
source: 'native-run'
status: complete
preset: 'deep'
validation: 'normal'
red_team: 'on'
verified_claims: 18
unverified_claims: 1
created: '2026-11-27'
updated: '2026-11-27'
---

# Competitive Research: Multi-Language Global Lottery Analytics Web App

**Decision this research serves:** Scope and architect a multi-language, global-game static web app (GitHub Pages / React-style) inspired by `bigfatalbear/lottery-analytics-engine`, combining its client-side UX with `p4lottery`'s CLI/TUI/Desktop capabilities and best-in-class features from competing lottery analysis software.

---

## Executive Summary

**Verdict — Build a focused, utility-first, pre-rendered React + TypeScript + Web Worker static PWA on GitHub Pages, NOT a generic "global prediction portal."**

1. **Steal `bigfatalbear/lottery-analytics-engine`'s client-side architecture, not its vanilla monolith or narrow game model.** Its dual-mode Web Worker (9 message types, cooperative cancellation, payload trimming), IndexedDB + memory fallback, exact $\chi^2$ statistics, and anti-gambler's-fallacy UX are strong patterns [1][2][3][4]. However, it is a zero-dependency vanilla JS app (106.6 KB monolithic `ui.js`) locked to 2 Brazilian games (`lotofacil`, `megasena`), capped at pool size 60, lacking real $(v,k,t)$ covering-design solvers, and hardcoded to `pt-BR` [1][5].
2. **Position around radical mathematical honesty + high-utility workflows (`p4lottery` Web Edition).** Commercial incumbents suffer from legacy 2000s Windows UIs (Expert Lotto $79.95, Lotto Pro $24.95 + DB fees) or fragmented platform paywalls (Magayo $59.99 Windows / $8.99/mo Android) [6][7][8][12]. In contrast, honest-math web tools (Lotterycodex, ~4.5/5 on Trustpilot) outperform hype-framed rivals (BeatLottery, ~3.3/5) [10][11][14]. Combining `p4lottery`'s universal multi-archetype engine (BR/US/EU), real combinatorial covering designs (`WynandVStaden/covering-design-records`, MIT, 960 KB) [17], and regional power utilities (US matrix-era filters & tax calculators, EU day-of-week splits, Asia AC-value filters, BR *fechamentos*) [13] creates a differentiated open-source web product.
3. **Avoid Pyodide for core UX; design around three Red-Team failure modes from Day 1.** Pyodide's 6–10+ MB payload and 2–10+s cold start degrade casual web UX [20]; pure TypeScript Web Workers (with optional Rust/WASM for heavy loops) on Vite 8 + React 19 + `react-i18next` + Dexie 4 is faster and lighter [20][23].

**Biggest Caveat (Red-Team):** Three structural risks will break a naive GitHub Pages build if unmitigated: (a) **Safari/iOS WebKit ITP wipes IndexedDB after 7 days of inactivity** [21], directly clashing with weekly lottery cycles (mitigate via JSON/URL-hash ticket backup + PWA install prompt); (b) **WAFs (Akamai/Cloudflare) block GitHub Actions datacenter IPs** on Caixa and major portals [26], causing scraper rot (mitigate via curated official open-data feeds + resilient user CSV/JSON import + `actions/deploy-pages` with `retention-days: 1` [18]); and (c) **GitHub Pages `404.html` / `HashRouter` breaks multi-language SEO** [22] (mitigate via build-time static pre-rendering/SSG per locale+game route).

---

## Dimension 1: Target Teardown — `bigfatalbear/lottery-analytics-engine`

*Stopped after Round 1 on **coverage** (20 primary GitHub API/raw source files audited across all 48 repo blobs).*

- **Stack & Trajectory:** Launched and last pushed `2026-11-13` (3 commits, 0 stars, 0 forks, 0 issues, MIT license with appended legal disclaimer) [1]. Contrary to assumptions of a React/Vite stack, it is a **zero-dependency, zero-bundler vanilla ES2024+ module PWA** (~428 KB total) hosted directly from `main` root at `bigfatalbear.github.io/lottery-analytics-engine/` [1]. Its presentation layer (`src/js/ui.js`) is a single 106.6 KB template-string monolith [5].
- **Web Worker & Caching Architecture:** Heavy operations (`INIT`, `ANALYZE`, `GENERATE`, `RANK`, `BACKTEST`, `MONTE_CARLO`, `CLOSE`, `BENCHMARK`, `CANCEL`) execute in a dual-mode module Web Worker (`src/workers/worker.js`) with automatic main-thread fallback, `PROGRESS` streaming, cooperative yielding (`40 ms` chunks) for cancellation, and `trimAnalysis()` to strip raw series arrays before crossing `postMessage` [2]. Persistence uses `LotteryAnalyticsDB` (IndexedDB, 6 object stores: `games`, `presets`, `analyses`, `settings`, `cache`, `metadata`) with transparent in-memory `Map` fallback and a monotonic contest guard rejecting stale payloads [3].
- **Statistics, Scoring & Responsible UX:** Implements exact upper-tail $\chi^2$ uniformity p-values (Lanczos `lnGamma` + regularized incomplete gamma), delay/gap Z-scores, p10–p90 central bands, 5-bucket cycle-stage fresh-share tracking, and 7 zero-dependency inline SVG charts [4]. Its 0–100 heuristic adherence scorer blends `cycle` (30%), `repetition` (25%), `delay` (20%), and `structure` (25%) with Gaussian/band decay, per-ticket `reasons[]`/`warnings[]`, and prominent *"Sem previsão. Sem promessa de prêmio"* disclaimers [4].
- **Structural Limitations for a Global Multi-Language App:**
  1. **2-game BR lock-in & pool ceiling:** `GAME_PROFILES` only defines `lotofacil` (1–25) and `megasena` (1–60) [5]. `Uint32Array` 2-word bitmasks and `PRIMES_UP_TO_60` / `FIBONACCI_UP_TO_60` cap pool size at 60–64—blocking Powerball (69+26), Mega Millions (70+25), Quina (80), and Lotomania (00–99) [1][5].
  2. **Basic wheeling:** `generateClosure()` uses lexicographic enumeration (`C(n,k) <= 5000`) or random sampling up to 50–2,000 games rather than mathematical $(v,k,t)$ covering-design optimization [5].
  3. **Zero i18n & inactive CI:** All UI strings and `Intl.NumberFormat('pt-BR')` calls are hardcoded to Brazilian Portuguese; `.github/workflows/` is absent (the daily Caixa update cron lives only as an unactivated template in `docs/update-results.workflow.yml`) [5].

---

## Dimension 2: Competing Lottery Analysis Software & Regional Landscape

*Completed 2 rounds (Round 1 broad teardown + Round 2 verification of competitor pricing and covering design repositories).*

### Competitor Comparison Matrix

| Tool | Platform | Pricing Model | Standout Features | Weaknesses / UX Gaps | Verification |
|---|---|---|---|---|---|
| **Expert Lotto** [6][12] | Cross-platform Java Desktop (JRE 17+: Win/Mac/Linux) | Free tier; $4.95 30-day trial; **$79.95** lifetime + 1 yr updates (~$19.95/yr renewal) | Deepest composable filter chains + backtesting; universal game wizard; full/abbreviated/random wheels; "History" trendlines; playslip printing | Clunky 2000s spreadsheet UI; steep learning curve; sluggish on heavy filter runs; no web/mobile | **Verified** [6] |
| **Magayo Lotto** [7][12] | Windows Desktop + Android App + Web VIP Club | Windows Pro **$59.99** (1 PC) / $89.99 (2 PC) one-time; Android Pro **$8.99/mo** (separate, non-transferable) | 80+ countries / hundreds of games; cleaner UI than legacy rivals; automated draw downloads; key-ball & pool recommendations | Fragmented licensing across OS; no native macOS/iOS desktop; "improve odds" framing draws skepticism | **Verified** [7] |
| **Lotto Pro** [8] | Windows only (XP–11) | **$24.95** one-time + optional **$19.95/yr** ($39.95/3yr) draw DB renewals | 225+ built-in wheeling systems; beginner wizards; playslip printing; spending/ROI tracker | Strictly Windows-only; recurring fee just for draw history updates; legacy UI | **Unverified** *(single vendor source)* [8] |
| **Lottery Post** [9] | Web (Browser) | 3-tier freemium: Standard (Free), Gold (Paid), Platinum (Paid; login-gated USD prices) | Massive community forums + Predictions Board (10/25/50 lines); Pick 3/4 *Deflate™*/*Inspector™*; Platinum full wheels & multi-state search | Opaque login-gated pricing; US-centric focus; advanced wheels locked to top tier | **Verified** [9] |
| **Lotterycodex** [10] | Web-first ("8 tools in 1") | One-time passes: **~$7** (30-day) / **~$37** (lifetime) | Combinatorial composition tables, template frequency graphs, wheeling, multi-game support; explicit non-prediction honesty | Critics note combinatorial sorting still cannot alter house edge | **Verified** (~4.5/5 on ~190 Trustpilot reviews) [10] |
| **BeatLottery** [11] | Web (UK-focused `.co.uk`) | Free tier + **~$9.95/mo** (~$95/yr) Ultimate | Statistical filters, smart generators, "Wisdom of the Crowd" picks, results tracking | Mixed sentiment (~3.3/5 on LottoExposed) criticizing "drastically increased odds" hype | **Verified** (medium confidence on USD price) [11] |
| **OSS Web Apps** (`zwerte`, `react-4-out-of-20`, `megasena-analyser`) [15] | Web (React/Next/Vite) | Free / Open Source | Client-side Web Worker Monte Carlo (1M+ draws), honest EV convergence charts, statistical yearbooks | Single-game / single-country only; none bundle multi-language global games + true covering designs | **Verified** [15] |
| **LotoSport** *(Deepen)* [27] | Web + Android/iOS | R$ 97/yr or R$ 297 lifetime (mobile app free trial only) | 3-state pick grid (`Variable/Fixed/Excluded`), filter sliders overlaid on historical histograms, 3-step live wheel conditional-guarantee simulator (216 Lotofácil wheels) | Brazil-only (8 Caixa games); no free web tier; leans on winning-ticket social proof | **Verified** [27] |
| **Só Matemática — Loterias** *(Deepen)* [28] | Web + Browser Extension | 9 free simulators (incl. US Powerball); paid R$ 69.90–160 (**non-recurring**) | 1-click *"Ever Won?"* full-history checker since Draw #1, hypergeometric multi-pick odds/cost tables + math explainers, co-occurring pairs/triples/quads, paper-trading, A4 cut-out slip printing, inline equal-probability honesty | Legacy visual design; full wheeling & saved-bet storage behind paywall | **Verified** [28] |

### Deepen Addition: High-Value UX Patterns from LotoSport & Só Matemática
*This deepening does not alter our core architectural verdict, but significantly sharpens the UX and feature blueprint for `p4lottery` Web Edition:*
- **From LotoSport [27]:** (1) **3-state interactive pick grid** (`Variable / Fixed / Excluded`) generalizing cleanly to both main pools and bonus pools (e.g., Powerball/Lucky Stars); (2) **Filter sliders overlaid directly on empirical historical histograms** with a 1-click `"Recommended"` p10–p90 band highlight; (3) **Interactive 3-step Wheel Walkthrough + Conditional-Guarantee Simulator** (`Pick → Generate → Check`, explicit cost-savings comparison vs. full wheel, and a `"Draw another simulated result"` button proving the $C(v,k,t,m)$ guarantee live).
- **From Só Matemática [28]:** (1) **"Have My Numbers Ever Won?"** 1-click full-history back-checker against every draw since Draw #1 (including multi-number bets); (2) **Interactive Multi-Pick Hypergeometric Odds & Cost Table** with a *"how it's calculated"* math explainer; (3) **Co-occurrence analytics** (most-drawn pairs/triples/quads, capped for high-density games); (4) **Paper-trading simulator** (track virtual tickets across future draws before spending real money); (5) **Plain-paper A4 cut-out printable bet slips**; and (6) **Gold-standard inline math honesty** (*"all combinations have equal probability"* displayed directly inside smart-generator controls).

### Regional Feature Taxonomy & User Sentiment
- **Regional Workflows to Support:** Brazil (*GeraSorte*, *MazuSoft*) prizes mathematical wheeling (*fechamentos*), fixed/excluded anchors, previous-draw repeat analysis, and Caixa bet export [13]. The US (*USA Mega*) relies on **matrix-era filtering** (isolating stats after pool size changes) and **Cash-vs-Annuity + Federal/State Tax Calculators** [13]. Europe (*LotteryExtreme*) emphasizes **day-of-week splits** (Tue vs. Fri), dual-bonus breakdowns, and custom rolling windows (20/50/100 draws) [13]. Asia (SG/JP/KR/HK) favors **AC Value (Arithmetic Complexity)**, span, digit/root sums, and QR ticket scanning [13].
- **User Sentiment:** Across Reddit (`r/Lottery`, `r/datascience`, `r/webdev`) and Trustpilot, users reward fast ticket checkers, historical backtest/EV simulators, and transparent syndicate trackers, while rejecting "AI guaranteed winner" VSLs ($97–$197), ad bloat, hidden subscriptions, and stale draw data [14].
- **Mathematical Covering Design Sources:** Legacy `ljcr.dmgordon.org` is retired; its GitHub/Zenodo archive (`dmgordo/LJCR`, CC BY 4.0) covers $v \le 100, k \le 25, t \le 8$ but is **2.7 GB** full—requiring curated subsetting or lazy-fetching [16]. A superior build-time foundation is **`WynandVStaden/covering-design-records`** (active Oct 2026, **MIT-licensed**, **960 KB**), which covers both $C(v,k,t)$ and **lottery coverings $C(v,k,t,m)$** with 600+ TSV records, `build.py` recipes, verifiers, and weighted local search solvers [17].

---

## Dimension 3: Static Web Architecture, Compute Engines & Global i18n on GitHub Pages

*Completed 2 rounds (Round 1 architecture/compute/i18n + Round 2 live CORS verification, git-bloat hygiene, and npm registry versions).*

- **GitHub Pages Constraints & Live CORS:** Hard **1 GB** published site limit, **1 GB** recommended repo limit, **100 GB/month** soft bandwidth cap (HTTP 429 risk), 10-minute deploy timeout, and 10 builds/hr soft limit (waived when deploying via `actions/deploy-pages`) [18]. Live HTTP probes confirmed public GitHub Pages serves **`Access-Control-Allow-Origin: *`** and **`Cache-Control: max-age=600`** by default, but allows **no custom HTTP headers**—meaning `SharedArrayBuffer` (WASM threads / SQLite OPFS) requires `gzuidhof/coi-serviceworker` (with COEP cross-origin asset caveats) [19].
- **Zero-Bloat Data Pipeline Hygiene:** Use `actions/configure-pages` + `actions/upload-pages-artifact` + `actions/deploy-pages` to publish directly from build artifacts with zero `gh-pages` commit bloat, **explicitly setting `retention-days: 1`** so scheduled runs don't exhaust Actions artifact quota (500 MB Free / 2 GB Team) [18]. Persist incremental draw state on a single-commit **orphan `data` branch** (force-pushed) or as a **GitHub Release asset** fetched at build time, while guarding against GitHub's **60-day inactivity auto-disable** on public `schedule` workflows [18].
- **In-Browser Compute Trade-offs:**
  - **Pure TypeScript in Vite Web Workers (`comlink`):** Minimal bundle (KB-scale), sub-100ms startup, zero toolchain friction—ideal for 90%+ of dashboards, filters, backtesting, and precomputed covering-design lookups [20][23].
  - **Rust → WASM in Web Worker:** 2x–50x faster on tight numerical/combinatorial loops with no GC pauses (medium confidence on exact speedup range), best reserved as an optional hot-loop accelerator (e.g., 1M+ Monte Carlo trials or on-the-fly covering optimization) [20].
  - **Pyodide (`314.0.8`):** ~6–10+ MB uncompressed core + multi-MB per scientific wheel (`numpy`/`scipy`), **2–5s minimal / 5–10+s heavy cold start** (no persistent compiled WASM cache across reloads), and 32-bit 2–4 GB WASM ceiling [20]. Too heavy for default page load; only viable as an opt-in "Advanced Python/ML Lab" lazy-loaded in a dedicated worker [20].
- **Verified Latest Stable Stack (`2026-11-27`):** `vite@8.4.0`, `react@19.3.1`, `react-i18next@18.0.3`, `i18next@27.2.10`, `dexie@4.4.7`, `comlink@4.4.2`, `vite-plugin-pwa@2.0.0` (supports `vite ^8.0`), `pyodide@314.0.8` [20].
- **Global i18n & SEO-Safe Routing:** Pair `react-i18next` with native `Intl.NumberFormat`/`Intl.DateTimeFormat`, explicit regional locale tags (`pt-BR`, `en-US`, `ar-SA`), `<html dir="rtl|ltr" lang="...">`, and **CSS Logical Properties** (`margin-inline-start`) [23]. Because GitHub Pages `404.html` emits HTTP 404 on localized deep links and `HashRouter` degrades SEO [22], use **build-time static pre-rendering (SSG)** to emit real `index.html` files for each `/<locale>/<game>/` route.

---

## Dimension 4: Gap & Opportunity Matrix vs. `p4lottery`

*(Internal project mapping — strictly separated from external evidence per the research firewall. Audited directly against `/mnt/c/ws/lottery` engine, CLI, TUI, and PySide6 Cockpit.)*

| Capability Area | `p4lottery` (Existing Python CLI/TUI/Desktop) | `bigfatalbear` Web App [1][4][5] | Commercial Rivals [6][7][10][13] | **Target Web App Opportunity** |
|---|---|---|---|---|
| **Game Archetypes & Registry** | **10 global adapters** (`br/*` 7 games incl. Lotomania 00–99, Dupla Sena, Dia de Sorte, +Milionária; `us/powerball`, `us/mega-millions`; `eu/euro-millions`) via universal `DrawRules` | 2 BR single-pool games (`lotofacil`, `megasena`), pool ≤60 [5] | Magayo 80+ countries; Expert Lotto universal wizard [6][7] | **Port `DrawRules` JSON schema to TS** (`BigInt` / dynamic `Uint32Array` bitmasks for $N > 64$, bonus pools, zero-index, matrix eras) |
| **Statistical & Diagnostic Modules** | 40+ modules: `frequency`, `skips`, `sum_range`, `patterns`, `correlation`, `deviation`, `geometry`, `weekday`, `regime`, `observatory` (3-altitude lens), `popperian_governance` | Exact $\chi^2$, delay Z-scores, 5-bucket cycles, 4-pillar adherence score, 2D board heatmap [4] | Positional, pairs/triplets, Tue/Fri splits, AC value, matrix-era filters [6][13] | **Combine both:** `bigfatalbear`'s instant visual dashboard + `p4lottery`'s Observatory / X-Ray + regional filters (matrix-era, AC value, weekday splits) |
| **Wheeling / Covering Designs** | `full_wheel`, `abbreviated`, `key_wheel`, `budget_wheel`, `evaluator`, `unfolded_bets`, `wheels_wrg` | Basic lexicographic enum / random sampling (no $t$-guarantee solver) [5] | Lotto Pro 225+ wheels; GeraSorte *fechamentos*; Expert Lotto [6][8][13] | **Killer differentiator:** Bundle MIT `covering-design-records` tables ($C(v,k,t,m)$) + `p4lottery` budget/key wheel logic in a TS Web Worker [17] |
| **Strategies & Backtesting** | 5 strategy families (`foundation`, `statistical`, `ml`, `deep`, `fun`), `backtest`, `backtest-viz` confusion heatmap, `expert-suggest`, `replay` | 7 heuristic presets, historical backtest, 100k Monte Carlo [4][5] | Expert Lotto filter backtesting; MazuSoft free simulator [6][13] | Ship deterministic/statistical strategies + instant historical ticket backtester & Monte Carlo in TS Worker; keep heavy ML/Deep in `p4lottery` Desktop/CLI (or optional Pyodide lab) |
| **Practical / Financial Utilities** | `kelly_bankroll`, `pricing`, `risk`, `hedging`, `teimosinha`, `ledger`, Playwright Caixa dispatcher (desktop-only) | None (`ticketRules.price` is `null`) [5] | USA Mega cash/annuity tax calc; Lotto Pro ROI tracker; playslip printing [8][13] | Add **Honest EV/Odds Visualizer**, **Jackpot Cash-vs-Tax Calculator**, **Syndicate Split Sheet**, and **Instant Ticket Checker** |
| **i18n, Mobile & Offline UX** | English primary CLI/TUI/PySide6 Desktop (no browser/mobile PWA) | Offline PWA, strict CSP, dark/light theme, `pt-BR` only [1][5] | Legacy Windows desktop or ad-heavy web portals [8][12][14] | **Multi-language SSG PWA** (`en`, `pt-BR`, `es`, `fr`, `de`, etc.) with `Intl` formatting, RTL readiness, zero-install mobile access |

---

## Cross-Dimension Insights

1. **The "Honest Utility" Wedge vs. the Game-Bias Paradox:** Combining Dimension 2 (Lotterycodex's 4.5/5 Trustpilot score vs. BeatLottery's 3.3/5 [10][11]) with Red-Team behavioral science (NIH/IJLT [24]) reveals *how* honest lottery software succeeds: not by lecturing players on negative EV alone, nor by mimicking hype-driven "prediction" charts that trigger illusion of control, but by delivering **verifiable utility**—instant historical ticket checking, mathematically proven $(v,k,t,m)$ covering wheels with explicit cost/guarantee transparency, tax/payout calculators, and syndicate tracking [13][14][17].
2. **A Shared `DrawRules` + Golden-Master JSON Contract Bridges `p4lottery` and the Web App:** Dimension 3 + Red-Team showed that Pyodide's 6–10+ MB cold start hurts default UX [20], while porting Python to TypeScript risks subtle numerical drift [21]. Exporting `p4lottery`'s universal `DrawRules` registry and historical draw snapshots as validated static JSON—plus running a CI golden-master parity test comparing Python vs. TypeScript outputs—gives sub-second browser performance without silent math drift.
3. **SSG + User-Owned Portability Solves Both GitHub Pages Traps:** Static pre-rendering (SSG) resolves GitHub Pages' HTTP 404 / `HashRouter` SEO trap for multi-language game routes [22], while one-click JSON/URL-hash state export + PWA install prompts neutralize Safari/iOS WebKit ITP's 7-day IndexedDB wipe [21].

---

## Contrary Evidence (Red-Team Skeptic Pass)

*Two fresh-context skeptics hunted disconfirming evidence independently for product/market and technical architecture.*

1. **Demand & Retention Paradox (Behavioral Science):** Lottery players are predominantly motivated by the *illusion of control* and *gambler's fallacy*; interactive analytics can inadvertently reinforce cognitive biases (**Game-Bias Paradox**), while strict negative-EV honesty leads to low-frequency utility visits rather than high-retention SaaS engagement [24]. Furthermore, free browser wheeling sites already exist (e.g., LottoExpert) [26].
   - *Design response:* Measure success as a high-trust, low-maintenance open-source utility (and companion to `p4lottery`), not a viral retention consumer app. Never imply odds improvement; foreground cost, expected value, and exact mathematical coverage.
2. **Upstream Scraper Rot & Cloud WAF Blocking:** Caixa Econômica Federal and major global portals (Powerball/MUSL, UK National Lottery) deploy Akamai/Cloudflare WAFs that return `403 Forbidden` to GitHub Actions datacenter IPs [26]. Coupled with GitHub Actions' 60-day inactivity auto-disable [18], scraping dozens of countries guarantees maintenance rot.
   - *Design response:* Start with a **curated tier-1 set** of official open-data/stable feeds (e.g., NY Open Data / Socrata for US Powerball & Mega Millions, official CSV/JSON feeds, plus `p4lottery` local export), display visible "Last Synced Draw" freshness badges, and make **client-side CSV/JSON import** a first-class workflow so users are never blocked by upstream WAFs.
3. **Safari/iOS 7-Day Storage Wipe & Jetsam Kills:** WebKit ITP deletes IndexedDB/LocalStorage/SW caches after **7 days without interaction** on iOS Safari [21], and iOS Jetsam silently kills tabs when Web Worker memory spikes [21].
   - *Design response:* Cap mobile Web Worker batch sizes/memory strictly, add one-click **Export/Import Vault JSON** + **Shareable URL Hash** for saved tickets/syndicates, and prompt iOS users to "Add to Home Screen" (installed PWAs escape ITP's 7-day cap).
4. **Platform & Regulatory Distribution Constraints:** Google Ads classifies lottery calculators/generators as gambling-promoting content and **bans `*.github.io` subdomains** from certification [25]; GitHub AUP polices gambling-spam repos [18]; Brazil (Law 14,790/2023, SPA/MF) and UKGC/ASA regulate play-facilitation and require clear disclaimers [25].
   - *Design response:* Keep the site strictly non-commercial, educational/analytical, zero affiliate/operator links, zero paid ads, with localized responsible-gambling disclaimers per jurisdiction.

---

## Recommendations

| # | Recommendation | Downstream Binding (BMM) | Confidence Basis |
|---|---|---|---|
| **R1** | **Adopt a componentized Vite 8 + React 19 + TypeScript + Web Worker (`comlink`) + Dexie 4 + `vite-plugin-pwa` stack** rather than vanilla JS (`bigfatalbear`) or default Pyodide; preserve `bigfatalbear`'s worker cancellation, payload trimming, and memory-fallback patterns. | **Architecture Spine** | **High** (verified npm versions & primary code audit) [1][2][3][20] |
| **R2** | **Use Build-Time Static Pre-Rendering (SSG) per `/<locale>/<game>/` route** with `react-i18next` + `Intl` + CSS Logical Properties (`dir="rtl\|ltr"`) to avoid GitHub Pages' `404.html` and `HashRouter` SEO traps. | **Architecture Spine / UX** | **High** (Google Search Central + i18next docs) [22][23] |
| **R3** | **Generalize the game schema from `p4lottery`'s `DrawRules` (arbitrary pool $N > 64$, bonus balls, zero-index, matrix-change eras)** and bundle MIT-licensed **`WynandVStaden/covering-design-records`** ($C(v,k,t,m)$) as compact pre-verified static JSON wheel tables. | **PRD (Differentiation) / Architecture** | **High** (verified repo audit & MIT license) [5][17] |
| **R4** | **Deploy via `actions/deploy-pages` (`retention-days: 1`) + curated tier-1 feeds + first-class user CSV/JSON import** (never rely solely on scraping WAF-protected portals across dozens of countries). | **Architecture / Roadmap Risk** | **High** (GitHub Docs + Red-Team WAF evidence) [18][19][26] |
| **R5** | **Mitigate Safari/iOS ITP 7-day IndexedDB eviction & mobile Jetsam kills** with one-click Vault JSON backup, URL-hash shareable ticket packs, PWA install prompts, and adaptive worker chunk/memory caps. | **PRD / UX Spec** | **High** (WebKit primary engineering docs) [21] |
| **R6** | **Anchor UX on radical mathematical honesty + regional utility** (3-State Pick Grid, Histogram-Overlaid Filter Sliders, 1-Click *"Ever Won?"* Full-History Checker, Hypergeometric Multi-Pick Odds/Cost Table with Formula Explainer, Live Wheel Conditional-Guarantee Simulator, Paper-Trade Simulator, Syndicate Split Sheet, Plain-Paper A4 Printable Slips) with zero operator/affiliate links and inline equal-probability notices. | **Product Brief / Positioning / UX** | **High** (Trustpilot/Reddit + LotoSport + Só Matemática + NIH/IJLT + UKGC/SPA-MF) [10][13][14][24][25][27][28] |

---

## Open Questions

1. **Exact Official Open-Data Feed Inventory per Jurisdiction:** Which tier-1 global lotteries (US Powerball/Mega Millions via NY Open Data API, EU EuroMillions/EuroJackpot, UK Lotto, Japan/Korea/Singapore, Brazil Caixa) have stable, non-WAF-blocked public CSV/JSON endpoints suitable for GitHub Actions? *How to answer:* Run a 15-minute live endpoint probe script from a GitHub Actions runner across candidate jurisdictions.
2. **Exact `comlink@4.4.2` Maintenance Health:** Last npm publish was `2024-11-07` (>2 years ago) [20]. *How to answer:* Check `GoogleChromeLabs/comlink` repo activity or evaluate a tiny typed `postMessage` wrapper (similar to `bigfatalbear/worker-client.js`) to eliminate the dependency.
3. **Optional Pyodide "ML Lab" Demand:** Is there user demand for running `p4lottery`'s heavier Python ML/deep strategies in-browser via opt-in lazy-loaded Pyodide (`314.0.8`) vs. keeping ML exclusively in `p4lottery` CLI/Desktop? *How to answer:* Defer to Phase 2 after shipping the core TS/WASM web MVP.

---

## Source Appendix

| Ref | Claim / Finding Supported | Publisher | Pub Date | Accessed | Confidence |
|---|---|---|---|---|---|
| [1] | Zero-dep vanilla ES-module PWA (~428 KB, 0 stars/forks, MIT, GitHub Pages live) | [bigfatalbear/lottery-analytics-engine (GitHub)](https://github.com/bigfatalbear/lottery-analytics-engine) | 2026-11-13 | 2026-11-27 | high |
| [2] | Dual-mode Web Worker (9 message types, `PROGRESS`, `CANCEL`, `trimAnalysis`) & SWR SW | [bigfatalbear/worker.js (GitHub)](https://github.com/bigfatalbear/lottery-analytics-engine/blob/main/src/workers/worker.js) | 2026-11-13 | 2026-11-27 | high |
| [3] | IndexedDB `LotteryAnalyticsDB` (6 stores + memory `Map` fallback) & monotonic guard | [bigfatalbear/db.js (GitHub)](https://github.com/bigfatalbear/lottery-analytics-engine/blob/main/src/js/db.js) | 2026-11-13 | 2026-11-27 | high |
| [4] | Exact $\chi^2$ p-value, delay Z-scores, 5-bucket cycles, 4-pillar adherence score, SVG charts | [bigfatalbear/statistics.js (GitHub)](https://github.com/bigfatalbear/lottery-analytics-engine/blob/main/src/js/statistics.js) | 2026-11-13 | 2026-11-27 | high |
| [5] | 2 BR games only, pool ≤60 cap, basic closures, 106.6 KB `ui.js`, `pt-BR` only, inactive CI | [bigfatalbear/game-profiles.js (GitHub)](https://github.com/bigfatalbear/lottery-analytics-engine/blob/main/src/js/game-profiles.js) | 2026-11-13 | 2026-11-27 | high |
| [6] | Expert Lotto Java (JRE 17+) cross-platform, $79.95 + 1 yr updates, filters/backtest/wheels | [Expert Lotto](https://www.expertlotto.com/) | 2026-11 (live) | 2026-11-27 | high |
| [7] | Magayo Lotto 80+ countries, Windows Pro $59.99/$89.99 one-time, Android Pro $8.99/mo | [Magayo](https://www.magayo.com/) | 2026-11 (live) | 2026-11-27 | high |
| [8] | Lotto Pro Windows-only, $24.95 + $19.95/yr DB renewals, 225+ wheels (unverified) | [Lotto Pro (Data Solutions)](https://www.windowslotto.com/) | 2026-11 (live) | 2026-11-27 | medium |
| [9] | Lottery Post 3-tier freemium (Standard/Gold/Platinum), forums, Pick 3/4 tools, wheels | [Lottery Post](https://www.lotterypost.com/membership) | 2026-11 (live) | 2026-11-27 | high |
| [10] | Lotterycodex web-first honest-math combinatorial tool (~$37 lifetime, ~4.5/5 Trustpilot) | [Lotterycodex](https://lotterycodex.com/lottery-calculator/) | 2026-11 (live) | 2026-11-27 | high |
| [11] | BeatLottery web generator (~$9.95/mo), mixed sentiment (~3.3/5 LottoExposed) on odds hype | [BeatLottery](https://www.beatlottery.co.uk/) | 2026-11 (live) | 2026-11-27 | medium |
| [12] | Independent UX critique of Expert Lotto's 2000s UI & Magayo's Windows desktop lock-in | [LottoJudge](https://lottojudge.com/) | 2026-11 (live) | 2026-11-27 | medium |
| [13] | Regional feature taxonomy: BR *fechamentos*, US matrix-era & tax calc, EU Tue/Fri splits, Asia AC | [USA Mega](https://usamega.com/) | 2026-11 (live) | 2026-11-27 | high |
| [14] | User consensus praising honest simulators/checkers & rejecting "AI prediction" VSLs/stale data | [Reddit](https://www.reddit.com/) | 2026-11 (live) | 2026-11-27 | high |
| [15] | OSS React/Vite Web Worker Monte Carlo & statistical yearbook repos (single-game scope) | [al3xsus/react-4-out-of-20 (GitHub)](https://github.com/al3xsus/react-4-out-of-20) | 2026-11 (live) | 2026-11-27 | high |
| [16] | Legacy LJCR retired; GitHub/Zenodo port (CC BY 4.0), $v \le 100, k \le 25, t \le 8$, 2.7 GB full DB | [dmgordo/LJCR (GitHub)](https://github.com/dmgordo/LJCR) | 2022-12-19 | 2026-11-27 | high |
| [17] | Active MIT 960 KB repo for $C(v,k,t)$ & lottery $C(v,k,t,m)$ records, recipes, verifiers, solvers | [WynandVStaden/covering-design-records (GitHub)](https://github.com/WynandVStaden/covering-design-records) | 2026-10-27 | 2026-11-27 | high |
| [18] | GitHub Pages limits (1 GB, 100 GB/mo), `actions/deploy-pages` (`retention-days: 1`), 60-day cron disable | [GitHub Docs](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits) | 2026-11 (live) | 2026-11-27 | high |
| [19] | Live CORS `Access-Control-Allow-Origin: *` & `max-age=600`; `coi-serviceworker` for COOP/COEP | [gzuidhof/coi-serviceworker (GitHub)](https://github.com/gzuidhof/coi-serviceworker) | 2026-11-27 | 2026-11-27 | high |
| [20] | Verified npm latest versions (`vite@8.4.0`, `react@19.3.1`, `dexie@4.4.7`, `pyodide@314.0.8`) & Pyodide startup/memory | [Pyodide Releases (GitHub)](https://github.com/pyodide/pyodide/releases/tag/314.0.8) | 2026-11-26 | 2026-11-27 | high |
| [21] | IndexedDB quotas/eviction, Safari/iOS WebKit ITP 7-day storage wipe & iOS Jetsam worker kills | [WebKit Blog](https://webkit.org/blog/10218/full-third-party-cookie-blocking-and-more/) | 2026-11 (live) | 2026-11-27 | high |
| [22] | GitHub Pages `404.html` HTTP 404 SEO penalty & Google Search Central guidance against `#` routing | [Google Search Central](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics) | 2026-11 (live) | 2026-11-27 | high |
| [23] | `react-i18next` + `Intl` + CSS Logical Properties for RTL/LTR; native Vite ES-module Web Workers | [i18next Docs](https://www.i18next.com/) | 2026-11 (live) | 2026-11-27 | high |
| [24] | Behavioral research on illusion of control, gambler's fallacy & the "Game-Bias Paradox" | [NIH / PMC](https://pmc.ncbi.nlm.nih.gov/) | 2026-11 (live) | 2026-11-27 | high |
| [25] | Google Ads gambling policy banning `*.github.io` certification; UKGC/ASA & Brazil Law 14,790/2023 | [Google Ads Policy](https://support.google.com/adspolicy/answer/6018017) | 2026-11 (live) | 2026-11-27 | high |
| [26] | Caixa & global portal WAF/Akamai/Cloudflare HTTP 403 blocking on cloud IPs; free web wheel rivals | [LottoExpert](https://www.lottoexpert.net/) | 2026-11 (live) | 2026-11-27 | medium |
| [27] | LotoSport 3-state pick grid, histogram-overlaid filter sliders, live wheel guarantee simulator (R$ 97/yr, R$ 297 lifetime) | [LotoSport](https://lotosport.com.br/) | 2026-11 (live) | 2026-11-27 | high |
| [28] | Só Matemática 9 free simulators (incl. Powerball), *"Ever Won?"* full-history checker, hypergeometric odds/cost tables, A4 slip printing, inline math honesty | [Só Matemática — Loterias](https://www.somatematica.com.br/loterias/index.php) | 2026-11 (live) | 2026-11-27 | high |

---

## Staleness Map

*Computed via `scripts/recon_kit.py staleness` on `2026-11-27` using pack freshness windows (`versions: 1m`, `pricing/features: 3m`, `trajectory/regulatory: 6m`, `sentiment/architecture: 12m`).*

| Claim Group | Class | Pub Date | Re-check Date | Status |
|---|---|---|---|---|
| **Stack versions** (`vite@8.4.0`, `react@19.3.1`, `react-i18next@18.0.3`, `dexie@4.4.7`, `vite-plugin-pwa@2.0.0`, `pyodide@314.0.8`) | `versions` | `2026-11-26` | **`2026-12-26`** | Fresh *(earliest active re-check)* |
| **`WynandVStaden/covering-design-records`** active status & MIT license | `features` | `2026-10-27` | `2027-01-27` | Fresh |
| **`bigfatalbear/lottery-analytics-engine`** architecture & 2-game/`pt-BR` scope | `features` | `2026-11-13` | `2027-02-13` | Fresh |
| **Competitor pricing** (Expert Lotto, Magayo, Lotto Pro, Lotterycodex, BeatLottery) | `pricing` | `2026-11-27` | `2027-02-27` | Fresh |
| **Upstream WAF/Akamai/Cloudflare blocking** on Caixa & global lottery feeds | `trajectory` | `2026-11-27` | `2027-05-27` | Fresh |
| **Reddit/Trustpilot user sentiment** & Lotterycodex vs. BeatLottery ratings | `sentiment` | `2026-11-27` | `2027-11-27` | Fresh |
| **GitHub Pages limits, WebKit ITP 7-day cap, Google Ads `*.github.io` policy** | `architecture` | `2026-11-27` | `2027-11-27` | Fresh |
| **LJCR archive** (`dmgordo/LJCR`, 2.7 GB, CC BY 4.0) | `architecture` | `2022-12-19` | `2023-12-19` | **Stale** *(retired static archive — no further updates expected)* |

**Earliest active re-check:** **`2026-12-26`** (stack versions), followed by **`2027-01-27`** (`covering-design-records`) and **`2027-02-13`** (`bigfatalbear/lottery-analytics-engine`).
