---
epic: 1
date: 2026-12-05
verdict: accepted-with-open-items
criteria: declared
headless: false
---

# Epic 1 Retrospective — The Resonance Bridge (Foundation)

## Epic summary

- **Epic**: Epic 1 — The Resonance Bridge (Foundation) (`_bmad-output/initiative-lottery-engine/archive-v6/epics.md:121-197`)
- **Goal**: Synchronize the engine with physical planetary and quantum entropy sources via a secure Go Gateway hub.
- **Declared requirements**: FR1, FR2, FR4, FR16, FR17, FR19; NFR2 (<20ms PQC/MCP overhead), NFR3 (99.9% sidecar uptime), NFR4 (100% PQC-encrypted agentic trajectories), NFR7 (MCP 2.1 / JSON-RPC 2.0 compliance).
- **Stories (`_bmad-output/initiative-lottery-engine/archive-v6/sprint-status.yaml:45-50`)**:
  - `1-1-post-quantum-gateway-middleware`: `done` (story file `Status: done`, 8 unchecked `[Review][Patch]` items)
  - `1-2-astro-cartography-mcp-server`: `done` (story file `Status: review`)
  - `1-3-quantum-distillation-sidecar`: `done` (story file `Status: review`)
  - `1-4-sovereign-local-hashing`: `done` (story file `Status: done`)
- **Pending stories**: `[]` (`sprint_status.py detect-epic --epic 1` confirmed `story_count: 4`, `pending_stories: []`, `retro_key: epic-1-retrospective`, `retro_status: optional`).
- **Diff range and commits**:
  - All Epic 1 files were squashed into the repository's root commit `590e349` (`Initial commit: Refactored engine without private info`, 2026-05-24). Per-story commits prior to `590e349` do not exist in git.
  - `git_evidence.py --range 590e349..HEAD --stories 1-1,1-2,1-3,1-4` measured 316 post-root commits (`merge_count: 4`, `merges_measured: 4`) with 0 commits attributed to `1-1..1-4`. Post-root commits touching Epic 1 files:
    - `0ed2055` (`engine/modules/environment.py`)
    - `6b578ed` (`engine/modules/environment.py`)
    - `de79f8e` (`engine/modules/cosmic.py`)
- **Evidence inventory & missing/narrowed scope**:
  - **Available**: `epics.md`, `prd.md`, `architecture.md`, all 4 story files (`1-1` through `1-4`), `sprint-status.yaml`, full current source files and tests on `HEAD`, root commit `590e349`, post-root git history `590e349..HEAD`.
  - **Missing / Narrowed**:
    - *Per-story commit granularity*: Absent prior to squashed root commit `590e349`; diff-scope and aggregate views therefore inspected the full current Epic 1 files on `HEAD` and post-root diffs.
    - *Epic 1 session logs*: Absent from `docs/sessions/` (archive covers April 25–May 8 and May 23 general sessions, not May 14–24 Epic 1 story runs); process lessons are derived from story artifacts, review findings, and code evidence rather than session transcripts.
    - *`bmad-review` sub-delegation*: Diff-scope lenses (adversarial, edge-case, verification-gap) were run inline over all Epic 1 files and cross-story boundaries.
    - *Expo Jest runtime execution*: `app/node_modules/.bin/jest` and `app/node_modules/blakejs` are absent in the local workspace despite being declared in `app/package.json:17,29`, so `sovereign-hash.test.ts` could not be executed live without network install; defect F-04 is proven directly from `sovereign-hash.ts:30-32` and `blakejs`'s documented 64-byte default output.

---

## Findings

### Aggregate Views

#### Architecture Delta & Cross-Story Boundaries
- **F-01 [CRITICAL — Security] Unauthenticated Auth Bypass via `CacheMiddleware` Ordering + Data Race on `LastRotated`**
  - **Sources**: `gateway/main.go:58-63`, `gateway/main.go:77-79`, `gateway/main.go:85-94`, `gateway/main.go:162-199`
  - **Evidence**: `r.Use(CacheMiddleware(10 * time.Second))` (`gateway/main.go:62`) is mounted at the root Chi router *before* `r.Group(func(r chi.Router) { r.Use(AuthMiddleware(apiKey)) ... })` (`gateway/main.go:77-78`). Any unauthenticated `GET` to `/gateway/crypto/status` or a proxied `GET` route (`/games`, etc.) hitting a warm cache entry returns `200 OK` (`X-Cache: HIT`) without passing `AuthMiddleware`. Additionally, `gateway/main.go:93` reads `globalRegistry.LastRotated.Format(time.RFC3339)` *after* `globalRegistry.mu.RUnlock()` on line 87 (data race). (Note: the unguarded `cache` map race and `/telemetry` hijack breakage are already tracked in Epic 11 Story 11.2 / `epic-2-retro-item-2`.)
  - **Disposition**: **Fix now** (instance) | **Upstream lesson**: Add a router-level integration test asserting unauthenticated `GET` returns `401` even after an authenticated `GET` populates the cache.

