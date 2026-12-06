---
id: 8
type: story
title: "Wave 2: Devil's Advocate Monte Carlo Falsifier & Pattern-in-Randomness Visualizer"
parent: epic-exploratory-global-lottery-observatory
covers: [R3]
okrs: []
invariants: []
context:
  - engine/modules/observatory.py
  - engine/modules/hardware_entropy.py
  - engine/modules/global_fringe_benchmark.py
  - engine/services/backtest.py
  - engine/cli/commands/observatory.py
  - tests/test_popperian_governance.py
  - docs/adr/0005-fringe-crazy-theories-and-popperian-falsification.md
  - DESIGN.md
  - EXPERIENCE.md
after: [3]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: source is the observatory SPEC, capability CAP-6 (stories.yaml entry 8; ADR-0005). Requirement IDs cite epic R3. -->

# Wave 2: Devil's Advocate Monte Carlo Falsifier & Pattern-in-Randomness Visualizer

## Description

Players need to test a favorite lens against pure chance, and to see that random draws also form clusters and streaks. This story adds an offline Monte Carlo falsifier with corrected p-values and a visualizer of patterns in hardware randomness.

## Requirements

- **R3-a — Trials:** WHEN the user starts the Devil's Advocate, the command shall run Monte Carlo trials of the strategy and of Pure Random.
- **R3-b — Null hypothesis:** The report shall state the null hypothesis `H0`: the strategy does no better than Pure Random.
- **R3-c — Correction:** WHEN the report shows several tests, it shall show Bonferroni-corrected p-values.
- **R3-d — Threshold:** WHEN a corrected p-value is below 0.01, the report shall mark `H0` as rejected.
- **R3-e — Verdict voice:** WHEN `H0` is not rejected, the report shall use a warm verdict and no word of failure.
- **R3-f — Sample size:** The report shall show the number of trials and the number of draws.
- **R3-g — Reproducible:** WHEN the user passes the same seed, the command shall print the same report.
- **R3-h — Offline:** The command shall run with no network access.
- **R3-i — Visualizer:** WHEN the user opens the visualizer, it shall show cluster and streak distributions from OS hardware randomness.
- **R3-j — Isolation:** WHEN a speculative lens passes the test, the command shall not add it to the production auto-ensembles.
- **R3-k — Shortcut:** WHEN the user presses `d` in the TUI, the TUI shall open the Devil's Advocate.

## Invariants & Boundaries

- Must not change: scorer weights of the tested lens (ADR-0005).
- Must not claim a higher chance to win. A rejected `H0` states a result on past draws and no future edge.
- Must not stake real money. No wagering feature exists here.
- Must not assume a game. Test `br/mega-sena`, `br/lotofacil` and `us/powerball`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R3-a, R3-f | the Pure Random lens against itself, 500 trials | report with trial and draw counts | Automated test |
| R3-b, R3-c, R3-d | five lenses | `H0` text; corrected p-values; rejection flag at 0.01 | Unit test with known inputs |
| R3-e | a lens that ties chance | warm wording, no "failed" | Text test |
| R3-g | same seed twice | identical output | Automated test |
| R3-h | network blocked | command runs | Automated test |
| R3-i | `br/lotofacil` | cluster and streak distributions printed | CLI test |
| R3-j | a passing speculative lens | not in the auto-ensemble list | `tests/test_popperian_governance.py` |

Verify: Run the falsifier for a lens on each reference game with a fixed seed. Run it twice. The reports match and carry corrected p-values and the sample size.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/epic-exploratory-global-lottery-observatory.md, section Requirements
- adr — docs/adr/0005-fringe-crazy-theories-and-popperian-falsification.md
- design — DESIGN.md; EXPERIENCE.md, voice of the Popperian Arena

## Notes

- Decision: The plan has a human checkpoint (`plan_checkpoint = true`). The loop stops after the plan.
- Assumption: The existing Popperian code (`engine/modules/global_fringe_benchmark.py` and the governance script) may hold part of the test. The builder reuses it and does not write a second falsifier.
- Assumption: Hypergeometric hit counts and the Bonferroni family size follow story 13.4 (`engine/services/backtest.py`). If story 13.4 is not merged, the builder implements the formula locally and notes the overlap. No `after` link is set, to keep the epics independent.
