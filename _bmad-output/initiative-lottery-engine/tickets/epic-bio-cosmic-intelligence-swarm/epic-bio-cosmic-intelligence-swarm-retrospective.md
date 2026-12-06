---
epic: 3
date: 2026-12-05
verdict: accepted-with-open-items
criteria: declared
headless: false
---

# Epic 3 Retrospective: Bio-Cosmic Intelligence Swarm (The Brain)

## Epic summary

- **Epic**: Epic 3 — Bio-Cosmic Intelligence Swarm (The Brain) (`_bmad-output/initiative-lottery-engine/archive-v6/epics.md:254-322`, `_bmad-output/initiative-lottery-engine/archive-v6/epic-3-context.md`)
- **Stories completed**: 5 of 5 marked `done` in `_bmad-output/initiative-lottery-engine/archive-v6/sprint-status.yaml:59-64` (`pending_stories: []`, verified via `sprint_status.py detect-epic --epic 3`):
  - `3-1-distributed-marl-swarm-orchestrator` (`done` in `sprint-status.yaml:60`; `spec-3-1-distributed-marl-swarm-orchestrator.md:5` still reads `status: ready-for-dev`; `3-1-distributed-marl-swarm-orchestrator.md:3` still reads `Status: ready-for-dev` with 0/4 tasks checked and empty Dev Agent Record)
  - `3-2-collaborative-riemannian-evolution` (`done` in `sprint-status.yaml:61` and `spec-3-2-collaborative-riemannian-evolution.md:5`)
  - `3-3-the-swarm-equalizer-weighting-ui` (`done` in `sprint-status.yaml:62` and `spec-3-3-the-swarm-equalizer-weighting-ui.md:5`)
  - `3-4-automated-agent-hibernation` (`done` in `sprint-status.yaml:63` and `spec-3-4-automated-agent-hibernation.md:5`)
  - `3-5-algorithm-distillation-pipeline` (`done` in `sprint-status.yaml:64` and `spec-3-5-algorithm-distillation-pipeline.md:5`)
- **Parent epic status**: `epic-3: done` (`sprint-status.yaml:59`); `epic-3-retrospective: optional` (`sprint-status.yaml:65`).
- **Diff range and git evidence**:
  - **Primary range**: `1d7aa64^..27e3549` (7 non-merge commits, `merge_count: 0`, `merges_measured: 0`, `binary_revisions: 0` across all 32 touched paths; measured via `git_evidence.py --range 1d7aa64^..27e3549 --stories 3-1,3-2,3-3,3-4,3-5`):
    - `1d7aa64` — `docs(spec): formalize Epic 3 and Story 3.1 specifications` (Story 3.1 spec/artifacts; unattributed by commit-subject story regex)
    - `0e60e1d` — `feat(swarm): add distributed MARL swarm orchestrator with PQC channel and health CLI` (Story 3.1 code; unattributed by regex)
    - `02d37c6` — `feat: add distributed MARL swarm orchestrator specification and artifacts` (Story 3.1 review/spec update; unattributed by regex)
    - `9e3afe7` — `story 3-2-collaborative-riemannian-evolution: implemented and reviewed via bmad-loop` (`stories: ["3-2"]`)
    - `d48a729` — `story 3-3-the-swarm-equalizer-weighting-ui: implemented and reviewed via bmad-loop` (`stories: ["3-3"]`)
    - `c7e93ed` — `story 3-4-automated-agent-hibernation: implemented and reviewed via bmad-loop` (`stories: ["3-4"]`)
    - `27e3549` — `story 3-5-algorithm-distillation-pipeline: implemented and reviewed via bmad-loop` (`stories: ["3-5"]`)
  - **Post-Epic-3 commits touching Epic 3 paths (`27e3549..HEAD`)**:
    - `3b9c44e` (`story 4-3-swarm-based-kelly-optimizer`) — added `engine/swarm/kelly.py` and updated `engine/swarm/__init__.py`
    - `6b578ed` (`feat(packaging): add p4lottery CLI PyInstaller spec and portable/frozen path resolution`) — updated path resolution in `engine/swarm/hibernation.py` and `engine/swarm/distillation.py` to `engine._paths.DATA_DIR`
