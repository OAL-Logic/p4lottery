---
name: p4lottery Observatory
status: final
updated: 2026-11-27
design_ref: DESIGN.md
sources:
  - _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/SPEC.md
  - _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/observatory-concepts.md
  - _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/validation-protocol.md
  - _bmad-output/initiative-lottery-engine/competitive-lottery-analytics-web-app-2026-11-27/competitive-lottery-analytics-web-app-2026-11-27.md
---

# p4lottery Observatory — Experience Spine (`EXPERIENCE.md`)

> **Spines win on conflict.** Visual tokens and anatomy live in `DESIGN.md` (referenced via `{path.to.token}`). Composition references: [observatory-multi-surface.html](_bmad-output/initiative-lottery-engine/ux-lottery-engine-2026-11-26/mockups/observatory-multi-surface.html) and Google Stitch screen references in `_bmad-output/initiative-lottery-engine/ux-lottery-engine-2026-11-26/imports/`.

## Foundation

- **Multi-Surface Architecture:** One coherent experience across **4 surfaces**—**CLI/TUI** (canonical `./p4lottery` entrypoint, where power sessions start), **Desktop Cockpit** (PySide6), **Web** (static pre-rendered **GitHub Pages PWA** powered by client-side TypeScript Web Workers + IndexedDB/memory fallback, sharing the `DrawRules` JSON contract with `./p4lottery`), and **Mobile** (Expo draw-day handoff companion + installed PWA standalone mode).
- **Stakes:** **Hobby + Regulated** — joyful intellectual exploration paired with transparent mathematical honesty, zero operator/affiliate links, and zero predatory gambling cues.
- **Core Posture:** Offline-first by default (local draw history, OS hardware entropy, bundled sample CSVs, cached PWA archives, opt-in fetcher plugins, and first-class manual CSV/JSON import), universal game agnosticism across global lotteries (`DrawRules`), and strict Zero-PII privacy.
- **Visual Reference:** `DESIGN.md` defines the adaptive Light (`{colors.surface-base}`) and Dark (`{colors.surface-base-dark}`) Warm Observatory × Cosmic Risograph identity.

## Information Architecture

Every stated user need maps to a dedicated surface, and every surface is reached by a named journey:

| Surface | Reached From | Primary Surfaces | Purpose |
| --- | --- | --- | --- |
| **Bookmarked Atlas & Collections** | App / CLI open (`g a`) | CLI/TUI, Desktop, Web, Mobile | Browse bookmarked games individually or grouped by **Country** or **Lottery Vendor / Party** (e.g., `Brazil / Caixa`, `US / Multi-State`, `EU / EuroMillions`). |
| **Observatory Wizard & Patchbay** | Selecting a game or collection (`g w`) | CLI/TUI, Desktop, Web | Interactive wizard to choose 1 or more games, blend lenses (*Random, Weighted, Analytical, Algorithmic, Heuristic, Statistical, Scientific Paper, Esoteric*), tune Hygiene (`Off / Balanced / Strict`), and inspect live graphs/tables/sorted numbers. |
| **3-Second Ticket X-Ray** | Wizard output / Mobile open (`g x`) | All 4 surfaces | Nutrition-label summary of a ticket or coalesced group: Specimen Balls, Lens Blend, Coalesced Signal rationale, Hygiene checks, Contrarian score, and Honest Odds. |
| **Popperian Arena** | Top nav / Ticket X-Ray `Devil's Advocate` (`g p`) | CLI/TUI, Desktop, Web, Mobile (read/reveal) | Zero-money **Lens Paper League**, **Blind Taste Test** (unlabeled `ALPHA` vs. `BETA` reveal), **Devil's Advocate** Monte Carlo falsifier, and **Pattern-in-Randomness** explorer. |
| **Discovery & Plugin Lab** | Altitude 3 (`Lab`) / Nav (`g l`) | CLI/TUI, Desktop, Web | **Paper-to-Strategy Recipe Book** (citations + $H_0$), **External World-Correlation Sandbox** (bundled or opt-in CSV lag-correlation/permutation tests), and **30-Line Hypothesis Plugin SDK** runner. |
| **Mobile Draw-Day Handoff** | `Send to Mobile` / QR / Local Relay | Mobile (primary), Web | Portable draw-day view of Jimmy's Ticket X-Ray, Fun-Budget tracker, `Mark as Played`, `Blind Reveal Mode`, and shareable PII-free Experiment Cards (Markdown, PNG, TUI ANSI). |

