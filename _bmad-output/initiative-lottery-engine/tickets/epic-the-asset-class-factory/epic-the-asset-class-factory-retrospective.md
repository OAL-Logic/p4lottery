---
epic: 4
date: 2026-12-05
verdict: accepted-with-open-items
criteria: declared
headless: false
---

# Epic 4 Retrospective: The Asset Class Factory (Forensic Integrity)

## Epic Summary

- **Epic:** Epic 4 — The Asset Class Factory (Forensic Integrity) (`_bmad-output/initiative-lottery-engine/archive-v6/epics.md:323-378`, `_bmad-output/initiative-lottery-engine/archive-v6/epic-4-context.md`)
- **FRs covered:** FR11, FR12, FR13, FR14, FR15, FR18
- **Diff range:** `53ae465^..fc34c80` (7 commits, 0 merges, 0 binary revisions; verified via `git_evidence.py`)
- **Stories completed (4/4, `pending_stories: []`):**
  - `4-1-immutable-forensic-audit-ledger` — `53ae465`, spec: `spec-4-1-immutable-forensic-audit-ledger.md`
  - `4-2-forensic-replay-geodesic-ghosting` — `53ae465` (backend bleed), `60e1763` (frontend), `a614483` (review tests), spec: `spec-4-2-forensic-replay-geodesic-ghosting.md`
  - `4-3-swarm-based-kelly-optimizer` — `3b9c44e`, spec: `spec-4-3-swarm-based-kelly-optimizer.md`
  - `4-4-intelligence-narrative-obsidian-export` — `fc34c80`, spec: `spec-4-4-intelligence-narrative-obsidian-export.md`