- **Evidence inventory**:
  - **Available**:
    - Epic spec with declared acceptance criteria: `_bmad-output/initiative-lottery-engine/archive-v6/epics.md:254-322`
    - Compiled epic context: `_bmad-output/initiative-lottery-engine/archive-v6/epic-3-context.md`
    - Story specs & review triage logs: `3-1-distributed-marl-swarm-orchestrator.md`, `spec-3-1` through `spec-3-5`
    - Full per-story git diff range (`1d7aa64^..27e3549`) and current `HEAD` state (clean working tree)
    - Sprint status & deferred work ledger: `sprint-status.yaml`, `deferred-work.md` (`DW-1` through `DW-9` originated in Epic 3)
    - Previous retrospectives: `epic-2-retro-2026-12-05.md` and `epic-1-retro-2026-12-05.md` (15 `action_items` in `sprint-status.yaml`, 14 `open`, 1 `done`)
    - Source code, Python/Expo tests, `./p4lottery swarm-health` CLI, and `.github/workflows/ci.yml`
  - **Missing / Narrowed**:
    - **Session logs**: No raw conversation transcripts exist for the 2026-11-08 Epic 3 coding sessions (`docs/sessions/` contains only May–Sep 2026 sessions). Process-lesson analysis from raw transcripts is skipped and narrowed to spec Review Triage Logs, `deferred-work.md`, and git history.
    - **Optional runtime backends (`ray`, `pennylane`, Amazon Braket, GPU/WebGPU browser)**: Neither `ray` nor `pennylane` is installed in `.venv`, and the headless Linux sandbox cannot render live WebGPU/React Native frames. Runtime verification is narrowed to the local asyncio backend, CLI execution, Python `pytest`, `app/` `bun test`, and Python→TS JSON contract verification.
    - **Dependency-graph tooling**: No `pydeps`/`madge` binary installed; import graphs, caller graphs, and file-size rankings were derived deterministically via Python AST + `git grep`.
    - **Diff-scope review**: `bmad-review` skill was not invoked directly; the three code lenses (adversarial, edge-case, verification-gap) were run via a dedicated read-only `research` subagent over `1d7aa64^..27e3549` + `HEAD`, and every finding was re-verified against primary sources before inclusion.

---

## Findings

All findings below were verified against primary sources (files, commits, and live execution outputs). Each carries an instance disposition (`fix now` / `defer` / `accept as-is`) and an upstream process lesson.

### A. Blocking & Critical Cross-Boundary Defects

1. **[F-01] Unwired "Orphaned Brain" Architecture — Zero Runtime Producers or Consumers for Epic 3**
   - **Sources**: `git grep` across repo for `engine.swarm` / `SwarmCluster` / `RiemannianState` / `HibernationMonitor` / `DistillationPipeline` / `NumpyLSTMPolicy`; `engine/cli/commands/swarm_health.py:12-46`; `engine/swarm/agent.py:53-59`; `app/App.tsx:117-182,250`; `app/components/SwarmEqualizer.tsx:37-52`; `app/stores/useResonanceStore.ts:155-175`; `deferred-work.md` (`DW-3`, `DW-6`).
   - **Angle**: Architecture Delta + Adversarial + Spec-to-Implementation Reconciliation.
   - **Details**: Across the entire codebase, the only non-test caller of `engine/swarm/` is `engine/cli/commands/swarm_health.py:12`, which spins up an ephemeral cluster for a synthetic health benchmark. `SwarmCluster.evolve()`, `SwarmCluster.record_lifts()`, `HibernationMonitor`, `DistillationPipeline`, and `NumpyLSTMPolicy` (plus its `data/model_cache/distilled_lstm.npz` artifact) are never invoked or consumed by any strategy, CLI command, API route, or scheduler. `ExpertAgent.sample()` returns `{"agent_id", "seed", "source", "qubits", "outcome", "round"}` with no `lift` or `preference`, so `run_round()` outputs cannot feed `evolve()` or `record_lifts()`. On the frontend, `setConsensusTickets` is never called outside tests, and `App.tsx` never sends `useResonanceStore.weights` to `/games/{selectedGame}/suggest` — so `SwarmEqualizer` permanently renders `0 tickets rescored`.
   - **Disposition**: **Fix now** (instance: wire an end-to-end swarm runner / producer-consumer seam or formally scope Epic 3 as library primitives in `epics.md`) | **Upstream lesson**: Every story spec's `Never` list excluded wiring the producer/consumer ("later story"), allowing all 5 stories to close `done` with zero end-to-end data flow. Require at least one integration story or explicit epic-level wiring gate before closing an epic.

