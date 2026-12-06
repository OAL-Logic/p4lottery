---
name: p4lottery Observatory
description: Warm archival science-zine and celestial observatory visual system for multi-surface global lottery exploration (CLI/TUI, Desktop Cockpit, Web, Mobile).
status: final
updated: 2026-11-27
sources:
  - _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/SPEC.md
  - _bmad-output/initiative-lottery-engine/competitive-lottery-analytics-web-app-2026-11-27/competitive-lottery-analytics-web-app-2026-11-27.md
colors:
  # Light Mode — Archival Research Paper (True Warm Cream, zero lavender drift)
  surface-base: '#FAF4EA'
  surface-card: '#FFFDF9'
  surface-panel: '#F3EAD9'
  ink-primary: '#1E1726'
  ink-muted: '#655972'
  border-hairline: '#E5D9C5'
  primary: '#3730A3'
  on-primary: '#FFFDF9'
  primary-tint: '#ECEBFA'
  accent: '#D9531E'
  on-accent: '#FFFDF9'
  accent-tint: '#FCEAE2'
  pass: '#0F766E'
  on-pass: '#FFFDF9'
  pass-tint: '#E4F5F3'
  warning: '#B45309'
  warning-tint: '#FEF3C7'
  error: '#B91C1C'
  error-tint: '#FEE2E2'
  heatmap-low: '#F3EAD9'
  heatmap-mid: '#E9D5B8'
  heatmap-high: '#F5C4A8'
  chart-grid: '#E5D9C5'
  chart-bar: '#C7C2E8'
  chart-band-p10-p90: '#E4F5F3'

  # Dark Mode — Starlight Chamber (Warm Plum-Navy)
  surface-base-dark: '#15121F'
  surface-card-dark: '#1E1A2C'
  surface-panel-dark: '#272138'
  ink-primary-dark: '#FAF5EE'
  ink-muted-dark: '#B2A6C4'
  border-hairline-dark: '#332B47'
  primary-dark: '#93A5FD'
  on-primary-dark: '#141026'
  primary-tint-dark: '#252145'
  accent-dark: '#FF8254'
  on-accent-dark: '#260B02'
  accent-tint-dark: '#3A1E1A'
  pass-dark: '#4AD6C5'
  on-pass-dark: '#042622'
  pass-tint-dark: '#152F2E'
  warning-dark: '#FBBF24'
  warning-tint-dark: '#332512'
  error-dark: '#F87171'
  error-tint-dark: '#3B191D'
  heatmap-low-dark: '#221D32'
  heatmap-mid-dark: '#342A4A'
  heatmap-high-dark: '#4D2B26'
  chart-grid-dark: '#332B47'
  chart-bar-dark: '#3B3663'
  chart-band-p10-p90-dark: '#152F2E'
typography:
  display:
    fontFamily: Space Grotesk
    fontSize: 40px
    fontWeight: '700'
    lineHeight: 48px
    letterSpacing: -0.03em
  display-mobile:
    fontFamily: Space Grotesk
    fontSize: 28px
    fontWeight: '700'
    lineHeight: 34px
    letterSpacing: -0.02em
  headline-lg:
    fontFamily: Space Grotesk
    fontSize: 28px
    fontWeight: '600'
    lineHeight: 36px
    letterSpacing: -0.02em
  headline-md:
    fontFamily: Space Grotesk
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 26px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Space Grotesk
    fontSize: 16px
    fontWeight: '600'
    lineHeight: 22px
  body-lg:
    fontFamily: Hanken Grotesk
    fontSize: 17px
    fontWeight: '400'
    lineHeight: 26px
  body-md:
    fontFamily: Hanken Grotesk
    fontSize: 15px
    fontWeight: '400'
    lineHeight: 22px
  body-sm:
    fontFamily: Hanken Grotesk
    fontSize: 13px
    fontWeight: '400'
    lineHeight: 18px
  mono-lg:
    fontFamily: JetBrains Mono
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 26px
    letterSpacing: -0.02em
  mono-md:
    fontFamily: JetBrains Mono
    fontSize: 14px
    fontWeight: '500'
    lineHeight: 20px
  mono-sm:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: '500'
    lineHeight: 16px
  mono-xs:
    fontFamily: JetBrains Mono
    fontSize: 11px
    fontWeight: '500'
    lineHeight: 14px
  label-caps:
    fontFamily: Space Grotesk
    fontSize: 11px
    fontWeight: '700'
    lineHeight: 14px
    letterSpacing: 0.08em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  xs: 0.25rem
  sm: 0.5rem
  md: 1rem
  lg: 1.5rem
  xl: 2.25rem
  gutter: 1.25rem
  gutter-mobile: 0.75rem
  margin: 2rem
  margin-mobile: 1rem
  topbar-height: 3.5rem
  sidebar-width: 13.75rem
  bottom-nav-height: 4rem
  pick-cell-gap: 0.375rem