- **F-02 [HIGH — Boundary Isolation] Epic 1 Cross-Story Contracts Are One-Sided (No Consumers Across Boundaries)**
  - **Sources**: `gateway/pqc_middleware.go:169` (sets `X-PQC-Active: true`), `engine/modules/environment.py:211-280` (`get_planetary_resonance`, `astro://current_cosmic_context`), `app/App.tsx:136-139` (`intentional_hash`, `full_name`, `birth_date`), repository-wide grep across `engine/`, `gateway/`, `app/`.
  - **Evidence**:
    1. `gateway/pqc_middleware.go:169` propagates `X-PQC-Active: true` to the Python sidecar (AC 1.1.4), but zero files under `engine/api/` read or validate `X-PQC-Active`.
    2. `app/App.tsx:136` sends `body.intentional_hash`, but zero files in `gateway/` or `engine/` read `intentional_hash`; consequently, `app/App.tsx:138-139` still transmits raw `full_name` and `birth_date` in plain text (violating AC 1.4.3 / FR17 — already tracked for remediation in Epic 11 Story 11.1 / `epic-2-retro-item-3`).
    3. `engine/modules/environment.py` registers `get_planetary_resonance` and `astro://current_cosmic_context` on `FastMCP("Astro-Expert")`, but nothing in `engine/` or `gateway/` invokes the MCP server, tool, or resource.
  - **Disposition**: **Defer / Reconcile** (wire `intentional_hash` via Epic 11 Story 11.1; reconcile or wire `X-PQC-Active` and MCP server consumer contract) | **Upstream lesson**: Require at least one end-to-end consumer test across every cross-service contract before closing a foundation story.

#### Size Growth / God-Class Check
- Checked line counts of all Epic 1 files (`gateway/pqc_middleware.go`: 194, `gateway/main.go`: 216, `engine/modules/environment.py`: 311, `engine/modules/cosmic.py`: 221, `app/utils/sovereign-hash.ts`: 33). None of the Epic 1 modules exhibit god-class growth (`app/App.tsx` is 679 lines, mostly grown by Epics 2–4). Checked and clean for Epic 1.

#### Pattern Divergence & Repo Hygiene
- **F-03 [MEDIUM — Resource Leak & Deprecated API] Unclosed `httpx.Client` & `datetime.utcnow()` in `engine/modules/environment.py`**
  - **Sources**: `engine/modules/environment.py:125, 282, 296, 309` vs `engine/modules/cosmic.py:90-108`
  - **Evidence**: `EnvironmentalService.__init__` opens an `httpx.Client(timeout=5.0)` (`environment.py:125`), and both `get_current_cosmic_context()` (`line 282`) and `calculate_environmental_jitter()` (`line 309`) instantiate `EnvironmentalService()` without closing `self.client` — diverging from `cosmic.py:90-108`, which wraps `EnvironmentalService` in `try/finally` to close the client. Line 296 calls deprecated `datetime.utcnow().isoformat()`.
  - **Disposition**: **Fix now** (implement context-manager support on `EnvironmentalService` and close `self.client` in all callers; switch to `datetime.now(timezone.utc)`) | **Upstream lesson**: Standardize `httpx.Client` lifecycle via context managers across `engine/modules/`.

