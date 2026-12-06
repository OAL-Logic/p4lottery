---
epic: 2
date: 2026-12-05
verdict: rejected
criteria: declared
headless: false
---

# Epic 2 Retrospective: The Oracle's Retina (Spatial Visualization)

## Epic summary

- **Epic**: Epic 2 — The Oracle's Retina (Spatial Visualization) (`FR3`, `FR5`, `NFR6`, `UX-DR1`, `UX-DR3`, `UX-DR5`, `UX-DR7`)
- **Stories completed**: 4 of 4 marked `done` in working-tree `_bmad-output/initiative-lottery-engine/archive-v6/sprint-status.yaml` (`pending_stories: []`, verified via `sprint_status.py detect-epic --epic 2`):
  - `2-1-the-spatial-retina-riemannian-manifold` (`done` in `sprint-status.yaml:53`; story file header still reads `Status: ready-for-dev` with 0/6 tasks checked and empty Dev Agent Record)
  - `2-2-the-resonance-intersection-sigil` (`done`; closed 2026-12-05 in `544dd40` without formal code review)
  - `2-3-the-distillation-waterfall-ui` (`done`; closed 2026-12-05 in `544dd40` without formal code review)
  - `2-4-muon-strike-simulation-cosmic-ray` (`done` in uncommitted working-tree `sprint-status.yaml:56`; still `review` at `HEAD` `544dd40`; 14 review patches + tests exist only in uncommitted working tree)
- **Parent epic status**: `epic-2` remains `in-progress` in `sprint-status.yaml:52`.
- **Diff range and git evidence**:
  - **Root squash limitation**: Stories 2.1, 2.2, 2.3, and the initial implementation of 2.4 were squashed into the repository's root commit `590e349` (`Initial commit: Refactored engine without private info`), which has no parent (`590e349^`). Per-story initial commit diffs do not exist in git history.
  - **Committed post-root range (`590e349..HEAD`)**: Measured via `git_evidence.py --range 590e349..HEAD --stories 2-1,2-2,2-3,2-4`: `311` commits, `4` merges (`4` measured), `1` commit attributed to Epic 2 (`544dd40`, attributed to `2-2` and `2-3`). Later epics (3.2 `9e3afe7`, 3.3 `d48a729`, DailyRitual `23d85c0`, 4.2 `60e1763`, 4.3 `3b9c44e`, 4.4 `fc34c80`) modified Epic 2's Expo files (`app/App.tsx`, `app/components/SpatialRetina.tsx`, `app/components/TelemetryWaterfall.tsx`, `app/stores/useResonanceStore.ts`).
  - **Uncommitted working-tree diff (`HEAD..WORKTREE`)**: Story 2.4's review remediation and tracking updates span 11 modified tracked files (`+766 / -285` lines) plus 3 untracked files (`app/utils/muon-strike.ts`, `app/utils/__tests__/muon-strike.test.ts`, `app/utils/__tests__/muon-strike-store.test.ts`).
- **Evidence inventory**:
  - **Available**:
    - Epic spec with declared acceptance criteria: `_bmad-output/initiative-lottery-engine/archive-v6/epics.md:125-127,198-253`
    - Planning docs: `_bmad-output/initiative-lottery-engine/architecture-lottery-engine-2026-11-27/architecture-v11-1-prophet-synthesis.md`, `prd.md`, `ux-design-specification.md` (superseded 2026-11-27 by root `DESIGN.md` / `EXPERIENCE.md`)
    - Story files: `2-1-the-spatial-retina-riemannian-manifold.md`, `2-2-the-resonance-intersection-sigil.md`, `2-3-the-distillation-waterfall-ui.md`, `2-4-muon-strike-simulation-cosmic-ray.md`
    - Sprint status & deferred ledger: `sprint-status.yaml`, `deferred-work.md`
    - Source code, tests, CI config, and live runtime execution across Python (`engine/`), Go (`gateway/`), Expo (`app/`), and OpenTUI (`tui/`)
  - **Missing / Narrowed**:
    - **Previous retrospective**: None exists (`epic-1-retrospective: optional`; no `action_items` in `sprint-status.yaml`).
    - **Per-story initial git history**: Squashed into root commit `590e349`; aggregate views and review lenses inspected the full current Epic 2 surface plus `590e349..HEAD` and `HEAD..WORKTREE`.
    - **Session logs**: `docs/sessions/gemini-session-2026-05-23.md` covers v10.0 and `tui/src/components/SpatialRetina.ts`, but no session transcripts exist for the v11.0 Expo Epic 2 coding sessions (2.1–2.4). Process-lesson analysis from raw session transcripts was skipped and narrowed to artifact/review records (`2-2`, `2-3`, `2-4`, `deferred-work.md`, `544dd40`).
    - **Dependency-graph tooling**: No language-native graph tool (`madge`/`pydeps`) was run; import graphs were derived deterministically from source imports via Python script.
    - **Browser/GPU 60 FPS telemetry**: Headless Linux sandbox cannot render live WebGL/WebGPU frames or measure 60 FPS on 100k instanced nodes; runtime behavior was verified on backend API, Go gateway, Python/Bun tests, and cross-language JSON contracts.