- **Other commits in range:**
  - `60e1763` — `refactor: implement forensic replay and geodesic ghosting visualization` (unlabelled Story 4.2 frontend implementation + `data/` artifacts)
  - `9aca7ac` — `feat: initialize sprint status tracking configuration and progress` (marked `4-2` done; appended Story 4.2 deferred items `DW-11`, `DW-12`)
  - `50a8655` — `feat: add deferred work tracking artifact for implementation phase` (deleted Story 4.2's `DW-11`/`DW-12` from `deferred-work.md`)
- **Post-epic commits touching Epic 4 files (`fc34c80..HEAD`):**
  - `6b578ed` — updated `engine/modules/ledger.py:24-26` from `PROJECT_ROOT / "data"` to `DATA_DIR` for frozen/portable path resolution
  - `de79f8e` — Story 2.4 review patches on `app/App.tsx` and `app/stores/useResonanceStore.ts` (unrelated to Epic 4 logic)

### Evidence Inventory

| Artifact | Status | Source |
|----------|--------|--------|
| Epic spec & declared ACs | Available | `_bmad-output/initiative-lottery-engine/archive-v6/epics.md:323-378`, `_bmad-output/initiative-lottery-engine/archive-v6/epic-4-context.md` |
| Story specs (4/4) | Available | `_bmad-output/implementation-artifacts/spec-4-{1,2,3,4}-*.md` |
| Diff range & git metrics | Available | `53ae465^..fc34c80` via `git_evidence.py` (7 commits, 32 files, 0 merges, 0 binary revisions) |
| Sprint status | Available | `_bmad-output/initiative-lottery-engine/archive-v6/sprint-status.yaml` (`epic-4: done`, `pending_stories: []`, `epic-4-retrospective: optional`) |
| Previous retrospectives | Available | `epic-1-retro-2026-12-05.md`, `epic-2-retro-2026-12-05.md`, `epic-3-retro-2026-12-05.md` (20 open action items across Epics 1–3) |
| Session logs (`bmad-loop` archives) | Available | `.bmad-loop/archive/20261109-060256-c87f.tar.gz` (4.1 + 4.2 attempt 1), `20261111-213917-bd18.tar.gz` (4.2 recovery), `20261112-101507-9d20.tar.gz` (4.3 + 4.4) |
| Stale legacy story stubs | Present | `_bmad-output/implementation-artifacts/4-1-confidence-saliency-layer.md`, `4-2-3d-interactive-correlation-map.md` (pre-v11.0 stubs, unused) |
| `bmad-review` sub-skill | Narrowed inline | Ran adversarial, edge-case, and verification-gap lenses inline over the full ~750-line Epic 4 diff |

---

## Findings

### Aggregate Views

#### 1. Architecture Delta — Epic-Wide Integration Cliff (Isolated Library Primitives)

- **[medium] Zero production wiring across the 4-story chain (`ForensicLedger` → `build_replay` → `SpatialRetina` → `export_to_obsidian` → `parseEvidenceLink`)**
  - **Sources:** `engine/modules/ledger.py:89,157`; `engine/modules/replay.py:20`; `engine/swarm/kelly.py:33`; `engine/modules/obsidian_export.py:28`; `app/utils/evidence-link.ts:14,48`; `app/stores/useResonanceStore.ts:111`; `app/App.tsx:219-227`; `app/app.json:6`.
  - **Evidence:** Cross-repo `grep` across `engine/`, `app/`, `gateway/`, `desktop/`, and `tui/` confirms:
    1. `ForensicLedger.capture()` has **0 production callers** (only `replay.py` and `obsidian_export.py` import `ForensicLedger`).
    2. `build_replay()` is exposed over **no API endpoint or gateway channel**; `useResonanceStore.loadReplay()` has **0 production callers**, leaving the `FORENSIC REPLAY` button (`app/App.tsx:219-227`, `disabled={!replay}`) permanently disabled at runtime.
    3. `engine/swarm/kelly.py:confidence_leverage()` has **0 production callers**; the dashboard calls the TS mirror (`app/utils/kelly.ts:26`) using REST `result.confidence` and a manual balance field rather than MARL swarm consensus or a vault backend.
    4. `export_to_obsidian()` has **0 production callers** (no `./p4lottery` subcommand, API route, or UI button).
    5. `parseEvidenceLink()` and `matchesReplay()` have **0 production callers**; `app/app.json:6` registers `"scheme": "lottery"`, but nothing in `app/` listens to Expo `Linking` URLs or triggers Forensic Replay.
  - **Root cause:** Every story spec (`spec-4-1:34`, `spec-4-2:41`, `spec-4-3:41`, `spec-4-4:41`) placed shared-seam edits (ticket generation, Go gateway, REST API, CLI, `MANIFOLD_STATE`) in its **Never** section, so all four stories passed isolated review while leaving no end-to-end user path.
  - **Disposition:** *Defer / Product decision* (decide whether to schedule a wiring story or scope Epic 4 as library primitives). **Upstream lesson:** When individual story `Never` clauses forbid touching shared seams, require an explicit integration story in the epic.

#### 2. Spec-to-Implementation Reconciliation

- **[medium] FR18 (cryptographic algorithm rotation without interrupting live swarm) silently dropped from Story 4.1**
  - **Sources:** `_bmad-output/initiative-lottery-engine/archive-v6/epics.md:116` (`FR18: Epic 4 Story 4.1`), `_bmad-output/initiative-lottery-engine/archive-v6/epic-4-context.md:20`, `engine/modules/ledger.py:64-65`.
  - **Evidence:** `epic-4-context.md:20` requires: *"Ledger/crypto algorithms must be rotatable without interrupting the live predictive swarm."* `engine/modules/ledger.py:64-65` hardcodes `hashlib.sha256(...)` with no per-row algorithm column or rotation hook, and `spec-4-1` omitted FR18 from its tasks and ACs.
  - **Disposition:** *Propose spec reconciliation* (either reconcile FR18 out of Story 4.1 / defer algorithm agility to a future hardening story, or add a `hash_alg` column). **Upstream lesson:** Verify every mapped FR in `epics.md` appears in at least one story's `<intent-contract>` before locking the spec.

- **[low] Story 4.1 did not adopt Epic 3's `JsonlLedger` / `HibernationMonitor` (`DW-7` / `epic-3-retro-item-18`)**
  - **Sources:** `spec-4-1:34` (`Never: no changes to JsonlLedger/HibernationMonitor`), `engine/swarm/hibernation.py`, `deferred-work.md:49-55`.
  - **Evidence:** Already tracked in `epic-3-retro-item-18`. Recorded here as an accepted Epic 4 boundary deferral so it is not double-counted.
  - **Disposition:** *Accept as-is* (tracked under `epic-3-retro-item-18`).

#### 3. Duplication Map

- **[low] Manual Python/TS duplication for Kelly sizer and radial shader math, plus duplicated `_pulse` helper**
  - **Sources:** `engine/swarm/kelly.py:13-67` vs `app/utils/kelly.ts:3-49` vs `engine/modules/kelly_bankroll.py:84-100`; `app/utils/ghost.ts:61-69` vs `app/components/SpatialRetina.tsx:55-60`; `engine/modules/ledger.py:80-86` vs `engine/swarm/hibernation.py`.
  - **Evidence:** `app/utils/kelly.ts` mirrors `engine/swarm/kelly.py` with parity checked only via hand-copied literals in two separate test suites (`tests/test_swarm_kelly.py` and `app/utils/__tests__/kelly.test.ts`). `ghost.ts:61-69` mirrors the GLSL radial deformation formula `7 + 1.8 * field` at `t = 0`. `_pulse()` in `ledger.py:80-86` duplicates the lazy telemetry helper in `engine/swarm/hibernation.py`.
  - **Disposition:** *Fix now (CI contract test for parity)*; *Defer* (`_pulse` helper consolidation tracked in `epic-3-retro-item-19`).

#### 4. God-Class / Size Growth

- **[low] Continued growth in `app/App.tsx` (679 lines, +51 net) and `app/components/SpatialRetina.tsx` (519 lines, +51 net)**
  - **Sources:** `git_evidence.py` (`app/App.tsx` +53/-2, `app/components/SpatialRetina.tsx` +52/-1, `app/stores/useResonanceStore.ts` +35/-0); `wc -l` at HEAD.
  - **Evidence:** `App.tsx` continues accumulating feature panels (Forensic Replay toggle, Confidence Leverage panel) inside a single component with a selectorless `useResonanceStore()` call (`app/App.tsx:33-50`). `engine/modules/ledger.py` (275 lines) is cohesive and healthy; `SpatialRetina.tsx:310-325` cleanly disposes `ghostGeom` and `ghostMaterial` (a positive improvement over pre-existing Epic 2 leaks).
  - **Disposition:** *Defer* (tied to Epic 2 retro `epic-2-retro-item-6` decision on legacy `app/` vs Epics 6–9 Web PWA).

#### 5. Pattern Divergence & Hygiene

- **[medium] Zero CI coverage for all 9 Epic 4 test files (4 Python, 5 Bun/TS)**
  - **Sources:** `.github/workflows/ci.yml:95-98` (only runs 5 core pytest files; no `app/` Bun test job exists).
  - **Evidence:** None of `tests/test_forensic_ledger.py`, `tests/test_forensic_replay.py`, `tests/test_swarm_kelly.py`, `tests/test_obsidian_export.py`, or `app/utils/__tests__/{ghost,replay-store,kelly,vault-balance-store,evidence-link}.test.ts` execute on push/PR.
  - **Disposition:** *Fix now* (wire the 4 Python suites into `.github/workflows/ci.yml`). **Upstream lesson:** Add new test files to CI in the same commit that introduces them.

- **[medium] Story 4.2 deferred items (`DW-11`, `DW-12`) silently deleted in commit `50a8655` and overwritten by Story 4.3**
  - **Sources:** `git show 9aca7ac`, `git show 50a8655`, `git show 3b9c44e`, `_bmad-output/initiative-lottery-engine/deferred-work.md:81-95`.
  - **Evidence:** `9aca7ac` appended Story 4.2's two deferred items (`DW-11`: replay payload delivery, `DW-12`: `SpatialRetina` render coverage); `50a8655` reverted/deleted those 16 lines; `3b9c44e` (Story 4.3) then reused `DW-11` and `DW-12`, erasing Story 4.2's deferred work from the tracker.
  - **Disposition:** *Fix now* (restore Story 4.2's two deferred items to `deferred-work.md`).

- **[low] Commit boundary bleed, `data/` file pollution, and `bmad-loop` Story 4.2 recovery friction**
  - **Sources:** `git show --stat 53ae465`, `git show --stat 60e1763`, `.bmad-loop/archive/20261111-213917-bd18.tar.gz` (`ATTENTION`, `state.json`).
  - **Evidence:** Commit `53ae465` (`story 4-1`) bundled Story 4.2's backend (`engine/modules/replay.py`, `tests/test_forensic_replay.py`, `spec-4-2`) plus `data/.last_fetch_*`; commit `60e1763` committed `data/inspections/*.json` and `data/.last_fetch_*` (same root cause as Story 11.5). The `20261111-213917-bd18` archive shows Story 4.2 (under a typoed key `4-2-4-2-forensic-replay-geodesic-ghosting`) paused with a baseline mismatch (`3fa3d7382a52` vs `1f65e42461d8`) after out-of-loop commits, requiring `--accept-baseline` recovery.
  - **Disposition:** *Accept as-is* (`data/` hygiene tracked in Story 11.5; `4-2-4-2-` key already corrected in `sprint-status.yaml`).

---

### Diff-Scope Review Lenses (Adversarial, Edge-Case, Verification-Gap)

- **[medium] `export_to_obsidian()` writes raw `narrative` to disk without PII redaction (Policy & Adversarial)**
  - **Sources:** `engine/modules/obsidian_export.py:28-55,73`; `AGENTS.md` (Privacy & No-PII Policy Rule 4).
  - **Evidence:** `AGENTS.md` requires any Markdown export written to disk to redact raw PII (`[REDACTED PII]`). `export_to_obsidian()` writes `narrative.strip()` verbatim to `evidence-<seq>-<hash12>.md` without invoking a redaction pass, and hardcodes `source-strategy: "synapse"` (`obsidian_export.py:47`) even when `ledger` entry `metadata` contains the actual strategy.
  - **Disposition:** *Fix now* (add PII redaction guard in `obsidian_export.py` and read `source-strategy` from `metadata` with `"synapse"` fallback).

- **[low] `app/App.tsx` local `balanceText` shadows `useResonanceStore.vaultBalance` (Edge-Case)**
  - **Sources:** `app/App.tsx:51,57-62,362-371`.
  - **Evidence:** `balanceText` initializes once from `vaultBalance` via `useState(String(vaultBalance))` and drives `leverage` via `typedBalance`. External store updates to `vaultBalance` would not refresh `balanceText`. Benign today because only this `TextInput` calls `setVaultBalance`.
  - **Disposition:** *Accept as-is* (document as known coupling if a vault backend is later wired).

- **[low] `SpatialRetina.tsx:390` passes unclamped `state.delta` to `stepFadeProgress` (Edge-Case)**
  - **Sources:** `app/components/SpatialRetina.tsx:390` vs `app/utils/muon-strike.ts` (`MAX_FRAME_DELTA_S`).
  - **Evidence:** Tab-switch frame spikes (`state.delta > GHOST_FADE_S`) snap the fade transition directly to 1.0 in a single frame instead of animating smoothly.
  - **Disposition:** *Defer*.

- **[low] `ForensicLedger.capture()` models `ticket` as flat `Sequence[int]` without a dedicated bonus-ball field (Game Compatibility)**
  - **Sources:** `engine/modules/ledger.py:159,166-169`; `AGENTS.md` (Global Game Compatibility).
  - **Evidence:** Handles 0-indexed pools (Lotomania `0..99`) and arbitrary `k` cleanly, while multi-pool games (Powerball 5/69 + 1/26) must carry bonus balls inside `metadata`.
  - **Disposition:** *Accept as-is*.

---

## Behavior Verification

All Epic 4 unit suites and a live cross-story Python-to-TypeScript end-to-end check were executed directly against HEAD:

1. **Python unit suites:** `.venv/bin/python -m pytest tests/test_forensic_ledger.py tests/test_forensic_replay.py tests/test_swarm_kelly.py tests/test_obsidian_export.py -v` → **62 passed, 0 failed** (8.31s).
2. **TypeScript unit suites:** `cd app && bun test utils/__tests__/ghost.test.ts utils/__tests__/replay-store.test.ts utils/__tests__/kelly.test.ts utils/__tests__/vault-balance-store.test.ts utils/__tests__/evidence-link.test.ts` → **37 passed, 0 failed** (79 `expect()` calls, 78ms).
3. **No-PII guardrail:** `python3 scripts/check_no_pii.py` → **PASSED**.
4. **End-to-end cross-story Python → TypeScript runtime check (3 game archetypes):**
   - Captured tickets in a fresh DuckDB `ForensicLedger` for **Mega-Sena** (`6/60`), **Lotofácil** (`15/25`), and **Lotomania** (`00–99`, 0-indexed), verified chain via `build_replay()`, exported Markdown via `export_to_obsidian()`, extracted `evidence-link` from frontmatter, computed `confidence_leverage()`, and piped JSON + links directly into `bun` (`parseReplayPayload`, `ghostGeometry`, `parseEvidenceLink`, `matchesReplay`, `confidenceLeverage`).
   - **Observed output:**
     - `OK br/mega-sena: seq=1 geom_floats=11232 stake=75.00000000000001 active=true`
     - `OK br/lotofacil: seq=2 geom_floats=11232 stake=50 active=true`
     - `OK br/lotomania: seq=3 geom_floats=11232 stake=0 active=false`
   - **Limitation noted:** Live React Native / R3F rendering of `SpatialRetina` ghost fade and `App.tsx` Confidence Leverage panel was not exercised (no UI render harness in `app/`).

---

## Previous-Retro Follow-Through

Checked all 20 open action items in `_bmad-output/initiative-lottery-engine/archive-v6/sprint-status.yaml` belonging to Epics 1, 2, and 3 against `git log 077ff8c..HEAD` (only retro docs, Epic 11 backlog planning stories `11.1–11.6`, and `.gitignore` changed since those retrospectives). **No prior-epic items have landed yet; 0 status transitions are proposed for `--set-action-status`.**

| Item ID | Evidence Checked | Proposed Status |
|---------|------------------|-----------------|
| `epic-2-retro-item-2-exempt-telemetry-and-upgrade-websocket-f` | No evidence found in `gateway/main.go` (scheduled in Story 11.2, `backlog`) | _(no change)_ |
| `epic-2-retro-item-3-redact-pii-parameters-in-basestrategy-su` | No evidence found in `engine/strategies/__init__.py` or `app/App.tsx` (scheduled in Story 11.1, `backlog`) | _(no change)_ |
| `epic-2-retro-item-4-gate-simulate_muon_strike_detailed-and-g` | No evidence found in `engine/strategies/__init__.py` (scheduled in Story 11.3, `backlog`) | _(no change)_ |
| `epic-2-retro-item-5-fix-post-games-br-lotomania-suggest-http` | No evidence found in API/app (scheduled in Story 11.4, `backlog`) | _(no change)_ |
| `epic-2-retro-item-6-reconcile-epics-md-stories-2-1-2-4-and-2` | No evidence found in `epics.md` | _(no change)_ |
| `epic-2-retro-item-7-enforce-boundary-verification-gate-befor` | No evidence found in `.github/workflows/ci.yml` | _(no change)_ |
| `epic-1-retro-item-8-move-cachemiddleware-inside-the-authenti` | No evidence found in `gateway/main.go` (scheduled in Story 11.2, `backlog`) | _(no change)_ |
| `epic-1-retro-item-9-track-rotatedat-on-keypair-in-gateway-pq` | No evidence found in `gateway/pqc_middleware.go` | _(no change)_ |
| `epic-1-retro-item-10-fix-quantumsidecar-distill_entropy-in-en` | No evidence found in `engine/modules/cosmic.py` (scheduled in Story 11.6, `backlog`) | _(no change)_ |
| `epic-1-retro-item-11-fix-generateintentionalhash-in-app-utils` | No evidence found in `app/utils/sovereign-hash.ts` (scheduled in Story 11.1, `backlog`) | _(no change)_ |
| `epic-1-retro-item-12-close-httpx-client-in-environmentalservi` | No evidence found in `engine/modules/environment.py` (scheduled in Story 11.6, `backlog`) | _(no change)_ |
| `epic-1-retro-item-13-untrack-gateway-gateway-bin-10-mb-binary` | No evidence found (`gateway/gateway-bin` unchanged) | _(no change)_ |
| `epic-1-retro-item-14-reconcile-epics-md-stories-1-1-1-3-and-s` | No evidence found in `epics.md` | _(no change)_ |
| `epic-1-retro-item-15-wire-tests-test_environment_mcp-py-and-t` | No evidence found in `.github/workflows/ci.yml` | _(no change)_ |
| `epic-3-retro-item-16-filter-hibernated-agent_ids-out-of-swarm` | No evidence found in `engine/swarm/cluster.py` | _(no change)_ |
| `epic-3-retro-item-17-add-cryptography-to-pyproject-toml-depen` | No evidence found in `pyproject.toml` or `engine/swarm/distillation.py` | _(no change)_ |
| `epic-3-retro-item-18-bridge-hibernationmonitor-engine-swarm-h` | No evidence found in `engine/swarm/hibernation.py` or `engine/modules/ledger.py` | _(no change)_ |
| `epic-3-retro-item-19-guard-setmanifoldstate-against-stale-out` | No evidence found in `app/stores/useResonanceStore.ts` | _(no change)_ |
| `epic-3-retro-item-20-wire-tests-test_swarm_cluster-py-tests-t` | No evidence found in `.github/workflows/ci.yml` | _(no change)_ |
| `epic-3-retro-item-21-reconcile-epics-md-stories-3-1-3-5-and-s` | No evidence found in `epics.md` | _(no change)_ |

---

## Action Items

All items below are **proposed** (not auto-applied); human confirmation decides execution.

| # | Type | Action | Owner |
|---|------|--------|-------|
| 1 | Remediation (CI) | Wire `tests/test_forensic_ledger.py`, `tests/test_forensic_replay.py`, `tests/test_swarm_kelly.py`, and `tests/test_obsidian_export.py` into `.github/workflows/ci.yml` and add a cross-language Python-to-TS contract test for `build_replay`, `export_to_obsidian`, and `confidence_leverage` parity | Murat |
| 2 | Remediation (Code) | Add PII redaction guard to `export_to_obsidian()` in `engine/modules/obsidian_export.py` before writing narrative Markdown to disk, and read `source-strategy` from ledger entry `metadata` when present | Amelia |
| 3 | Remediation (Hygiene) | Restore Story 4.2's two deleted deferred items (replay payload delivery to `useResonanceStore` and `SpatialRetina` render coverage, lost in commit `50a8655`) into `_bmad-output/initiative-lottery-engine/deferred-work.md`, and remove stale pre-v11.0 `4-1-confidence-saliency-layer.md` and `4-2-3d-interactive-correlation-map.md` stubs | Amelia |
| 4 | Product / Scope Decision | Decide whether to schedule an integration story wiring Epic 4 primitives end to end (`ForensicLedger.capture()` in ticket generation, replay transport to `loadReplay()`, `lottery://evidence/` Expo `Linking` handler, and `./p4lottery` Obsidian export trigger) or formally scope Epic 4 as library primitives | John |
| 5 | Spec Reconciliation | Reconcile `_bmad-output/initiative-lottery-engine/archive-v6/epics.md` (FR18 crypto algorithm rotation in Story 4.1 and Stories 4.1–4.4 ACs) and `epic-4-context.md` against the as-built SHA-256 tamper-evident ledger and library-primitive boundaries | John |
| 6 | Process | Prevent cross-story integration cliffs in `bmad-loop` specs: require an explicit wiring/integration story per epic whenever individual story `Never` clauses forbid modifying shared seams (API, gateway, CLI, store) | Winston |

---

## Acceptance Verdict

- **Verdict:** `accepted-with-open-items`
- **Criteria basis:** `declared` (`_bmad-output/initiative-lottery-engine/archive-v6/epics.md:323-378` and `spec-4-1..4-4`)
- **Evidence:**
  - All 4 stories in Epic 4 are `done` in `sprint-status.yaml` (`pending_stories: []`).
  - All 62 Python tests and 37 TypeScript tests pass, `check_no_pii.py` passes, and live cross-story Python-to-TS execution (`ForensicLedger` → `build_replay` → `export_to_obsidian` → `parseEvidenceLink` / `matchesReplay` / `ghostGeometry` / `confidenceLeverage`) succeeded bit-exact across 3 game archetypes (`br/mega-sena`, `br/lotofacil`, `br/lotomania`).
  - No blocking runtime crashes or data-corruption defects exist in the delivered code.
  - Open items are tracked and routed: missing CI wiring, missing PII redaction in `obsidian_export.py`, deleted Story 4.2 deferred items in `deferred-work.md`, FR18 spec reconciliation, and the explicit product decision on end-to-end wiring vs library-primitive scope.

---

## Open Questions

1. **Epic 4 wiring vs library-primitive scope (Action Item 4):** Given the pivot toward the Web PWA (Epics 6–9) and Epic 11 shared-core remediation, do you want to wire `ForensicLedger.capture()`, replay transport, `lottery://` deep-link handling, and `./p4lottery` Obsidian export now, or formally scope Epic 4 (alongside Epic 3) as library primitives?
2. **FR18 cryptographic algorithm agility (Action Item 5):** Should `ForensicLedger` add a `hash_alg` column (e.g. `sha256` / `blake2b`) for algorithm rotation, or should FR18 be reconciled in `epics.md` as satisfied by the Go gateway's PQC key rotation (Epic 1)?
3. **Team discussion (Phase 3):** Would you like to run an optional `bmad-party-mode` team discussion seeded with these findings?