components:
  specimen-ball:
    background: '{colors.surface-card}'
    borderColor: '{colors.primary}'
    textColor: '{colors.ink-primary}'
    radius: '{rounded.full}'
    fontFamily: '{typography.mono-md.fontFamily}'
  specimen-ball-bonus:
    background: '{colors.accent-tint}'
    borderColor: '{colors.accent}'
    textColor: '{colors.accent}'
    radius: '{rounded.full}'
    fontFamily: '{typography.mono-md.fontFamily}'
  button-primary:
    background: '{colors.primary}'
    textColor: '{colors.on-primary}'
    radius: '{rounded.DEFAULT}'
  button-secondary:
    background: '{colors.surface-card}'
    borderColor: '{colors.border-hairline}'
    textColor: '{colors.ink-primary}'
    radius: '{rounded.DEFAULT}'
  ticket-xray-card:
    background: '{colors.surface-card}'
    borderColor: '{colors.border-hairline}'
    accentRail: '{colors.accent}'
    radius: '{rounded.lg}'
  hygiene-badge:
    background: '{colors.pass-tint}'
    borderColor: '{colors.pass}'
    textColor: '{colors.pass}'
    radius: '{rounded.DEFAULT}'
  odds-reality-card:
    background: '{colors.surface-panel}'
    borderColor: '{colors.border-hairline}'
    textColor: '{colors.ink-primary}'
    radius: '{rounded.lg}'
  pwa-topbar:
    background: '{colors.surface-card}'
    borderColor: '{colors.border-hairline}'
    textColor: '{colors.ink-primary}'
    height: '{spacing.topbar-height}'
  pwa-bottom-nav:
    background: '{colors.surface-card}'
    borderColor: '{colors.border-hairline}'
    activeColor: '{colors.primary}'
    inactiveColor: '{colors.ink-muted}'
    height: '{spacing.bottom-nav-height}'
  freshness-pill:
    background: '{colors.surface-panel}'
    borderColor: '{colors.border-hairline}'
    textColor: '{colors.ink-muted}'
    radius: '{rounded.full}'
    fontFamily: '{typography.mono-xs.fontFamily}'
  pick-cell-variable:
    background: '{colors.surface-card}'
    borderColor: '{colors.border-hairline}'
    textColor: '{colors.ink-primary}'
    radius: '{rounded.md}'
    fontFamily: '{typography.mono-md.fontFamily}'
  pick-cell-fixed:
    background: '{colors.primary}'
    borderColor: '{colors.primary}'
    textColor: '{colors.on-primary}'
    radius: '{rounded.md}'
    fontFamily: '{typography.mono-md.fontFamily}'
  pick-cell-excluded:
    background: '{colors.surface-panel}'
    borderColor: '{colors.error}'
    textColor: '{colors.ink-muted}'
    radius: '{rounded.md}'
    fontFamily: '{typography.mono-md.fontFamily}'
  pick-cell-bonus:
    background: '{colors.accent-tint}'
    borderColor: '{colors.accent}'
    textColor: '{colors.accent}'
    radius: '{rounded.full}'
    fontFamily: '{typography.mono-md.fontFamily}'
  filter-histogram-slider:
    barColor: '{colors.chart-bar}'
    bandColor: '{colors.chart-band-p10-p90}'
    trackColor: '{colors.border-hairline}'
    thumbColor: '{colors.primary}'
    radius: '{rounded.DEFAULT}'
  honesty-badge:
    background: '{colors.surface-panel}'
    borderColor: '{colors.pass}'
    textColor: '{colors.ink-primary}'
    radius: '{rounded.DEFAULT}'
  status-banner-offline:
    background: '{colors.primary-tint}'
    borderColor: '{colors.primary}'
    textColor: '{colors.ink-primary}'
    radius: '{rounded.lg}'
  status-banner-stale:
    background: '{colors.warning-tint}'
    borderColor: '{colors.warning}'
    textColor: '{colors.ink-primary}'
    radius: '{rounded.lg}'
  worker-progress-bar:
    trackColor: '{colors.surface-panel}'
    fillColor: '{colors.primary}'
    textColor: '{colors.ink-primary}'
    radius: '{rounded.full}'