---

## Findings

All findings below were verified against primary sources (files, commits, and live execution outputs). Each carries an instance disposition (`fix now` / `defer` / `accept as-is`) and an upstream process lesson.

### A. Blocking & Critical Cross-Boundary Defects (Runtime, CI, Privacy, Delivery)

1. **[F-01] Live Go Gateway breaks Story 2.3 WebSocket `/telemetry` with HTTP 501 (and 60s timeout + map race)**
   - **Sources**: `gateway/main.go:53,62,69-74,162-216`, `gateway/telemetry_hub.go:38-45`, `gateway/telemetry_hub_test.go:24-26`; live test against built gateway binary returned `HTTP 501`: `Telemetry subscribe error: failed to accept WebSocket connection: http.ResponseWriter does not implement http.Hijacker`.
   - **Angle**: Behavior Check + Adversarial + Edge-Case + Verification-Gap + Architecture Delta.
   - **Details**: `CacheMiddleware` is mounted globally before `GET /telemetry` and only exempts `r.URL.Path == "/health"`, wrapping `w` in `*responseRecorder` (which omits `Hijack()` and `Unwrap()`). `middleware.Timeout(60s)` also cancels long-lived WebSocket contexts, and package-global `cache` map has no mutex. `go test ./...` passed because `telemetry_hub_test.go` mounts `hub.Subscribe` directly on a bare `httptest.NewServer` bypassing `main.go`'s router.
   - **Disposition**: **Fix now** (instance) | **Upstream lesson**: Integration tests for gateway endpoints must mount the real router + middleware stack (`go test -race`) and run in CI.

2. **[F-02] Uncommitted Story 2.4 work + guaranteed GitHub Actions CI failure (missing `fastapi` extra)**
   - **Sources**: `git status --short` (11 modified tracked files + 3 untracked Story 2.4 files); `.github/workflows/ci.yml:90,97`; `pyproject.toml:52-91`; `tests/test_cosmic.py:276-313`.
   - **Angle**: Evidence Gathering + Verification-Gap.
   - **Details**: All 14 Story 2.4 review patches and `sprint-status.yaml` (`review -> done`) are uncommitted in the working tree. Worse, the uncommitted `.github/workflows/ci.yml:97` adds `tests/test_cosmic.py` (which imports `fastapi.testclient.TestClient`) while line `90` installs only `pip install -e ".[ml]"` (`fastapi` is only under `[project.optional-dependencies].api`). Pushing the working tree as-is will fail `governance-and-tests` with `ModuleNotFoundError: No module named 'fastapi'`.
   - **Disposition**: **Fix now** (instance) | **Upstream lesson**: Require clean-venv CI install verification (`pip install -e ".[ml,api]"`) whenever adding tests to `.github/workflows/ci.yml`, and never mark a story `done` before committing its changes.