→ Composition references: [mockups/observatory-multi-surface.html](_bmad-output/initiative-lottery-engine/ux-lottery-engine-2026-11-26/mockups/observatory-multi-surface.html), [imports/desktop_observatory_wizard_spaghetti_comparison/screen.png](_bmad-output/initiative-lottery-engine/ux-lottery-engine-2026-11-26/imports/desktop_observatory_wizard_spaghetti_comparison/screen.png), [imports/desktop_popperian_arena_devil_s_advocate/screen.png](_bmad-output/initiative-lottery-engine/ux-lottery-engine-2026-11-26/imports/desktop_popperian_arena_devil_s_advocate/screen.png), [imports/mobile_draw_day_handoff_3_second_ticket_x_ray/screen.png](_bmad-output/initiative-lottery-engine/ux-lottery-engine-2026-11-26/imports/mobile_draw_day_handoff_3_second_ticket_x_ray/screen.png). **Spines win on conflict.**

### GitHub Pages PWA Route Map (`/<locale>/<game>/`)

To avoid GitHub Pages `404.html` HTTP-404 and `HashRouter` SEO traps, the Web PWA pre-renders real static `index.html` routes per localized game (e.g., `/en-US/us-powerball/`, `/pt-BR/br-mega-sena/`, `/ar-SA/eu-euro-millions/`):

| Route | Reached From | Purpose |
| --- | --- | --- |
| `/<locale>/<game>/` (**Dashboard**) | Entry / Global Game Switcher | Empirical overview: $\chi^2$ uniformity p-value, delay Z-scores, 5-bucket cycle stage, 2D board heatmap, day-of-week splits, co-occurring pairs/triples/quads, matrix-era date selector, and `Last Synced` freshness badge. |
| `/<locale>/<game>/xray` (**Bet-Slip X-Ray & 3-State Generator**) | Primary nav / Dashboard CTA | Interactive 3-state pick grid (`Variable → Fixed → Excluded`) for main + bonus pools, live ball/slip X-Ray (delay Z-score, frequency, 4-pillar adherence score), histogram-overlaid filter sliders with 1-click `"Recommended"` band, and inline equal-probability honesty notice. |
| `/<locale>/<game>/wheels` (**Covering Wheel Lab**) | Primary nav / X-Ray `Wheel These Numbers` | 3-step interactive walkthrough (`Pick → Generate → Check`) backed by MIT `covering-design-records` $C(v,k,t,m)$ tables, explicit cost-savings vs. full wheel, live `"Draw another simulated result"` guarantee proof, and plain-paper A4 cut-out printable slips. |
| `/<locale>/<game>/ever-won` (***"Ever Won?"* Full-History Checker**) | Primary nav / X-Ray `Check History` | 1-click scan of any single or multi-pick slip against every historical draw since Draw #1 (scoped to selected matrix era), returning exact prize-tier hit counts, draw dates, and baseline expectation context. |
| `/<locale>/<game>/odds` (**Odds, Cost & Tax Calculator**) | Primary nav / X-Ray footer | Hypergeometric multi-pick odds & cost table with expandable *"How it's calculated"* formula explainer, Cash-vs-Annuity + Federal/State jurisdiction tax calculator, and honest EV visualizer. |
| `/<locale>/<game>/vault` (**Paper-Trade & Syndicate Vault**) | Primary nav / Wheel `Save to Vault` | Zero-money paper-trading ledger tracking virtual tickets across future draws, syndicate split sheet, Safari/iOS 7-day ITP portability banner, one-click Vault JSON export/import, URL-hash shareable packs, and A4 print export. |
| `/<locale>/<game>/settings` (**Settings & CSV/JSON Import**) | Top utility bar / Stale-Feed banner | Locale & `<html dir="rtl|ltr">` selector, Light/Dark theme switch, first-class manual CSV/JSON draw import (with monotonic contest guard), mobile Web Worker batch cap controls, and local IndexedDB cache status. |

