---
type: bug
title: "Calibration results are never saved, so forecast and strategy selection ignore them"
context:
  - engine/cli/commands/calibrate.py
  - engine/modules/strategy_roster.py
  - engine/cli/commands/forecast.py
  - engine/cli/commands/rank_numbers.py
  - engine/cli/commands/select_strategies.py
after: []
refined: false
hitl: false
risk: medium
severity: P2
---

<!-- Refined bug shape in pragmatic ASD-STE100. Leave a done or dropped ticket as written. -->

# Calibration results are never saved, so forecast and strategy selection ignore them

## Description

The `calibrate` command computes a lift score for each strategy and should save it to `data/calibration_cache.json`. No run writes that file, so the readers never find calibration data. The required behavior is that a finished calibration run leaves its lift scores in the cache, as the header of `strategy_roster.py` describes.

## Reproduction

Environment: branch `main` at `177b5c6`, 2026-12-08. The check redirects the cache to a temp folder, so it changes no repository file.

1. Confirm that `data/calibration_cache.json` does not exist.
2. In Python, import `engine.cli.commands.calibrate` as `c`. Point `c._DATA_DIR` and `c._CAL_CACHE` at an empty temp folder.
3. Call `c._save_cache("br/lotofacil", [{"name": "weighted", "lift": 1.1}])`.
4. Check whether the cache file exists.
5. Call `c.load_calibration_weights("br/lotofacil", ["weighted"])`.
6. Read `c.json`.

Actual: the cache file does not exist after step 3. Step 5 returns `None`. Step 6 raises `AttributeError: module 'engine.cli.commands.calibrate' has no attribute 'json'`.

Expected: the cache file holds `{"br/lotofacil": {"date": ..., "strategies": {"weighted": 1.1}}}`, and step 5 returns `{"weighted": 1.1}`.

## Cause Hypothesis

`engine/cli/commands/calibrate.py` calls `json.dumps` in the cache save and `json.loads` in the cache load, but the module never imports `json`. Both functions wrap their body in a broad `except Exception`, so the resulting `NameError` is swallowed and no message appears. Three readers use the cache: `forecast --use-calibration`, `rank-numbers` and the `select-strategies` roster. The roster header names the cache as its primary signal and falls back to the pruning audit when the cache is absent, so that fallback runs every time today. The `POST /games/{name}/calibrate` endpoint runs the command in the background, and a cache write is its only lasting result, so the endpoint leaves no result either.

## Acceptance Criteria

- **BUG-01 — Cache written:** WHEN a `calibrate` run finishes, the system shall save each strategy's lift for that game to `data/calibration_cache.json`.
- **BUG-02 — Cache read:** WHEN the cache holds lifts for a game, `load_calibration_weights` shall return a weight for each requested strategy.
- **BUG-03 — Regression tests:** WHEN the test suite runs, new regression tests shall fail without the fix and pass across affected cases.
- **BUG-04 — No-change proof:** IF the reproduction passes on current code, THEN the implementer shall record proof in `Notes` (superseding `BUG-01` to `BUG-03`).

## References

- parent — none (standalone bug)
- code — engine/modules/strategy_roster.py, header comment on the calibration cache
- story — _bmad-output/initiative-lottery-engine/tickets/epic-engine-services-interface/tickets/story-calibration-and-game-lookup-run-from-the-services-module.md (keeps the cache code unchanged and moves the rest)

## Notes

- Decision: 2026-12-08 the user kept this defect out of story 16.1 and asked for this ticket.
- Waits on 16.1 because: both change `calibrate.py`, and 16.1 keeps the cache code unchanged. A standalone backlog ticket cannot name an epic story in `after`, so start this one after 16.1 is done.
- Assumption: Severity P2 and risk medium. Calibration output still prints, but three features run on a fallback with no notice.
- Assumption: The documented intent (the `strategy_roster.py` header) is that `calibrate` writes the cache. The fix turns on a path that has never run, so `select-strategies` and `forecast --use-calibration` will give different results afterwards.
- Open question: Should a failed cache write be reported to the user? Today the code swallows every error.
- Open question: Should the `POST /games/{name}/calibrate` endpoint also write the cache? It did not before story 16.1 either.
