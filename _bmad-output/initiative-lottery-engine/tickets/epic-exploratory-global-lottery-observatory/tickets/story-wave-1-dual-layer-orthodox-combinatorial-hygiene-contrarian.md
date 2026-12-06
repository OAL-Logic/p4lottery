---
id: 4
type: story
title: "Wave 1: Dual-Layer Orthodox Combinatorial Hygiene & Contrarian Filtering"
parent: epic-exploratory-global-lottery-observatory
covers: [R2]
okrs: []
invariants: []
context:
  - DESIGN.md
  - EXPERIENCE.md
  - docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
  - _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md
after: []
refined: true
hitl: false
risk: low
---

# Wave 1: Dual-Layer Orthodox Combinatorial Hygiene & Contrarian Filtering

## Description

As a player guarding against structurally extreme or crowded slips, I want an adjustable hygiene guardrail (`Off / Balanced / Strict`) and an optional anti-crowding filter. Both report exact prune counts and reasons. The pilot already prunes by sum, parity, AC and run length; this story adds the optional filter, the ranked reasons and the recovery actions.

## Requirements

- **R2 — Hygiene levels:** WHEN the user sets Off, Balanced or Strict, the CLI shall prune sampled tickets by that level's sum, parity, AC and run bounds.
- **R2 — Bounds from rules:** The CLI shall derive every bound from `DrawRules` and never from fixed pool or pick values.
- **R2 — Weights untouched:** The CLI shall leave the scorer weight vector byte-for-byte unchanged by any hygiene level.
- **R2 — Prune report:** WHEN pruning finishes, the CLI shall print the exact count of pruned tickets.
- **R2 — Top reason:** WHEN pruning finishes, the CLI shall print the prune reason with the highest count.
- **R2 — Crowding filter:** WHERE the user enables the anti-crowding filter, the CLI shall prune tickets whose contrarian label is Low.
- **R2 — Filter independent:** The CLI shall apply the anti-crowding filter at every hygiene level, Off included.
- **R2 — Bonus balls:** WHEN a game has a bonus pool, the CLI shall exclude bonus balls from the sum, parity, AC and run checks.
- **R2 — All pruned:** IF every sampled ticket is pruned, THEN the CLI shall offer Relax to Balanced and Resample, and show the closest ticket.
- **R2 — Recovery action:** WHEN the user chooses Relax to Balanced or Resample, the CLI shall rerun with that choice and keep the lens blend.
- **R2 — No blank output:** The CLI shall never print an empty result.

## Invariants & Boundaries

- Binding invariants: none beyond the epic. ADR-0004 binds this story through the context list.
- Must not change: the existing `--hygiene` values and the `--plain` and `NO_COLOR` output.
- Out of scope: the full X-Ray card layout (story 14.6) and the epic 13 ticket-level anti-crowd post-scorer.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| Hygiene levels | Same seed, Off then Balanced then Strict, on 3 games | Prune count is non-decreasing from Off to Strict | Parametrized test |
| Bounds from rules | Games with 6/60, 15/25, 5/69+1/26 | Bounds differ by game and match `DrawRules` formulas | Unit test |
| Weights untouched | Hash the weight vector before and after each level | Hashes are equal | Unit test |
| Prune report | Strict run | Exact count and top reason are printed | CLI test |
| Crowding filter | Filter on, hygiene Off | No ticket with a Low label is kept | Unit test |
| Bonus balls | `us/powerball` | Bonus ball never changes a sum, parity, AC or run result | Unit test |
| All pruned | Force every candidate to fail | Message offers both actions, a closest ticket shows | Negative test |
| Recovery action | Choose Relax to Balanced | Rerun at Balanced with the same blend | CLI test |
| PII | Run `python3 scripts/check_no_pii.py` | Exit 0 | Script |

Verify: Run `./p4lottery observatory` at Strict with the filter on, for `br/mega-sena`, `br/lotofacil` and `us/powerball`. Each run shows the prune count and top reason. A forced all-pruned case shows both recovery actions.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/epic-exploratory-global-lottery-observatory.md, section Requirements
- design — DESIGN.md, section Components (Hygiene Slider)
- design — EXPERIENCE.md, section Component Patterns
- design — EXPERIENCE.md, section State Patterns (All Candidates Pruned)
- architecture — _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md (AD-4)

## Notes

- Source: The pilot code already covers the hygiene levels, bounds, weights check, counts and reasons, and a text hint for the all-pruned case. Only the filter, the ranked reasons and the recovery actions are new.
- Assumption: The filter uses the pilot contrarian score. Epic 13 story 13.3 may replace that score later, and no story here blocks on it.
- Assumption: In the CLI, the recovery actions are a prompt or a flag, such as `--on-all-pruned relax|resample`. Confirm at pickup.