---

# p4lottery Observatory — Visual Design (`DESIGN.md`)

> **Spines win on conflict.** Reference visuals live in `_bmad-output/initiative-lottery-engine/ux-lottery-engine-2026-11-26/mockups/observatory-multi-surface.html` and `_bmad-output/initiative-lottery-engine/ux-lottery-engine-2026-11-26/imports/`. Where Stitch imports drifted toward cool lavender (`#fff7ff`) or omitted Dark Mode tokens, this `DESIGN.md` is authoritative.

## Brand & Style

`p4lottery Observatory` fuses an **indie risograph science zine** with a **warm celestial observatory**. It is designed to feel **fun, curious, clean, and truthful**—inviting informed players to explore mathematical, statistical, scientific-paper, natural, and esoteric patterns across world lotteries without ever feeling cold or manipulative.

- **Explicitly NOT a Finance App or Casino:** Rejects dark Wall Street trading cockpits, neon cyberpunk glows, skeuomorphic gold coins, and pulsing "HOT WIN!" badges.
- **Warm Observatory Humanism:** Archival warm cream paper in daylight and cozy plum-navy starlight at night create a calm, tactile studio table.
- **Radical Clarity:** Every generated ticket and simulation surfaces its rationale, combinatorial hygiene, and exact mathematical odds with editorial dignity rather than fine print.

## Colors

All color pairs meet **WCAG 2.2 AA+** contrast (`≥ 4.5:1` for body text, `≥ 3:1` for large text and UI boundaries). Color is never the sole carrier of meaning—badges, `ODD`/`EVN` tags, and `✓` checkmarks always accompany semantic color.

### Light Mode (Archival Research Paper)
- **Canvas (`{colors.surface-base}` `#FAF4EA`):** Warm archival cream parchment. Never cool white or pinkish-lavender.
- **Card Surface (`{colors.surface-card}` `#FFFDF9`):** Crisp natural cotton cardstock for Ticket X-Rays, Wizard panels, and comparison tables.
- **Recessed Panel (`{colors.surface-panel}` `#F3EAD9`):** Soft warm tint for lens patchbay trays, altitude switchers, and reality-check blocks.
- **Ink (`{colors.ink-primary}` `#1E1726` / `{colors.ink-muted}` `#655972`):** Warm espresso ink for primary copy and plum-slate for secondary metadata.
- **Primary (`{colors.primary}` `#3730A3`):** Royal Observatory Indigo for primary CTAs, active altitude pills, and structural focus.
- **Accent (`{colors.accent}` `#D9531E`):** Risograph Vermilion-Amber for coalesced signal highlights, bonus/power balls, and playful focal markers.
- **Hygiene / Pass (`{colors.pass}` `#0F766E`):** Botanical Teal for validated combinatorial hygiene checks, neutral baselines, and fair-play badges.
- **Hairline Border (`{colors.border-hairline}` `#E5D9C5`):** Subtle warm ledger rule line.

