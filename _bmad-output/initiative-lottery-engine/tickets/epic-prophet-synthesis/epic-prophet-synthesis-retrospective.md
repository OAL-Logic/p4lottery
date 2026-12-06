---
epic: 5
date: 2026-12-05
verdict: rejected
criteria: declared
headless: false
---

# Epic 5 Retrospective: Prophet Synthesis (Interface & Intelligence)

## Epic summary

- **Epic**: Epic 5 — Prophet Synthesis (Interface & Intelligence) (`_bmad-output/initiative-lottery-engine/archive-v6/epics.md:381-476`)
- **Stories completed**: 5 of 5 marked `done` in `_bmad-output/initiative-lottery-engine/archive-v6/sprint-status.yaml:74-79` (`pending_stories: []`, verified via `sprint_status.py detect-epic --epic 5`):
  - `5-1-game-theoretic-expected-value-model` (`done`)
  - `5-2-sequence-logic-brain-lstm-crf` (`done`)
  - `5-3-extended-ml-hub-xgboost-lightgbm-catboost` (`done`)
  - `5-4-desktop-client-interface-pyside6` (`done`)
  - `5-5-real-time-telemetry-websocket` (`done`)
  - *Artifact hygiene note*: An unreferenced legacy story file `_bmad-output/implementation-artifacts/5-1-modular-test-factory-kgv-baselines.md` (`Status: complete`) also exists under the same `5-1-*` prefix.
- **Parent epic status**: `epic-5: done` (`sprint-status.yaml:74`); `epic-5-retrospective: optional` (`sprint-status.yaml:80`).
- **Diff range and git evidence**:
  - **Baseline commit**: `590e349` (`Initial commit: Refactored engine without private info`) — contains the squashed initial implementation of all five Epic 5 stories (`engine/strategies/statistical/expected_value.py`, `engine/strategies/deep/lstm_crf.py`, `engine/strategies/ml/regressor_hub.py`, `engine/modules/feature_engineering.py`, `engine/modules/telemetry.py`, `gateway/telemetry_hub.go`, `desktop/src/`, and 7 Epic 5 test files; 13 core files totaling 992 lines in `590e349`). Because `590e349` is the root commit after a history rewrite, per-story pre-squash commits cannot be separated by `git_evidence.py`.
  - **Post-baseline evolution (`590e349..HEAD`, `HEAD = 2e96aca`)**: Measured via `git_evidence.py --range 590e349..HEAD --stories 5-1,5-2,5-3,5-4,5-5` (319 commits, `merge_count: 4`, `merges_measured: 4`). Zero commits touched `expected_value.py`, `lstm_crf.py`, `regressor_hub.py`, `feature_engineering.py`, `telemetry.py`, or `telemetry_hub.go` after `590e349`. In contrast, `desktop/src/` underwent 22 post-baseline feature/bugfix commits expanding it to **16,196 lines across 49 Python files**.
- **Evidence inventory**:
  - **Available**:
    - Epic spec with declared acceptance criteria: `_bmad-output/initiative-lottery-engine/archive-v6/epics.md:381-476`
    - Story specs: `5-1` through `5-5` in `_bmad-output/implementation-artifacts/` (plus legacy `5-1-modular-test-factory-kgv-baselines.md`)
    - Baseline commit `590e349` and full post-baseline history `590e349..HEAD`
    - Sprint status & previous retros (`sprint-status.yaml`, `epic-1-retro-2026-12-05.md`, `epic-2-retro-2026-12-05.md`, `epic-3-retro-2026-12-05.md`)
    - Source code, Python/Go/Qt test suites, `.github/workflows/ci.yml`, `pyproject.toml`, `gateway/go.mod`
  - **Missing / Narrowed**:
    - **Pre-squash per-story commits**: Squashed into root commit `590e349`; per-story commit attribution is unavailable from git history and is reconstructed from each story's `File List`.
    - **Session logs**: No raw Epic 5 coding transcripts exist in `docs/sessions/`. Process-lesson analysis from raw transcripts is skipped and narrowed to story `Dev Agent Record` blocks, git history, and code evidence.
    - **Dependency-graph tooling**: No `pydeps` installed; import graphs, AST checks, caller maps, and file-size rankings were derived deterministically via Python `ast`, `wc`, and `git grep`.
    - **Diff-scope review**: `bmad-review` was not invoked as a separate skill; the three code lenses (adversarial, edge-case, verification-gap) were run inline across all Epic 5 core files and post-baseline desktop touchpoints.
    - **GUI display**: Headless Linux sandbox; PySide6 UI verification used `QT_QPA_PLATFORM=offscreen`.

