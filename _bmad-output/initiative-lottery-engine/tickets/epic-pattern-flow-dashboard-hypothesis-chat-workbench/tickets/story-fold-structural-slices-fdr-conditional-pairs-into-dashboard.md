---
id: 1
type: story
title: "Fold Structural Slices & FDR Conditional Pairs Into Dashboard"
parent: epic-pattern-flow-dashboard-hypothesis-chat-workbench
covers: [R1]
okrs: []
invariants: []
context: ["web/src/ui/views/Dashboard.tsx", "web/src/ui/views/dashboardData.ts", "web/src/engine/analyze.ts", "web/src/worker/executor.ts", "web/tests/dashboard.test.tsx", "web/tests/parity.test.ts", "DESIGN.md"]
after: []
refined: true
hitl: false
risk: low
---

<!-- Refined Story: source is the pattern-flow SPEC, capabilities CAP-1 and CAP-4 (companion `flow-tool-contract-and-runtime.md`, section 5, Phase 1). Requirement IDs cite epic R1. -->

# Fold Structural Slices & FDR Conditional Pairs Into Dashboard

## Description

The game Dashboard shows frequency views only. This story adds structural number classes and same-draw conditional pair tables to the existing Dashboard, with FDR-corrected q-values. It does not add a second dashboard.

## Requirements

- **R1-a — Slices:** WHEN the Dashboard loads a game, it shall show the structural slices primes, Fibonacci numbers and multiples of 3.
- **R1-b — Grid slices:** WHERE `DrawRules` defines a 2D grid, the Dashboard shall show the frame slice and the center slice.
- **R1-c — No grid:** WHERE `DrawRules` defines no 2D grid, the Dashboard shall omit the frame and center slices.
- **R1-d — Pair table:** The Dashboard shall show the conditional probability `P(j | i)` for pairs that appear in the same draw.
- **R1-e — FDR:** WHEN the Dashboard shows a pair, it shall show the raw p-value and the Benjamini–Hochberg q-value.
- **R1-f — Parity:** WHEN the golden-master fixtures run, the TypeScript output shall equal the Python output within the fixture tolerance.
- **R1-g — One dashboard:** The story shall add the views to the existing Dashboard route.
- **R1-h — Sample size:** WHEN the Dashboard shows a statistic, it shall show the sample size.
- **R1-i — Zero-indexed pool:** WHEN the pool starts at 0, the slices shall treat 0 as a valid number.

## Invariants & Boundaries

- Must not change: the existing Dashboard charts and their data.
- Must not claim a better chance to win. Slices describe history. Every text near a pair table states the same odds for every ticket.
- Must not use rainbow colors. Use the archival ramp of `DESIGN.md`.
- Must not assume a game. Class membership comes from the pool range in `DrawRules`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R1-a, R1-i | `br/mega-sena`, `br/lotofacil`, `br/lotomania` fixtures | slices computed; 0 counted as valid for `br/lotomania` | `vitest` |
| R1-b, R1-c | `br/lotofacil` (5 columns) and a game with no grid | frame and center shown; omitted | `vitest` |
| R1-d, R1-e | `us/powerball` fixture | table with p-values and q-values | `vitest` |
| R1-f | Python and TypeScript on the fixtures | same values within tolerance | Parity test |
| R1-g | route list after the build | no new dashboard route | Build check |

Verify: Run `cd web && npx vitest run tests/dashboard.test.tsx tests/parity.test.ts`. All pass. Open the Dashboard for three games in the built site and find the new sections.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/epic-pattern-flow-dashboard-hypothesis-chat-workbench.md, section Requirements
- spec — _bmad-output/initiative-lottery-engine/tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/spec-pattern-flow-dashboard-and-chat/flow-tool-contract-and-runtime.md, sections 4 and 5
- design — DESIGN.md, section on chart tokens

## Notes

- Assumption: The Python reference for the golden-master values comes from `engine/` (the same pattern as the `DrawRulesV1` parity). If no Python function exists for the pair statistic, the builder adds the reference in `engine/` with its own tests. Story 13.4 adds finite-population statistics in `engine/modules/frequency.py`. Check for overlap at pickup.
- Assumption: Story 15.2 reuses the pair and slice computations as Worker tools. No `after` link is set, because the Dashboard can ship without the contract. Build this story first when the order is free.
- Assumption: New label keys appear in five locale files. Epic 12 story 12.5 also changes those files. Merge conflicts are likely across lanes. Keep both sides.
