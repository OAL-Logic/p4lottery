---
ticket: 4
status: done
type: feature
---

# Story 2.4: Muon Strike Simulation (Cosmic Ray)

<!-- Note: Validation is optional. Run validate-create-story for quality check before dev-story. -->

## Story

As an **Esoteric Architect & Chaos Analyst**,
I want to visually simulate and display real-time cosmic-ray muon strike bit-flip mutations in the gestural Expo mobile client,
So that I can monitor chaotic single-event upsets (SEUs) and quantum mutations dynamically warping the Riemannian probability manifold.

## Acceptance Criteria

1. **Muon Strike Store State**: Extend the Zustand store (`app/stores/useResonanceStore.ts`) to manage cosmic ray event states:
   - `lastMuonStrike`: Object containing `{ originalTicket: number[], mutatedTicket: number[], mutatedIndex: number, bitFlipValue: number, timestamp: string }` or `null`.
   - `muonStrikeCount`: Integer tracking total strikes captured during the session. (AC: 2.4.1)
2. **WebGL Shockwave Ripple (Shader)**: Modify the custom shader in `app/components/SpatialRetina.tsx` to project a bright Red (`#FF3333`) electromagnetic shockwave propagation centered at the coordinate of the mutated node upon a cosmic strike. The shockwave must expand radially and decay over 1.5 seconds. (AC: 2.4.2)
3. **High-Contrast Flash Alert (UI Banner)**: Display a prominent styled visual banner when a muon strike occurs:
   - Background: Dark Blood Red (`#2A0808` or `#FF3333` with high contrast).
   - Text: `⚡ COSMIC RAY DETECTED: SINGLE-EVENT UPSET (BIT FLIP) MUTATED TICKET AT INDEX X [VAL ^ Y]` rendered in monospaced font. (AC: 2.4.3)
4. **API Integration & OSINT Telemetry**: Wire the suggestion API trigger to inspect returned ticket metadata. If a cosmic ray mutation is reported by the Python Engine suggestion results, dispatch the details to the store to trigger the WebGL shockwave and UI alert banner. (AC: 2.4.4)
5. **Interactive Chaos Trigger (Manual Simulation)**: Provide a dedicated action button **`⚡ SIMULATE COSMIC STRIKE`** in the interface to allow operators to manually inject mock strikes and verify shockwave rendering at a stable 60 FPS. (AC: 2.4.5)

## Tasks / Subtasks

- [x] **Zustand Store Additions**: Update `app/stores/useResonanceStore.ts`:
  - [x] Add `lastMuonStrike` state property.
  - [x] Add `muonStrikeCount` integer state property.
  - [x] Implement `triggerMuonStrike(strikeDetails)` action to update state and increment strike count.
  - [x] Implement `resetMuonStrike()` action.
- [x] **3D Manifold WebGL Shockwave**: Update `app/components/SpatialRetina.tsx`:
  - [x] Add uniforms: `uMuonStrikeTime` (float), `uMuonStrikeOrigin` (vec3), `uMuonStrikeActive` (float).
  - [x] Calculate radial distance in vertex shader: `float dist = distance(position, uMuonStrikeOrigin);`
  - [x] Apply a wave ripple equation: `float wave = sin(dist * 3.0 - uMuonStrikeTime * 8.0) * exp(-uMuonStrikeTime * 1.5);`
  - [x] Mutate node positions and override vertex colors to Red (`#FF3333`) along the propagation wavefront.
  - [x] Hook the `useFrame` render loop to increment `uMuonStrikeTime` and disable `uMuonStrikeActive` once the 1.5-second animation finishes.
- [x] **Flash Alert Banner UI**:
  - [x] Create a custom alert component or absolute-positioned banner inside `app/App.tsx`.
  - [x] Apply a pulsing glow animation with modern design aesthetics.
- [x] **Suggestions Ingestion Logic**:
  - [x] Update suggestion request success callback in `App.tsx` to search for `cosmic_ray_detected` or `_last_muon_strike` in response metadata.
  - [x] If detected, extract mutation indexes and coordinates, and call `triggerMuonStrike`.
- [x] **Simulation Controls**:
  - [x] Embed the **`SIMULATE COSMIC STRIKE`** button under the Telemetry Console.
  - [x] Verify that manual strikes propagate smoothly at stable 60 FPS.

### Review Findings