---

## Findings

All findings below were verified against primary sources (files, AST inspection, git history, and live runtime execution). Each carries an instance disposition (`fix now` / `defer` / `accept as-is`) and an upstream process lesson.

### A. Blocking & Critical Defects

1. **[F-01] `ExpectedValueStrategy` Computes `value_dist` (All 5 Advantage Metrics) as Dead Code (AC 5.1.2 Unmet)**
   - **Sources**: `engine/strategies/statistical/expected_value.py:38-122`; deterministic AST reference check (`value_dist` referenced only at lines 38, 55, 60, 64, 68, 72, 75, 76, 77 — zero reads in lines 78–122); `tests/test_strategy_expected_value.py:32-47`.
   - **Angle**: Spec-to-Implementation Reconciliation + Adversarial + Verification-Gap.
   - **Details**: `ExpectedValueStrategy.score()` iterates through `df` to build and normalize `value_dist` (`even_odd_ratio`, `high_low_ratio`, `sum_range`, `span_range`, `sequence_pattern`), then **never reads `value_dist` again**. Final scores are purely `base_probs[n] * adv_weights[i]`, where `adv_weights` applies only a 1.2×/0.8× last-5-draw multiplier and a 1.1× parity-deficit bump. Additionally, `len(df) == 0` raises `ZeroDivisionError` at line 77/82 (verified live). `tests/test_strategy_expected_value.py:47` only asserts `assert 2 in scores`, masking the dead computation.
   - **Disposition**: **Fix now** (instance: wire `value_dist` into combination/marginal scoring or explicitly reconcile AC 5.1.2, guard empty `df`, and add behavioral assertions) | **Upstream lesson**: Require unit tests for every strategy AC that verify output sensitivity to each declared feature (ablation/perturbation tests), not mere key-presence checks.

2. **[F-02] `RegressorHubStrategy` Crashes with `IndexError` or Misaligns Number Indices Whenever Any Pool Number Is Unobserved (Story 5.3)**
   - **Sources**: `engine/modules/feature_engineering.py:22,71`; `engine/strategies/ml/regressor_hub.py:104-125`; live behavior check (`prepare_regressor_data` on 25-draw Mega-Sena yielded `y.shape=(20, 53)` vs `pool_size=60`, guaranteeing `IndexError` in `score()`).
   - **Angle**: Adversarial + Edge-Case + Global Game Compatibility.
   - **Details**: `get_rolling_features()` and `prepare_regressor_data()` derive `all_nums` from `set(n for sublist in df["numbers"] for n in sublist)` instead of `rules.number_range`. When any number in `[lo, hi]` has not appeared in `df` (common on sparse games like Mega-Sena, Powerball, or Lotomania 00–99 with short histories), `y` has fewer columns than `pool_size`. `RegressorHubStrategy.score()` then indexes `avg_preds[i]` across `range(lo, hi + 1)` — raising `IndexError` and silently mapping lower-index predictions to the wrong numbers. Moreover, `score()` runs `get_rolling_features(df, window_size)` over the entire history (`O(N^2 * pool_size)` gap loop) just to take `.tail(1)`, and `get_rolling_features` targets `df.iloc[i]` so `.tail(1)` predicts the *already-drawn* last row (`df.iloc[-1]`) instead of the next draw (off-by-one time shift).
   - **Disposition**: **Fix now** (instance: pass `rules.number_range` into `feature_engineering.py`, fix the off-by-one inference window so `score()` uses the latest `window_size` draws, and test across sparse/zero-indexed archetypes) | **Upstream lesson**: Enforce the repo's 3-archetype verification bar (Mega-Sena 6/60, Lotofácil 15/25, Powerball 5/69+1/26, Lotomania 00–99) in strategy tests; testing only dense 15/25 Lotofácil hides missing-number bugs.

