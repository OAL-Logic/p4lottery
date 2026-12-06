---
title: 'Gate Muon Strikes & Live Solar Kp Behind an Explicit Opt-In'
type: bugfix
ticket: '3'
created: '2026-12-06'
status: done
baseline_revision: 'b2d9c455ca73e1641800c12b569f7e694e8e9029'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context: ["engine/strategies/__init__.py", "engine/strategies/fun/kabbalistic.py", "engine/modules/cosmic.py", "tests/test_cosmic.py", "tests/test_kabbalistic.py"]
warnings: [oversized]
deferred: []
---

<intent-contract>

## Intent

**Traces:** R2, R3 (story R2-a, R2-b, R2-c, R2-d, R3-a, R3-b, R3-c, R3-d, R3-e, R3-f)

**Problem:** `BaseStrategy.suggest` always runs the muon-strike mutation and always fetches the live Solar Kp (unless a seed pins Kp to 3.0). Deterministic strategies and backtests get mutated tickets and a blocking network call. `KabbalisticStrategy.suggest` injects its own intent seed, so it always pins Kp to 3.0 and `--chaos` never reads the live Kp for it. Muon tests mock `simulate_muon_strike_detailed`.

**Approach:** Run the muon strike and the live Kp read only when `chaos=True`. Record the Kp used in `metadata["solar_kp"]`. Rewrite the muon-path tests to call the real `simulate_muon_strike_detailed`.

## Boundaries & Constraints

**Always:**
- `chaos` keeps its meaning for `env_jitter` (`EnvironmentalService().get_jitter()` boost and `metadata["env_jitter"]`).
- A mutated ticket stays inside the game pool, keeps its pick count, keeps mandatory `key` numbers, and has no duplicates.
- No game assumption: tests cover `br/mega-sena` (6/60), `br/lotofacil` (15/25) and `us/powerball` (5/69 plus bonus).
- With `chaos=True` the live Kp is read even when a seed is set (the seed fixes random draws only).
- Muon metadata keys (`muon_strike`, `cosmic_ray_detected`, `original_ticket`, `_last_muon_strike`) keep their current shape and are set only when an accepted ticket was struck.

**Never:**
- Do not add a new flag or a new `suggest` argument for this. Use `chaos`.
- Do not change `simulate_muon_strike_detailed` / `simulate_muon_strike` behavior or signatures in `engine/modules/cosmic.py`.
- Do not add an API field for `chaos` or change API contract (story 11.4). Do not touch PII metadata (11.1), the gateway (11.2), `data/` hygiene (11.5), or `QuantumSidecar` (11.6).
- Do not fix the 3.0 pin by reading Kp for every seeded call: seeded `chaos=False` must make no fetch.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R3-a, R2-a | Default off | 200 calls, `chaos=False`, `get_solar_kp` patched to raise | no strike metadata, no Kp fetch | No error expected |
| R3-b, R2-b, R2-c | Chaos on, no seed | `chaos=True`, `get_solar_kp` counted, returns 7.5 | fetched once per call; `metadata["solar_kp"] == 7.5`; strikes possible | Fetch failure falls back to 3.0 inside `get_solar_kp` |
| R3-c | Determinism | same seed, history, strategy, `chaos=False`, 3 games | identical tickets | No error expected |
| R3-d | Forced strike | `chaos=True`, real `simulate_muon_strike_detailed`, rate forced to 1.0 via very high Kp | `muon_strike` key present; ticket valid | No error expected |
| R3-f | No strike | `chaos=True` with Kp low and rng never striking, or `chaos=False` | no muon key in `metadata` | No error expected |
| R2-d | Kabbalistic | `KabbalisticStrategy.suggest(chaos=True)` (intent seed injected) | Kp passed to the muon call is the live value, not 3.0 | No error expected |

</intent-contract>

## Code Map