- [x] [Review][Patch] `useFrame` reads nonexistent `state.delta` instead of `(state, delta)`, turning shockwave time (`uMuonStrikeTime`), ripple, fade, and manifold rotation into `NaN` on the first frame (`high`, `acceptance-auditor+blind-hunter+edge-case-hunter`) [app/components/SpatialRetina.tsx:346-424]
- [x] [Review][Patch] Backend-to-client muon strike metadata contract is broken: `simulate_muon_strike` / `BaseStrategy.suggest` omit `original_ticket`, mutated index, and bit mask, so `App.tsx` diffs `data.tickets[0]` against itself (`mutatedIndex: 0`, `bitFlipValue: 0`), ignores `_last_muon_strike`, and breaks on sorted tickets or empty `data.tickets` (`high`, `acceptance-auditor+blind-hunter+edge-case-hunter+verification-gap`) [engine/modules/cosmic.py:89-137, engine/strategies/__init__.py:482-589, app/App.tsx:132-156]
- [x] [Review][Patch] `BaseStrategy.suggest` sets `muon_strike_occurred = True` before duplicate and harmony-filter rejection (false positives on discarded candidates) and lets `simulate_muon_strike` overwrite mandatory `--key` numbers or escape `--pool` bounds (`high`, `acceptance-auditor+blind-hunter+edge-case-hunter+verification-gap`) [engine/strategies/__init__.py:481-522]
- [x] [Review][Patch] `simulate_muon_strike` caps collision resolution at 10 attempts (emitting duplicate numbers on dense lotteries like Lotofácil 15/25), crashes on empty tickets, can return `struck=True` unchanged on full pools, and hardcodes a 6-bit mask (`high`, `blind-hunter+edge-case-hunter+verification-gap`) [engine/modules/cosmic.py:114-137]
- [x] [Review][Patch] `simulate_muon_strike` constructs an unclosed `EnvironmentalService()` (`httpx.Client`) and calls `env.get_jitter()` inside the hot sampling loop (up to `max(200, count * 80)` times), leaking HTTP clients, repeating I/O, and breaking seeded determinism (`high`, `blind-hunter+edge-case-hunter`) [engine/modules/cosmic.py:100-107, engine/strategies/__init__.py:482-483]
- [x] [Review][Patch] Broken verification in `tests/test_cosmic.py`: does not assert non-strike preservation, lower/upper clamping, collision resolution, or Kp-index boost, and is omitted from `.github/workflows/ci.yml` (`high`, `verification-gap+blind-hunter`) [tests/test_cosmic.py:1-50, .github/workflows/ci.yml:95-97]
- [x] [Review][Patch] End-to-end muon-strike metadata contract between `BaseStrategy.suggest`, `/games/{name}/suggest`, and `app/App.tsx` has zero test coverage (`high`, `verification-gap+blind-hunter`) [engine/strategies/__init__.py:481-589, app/App.tsx:131-156]
- [x] [Review][Patch] Manual `simulateCosmicStrike` omits bit 0 (`1 << 0`), lacks range clamping/collision checks (producing invalid ball `0` on `4^4`, `8^8`, `16^16`), misaligns `mutatedIndex` after sorting, and hardcodes a 6-number ticket regardless of `activeGame` (`medium`, `acceptance-auditor+blind-hunter+edge-case-hunter+verification-gap`) [app/components/TelemetryWaterfall.tsx:184-206]
- [x] [Review][Patch] Shockwave origin maps small `mutatedIndex` (`0..5`) against `particleCount = 100000` (collapsing every strike to the South Pole), deduplicates strikes by ISO millisecond timestamp instead of monotonic `muonStrikeCount`, and lacks zero/negative guards (`medium`, `blind-hunter+edge-case-hunter+verification-gap`) [app/components/SpatialRetina.tsx:350-364]
- [x] [Review][Patch] Shockwave shader uses `#FF1A1A` instead of AC 2.4.2 `#FF3333`, passes unclamped `vShockwaveColorFactor * 1.3` to `mix()` (extrapolating negative RGB), and deviates from the specified sine wave ripple equation (`medium`, `acceptance-auditor+blind-hunter+edge-case-hunter`) [app/components/SpatialRetina.tsx:71-79, 131-135]
- [x] [Review][Patch] Flash alert banner prints literal `XOR` instead of the mutated original value `VAL`, hyphenates `BIT-FLIP`, and lacks the pulsing glow animation required by AC 2.4.3 / Tasks (`medium`, `acceptance-auditor`) [app/App.tsx:190-206, 633-669]
- [x] [Review][Patch] Manual simulation button uses label `⚡ COSMIC` inline in the console header instead of dedicated `⚡ SIMULATE COSMIC STRIKE` under the Telemetry Console (`medium`, `acceptance-auditor`) [app/components/TelemetryWaterfall.tsx:281-286]
- [x] [Review][Patch] `useResonanceStore` muon-strike state slice (`lastMuonStrike`, `muonStrikeCount`, `triggerMuonStrike`, `resetMuonStrike`) has no unit tests (`medium`, `verification-gap+blind-hunter`) [app/stores/useResonanceStore.ts:45-51, 223-228]
- [x] [Review][Patch] Manual strike simulator (`simulateCosmicStrike`) and `SpatialRetina` shockwave origin/timer stepping logic have no unit tests (`medium`, `verification-gap+blind-hunter`) [app/components/TelemetryWaterfall.tsx:184-206, app/components/SpatialRetina.tsx:349-371]
- [x] [Review][Defer] `QuantumSidecar.distill_entropy` calls `_lazy_load()` before `force_fallback` and outside `try/except` (failing `tests/test_cosmic_quantum.py` with `ModuleNotFoundError`), hardcodes `wires=4`, and `test_quantum_distillation_success` accepts fallback (`high`, `verification-gap+blind-hunter+edge-case-hunter`) [engine/modules/cosmic.py:15-87, tests/test_cosmic_quantum.py:1-25] — deferred: pre-existing Story 1.3 implementation not caused by Story 2.4
- [x] [Review][Defer] `SpatialRetina` unconditionally calls `window.addEventListener('keydown', ...)` (crashes on native React Native) and rotates manifold when typing `hjkl` in `TextInput` (`high`, `blind-hunter+edge-case-hunter`) [app/components/SpatialRetina.tsx:328-344] — deferred: pre-existing Story 2.1 implementation not caused by Story 2.4
- [x] [Review][Defer] `App.tsx` transmits raw `full_name` and `birth_date` in POST body despite Story 1.4 Sovereign Local Hashing comment claiming only the hash is sent (`high`, `blind-hunter`) [app/App.tsx:97-114] — deferred: pre-existing Story 1.4 contract contradiction not caused by Story 2.4
- [x] [Review][Defer] `SpatialRetina` leaks Three.js GPU geometries/materials on unmount or `particleCount` changes, shares module-level `ManifoldShader.uniforms`, and retains unused `arcanos`/`uActiveArcano`/`phis`/`thetas` (`medium`, `blind-hunter`) [app/components/SpatialRetina.tsx:10-28, 165, 204-248, 299-325, 498] — deferred: pre-existing Story 2.1 implementation not caused by Story 2.4
- [x] [Review][Defer] `TelemetryWaterfall` accepts unvalidated WS JSON objects whose missing or non-string `level` crashes `renderItem` (`medium`, `blind-hunter+edge-case-hunter`) [app/components/TelemetryWaterfall.tsx:104-106, 226, 253] — deferred: pre-existing Story 2.3 implementation not caused by Story 2.4
- [x] [Review][Defer] `TelemetryWaterfall` closes WebSocket when `isTelemetryPaused` toggles (dropping `MANIFOLD_STATE` updates) and leaves `isConnecting` stuck `true` (`medium`, `blind-hunter+edge-case-hunter`) [app/components/TelemetryWaterfall.tsx:66, 137-148] — deferred: pre-existing Story 2.3/3.2 implementation not caused by Story 2.4
- [x] [Review][Defer] `App.tsx` and `TelemetryWaterfall.tsx` subscribe to `useResonanceStore()` without selectors, re-rendering `<Canvas>` and full tree on every telemetry log (`medium`, `blind-hunter`) [app/App.tsx:33-50, app/components/TelemetryWaterfall.tsx:19-28] — deferred: pre-existing Story 2.1/2.3 store subscription pattern not caused by Story 2.4
- [x] [Review][Defer] Hardcoded `GATEWAY_URL` and `API_KEY` constants in `App.tsx` (`medium`, `blind-hunter`) [app/App.tsx:23-24] — deferred: pre-existing MVP scaffold not caused by Story 2.4
- [x] [Review][Defer] `BaseStrategy.suggest` sets `filters_were_relaxed = True` before `if passes:` (`medium`, `blind-hunter+edge-case-hunter`) [engine/strategies/__init__.py:513-521] — deferred: pre-existing core strategy behavior not caused by Story 2.4
- [x] [Review][Defer] `BaseStrategy.suggest` does not clamp `filters_k_of_n` to `total_active_filters` (`medium`, `edge-case-hunter`) [engine/strategies/__init__.py:460] — deferred: pre-existing core strategy behavior not caused by Story 2.4
- [x] [Review][Defer] `BaseStrategy.suggest` does not validate that constrained `--pool` has at least `n_to_sample` numbers (`medium`, `blind-hunter+edge-case-hunter`) [engine/strategies/__init__.py:391-395, 466-477] — deferred: pre-existing core strategy behavior not caused by Story 2.4
- [x] [Review][Defer] `BaseStrategy.suggest` `adaptive_window` omits `**score_kwargs`, skips `requires_history` check, and overrides explicit `history_limit` (`medium`, `blind-hunter`) [engine/strategies/__init__.py:322-357] — deferred: pre-existing core strategy behavior not caused by Story 2.4
- [x] [Review][Defer] `_weighted_sample` can underflow probabilities below `k` non-zero entries at very small `eff_tau`, raising NumPy `ValueError` (`medium`, `edge-case-hunter`) [engine/strategies/__init__.py:682-695] — deferred: pre-existing core sampling helper not caused by Story 2.4
- [x] [Review][Defer] `QuantumSidecar` emits `WARN`/`ERROR` telemetry levels missing from `TelemetryMessage['level']` and `TelemetryWaterfall.getLevelColor` (`low`, `blind-hunter`) [engine/modules/cosmic.py:45, 76, app/components/TelemetryWaterfall.tsx:225-237] — deferred: pre-existing Story 1.3/2.3 mismatch not caused by Story 2.4
- [x] [Review][Defer] `TelemetryWaterfall.formatTimestamp` returns `"Invalid"` instead of `"--:--:--"` on malformed timestamps (`low`, `blind-hunter+edge-case-hunter`) [app/components/TelemetryWaterfall.tsx:239-246] — deferred: pre-existing Story 2.3 helper not caused by Story 2.4
- [x] [Review][Defer] `TelemetryWaterfall` auto-scroll `setTimeout` is not cleared on cleanup and `FlatList` `keyExtractor` shifts keys after the 500-log cap (`low`, `blind-hunter+edge-case-hunter`) [app/components/TelemetryWaterfall.tsx:209-216, 329] — deferred: pre-existing Story 2.3 implementation not caused by Story 2.4
- [x] [Review][Defer] `App.tsx` `fetchGames()` omits `response.ok`/`Array.isArray` check and UI ignores fetched `games` list (`low`, `blind-hunter+edge-case-hunter`) [app/App.tsx:52, 79-89, 263] — deferred: pre-existing Story 2.1 implementation not caused by Story 2.4
- [x] [Review][Defer] `setEqualizerWeight` / `rebalanceWeights` check `Number.isNaN` instead of `!Number.isFinite`, contradicting JSDoc (`low`, `edge-case-hunter`) [app/stores/useResonanceStore.ts:161, app/utils/equalizer.ts:38] — deferred: pre-existing Story 3.3 implementation not caused by Story 2.4