- **F-04 [MEDIUM — Repo Hygiene & Artifact Drift] Tracked 10 MB Compiled Binary + Stale Story Files**
  - **Sources**: `git ls-files gateway/` (`gateway/gateway-bin`, 10,068,676 bytes committed in `590e349`), `1-1-post-quantum-gateway-middleware.md:30-37, 81-90`, `1-2-astro-cartography-mcp-server.md:3`, `1-3-quantum-distillation-sidecar.md:3`, `_bmad-output/implementation-artifacts/1-1-automated-briefing-engine.md` (and `1-2`, `1-3`, `1-5` v10 legacy story files).
  - **Evidence**: A 10 MB compiled ELF binary (`gateway/gateway-bin`) is tracked in `main`. Story `1-1` still has 8 unchecked `[Review][Patch]` items (most already patched in code) and duplicated truncated text at lines 81–90. Stories `1-2` and `1-3` still declare `Status: review` despite `sprint-status.yaml` marking them `done`.
  - **Disposition**: **Fix now** (`git rm --cached gateway/gateway-bin` + `.gitignore` entry; reconcile story statuses/checkboxes) | **Upstream lesson**: Block compiled binaries in `.gitignore` and require story frontmatter `Status: done` to match `sprint-status.yaml`.

#### Spec-to-Implementation Reconciliation
- **F-05 [HIGH — Spec Divergence] Unimplemented Declared ACs Across Stories 1.1, 1.2, and 1.3**
  - **Sources**:
    - Story 1.1: `epics.md:155-158` (FR16, NFR4) vs `1-1-post-quantum-gateway-middleware.md:28`, `gateway/pqc_middleware.go:164-166`, `gateway/main.go:140`.
    - Story 1.2: `1-2-astro-cartography-mcp-server.md:14-16` (AC 1.2.2, AC 1.2.4) vs `engine/modules/environment.py:50, 254-255`.
    - Story 1.3: `1-3-quantum-distillation-sidecar.md:13-26` (AC 1.3.1–1.3.5), `epics.md:180-183` (FR2, FR19) vs `engine/modules/cosmic.py:26-88`.
  - **Evidence**:
    1. **Story 1.1**: `gateway/pqc_middleware.go:166` performs `_, _, _ = keyPair.X25519Pub, keyPair.MLKEMPk, keyPair.MLDSAPk` over plaintext `http.ListenAndServe` (`gateway/main.go:140`). Story 1.1's Review Decision (`1-1:28`) explicitly scoped Phase 1 to signaling simulation, but `epics.md:155-158` still mandates real `X25519MLKEM768` handshake and 100% encrypted payloads.
    2. **Story 1.2**: AC 1.2.4 requires Great Circle intersections within a **50 km radius**, whereas `environment.py:254-255` checks `diff < 3.0` degrees of ecliptic longitude (~333 km at the equator, non-geodesic). AC 1.2.2 requires arcsecond accuracy, whereas `environment.py:50` hardcodes static J2000 mean obliquity (`23.4392911°`) instead of epoch true obliquity (drifting ~12 arcseconds by 2026).
    3. **Story 1.3**: Tasks `[x] Implement ActiveSamplingEngine`, `[x] Implement Epstein-Nesbet scoring`, and `[x] Install pennylane, amazon-braket-sdk, amazon-braket-pennylane-plugin` are all checked `[x]`, yet `cosmic.py:26-88` contains only a 4-qubit Hadamard `qml.probs` circuit on PennyLane's CPU `default.qubit`, an unused `LocalSimulator` import, hardcoded `fidelity = 0.99`, and zero latency (>10s) or trace-distance (>0.05) measurement.
  - **Disposition**: **Fix now (Spec reconciliation proposal)** — either implement the missing capabilities or formally reconcile `epics.md` and Stories 1.1–1.3 to reflect the simulation/MVP scope | **Upstream lesson**: Never check off story task boxes for unimplemented stubs; reconcile `epics.md` whenever a review decision narrows an AC.

---

### Diff-Scope Review Lenses (Adversarial, Edge-Case, Verification-Gap)

- **F-06 [HIGH — Edge Case / Correctness] Key Rotation Grace Period Measures `CreatedAt` Instead of Rotation Time**
  - **Sources**: `gateway/pqc_middleware.go:95-101`, `gateway/pqc_middleware.go:131-139`
  - **Evidence**: `Rotate()` evicts grace keys where `now.Sub(gk.CreatedAt) >= 5*time.Second` (`line 97`), and `GetKey()` rejects grace keys where `time.Since(gk.CreatedAt) >= 5*time.Second` (`line 134`). `CreatedAt` is the key's birth timestamp, not when it was rotated out. Any key active for ≥5 seconds before `Rotate()` is called is immediately evicted with a 0-second grace window, breaking zero-downtime rotation in production. (`TestPQCMiddleware_Rotation` and `TestPQCMiddleware_ZeroDowntimeGraceAndExpiry` missed this because they call `Rotate()` within milliseconds of `init()`.)
  - **Disposition**: **Fix now** (record `RotatedAt time.Time` when moving `ActiveKey` into `GraceKeys` and compute grace expiry from `RotatedAt`) | **Upstream lesson**: Test key rotation with a key whose `CreatedAt` is older than the grace window.