3. **[F-03] `ExpectedValueTab` Has a 1,000,000× Jackpot Unit Bug, Ignores `ExpectedValueStrategy` (AC 5.4.1), and Emits Nonsensical `+EV` Verdicts**
   - **Sources**: `desktop/src/tabs/ev.py:52-57,164-171,189-205`; live offscreen Qt verification (`ExpectedValueTab()` default output: `Expected Return : 200000.000 per ticket cost`, `Advantage Score: 100000.00`, `Decision: PLAY (+EV)`).
   - **Angle**: Behavior Check + Spec-to-Implementation Reconciliation + Scientific Rigor.
   - **Details**: `spin_jackpot` defaults to `5000000.0` with suffix `" M"`, and line 164 multiplies by `1000000.0` — computing a **$5 trillion** jackpot. Line 189 then computes `ev = (jackpot / 10000000.0) - cost` using a hardcoded `10,000,000` odds divisor (ignoring `rules.jackpot_odds`), producing a 200,000× expected return and `Decision: PLAY (+EV)` by default. Furthermore, `ExpectedValueTab` never imports or invokes `ExpectedValueStrategy` (Story 5.1), instead plotting a pair co-occurrence matrix scaled by `jackpot * bankroll / cost` and labeling the top pair `"Hot EV Resonance Pair"`.
   - **Disposition**: **Fix now** (instance: fix jackpot unit scaling, bind odds to `rules.jackpot_odds` / `engine/modules/discrete_math.py`, wire `ExpectedValueStrategy` or rename the co-occurrence view honestly, and remove fabricated `+EV` claims) | **Upstream lesson**: Prohibit UI tabs from re-implementing ad-hoc EV math with hardcoded constants; bind desktop views to shared `engine/modules/` contracts and assert numeric outputs in Qt tests.

4. **[F-04] Go `TelemetryHub` Reuses UDP Read Buffer Slice Without Copying (Data Race / Payload Corruption) & Shares Broken `/telemetry` Middleware**
   - **Sources**: `gateway/telemetry_hub.go:38-64,103-118`; `gateway/main.go:53,62,69-74,166-199`; `gateway/telemetry_hub_test.go:24-26`.
   - **Angle**: Adversarial + Cross-Story Boundary (Story 5.5 × Epic 1/2 Gateway).
   - **Details**: `StartUDPListener` allocates one `buf := make([]byte, 4096)` and passes `buf[:n]` directly into `h.Broadcast(buf[:n])` (`telemetry_hub.go:118`). Subscriber goroutines read `msg` asynchronously from `s.msgs` while the UDP loop immediately overwrites `buf` on the next `ReadFromUDP(buf)` — a classic Go data race and payload corruption bug. `Subscribe()` also omits `c.CloseRead(ctx)` (preventing clean close/ping handling). In `gateway/main.go`, `/telemetry` sits behind `CacheMiddleware` (which wraps `http.ResponseWriter` without `http.Hijacker`) and `middleware.Timeout(60s)` (already tracked in `epic-2-retro-item-2`). `telemetry_hub_test.go` missed both bugs by bypassing the Chi router and sending only one UDP packet.
   - **Disposition**: **Fix now** (instance: copy `append([]byte(nil), buf[:n]...)` before `Broadcast`, call `c.CloseRead(ctx)`, coordinate `/telemetry` router exemption with `epic-2-retro-item-2`, and add a burst `-race` test) | **Upstream lesson**: Always copy slices read from reused I/O buffers before sending across channels, and test HTTP/WS handlers through the real router stack.

5. **[F-05] `TelemetryClient` Uses Non-Thread-Safe `asyncio.Event` Across Qt/QThread Boundary & `test_desktop_telemetry.py` Aborts Pytest (Exit 134)**
   - **Sources**: `desktop/src/telemetry/client.py:25-31,41-69`; `desktop/src/tabs/telemetry.py:55-65`; `tests/test_desktop_telemetry.py:25-63`; live runtime execution (`QT_QPA_PLATFORM=offscreen .venv/bin/pytest tests/test_desktop_telemetry.py` -> `1 xfailed`, then `QThread: Destroyed while thread '' is still running`, exit code 134).
   - **Angle**: Behavior Check + Adversarial + Concurrency.
   - **Details**: `TelemetryClient.__init__` constructs `self._stop_event = asyncio.Event()` on the Qt main thread, while `run()` executes `asyncio.run(self._listen())` on a background `QThread` and `stop()` calls `self._stop_event.set()` from the Qt main thread. `asyncio.Event` is not thread-safe (use `threading.Event`). In `tests/test_desktop_telemetry.py:55-61`, when `qtbot.waitSignal` times out (`xfail`), `client.stop()` and `client.wait()` are skipped (no `finally` block), causing Qt to abort the entire test process with SIGABRT (exit 134). Additionally, `desktop/src/tabs/telemetry.py:55-65` omits `[DECOHERENCE]` (AC 5.5.3) and `[SUCCESS]` styling and interpolates unescaped `message` into HTML (`QTextEdit.append`).
   - **Disposition**: **Fix now** (instance: replace `asyncio.Event` with `threading.Event` in `TelemetryClient`, escape HTML in `TelemetryTab.append_log` and add `DECOHERENCE`/`SUCCESS` styles, and wrap `test_desktop_telemetry.py` cleanup in `try/finally`) | **Upstream lesson**: Never share `asyncio` synchronization primitives across OS threads; always clean up `QThread`s in `finally` blocks or fixtures.

