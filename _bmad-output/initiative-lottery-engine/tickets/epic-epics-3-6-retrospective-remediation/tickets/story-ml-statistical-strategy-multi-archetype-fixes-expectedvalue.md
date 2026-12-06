---
id: 3
type: story
title: "ML & Statistical Strategy Multi-Archetype Fixes (`ExpectedValue`, `LSTM-CRF`, `RegressorHub`)"
parent: epic-epics-3-6-retrospective-remediation
covers: [R5, R6, R8]
okrs: []
invariants: []
context: ["engine/strategies/statistical/expected_value.py", "engine/modules/feature_engineering.py", "engine/strategies/ml/regressor_hub.py", "engine/strategies/deep/lstm_crf.py", "tests/test_strategy_expected_value.py", "tests/test_strategy_ml_regressor.py", "tests/test_strategy_lstm_crf.py"]
after: []
refined: true
hitl: false
risk: low
---

<!-- Refined Story: source is the Epic 5 remediation spec, capabilities CAP-1 and CAP-2 (companion `remediation-map.md`). Requirement IDs cite epic R5, R6 and R8. -->

# ML & Statistical Strategy Multi-Archetype Fixes (`ExpectedValue`, `LSTM-CRF`, `RegressorHub`)

## Description

`ExpectedValueStrategy` accepts `value_dist` but never uses it, so every setting gives the same score. The feature builder and the ML strategies take their pool size from the observed draws, and the inference window skips the newest draw. This story fixes both and proves the fixes on four game archetypes.

## Requirements

- **R5-a — Distribution used:** WHEN `value_dist` changes, `ExpectedValueStrategy.score()` shall return different scores.
- **R5-b — All distributions:** The strategy shall apply each of `even_odd_ratio`, `high_low_ratio`, `sum_range`, `span_range` and `sequence_pattern`.
- **R5-c — Empty history:** IF `df` has no rows, THEN `score()` shall return a valid score map and raise no error.
- **R8-a — Pool from rules:** WHEN the feature builder creates columns, it shall derive them from `rules.number_range`.
- **R8-b — Absent numbers:** WHEN a number never appeared in the history, the feature builder shall still create its column.
- **R8-c — Zero-indexed pool:** WHEN the pool starts at 0, the feature builder shall include the number 0 and the last number.
- **R6-a — Window:** WHEN `RegressorHub.score()` and `LSTM-CRF.score()` run inference, they shall use `df.tail(window_size)`, which includes the newest draw.
- **R6-b — Cache path:** WHEN a model writes its cache, it shall write under `engine._paths.DATA_DIR`.
- **R6-c — Test isolation:** WHEN a test trains a model, it shall use a temporary data directory.
- **R6-d — Checkpoint load:** WHEN a strategy loads a torch checkpoint, it shall pass `weights_only=True` or document the format in the code.

## Invariants & Boundaries

- Must not change: the strategy names and the `suggest()` signature.
- Must not hardcode a pool size, a pick count or one-based indexing.
- Must not leave files in `data/model_cache/` after a test run.
- Out of scope: new models and new features.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R5-a, R5-b | five `value_dist` settings on one history | five different score maps | Perturbation test |
| R5-c | empty `df` | score map, no exception | Negative test |
| R8-a, R8-b, R8-c | `br/lotomania` (00 to 99), `br/mega-sena` (6/60), `br/lotofacil` (15/25), `us/powerball` (5/69 plus bonus) with a sparse history | columns match `rules.number_range` for each | Automated test |
| R6-a | history where only the newest draw differs | score changes | Perturbation test |
| R6-b, R6-c | run the ML tests | `git status` and `data/model_cache/` unchanged | Command check |

Verify: Run `pytest tests/test_strategy_expected_value.py tests/test_strategy_lstm_crf.py tests/test_strategy_ml_regressor.py`. All pass, and `data/model_cache/` has no new file.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/epic-epics-3-6-retrospective-remediation.md, section Requirements
- evidence — _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/spec-epic-5-remediation/remediation-map.md, rows CAP-1 and CAP-2
- evidence — _bmad-output/initiative-lottery-engine/tickets/epic-prophet-synthesis/epic-prophet-synthesis-retrospective.md

## Notes

- Assumption: The shared sliding-window helper that the retrospective proposes is optional. The builder adds it only if both strategies need the same slicing.
- Assumption: The test for each archetype checks one number of the pool boundary. The full 3-archetype bar of `AGENTS.md` (Mega-Sena, Lotofácil, Powerball) is met, and Lotomania covers the zero-indexed case.
- Assumption: Story 11.5 moves `data/` generated files out of `main`. The cache path in R6-b stays valid either way, because it uses `DATA_DIR`.
