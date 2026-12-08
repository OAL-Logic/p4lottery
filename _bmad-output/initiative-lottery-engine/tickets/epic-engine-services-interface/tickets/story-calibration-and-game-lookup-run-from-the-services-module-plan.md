---
title: 'Calibration and game lookup run from the services module'
type: refactor
ticket: '1'
created: '2026-12-08'
status: in-review
baseline_revision: 'd55d5b4cb4d11baadceac4b60057e673c01ddb73'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: []
review_loop_iteration: 0
context:
  - engine/api/main.py
  - engine/cli/utils.py
  - engine/cli/commands/calibrate.py
  - engine/cli/commands/backtest.py
  - engine/services/backtest.py
  - desktop/src/telemetry/manager.py
  - tests/test_cli_commands_smoke.py
  - tests/test_api_backtest.py
  - tests/conftest.py
  - docs/adr/0007-backtest-services-layer.md
  - docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, INV-1, INV-2, INV-3

**Problem:** `engine/api/main.py` imports the game lookup and the `calibrate` command body from `engine/cli`. The lookup imports Typer and Rich, prints, and raises `typer.Exit`. The backtest service imports the same lookup, so it breaks INV-1 today, and a backtest on an unknown game answers HTTP 500.

**Approach:** Add a framework-free game lookup and a calibration service under `engine/services/`. The CLI keeps a thin wrapper and renders the result. The API calls the services. The first task records the pre-change rows and CLI text, so every later task proves equal output.

## Boundaries & Constraints

**Always:** INV-1, INV-2, INV-3. Move the calibration code verbatim: same arithmetic expressions, same row order (first-success order, then stable sort), a fresh `get_strategy` per draw, and a broad `except Exception` on strategy validation and on each draw. Pass the raw `lottery` string to the prize table and the export. Keep `calibrate()` flags, defaults and help text, `engine.cli.utils.get_adapter` as a wrapper, and `ADAPTER_MAP` importable from `engine.cli.utils`.

**Never:** Touch `_save_cache`, `load_calibration_weights` or their readers, and do not add `import json` to `calibrate.py` (bug ticket `bug-calibration-results-are-never-saved`). Do not change `tune` or `expert-suggest` or their `engine.cli` imports in the API (stories 16.2 and 16.3). Do not touch epic 18 stories or the parked modules. Do not add an up-front 404 to the calibrate endpoint, or a seed to any strategy. No test shall use the network or write under `data/`.

**Decisions (2026-12-08, answered at planning):**
- `default` keeps today's behavior: it expands through the `default` preset (10 strategies). The unreachable six-strategy branch in `calibrate.py` is dropped. Story clause "R8 — Default group" and its `cycle` assumption are superseded by this decision.
- The frozen history is synthetic: seeded draws, generated once, labeled synthetic, using the real adapter rules and the real column set and dtypes. No `THIRD_PARTY_NOTICES.md` entry is added.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R1 (lookup) | Known id or alias | `br/lotofacil` | Adapter returned | — |
| R8 (unknown game), R9 | Unknown id | `xx/nope` | Typed error with `game_id` and `available` | CLI: existing message, exit 1. Backtest API: 404, detail "Unknown or unavailable game: xx/nope" |
| R1 (guard), INV-1 | Any module under `engine/services` | Parse with `ast.walk` | No `engine.cli`, Typer, Rich or FastAPI import, including function-level imports | Guard test fails |
| R6, R7 (equivalence) | Frozen history ×3 archetypes | weighted, markov, bayesian, spectral; draws 5; window 30 | Rows equal the recorded rows | Test fails on any figure |
| R6 (random strategy) | `monte_carlo` | Same history | Row present; n ≤ 5; hits within 0..pick count | — |
| R8 (default group, expanded groups) | `default`; `fast`; `all`; `weighted,weighted,markov` | `default` and `fast` give their preset lists; `all` gives every registered strategy; duplicates run once, in first-seen order | — |
| R8 (skipped) | `weighted,nonsense` | Frozen history | Row for `weighted`; `nonsense` in `skipped` | — |
| R8 (no valid strategy) | `nonsense` | Frozen history | Typed error carrying `skipped` | CLI: skip line, "No valid strategies.", exit 1 |
| R8 (too little history) | min training at or above history | Frozen history | Typed error with needed and available | CLI: "Not enough draws. Need ≥N, have M.", exit 1 |
| R8 (no results) | `--limit 20 --min-training 30` | Frozen history | Typed error carrying strategies and target count | CLI: header line, "No results produced.", exit 1 |
| R6 (strategy failure, blind testing) | Stub that raises; stub that records its input | Frozen history | No row for the raising stub; the recorder sees only earlier draws, at most `window` | — |
| R10, R11 (silent, progress) | Output captured; 2 strategies, 3 targets | Frozen history | Dataclass result, nothing written; callback called 6 times in draw order | — |
| R4 (output, export) | Lotofácil, weighted,markov, draws 5, limit 30 | Console width 200, no color, locale `en` | Text equals the recording; export equals the recording except the date | — |
| R2, R3 (API) | `POST /games/br/lotofacil/calibrate` | Service patched | 200, "Calibration started for br/lotofacil", service called once; no `engine.cli` lookup or `calibrate` import | — |