- `engine/strategies/__init__.py` -- `BaseStrategy.suggest`: lines ~440-445 (`get_solar_kp` import and `solar_kp = 3.0 if seed is not None else get_solar_kp()`), ~489-496 (muon call in the attempt loop), ~597 (`SuggestionResult.metadata`), ~605-609 (muon metadata). `chaos` is already a parameter (line ~282, jitter block ~311). The CLI `--chaos` help text in `engine/cli/main.py:299` and `engine/cli/commands/suggest.py:114` must name muon strikes and live Kp.
- `engine/strategies/fun/kabbalistic.py` -- `suggest` (line ~429) injects `kwargs['seed']` then calls `super().suggest`. The base fix covers it; no change expected unless `chaos` is lost on the way.
- `engine/modules/cosmic.py` -- `get_solar_kp()` (patch point `engine.modules.cosmic.get_solar_kp`, imported inside `suggest` at call time) and `simulate_muon_strike_detailed` (strike if `random() <= 0.005 + max(0, kp-5)*0.002`, so Kp of 1000 gives rate above 1.0). Read-only.
- `tests/test_cosmic.py` -- tests at ~175-260 patch `simulate_muon_strike_detailed` and call `suggest(..., seed=...)` without `chaos`. Rewrite them with `chaos=True` and the real function. `test_api_suggest_propagates_muon_strike_metadata` (~275): the API request model has no `chaos` field and story 11.4 owns that. Do NOT add one. Change this test to assert the API response (`POST /games/br/mega-sena/suggest`) holds no muon keys by default (R3-a on the outer surface), with the Kp fetch patched to raise.
- Every `chaos=True` test must patch `engine.modules.environment.EnvironmentalService` (the jitter block at ~311 builds its own instance and `get_jitter()` makes 3 HTTP calls and writes `CACHE_FILE`). Its `get_jitter` must return a real dict, e.g. `{"kp": 3.0, "f107": 120.0, "seismic_mag": 0.0, "j_solar": 0.0, "j_seismic": 0.0, "total_boost": 0.0}`; a bare MagicMock breaks the temperature arithmetic. Count the R2-b fetch on `engine.modules.cosmic.get_solar_kp`, not on `get_jitter`.
- `tests/test_kabbalistic.py` -- add the R2-d test here. Build `KabbalisticStrategy(full_name="TEST USER", birth_date="1985-05-15")`.

## Tasks & Acceptance

**Execution:**
- [x] `engine/strategies/__init__.py` -- read the live Kp and call `simulate_muon_strike_detailed` only when `chaos` is true; skip both otherwise; record `metadata["solar_kp"]` when chaos -- gates R2 and R3
- [x] `engine/cli/main.py`, `engine/cli/commands/suggest.py` -- extend the `--chaos` help text to name muon strikes and live Solar Kp -- story Notes
- [x] `tests/test_cosmic.py` -- replace mocked muon tests with real-function tests (forced via a high patched Kp) and add the I/O matrix cases across 3 archetypes -- R3-e
- [x] `tests/test_kabbalistic.py` -- add test that `chaos=True` reads live Kp and does not pin 3.0 -- R2-d

**Acceptance Criteria:**
- R3-a: WHEN `suggest` runs with `chaos=False`, it shall return tickets with no muon-strike mutation.
- R3-b: WHEN `suggest` runs with `chaos=True`, it shall apply the muon-strike simulation.
- R2-a: WHEN `suggest` runs with `chaos=False`, it shall make no request for the live Solar Kp.
- R2-b: WHEN `suggest` runs with `chaos=True` and no seed, it shall read the live Solar Kp once.
- R2-c: WHEN `suggest` runs with `chaos=True`, it shall record the Solar Kp in `metadata["solar_kp"]`.
- R3-c: WHEN two calls use the same seed, history and strategy with `chaos=False`, `suggest` shall return identical tickets.
- R3-d / R3-f: WHEN a muon strike is accepted, `metadata` shall hold the muon keys; otherwise it shall hold none.
- R2-d: WHEN `KabbalisticStrategy.suggest` runs with `chaos=True`, it shall not pin the Kp to `3.0`.
- R3-e: The muon-path tests shall call the real `simulate_muon_strike_detailed`.