#### Rejected

- **False** — Stale `lastMuonStrike` banner not cleared on subsequent `generateTickets()` (`app/App.tsx:91-156`, `blind-hunter`): `App.tsx:193, 203` explicitly implements manual tap-to-dismiss (`onPress={resetMuonStrike}`, `"Tap to dismiss warning"`).
- **False** — Missing live WebSocket Muon Strike wiring in `simulate_muon_strike` / `TelemetryWaterfall` (`engine/modules/cosmic.py`, `TelemetryWaterfall.tsx`, `blind-hunter`): Story 2.4 AC 2.4.4 explicitly scopes real strike ingestion to HTTP suggestion response metadata, not WebSocket pulses.
- **False** — `balanceText` not synced if `vaultBalance` updates externally (`app/App.tsx:51`, `blind-hunter`): `App.tsx:369` is the sole runtime caller of `setVaultBalance`; no external writer exists.
- **False** — Synchronous `new WebSocket()` throw never schedules reconnect (`app/components/TelemetryWaterfall.tsx:129-132`, `blind-hunter+edge-case-hunter`): synchronous `WebSocket` constructor throws indicate an invalid URL/scheme (`SyntaxError`), where reconnect retries would loop futilely.
- **Low** — GLSL `normalize(localPos)` if manifold radius `R` reaches `0` (`app/components/SpatialRetina.tsx:82`, `edge-case-hunter`): normalized weights keep `R >= 5.2`; adding a shader guard for an unreachable weight state adds complexity for negligible everyday risk.
- **Low** — `resolveWsUrl` trailing slash / uppercase `HTTP` (`app/components/TelemetryWaterfall.tsx:76-79`, `blind-hunter+edge-case-hunter`): sole caller `App.tsx:23, 254` passes `'http://localhost:8080'`; extra regex guard not justified for everyday use.
- **Low** — Missing null/type guards on `result.tickets` / `result.metadata` / `result.confidence` (`app/App.tsx:341-356`, `blind-hunter+edge-case-hunter`): FastAPI `SuggestionResponse` Pydantic schema guarantees these fields; adding extra guards for malformed proxy responses is not worth the complexity.
- **Low** — `setWeights` / `setParticleCount` lack validation (`app/stores/useResonanceStore.ts:174-180, 195`, `blind-hunter+edge-case-hunter`): neither action has an untrusted runtime UI caller (`setParticleCount` is unused; `setWeights` is test-only); adding guards adds unnecessary complexity.
- **Low** — `_calibrate_temperature_for_entropy` crashes on `len(logits) <= 1` (`engine/strategies/__init__.py:617-620`, `blind-hunter+edge-case-hunter`): no lottery pool has `<= 1` numbers; adding a guard for unreachable input is unnecessary.
- **Low** — `_weighted_sample` with `temperature <= 0` and `target_entropy <= 0` (`engine/strategies/__init__.py:671-679`, `edge-case-hunter`): callers pass `target_entropy=None` when unused, and `eff_tau=1e-4` is near-deterministic; negligible everyday impact.
- **Low** — `_weighted_sample` receiving a `numpy.random.Generator` as `rng` (`engine/strategies/__init__.py:690-692`, `edge-case-hunter`): all callers pass Python `random.Random` or `None`; adding an extra RNG type branch adds unnecessary complexity.