6. **[F-06] Zero CI Coverage for All Epic 5 Suites, Tautological Gateway Test, Offscreen Qt Segfault, and Model-Cache Poisoning**
   - **Sources**: `.github/workflows/ci.yml:95-97`; `tests/test_desktop_gateway.py:20-38`; `tests/test_desktop_logic.py:377-382` (crashed with `Fatal Python error: Segmentation fault`, exit 139 during offscreen run); `tests/test_strategy_lstm_crf.py:41-60` and `tests/test_strategy_ml_regressor.py:32-53` (overwrote real `data/model_cache/lstm_crf_lotofácil.pt` and `{xgboost,lightgbm,catboost}_lotofácil.pkl` on disk).
   - **Angle**: Verification-Gap + Behavior Check.
   - **Details**:
     - None of the 7 Epic 5 Python/Qt test files or `gateway/telemetry_hub_test.go` run in `.github/workflows/ci.yml:97` (which only runs a 5-file hardcoded allowlist).
     - `tests/test_desktop_gateway.py:20-38` imports `httpx` but never calls it; it only checks keys on a local dict literal (`assert "tickets" in mock_response["data"]`), despite Story 5.4 marking gateway integration testing `[x]`.
     - Running `tests/test_desktop_logic.py` offscreen segfaulted (`exit 139`) at `test_formula_verification_job_runs` -> `test_pruning_job` due to Qt QThread teardown instability.
     - `test_strategy_lstm_crf.py` and `test_strategy_ml_regressor.py` write mock-trained models directly into the shared `data/model_cache/` directory instead of `tmp_path`, poisoning production Lotofácil cached models on disk.
   - **Disposition**: **Fix now** (instance: isolate strategy cache tests with `tmp_path` + `engine._paths.DATA_DIR`, replace `test_desktop_gateway.py` tautology, fix `test_desktop_logic.py` QThread teardown segfault, and wire non-heavy Epic 5 + Go telemetry tests into CI) | **Upstream lesson**: Enforce `tmp_path` isolation for all persistence tests and ban tautological dict-only "integration" tests during code review.

---

### B. Edge-Case, Architecture & Maintainability Findings

7. **[F-07] `LSTMCRFStrategy` Off-by-One Inference Window, Non-Unique Decoded Paths, and Relative Cache Paths (Story 5.2)**
   - **Sources**: `engine/strategies/deep/lstm_crf.py:111-118,124,133,153-168`; live check (`LstmCRFModel` decoded `[9, 14, 7, 43, 21, 52]`, unsorted, and CRF does not prohibit duplicate labels across sequence positions; PyTorch `torchcrf` emits `uint8` deprecation warning).
   - **Angle**: Edge-Case + Pattern Divergence.
   - **Details**: `LSTMCRFStrategy.score()` calls `_prepare_data(df.tail(self.window_size + 1), rules)` (`lstm_crf.py:153`), which constructs `X` from `history[0:window_size]` and **drops the most recent draw `df.iloc[-1]`** (the same off-by-one bug as `RegressorHubStrategy`). Decoded CRF sequences are neither guaranteed unique nor sorted; binary `{0.1, 1.0}` scores discard probability margins; `torch.load(..., map_location=self.device)` omits `weights_only=True`; and both `lstm_crf.py:113` and `regressor_hub.py:72` use relative `"data/model_cache/..."` strings rather than `engine._paths.DATA_DIR` (and `regressor_hub.py:72` omits the `{timestamp}` specified in AC 5.3.5).
   - **Disposition**: **Fix now** (instance: fix inference window to use `df.tail(self.window_size)`, switch cache paths to `engine._paths.DATA_DIR`, pass `weights_only=True` or document checkpoint format) | **Upstream lesson**: Extract a shared sliding-window inference helper so deep/ML strategies don't duplicate off-by-one sequence slicing.

