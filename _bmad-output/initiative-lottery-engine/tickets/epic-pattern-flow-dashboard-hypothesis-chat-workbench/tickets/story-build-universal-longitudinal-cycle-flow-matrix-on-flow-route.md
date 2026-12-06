---
id: 3
type: story
title: "Build Universal Longitudinal Cycle & Flow Matrix on `/flow` Route"
parent: epic-pattern-flow-dashboard-hypothesis-chat-workbench
covers: [R2]
okrs: []
invariants: []
context: ["web/src/ssg/routes.ts", "web/src/ssg/prerender.mjs", "web/src/ssg/entry-server.tsx", "web/src/ui/App.tsx", "web/src/ui/GameContext.tsx", "web/src/ui/components.tsx", "web/tests/site.test.tsx", "web/tests/a11y.test.ts", "DESIGN.md", "EXPERIENCE.md"]
after: []
refined: true
hitl: false
risk: low
---

<!-- Refined Story: source is the pattern-flow SPEC, capability CAP-2 (companion `flow-tool-contract-and-runtime.md`, section 4). Requirement IDs cite epic R2. -->

# Build Universal Longitudinal Cycle & Flow Matrix on `/flow` Route

## Description

Players cannot see draw-by-draw number flow. This story adds the pre-rendered route `/<locale>/<game>/flow` with a flow matrix whose bands come from the game rules. The matrix works with no chat and no AI.

## Requirements

- **R2-a — Route:** WHEN the build runs, it shall pre-render `/<locale>/<game>/flow` for each locale and each game.
- **R2-b — Bands from grid:** WHERE `DrawRules` defines a 2D board, the matrix shall make one band for each board row.
- **R2-c — Bands from decades:** WHERE `DrawRules` defines no board, the matrix shall make one band for each block of 10 numbers.
- **R2-d — Bonus tray:** WHERE the game has a bonus pool, the matrix shall show it in a collapsible tray below the main bands.
- **R2-e — Windows:** WHEN the user picks 10, 20 or 30, the matrix shall show that number of latest draws.
- **R2-f — Active Cycle:** WHEN the user opens the Active Cycle view, the matrix shall paginate it by pool size.
- **R2-m — Page size:** The matrix shall show 30 draws a page for N above 40 and 60 draws a page for N of 40 or below.
- **R2-g — Mobile:** WHILE the viewport is narrower than 768 px, the matrix shall show each band as a tap-to-expand sparkbar.
- **R2-h — Markers:** The matrix shall mark a hit with `●`, a repeat of the previous draw with `◎` and a cycle-missing number with `○`.
- **R2-i — Palette:** The matrix shall use only the 3-step archival ramp of `DESIGN.md`.
- **R2-j — No AI:** WHEN no AI is set, the matrix shall stay fully interactive.
- **R2-k — Zero-indexed pool:** WHEN the pool starts at 0, the matrix shall include 0 in the first band.

## Invariants & Boundaries

- Must not change: the other routes and the route count rules of the site test, except for the new route set.
- Must not use rainbow colors. Markers must not rely on color alone.
- Must not show any text that suggests a number is "due". The page states that each draw is independent.
- Must not assume a game. Bands, tray and page size come from `DrawRules`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R2-a | build and site test | flow route for each locale and game | `vitest` and build check |
| R2-b, R2-c | `br/lotofacil` (5×5), `br/mega-sena` (6×10), `br/lotomania` (00 to 99) | bands match rows or decades | `vitest` |
| R2-d | `us/powerball` | bonus tray present and collapsible | `vitest` |
| R2-f | N of 60 and N of 25 | 30 and 60 per page | `vitest` |
| R2-g | 600 px viewport | sparkbars; expand on tap | Component test |
| R2-h, R2-i | rendered cells | three markers; only ramp tokens | Test on tokens |
| R2-j | page with no AI set | matrix works | Component test |

Verify: Build the site. Open `/en-US/br-lotofacil/flow/` on desktop and at 600 px width. The matrix shows rows as bands, the markers and the window selector.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/epic-pattern-flow-dashboard-hypothesis-chat-workbench.md, section Requirements
- spec — _bmad-output/initiative-lottery-engine/tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/spec-pattern-flow-dashboard-and-chat/flow-tool-contract-and-runtime.md, section 4
- design — DESIGN.md; EXPERIENCE.md

## Notes

- Assumption: The existing 56-route count and `?view=` routing change when a new route is added. The site test and `verify-dist` count rules update with this story. Story 12.5 also edits `web/tests/site.test.tsx`. Merge conflicts are likely across lanes.
- Assumption: The UX artifacts (`DESIGN.md`, `EXPERIENCE.md`) settle colors and states. If the user wants a new layout, offer the UX designer in a fresh chat. The builder otherwise follows the SPEC table.