3. **[F-03] Raw PII (`full_name`, `birth_date`) transmitted in plaintext and echoed back unredacted in API metadata**
   - **Sources**: `app/App.tsx:101,123-140,165,357-363`; `engine/api/models.py:32-45`; `engine/strategies/__init__.py:548-560,601`; `AGENTS.md` (No-PII Policy); `epics.md:185-196` (Story 1.4).
   - **Angle**: Adversarial + Edge-Case + Pattern Divergence.
   - **Details**: `App.tsx:123-124` claims only the local BLAKE2b fingerprint is sent, yet lines `138-139` send raw `full_name` and `birth_date` in the POST body while `SuggestionRequest` silently drops `intentional_hash`. `BaseStrategy.suggest()` then introspects `__init__` attributes and copies `self.full_name` and `self.birth_date` unredacted into `result.metadata["parameters"]`, which `App.tsx:360-362` displays verbatim (and any JSON/MD consumer inherits). `App.tsx` also uses unapproved fallback name `'Operator X'` instead of `"GEMINI ENGINE"`.
   - **Disposition**: **Fix now** (instance) | **Upstream lesson**: Enforce a centralized PII redaction allowlist/denylist in `BaseStrategy.suggest` metadata serialization and add an API contract test verifying raw PII never appears in `SuggestionResponse.metadata`.

4. **[F-04] `BaseStrategy.suggest` injects Muon Strikes and live Solar Kp I/O unconditionally on all strategies**
   - **Sources**: `engine/strategies/__init__.py:440-445,488-496`; `engine/strategies/fun/kabbalistic.py:436-446`; `epics.md:249` ("Given a ticket generation sequence in Chaos Mode").
   - **Angle**: Adversarial + Spec-to-Implementation Reconciliation.
   - **Details**: `simulate_muon_strike_detailed` and `get_solar_kp()` run on every unseeded `BaseStrategy.suggest()` call — including deterministic Nerd Mode strategies and historical backtests — mutating ~0.5%–1.1% of tickets and blocking the FastAPI async event loop on live HTTP I/O (`EnvironmentalService.get_jitter`). Conversely, `KabbalisticStrategy.suggest()` always injects a deterministic seed, causing `BaseStrategy.suggest:442` to pin `solar_kp = 3.0` and permanently disable live Kp boosting in Chaos Mode.
   - **Disposition**: **Fix now** (instance) | **Upstream lesson**: Gate esoteric/chaos side-effects (`muon_strike`, live Kp fetch) behind an explicit opt-in flag (`chaos=True` / `enable_muon=True`) rather than hooking them globally inside `BaseStrategy.suggest`.

5. **[F-05] `app/` dependency, test harness, and CI blind spots (broken `bun test`, missing `zustand`, zero CI for `app/`/`tui/`/`gateway/`)**
   - **Sources**: `app/package.json:5-32`; `app/jest.config.js:1-5`; `app/stores/useResonanceStore.ts:1`; `app/utils/__tests__/*.test.ts` (10 files import `bun:test`, 1 uses Jest globals); `.github/workflows/ci.yml:47,68-155`; `tui/package.json:9`; live `cd app && bun test` (`73 pass, 1 fail: Cannot find package 'blakejs'`) and `npx jest` (`jest: not found`).
   - **Angle**: Architecture Delta + Pattern Divergence + Verification-Gap + Behavior Check.
   - **Details**: `zustand` is imported by `useResonanceStore.ts` but absent from `app/package.json`, and `app/node_modules/{zustand,blakejs,expo}` are incomplete, forcing 4 duplicated 22-line `mock.module('zustand', ...)` blocks in tests and breaking `sovereign-hash.test.ts`. Neither `app/`, `tui/`, nor `gateway/` runs in `.github/workflows/ci.yml`.
   - **Disposition**: **Fix now** (instance) | **Upstream lesson**: Every workspace (`app/`, `tui/`, `gateway/`) that receives BMAD stories must declare all direct dependencies, standardize on one test runner, and have a CI job before stories close.

### B. Spec-to-Implementation Reconciliation & Missing Platform Parity