### Dark Mode (Starlight Chamber)
- **Canvas (`{colors.surface-base-dark}` `#15121F`):** Deep warm starlight plum-navy.
- **Card Surface (`{colors.surface-card-dark}` `#1E1A2C`) & Panel (`{colors.surface-panel-dark}` `#272138`):** Layered astronomical decks.
- **Ink (`{colors.ink-primary-dark}` `#FAF5EE` / `{colors.ink-muted-dark}` `#B2A6C4`):** Warm chalk foreground with soft lavender-gray metadata.
- **Primary (`{colors.primary-dark}` `#93A5FD`):** Luminous periwinkle-indigo for crisp nocturnal legibility.
- **Accent (`{colors.accent-dark}` `#FF8254`):** Warm solar coral for coalesced signals and bonus balls.
- **Hygiene / Pass (`{colors.pass-dark}` `#4AD6C5`):** Clear mint-teal for verified checks.
- **Hairline Border (`{colors.border-hairline-dark}` `#332B47`):** Quiet structural edge.

### CLI / TUI Semantic ANSI Parity
Because Jimmy starts in `./p4lottery` CLI/TUI, terminal views map 1:1 to the same semantic roles (with automatic no-color plain-ASCII fallback):
- **Primary Headers / Game Tags:** ANSI 24-bit `#93A5FD` (dark terminals) / `#3730A3` (light terminals) or ANSI Blue/Bright Blue.
- **Coalesced Signal / Bonus Ball:** ANSI 24-bit `#FF8254` / `#D9531E` or ANSI Bright Red/Yellow.
- **Hygiene Pass (`✓`):** ANSI 24-bit `#4AD6C5` / `#0F766E` or ANSI Cyan/Green.
- **Odds & Fun-Budget Reality Bar:** Muted neutral foreground with crisp box-drawing borders (`┌─┐│└─┘`).

### Analytical Charts, Heatmaps & Status Tints (PWA)
- **Status Tints (`{colors.warning-tint}` / `{colors.warning-tint-dark}`, `{colors.error-tint}` / `{colors.error-tint-dark}`):** Warm parchment-amber and clay-crimson washes backing stale draw-feed advisories, Safari/iOS 7-day ITP vault callouts, and excluded pick cells while preserving `≥ 4.5:1` ink contrast.
- **Archival X-Ray Heatmap Ramp (`{colors.heatmap-low}`, `{colors.heatmap-mid}`, `{colors.heatmap-high}` and `-dark` pairs):** Three-step warm sand → ochre → terracotta progression (plum-slate → violet-plum → solar-ember in Dark Mode) for Bet-Slip X-Ray frequency/delay overlays. Always legible under `{colors.ink-primary}` / `{colors.ink-primary-dark}` numerals; never neon rainbow gradients.
- **Inline SVG Chart Tokens (`{colors.chart-grid}`, `{colors.chart-bar}`, `{colors.chart-band-p10-p90}` and `-dark` pairs):** Hairline ledger grids, muted indigo-paper histogram bars, and Botanical Teal `p10–p90` empirical band washes.

## Typography

A three-font system balancing playful print-poster identity with exact tabular data legibility:

- **Headlines & Labels (`Space Grotesk`):** Geometric warmth with distinctive glyph character for screen titles, altitude headers, and uppercase micro-labels (`{typography.label-caps.fontFamily}`).
- **Analytical Body (`Hanken Grotesk`):** Open, readable neo-grotesque for strategy explanations, Paper Card summaries, and responsible-play notes (`{typography.body-md.fontFamily}`).
- **Numbers, Balls & Odds (`JetBrains Mono`):** Mandatory tabular lining figures (`font-variant-numeric: tabular-nums`) for all lottery numbers, sums, AC complexity scores, p-values, and exact odds (`1 in 50,063,860`). Dense `00–99` pick cells, X-Ray overlay micro-labels (`Z+1.4`, `FIX`, `EXC`), SVG axis ticks, and `{components.freshness-pill}` draw stamps use `{typography.mono-xs}`.
- **Global i18n & Script Parity:** Localized currency, dates, and large odds use native `Intl.NumberFormat` / `Intl.DateTimeFormat` with tabular figures preserved. Non-Latin locales (e.g., Arabic RTL, CJK) fall back cleanly to system geometric sans/monospace stacks without breaking grid alignment.