8. **[F-08] `desktop/src/` God-Class Growth, Dual `ThemeManager`s, and Shipped Prototype Files (Aggregate Size & Duplication)**
   - **Sources**: `wc -l desktop/src/**/*.py` (16,196 LOC total): `desktop/src/main.py` (1,367 LOC), `desktop/src/tabs/analysis.py` (995 LOC), `desktop/src/services/engine_bridge.py` (910 LOC), `desktop/src/telemetry/manager.py` (785 LOC), `desktop/src/tabs/database.py` (754 LOC); duplicated theme managers `desktop/src/theme/manager.py` (401 LOC) vs `desktop/src/shell/theme_manager.py` (588 LOC); prototype files inside production source `desktop/src/prototype_layout.py` (526 LOC) and `desktop/src/prototype_105_filter_setup.py` (812 LOC).
   - **Angle**: God-Class / Size Growth + Duplication Map + Pattern Divergence.
   - **Details**: Across 22 post-baseline commits, `desktop/src/` grew into two parallel shells (`desktop/src/main.py` `ProphetDashboard` using `desktop/src/theme/manager.py`, and `desktop/src/shell/main_window.py` using `desktop/src/shell/theme_manager.py`) while retaining 1,338 lines of throwaway prototype scripts directly inside `desktop/src/`.
   - **Disposition**: **Defer** (instance: consolidate theme managers, move `prototype_*.py` out of `desktop/src/`, and decompose `main.py` in a dedicated desktop cleanup task) | **Upstream lesson**: Keep throwaway prototypes in `.scratch/` or `scripts/`, never inside production packages (`desktop/src/`).

9. **[F-09] Spec / Artifact Hygiene Drift: Legacy Duplicate `5-1-*` Story File & Unmet AC 5.2 / 5.3 Benchmarks**
   - **Sources**: `_bmad-output/implementation-artifacts/5-1-modular-test-factory-kgv-baselines.md` alongside `5-1-game-theoretic-expected-value-model.md`; `_bmad-output/initiative-lottery-engine/archive-v6/epics.md:421` (AC 5.2 requires "sequence-labeling accuracy ≥ v10.0 baselines" — never benchmarked); `epics.md:440` (AC 5.3 requires "optimize parameters for XGBoost, LightGBM, and CatBoost" — `regressor_hub.py:41-48` uses hardcoded hyperparameters with zero tuning).
   - **Angle**: Spec-to-Implementation Reconciliation.
   - **Details**: Two different stories share the `5-1-*` filename prefix in `_bmad-output/implementation-artifacts/`. Additionally, `epics.md` ACs for Stories 5.2 and 5.3 claim accuracy benchmarks and hyperparameter optimization that were never implemented or measured.
   - **Disposition**: **Fix now** (proposed spec reconciliation: archive/rename `5-1-modular-test-factory-kgv-baselines.md` and reconcile `epics.md` Stories 5.1–5.5 ACs against actual scope) | **Upstream lesson**: Do not write unmeasurable benchmark ACs ("≥ v10.0 baselines") without a runnable benchmark script in the story's verification checklist.

---

## Behavior verification

End-to-end checks executed on `HEAD` (`2e96aca`) inside `.venv` and `gateway/`:

