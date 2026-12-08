---
id: 1
type: story
title: "Calibration and game lookup run from the services module"
parent: epic-engine-services-interface
covers: [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11]
invariants: [INV-1, INV-2, INV-3]
context:
  - engine/api/main.py
  - engine/cli/utils.py
  - engine/cli/commands/calibrate.py
  - engine/cli/commands/backtest.py
  - engine/services/backtest.py
  - desktop/src/telemetry/manager.py
  - tests/test_cli_commands_smoke.py
  - tests/test_api_backtest.py
  - docs/adr/0007-backtest-services-layer.md
  - docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
after: []
refined: true
hitl: false
risk: high
---

# Calibration and game lookup run from the services module

## Description

Game lookup becomes framework-free and raises a typed error, and the calibrate command and endpoint both call one calibration service. The backtest service stops importing the CLI.

## Requirements

**Game lookup**

- **R1 — Game lookup:** The services module shall provide a game lookup that returns the adapter for a game id or alias.
- **R8 — Unknown game:** IF a game id is unknown or has no data, THEN the lookup shall raise a typed error naming the id and the available ids.
- **R9 — CLI mapping:** IF the lookup raises that error, THEN any CLI command shall print the existing not-available message and exit with code 1.
- **R9 — API mapping:** IF the backtest endpoint receives an unknown game, THEN the FastAPI app shall answer HTTP 404 with the detail "Unknown or unavailable game: <id>".
- **R1 — Import guard:** WHEN the import-guard test runs, it shall fail if a module under `engine/services` imports `engine.cli`, Typer, Rich or FastAPI.

**Calibration service**

- **R1 — Calibration function:** The services module shall provide a calibration function taking the game, draw count, strategies, window, minimum training and metric.
- **R8 — Default group:** WHEN the selection is `default`, the function shall test weighted, markov, bayesian, monte_carlo, spectral and cycle.
- **R8 — Expanded groups:** WHEN the selection names `all` or a preset, the function shall expand it to its member strategies.
- **R8 — Each once:** The function shall test each selected strategy once, in first-seen order.
- **R8 — Skipped strategy:** WHEN a named strategy is not available, the function shall record it as skipped in the result.
- **R8 — No valid strategy:** IF no named strategy is available, THEN the function shall raise a typed error.
- **R8 — Too little history:** IF no target draw has the minimum number of earlier draws, THEN the function shall raise a typed error stating the draws needed and available.
- **R8 — No results:** IF no strategy produces a result, THEN the function shall raise a typed error.
- **R6 — Blind testing:** WHEN the function tests a target draw, it shall give each strategy only the earlier draws, capped at the training window.
- **R6 — Strategy failure:** IF a strategy raises an error on a target draw, THEN the function shall leave that draw out of that strategy's figures.
- **R6 — Ranking:** The function shall order rows by the chosen metric, highest first.
- **R6 — Default metric:** IF the metric is not lift, hits, profit, roi or precision, THEN the function shall rank by lift.
- **R10 — Row figures:** Each strategy row shall hold mean hits, standard deviation, hit rate, lift, lift percent, best hit, profit, ROI, precision and draw count.
- **R10 — Result record:** The function shall return a dataclass holding the game name, target-draw count, random baseline, pick count, pool size, currency, skipped strategies and rows.
- **R11 — Silent:** The calibration function shall write nothing to the terminal.
- **R11 — Progress:** WHEN the caller passes a progress callback, the function shall call it before each strategy runs on each target draw.

**CLI command**

- **R4 — Rendering:** WHEN a user runs `calibrate`, the CLI shall print the table, the baseline line and the summary panel from the service result.
- **R4 — Same output:** The CLI output for the same arguments and history shall match the output recorded before this story.
- **R4 — Skipped notice:** WHEN the result lists skipped strategies, the CLI shall print one "skip <name> (not available)" line for each.
- **R4 — Status line:** WHILE the service runs, the CLI shall show the draw position and strategy name in its status line.
- **R4 — Export:** WHEN `--export-md` is given, the CLI shall append the same report as before to that file.
- **R9 — Typed errors:** IF the service raises a typed error, THEN the CLI shall print the existing red message for it and exit with code 1.
- **R5 — Thin command:** The `calibrate` command shall hold only argument parsing, the service call, rendering, the cache save and the report export.

**API endpoint**

- **R2 — Background run:** WHEN `POST /games/{name}/calibrate` receives a request, the FastAPI app shall run the calibration service in a background task.
- **R2 — Start message:** The endpoint shall answer "Calibration started for <game>" without waiting for the run to finish.
- **R3 — No CLI import:** The FastAPI app shall import neither the game lookup nor the `calibrate` command from `engine/cli`.

**Equivalence tests**