- **F-07 [HIGH — Runtime Failure / Edge Case] `QuantumSidecar.distill_entropy()` Crashes on Uninstalled Optional Dependencies Even When `force_fallback=True`, and Hardcodes `wires=4`**
  - **Sources**: `engine/modules/cosmic.py:26-47`, `tests/test_cosmic_quantum.py:11-25`, `pyproject.toml:64-65`
  - **Evidence**: `distill_entropy()` calls `self._lazy_load()` (`cosmic.py:41`) *before* checking `if force_fallback:` (`line 45`) and *outside* the `try/except` block (`line 49`). Because `pennylane` and `amazon-braket-sdk` are not declared in `pyproject.toml` and not installed in `.venv`, **2 of 3 tests in `tests/test_cosmic_quantum.py` fail with `ModuleNotFoundError: No module named 'pennylane'`**. Even if installed, `_lazy_load()` hardcodes `qml.device("default.qubit", wires=4)` (`line 32`), so calling `distill_entropy(qubits=6)` fails with a wire-count error. Additionally, `test_quantum_distillation_success` (`tests/test_cosmic_quantum.py:24`) uses a tautological assertion `assert result["source"] in ["braket_local", "vae_fallback"]` that cannot distinguish success from fallback.
  - **Disposition**: **Fix now** (check `force_fallback` before `_lazy_load()`, wrap `_lazy_load()` inside `try/except ImportError` so fallback degrades gracefully, create the device dynamically for `wires=qubits` or declare optional `[quantum]` extra in `pyproject.toml`, and tighten tests) | **Upstream lesson**: Never place optional-dependency imports outside the fallback error boundary.

- **F-08 [HIGH — Contract Bug] `generateIntentionalHash` Returns 128 Hex Characters Instead of 64**
  - **Sources**: `app/utils/sovereign-hash.ts:16, 30-32`, `app/utils/__tests__/sovereign-hash.test.ts:6`, `1-4-sovereign-local-hashing.md:16` (AC 1.4.4)
  - **Evidence**: `sovereign-hash.ts:32` calls `blake2bHex(rawInput)` with no `outlen` argument. `blakejs`'s `blake2bHex(input, key, outlen)` defaults `outlen` to 64 bytes = **128 hex characters**, contradicting AC 1.4.4 ("64-character hex fingerprint"), the JSDoc (`sovereign-hash.ts:16`), and `sovereign-hash.test.ts:6` (`expect(hash).toHaveLength(64)`). Calling `blake2bHex(rawInput, undefined, 32)` produces the required 32-byte / 64-hex-character fingerprint.
  - **Disposition**: **Fix now** (pass `outlen = 32` to `blake2bHex(rawInput, undefined, 32)` and verify `sovereign-hash.test.ts` passes) | **Upstream lesson**: Run every story's unit tests in CI before marking the story `done`.

- **F-09 [MEDIUM — Verification Gap] Epic 1 Test Suites Excluded from CI & Incomplete Runtime Coverage**
  - **Sources**: `.github/workflows/ci.yml:95-98`, `tests/test_environment_mcp.py:1-35`, `tests/factory/astro_kgv.json:1-13`
  - **Evidence**:
    1. `.github/workflows/ci.yml` does not run `tests/test_environment_mcp.py`, `tests/test_cosmic_quantum.py`, `gateway/` (`go test -race ./...`, tracked in Story 11.2), or `app/` Jest tests.
    2. `tests/test_environment_mcp.py` only asserts tool/resource registration (`list_tools`, `list_resources`) and checks 1 single KGV vector (`London_2026_05_14_1200`); it never executes `get_planetary_resonance` or `get_current_cosmic_context`.
  - **Disposition**: **Fix now** (add `tests/test_environment_mcp.py` and `tests/test_cosmic_quantum.py` to CI core suite once F-07 is fixed; add execution tests for `get_planetary_resonance` and `get_current_cosmic_context` with mocked OSINT feeds) | **Upstream lesson**: Any new test file added by a story must be wired into CI in the same PR.