| Check | Command / Scenario | Observed Result |
|---|---|---|
| Epic 5 strategy & Python telemetry tests | `.venv/bin/pytest tests/test_strategy_expected_value.py tests/test_strategy_lstm_crf.py tests/test_strategy_ml_regressor.py tests/test_python_telemetry.py -v` | **11 passed**, but overwrote real `data/model_cache/{lstm_crf_lotofácil.pt, {xgboost,lightgbm,catboost}_lotofácil.pkl}` with mock-trained models. |
| Go TelemetryHub race test | `cd gateway && go test -race -v -run TestTelemetry ./...` | **PASS** (1 single-packet test bypassing Chi router; does not exercise `gateway/main.go` or multi-packet `buf[:n]` race). |
| Desktop Qt offscreen test suite | `QT_QPA_PLATFORM=offscreen .venv/bin/pytest tests/test_desktop_gateway.py tests/test_desktop_logic.py -v` | **CRASHED (exit 139, SIGSEGV / Fatal Python error: Aborted)** after 12 passed tests at `test_formula_verification_job_runs` → `test_pruning_job`. |
| Desktop WebSocket telemetry test | `QT_QPA_PLATFORM=offscreen .venv/bin/pytest tests/test_desktop_telemetry.py -v` | **1 xfailed**, then **CRASHED (exit 134, SIGABRT)**: `QThread: Destroyed while thread '' is still running`. |
| Multi-archetype `ExpectedValueStrategy` + empty `df` | Direct Python execution across `br/mega-sena`, `br/lotofacil`, `us/powerball`, `br/lotomania` + empty `df` | Returns normalized `[0, 1]` scores on non-empty DataFrames; raises `ZeroDivisionError` on empty `df`; AST confirms `value_dist` is never read after line 77. |
| Sparse-history `RegressorHubStrategy` | `prepare_regressor_data` on 25-draw Mega-Sena (53 of 60 numbers observed) | Returns `y.shape=(20, 53)` vs `pool_size=60` — guarantees `IndexError` in `score()` loop over `range(1, 61)`. |
| `ExpectedValueTab` live defaults | Offscreen Qt instantiation of `ExpectedValueTab()` on default `br/lotofacil` | Displays `Expected Return : 200000.000 per ticket cost`, `Advantage Score: 100000.00`, `Decision: PLAY (+EV)` due to `5,000,000.0 * 1,000,000.0` jackpot scaling bug. |

---

## Previous-retro follow-through

Checked all 20 open `action_items` from Epics 1–3 in `_bmad-output/initiative-lottery-engine/archive-v6/sprint-status.yaml` against `HEAD` (`2e96aca`). Commits since the Epic 1–3 retros (`077ff8c..2e96aca`) recorded the retros and scaffolded Epic 11 in `epics.md` and `sprint-status.yaml`; no code remediations have landed yet. Therefore, **no status transitions are proposed** in Phase 5.

- `epic-2-retro-item-2-exempt-telemetry-and-upgrade-websocket-f` — no evidence found (`gateway/main.go:53,62` still wraps `/telemetry`; scoped in Epic 11 Story 11.2) → proposed status: none (keep `open`).
- `epic-2-retro-item-3-redact-pii-parameters-in-basestrategy-su` — no evidence found (scoped in Story 11.1) → proposed status: none (keep `open`).
- `epic-2-retro-item-4-gate-simulate_muon_strike_detailed-and-g` — no evidence found (scoped in Story 11.3) → proposed status: none (keep `open`).
- `epic-2-retro-item-5-fix-post-games-br-lotomania-suggest-http` — no evidence found (scoped in Story 11.4) → proposed status: none (keep `open`).
- `epic-2-retro-item-6-reconcile-epics-md-stories-2-1-2-4-and-2` — no evidence found → proposed status: none (keep `open`).
- `epic-2-retro-item-7-enforce-boundary-verification-gate-befor` — no evidence found → proposed status: none (keep `open`).
- `epic-1-retro-item-8-move-cachemiddleware-inside-the-authenti` — no evidence found (`gateway/main.go:62` unchanged) → proposed status: none (keep `open`).
- `epic-1-retro-item-9-track-rotatedat-on-keypair-in-gateway-pq` — no evidence found → proposed status: none (keep `open`).
- `epic-1-retro-item-10-fix-quantumsidecar-distill_entropy-in-en` — no evidence found (scoped in Story 11.6) → proposed status: none (keep `open`).
- `epic-1-retro-item-11-fix-generateintentionalhash-in-app-utils` — no evidence found → proposed status: none (keep `open`).
- `epic-1-retro-item-12-close-httpx-client-in-environmentalservi` — no evidence found (scoped in Story 11.6) → proposed status: none (keep `open`).
- `epic-1-retro-item-13-untrack-gateway-gateway-bin-10-mb-binary` — no evidence found → proposed status: none (keep `open`).
- `epic-1-retro-item-14-reconcile-epics-md-stories-1-1-1-3-and-s` — no evidence found → proposed status: none (keep `open`).
- `epic-1-retro-item-15-wire-tests-test_environment_mcp-py-and-t` — no evidence found (`.github/workflows/ci.yml:97` unchanged) → proposed status: none (keep `open`).
- `epic-3-retro-item-16-filter-hibernated-agent_ids-out-of-swarm` — no evidence found → proposed status: none (keep `open`).
- `epic-3-retro-item-17-add-cryptography-to-pyproject-toml-depen` — no evidence found (`pyproject.toml:52-66` unchanged) → proposed status: none (keep `open`).
- `epic-3-retro-item-18-bridge-hibernationmonitor-engine-swarm-h` — no evidence found → proposed status: none (keep `open`).
- `epic-3-retro-item-19-guard-setmanifoldstate-against-stale-out` — no evidence found → proposed status: none (keep `open`).
- `epic-3-retro-item-20-wire-tests-test_swarm_cluster-py-tests-t` — no evidence found → proposed status: none (keep `open`).
- `epic-3-retro-item-21-reconcile-epics-md-stories-3-1-3-5-and-s` — no evidence found → proposed status: none (keep `open`).