6. **[F-06] Major unreconciled spec pivots between `epics.md` and Story 2.1 / 2.2 / 2.3 implementations**
   - **Sources**: `_bmad-output/initiative-lottery-engine/archive-v6/epics.md:198-253`; `2-1-the-spatial-retina-riemannian-manifold.md:3,13-26,37-39,52-56`; `2-2-the-resonance-intersection-sigil.md:9-23,44,96-98`; `2-3-the-distillation-waterfall-ui.md:9-27,97,114-116`; `app/components/SpatialRetina.tsx:11-151,488-498`; `app/components/TelemetryWaterfall.tsx:169-180,351`; `tui/src/components/SpatialRetina.ts:1-63`; `desktop/` (zero `SpatialRetina`, Qt WebEngine excluded in `ea0ac1c`).
   - **Angle**: Spec-to-Implementation Reconciliation + Edge-Case Claim Audit.
   - **Details**:
     - **Story 2.1**: Story file still reads `Status: ready-for-dev` with 0/6 tasks checked and empty Dev Agent Record while `sprint-status.yaml` marks it `done`. Implemented with WebGL `<shaderMaterial>` + GLSL instead of WebGPU + TSL (AC 2.1.1); renders a 4-weight trig sphere rather than historical cluster data (AC 2.1.2); OpenTUI `tui/src/components/SpatialRetina.ts` is a static 60-node Dodecahedron with no `hjkl` controls, no Riemannian surface, no swarm sync, and `tui/src/lib/Bridge.ts` is unused and lacks `X-API-KEY`; Desktop PySide6 reuse was never implemented.
     - **Story 2.2**: `epics.md` specifies `ResonanceSigil` (Matrix Green glow + mobile haptic pulse); Story 2.2 pivoted to Kabbalistic Gold/Red shader highlights, checked `[x]` for integration tests (`2-2:44`) despite zero tests existing, and was closed in `544dd40` without code review.
     - **Story 2.3**: `epics.md` specifies a cascading hex-bit waterfall crystallizing into 3D manifold nodes; Story 2.3 pivoted to a text log console (`TelemetryWaterfall.tsx`), uses `#050505` instead of AC 2.3.3 `#0B0C10`, mocks at 2.5 logs/sec (`400ms`) rather than the claimed 50 logs/sec, has zero tests, and was closed in `544dd40` without code review.
   - **Disposition**: **Fix now (Spec reconciliation proposal)** for `epics.md` / `2-1` status / TUI & Desktop scope decisions | **Upstream lesson**: When a story pivots away from `epics.md` ACs or drops a target platform (TUI/Desktop/WebGPU), update `epics.md` in the same PR and never close `review` stories without verifying claimed test checkboxes.

7. **[F-07] Global Game Compatibility violations across `app/` and backend `br/lotomania` HTTP 500**
   - **Sources**: `app/App.tsx:266-282,347-355,530-535`; `app/utils/muon-strike.ts:15-31,89-92`; `engine/api/models.py:47-51`; `engine/api/main.py:173-178`; `tui/src/components/SpatialRetina.ts:34-36`; `data/registry.yaml:76` (`eu/euro-millions`); live `POST /games/br/lotomania/suggest` returned `HTTP 500 {"detail":"index 20 is out of bounds for axis 1 with size 20"}`.
   - **Angle**: Adversarial + Duplication Map + Pattern Divergence + Behavior Check.
   - **Details**: `App.tsx` hardcodes 3 lottery pills (`br/mega-sena`, `br/lotofacil`, `us/powerball`) ignoring fetched `/games`, omits `flexWrap: 'wrap'` on ticket balls (overflows 15/50-ball games), and `SuggestionResponse` omits `result.bonus_tickets` (silently dropping Powerball bonus balls). `muon-strike.ts` hardcodes 9 games with slug typo `'eu/euromillions'` (registry slug is `'eu/euro-millions'`) and emits a no-op strike on full pools. `POST /games/br/lotomania/suggest` crashes with HTTP 500.
   - **Disposition**: **Fix now** (for Lotomania 500, `eu/euro-millions` typo, `bonus_tickets`, full-pool guard) / **Defer** (for wiring dynamic `/games` selector & `DrawRules` API fetch into `app/`) | **Upstream lesson**: Validate every client feature against the 3+ archetype test bar (`br/mega-sena`, `br/lotofacil`, `us/powerball`, `br/lotomania`) via API contract tests.

8. **[F-08] Retired "Forensic Neon" UX contract across all of `app/` and `tui/`**
   - **Sources**: `EXPERIENCE.md:151` (explicitly rejects Forensic Neon dark-terminal framing); `DESIGN.md:9-62`; `ux-design-specification.md:15-16` (superseded 2026-11-27); `app/App.tsx:400-679`, `app/components/SpatialRetina.tsx:107-126`, `app/components/TelemetryWaterfall.tsx:217-229,346-503`.
   - **Angle**: Pattern Divergence.
   - **Details**: All Epic 2 UI surfaces use the superseded Forensic Neon palette with no Light/Dark token support, no `prefers-reduced-motion`, and no accessibility roles/labels.
   - **Disposition**: **Accept as-is** (historical v11.0 Expo/TUI surface superseded by the Web Observatory PWA in Epics 6–9; record so future retros stop re-flagging unless `app/` is revived).

