---
id: 5
type: story
title: "Wave 1: Spaghetti Comparison Matrix & Multi-Lens Budget Wheel Builder"
parent: epic-exploratory-global-lottery-observatory
covers: [R1]
okrs: []
invariants: []
context:
  - DESIGN.md
  - EXPERIENCE.md
  - docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
  - _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md
after: [3]
refined: true
hitl: false
risk: low
---

# Wave 1: Spaghetti Comparison Matrix & Multi-Lens Budget Wheel Builder

## Description

As a Strategic Gambler comparing approaches on the same upcoming draw, I want a side-by-side comparison with Pure Random pinned as a peer row, and a wheel that splits a fun budget across my lenses. The pilot already renders a one-ticket-per-lens table; this story makes it reproducible and adds the budget wheel.

## Requirements

- **R1 — Baseline row:** The CLI shall show Pure Random (OS Hardware) as a pinned row in every comparison.
- **R1 — Baseline fixed:** The CLI shall keep the Pure Random row even when the user removes it from the lens blend.
- **R1 — Two categories:** WHEN the blend holds two lens categories, the CLI shall show one row for each category and one for the blend.
- **R1 — Same draw:** The CLI shall score every row against the same target draw and the same history window.
- **R1 — Reproducible:** WHEN the user passes the same seed and weights, the CLI shall print the same rows.
- **R1 — Row detail:** WHEN the user selects a row, the CLI shall show the full ticket detail of that row.
- **R1 — No hype:** The CLI shall print no win-percentage claim in the comparison.
- **R1 — Wheel allocation:** WHEN the user requests a wheel, the CLI shall split the ticket count across the selected lenses by weight.
- **R1 — Budget cap:** The CLI shall never output more tickets than the fun-budget cap allows.
- **R1 — Cost from game:** The CLI shall compute ticket cost from `GameDefinition` and print the total.
- **R1 — Cap too low:** IF the cap is lower than one ticket, THEN the CLI shall exit non-zero and name the cheapest valid cap.
- **R1 — Ledger paging:** WHEN a ledger has more rows than the page size, the CLI shall page the ledger.

## Invariants & Boundaries

- Binding invariants: none beyond the epic. ADR-0004 binds this story through the context list.
- Must not change: the pilot table columns, `--plain` output and the hygiene rules from story 14.4.
- Out of scope: the full X-Ray card (story 14.6) and the verified covering wheels of epic 8.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| Baseline row | Blend without `random` | Pure Random row is present and marked Baseline | CLI test |
| Two categories | Blend of two categories | One row per category plus the blend | CLI test |
| Reproducible | Same seed twice | Identical output | Automated test |
| Row detail | Select the blend row | Full ticket detail shows | CLI test |
| Wheel allocation | 3 lenses at 50, 30 and 20, cap of 10 tickets | Tickets split 5, 3 and 2 and sum to 10 or fewer | Unit test |
| Budget cap | Cap of 4 | At most 4 tickets, total cost matches `GameDefinition` | Unit test |
| Cap too low | Cap of 0 | Non-zero exit, cheapest valid cap named | Negative test |
| Three games | `br/mega-sena`, `br/lotofacil`, `us/powerball` | Rule-valid tickets in every row | Parametrized test |
| PII | Run `python3 scripts/check_no_pii.py` | Exit 0 | Script |

Verify: Run the comparison and a wheel with a cap of 10 on each reference game. The Pure Random row is pinned, the wheel stays within the cap, and the printed cost matches the game's ticket price.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/epic-exploratory-global-lottery-observatory.md, section Requirements
- design — DESIGN.md, section Components (Spaghetti Comparison Matrix)
- design — EXPERIENCE.md, section Component Patterns
- architecture — _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md (AD-4)

## Notes

- Source: The pilot has the pinned baseline row and per-lens rows in `engine/modules/observatory.py`. The multi-lens wheel, the cap and cost check, row detail and paging are new.
- Assumption: The fun budget is a ticket count, as in the pilot flags `--budget-used` and `--budget-cap`. Cost is count times the ticket price from `GameDefinition`. Confirm at pickup.
- Assumption: The wheel allocation reuses the budget wheel engine in `engine/wheels/budget_wheel.py`. Check its fit at pickup.
- Assumption: Row detail is a flag such as `--expand <row>`, since the CLI has no click action.