*(Note: `epic-2-retro-item-1-fix-github-workflows-ci-yml-90-to-instal` is already `done`.)*

---

## Action items

All items below are **proposed** remediation or spec-reconciliation items awaiting human execution via the normal dev loop:

1. **Fix `ExpectedValueStrategy` dead `value_dist` computation and empty-DataFrame crash** (`[F-01]`) — Wire `even_odd_ratio`, `high_low_ratio`, `sum_range`, `span_range`, and `sequence_pattern` into `engine/strategies/statistical/expected_value.py:38-122` (or reconcile AC 5.1.2), guard `len(df) == 0`, and add perturbation tests proving each feature affects scores. — **Owner: Amelia** *(proposed remediation)*
2. **Fix `RegressorHubStrategy` & `LSTMCRFStrategy` pool-range misalignment, off-by-one inference windows, and `DATA_DIR` caching** (`[F-02]`, `[F-07]`) — Pass `rules.number_range` into `engine/modules/feature_engineering.py`, fix `score()` in both `regressor_hub.py` and `lstm_crf.py` to infer from `df.tail(window_size)` instead of dropping the latest draw, switch model cache paths to `engine._paths.DATA_DIR`, and add 3-archetype + sparse-history tests using `tmp_path` so tests never overwrite `data/model_cache/`. — **Owner: Amelia** *(proposed remediation)*
3. **Fix `ExpectedValueTab` $5T jackpot scaling bug and wire real EV/odds math** (`[F-03]`) — Remove the double `1,000,000.0` multiplier and hardcoded `10,000,000` odds divisor in `desktop/src/tabs/ev.py:52-57,164-205`, bind odds to `rules.jackpot_odds` / `engine/modules/discrete_math.py`, and either connect `ExpectedValueStrategy` (AC 5.4.1) or relabel the pair co-occurrence view honestly. — **Owner: Amelia** *(proposed remediation)*
4. **Decouple default Go Gateway telemetry in `desktop/src/`, fix `TelemetryClient`/`TelemetryTab`, and pair `TelemetryHub` buffer-race fix with Story 11.2** (`[F-04]`, `[F-05]`) — Make `TelemetryClient` opt-in in `desktop/src/main.py` (local-only desktop studio scope), replace `asyncio.Event` with `threading.Event` in `desktop/src/telemetry/client.py`, add `DECOHERENCE`/`SUCCESS` styles plus `html.escape()` in `desktop/src/tabs/telemetry.py`, wrap `tests/test_desktop_telemetry.py` cleanup in `try/finally`, and copy `buf[:n]` before `h.Broadcast` + call `c.CloseRead(ctx)` in `gateway/telemetry_hub.go` alongside `epic-2-retro-item-2` / Story 11.2. — **Owner: Amelia** *(proposed remediation)*
5. **Fix `test_desktop_logic.py` offscreen QThread segfault, replace tautological `test_desktop_gateway.py`, and wire Epic 5 + Go telemetry tests into CI** (`[F-06]`) — Stabilize QThread teardown in `desktop/src/telemetry/manager.py` / `tests/test_desktop_logic.py:377`, replace `tests/test_desktop_gateway.py:20-38` with a real contract/client test, and add `test_strategy_expected_value.py`, `test_python_telemetry.py`, and `go test -race ./...` to `.github/workflows/ci.yml`. — **Owner: Murat** *(proposed remediation)*
6. **Reconcile Epic 5 spec ACs, document local-only desktop scope, and archive duplicate `5-1-modular-test-factory-kgv-baselines.md`** (`[F-09]`) — Reconcile `_bmad-output/initiative-lottery-engine/archive-v6/epics.md:381-476` (Stories 5.1–5.5, including unbenchmarked AC 5.2 accuracy, AC 5.3 parameter optimization, and local-only `desktop/src/` scope with opt-in gateway telemetry) and archive/rename the colliding `5-1-modular-test-factory-kgv-baselines.md`. — **Owner: John** *(proposed spec reconciliation)*