## Layout & Spacing

Built on a strict `4px` micro-grid and `8px` baseline rhythm:

- **Desktop / Web (`≥ 1024px`, 12 columns):** Max width `1280px`, `2rem` outer margins, `1.25rem` gutters. Persistent Bookmarked Collections / PWA Navigation sidebar (`{spacing.sidebar-width}` `220px`, collapsible) paired with the main Observatory workspace.
- **Tablet (`768px–1023px`, 8 columns):** `1.5rem` margins; sidebar collapses to an on-demand inline-start slide-over drawer.
- **Mobile (`< 768px`, 4 columns):** `1rem` margins, `0.75rem` gutters, single-column Ticket X-Ray cards with sticky bottom tab bar (`{components.pwa-bottom-nav}`, `{spacing.bottom-nav-height}` `64px` + safe-area inset).
- **CLI / TUI (`≥ 80 cols`):** Box-framed single-column or split-pane layout; gracefully wraps below 80 columns without breaking number alignment.

### Responsive PWA Shell & CSS Logical Properties (RTL/LTR)
- **Sticky Topbar (`{components.pwa-topbar}`, `{spacing.topbar-height}` `56px`):** Fixed at the block-start edge across all web breakpoints. Houses four compact controls: **Game Switcher** (jurisdiction tag + pool shape), **Language/Locale Switcher** (`en-US`, `pt-BR`, `es-ES`, `ar-SA`, etc.), **Data Freshness Pill** (`{components.freshness-pill}`), and **Theme Toggle** (Light/Dark). On Mobile (`< 768px`), secondary switchers tuck into a topbar drawer trigger while Game Switcher and Freshness Pill remain visible.
- **Mandatory CSS Logical Properties:** Every horizontal spacing, border, accent rail, and drawer anchor in the PWA MUST use CSS Logical Properties (`margin-inline-start`, `padding-inline-end`, `border-inline-start`, `inset-inline-start`) so `<html dir="rtl">` mirrors the sidebar, Ticket X-Ray accent rail, and topbar cluster cleanly without directional overrides.

## Elevation & Depth

No heavy Gaussian drop shadows or blurry glassmorphism. Depth comes from **tonal paper layering** and **crisp risograph print offsets**:

1. **Layer 0 (Canvas):** `{colors.surface-base}` / `{colors.surface-base-dark}`.
2. **Layer 1 (Deck Card):** `{colors.surface-card}` / `{colors.surface-card-dark}` with `1px solid` hairline border.
3. **Layer 2 (Hover / Specimen Lift):** Firm printmaker offset shadow — Light: `2px 3px 0px rgba(30, 23, 38, 0.08)`; Dark: `2px 3px 0px rgba(0, 0, 0, 0.45)`.
4. **Layer 3 (Modal / Sheet):** `1.5px` `{colors.primary}` outline over a matte backdrop (`rgba(21, 18, 31, 0.60)`).

## Shapes

Restrained **soft architectural geometry**:
- **General Controls & Chips:** `{rounded.DEFAULT}` (`4px`) to `{rounded.md}` (`6px`).
- **Cards & Panels:** `{rounded.lg}` (`8px`) to `{rounded.xl}` (`12px`).
- **Lottery Specimen Balls & Altitude Pills:** `{rounded.full}` (`9999px`) strict circles/capsules.
- **Focus Rings:** Crisp `2px` solid `{colors.primary}` / `{colors.primary-dark}` with `2px` offset.

## Components

