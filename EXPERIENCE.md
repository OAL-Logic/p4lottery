---
name: p4lottery Observatory
status: final
updated: 2026-11-27
design_ref: DESIGN.md
sources:
  - _bmad-output/specs/spec-lottery-observatory/SPEC.md
  - _bmad-output/specs/spec-lottery-observatory/observatory-concepts.md
  - _bmad-output/specs/spec-lottery-observatory/validation-protocol.md
---

# p4lottery Observatory — Experience Spine (`EXPERIENCE.md`)

> **Spines win on conflict.** Visual tokens and anatomy live in `DESIGN.md` (referenced via `{path.to.token}`). Composition references: [observatory-multi-surface.html](_bmad-output/planning-artifacts/ux-designs/ux-lottery-engine-2026-11-26/mockups/observatory-multi-surface.html) and Google Stitch screen references in `_bmad-output/planning-artifacts/ux-designs/ux-lottery-engine-2026-11-26/imports/`.

## Foundation

- **Multi-Surface Architecture:** One coherent experience across **4 surfaces**—**CLI/TUI** (canonical `./p4lottery` entrypoint, where power sessions start), **Desktop Cockpit** (PySide6), **Web** (responsive browser observatory), and **Mobile** (Expo draw-day handoff companion).
- **Stakes:** **Hobby + Regulated** — joyful intellectual exploration paired with transparent mathematical honesty and zero predatory gambling cues.
- **Core Posture:** Offline-first by default (local draw history, OS hardware entropy, bundled sample CSVs, opt-in fetcher plugins), universal game agnosticism across global lotteries (`DrawRules`), and strict Zero-PII privacy.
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

→ Composition references: [mockups/observatory-multi-surface.html](_bmad-output/planning-artifacts/ux-designs/ux-lottery-engine-2026-11-26/mockups/observatory-multi-surface.html), [imports/desktop_observatory_wizard_spaghetti_comparison/screen.png](_bmad-output/planning-artifacts/ux-designs/ux-lottery-engine-2026-11-26/imports/desktop_observatory_wizard_spaghetti_comparison/screen.png), [imports/desktop_popperian_arena_devil_s_advocate/screen.png](_bmad-output/planning-artifacts/ux-designs/ux-lottery-engine-2026-11-26/imports/desktop_popperian_arena_devil_s_advocate/screen.png), [imports/mobile_draw_day_handoff_3_second_ticket_x_ray/screen.png](_bmad-output/planning-artifacts/ux-designs/ux-lottery-engine-2026-11-26/imports/mobile_draw_day_handoff_3_second_ticket_x_ray/screen.png). **Spines win on conflict.**

## Voice and Tone

Microcopy is **warm, curious, witty, and mathematically honest**—like a sharp, friendly science-museum curator. Never predatory casino hype; never stern, scolding compliance jargon.

| Do (Warm Observatory Voice) | Don't (Rejected Hype or Stern Scolding) |
| --- | --- |
| *"3 lenses converged on this balanced 3:3 ticket—18 extreme combos pruned."* | *"AI LOCKED! 94% HOT WIN SIGNAL!"* |
| *"True jackpot odds: 1 in 50,063,860. Play for fun—budget at 2/6."* | *"STATISTICALLY GUARANTEED DRAIN: -$2.81 / play."* |
| *"Take a breather, astronomer—your fun budget is locked until Monday."* | *"WARNING: ZERO-DELUSION PROTOCOL VIOLATION."* |
| *"Awesome 4/6 hit! Pure chance hits this 1 in X draws—enjoy the moment and keep your budget steady."* | *"YOU'RE ON A STREAK! DOUBLE DOWN NOW!"* |
| *"Devil's Advocate: Pure Hardware RNG tied your blend over 100 draws. Want to tweak a parameter or try a wilder lens?"* | *"Your hypothesis failed. Strategy invalid."* |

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

## Interaction Primitives

- **CLI / TUI (Keyboard-First Canonical Surface):**
  - `1` / `2` / `3` — Switch Altitude (`Ritual` / `Explorer` / `Lab`)
  - `g a` / `g w` / `g p` / `g l` — Jump to Atlas, Wizard, Popperian Arena, Discovery Lab
  - `Tab` / `↑↓` — Navigate bookmarked collections and lens weights; `←→` adjust weights/Hygiene slider
  - `d` — Run Devil's Advocate falsifier; `b` — Toggle Blind Taste Test; `m` — Send to Mobile; `e` — Export Card (`md` / `png` / `ansi`)
  - `?` — Toggle shortcut legend; `Esc` — Back / cancel
- **Desktop Cockpit & Web:** Full keyboard parity with CLI/TUI shortcuts plus direct mouse sliders, sortable comparison columns, and one-click Lens Teleport.
- **Mobile Companion:** Thumb-friendly bottom bar (`X-Ray | Arena | Tickets`), tap to inspect ball decade/parity breakdown, swipe between coalesced tickets, tap-to-reveal Blind Taste Test.
- **Banned Everywhere:** Infinite scroll on draw ledgers (use paginated/windowed history), hover-only critical info on touch screens, modal stacks deeper than 1 level, auto-playing audio/confetti on lucky hits, or dark-pattern "bet again" nudges.

## Accessibility Floor

Visual contrast and semantic token pairs live in `DESIGN.md`. Behavioral floor across all 4 surfaces:

- **WCAG 2.2 AA** minimum across both Light (`{colors.surface-base}`) and Dark (`{colors.surface-base-dark}`) modes.
- **Colorblind-Safe Encoding:** Every color cue pairs with shape or text (`ODD`/`EVN` sub-labels on balls, `✓` on Hygiene badges, explicit `Baseline (Ref)` text on Pure Random rows).
- **Keyboard & Focus Discipline:** Logical `Tab` order matching visual reading order; visible `2px` focus rings (`{colors.primary}` / `{colors.primary-dark}`); `Esc` always dismisses overlays.
- **Screen Readers & CLI Assistive Parity:** `aria-live="polite"` announces recalculations, Ticket X-Ray updates, and Devil's Advocate verdicts; CLI/TUI honors `NO_COLOR` and `--plain` output flags for screen readers.
- **Reduced Motion:** Honors `prefers-reduced-motion: reduce`—disables lift transitions and swaps Blind Taste Test reveals instantaneously.

## Responsive & Platform

| Surface / Breakpoint | Layout & Capability Focus |
| --- | --- |
| **CLI / TUI (`./p4lottery`)** | Canonical engine & keyboard studio. Full Wizard, Lens Patchbay, Spaghetti table, ASCII Ticket X-Ray, Paper League, External CSV Sandbox, and ANSI/MD/PNG export. |
| **Desktop Cockpit (`≥ 1024px`)** | Persistent Bookmarked Collections sidebar + 2-column Wizard/Comparison workspace + rich matplotlib/chart panels and fast `<200ms` tab switching. |
| **Web Responsive (`768–1023px` & `≥ 1024px`)** | Mirrors Desktop Cockpit; sidebar collapses into a slide-over drawer on tablet. |
| **Mobile Companion (`< 768px`)** | Focused 3-tab bottom bar (`X-Ray | Arena | Tickets`). Receives handed-off tickets from CLI/Desktop/Web, tracks draw-day Fun Budget, runs Blind Reveal, and views Paper League standings. |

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