### C. Code Quality, Cross-Story Interactions & Edge Cases (Expo + Engine)

9. **[F-09] `SpatialRetina` native crash (`window.addEventListener`), frustum-culling disappearance, GPU leaks, and Story 2.2/2.4 logic gaps**
   - **Sources**: `app/components/SpatialRetina.tsx:11-29,164,225-248,262-292,328-344,351-366,421-457,488-498`.
   - **Angle**: Adversarial + Edge-Case + God-Class Growth.
   - **Details**:
     - Unconditional `window.addEventListener('keydown')` crashes React Native iOS/Android and rotates the manifold while typing `h`/`j`/`k`/`l` in `TextInput`.
     - `<instancedMesh>` inherits `BoxGeometry(0.1)`'s tiny bounding sphere without `frustumCulled={false}`, making the 100k-node sphere vanish when origin pans out of view.
     - `baseGeom`, `instGeom`, `ringGeometries`, and `lineMaterial` are never `.dispose()`d; `ManifoldShader.uniforms` is a mutable module singleton.
     - Story 2.2 highlights ignore store `arcanos` (`line 164` unused) and `(i % 9) + 1` can never match Master Numbers `11` or `22`.
     - `lastStrikeCountRef` initializes to `0` (replays stale strike on remount); geodesic rings ignore muon shockwave displacement; Forensic Replay `uFade=0` hides active shockwaves.
   - **Disposition**: **Fix now** (native `window` guard + input target check + `frustumCulled={false}` + GPU dispose) / **Defer** (Master Numbers/arcanos mapping, shockwave ring sync, extracting shader & effects out of the 519-line component).

10. **[F-10] Muon Strike cross-story contract edge cases (XOR banner fidelity, console logging, parser & pause gaps)**
    - **Sources**: `engine/modules/cosmic.py:168-197`; `app/App.tsx:117-182,157-161,347-363`; `app/utils/muon-strike.ts:29-31,135-176,224,244-281`; `app/components/TelemetryWaterfall.tsx:67-150,186-252,315,421-430`; `app/stores/useResonanceStore.ts:183-194,215-224`.
    - **Angle**: Adversarial + Edge-Case.
    - **Details**:
      - `simulate_muon_strike_detailed` records pre-collision `bit_mask` as `bit_flip_value` even after clamping/collision resolution changes `new_val`, making `[VAL ^ Y]` disagree with the mutated ball on dense games.
      - Real `/suggest` strikes in `App.tsx:158-161` do not push a `DECOHERENCE` log into `TelemetryWaterfall`, whereas simulated strikes while `isTelemetryPaused=true` are silently dropped by `addTelemetryLog`.
      - `TelemetryWaterfall`: toggling pause disconnects WS (dropping `MANIFOLD_STATE`) and leaves `isConnecting` stuck `true`; missing/non-string WS `level` crashes `renderItem`; `formatTimestamp` renders `"Invalid"` on bad dates; auto-scroll `setTimeout` is uncleaned; dead styles `btnStrike`/`btnTextStrike` remain (`lines 421-430`).
      - `muon-strike.ts`: fallback parser accepts `tickets: [[]]`, ignores `ticket_index` for `count > 1`, uses post-sort `mutatedIndex` against pre-sort `originalTicket` when `original_value` is absent, and `getGameTicketRules` lacks `hasOwnProperty` guard.
      - `App.tsx`: no request-sequence / `AbortController` guard when switching modes/games mid-fetch; un-selected `useResonanceStore()` re-renders `<Canvas>` on every telemetry log.
    - **Disposition**: **Defer** (tracked with exact file:line pointers in `deferred-work.md` / action items; Story 2.4 already fixed the 14 high-severity bugs and passes core unit/contract tests).