## Voice and Tone

Microcopy is **warm, curious, witty, and mathematically honest**—like a sharp, friendly science-museum curator. Never predatory casino hype; never stern, scolding compliance jargon.

| Do (Warm Observatory Voice) | Don't (Rejected Hype or Stern Scolding) |
| --- | --- |
| *"3 lenses converged on this balanced 3:3 ticket—18 extreme combos pruned."* | *"AI LOCKED! 94% HOT WIN SIGNAL!"* |
| *"True jackpot odds: 1 in 50,063,860. Play for fun—budget at 2/6."* | *"STATISTICALLY GUARANTEED DRAIN: -$2.81 / play."* |
| *"Take a breather, astronomer—your fun budget is locked until Monday."* | *"WARNING: ZERO-DELUSION PROTOCOL VIOLATION."* |
| *"Awesome 4/6 hit! Pure chance hits this 1 in X draws—enjoy the moment and keep your budget steady."* | *"YOU'RE ON A STREAK! DOUBLE DOWN NOW!"* |
| *"Devil's Advocate: Pure Hardware RNG tied your blend over 100 draws. Want to tweak a parameter or try a wilder lens?"* | *"Your hypothesis failed. Strategy invalid."* |
| *"Every combination has identical draw probability (1 in 50,063,860). Filters shape your play style—they never predict the drum."* *(inline inside PWA generator controls)* | *"SMART AI FILTER BOOSTS YOUR ODDS BY 4.2x!"* |
| *"Conditional guarantee: if your 12 chosen numbers contain 6 drawn balls, at least 1 wheel ticket hits 4+. Savings: 92% fewer tickets than a full wheel."* | *"GUARANTEED 4-HIT SYSTEM! NEVER LOSE AGAIN!"* |
| *"In 2,800+ draws since Draw #1, this ticket matched 4/6 twice and 6/6 zero times. Past draws don't change next draw's odds."* | *"OVERDUE COMBINATION! PRIMED TO HIT SOON!"* |
| *"Safari clears web storage after 7 inactive days. Export your Vault JSON or add this app to your Home Screen to keep your tickets safe."* | *"SIGN UP NOW TO CLOUD-SYNC YOUR LUCKY NUMBERS!"* |

- **Regulatory & Math-Honesty Floor:** Every PWA generator control carries an inline, non-dismissible equal-probability reminder (no hidden fine print), localized responsible-play disclaimers per jurisdiction, and strictly zero operator/affiliate links or deposit prompts.

## Component Patterns

Behavioral rules (visual specs live in `DESIGN.md.Components`):