## Implementation Notes

## Plan Change Log

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 5 findings — high 0, medium 0, low 5, false 0, maybe-false 0
- findings:
  - `[low]` `[patch]` `docs/architecture/technical-spec.md` section 10 does not state the chaos opt-in — fixed: one sentence added naming `chaos=True` / `--chaos`. ADR 0001 is a historical evaluation record and stays as is.
  - `[low]` `[reject]` Second Kp fetch (`get_solar_kp` after the jitter block) — the plan's design; `get_jitter()` caches for 1 h in `CACHE_FILE`, so the second read is normally a cache hit. Fix would add a shared-Kp parameter.
  - `[low]` `[reject]` Two tests wrap the real `simulate_muon_strike_detailed` with a rng stub — the wrapper calls the real function, so R3-e holds; the stub only forces the no-strike case.
  - `[low]` `[reject]` No unseeded `chaos=True` strike test — the strike path does not depend on the seed; the forced-strike tests cover it and the unseeded test covers R2-b.
  - `[low]` `[reject]` Awkward `__import__` in `tests/test_kabbalistic.py` — readability only, no defect.

## Design Notes

Gate in one place: `solar_kp = get_solar_kp() if chaos else None`, and `if chaos:` around the muon call (else `strike_details = None`). Keep the local import. Existing seeded-output expectations may shift because `chaos=False` no longer consumes muon rng draws; update such tests, do not preserve the old draws.

## Verification

**Commands:**
- `python3 -m pytest tests/test_cosmic.py tests/test_kabbalistic.py -q` -- expected: all pass
- `python3 -m pytest tests -q -x -k "suggest or strateg or backtest or api"` -- expected: no new failure from the gating
- `python3 scripts/check_no_pii.py` -- expected: no hit
- `./p4lottery suggest` twice with `--seed 42`, no `--chaos` (game flags per `--help`) -- expected: identical ticket lines (ignore timestamps). Afterwards run `git status` and restore any tracked file the runs changed.

## Auto Run Result

Status: built

- Summary: the muon strike and the live Solar Kp read now run only when `chaos=True`. `metadata["solar_kp"]` records the Kp used. The seed no longer pins Kp to 3.0, so Kabbalistic `chaos=True` reads the live value. Muon-path tests call the real `simulate_muon_strike_detailed`.
- Files changed:
  - `engine/strategies/__init__.py` — gate Kp read and muon call on `chaos`; record `solar_kp`.
  - `engine/cli/main.py`, `engine/cli/commands/suggest.py` — `--chaos` help names live Kp and muon strikes.
  - `tests/test_cosmic.py` — real-function muon tests across Mega-Sena, Lotofácil, Powerball; API default-off check.
  - `tests/test_kabbalistic.py` — R2-d tests.
  - `docs/architecture/technical-spec.md` — section 10 states the opt-in.
- Review: patches applied 1 (low); deferred 0; rejected 4 (see Review Triage Log).
- Follow-up review recommended: false.
- Verification: `pytest tests/test_cosmic.py tests/test_kabbalistic.py` — 41 passed. `scripts/check_no_pii.py` — passed. Broad run (`-k "suggest or strateg or backtest or api"`) — 253 passed; 4 failures are missing torch and 7 collection errors include missing `websockets`, all unrelated to this change.
- Residual risks: the story's CLI check (`./p4lottery suggest --seed 42`) cannot run as written because `suggest` has no `--seed` option; determinism is proven by unit tests instead. Seeded `chaos=False` outputs differ from earlier versions because muon rng draws are no longer consumed. Seeded `chaos=True` runs are not repeatable because the live Kp varies; `metadata["solar_kp"]` records it.