11. **[F-11] Verification gaps on `BaseStrategy.suggest` muon wiring, Story 2.2/2.3/component tests, and `QuantumSidecar` broken tests**
    - **Sources**: `tests/test_cosmic.py:176-313`; `tests/test_cosmic_quantum.py:1-25` (2/3 failing with `ModuleNotFoundError: pennylane`); `engine/modules/cosmic.py:26-78`; `tests/test_kabbalistic.py:1-91` (never calls `suggest()`, excluded from CI); `app/components/__tests__/` (empty).
    - **Angle**: Verification-Gap + Behavior Check.
    - **Details**: Every `BaseStrategy.suggest` test in `tests/test_cosmic.py` stubs out `simulate_muon_strike_detailed`, leaving `allowed_pool`, `protected_keys`, and unseeded `get_solar_kp()` hoisting unverified at the call boundary. Zero tests exist for Story 2.2 (`KabbalisticStrategy.suggest` + store/shader), Story 2.3 (`TelemetryWaterfall` + telemetry store slice), or any `app/` component. `QuantumSidecar.distill_entropy` still crashes on `force_fallback=True` before reaching `try/except` (previously deferred from Story 1.3).
    - **Disposition**: **Fix now** (unmocked `BaseStrategy.suggest` muon boundary test + `test_kabbalistic.py` in CI) / **Defer** (component test harness for `app/`, `QuantumSidecar` Story 1.3 fix already tracked in `deferred-work.md`).

12. **[F-12] God-file accumulation and cross-file duplication across `app/` and `engine/strategies/__init__.py`**
    - **Sources**: `app/App.tsx` (679 lines, 9 responsibilities), `app/components/SpatialRetina.tsx` (519 lines, 138-line `useFrame` across 6 feature layers), `app/components/TelemetryWaterfall.tsx` (503 lines), `app/stores/useResonanceStore.ts` (231 lines, +70% growth across 6 unrelated domains), `engine/strategies/__init__.py` (889 lines, 348-line `suggest()`). Duplication: Fibonacci sphere math (3×), Riemannian curvature formula (3×), Arcano sets (2×), XOR bit-flip logic (2×), Zustand test mock (4×).
    - **Angle**: God-Class / Size Growth + Duplication Map.
    - **Disposition**: **Defer** (architectural hygiene refactor if/when Expo `app/` is scheduled for active evolution; consolidate shared Zustand test helper during F-05 fix).

---

## Behavior verification

Runtime verification was exercised directly on 2026-12-05 (sandboxed, no external network):

| Check | Command / Target | Observed Result |
|---|---|---|
| **Python cosmic tests** | `pytest tests/test_cosmic.py tests/test_cosmic_quantum.py -v` | `test_cosmic.py`: **15/15 passed**. `test_cosmic_quantum.py`: **1 passed, 2 failed** (`ModuleNotFoundError: No module named 'pennylane'` in `QuantumSidecar._lazy_load()` before `force_fallback`). |
| **Python kabbalistic & API tests** | `pytest tests/test_kabbalistic.py tests/test_api_and_integration.py tests/test_api_games_list.py -v` | **62/62 passed**. |
| **No-PII repo guardrail** | `python3 scripts/check_no_pii.py` | **PASSED** (exit 0). |
| **FastAPI Chaos/Nerd/Games live calls** | `TestClient(engine.api.main.app)` with exact `App.tsx` payloads | `POST /games/br/mega-sena/suggest` (`kabbalistic`): **HTTP 200**, all 7 metadata keys present (`kabbalistic_profile`, `kabbalistic_triangle`, `arcanos`, `current_arcano`, `negative_sequences`, `karmic_lessons`, `karmic_debts`); `metadata.parameters` echoed raw `full_name`/`birth_date`. `POST` (`weighted`): **HTTP 200**. `GET /games`: **HTTP 200** (list of registry games). |
| **End-to-end Python -> TS Muon Strike contract** | FastAPI `POST /games/{game}/suggest` (forced strike) piped into `bun` (`parseMuonStrikeFromSuggestResponse`, `formatMuonStrikeBanner`, `muonStrikeOrigin`) | `br/mega-sena`: **HTTP 200**, `ok: true`, valid banner & origin. `br/lotofacil`: **HTTP 200**, `ok: true`, 15-ball ticket. `us/powerball`: **HTTP 200**, `ok: true`, 5-ball ticket (no `bonus_tickets` field in response). **`br/lotomania`: HTTP 500** (`index 20 is out of bounds for axis 1 with size 20`). |
| **Go Gateway unit tests** | `cd gateway && go test -v ./...` | **PASS** (`TestTelemetryHub/UDPtoWS`, PQC, crypto rotation). |
| **Go Gateway live WebSocket `/telemetry`** | Built `gateway` binary on `:18089` + `bun` `new WebSocket('ws://127.0.0.1:18089/telemetry')` | **FAILED (HTTP 501)**: `Telemetry subscribe error: failed to accept WebSocket connection: http.ResponseWriter does not implement http.Hijacker`. Confirmed `CacheMiddleware` blocks all live `/telemetry` connections. |
| **Expo `app/` tests & typecheck** | `cd app && bun test`, `npx jest`, `tsc --noEmit` | `bun test`: **73 passed, 1 failed** (`sovereign-hash.test.ts`: `Cannot find package 'blakejs'`). `npx jest`: **failed** (`jest: not found`). `tsc`: failed (`app/node_modules/.bin` empty; missing `expo/tsconfig.base` and `@types/*`). |
| **OpenTUI `tui/` typecheck** | `cd tui && tsc --noEmit` | Failed (`tui/node_modules/.bin` empty; missing `@types/node`, `@types/three`). |