---

## Behavior verification

| Story | Command / Runtime Probe | Observed Result |
|---|---|---|
| **1.1** (`gateway/`) | `cd gateway && go test -v -race -bench=BenchmarkPQCMiddleware -benchmem ./...` | **PASS** (7/7 unit tests pass under `-race`; `BenchmarkPQCMiddleware-12: 4930 ns/op`, ~0.005ms, well below 20ms NFR2). **Gap**: No test mounts `main.go`'s full Chi router stack (`CacheMiddleware` before `AuthMiddleware`, unguarded `cache` map) or tests rotating a key older than 5s. |
| **1.2** (`environment.py`) | `.venv/bin/pytest tests/test_environment_mcp.py -v` + direct runtime invocation of `get_planetary_resonance(51.5074, -0.1278, "2026-05-14 12:00:00")` and `get_current_cosmic_context()` | **PASS** (4/4 unit tests pass; runtime probe returned `status: ready`, `AC: 153.365728`, `MC: 54.482125`, `DC: 333.365728`, `IC: 234.482125`, `2` intersections, `12` aspects; `get_current_cosmic_context()` returned valid JSON with `sun_lon: 253.3347` and clean offline fallback). |
| **1.3** (`cosmic.py`) | `.venv/bin/pytest tests/test_cosmic_quantum.py -v` | **FAIL (2/3 failed)**: `test_quantum_distillation_fallback` and `test_quantum_distillation_success` both raise `ModuleNotFoundError: No module named 'pennylane'` at `engine/modules/cosmic.py:29` via line `41`. |
| **1.4** (`sovereign-hash.ts`) | `cd app && npx jest utils/__tests__/sovereign-hash.test.ts` + Node probe of `app/node_modules/blakejs` | **NARROWED (not executable locally)**: `jest` binary and `blakejs` package are absent from `app/node_modules` despite being listed in `app/package.json:17,29`. Code inspection confirmed F-08 (`blake2bHex(rawInput)` returns 128 hex chars instead of 64) and raw PII transmission in `app/App.tsx:138-139`. |

---

## Previous-retro follow-through

No prior epic retrospective exists — Epic 1 is the first epic in `sprint-status.yaml` (no Epic 0 retro exists). Note that `epic-2-retro-2026-12-05.md` was executed earlier for Epic 2 (a *later* epic); shared-core overlaps (`gateway/main.go` cache mutex + CI `go test -race`, and `app/App.tsx` raw PII transmission) are cross-referenced to Epic 11 Stories 11.1 and 11.2 rather than duplicated here.

---

## Action items

All remediation and spec-reconciliation items below are **proposed, not auto-applied** — awaiting human approval to schedule into the dev loop (e.g., Epic 11 or follow-up stories).