- **R6 — Equivalence:** IF a calibration row differs from the row recorded before this story for the same game and inputs, THEN the equivalence test shall fail.
- **R7 — Archetypes:** The equivalence test shall run on Mega-Sena 6/60, Lotofácil 15/25 and Powerball 5/69+1/26 history snapshots.
- **R6 — Offline:** The equivalence test shall read frozen history and make no network request.
- **R6 — Files untouched:** The equivalence test shall leave every file under `data/` unchanged.

## Invariants & Boundaries

- Binding invariants: `INV-1` (framework-free), `INV-2` (game-agnostic), `INV-3` (behavior kept).
- Must not change: the calibration cache save and load and their readers (`forecast`, `rank-numbers`, `select-strategies`). Notes explain why.
- Must not change: `calibrate` flags, defaults and help text, and the API request and response shapes.
- Must not change: the desktop telemetry backtest worker still runs for a valid game.
- Out of this story: the `tune` and `expert-suggest` commands (stories 2 and 3) and the other modules that import CLI helpers (parked in the epic).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R1 guard | Every module under `engine/services` | No import of `engine.cli`, Typer, Rich or FastAPI | Import-guard test (static imports) |
| R8 unknown game | Lookup of `xx/nope` | Typed error naming `xx/nope` and the available ids | Unit test |
| R9 CLI | `calibrate xx/nope` | Existing not-available message, exit code 1 | CLI runner test |
| R9 API | `POST /games/xx/nope/backtest` | HTTP 404, detail "Unknown or unavailable game: xx/nope" (HTTP 500 today) | API test |
| R6/R7 equivalence | Frozen history per archetype; strategies weighted, markov, bayesian, spectral; 5 draws; window 30 | Rows equal the recorded rows on every figure | Equivalence test |
| R6 random strategy | `monte_carlo` on the same history | Row present; draw count at most 5; hits between 0 and pick count | Structure test |
| R8 skipped | Selection `weighted,nonsense` | Row for `weighted`; `nonsense` listed as skipped | Unit test |
| R8 none valid | Selection `nonsense` | Typed error | Unit test |
| R8 history | Minimum training at or above the history length | Typed error with draws needed and available | Unit test |
| R6 failure | A stub strategy that always raises | No row for the stub; other rows unchanged | Unit test |
| R10/R11 | Service call with output captured | Dataclass result; nothing written to the terminal | Unit test |
| R11 progress | Callback passed with 2 strategies, 3 target draws | Called 6 times, in draw order, with position and name | Unit test |
| R4 output | `calibrate` on the frozen Lotofácil history, `--draws 5 --strategies weighted,markov --limit 30`, no color, width 200 | Text equals the recording | CLI runner test |
| R4 export | Same run with `--export-md` to a temp file | Appended report equals the recording except the date | CLI runner test |
| R2/R3 API | `POST /games/br/lotofacil/calibrate` with the service patched | HTTP 200, "Calibration started for br/lotofacil", service called once | API test |
| R6 files | Full test run | `git status --short data/` prints nothing | Manual check after the run |

Verify: Run the new equivalence, import-guard and API tests and the existing `tests/test_api_backtest.py` and calibrate smoke tests. All pass, and `git status --short data/` prints nothing.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-engine-services-interface/epic-engine-services-interface.md, sections Requirements and Done when
- adr — docs/adr/0007-backtest-services-layer.md
- adr — docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md

## Notes

- Decision: 2026-12-08 the user kept the skip of an unavailable strategy, and epic R8 was amended to match. The clauses "Skipped strategy" and "No valid strategy" stand.
- Decision: 2026-12-08 the user kept the calibration cache out of this story: save and load stay in the CLI module unchanged. That module never imports `json`, and a swallowed error means no cache file is written today, so `load_calibration_weights` always returns None. The bug ticket `bug-calibration-results-are-never-saved` owns the fix.
- Decision: 2026-12-08 the user confirmed that a backtest on an unknown game answers HTTP 404 after this story. It answers HTTP 500 with the detail "1" today. This is a recorded behavior change under `INV-3`.
- Assumption: Equivalence compares weighted, markov, bayesian and spectral exactly, because they gave equal results on two runs for two games. `monte_carlo` gave different results, so only its structure is checked, and no seed is added. `cycle` raised `ValueError` on a 60-draw probe for both games, so the default group leaves it out of the table today.
- Assumption: "Frozen history" means a saved snapshot of recent draws per archetype. The builder records the pre-change rows and CLI text from that snapshot before moving any code.
- Assumption: The import guard reads import statements; it does not follow transitive imports.
- Check beyond criteria: After the full test run, `git status --short data/` shows nothing. A live `adapter.fetch()` pulled new draws and rewrote tracked files under `data/inspections/` on 2026-12-08.