**Not exercised**: Live WebGL/WebGPU 60 FPS GPU rendering in a browser/device for `SpatialRetina` (100k nodes) and React Native mobile device rendering (unavailable in headless Linux sandbox).

---

## Previous-retro follow-through

No prior retrospective exists (`epic-1-retrospective` is `optional` in `sprint-status.yaml:50`, no `epic-*-retro-*.md` files exist under `_bmad-output/`, and `sprint-status.yaml` contains no `action_items` section yet). Nothing to follow through on.

---

## Team discussion (Phase 3)

Ran interactively via `bmad-party-mode` (`subagent` mode — 4 independent subagents: **Winston** 🏗️ System Architect, **Amelia** 💻 Senior Software Engineer, **John** 📋 Product Manager, **Murat** 🧪 Master Test Architect) seeded strictly with Phase 2 sourced findings.

- **Key architectural seam surfaced**: Winston and John challenged sinking maintenance cycles into legacy `app/` and `tui/` surfaces wearing the retired "Forensic Neon" design (`EXPERIENCE.md:151`, superseded 2026-11-27 by the Web Observatory PWA in Epics 6–9). The team converged on holding **`rejected`** with a clean boundary: fix the live shared-core blockers immediately (`ci.yml` `.[ml,api]`, `gateway/main.go` WebSocket HTTP 501 + timeout + cache race, `BaseStrategy.suggest` PII echo & unconditional muon/Kp mutation, `br/lotomania` HTTP 500 + `bonus_tickets`), while handling legacy `app/`/`tui/` gaps via explicit spec reconciliation/archival in `epics.md` (and deferring `app/`/`tui/` UI polish unless explicitly retained).
- **Minimum verification gate (Murat)**: Require one unmocked full-middleware boundary smoke test per runtime seam (real `chi` router for `/telemetry` + unmocked `BaseStrategy.suggest`) and clean-environment CI for every active runtime (`engine` extras + `gateway/`, plus `app/`/`tui/` only if retained after reconciliation).
- **User decision**: Confirmed by `oalsysd` on 2026-12-05 — verdict remains **`rejected`**, scoped to the 7 high-leverage action items below.

---

## Action items

All items below are **proposed** remediation, spec reconciliations, or process gates tracked in `sprint-status.yaml` (not auto-applied):