</frozen-after-approval>

## Code Map

- `engine/cli/commands/calibrate.py` -- all logic moves to the service; keeps `calibrate()`, `_save_cache`, `load_calibration_weights`, rendering, `_append_md`. The module attribute `console` keeps its name.
- `engine/cli/utils.py:217` -- `get_adapter` becomes a wrapper; `ADAPTER_MAP` (line 75) moves and is re-exported.
- `engine/services/backtest.py:19,219` -- swap `get_adapter` for the new lookup.
- `engine/api/main.py:19,43-52,91,187-209,294-308` -- lookup import, `_adapter_or_404`, list handler, backtest handler, calibrate handler. Lines 315 and 395 (`tune`, `expert_suggest`) stay.
- `tests/conftest.py` -- restores `data/` and `tuned/` after the session, so a clean `git status` proves nothing; tests must guard `data/` themselves.
- `tests/test_adapters_registry_consistency.py`, `test_cli_suggest_kelly.py`, `test_daemon.py`, `test_i18n.py` -- patch or import `get_adapter` and `ADAPTER_MAP`; must pass unchanged.
- `desktop/src/telemetry/manager.py` -- calls `run_backtest` in `try/except Exception`; no edit.

## Tasks & Acceptance

**Execution:**
- [x] `tests/fixtures/calibration/`, `tests/calibration_frozen.py`, `.scratch/record_calibration.py` -- on unchanged code, build synthetic histories and record goldens: rows per archetype (captured from `_save_cache`), the Lotofácil CLI text and export, and the four error paths -- the pre-change proof; no engine edit
- [x] `engine/services/games.py` -- `ADAPTER_MAP`, `UnknownGameError(LookupError)`, `get_game_adapter`; CLI wrapper, `_adapter_or_404`, list handler, `run_backtest` and the backtest 404 use it -- tracer bullet for the seam
- [x] `tests/test_services_import_guard.py`, `tests/test_services_games.py` -- guard and lookup tests, CLI exit 1, API 404
- [x] `engine/services/calibration.py` -- `run_calibration`, `CalibrationRow`, `CalibrationResult`, `CalibrationError` and three subclasses, moved prize helpers
- [x] `engine/cli/commands/calibrate.py` -- thin command; renders result and errors
- [x] `engine/api/main.py` -- calibrate endpoint runs a background job around the service
- [x] `tests/test_services_calibration.py`, `tests/test_calibration_equivalence.py`, `tests/test_api_calibrate.py` -- remaining matrix rows
- [x] `CHANGELOG.md` -- one line under Unreleased

**Acceptance Criteria:**
- R3: WHEN `engine/api/main.py` is searched, it shall hold no import of `get_adapter` or of `engine.cli.commands.calibrate`.
- R1 (guard): WHEN `engine/services` is searched, no module shall import `engine.cli`, Typer, Rich or FastAPI.
- R9: WHEN `POST /games/xx/nope/backtest` runs, the app shall answer 404 where it answered 500.
- INV-3: WHEN the recorded goldens are compared after the last task, every recorded figure and text shall match.
- R8: WHEN the selection is `default`, the service shall expand it through the `default` preset, and `calibrate.py` shall hold no six-strategy branch.

## Implementation Notes