---

## Acceptance verdict

- **Verdict**: **`rejected`**
- **Criteria basis**: **`declared`** (`_bmad-output/initiative-lottery-engine/archive-v6/epics.md:381-476` and Stories `5-1` through `5-5`)
- **Rationale**: Although all 5 stories are marked `done` in `sprint-status.yaml` (`pending_stories: []`), multiple declared acceptance criteria are demonstrably unmet and blocking runtime defects stand unresolved:
  - **AC 5.1.2 unmet (`[F-01]`)**: `ExpectedValueStrategy` computes `value_dist` for all 5 structural metrics and never reads it.
  - **Story 5.3 blocking runtime defect (`[F-02]`)**: `RegressorHubStrategy` crashes with `IndexError` / misaligns indices on any history missing even one pool number, and shifts inference by one draw.
  - **AC 5.4.1 unmet & broken EV math (`[F-03]`)**: `ExpectedValueTab` never calls `ExpectedValueStrategy` and prints `Expected Return: 200000.000` / `PLAY (+EV)` due to a $5 trillion jackpot unit bug.
  - **Story 5.5 blocking concurrency/runtime defects (`[F-04]`, `[F-05]`)**: `gateway/telemetry_hub.go` has a shared UDP buffer slice data race; `desktop/src/telemetry/client.py` uses `asyncio.Event` across threads; and both `test_desktop_logic.py` (exit 139) and `test_desktop_telemetry.py` (exit 134) crash pytest offscreen.
  - **Verification gap (`[F-06]`)**: Zero CI coverage across all 7 Epic 5 test files and `gateway/telemetry_hub_test.go`, plus a tautological `test_desktop_gateway.py` and unisolated `data/model_cache/` test writes.

---

## Team discussion (Phase 3)

Facilitated inline via `bmad-party-mode` (`session` mode — narrowed from independent subagent personas) combined with `/grilling` (2 rounds) over the sourced Phase 2 findings (`[F-01]`–`[F-09]`). Installed perspectives (**Amelia**, **Murat**, **Winston**, **John**, **Sally**) weighed the 16,196-LOC `desktop/src/` expansion against the Web PWA (Epics 6–9) and unmaintained `gateway/`, surfacing and settling five decisions with `oalsysd`:

- **Q1 (Verdict)**: Confirmed **`rejected`** (`criteria: declared`), consistent with Epic 2's bar when declared ACs are unmet and blocking runtime defects exist.
- **Q2 (Desktop scope)**: Scoped `desktop/src/` as a **local-only maintained studio** — fix `$5T +EV` math (`[F-03]`) and offscreen QThread teardown (`[F-06]`), make Go Gateway `TelemetryClient` opt-in/decoupled by default (`[F-05]`), and defer dual-shell / `prototype_*.py` cleanup (`[F-08]`).
- **Q3 (`ExpectedValueStrategy`)**: Wire `value_dist` into actual structural scoring (`[F-01]`) with an empty-DataFrame guard and perturbation tests rather than stripping AC 5.1.2.
- **Q4 (Remediation routing)**: Record the 6 items in `sprint-status.yaml` `action_items` only for this retrospective (do not auto-expand Epic 11).
- **Q5 (Go `TelemetryHub` buffer race)**: Retain `[F-04]` (`buf[:n]` slice copy + `c.CloseRead(ctx)`) in Action Item #4, explicitly paired with `epic-2-retro-item-2` / Story 11.2.

---

## Open questions

None — all open questions from Phase 2/4 were resolved during the Phase 3 team discussion and grilling rounds (`Q1`–`Q5` above).