| # | Type | Action | Owner | Source Finding |
|---|---|---|---|---|
| 1 | Remediation | Fix `.github/workflows/ci.yml:90` (`pip install -e ".[ml,api]"`) so `tests/test_cosmic.py` passes on clean CI runners, and commit Story 2.4's pending working-tree remediation | Amelia | F-02 |
| 2 | Remediation | Exempt `/telemetry` and `Upgrade: websocket` from `CacheMiddleware` and `middleware.Timeout(60s)` in `gateway/main.go`, guard `cache` with `sync.RWMutex`, and add a router-level `go test -race` WebSocket test in CI | Amelia | F-01 |
| 3 | Remediation | Redact PII parameters (`full_name`, `birth_date`) in `BaseStrategy.suggest` (`engine/strategies/__init__.py:548-560`), stop transmitting raw PII from `app/App.tsx:138-139` (wire `intentional_hash`), and replace `'Operator X'` with `"GEMINI ENGINE"` | Amelia | F-03 |
| 4 | Remediation | Gate `simulate_muon_strike_detailed` and `get_solar_kp()` in `engine/strategies/__init__.py:440-496` behind an explicit chaos/muon flag and add unmocked `BaseStrategy.suggest` muon boundary tests in `tests/test_cosmic.py` | Amelia | F-04, F-11 |
| 5 | Remediation | Fix `POST /games/br/lotomania/suggest` HTTP 500, expose `bonus_tickets` on `SuggestionResponse`, and fix `'eu/euromillions'` -> `'eu/euro-millions'` + full-pool guard in `app/utils/muon-strike.ts` | Amelia | F-07 |
| 6 | Spec Reconciliation | Reconcile `_bmad-output/initiative-lottery-engine/archive-v6/epics.md` (Stories 2.1–2.4) and `2-1-the-spatial-retina-riemannian-manifold.md` (`Status: ready-for-dev`) against as-built reality, formally archiving or scoping legacy `app/`/`tui/` ("Forensic Neon") vs Epics 6–9 Web PWA (`DESIGN.md`/`EXPERIENCE.md`) | John | F-06, F-08 |
| 7 | Process Lesson | Enforce boundary verification gate before `done`: require formal code review, verify checked test tasks exist on disk, add full-middleware/unmocked boundary smoke tests (`gateway/` + `engine/` extras in CI; `app/`/`tui/` only if retained), and commit work before updating `sprint-status.yaml` | Murat | F-01, F-02, F-05, F-11 |

*(Note: Expo `app/` dependency/harness cleanup [F-05] and `SpatialRetina.tsx` GPU/native hardening [F-09] are deferred pending Action Item #6's decision on retaining vs archiving legacy `app/`/`tui/`.)*

---

## Acceptance verdict

- **Verdict**: **`rejected`** (machine verdict confirmed by `oalsysd` after Phase 3 team discussion)
- **Criteria basis**: **declared** (`_bmad-output/initiative-lottery-engine/archive-v6/epics.md:125-127,198-253` and story specs `2-1..2-4`)
- **Evidence behind the call**:
  1. **Delivery is uncommitted and breaks CI**: Story 2.4's entire 14-patch remediation and `done` status exist only in an uncommitted working tree, and `.github/workflows/ci.yml:90-97` introduces a guaranteed `ModuleNotFoundError: No module named 'fastapi'` on clean CI runners (F-02).
  2. **Declared runtime flow fails end-to-end**: Story 2.3's live WebSocket endpoint `ws://localhost:8080/telemetry` fails with **HTTP 501** (`http.ResponseWriter does not implement http.Hijacker`) on the actual Go gateway due to `CacheMiddleware` (F-01), and `POST /games/br/lotomania/suggest` crashes with **HTTP 500** (F-07).
  3. **Core contract & privacy violations remain open**: `App.tsx` transmits raw `full_name`/`birth_date` and `BaseStrategy.suggest` echoes them unredacted into `metadata.parameters` (F-03); `BaseStrategy.suggest` mutates deterministic/Nerd Mode tickets with live solar Kp I/O (F-04); `app/` fails `bun test` (`blakejs`), fails `npm test` (`jest: not found`), omits `zustand` from `app/package.json`, and has zero CI coverage (F-05).
  4. **Unreconciled declared ACs across Stories 2.1–2.3**: Story 2.1 still lists `Status: ready-for-dev` with WebGPU/TSL and OpenTUI/Desktop parity unbuilt; Stories 2.2 and 2.3 pivoted away from `epics.md` (`ResonanceSigil`+haptics, hex-bit crystallization) and were closed without formal code review or tests (F-06).

---

## Open questions

1. **Retain vs archive legacy `app/` (Expo) and `tui/` (OpenTUI)**: To be settled during Action Item #6 (`epics.md` reconciliation) — if archived in favor of the Epics 6–9 Web Observatory PWA (`web/`), F-05 and F-09 remain closed-as-retired; if retained, promote F-05 (`app/`/`tui/` dependencies & CI) and F-09 (`SpatialRetina.tsx` hardening) to active remediation.
2. **GPU 60 FPS verification (AC 2.1.3 / 2.2.5 / 2.3.5 / 2.4.5)**: Headless Linux cannot measure live WebGL frame rates on 100k instanced nodes; if `app/` is retained, verify on a GPU-backed browser/device.