1. **Specimen Balls (`{components.specimen-ball}`):** `36px` desktop / `32px` mobile circular tokens with centered `JetBrains Mono` numerals. Primary pool uses crisp hairline indigo border; bonus/power balls use `{components.specimen-ball-bonus}` vermilion wash. In X-Ray views, each ball carries a colorblind-safe micro-label underneath (`ODD` / `EVN` or decade `D1`–`D6`).
2. **3-Second Ticket X-Ray (`{components.ticket-xray-card}`):** Compact card with a `4px` `{colors.accent}` left rail, game/vendor header, Specimen Balls, one-line Lens Blend pill, 3-tile Hygiene strip (Sum/Parity, AC Score, Contrarian), and Honest Odds footer.
3. **Modular Lens Patchbay Chips:** Interactive weight pills showing percentage + lens category (e.g., `50% Markov Paper`, `30% Lunar CSV`, `20% Hardware RNG`) with crisp border and quick rebalance controls.
4. **Hygiene Slider & Badge (`{components.hygiene-badge}`):** Three-stop segmented control (`Off | Balanced | Strict`) paired with a Botanical Teal verification pill reporting pruned ticket counts.
5. **Spaghetti Comparison Matrix:** Hairline-ruled comparison table (no heavy zebra striping) pitting *Coalesced Blend* vs. *Pure Random (OS)* vs. other lenses side-by-side with right-aligned `JetBrains Mono` metrics.
6. **Odds Reality & Fun-Budget Card (`{components.odds-reality-card}`):** Calm warm panel displaying exact rational odds (`1 in 50,063,860`), a segmented Fun-Budget bar (`2 / 6 tickets`), and direct actions (`Devil's Advocate`, `Send to Mobile`).
7. **Dome Shutter Cool-Down Card:** Warm, witty pause card shown during lucky streaks or long sessions—uses calm muted tones and a gentle astronomer motif rather than red warning sirens.
8. **Buttons (`{components.button-primary}`, `{components.button-secondary}`):** Flat, crisp `1px`-bordered rectangles with `-1px` hover lift and printmaker offset shadow.
9. **PWA Topbar, Global Switchers & Freshness Pill (`{components.pwa-topbar}`, `{components.freshness-pill}`, `{components.pwa-bottom-nav}`):** Hairline block-end rule separating the sticky chrome from the canvas. The Game Switcher chip displays jurisdiction code + pool signature (e.g., `BR · 6/60`, `BR · 15/25`, `BR · 00–99`, `US · 5/69+1/26`, `EU · 5/50+2/12`); the `{components.freshness-pill}` pairs a semantic status dot (`{colors.pass}` fresh, `{colors.warning}` stale, `{colors.primary}` offline-cached) with tabular last-synced draw metadata.
10. **Interactive Bet-Slip X-Ray & 3-State Pick Grid (`{components.pick-cell-variable}`, `{components.pick-cell-fixed}`, `{components.pick-cell-excluded}`, `{components.pick-cell-bonus}`):**
    - **3-State Visual Encoding (Colorblind-Safe):** *Variable* uses `{components.pick-cell-variable}` crisp cardstock; *Fixed* uses solid `{components.pick-cell-fixed}` fill (`{colors.primary}` / `{colors.primary-dark}`) with a pin marker or `FIX` micro-label; *Excluded* uses `{components.pick-cell-excluded}` recessed fill with a `1.5px dashed` `{colors.error}` border and strike-through / `×` (`EXC`) micro-label.
    - **Dual-Pool Separation:** Bonus/secondary pools (Powerball, Mega Ball, Lucky Stars, +Milionária Clovers) render in a distinct recessed tray separated by a `1px` hairline rule and `{typography.label-caps}` heading, using circular `{components.pick-cell-bonus}` vermilion tokens so main and bonus pools are visually unmistakable.
    - **Zero-Index & Multi-Archetype Grid Scaling:** Adapts dynamically to `DrawRules` pool size via CSS Grid with `{spacing.pick-cell-gap}` (`6px`) — `5×5` (`44px+`) for 25-ball games, `10×6` for 60-ball games, and `10×10` zero-indexed (`00–99`) for 100-ball games using `{typography.mono-xs}`. On narrow mobile viewports (`< 420px`), `10×10` grids reflow to 5 columns or enable smooth horizontal scroll so touch targets remain `≥ 36px`.
    - **X-Ray Heatmap Overlay & Legend:** Toggleable overlay applying `{colors.heatmap-low}` / `{colors.heatmap-mid}` / `{colors.heatmap-high}` cell washes with `{typography.mono-xs}` delay Z-score or frequency sub-labels (`Z+1.6`, `14%`) and a compact 3-swatch horizontal legend stating exact numeric thresholds.
