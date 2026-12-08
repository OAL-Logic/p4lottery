# Popperian Arena: Teletext results service with selectable themes

Status: brief confirmed 2026-12-08, not built
Triage: ready-for-agent
Source: `/impeccable shape` session. Product truth lives in `PRODUCT.md`. Seed key for the visual-direction roll: `92a74b05` (pick card, Teletext).

## Scope

New `arena` route in `web/` (React/TS). Replaces the Warm Observatory look **for this route only**. `DESIGN.md` is unchanged for every other route. Visitor mode: Experience (the player is inside the game).

## Audience and job

- Jimmy: short rounds on laptop or phone. "Does my blend beat pure chance?"
- Ky: reads standings that automation produced.
- Outcome: the player ends a round understanding that their lens did no better than chance. Pure Random is always a peer row.

## Direction (confirmed)

**Teletext Results Service.** The Arena is a set of numbered pages on a strict 40 x 24 character grid with block-mosaic charts. The grid maps one to one onto a terminal.

| Page | Content |
| --- | --- |
| P100 | Index and today's status |
| P199 | Display (theme) settings |
| P200 | Blind Taste Test |
| P300 | League table (subpages = draws or seasons, for example 288/3) |
| P400 | Falsifier (Devil's Advocate) |
| P500 | Pattern hunt |
| P900 | Cool-down (Dome Shutter) |

- Navigation: four coloured keys at the foot of the screen, one per loop, plus typing a three-digit page number. Visible buttons mirror every key.
- Focal moment: REVEAL. ALPHA and BETA lens names stay hidden until the player reveals them.
- Other mechanics: HOLD freezes subpage rotation. Loading text reads "Searching P400...".
- Motion: pages draw row by row in about 300 ms, instant under reduced motion. No flashing, no sound, no confetti.
- Type: pixel-grid monospace, self-hosted. Check its LICENSE and add it to `THIRD_PARTY_NOTICES.md` before it ships.

## Themes (confirmed: colour, ground and marks only)

Layout, page grid, keys and REVEAL are identical in every theme. A theme is a palette in two modes (light and dark), a ground treatment, and a mark set for cell glyphs.

| Theme | Marks | Palette and ground |
| --- | --- | --- |
| Teletext (default) | Block mosaic | Teletext primaries on black. Blue is a fill only, with white or yellow text. Light mode: inverted white page with the same block headers. |
| Game Record | Slate and shell stones, vermilion ruling mark | Night: tournament felt. Day: white scoresheet. |
| Collider | Thin track lines, calorimeter bars, line weight = confidence | Vacuum black, steel blue, yellow and cyan. No glow, no neon on text. |
| Moire | Black and white only, line frequency as the signal | Black on white or white on black. Static only. Never behind text. |

- Switch from P199 (number keys), the Arena toolbar, and Settings. Stored as a local preference scoped to the Arena in v1. Not part of a saved layout.
- `forced-colors` overrides every theme. `prefers-contrast: more` suggests Moire.
- Each of the eight palettes (4 themes x 2 modes) must pass WCAG 2.2 AA, checked per palette.

## Layout and interaction

- The screen is one real-text grid, not a canvas. Tables are real tables. Block charts are `role="img"` with a data-table toggle. Page changes are announced politely.
- Keyboard: digits for a page, `R` `G` `Y` `C` for the coloured keys, `H` for HOLD.
- Contained, aspect-locked "screen" panel inside the existing shell (recommended, confirmed with the brief). Full width on phones. Footer row at least 44 px tall for touch.
- In the dockable layout spec this is the `arena` workspace panel.

## States and ranges

4 to 12 lenses with Pure Random pinned. 100-draw bench, Monte Carlo about 10k. Empty league ("No fixtures yet. Next official draw: ..."), adjourned until an official draw syncs, offline and stale-feed header states, cool-down page, "page not in this archive" error. Lens names up to 18 characters, with a code and legend for longer ones. Demonstration data must be labeled synthetic.

## Anti-goals

No flashing. No casino cues. No money or odds claims. No legibility-hurting scanline effects. **No Ceefax, Oracle or BBC names, logos or page layouts** (real trademarks). No layout changes per theme in v1.

## Open decisions (a builder must not invent these)

- League storage: SQLite or JSON/TOML (spike CAP-6).
- TUI block graphics: Unicode sextants with an ASCII fallback.
- Localization: German-length strings, CJK wide characters taking two cells, RTL.
- Familiarity risk: teletext is nostalgic in Europe, less so in Brazil. The grid and REVEAL must carry the idea without the nostalgia.
- Where Arena data comes from: `web/src/engine/` (`montecarlo.ts`, `backtest.ts`, `generate.ts`, `rank.ts`) is the likely base. Not verified for league scoring.
- Record the Arena world in `DESIGN.md` only at finish, as a surface-specific addition.

## Direction contract (for the build)

THESIS: The Arena is a numbered-page results service, not a dashboard; it refuses the card-and-leaderboard game lobby.
OWN-WORLD: A 40 x 24 character lattice, block-mosaic charts, four coloured loop keys, page numbers and subpages; recognizable with all content removed. Themes recolour and re-mark it without changing it.
STORY: The player sees two hidden tickets, picks, presses REVEAL, and understands that chance matched their lens.
FIRST VIEWPORT: The aspect-locked screen centered in the shell: header row (page number, title, sync state), the blind pair in double-height rows, REVEAL as a visible key, the four coloured keys in the footer row, the equal-probability line always on screen.
FORM: Teletext Results Service (pick card), seed key 92a74b05.
FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance.