2. **[F-02] Cross-Story Defect (3.2 × 3.4): Hibernated Agents Still Mutate the Shared Riemannian Manifold & Leak Ray Actors**
   - **Sources**: `engine/swarm/cluster.py:124-138,206-225` (commits `9e3afe7`, `c7e93ed`); live runtime verification (hibernated agent 0 passed to `cluster.evolve()` returned `applied=1` and shifted `frequency` from `0.2500 -> 0.6712`).
   - **Angle**: Behavior Check + Adversarial + Cross-Story Boundary.
   - **Details**: `SwarmCluster.run_round()` skips hibernated agents via `_active_agents()`, but `SwarmCluster.evolve()` (`cluster.py:206-214`) forwards every `RewardSignal` directly to `self._manifold.evolve(...)` without filtering out signals whose `agent_id` is hibernated. Furthermore, `record_lifts()` (`cluster.py:220-225`) never calls `self._ray.kill()` on hibernated Ray actors (leaving them resident in memory and occupying `MAX_AGENTS = 1000` slots), and `scale_to(n)` (`cluster.py:131-138`) pops from the tail of `self._agents` unconditionally (potentially terminating active agents while retaining hibernated ones).
   - **Disposition**: **Fix now** (instance) | **Upstream lesson**: When a later story adds lifecycle state (hibernation) to a shared orchestrator (`SwarmCluster`), require cross-story interaction tests covering every existing orchestrator method (`run_round`, `evolve`, `scale_to`, `health`).

3. **[F-03] Cross-Epic Defect (1.3 × 3.5): Default `DistillationPipeline().run()` Fails Out of the Box**
   - **Sources**: `engine/swarm/distillation.py:267-281` (commit `27e3549`); `engine/modules/cosmic.py:32,40-58`; `tests/test_swarm_distillation.py:15-22`; `deferred-work.md` (`DW-8`); live runtime verification (`DistillationPipeline(cache_dir=td, epochs=5).run()` raised `DistillationError: teacher failed: No module named 'pennylane'`).
   - **Angle**: Behavior Check + Adversarial + Verification-Gap.
   - **Details**: Every test in `tests/test_swarm_distillation.py` injects a fake `Teacher`, so the default `teacher=None -> QuantumSidecar()` path is never exercised. Because `QuantumSidecar.distill_entropy()` calls `_lazy_load()` before checking `force_fallback` (tracked in `epic-1-retro-item-10`) and `DistillationPipeline` lacks a local-simulator fallback, running `DistillationPipeline().run()` in the repo's `.venv` fails immediately. Additionally, `QuantumSidecar._lazy_load()` hardcodes `wires=4`, so `qubits != 4` silently degrades or fails; and in `ExpertAgent.sample()`, calling `QuantumSidecar.distill_entropy()` emits a UDP `pulse(...)` before `_lazy_load()` raises `ImportError`, firing 1,000 UDP packets per round on a 1,000-agent cluster before falling back to `local_simulator`.
   - **Disposition**: **Fix now** (instance — coordinate with `epic-1-retro-item-10` and add a default-teacher contract test) | **Upstream lesson**: Never allow 100% of a pipeline's tests to inject mocked collaborators without at least one default-wiring smoke test.

4. **[F-04] Undeclared Required Dependency (`cryptography`) Breaks Clean Installs**
   - **Sources**: `engine/swarm/channel.py:19-22` (commit `0e60e1d`); `engine/swarm/__init__.py:4`; `engine/cli/commands/swarm_health.py:12`; `pyproject.toml:52-66`.
   - **Angle**: Architecture Delta + Adversarial + Packaging.
   - **Details**: `engine/swarm/channel.py` unconditionally imports `cryptography` at module import time (pulled in whenever `engine.swarm` or `./p4lottery swarm-health` is imported), yet `cryptography` is absent from `pyproject.toml` `dependencies` and all `[project.optional-dependencies]` groups. Clean installs outside the dev `.venv` fail with `ModuleNotFoundError: No module named 'cryptography'`.
   - **Disposition**: **Fix now** (instance) | **Upstream lesson**: Add `cryptography` to `pyproject.toml` and run all new package test suites in a clean CI virtual environment.

