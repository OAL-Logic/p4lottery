---
id: SPEC-epic-5-remediation
status: consolidated-into-epic-12
consolidated_into: ../../../archive-v6/epics.md#epic-12-epics-36-retrospective-remediation
companions:
  - remediation-map.md
sources:
  - ../../epic-prophet-synthesis/epic-prophet-synthesis-retrospective.md
---

> **Consolidated into Epic 12 (`2026-12-05`, SCP-2026-12-05).** **Epic 12** (`Stories 12.3`, `12.4`, and `12.6` in `_bmad-output/initiative-lottery-engine/archive-v6/epics.md` and `sprint-status.yaml`) is the sole active tracking and scheduling unit for these fixes. This SPEC and `remediation-map.md` remain as technical reference companions. Note: the duplicate legacy v10 stub `5-1-modular-test-factory-kgv-baselines.md` mentioned in `CAP-6` was already removed in commit `e5f0da5`.

# Epic 5 Remediation: Prophet Synthesis

## Why

Epic 5 (`5-1` through `5-5`) closed as **`rejected`** in its retrospective (`epic-5-retro-2026-12-05.md`) because multiple declared acceptance criteria are unmet and blocking runtime defects stand in `main`: dead structural-distribution scoring in `ExpectedValueStrategy`, missing-number `IndexError` and off-by-one inference windows in the ML/deep strategies, a 1,000,000× jackpot scaling bug producing fabricated `+EV` verdicts in the desktop studio, a Go UDP buffer slice data race, cross-thread Qt/asyncio shutdown crashes, and zero CI coverage with tests that overwrite production model caches. Fixing these defects restores mathematical honesty, cross-archetype reliability, and repeatable verification across the shared engine and local desktop studio.

## Capabilities

- **CAP-1**
  - **intent:** System scores lottery numbers in `ExpectedValueStrategy` using all five historical structural value distributions (parity, magnitude, sum, span, sequence) while handling empty histories safely.
  - **success:** Perturbing any of the five structural distributions changes normalized `[0.0, 1.0]` output scores; empty draw history returns a safe fallback without raising `ZeroDivisionError`; tests pass across `br/mega-sena`, `br/lotofacil`, `us/powerball`, and `br/lotomania`.

- **CAP-2**
  - **intent:** System trains, caches, and scores `RegressorHubStrategy` and `LSTMCRFStrategy` across the full rule-defined number pool using the latest draw window (including the most recent draw) without polluting production caches during tests.
  - **success:** Sparse histories missing one or more pool numbers score cleanly with zero `IndexError` or index misalignment; inference includes `df.iloc[-1]`; cached models resolve via portable `DATA_DIR`; strategy tests isolate persistence in temporary directories and leave `data/model_cache/` untouched.

- **CAP-3**
  - **intent:** Desktop Expected Value view integrates `ExpectedValueStrategy` alongside mathematically honest expected value, jackpot scaling, and game-specific odds derived from active adapter rules and shared engine contracts.
  - **success:** Default `br/lotofacil` view renders accurate jackpot units and adapter-derived odds (no `$5T` inflation or fabricated `PLAY (+EV)` verdict), and displays `ExpectedValueStrategy` structural scores backed by real draw data.

- **CAP-4**
  - **intent:** Desktop client operates as a local-only studio by default with opt-in Go Gateway telemetry, thread-safe shutdown, escaped semantic log rendering, and race-free Go `TelemetryHub` UDP-to-WebSocket broadcasting.
  - **success:** Desktop launches and closes cleanly without starting a background WebSocket loop unless opted in; when enabled, stopping the telemetry worker terminates cleanly across threads with zero `SIGABRT`; log console escapes HTML and styles `DECOHERENCE` and `SUCCESS` tags; Go `TelemetryHub` copies UDP payloads before broadcast, handles client close frames, and passes a multi-packet `go test -race` burst test.

- **CAP-5**
  - **intent:** Automated test suites verify Epic 5 strategy math, telemetry transport, and offscreen Qt behavior reliably in CI without segfaults, aborts, or tautological mocks.
  - **success:** Offscreen Qt suite passes without `SIGSEGV` (`exit 139`) or `SIGABRT` (`exit 134`); gateway contract test exercises real client/contract parsing rather than a static dict literal; non-heavy Epic 5 Python tests and `go test -race` execute in CI.

- **CAP-6**
  - **intent:** Epic 5 specifications and implementation artifacts accurately reflect as-built local-only desktop scope, measurable acceptance criteria, and unique story identifiers.
  - **success:** `epics.md` Stories 5.1–5.5 ACs match verified scope (removing unbenchmarked claims and documenting local-only desktop telemetry); duplicate `5-1-modular-test-factory-kgv-baselines.md` is archived or renamed so `5-1-*` resolves unambiguously.

## Constraints

- Every strategy change must satisfy Global Game Compatibility across at least three archetypes (`br/mega-sena` 6/60, `br/lotofacil` 15/25, `us/powerball` 5/69+1/26) plus zero-indexed `br/lotomania` 00–99.
- Persistence and model-cache tests must isolate writes in `tmp_path` and never modify tracked or local `data/model_cache/` artifacts.
- Desktop EV calculations must bind to `DrawRules` and shared `engine/modules/` contracts — hardcoded odds divisors and unverified `+EV` claims are forbidden (Radical Math Honesty).
- Go `TelemetryHub` remediation (`F-04`) must coordinate with `epic-2-retro-item-2` / Story 11.2 so `/telemetry` router middleware fixes and buffer-copy fixes land cleanly without conflicting changes.
- All modified files, tests, and docs must pass `python3 scripts/check_no_pii.py`.

## Non-goals

- Consolidating `desktop/src/` dual `ThemeManager`s, decomposing `desktop/src/main.py` (1,367 LOC), or relocating `prototype_*.py` files (`F-08` is explicitly deferred).
- Requiring a running Go Gateway process for normal local desktop studio operation (`Q2`).
- Introducing new ML/deep learning model architectures or hyperparameter-tuning frameworks beyond reconciling AC 5.3.
- Expanding Epic 11's story list automatically within this spec (`Q4`).

## Success signal

- Running the Epic 5 Python strategy, telemetry, offscreen Qt, and Go `-race` suites exits `0` with zero crashes, zero `data/model_cache/` mutations, and CI green on all wired Epic 5 checks; default `ExpectedValueTab` renders realistic adapter-derived odds; and `ExpectedValueStrategy` perturbation tests prove all five structural distributions influence output scores.