| Component | Surfaces | Behavioral Rules |
| --- | --- | --- |
| **Bookmarked Collections Tree** | CLI/TUI, Desktop, Web | Toggle grouping between `Individual`, `By Country`, and `By Vendor / Lottery Party`. Selecting a group launches a multi-game Coalesce Wizard; starring a game pins it across surfaces. |
| **3-Altitude Switcher** | CLI/TUI (`1`/`2`/`3`), Desktop, Web | Instant, non-destructive mode switch (`Ritual` / `Explorer` / `Lab`). Preserves active game, lens blend, and fun budget—only reveals or hides controls progressively. |
| **Modular Lens Patchbay** | CLI/TUI, Desktop, Web | Add/remove lenses from any category (including selectable Random Entropy Flavors). Adjusting one weight auto-normalizes remaining unlocked weights to 100% and recalculates candidate tickets cleanly. |
| **Hygiene Slider (`Off / Balanced / Strict`)** | Explorer, Lab | Non-destructively prunes candidate tickets after scoring; displays exact pruned count and top prune reason (e.g., *"18 extreme sums/sequences pruned"*) without mutating scorer weights. |
| **3-Second Ticket X-Ray** | All 4 surfaces | Must fit above the fold on Mobile and in a single framed terminal card in CLI/TUI. Always renders: Game/Vendor, Specimen Balls (`ODD`/`EVN`), Lens Blend, Hygiene status, and exact odds. |
| **Spaghetti Comparison Matrix** | Explorer, Lab | Always pins **Pure Random (OS Hardware)** as a peer reference row alongside the user's Coalesced Blend and any secondary lens. Clicking a row expands its Ticket X-Ray. |
| **Blind Taste Test Card** | Popperian Arena, Mobile | Masks lens origins as `SPECIMEN ALPHA` / `SPECIMEN BETA` until the user clicks `Reveal Reality` (or after official draw results sync). |
| **Mobile Handoff Relay** | CLI/TUI, Desktop → Mobile | Packages active ticket(s), X-Ray metadata, and Blind Taste Test lock state into a compact, PII-free local payload (QR / local sync / export) with clear `Relay OK` timestamp. |
| **Export Card Generator** | All 4 surfaces | Exports PII-free Experiment Cards in **Markdown**, **PNG**, and **TUI ANSI** formats; automatically runs No-PII redaction before writing. |
| **Interactive Bet-Slip X-Ray & 3-State Pick Grid** | Web PWA (`/xray`) | Tap or press `Space`/`Enter` on any specimen ball to cycle `Variable → Fixed → Excluded`, mapped to `{components.pick-cell-variable}` / `{components.pick-cell-fixed}` / `{components.pick-cell-excluded}` with colorblind-safe micro-badges (`VAR` / `FIX` / `EXC`). Dynamically renders dual-pool bonus balls (`{components.pick-cell-bonus}`), zero-indexed grids (Lotomania `00–99`), dual-draw toggles (Dupla Sena), and categorical selectors (Dia de Sorte Month of Luck) from `DrawRules`. Focusing or inspecting a ball/slip streams live delay Z-scores, empirical frequency, cycle stage, and the 4-pillar adherence score (`cycle 30%`, `repetition 25%`, `delay 20%`, `structure 25%`) with per-ticket `reasons[]`/`warnings[]` and an inline equal-probability notice (`{components.honesty-badge}`). |
| **Histogram-Overlaid Filter Sliders** | Web PWA (`/xray`) | Dual-thumb range sliders (`{components.filter-histogram-slider}`) layered directly over empirical historical SVG histograms (Sum, Odd/Even, AC Value, Consecutives, Prior-Draw Repeats). Includes a 1-click **`Recommended`** pill that snaps bounds to the historical `p10–p90` central band (`{colors.chart-band-p10-p90}` / `{colors.pass}`) and immediately updates the surviving combination count without claiming higher draw odds. |
| **i18n & Global Game Switcher** | Web PWA (Global Header) | Instant, non-destructive switching across global archetypes (**Mega-Sena 6/60**, **Lotofácil 15/25**, **Lotomania 00–99**, **Powerball 5/69+1/26**, **EuroMillions 5/50+2/12**, **Dupla Sena**, **Dia de Sorte**) via static `/<locale>/<game>/` routes. Uses `react-i18next` + native `Intl.NumberFormat`/`Intl.DateTimeFormat`, flips `<html dir="rtl|ltr" lang="...">` cleanly via CSS Logical Properties (keeping specimen numerals and math formulas LTR), and pairs with a **Matrix-Era Date Selector** to isolate stats after historical pool-size rule changes. |
| **Interactive Wheel Walkthrough & Guarantee Simulator** | Web PWA (`/wheels`) | Guided 3-step flow: **1. Pick** (select $v$ pool numbers + optional Fixed/Excluded anchors) → **2. Generate** (select a verified $C(v,k,t,m)$ covering design from MIT `covering-design-records`, displaying ticket count and exact cost savings vs. a full wheel) → **3. Check** (click **`Draw another simulated result`** to sample random winning subsets from the user's pool and highlight the exact wheel ticket proving the conditional $t$-hit guarantee live). |
| ***"Ever Won?"* Full-History Checker** | Web PWA (`/ever-won`) | 1-click scan of single or multi-pick slips against every historical draw since Draw #1 (scoped to active matrix era). Renders tier-by-tier match counts, exact draw dates, and a calm baseline expectation note in `{components.odds-reality-card}`. |
| **Hypergeometric Odds, Cost & Tax Calculator** | Web PWA (`/odds`) | Interactive multi-pick table (standard through max allowed picks per `DrawRules`) showing exact rational odds (`{typography.mono-md.fontFamily}`), total ticket cost in localized currency, an expandable *"How it's calculated"* hypergeometric formula explainer, and a Cash-vs-Annuity + Federal/State tax estimator. |
| **Plain-Paper A4 Printable Slips** | Web PWA (`/wheels`, `/vault`) | Generates ink-efficient, PII-free `@media print` A4 cut-out bet sheets with crisp hairline boxes (`{colors.border-hairline}`), tabular numerals, and game/draw metadata—no pre-printed vendor barcode dependency. |

## State Patterns

| State | Surface | Treatment |
| --- | --- | --- |
| **Cold Load / Syncing Draws** | Atlas, Wizard | Calm skeleton rows (Desktop/Web/Mobile) or inline spinner (CLI/TUI) with *"Loading local draw archive..."*; never blocks offline exploration of cached games. |
| **Empty Bookmarks (First Run)** | Atlas | Friendly prompt: *"Pick your first world game—start with Mega-Sena, Lotofácil, or Powerball, or browse by country."* Single primary CTA. |
| **Offline Mode** | Global | Quiet status pill (`Offline · Local Archive Active`). All core math, quantum/chaos sims, bundled CSVs, and Paper League continue working seamlessly; opt-in fetchers show *"Reconnect to refresh external feed."* |
| **All Candidates Pruned** | Wizard (Strict Hygiene) | Never show a blank screen. Display: *"Strict Hygiene pruned all candidates for this blend. Relax to Balanced or resample?"* with two one-click actions. |
| **Blind Taste Test (Pre-Reveal)** | Arena, Mobile | Lens names stay hidden behind crisp `ALPHA / BETA` badges; odds and hygiene remain visible. Post-reveal animates gently (or swaps cleanly under reduced motion) to show which lens produced which ticket. |
| **Hot-Streak / Budget Cap Reached** | Arena, X-Ray, Mobile | Displays the warm **Dome Shutter Cool-Down** card (*"Take a breather, astronomer"*), locking real-ticket generation past the user's voluntary fun-budget cap while keeping zero-money **Paper League** open. |
| **Invalid External CSV** | Discovery Lab | Inline plain-English validation naming the missing date/value column and offering a bundled sample CSV (`lunar_sample.csv`) to test immediately. |
| **Offline / Cached PWA Mode** | Web PWA (Global) | Service Worker serves the pre-rendered app shell, `DrawRules`, covering-design JSON tables, and IndexedDB draw archives (with transparent in-memory `Map` fallback if IndexedDB is unavailable). Displays a quiet status banner (`{components.status-banner-offline}`, `Offline · Cached Archive Active`); all analytics, X-Ray, wheeling, and *"Ever Won?"* checks remain 100% functional offline. |
| **Stale Feed / Upstream WAF Fallback** | Web PWA (Dashboard, Settings) | Every game header displays a visible **`Last Synced: Draw #N (YYYY-MM-DD)`** freshness badge (`{components.freshness-pill}`). If a curated feed is stale or upstream WAFs block automated sync, surface a calm amber banner (`{components.status-banner-stale}`) linking directly to 1-click **Manual CSV/JSON Draw Import**, protected by a monotonic contest guard that rejects older or malformed files. |
| **Web Worker `PROGRESS` + `CANCEL` & iOS Jetsam Cap** | Web PWA (Worker Jobs) | Heavy jobs (`ANALYZE`, `GENERATE`, `BACKTEST`, `MONTE_CARLO`, `WHEEL`) stream deterministic `PROGRESS` percentages in a non-blocking bar (`{components.worker-progress-bar}`) with an immediate **`Cancel`** button (cooperative `40 ms` chunk yielding). On memory-constrained mobile devices (especially iOS Safari), enforce an **adaptive mobile batch cap** with a transparent inline notice (*"Mobile memory guard active: capped at 25,000 trials for stability"*) to prevent silent iOS Jetsam tab kills. |
| **Safari/iOS 7-Day ITP Eviction Guard** | Web PWA (`/vault`, Mobile Safari) | When running in non-installed Safari/WebKit with saved Paper-Trade tickets or Syndicate sheets in IndexedDB, display a warm, dismissible **Vault Portability Banner** explaining Safari's 7-day inactivity wipe with three 1-click actions: **`Export Vault JSON`**, **`Copy Shareable URL Hash`** (PII-free compressed pack), and **`Add to Home Screen`** (installed PWAs bypass the 7-day cap). |

## Interaction Primitives

- **CLI / TUI (Keyboard-First Canonical Surface):**
  - `1` / `2` / `3` — Switch Altitude (`Ritual` / `Explorer` / `Lab`)
  - `g a` / `g w` / `g p` / `g l` — Jump to Atlas, Wizard, Popperian Arena, Discovery Lab
  - `Tab` / `↑↓` — Navigate bookmarked collections and lens weights; `←→` adjust weights/Hygiene slider
  - `d` — Run Devil's Advocate falsifier; `b` — Toggle Blind Taste Test; `m` — Send to Mobile; `e` — Export Card (`md` / `png` / `ansi`)
  - `?` — Toggle shortcut legend; `Esc` — Back / cancel
- **Desktop Cockpit & Web:** Full keyboard parity with CLI/TUI shortcuts plus direct mouse sliders, sortable comparison columns, and one-click Lens Teleport.
- **Web PWA (Touch & Keyboard Parity):**
  - Tap or `Space`/`Enter` on Bet-Slip X-Ray balls cycles `Variable → Fixed → Excluded`; arrow keys (`↑↓←→`) move focus across the pick grid via roving `tabindex`.
  - Drag or `←→` on Histogram-Overlaid Filter Sliders adjusts bounds (`Shift + ←→` for coarse steps); `r` triggers the 1-click `"Recommended"` `p10–p90` band.
  - `Esc` cancels any in-flight Web Worker job (`CANCEL`) or dismisses drawers; `Ctrl/Cmd + P` opens the clean `@media print` A4 slip layout from `/wheels` or `/vault`.
- **Mobile Companion:** Thumb-friendly bottom bar (`X-Ray | Arena | Tickets`), tap to inspect ball decade/parity breakdown, swipe between coalesced tickets, tap-to-reveal Blind Taste Test.
- **Banned Everywhere:** Infinite scroll on draw ledgers (use paginated/windowed history), hover-only critical info on touch screens, modal stacks deeper than 1 level, auto-playing audio/confetti on lucky hits, or dark-pattern "bet again" nudges.

## Accessibility Floor

Visual contrast and semantic token pairs live in `DESIGN.md`. Behavioral floor across all 4 surfaces:

- **WCAG 2.2 AA** minimum across both Light (`{colors.surface-base}`) and Dark (`{colors.surface-base-dark}`) modes.
- **Colorblind-Safe Encoding:** Every color cue pairs with shape or text (`ODD`/`EVN` sub-labels on balls, `✓` on Hygiene badges, explicit `Baseline (Ref)` text on Pure Random rows).
- **Keyboard & Focus Discipline:** Logical `Tab` order matching visual reading order; visible `2px` focus rings (`{colors.primary}` / `{colors.primary-dark}`); `Esc` always dismisses overlays.
- **Screen Readers & CLI Assistive Parity:** `aria-live="polite"` announces recalculations, Ticket X-Ray updates, Web Worker `PROGRESS`/cancellation, and Devil's Advocate verdicts; CLI/TUI honors `NO_COLOR` and `--plain` output flags for screen readers.
- **PWA Pick Grids, Sliders & SVG Charts:** Interactive pick grids expose `role="grid"` with roving `tabindex` and explicit `aria-label` announcements combining ball number, 3-state status, and pool (e.g., `"Ball 07, Fixed, Main Pool"` or `"Powerball 14, Variable, Bonus Pool"`). Histogram filter sliders expose `aria-valuemin`/`aria-valuemax`/`aria-valuenow`/`aria-valuetext`. Inline SVG charts (heatmaps, histograms, cycle bars) include `role="img"`, `<title>`/`<desc>`, and a keyboard-accessible **`View Data Table`** toggle.
- **RTL & Internationalization Accessibility:** Switching to RTL locales sets `<html dir="rtl" lang="...">` and mirrors navigation/layout via CSS Logical Properties while isolating numeric specimen balls, odds (`1 in 50,063,860`), and mathematical formulas in `dir="ltr"` spans so digits never scramble.
- **Reduced Motion:** Honors `prefers-reduced-motion: reduce`—disables lift transitions and swaps Blind Taste Test reveals instantaneously.

## Responsive & Platform

| Surface / Breakpoint | Layout & Capability Focus |
| --- | --- |
| **CLI / TUI (`./p4lottery`)** | Canonical engine & keyboard studio. Full Wizard, Lens Patchbay, Spaghetti table, ASCII Ticket X-Ray, Paper League, External CSV Sandbox, and ANSI/MD/PNG export. |
| **Desktop Cockpit (`≥ 1024px`)** | Persistent Bookmarked Collections sidebar + 2-column Wizard/Comparison workspace + rich matplotlib/chart panels and fast `<200ms` tab switching. |
| **Web Responsive PWA (`768–1023px` & `≥ 1024px`)** | Static pre-rendered `/<locale>/<game>/` GitHub Pages PWA mirroring Desktop Cockpit + dedicated Dashboard, Bet-Slip X-Ray, Wheel Lab, *"Ever Won?"*, Odds/Tax, Vault, and CSV Import routes. Sidebar collapses into a slide-over drawer on tablet; supports `<html dir="rtl|ltr">` and offline Service Worker caching. |
| **Mobile Companion & Installed PWA (`< 768px`)** | Focused bottom navigation (`X-Ray | Arena | Tickets` in Expo Companion; `Dashboard | X-Ray | Wheels | Vault` in Mobile PWA) with single-column cards, adaptive Web Worker batch caps (iOS Jetsam guard), and standalone "Add to Home Screen" mode (escaping Safari's 7-day ITP wipe). |
| **Print Output (`@media print`)** | Ink-efficient plain-paper A4 cut-out bet slips for generated tickets and covering wheels with tabular numerals and zero PII. |

## Inspiration & Anti-patterns

- **Lifted:** Modular DAW patchbays (tactile lens mixing), meteorological spaghetti plots (honest multi-model divergence), natural-history museum specimen cards (3-Second Ticket X-Ray), indie risograph print craft (warmth without clutter).
- **Rejected:** Legacy *Forensic Neon / Financial Intelligence Suite* dark-terminal framing; Wall Street wealth-growth metaphors; predatory casino countdowns/gold coins; scolding compliance popups that kill intellectual curiosity.

## Key Flows

### Flow 1 — Jimmy's Draw-Night Observatory Wizard & Mobile Handoff (Climax Flow)
*Protagonist: **Jimmy**, an informed Strategic Gambler, Tuesday 8:30 PM, starting on his laptop terminal and handing off to his phone.*

1. Jimmy runs `./p4lottery` (CLI/TUI) and lands on **Bookmarked Atlas**. His games are grouped by **Country & Vendor** (`★ Brazil / Caixa`, `US / Multi-State`, `EU / EuroMillions`).
2. He selects `Brazil / Caixa → Mega-Sena (6/60)` (or a multi-game Caixa collection) and launches the **Observatory Wizard** in **Altitude 2 (Explorer)**.
3. Inside the **Lens Patchbay**, Jimmy blends `50% Markov Transition Paper + 30% Lunar/Geo CSV + 20% Hardware RNG` and sets **Orthodox Combinatorial Hygiene** to `Balanced`. Live tables and sorted-number distributions update as he tunes parameters.
4. **Climax Beat:** The engine presents Jimmy's **Coalesced Signal & 3-Second Ticket X-Ray** (`07 14 23 34 41 58` — Sum `177 ✓`, Odd/Even `3:3 ✓`, AC `8/10 ✓`, Contrarian `High`) alongside the **Spaghetti Comparison** against Pure Random. Jimmy grins: this isn't a blind arbitrary pick—he can *see* the transparent pattern convergence, historical parameters, and 18 pruned extremes that justified his coalesced game, right beside the honest odds (`1 in 50,063,860`) and fun budget (`2/6`).
5. Jimmy presses `m` (**Send to Mobile**). On his phone, the **Mobile Companion** lights up with `Handoff from CLI/Desktop · Relay OK`, displaying his crisp Field Ticket X-Ray ready for draw day.

### Flow 2 — Jimmy's Popperian Arena & Blind Taste Test
*Protagonist: **Jimmy**, Friday evening, curious whether his favorite coalesced blend actually beats pure chance.*

1. From his Ticket X-Ray, Jimmy presses `d` (**Devil's Advocate**) and enters the **Popperian Arena**.
2. He runs a **Blind Taste Test**—two unlabeled tickets (`SPECIMEN ALPHA` and `SPECIMEN BETA`) appear side-by-side with identical hygiene metrics. He picks the one he prefers and hits **Reveal Reality**.
3. **Climax Beat:** The card flips smoothly to reveal he picked Pure Hardware RNG—and the zero-money **Paper League Ledger** shows his blend and Pure Random neck-and-neck over 100 historical draws. Jimmy laughs, genuinely entertained by how naturally pure randomness forms patterns, and sees the warm **Dome Shutter Cool-Down** card (*"Take a breather, astronomer — 2/6 fun budget steady"*) keeping his play grounded and fun.

### Flow 3 — Elena's Global PWA Bet-Slip X-Ray, Wheel Proof & Offline Vault Backup
*Protagonist: **Elena**, a curious weekend syndicate organizer, Sunday afternoon on her iPhone Safari browser and tablet—no install required, zero PII stored.*

1. Elena opens the static pre-rendered GitHub Pages PWA at `/pt-BR/br-mega-sena/`. The **Dashboard** loads instantly from the cached Service Worker with `Last Synced: Draw #2840` and localized `R$` currency via `Intl`. Curious how US rules compare, she taps the **Global Game Switcher**, jumps to `/en-US/us-powerball/` (5/69 + 1/26), and sets the **Matrix-Era Date Selector** to `2015+ (5/69 + 1/26)` so pre-2015 pool changes never skew her delay Z-scores.
2. She switches back to `/pt-BR/br-mega-sena/xray` (**Bet-Slip X-Ray & 3-State Generator**). Tapping balls on the 3-state grid, she cycles two favorite anchors to `Fixed` (`FIX`), excludes four extreme numbers (`EXC`), and selects 10 `Variable` (`VAR`) numbers. Right inside the generator controls, an inline honesty line reminds her: *"Every combination has identical draw probability (1 in 50,063,860). Filters shape your play style—they never predict the drum."* She taps **`Recommended`** on the **Histogram-Overlaid Filter Sliders** to snap Sum and Odd/Even to the empirical `p10–p90` band and inspects each ball's delay Z-score and 4-pillar adherence score.
3. Elena taps **`Wheel These Numbers`** to enter the 3-step **Covering Wheel Lab** (`/wheels`). In Step 2 (`Generate`), the Web Worker streams a crisp `PROGRESS` bar (capped safely for mobile memory, with a live `Cancel` button) and loads a verified $C(12,6,4,6)$ covering design from MIT `covering-design-records`—showing **42 tickets instead of 924 (95% cost savings vs. a full wheel)**.
4. **Climax Beat:** In Step 3 (`Check`), Elena taps **`Draw another simulated result`** three times in a row. Each time the simulator draws 6 random balls from her 12-number pool, the exact covering ticket that hits 4+ lights up in Botanical Teal (`{colors.pass}`), proving the conditional mathematical guarantee live before her eyes. She runs a 1-click ***"Ever Won?"*** check since Draw #1 to see how her pool behaved historically, then prints a clean plain-paper A4 cut-out sheet for her friends.
5. She saves the pack to her zero-money **Paper-Trade & Syndicate Vault** (`/vault`). Because she is in mobile Safari, the calm **Safari 7-Day ITP Portability Banner** appears—she taps **`Export Vault JSON`** (and copies a PII-free shareable URL hash for her group) and follows the **`Add to Home Screen`** prompt so her offline Vault stays safe beyond 7 days even when she checks results on the subway with zero signal.