5. **[F-05] Incompatible Dual Forensic Ledgers (Story 3.4 vs Story 4.1)**
   - **Sources**: `engine/swarm/hibernation.py:24,46-58,117-137` (commit `c7e93ed`) vs `engine/modules/ledger.py:26,89-108` (Story 4.1); `deferred-work.md` (`DW-7`).
   - **Angle**: Architecture Delta + Adversarial + Spec-to-Implementation Reconciliation.
   - **Details**: Story 3.4 deferred Forensic Ledger integration to Story 4.1 (`DW-7`), writing unchained plain JSONL to `data/forensic_ledger.jsonl` via `JsonlLedger.append(dict)`. Story 4.1 then shipped `ForensicLedger` on DuckDB (`data/forensic_ledger.duckdb`) with hash-chained `capture()`/`verify()` and never adopted `JsonlLedger` or `agent_hibernated` events. Hibernation events therefore sit outside the tamper-evident ledger and are invisible to `ForensicLedger.verify()`.
   - **Disposition**: **Fix now** (instance: bridge `HibernationMonitor` to `ForensicLedger` or add a shared hash-chained audit-event adapter) | **Upstream lesson**: Cross-epic handoff items in `deferred-work.md` (like `DW-7`) must be surfaced as explicit inputs when planning the consuming story (4.1).

6. **[F-06] Zero CI Coverage for All Epic 3 Tests (55 Python Tests + 19 Expo Tests)**
   - **Sources**: `.github/workflows/ci.yml:47-54,95-97`; `tests/test_swarm_cluster.py`, `tests/test_swarm_manifold.py`, `tests/test_swarm_hibernation.py`, `tests/test_swarm_distillation.py`; `app/package.json:10-32`; `app/utils/__tests__/manifold-telemetry.test.ts:1`; `app/utils/__tests__/equalizer.test.ts:1,12-36`.
   - **Angle**: Verification-Gap + Pattern Divergence.
   - **Details**: `.github/workflows/ci.yml:97` runs a hardcoded 5-file `pytest` allowlist that excludes all four `tests/test_swarm_*.py` suites. On the frontend, `ci.yml:47` ignores `app/` entirely, `app/package.json` declares `"test": "jest"` while Epic 3 tests import `bun:test`, and `zustand` remains undeclared in `app/package.json` (`DW-5`), forcing `equalizer.test.ts:12-36` to mock `zustand` with an inline stub.
   - **Disposition**: **Fix now** (instance: wire `tests/test_swarm_*.py` into `.github/workflows/ci.yml`; align `app/` CI with `epic-2-retro-item-7`) | **Upstream lesson**: Replace hardcoded pytest file allowlists in CI with directory/marker discovery or require CI workflow updates in every story's Verification checklist.

### B. Edge-Case, Correctness & Code-Quality Findings

7. **[F-07] Out-of-Order UDP Telemetry Clobbers Equalizer Weights & `Infinity` Bypasses `rebalanceWeights` Guard**
   - **Sources**: `app/stores/useResonanceStore.ts:161-194`; `app/utils/equalizer.ts:28-41`; `app/components/TelemetryWaterfall.tsx:67-70,101-108` (commits `9e3afe7`, `d48a729`); `deferred-work.md:221`.
   - **Angle**: Adversarial + Edge-Case (Story 3.2 × Story 3.3 × Epic 2).
   - **Details**: `setManifoldState(weights, epoch)` neither rejects stale/out-of-order UDP epochs (`epoch <= state.manifoldEpoch`) nor coordinates with user slider overrides, so an incoming pulse silently overwrites `SwarmEqualizer` weights. Separately, `rebalanceWeights` (`equalizer.ts:38`) and `setEqualizerWeight` (`useResonanceStore.ts:163`) check `Number.isNaN(value)` instead of `!Number.isFinite(value)`, contradicting their JSDoc by clamping `±Infinity` to `1`/`0` instead of ignoring them; `setWeights` also merges partial weights without enforcing sum = 1.
   - **Disposition**: **Fix now** (instance) | **Upstream lesson**: Guard numeric boundary helpers with `Number.isFinite` by default and define explicit precedence between server telemetry updates and local user overrides.

