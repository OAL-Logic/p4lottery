---
tracker_id: ""
type: epic
title: "Popperian Arena as a Teletext results service with selectable themes"
parent: initiative-lottery-engine
covers: ["R55"]
sources:
  - _bmad-output/initiative-lottery-engine/tickets/epic-popperian-arena-teletext/spec-arena-teletext/SPEC.md
  - PRODUCT.md
companions:
  - EXPERIENCE.md
  - DESIGN.md
after: []
refined: false
risk: high
---

# Popperian Arena as a Teletext results service with selectable themes

## Description

The Popperian Arena is the zero-money game surface of the observatory: a Blind Taste Test, league standings, a falsifier and a pattern hunt. It is not implemented yet. This epic builds it as an `arena` route in `web/`, shaped as numbered pages on a 40 × 24 character grid with four coloured loop keys and a REVEAL key, with four selectable display themes (Teletext, Game Record, Collider, Moiré). Themes change colour, ground and marks only. The confirmed brief is `spec-arena-teletext/SPEC.md`.

## Outcome

A player finishes a round understanding that their lens did no better than chance, in a look that differs from the Warm Observatory identity.

## Invariants

- **INV-1 — Zero money:** The Arena shall show no real-money action, odds claim or operator link.
- **INV-2 — Pure Random peer:** The Arena shall show Pure Random as a peer row in every standings view.
- **INV-3 — No flashing:** The Arena shall flash no content.
- **INV-4 — Masked lenses:** WHILE a Blind Taste Test is unrevealed, the Arena shall hide the lens names behind ALPHA and BETA.
- **INV-5 — No trademarks:** The Arena shall use no Ceefax, Oracle or BBC name, logo or page layout.

## Done when

- The four loops (Blind Taste Test, league, falsifier, pattern hunt) work on Mega-Sena 6/60, Lotofácil 15/25 and Powerball 5/69+1/26.
- Each of the eight palettes (four themes, light and dark) passes WCAG 2.2 AA contrast.
- Every page shows the equal-probability line, and the Arena works offline.
- Demonstration data is labeled synthetic.
- The finish review audits the build against the direction contract in the brief.

## Boundaries

- Non-goal: a different layout per theme.
- Non-goal: real-money play, real-ticket league scoring, and the Expo app.
- Non-goal: floating windows and docking (own spec: `forge-dockable-workspace-layouts`).
- Touch point: the `arena` workspace panel in the dockable-layouts spec; owner: that spec.

## References

- spec — _bmad-output/initiative-lottery-engine/tickets/epic-popperian-arena-teletext/spec-arena-teletext/SPEC.md (confirmed brief and direction contract)
- product — PRODUCT.md, sections Users, Capabilities and Constraints
- experience — EXPERIENCE.md, Flow 2 and State Patterns
- parent — _bmad-output/initiative-lottery-engine/initiative-lottery-engine.md

## Notes

- Open question: What does v1 do for localization of 40-column strings (German length, CJK double-width cells, right-to-left)? Owner: the user, or Sally (`bmad-agent-ux-designer`) in a fresh chat.
- Assumption: League state persists in IndexedDB on the web until spike CAP-6 picks an engine-side store.
- Assumption: The pixel font licence is checked and added to `THIRD_PARTY_NOTICES.md` before it ships; `ui-monospace` is the fallback.
- Assumption: Arena data comes from `web/src/engine/` (`montecarlo.ts`, `backtest.ts`, `generate.ts`, `rank.ts`); not verified for league scoring.
- Decision: 2026-12-08 the user placed this epic behind the engine services epic (16) and its follow-on (18), and rated it risk high.
- Decision: 2026-12-08 the brief was copied from `.scratch/arena-teletext/spec.md` (git-ignored) into this epic's folder so it can be cited.
