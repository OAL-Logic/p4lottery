---
type: story
title: "Interactive web views are tested in a simulated DOM"
context: ["_bmad-output/initiative-lottery-engine/tickets/epic-verified-covering-wheel-lab-full-history/epic-verified-covering-wheel-lab-full-history-retrospective.md"]
after: []
refined: false
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Interactive web views are tested in a simulated DOM

## Description

Click, keyboard and game-change behavior of the Wheel Lab, Ever-Won and Simulations views is proven by tests that dispatch real DOM events. Today only server-side rendering and pure helpers are covered, so this wiring has no automated check.

## Requirements

- **REQ-01 — DOM runner:** WHEN a developer runs `npx vitest run` in `web/`, the test runner shall execute interactive view tests in a simulated DOM.
- **REQ-02 — Existing suite:** WHEN the DOM runner is added, the 685 existing web tests shall pass unchanged.
- **REQ-03 — Wheel Lab generate:** WHEN a test clicks Generate in the Wheel Lab, the view shall render the wheel summary for the selected game.
- **REQ-04 — Wheel Lab redraw:** WHEN a test clicks "Draw another simulated result", the view shall render a new simulated draw outcome.
- **REQ-05 — Ever-Won saved ticket:** WHEN a test clicks the saved-ticket button in Ever-Won, the view shall render tier-by-tier hit results.
- **REQ-06 — Ever-Won no worker:** IF the worker client is unavailable, THEN Ever-Won shall leave the number grid unchanged on a saved-ticket click.
- **REQ-07 — Escape cancels:** WHEN a test dispatches an `Escape` keydown during a Monte Carlo run, the progress control shall cancel the run.
- **REQ-08 — Game change cleans up:** WHEN a test changes the game during a Simulations run, the view shall cancel the run and clear its progress bars.
- **REQ-09 — Game archetypes:** WHERE a requirement names a game, its test shall pass on `br/mega-sena`, `br/lotofacil` and `us/powerball`.

## Invariants & Boundaries

- Must not change: production behavior of any view; this story only adds tests and a development dependency.
- Must not change: the Python engine (`engine/`) and the golden fixtures.
- The DOM runner choice (`happy-dom` or `jsdom`) belongs to the builder. Check its license and record it in `THIRD_PARTY_NOTICES.md` before adding it.
- Keep the default test environment as `node`. Opt each interactive test file into the DOM.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02 | `cd web && npx vitest run` | All files pass, including the 685 existing tests | Automated test |
| REQ-03, REQ-04 | Click Generate, then redraw, on each of the 3 games | Summary appears; a second draw outcome replaces the first | Automated DOM test |
| REQ-05 | Click saved ticket on each of the 3 games | Tier hit rows render | Automated DOM test |
| REQ-06 | Render Ever-Won with no worker client; click saved ticket | Grid is unchanged | Negative DOM test |
| REQ-07 | Start a run, dispatch `Escape` | Cancel is called once; the run stops | Automated DOM test |
| REQ-08 | Start a run, switch game | Cancel is called; progress bars clear | Automated DOM test |
| REQ-09 | Run the suite | Each game-named case runs on all 3 games | Automated test |

Verify: `cd web && npx vitest run && npx tsc --noEmit -p tsconfig.json` ends with no failures and no type errors. Remove one click handler in a scratch copy and see the matching DOM test fail.

## References

- retrospective — _bmad-output/initiative-lottery-engine/tickets/epic-verified-covering-wheel-lab-full-history/epic-verified-covering-wheel-lab-full-history-retrospective.md, finding 5 and open question 1
- parent epic (closed) — _bmad-output/initiative-lottery-engine/tickets/epic-verified-covering-wheel-lab-full-history/epic-verified-covering-wheel-lab-full-history.md, Notes

## Notes

- Decision: 2026-12-06 The user chose a DOM runner over Playwright. A real-browser smoke suite is out of scope here and is not planned.
- Decision: 2026-12-06 The user approved adding interactive web tests, after the retrospective raised the gap.