8. **[F-08] Edge-Case & Lifecycle Defects Across `engine/swarm/` (`channel.py`, `manifold.py`, `cluster.py`, `hibernation.py`, `distillation.py`)**
   - **Sources**: `engine/swarm/channel.py:46-54,91,105-115`; `engine/swarm/manifold.py:143-172`; `engine/swarm/cluster.py:105-140`; `engine/swarm/hibernation.py:54,78-103,85`; `engine/swarm/distillation.py:41-50,185,196-207,241-265,297-327`.
   - **Angle**: Edge-Case + Adversarial.
   - **Details**:
     - `PQCChannel.open()` leaks `struct.error` on `counter >= 2**64` instead of raising `PQCChannelError`; `seal()` increments `_send_counters` before serialization/encryption succeeds.
     - `RiemannianState.evolve()` increments `epoch` and emits `MANIFOLD_STATE` with spurious `pi/2` consensus distance when orthant clamping restores `self._x` unchanged on a boundary; `applied` counts zero-lift signals whenever another signal moves the state.
     - `SwarmCluster.scale_to()` can be called before `start()`, mixing local agents into a later Ray backend; `start()` sets `self._started = True` before `scale_to(n)` succeeds.
     - `HibernationMonitor.record()` lacks a lock around `_windows`/`_hibernated` (despite `JsonlLedger` locking), and `json.dumps` lacks `allow_nan=False` (risking `-Infinity` JSON on float-sum overflow).
     - `signal_fidelity()` silently returns `0.0` on `NaN` inputs; `DistillationPipeline.__init__` accepts `bool` for `threshold`; `NumpyLSTMPolicy.load()` does not reject `NaN`/`Inf` weights; `DistillationPipeline.run()` executes CPU-bound NumPy BPTT synchronously on the asyncio event loop and saves non-atomically.
   - **Disposition**: **Defer** (batch into a single `engine/swarm/` hardening task alongside `[F-02]`/`[F-03]`) | **Upstream lesson**: Standardize `allow_nan=False`, `math.isfinite`, and `not isinstance(x, bool)` input guards across `engine/swarm/`.

9. **[F-09] Internal Duplication & Minor Pattern Divergence Across Epic 3 Modules**
   - **Sources**: `engine/swarm/cluster.py:35-38`, `engine/swarm/hibernation.py:37-43`, `engine/swarm/distillation.py:32-38` (and later `engine/modules/ledger.py:80-86`); `engine/swarm/manifold.py:75-82` vs `engine/swarm/hibernation.py:27-34`; `engine/cli/commands/swarm_health.py:38-46`; `engine/cli/main.py:164-167,1966-1973`.
   - **Angle**: Duplication Map + Pattern Divergence + God-Class / Size Check.
   - **Details**:
     - **Good news on size/architecture**: All 7 files in `engine/swarm/` are compact (32–342 lines, zero god-classes, clean acyclic imports), and Story 3.3 reduced `app/App.tsx` by `-59` net lines by extracting `SwarmEqualizer.tsx` (92 lines).
     - **Duplication**: `_pulse(message, level)` is duplicated 3 times inside `engine/swarm/` (with inconsistent exception handling: `cluster.py:35-38` omits `try/except` while `hibernation.py` and `distillation.py` swallow exceptions), and `_valid_lift()` is duplicated verbatim in `manifold.py:75-82` and `hibernation.py:27-34`.
     - **CLI divergence**: `swarm-health` omits `hibernated_agents` (added in Story 3.4), hardcodes `"active, key ..."` without checking `snap["pqc_active"]`, and is missing from `_get_help_panel()`'s `PANEL_SYSTEM` list (`engine/cli/main.py:164-167`).
   - **Disposition**: **Defer** (extract shared `engine/swarm/_common.py` helper and update `swarm-health` + help panel) | **Upstream lesson**: When a third module copies an internal helper (`_pulse`), extract it to a shared internal module instead of copy-pasting with diverging error handling.