11. **Histogram-Overlaid Filter Sliders & Inline SVG Charts (`{components.filter-histogram-slider}`):** Dual-thumb range controls anchored directly below zero-dependency inline SVG histograms (`{colors.chart-bar}` bars over `{colors.chart-grid}` rules). The empirical **p10–p90 Recommended Band** is shaded with `{colors.chart-band-p10-p90}` and `{colors.pass}` boundary ticks alongside a 1-click `"Recommended"` reset chip. All inline SVG charts enforce `≥ 3:1` stroke contrast, solid-vs-dashed series differentiation, `role="img"` + descriptive `aria-label` (with toggleable data table), and keyboard-focusable thumbs.
12. **Inline Equal-Probability Honesty Badge (`{components.honesty-badge}`):** Compact archival notice embedded directly inside smart-generator, filter, and wheeling panels (`border-inline-start: 3px solid {colors.pass}` on `{colors.surface-panel}`) stating *"All combinations have equal probability"* with a balanced-scale glyph—visible at the point of interaction without alarmist red chrome.
13. **Offline, Stale Data & Safari/iOS ITP Safety Banners (`{components.status-banner-offline}`, `{components.status-banner-stale}`):**
    - *Offline / Cached Mode (`{components.status-banner-offline}`):* Calm `{colors.primary-tint}` banner confirming local IndexedDB/Service Worker readiness and cached draw depth.
    - *Stale Draw Data Advisory (`{components.status-banner-stale}`):* Warm `{colors.warning-tint}` card with `{colors.warning}` border and direct `"Import CSV/JSON"` button whenever feeds are delayed or blocked.
    - *Safari/iOS 7-Day ITP Vault Backup Callout (`{components.status-banner-stale}`):* Calm advisory banner surfacing WebKit's 7-day inactivity eviction policy with inline `"Export Vault JSON"`, `"Copy Share Link"`, and `"Add to Home Screen"` actions.
14. **Web Worker Progress Bar & Cancel Action (`{components.worker-progress-bar}`):** Deterministic `{rounded.full}` progress rail (`{colors.surface-panel}` track, `{colors.primary}` fill) paired with tabular `JetBrains Mono` completion percentage/trial count, a crisp `Cancel` `{components.button-secondary}` button, and a muted note when mobile Jetsam batch-size caps are engaged.

## Do's and Don'ts

- **DO** keep Light Mode strictly warm archival cream (`#FAF4EA` / `#FFFDF9`) and Dark Mode warm starlight plum-navy (`#15121F` / `#1E1A2C`).
- **DO** pair every color-coded metric with a text label or icon (`✓`, `ODD`/`EVN`, `FIX`/`EXC`, `H₀`) for full colorblind accessibility.
- **DO** render all lottery numbers, sums, AC scores, and odds in tabular `JetBrains Mono`.
- **DO** author PWA layouts with CSS Logical Properties (`margin-inline-start`, `border-inline-start`) so RTL locales mirror cleanly without layout regressions.
- **DO** surface equal-probability honesty badges inline inside generator/filter controls and present Safari/iOS ITP vault backup advisories clearly without alarmist styling.
- **DON'T** drift into pinkish-lavender backgrounds, cyberpunk neon greens, casino golds, rainbow heatmap blobs, or glossy 3D spheres.
- **DON'T** style responsible-play checks as alarming red financial-loss alerts or bury exact odds in micro-footnotes.
- **DON'T** overload Altitude 1 (*Ritual*) or Mobile X-Ray cards with Lab-level p-values and raw matrices.
