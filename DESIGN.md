---
name: p4lottery Observatory
description: Warm archival science-zine and celestial observatory visual system for multi-surface global lottery exploration (CLI/TUI, Desktop Cockpit, Web, Mobile).
status: final
updated: 2026-11-27
sources:
  - _bmad-output/specs/spec-lottery-observatory/SPEC.md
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
  error: '#B91C1C'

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
  error-dark: '#F87171'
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
---

# p4lottery Observatory — Visual Design (`DESIGN.md`)

> **Spines win on conflict.** Reference visuals live in `_bmad-output/planning-artifacts/ux-designs/ux-lottery-engine-2026-11-26/mockups/observatory-multi-surface.html` and `_bmad-output/planning-artifacts/ux-designs/ux-lottery-engine-2026-11-26/imports/`. Where Stitch imports drifted toward cool lavender (`#fff7ff`) or omitted Dark Mode tokens, this `DESIGN.md` is authoritative.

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

## Typography

A three-font system balancing playful print-poster identity with exact tabular data legibility:

- **Headlines & Labels (`Space Grotesk`):** Geometric warmth with distinctive glyph character for screen titles, altitude headers, and uppercase micro-labels (`{typography.label-caps.fontFamily}`).
- **Analytical Body (`Hanken Grotesk`):** Open, readable neo-grotesque for strategy explanations, Paper Card summaries, and responsible-play notes (`{typography.body-md.fontFamily}`).
- **Numbers, Balls & Odds (`JetBrains Mono`):** Mandatory tabular lining figures (`font-variant-numeric: tabular-nums`) for all lottery numbers, sums, AC complexity scores, p-values, and exact odds (`1 in 50,063,860`).

## Layout & Spacing

Built on a strict `4px` micro-grid and `8px` baseline rhythm:

- **Desktop / Web (`≥ 1024px`, 12 columns):** Max width `1280px`, `2rem` outer margins, `1.25rem` gutters. Persistent Bookmarked Collections sidebar (`220px`) paired with the main Observatory workspace.
- **Tablet (`768px–1023px`, 8 columns):** `1.5rem` margins; sidebar collapses to an on-demand drawer.
- **Mobile (`< 768px`, 4 columns):** `1rem` margins, `0.75rem` gutters, single-column Ticket X-Ray cards with sticky bottom tab bar (`X-Ray | Arena | Tickets`).
- **CLI / TUI (`≥ 80 cols`):** Box-framed single-column or split-pane layout; gracefully wraps below 80 columns without breaking number alignment.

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

## Do's and Don'ts

- **DO** keep Light Mode strictly warm archival cream (`#FAF4EA` / `#FFFDF9`) and Dark Mode warm starlight plum-navy (`#15121F` / `#1E1A2C`).
- **DO** pair every color-coded metric with a text label or icon (`✓`, `ODD`/`EVN`, `H₀`) for full colorblind accessibility.
- **DO** render all lottery numbers, sums, AC scores, and odds in tabular `JetBrains Mono`.
- **DON'T** drift into pinkish-lavender backgrounds, cyberpunk neon greens, casino golds, or glossy 3D spheres.
- **DON'T** style responsible-play checks as alarming red financial-loss alerts or bury exact odds in micro-footnotes.
- **DON'T** overload Altitude 1 (*Ritual*) or Mobile X-Ray cards with Lab-level p-values and raw matrices.