10. **[F-10] Spec-to-Implementation & Story-Status Drift (`epics.md`, Story 3.1 artifacts, Simulated vs Production Claims)**
    - **Sources**: `_bmad-output/initiative-lottery-engine/archive-v6/epics.md:254-322`; `_bmad-output/implementation-artifacts/3-1-distributed-marl-swarm-orchestrator.md:3,18-24,43-51`; `spec-3-1-distributed-marl-swarm-orchestrator.md:5`; `engine/swarm/channel.py:1-9`; `engine/swarm/distillation.py:307-309`; `deferred-work.md` (`DW-1`, `DW-2`, `DW-4`, `DW-9`).
    - **Angle**: Spec-to-Implementation Reconciliation + Verification-Gap.
    - **Details**:
      - `epics.md:254-322` still specifies Ray RLlib (uninstalled; tested only with an in-process fake module without cloudpickle serialization), Amazon Braket cloud quantum training + `DistillationWaterfall` transfer (delivered as a pure-NumPy LSTM trained on i.i.d. noise against a constant marginal vector `dist`, disconnected from `DistillationWaterfall`), and PQC tunneling (delivered as a local AES-256-GCM simulation seam disconnected from `gateway/pqc_middleware.go`).
      - Both `3-1-distributed-marl-swarm-orchestrator.md:3` and `spec-3-1-distributed-marl-swarm-orchestrator.md:5` still read `status: ready-for-dev` despite `sprint-status.yaml:60` marking Story 3.1 `done`.
      - `DW-1` (no per-agent timeout in `_ray_collect` / `sample`), `DW-2` (`worker_memory_mb` reports driver RSS on Ray), `DW-4` (`SwarmEqualizer` `locationY` inside `ScrollView`), and `DW-9` (cached `.npz` lacks teacher provenance) remain open.
    - **Disposition**: **Fix now** (reconcile `epics.md` and Story 3.1 status headers to match simulation-seam reality) / **Defer** (`DW-1`, `DW-2`, `DW-4`, `DW-9` remain tracked in `deferred-work.md`) | **Upstream lesson**: Update story frontmatter/status in the same commit that marks `sprint-status.yaml` `done`, and explicitly record simulation-seam scope in `epics.md` when real cloud/cluster backends (Ray/Braket/ML-KEM) are deferred.

---

## Behavior verification

Runtime behavior was exercised end-to-end on `HEAD` in the local Linux environment:

1. **Epic 3 Python unit test suite**:
   - Command: `.venv/bin/python -m pytest tests/test_swarm_cluster.py tests/test_swarm_manifold.py tests/test_swarm_hibernation.py tests/test_swarm_distillation.py -v`
   - Observed: **55 passed, 0 failed** in `4.71s`.
2. **Epic 3 Expo unit test suite**:
   - Command: `cd app && bun test utils/__tests__/manifold-telemetry.test.ts utils/__tests__/equalizer.test.ts`
   - Observed: **19 passed, 0 failed** (`10,064 expect()` calls) in `73ms`; 10,000-ticket rescoring completed in `7.50ms` (budget: `< 100ms`).
3. **CLI end-to-end (`./p4lottery swarm-health`)**:
   - Commands: `./p4lottery swarm-health --agents 50 --rounds 2` and `./p4lottery swarm-health --agents 1000 --rounds 1`
   - Observed: Both succeeded on `local` backend with `0` failed agents (`50` agents: `63.4 MB`, `13,348.6 samples/sec`; `1,000` agents: `67.0 MB`, `10,343.8 samples/sec`, `PQC: active, key v1`).
4. **End-to-end Python lifecycle (3.1 + 3.2 + 3.4 + 3.5)**:
   - Started a 10-agent local `SwarmCluster`, ran round 1 (10 sealed envelopes, all `source='local_simulator'`, all opened cleanly via `cluster.open()`).
   - Fed 50 negative-lift `RewardSignal`s (`lift=-0.2`) for agent `0` via `record_lifts()`: agent `0` hibernated, 1 JSONL ledger line written, round 2 returned 9 envelopes, `health()` reported `active_agents=9, hibernated_agents=1`.
   - **Defect observed**: Feeding `RewardSignal(lift=5.0, preference=[0.97, 0.01, 0.01, 0.01], agent_id=0)` (from hibernated agent `0`) into `cluster.evolve()` returned `applied=1` and shifted `frequency` from `0.2500 -> 0.6712` (`[F-02]`).
   - **Defect observed**: Running `DistillationPipeline(cache_dir=td, epochs=5).run()` with the default `teacher=None` (`QuantumSidecar`) immediately raised `DistillationError: teacher failed: No module named 'pennylane'` (`[F-03]`).
5. **Cross-language Python → TypeScript `MANIFOLD_STATE` contract**:
   - Fed the exact `MANIFOLD_STATE {...}` JSON emitted by `cluster.manifold.snapshot()` into `app/utils/manifold-telemetry.ts:parseManifoldTelemetry()` via `bun -e`.
   - Observed: Parsed cleanly (`epoch: 1`, exact weights, `distanceToConsensus: 0.4365572702800586`).
