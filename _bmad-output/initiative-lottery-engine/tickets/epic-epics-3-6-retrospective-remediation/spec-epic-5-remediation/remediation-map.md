# Epic 5 Remediation Map (Companion)

Technical implementation map and finding traceability for `SPEC-epic-5-remediation`.

## Finding-to-Capability Matrix

| Capability | Retro Findings | Primary Files & Symbols | Required Changes |
|---|---|---|---|
| **CAP-1** | `F-01`, `Q3` | `engine/strategies/statistical/expected_value.py:38-122`, `tests/test_strategy_expected_value.py` | Wire `value_dist` (`even_odd_ratio`, `high_low_ratio`, `sum_range`, `span_range`, `sequence_pattern`) into number/marginal scoring; guard `len(df) == 0`; replace `assert 2 in scores` with perturbation tests across 4 archetypes. |
| **CAP-2** | `F-02`, `F-07` | `engine/modules/feature_engineering.py:22,71`, `engine/strategies/ml/regressor_hub.py:72,104-125`, `engine/strategies/deep/lstm_crf.py:113,124,133,153-168`, `tests/test_strategy_ml_regressor.py`, `tests/test_strategy_lstm_crf.py` | Derive pool columns from `rules.number_range` (not observed draws); fix `score()` off-by-one window so inference uses `df.tail(window_size)` including `df.iloc[-1]`; route cache paths through `engine._paths.DATA_DIR`; pass `weights_only=True` or document checkpoint loading; isolate cache writes with `tmp_path` in tests; test sparse histories. |
| **CAP-3** | `F-03`, `Q4` | `desktop/src/tabs/ev.py:52-57,164-205` | Remove double `1_000_000.0` jackpot multiplier and hardcoded `10_000_000.0` divisor; bind odds to `rules.jackpot_odds` / `engine/modules/discrete_math.py`; wire `ExpectedValueStrategy` (AC 5.4.1) into the EV view without fabricated `+EV` claims; add offscreen numeric assertions. |
| **CAP-4** | `F-04`, `F-05`, `Q2`, `Q5` | `desktop/src/main.py:70,114`, `desktop/src/telemetry/client.py:25-69`, `desktop/src/tabs/telemetry.py:55-65`, `tests/test_desktop_telemetry.py:55-63`, `gateway/telemetry_hub.go:38-64,103-118`, `gateway/telemetry_hub_test.go` | Make `TelemetryClient` opt-in on desktop startup; replace `asyncio.Event` with `threading.Event`; add `html.escape()` + `DECOHERENCE`/`SUCCESS` styles in `TelemetryTab.append_log`; wrap `test_desktop_telemetry.py` cleanup in `try/finally`; copy `append([]byte(nil), buf[:n]...)` before `h.Broadcast` and call `c.CloseRead(ctx)` in `gateway/telemetry_hub.go` (paired with `epic-2-retro-item-2` / Story 11.2); add multi-packet `go test -race` burst test. |
| **CAP-5** | `F-06` | `desktop/src/telemetry/manager.py`, `tests/test_desktop_logic.py:377`, `tests/test_desktop_gateway.py:20-38`, `.github/workflows/ci.yml:95-97` | Fix QThread teardown segfault (`exit 139`) in `test_formula_verification_job_runs` / `desktop/src/telemetry/manager.py`; replace tautological dict check in `test_desktop_gateway.py` with a real client/contract test; wire `test_strategy_expected_value.py`, `test_python_telemetry.py`, and `go test -race ./...` into CI. |
| **CAP-6** | `F-09` | `_bmad-output/initiative-lottery-engine/archive-v6/epics.md:381-476`, `_bmad-output/implementation-artifacts/5-1-modular-test-factory-kgv-baselines.md` | Reconcile Stories 5.1–5.5 ACs (remove unbenchmarked v10.0 accuracy / hyperparameter tuning claims; record local-only desktop scope); archive or rename duplicate `5-1-modular-test-factory-kgv-baselines.md`. |

## Verification Commands

- Python strategy & telemetry suites (with `data/model_cache/` diff check):
  `.venv/bin/pytest tests/test_strategy_expected_value.py tests/test_strategy_lstm_crf.py tests/test_strategy_ml_regressor.py tests/test_python_telemetry.py -v`
- Offscreen desktop Qt suites:
  `QT_QPA_PLATFORM=offscreen .venv/bin/pytest tests/test_desktop_gateway.py tests/test_desktop_logic.py tests/test_desktop_telemetry.py -v`
- Go telemetry hub race suite:
  `cd gateway && go test -race -v -run TestTelemetry ./...`
- Privacy guardrail:
  `python3 scripts/check_no_pii.py`

## Wrapper-Only Content (Preservation Audit)

Dropped as process/retrospective ceremony rather than build requirements:
- Historical git squash commentary (`590e349` commit counts and `git_evidence.py` metadata).
- Epics 1–3 previous-retro follow-through status table (20 open items tracked independently in `sprint-status.yaml`).
- Party-mode persona staging and dialogue flavor (preserved in `_bmad-output/party-mode/2026-12-05-epic-5-retro-keepsake.html`).