## Dev Notes

- **XOR Mutation Logic**:
  Bitwise XOR flip is: `mutated = original ^ bit_flip` (where `bit_flip = 1 << rand(0, 5)`).
- **Shader Calculations**:
  To compute the coordinate origin on the Fibonacci sphere, locate the mutated node's index `i` and map it to spherical coordinates using the golden spiral formula inside Three.js.
- **Visual Palette Standard**:
  - Shockwave/Alert Color: Red (`#FF3333`)
  - Status indicators: High-density monospaced warnings.

### Project Structure Notes

- **3D Manifold Render**: `app/components/SpatialRetina.tsx` (UPDATE)
- **Zustand State Store**: `app/stores/useResonanceStore.ts` (UPDATE)
- **Main App View Layout**: `app/App.tsx` (UPDATE)

### References

- [Source: docs/versions/feature-batch-6-quantum-iching-muon.md#2. Atmospheric Muon Flux]
- [Source: engine/strategies/__init__.py#L445-L485]
- [Source: docs/architecture/technical-spec.md#10. Atmospheric Muon Flux Simulation]

## Dev Agent Record

### Agent Model Used

gemini-2.5-pro

### Debug Log References

### Completion Notes List

- Audited Story 2.4 implementation across backend engine and Expo client via `bmad-code-review` (4 parallel layers: Blind Hunter, Edge Case Hunter, Verification Gap Reviewer, Acceptance Auditor).
- Applied all 14 `patch` findings: fixed `SpatialRetina` `useFrame((state, delta))` bug, shockwave `#FF3333` shader + clamped `mix` + sine ripple + distributed Fibonacci-sphere origin + `muonStrikeCount` trigger; wired full structured muon strike metadata from `simulate_muon_strike_detailed` / `BaseStrategy.suggest` (hoisted Kp lookup, `--key`/`--pool` safe, no rejected-candidate false positives, zero-duplicate collision resolution across all game archetypes) into `App.tsx`; updated AC 2.4.3 banner text (`BIT FLIP`, `[VAL ^ Y]`) with pulsing `Animated` glow; moved AC 2.4.5 `⚡ SIMULATE COSMIC STRIKE` button under the Telemetry Console with game-aware, range/collision-safe simulation; added Python (`tests/test_cosmic.py`, wired into `.github/workflows/ci.yml`) and Bun/TS (`muon-strike.test.ts`, `muon-strike-store.test.ts`) verification tests.

### File List

- `engine/modules/cosmic.py`
- `engine/strategies/__init__.py`
- `app/stores/useResonanceStore.ts`
- `app/utils/muon-strike.ts`
- `app/components/SpatialRetina.tsx`
- `app/components/TelemetryWaterfall.tsx`
- `app/App.tsx`
- `tests/test_cosmic.py`
- `app/utils/__tests__/muon-strike.test.ts`
- `app/utils/__tests__/muon-strike-store.test.ts`
- `.github/workflows/ci.yml`

## Criteria from epics.md

As a **Nerd Mode User**,
I want quantum bit-flips injected into my ticket generation process,
So that I can account for cosmic noise and prevent deterministic traps.

**Acceptance Criteria:**

**Given** a ticket generation sequence in Chaos Mode
**When** a simulated muon strike occurs (~0.5% probability)
**Then** a single number in the ticket must undergo a bit-flip mutation
**And** the event must be logged with a "COSMIC_RAY_DETECTED" tag in the Evidence Panel.