6. **Not exercised (narrowed scope)**:
   - Live Ray RLlib multi-process cluster (`ray` not installed in `.venv`), real Amazon Braket QPU (`pennylane` not installed), and live React Native / WebGPU 60 FPS rendering + touch drag of `SwarmEqualizer` inside `ScrollView` (headless sandbox).

---

## Previous-retro follow-through

Prior retrospectives exist for Epic 2 (`epic-2-retro-2026-12-05.md`) and Epic 1 (`epic-1-retro-2026-12-05.md`), both run earlier on 2026-12-05. All 14 open `action_items` in `sprint-status.yaml` were checked against `HEAD`:

- `epic-2-retro-item-2-exempt-telemetry-and-upgrade-websocket-f`: **no evidence found** (`gateway/main.go:53,62` still mounts `middleware.Timeout(60s)` and `CacheMiddleware` globally before `/telemetry`, no `sync.RWMutex`) — proposed status: *(none — keep `open`)*.
- `epic-2-retro-item-3-redact-pii-parameters-in-basestrategy-su`: **no evidence found** (`app/App.tsx` still sends raw `full_name`/`birth_date` and retains `'Operator X'`) — proposed status: *(none — keep `open`)*.
- `epic-2-retro-item-4-gate-simulate_muon_strike_detailed-and-g`: **no evidence found** (`engine/strategies/__init__.py` has no chaos/muon opt-in flag) — proposed status: *(none — keep `open`)*.
- `epic-2-retro-item-5-fix-post-games-br-lotomania-suggest-http`: **no evidence found** (`app/utils/muon-strike.ts:24` still maps `'eu/euromillions'` without the Lotomania/API fixes) — proposed status: *(none — keep `open`)*.
- `epic-2-retro-item-6-reconcile-epics-md-stories-2-1-2-4-and-2`: **no evidence found** (`2-1-the-spatial-retina-riemannian-manifold.md:3` still reads `Status: ready-for-dev`) — proposed status: *(none — keep `open`)*.
- `epic-2-retro-item-7-enforce-boundary-verification-gate-befor`: **no evidence found** (`.github/workflows/ci.yml` still omits `go test` and `app/` `bun test`) — proposed status: *(none — keep `open`)*.
- `epic-1-retro-item-8-move-cachemiddleware-inside-the-authenti`: **no evidence found** (`gateway/main.go:62` still mounts `CacheMiddleware` before `r.Group` auth) — proposed status: *(none — keep `open`)*.
- `epic-1-retro-item-9-track-rotatedat-on-keypair-in-gateway-pq`: **no evidence found** (`gateway/pqc_middleware.go` has no `RotatedAt` field) — proposed status: *(none — keep `open`)*.
- `epic-1-retro-item-10-fix-quantumsidecar-distill_entropy-in-en`: **no evidence found** (`engine/modules/cosmic.py` still calls `_lazy_load()` before `force_fallback`) — proposed status: *(none — keep `open`)*. *(Directly blocks Epic 3's `[F-03]`!)*
- `epic-1-retro-item-11-fix-generateintentionalhash-in-app-utils`: **no evidence found** (`app/utils/sovereign-hash.ts` does not pass `outlen=32`) — proposed status: *(none — keep `open`)*.
- `epic-1-retro-item-12-close-httpx-client-in-environmentalservi`: **no evidence found** (`engine/modules/environment.py` still uses `datetime.utcnow()` and unclosed `httpx.Client`) — proposed status: *(none — keep `open`)*.
- `epic-1-retro-item-13-untrack-gateway-gateway-bin-10-mb-binary`: **no evidence found** (`git ls-files gateway/gateway-bin` still tracks the binary) — proposed status: *(none — keep `open`)*.
- `epic-1-retro-item-14-reconcile-epics-md-stories-1-1-1-3-and-s`: **no evidence found** (`epics.md` Stories 1.1–1.3 unchanged) — proposed status: *(none — keep `open`)*.
- `epic-1-retro-item-15-wire-tests-test_environment_mcp-py-and-t`: **no evidence found** (`.github/workflows/ci.yml` does not run `test_environment_mcp.py` or `test_cosmic_quantum.py`) — proposed status: *(none — keep `open`)*.

*(No `--set-action-status` transitions are proposed for Phase 5.)*

---

## Action items

All items below are **proposed** (not auto-applied) and awaiting human confirmation:

1. **[Remediation — Owner: Amelia]** Filter hibernated `agent_id`s out of `SwarmCluster.evolve()` in `engine/swarm/cluster.py`, kill hibernated Ray actors in `record_lifts()`, prefer evicting hibernated slots on `scale_to()` downscaling, and add a cross-story regression test (`[F-02]`).
2. **[Remediation — Owner: Amelia]** Add `cryptography` to `pyproject.toml` dependencies (`[F-04]`) and add a local-simulator fallback + default-teacher contract test in `engine/swarm/distillation.py` / `tests/test_swarm_distillation.py` (coordinated with `epic-1-retro-item-10`) so `DistillationPipeline().run()` works cleanly without `pennylane` (`[F-03]`).
3. **[Remediation — Owner: Amelia]** Bridge `HibernationMonitor` (`engine/swarm/hibernation.py`) to Epic 4's hash-chained `ForensicLedger` (`engine/modules/ledger.py`) so `agent_hibernated` events are tamper-evident and verified by `ForensicLedger.verify()` (`[F-05]`, `DW-7`).
4. **[Remediation — Owner: Amelia]** Guard `setManifoldState` against stale/out-of-order UDP epochs in `app/stores/useResonanceStore.ts`, switch `rebalanceWeights`/`setEqualizerWeight` to `!Number.isFinite(value)`, and batch `engine/swarm/` edge-case & `_pulse`/`_valid_lift` deduplication fixes (`[F-07]`, `[F-08]`, `[F-09]`).
5. **[CI / Verification — Owner: Murat]** Wire `tests/test_swarm_cluster.py`, `tests/test_swarm_manifold.py`, `tests/test_swarm_hibernation.py`, and `tests/test_swarm_distillation.py` into `.github/workflows/ci.yml`, plus add a Python→TS `MANIFOLD_STATE` contract test and a default-wiring smoke-test gate for future stories (`[F-06]`, `[F-03]`).
6. **[Spec Reconciliation — Owner: John]** Reconcile `epics.md:254-322` (Stories 3.1–3.5) and `3-1-distributed-marl-swarm-orchestrator.md` / `spec-3-1-distributed-marl-swarm-orchestrator.md` (`ready-for-dev -> done`) against as-built simulation seams, and decide whether to schedule an integration story wiring `engine/swarm/` producers/consumers + `consensusTickets` or formally scope Epic 3 as library primitives (`[F-01]`, `[F-10]`).

---

## Acceptance verdict

- **Verdict**: **`accepted-with-open-items`** *(human override by `oalsysd`; machine verdict was `rejected`)*
- **Criteria basis**: **`declared`** (`_bmad-output/initiative-lottery-engine/archive-v6/epics.md:254-322` and Story 3.1–3.5 specs)
- **Rationale**: All 5 stories are marked `done` (`pending_stories: []`), the isolated unit suites (55 Python, 19 Expo) and `./p4lottery swarm-health` CLI pass, and the human reviewer accepted the epic with open items while tracking all 6 remediation, CI, and spec-reconciliation action items in `sprint-status.yaml`. The machine verdict was `rejected` due to the unresolved cross-boundary defects verified in live execution and source inspection:
  1. **Zero end-to-end wiring (`[F-01]`)**: No runtime producer feeds out-of-sample `RewardSignal`s into `evolve()`/`record_lifts()`, no producer populates `consensusTickets` for `SwarmEqualizer`, and no consumer loads `NumpyLSTMPolicy`.
  2. **Broken Story 3.2 × 3.4 boundary (`[F-02]`)**: Hibernated agents still mutate the shared Riemannian manifold via `SwarmCluster.evolve()`.
  3. **Broken default Story 3.5 path (`[F-03]`)**: `DistillationPipeline().run()` crashes immediately with `DistillationError: teacher failed: No module named 'pennylane'` without an injected fake teacher.
  4. **Packaging & ledger & CI gaps (`[F-04]`, `[F-05]`, `[F-06]`)**: `cryptography` is undeclared in `pyproject.toml`, hibernation writes to an unchained JSONL file disconnected from `ForensicLedger`, and 0 of 74 Epic 3 tests run in CI.

---

## Open questions

1. **Product scope for `[F-01]` (Orphaned Brain)**: Given the pivot to the Web PWA Observatory (Epics 6–9), decide during Action Item 6 whether to schedule a dedicated integration story wiring `engine/swarm/` into `engine/strategies/` + `app/App.tsx` (`consensusTickets`) or formally scope Epic 3 in `epics.md` as standalone experimental/library primitives.