| # | Action | Type | Owner | Finding(s) |
|---|---|---|---|---|
| 1 | Move `CacheMiddleware` inside the authenticated route group (or key/bypass on auth) in `gateway/main.go:62,78`, fix the unlocked read of `globalRegistry.LastRotated` (`gateway/main.go:93`), and add a router-level test proving unauthenticated `GET` cannot hit cached protected responses | Proposed remediation | Amelia | F-01 |
| 2 | Track `RotatedAt` on `KeyPair` in `gateway/pqc_middleware.go:97,134` so the 5s grace window is measured from rotation time rather than `CreatedAt`, and add a regression test rotating a key older than 5s | Proposed remediation | Amelia | F-06 |
| 3 | Fix `QuantumSidecar.distill_entropy()` in `engine/modules/cosmic.py:26-47` to check `force_fallback` before `_lazy_load()`, catch `ImportError` inside fallback handling, size `wires=qubits` dynamically, declare optional `[quantum]` deps in `pyproject.toml` (or mock-gate), and tighten `tests/test_cosmic_quantum.py` so all 3 tests pass cleanly | Proposed remediation | Amelia | F-07 |
| 4 | Fix `generateIntentionalHash()` in `app/utils/sovereign-hash.ts:32` to pass `outlen=32` (`blake2bHex(rawInput, undefined, 32)`) so it returns a 64-character hex fingerprint matching AC 1.4.4 and `sovereign-hash.test.ts:6` | Proposed remediation | Amelia | F-08 |
| 5 | Close `httpx.Client` in `EnvironmentalService` (`engine/modules/environment.py:125,282,309`) via context manager, replace deprecated `datetime.utcnow()` (`line 296`), and add runtime execution tests for `get_planetary_resonance` and `get_current_cosmic_context` | Proposed remediation | Amelia | F-03, F-09 |
| 6 | Untrack `gateway/gateway-bin` (10 MB binary) and ignore it in `.gitignore`; reconcile Story `1-1` review checkboxes / truncated lines 81–90 and Story `1-2`/`1-3` `Status: review` headers against `sprint-status.yaml` | Proposed remediation | Amelia | F-04 |
| 7 | Reconcile `epics.md` (Stories 1.1–1.3) and story ACs against the intended Phase 1 simulation scope (PQC signaling vs real TLS/KEM, 3° orb vs 50 km geodesic radius, Hadamard mock vs Braket AS-SQD/Epstein-Nesbet & 10s latency fallback), and decide whether `X-PQC-Active` and `Astro-Expert` MCP need active consumers | Proposed spec reconciliation | John | F-02, F-05 |
| 8 | Wire `tests/test_environment_mcp.py` and `tests/test_cosmic_quantum.py` into `.github/workflows/ci.yml` (complementing Epic 11 Story 11.2's `go test -race ./...` gate) so Epic 1 regressions cannot land silently | Process / CI gate | Murat | F-09 |

---

## Acceptance verdict

- **Verdict**: `accepted-with-open-items` (**human override** by `oalsysd` on 2026-12-05; machine verdict was `rejected`)
- **Criteria**: `declared` (`epics.md:121-197`, FR1, FR2, FR4, FR16, FR17, FR19, NFR2–NFR4, NFR7, and Story 1.1–1.4 ACs)
- **Basis**: All 4 Epic 1 stories are marked `done` in `sprint-status.yaml` (`pending_stories: []`). The machine verdict was `rejected` due to four open findings tracked in the Action Items above and in Epic 11:
  1. **Security (F-01)**: `CacheMiddleware` runs before `AuthMiddleware` in `gateway/main.go:62,78`, allowing unauthenticated `GET` requests to bypass API-key authentication via cached responses.
  2. **Broken tests & runtime crash (F-07)**: `tests/test_cosmic_quantum.py` fails 2/3 tests (`ModuleNotFoundError: No module named 'pennylane'`) because `_lazy_load()` executes outside the fallback error boundary even when `force_fallback=True`.
  3. **Privacy & contract violation (F-08 + Epic 11 Story 11.1)**: `app/App.tsx:138-139` transmits raw `full_name` and `birth_date` in plain text (violating AC 1.4.3 / FR17), `intentional_hash` is ignored by the backend, and `sovereign-hash.ts:32` returns 128 hex characters instead of 64 (violating AC 1.4.4).
  4. **Unreconciled declared ACs (F-05)**: Stories 1.1, 1.2, and 1.3 leave core declared requirements (real PQC TLS, 50 km geodesic radius, Braket AS-SQD/Epstein-Nesbet + 10s fallback) unimplemented without reconciling `epics.md`.

Per the retrospective governance rule (*a human decision always overrides the machine verdict*), the final recorded verdict is **`accepted-with-open-items`** with all 8 action items tracked as `open` in `sprint-status.yaml`.

---

## Open questions

1. ~~**Epic 11 folding**~~: Resolved on 2026-12-05 — folded into Epic 11 in `_bmad-output/initiative-lottery-engine/archive-v6/epics.md`: Action Item 4 (F-08) into Story 11.1; Action Items 1, 2, and `gateway/gateway-bin` cleanup (F-01, F-04, F-06) into Story 11.2; Action Items 3, 5, and 8 (F-03, F-07, F-09) into Story 11.6. Action Item 7 (spec reconciliation) remains a standalone process/doc decision.
2. **Simulation scope vs full implementation (F-05)**: For Stories 1.1 (PQC signaling), 1.2 (3° orb vs 50 km geodesic radius + MCP consumer), and 1.3 (Braket AS-SQD / Epstein-Nesbet), do you want to reconcile `epics.md` down to the current simulation/MVP scope, or schedule follow-up stories to implement the full declared ACs?
3. ~~**Verdict override**~~: Resolved — overridden to `accepted-with-open-items` by `oalsysd` on 2026-12-05.