- Task 1 done on `d55d5b4` with no engine edit. Goldens: `tests/fixtures/calibration/golden_pre_change.json`. Recorder: `.scratch/record_calibration.py` (git-ignored). Each row set was recorded twice and was equal. `data/` stat snapshot was equal before and after.
- Deviation from the matrix, evidence-based: at window 30 the strategies `markov`, `spectral` and `monte_carlo` raise (`requires >= 50 draws`) and `cycle` needs 100, so they leave no row. The story assumption that markov and spectral compare at window 30 is wrong. The tests cover window 30 as written (weighted, bayesian rows) and add window 50, where all four exact strategies and `monte_carlo` have rows. The frozen block is unchanged.
- The unknown-game golden hides the registry id list and count (`Available: <LIST>`), because they change when a game is added.
- Tasks 2 to 8 done. Order kept: lookup seam first, then calibration service, thin CLI, API job, remaining tests.
- `get_adapter` in `engine/cli/utils.py` is now a wrapper over `get_game_adapter`; `report_unknown_game` holds the message and exit 1 and `calibrate` reuses it. The backtest CLI command needs no catch: it looks the game up through the wrapper before it calls the service.
- The status line starts at the first progress call (`_run_with_status`), not before the service call. The service fetches history inside the call, and a spinner running over the adapter's own fetch messages could garble a terminal.
- The calibrate endpoint no longer wraps `add_task` in `try/except ValueError`; `add_task` cannot raise it, so that branch was dead code.
- `markov`, `spectral` and `monte_carlo` need 50 draws, so the tests run window 30 (as the matrix says) and window 50 (all four exact strategies have rows). Recorded in the Task 1 note above.
- Mutation check: a wrong lift formula failed 16 equivalence tests; swapping the skip lines and the header failed 1. Both were reverted and 24 pass.
- Pre-existing failure, not from this change: `tests/test_cli_suggest_kelly.py::test_suggest_kelly_smoke` fails on `d55d5b4` too (a `MagicMock` reaches a strategy). Seven test files fail at collection in this environment because `duckdb`, `xgboost`, `websockets`, `torch` or `astropy` is not installed.
- Full suite after the change: 1666 passed, 17 failed, 28 errors (14 min 41 s). 16 of the 17 failures fail the same way on `d55d5b4` (missing `pennylane`/`torch`, Portuguese output under this machine's locale config, live-data counts). The 17th, `test_prune_redundancy`, passes in isolation; its table depends on live draw data. The 28 errors are missing `duckdb`, `xgboost`, `websockets`, `torch`, `astropy` and Qt display errors. The suite rewrote `reports/br/studies/fringe-theories-swarm-telemetry.md`; restored with `git checkout -- <path>`. `git status --short data/` printed nothing.
- My own probe that ran `prune` outside pytest did a live fetch and changed `data/inspections/br_lotofacil/2026.json`; restored with `git checkout -- <path>`. Same class of slip as the earlier probe (see the story's check beyond criteria).

- Review pending (2026-12-08): the user chose "write the prompt and stop" instead of a subagent. The stand-alone quick-lens prompt is `story-calibration-and-game-lookup-run-from-the-services-module-plan-quick.md` beside this plan. Triage resumes when the findings come back.

## Plan Change Log

## Review Triage Log

## Design Notes

- **Signature:** `run_calibration(lottery, *, draws, strategies, window, min_training, metric, history=None, on_progress=None)`. `history=None` means the service calls `adapter.fetch()`; tests pass a frozen frame. `on_progress(position, total, strategy)` fires before each strategy on each target draw, so a draw skipped for short training fires nothing.
- **Errors:** every `CalibrationError` carries `skipped`; `NotEnoughHistoryError` carries needed and available; `NoResultsError` also carries the tested strategies and target count. The CLI prints skip lines, then the header when the error is `NoResultsError`, then the red line.
- **Rows:** `CalibrationRow` fields match the old dict keys, so `asdict(row)` feeds `_save_cache` and `_append_md` unchanged.
- **Terminal timing:** the skip lines and the "Testing N strategies…" line print after the run, not before it. Captured and piped output is identical in order. On a terminal they appear when the spinner ends. This is a named INV-3 deviation; veto it at approval.
- **Repeated code:** `_TYPICAL_LOWER` exists in `calibrate.py`, `tune.py` and `prize_ev.py`. Move the `calibrate.py` copy as is and keep repeating; story 16.2 owns `tune.py`.
- **API job:** it discards the result and logs one line. `_save_cache` is no longer reached from the endpoint; that is equal today because the cache is never written (see the bug ticket's second open question).
- **Test seams:** patch the adapter class `fetch` (valid before and after the move); patch `calibrate.console` and call `rich.reconfigure` for width 200 and no color; pin locale `en` with `set_locale`; point `_CAL_CACHE` and `_DATA_DIR` at `tmp_path`; block `socket.socket.connect`; stat-snapshot `data/`. A mini Typer app avoids the root callback, which can read the user's config locale.

## Verification

**Commands:**
- `python3 -m pytest tests/test_services_import_guard.py tests/test_services_games.py tests/test_services_calibration.py tests/test_calibration_equivalence.py tests/test_api_calibrate.py tests/test_api_backtest.py tests/test_adapters_registry_consistency.py -q` -- expected: all pass
- `python3 -m pytest tests/test_cli_commands_smoke.py -q -k calibrate` and `python3 -m pytest tests/test_cli_suggest_kelly.py tests/test_daemon.py tests/test_i18n.py -q` -- expected: pass unchanged
- `python3 scripts/check_no_pii.py` -- expected: pass
- `git status --short data/` -- expected: empty

**Manual checks (if no CLI):**
- `git diff --stat` shows no whole-file churn in the edited files (the repo mixes CRLF and LF; these files are LF).
