---
type: proposal
title: "Sprint Change Proposal — Cross-Artifact Scope Reconciliation & Epic 11 Prioritization"
created: 2026-12-06
id: SCP-2026-12-05
project: lottery-engine
date: '2026-12-05'
status: approved
approved_by: oalsysd
scope_classification: Moderate
selected_approach: Option 1 — Direct Adjustment
trigger: Cross-artifact scope conflicts surfaced by the implementation readiness gate + decision to pull Epic 11 ahead of Epics 8–10 right after Story 7.4
approved_proposals: [1, 2, 3, 4, 5, 6]
---

# Sprint Change Proposal — Cross-Artifact Scope Reconciliation & Epic 11 Prioritization

## 1. Issue Summary

### Problem Statement
During the pre-refresh implementation readiness gate on `2026-12-05`, six cross-artifact scope, contract, and traceability conflicts were identified across `_bmad-output/planning-artifacts/`, `_bmad-output/specs/`, and `_bmad-output/initiative-lottery-engine/archive-v6/sprint-status.yaml`, alongside a priority shift to pull **Epic 11** (Shared-Core Remediation from Epics 1 & 2 Retrospectives) ahead of **Epics 8–10** immediately after Story `7-4` closes Epic 7.

### Discovery Context
Triggered while running `/bmad-sprint-planning` readiness validation ahead of refreshing `sprint-status.yaml` after consolidating legacy v10 stories into Epic 0 and adding Epic 12 (`e5f0da5`).

### Supporting Evidence
1. **Impossible `AD-4` covering-design source:** `epics.md` (Story 8.1), `ARCHITECTURE-SPINE.md` (`AD-4`), `spec-lottery-analytics-web-app/SPEC.md`, and `web-pwa-contracts.md` Section 4 assume MIT `WynandVStaden/covering-design-records` distributes block lists (`compile-wheels.ts` -> `/data/wheels/`). However, `spec-lottery-analytics-web-app.md` and `web/scripts/build-covering-designs.mjs` confirm the upstream repository publishes record sizes and recipes only (no La Jolla block lists); `web/scripts/build-covering-designs.mjs` and `web/src/contracts/index.ts` already implement a verified dual-source compiler (`mit-records` when `COVERING_RECORDS_DIR` supplies components, `generated-verified` exhaustively verified greedy+pruned covers otherwise) emitting 0-based `CoveringDesignV1` files to `web/public/data/covering/`.
2. **Missing `### Story 1.5` heading & `FR18` drift:** `1-5-zero-downtime-crypto-rotation` is `done` in `sprint-status.yaml`, exists as `_bmad-output/initiative-lottery-engine/tickets/epic-the-resonance-bridge/tickets/story-zero-downtime-crypto-rotation-plan.md`, and is referenced on `epics.md` line 158, but `## Epic 1` stops at Story 1.4 and `FR18` is mapped to Epic 4 Story 4.1 (`epics.md` line 116).
3. **Parser collision on `## Epic 0`:** `sprint_plan.py`'s `EPIC_RE` matches `^#{1,3}\s*Epic\s+(\d+)`, so `## Epic 0: Pre-Public v10.0 Baseline` would generate a phantom `epic-0` and `epic-0-retrospective: optional` entry in `sprint-status.yaml` on refresh.
4. **Three unscheduled canonical specs (23 stories):** `spec-empirical-bias-and-validation-upgrades` (4 stories), `spec-lottery-observatory` (14 stories; Story 1 thin-slice prototype already merged in `126db41`), and `spec-pattern-flow-dashboard-and-chat` (5 stories) live in `_bmad-output/specs/` outside `epics.md`.
5. **Dual remediation tracking:** `spec-epic-5-remediation/SPEC.md` and `spec-epic-6-remediation/SPEC.md` duplicate Epic 12 (`Stories 12.3–12.6`) and still cite legacy v10 stubs (`5-1-modular-test-factory-kgv-baselines.md`, `6-1..6-4`) already deleted in `e5f0da5`.
6. **Doc drift & minor traceability gaps:** `web-pwa-architecture.md` disagrees with `ARCHITECTURE-SPINE.md` / Epic 6 as-built contracts (reconciliation scheduled in Story 12.6, which runs after Epics 8–11); `epics.md` reuses `NFR8`/`NFR9` from legacy Desktop `architecture.md`; and Epic 10 lacks an explicit intent/source reference.

---

## 2. Impact Analysis

### Epic Impact
| Epic | Impact | Action Required |
|---|---|---|
| `Epic 0` (Historical) | Parser collision (`EPIC_RE`) | Rename headings to `Historical Baseline: Pre-Public v10.0 (Archived — Done)` so `sprint_plan.py` does not emit a phantom `epic-0` |
| `Epic 1` & `Epic 4` | Missing `Story 1.5` heading; `FR18` misattributed | Restore `### Story 1.5: Zero-Downtime Crypto Rotation` under `## Epic 1`; move `FR18` from Epic 4 to Epic 1 Story 1.5 |
| `Epic 7` | Active epic (`7-4` `ready-for-dev`) | Complete Story `7-4` first as planned |
| `Epic 11` | **Pulled ahead** of Epics 8–10 | Execute immediately after Story `7-4` closes Epic 7; keep ID as `epic-11` (zero ID churn) |
| `Epic 8` | Story `8.1` blocked by impossible `AD-4` source | Reconcile Story `8.1` to `web/scripts/build-covering-designs.mjs`, dual-source verified policy, and `web/public/data/covering/` |
| `Epic 9` | No structural change | Proceeds after Epic 8; benefits from `web-pwa-architecture.md` precedence banner |
| `Epic 10` | Missing intent traceability note | Add explicit source/intent reference (`44f828a`, `engine/i18n/`, `AGENTS.md`) |
| `Epic 12` | Canonical owner of Epics 3–6 retro fixes | Link `spec-epic-{5,6}-remediation/` as reference companions; add UTF-8 BOM + Reset-to-official-archive detail to Story `12.5` |
| `Epics 13–15` *(New)* | Fold 3 standalone specs into `epics.md` | Append `Epic 13` (Empirical Bias, 4 stories), `Epic 14` (Lottery Observatory Waves 1–3, 14 stories with `14.1` marked `done`), and `Epic 15` (Pattern Flow & MCP, 5 stories) |

### Story Impact
- **Completed stories:** `1-5-zero-downtime-crypto-rotation` restored in `epics.md` (eliminates orphan flag); `14-1` (`Thin-Slice Pilot Prototype`) recorded as `done` (merged in `126db41`).
- **Active story:** `7-4-interactive-3-state-bet-slip-x-ray-histogram-overlaid-filter` remains next up (`ready-for-dev`).
- **Next queued stories after `7-4`:** `11-1` through `11-6` (shared-core PII, Gateway `/telemetry` WebSocket + PQC rotation, opt-in muon/Kp, Lotomania/bonus API contract, `data/` hygiene, `QuantumSidecar`/`EnvironmentalService` resilience).
- **Modified backlog stories:** `8.1` (`AD-4` dual-source verified covering compiler) and `12.5` (UTF-8 BOM + Reset-to-official-archive AC detail).
- **New backlog stories:** `13.1`–`13.4`, `14.2`–`14.14`, `15.1`–`15.5` (22 new backlog stories + 1 `done` baseline story `14.1`).

### Artifact Conflicts
- **`prd.md`:** No conflict; v11.1 Prophet Synthesis goals unaffected.
- **`epics.md`:** Requires Proposals 1, 2, 3, 4, 5, and 6.
- **`ARCHITECTURE-SPINE.md`:** Update `AD-4` (Proposal 2) and add `AD-5` forward note for Epic 15's `/<locale>/<game>/flow` route extension (Proposal 4).
- **`spec-lottery-analytics-web-app/SPEC.md` + companions:** Update `AD-4` wording (Proposal 2).
- **`web-pwa-contracts.md`:** Update Section 4 (`CoveringDesignV1`) to match shipped 0-based `web/src/contracts/index.ts` and `/data/covering/` (Proposal 2).
- **`web-pwa-architecture.md`:** Add top precedence banner pointing to `ARCHITECTURE-SPINE.md` and `web/src/contracts/index.ts` until Story `12.6` completes line-by-line reconciliation (Proposal 6).
- **`spec-epic-5-remediation/SPEC.md` & `spec-epic-6-remediation/SPEC.md`:** Mark `status: consolidated-into-epic-12` as reference companions and note v10 stubs were removed in `e5f0da5` (Proposal 5).
- **`DESIGN.md` / `EXPERIENCE.md`:** No conflict.
- **`sprint-status.yaml`:** Refresh via `sprint_plan.py generate` after `epics.md` edits, setting `14-1` to `done` (leaving `7-4` as `ready-for-dev`).

### Technical Impact
- Zero production code changes required for this course correction (`web/scripts/build-covering-designs.mjs` and `web/src/contracts/index.ts` already implement the reconciled `AD-4` contract).
- Pulling **Epic 11** right after `7-4` resolves live shared-core defects (PII redaction in strategy metadata, `data/` hygiene so tests/worktrees stop dirtying `main`, multi-archetype API contract, and gateway WebSocket/PQC fixes) before Epics 8–10 and 12–15 build on shared engine/CI seams.
- `sprint_plan.py` sorts `development_status` numerically by epic ID, so once `7-4` finishes, creating/staging Story `11-1` to `ready-for-dev` ensures `sprint_plan.py status` recommends `11-1` ahead of `8-1` automatically without renumbering any epic IDs.

---

## 3. Recommended Approach

### Selected Path: **Option 1 — Direct Adjustment**
- **Rationale:** Every gap is a planning/contract alignment or sequencing issue rather than a failed technical architecture. Direct adjustment fixes `AD-4` before Epic 8 starts, closes all readiness-gate orphans and collisions, folds Epics 13–15 into one authoritative backlog, and pulls Epic 11 ahead without renumbering IDs or rolling back any working code.
- **Alternatives Evaluated:**
  - *Option 2 (Potential Rollback):* Not viable — nothing shipped needs rollback; `build-covering-designs.mjs` is mathematically sound.
  - *Option 3 (PRD MVP Review):* Not needed — all core MVP goals remain achievable.
- **Effort Estimate:** **Low–Medium** (documentation & backlog reconciliation edits + `sprint_plan.py generate` refresh; zero runtime code churn).
- **Risk Level:** **Low** (zero epic ID renumbering, all `sprint-status.yaml` progress preserved via deterministic `sprint_plan.py` merge).
- **Timeline / Sequencing Impact:** Defers Epic 8 start by the duration of Epic 11 (`11-1`..`11-6`), while reducing rework risk across Epics 8–15 by fixing `data/` worktree hygiene and shared-core PII/API contracts first.

---

## 4. Detailed Change Proposals

### A. Epics & Backlog (`_bmad-output/initiative-lottery-engine/archive-v6/epics.md`)

#### 1. Pull Epic 11 Ahead, Complete Top-Level Epic List & Fix `Epic 0` Heading (Proposal 1)
- **OLD:** `## Epic List` lists only Epics 0–5 and 6–9, omits execution priority overrides, and uses `### Epic 0:` / `## Epic 0:` headings that match `sprint_plan.py`'s `EPIC_RE`.
- **NEW:**
  - Add an **Execution Priority & Sequencing** block under `## Epic List`: `Epic 7 (finish 7-4)` -> **`Epic 11`** -> `Epic 8` -> `Epic 9` -> `Epic 10` -> `Epic 12` -> `Epics 13–15` (IDs unchanged; stage `11-1` to `ready-for-dev` as soon as `7-4` closes so `sprint_plan.py status` routes to Epic 11 before `8-1`).
  - Index Epics 10–15 in the top-level Epic List.
  - Rename `### Epic 0: ...` / `## Epic 0: ...` headings to `### Historical Baseline (v10.0 Pre-Public — Archived)` / `## Historical Baseline: Pre-Public v10.0 (Archived — Done)` (retaining `epic-0` cross-references in body prose).
- **Justification:** Gives agents one unambiguous queue order and prevents `sprint_plan.py` from creating a phantom `epic-0`.

#### 2. Restore `### Story 1.5` & Fix `FR18` Coverage Map (Proposal 3)
- **OLD:** `## Epic 1` stops at Story 1.4; `FR18` maps to Epic 4 Story 4.1.
- **NEW:** Add `### Story 1.5: Zero-Downtime Crypto Rotation` under `## Epic 1` matching `1-5-zero-downtime-crypto-rotation.md`; remap `FR18` from Epic 4 to Epic 1 Story 1.5 in `### FR Coverage Map` and Epic 1/4 FR lists.
- **Justification:** Eliminates the `1-5` orphan key mismatch on `sprint_plan.py generate` and matches as-built code.

#### 3. Reconcile Story 8.1 & `FR31` to Verified Dual-Source Covering Compiler (Proposal 2)
- **OLD:** Story 8.1 requires `web/scripts/compile-wheels.ts` compiling block lists from `WynandVStaden/covering-design-records` into `web/public/data/wheels/`.
- **NEW:** Update Story 8.1, `FR31`, Epic 8 Goal, and Additional Requirements to reference `web/scripts/build-covering-designs.mjs`, output directory `web/public/data/covering/`, and the dual-source exhaustively verified policy (`source: 'mit-records' | 'generated-verified'`, optional `COVERING_RECORDS_DIR` component ingest + MIT `data/*.tsv` `recordSize` annotation, exhaustively verified greedy+pruned covers otherwise, zero unverified random closures, recoverable `WHEEL_DESIGN_UNAVAILABLE`).
- **Justification:** Removes an impossible upstream block-list assumption before Epic 8 starts.

#### 4. Disambiguate `NFR8`/`NFR9`, Add Epic 10 Traceability & Enrich Epic 12 (Proposals 5 & 6)
- **OLD:** Web PWA `NFR8`/`NFR9` collide with Desktop v11.1 `NFR8`/`NFR9`; Epic 10 has no `**Source:**` note; Epic 12 does not cross-link `spec-epic-{5,6}-remediation/` and Story 12.5 omits UTF-8 BOM + Reset-to-official-archive details.
- **NEW:**
  - Add scope disambiguation note under `### Non-Functional Requirements (Web PWA)`.
  - Add `**Source:**` note on `## Epic 10` citing `44f828a`, `engine/i18n/`, and `AGENTS.md`.
  - Link `spec-epic-5-remediation/` and `spec-epic-6-remediation/` as technical reference companions under `## Epic 12`, and add UTF-8 BOM stripping in `parseJson` plus Settings active-import indicator / "Reset to official archive" control to Story `12.5`.
- **Justification:** Closes traceability notes and preserves all remediation spec detail inside Epic 12.

#### 5. Append Epics 13–15 from Standalone Canonical Specs (Proposal 4)
- **OLD:** Three canonical SPECs in `_bmad-output/specs/` have 23 unscheduled stories outside `epics.md`.
- **NEW:** Add `spec-empirical-bias-and-validation-upgrades`, `spec-lottery-observatory`, and `spec-pattern-flow-dashboard-and-chat` to `inputDocuments` and append:
  - **`## Epic 13: Empirical Lottery Bias Remediation, Anti-Crowd Scorer & Validation Stack`** (`13.1`–`13.4`)
  - **`## Epic 14: Exploratory Global Lottery Observatory (Waves 1–3)`** (`14.1`–`14.14`, with `14.1` marked `done` per `126db41`)
  - **`## Epic 15: Pattern Flow Dashboard, Hypothesis Chat Workbench & Local MCP Server`** (`15.1`–`15.5`)
- **Justification:** Eliminates forward-trace spec orphans and unifies backlog tracking.

---

### B. Architecture & Contract Artifacts

#### 6. Update `AD-4` & Add `AD-5` Forward Note in `ARCHITECTURE-SPINE.md` (Proposals 2 & 4)
- **File:** `_bmad-output/initiative-lottery-engine/architecture-lottery-engine-2026-11-27/architecture-lottery-engine-2026-11-27.md`
- **OLD:** `AD-4` mandates compiling block lists directly from `WynandVStaden/covering-design-records` into `web/public/data/wheels/`; `AD-5` lists 56 routes with no note about Epic 15's `/flow` route.
- **NEW:** Update `AD-4` to the dual-source exhaustively verified policy (`web/scripts/build-covering-designs.mjs` -> `web/public/data/covering/`, `mit-records` | `generated-verified`, optional `recordSize`, zero unverified closures); add a one-line forward note to `AD-5` noting Epic 15 Story `15.3` extends the 56-route baseline with 50 `/<locale>/<game>/flow` routes.
- **Justification:** Keeps the canonical Architecture Spine aligned with verified code and planned backlog extensions.

#### 7. Reconcile `CoveringDesignV1` Schema in `web-pwa-contracts.md` (Proposal 2)
- **File:** `_bmad-output/initiative-lottery-engine/web-pwa-contracts/web-pwa-contracts.md` (Section 4)
- **OLD:** Hardcodes 1-indexed `blocks` (`minimum: 1`), `source.repository: 'WynandVStaden/covering-design-records'`, and `/data/wheels/<id>.json`.
- **NEW:** Align TypeScript interface and JSON Schema to shipped `web/src/contracts/index.ts` (0-based `blocks` with `minimum: 0`, `source: 'generated-verified' | 'mit-records'`, `verified: true`, optional `recordSize`, `/data/covering/` asset path).
- **Justification:** Eliminates contract drift ahead of Epic 8.

#### 8. Add Precedence Banner to `web-pwa-architecture.md` (Proposal 6)
- **File:** `_bmad-output/initiative-lottery-engine/web-pwa-architecture/web-pwa-architecture.md`
- **OLD:** Reads as fully current despite outdated Epic 6 details (`scripts/`, Dexie `datasets` store, 50 roots + 7 sub-views).
- **NEW:** Add a top callout stating `ARCHITECTURE-SPINE.md` and `web/src/contracts/index.ts` take precedence on Epic 6+ Web PWA paths/stores/routes until **Story 12.6** completes full line-by-line reconciliation.
- **Justification:** Protects Epics 8–9 implementers without prematurely duplicating Story 12.6's scope.

---

### C. Spec Artifacts & Sprint Tracking

#### 9. Update `AD-4` Across `spec-lottery-analytics-web-app` (Proposal 2)
- **Files:** `_bmad-output/initiative-lottery-engine/spec-lottery-analytics-web-app/{SPEC.md,stack-and-architecture.md,game-archetypes-and-features.md,failure-modes-and-compliance.md}`
- **NEW:** Align `AD-4` phrasing to the dual-source exhaustively verified covering policy (`mit-records` | `generated-verified`, `web/public/data/covering/`, zero unverified closures).

#### 10. Consolidate Epic 5 & Epic 6 Remediation Specs (Proposal 5)
- **Files:** `_bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/spec-epic-5-remediation/SPEC.md` and `_bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/spec-epic-6-remediation/SPEC.md`
- **NEW:** Add `status: consolidated-into-epic-12` frontmatter + banner designating Epic 12 (`Stories 12.3–12.6`) as the sole tracking unit, keeping these specs as technical reference companions and noting v10 stubs (`5-1-modular-test-factory-kgv-baselines.md`, `6-1..6-4`) were already removed in `e5f0da5`.

#### 11. Refresh `sprint-status.yaml` (Checklist Item 6.4)
- **File:** `_bmad-output/initiative-lottery-engine/archive-v6/sprint-status.yaml`
- **NEW:** Run `sprint_plan.py generate` after `epics.md` edits (UTC ISO `YYYY-MM-DD HH:MM`), preserving all existing statuses and open action items, setting `14-1` to `done`, and verifying `sprint_plan.py validate` + `sprint_plan.py status` exit clean with zero orphans/warnings.

---

## 5. Implementation Handoff

- **Change Scope Classification:** **Moderate** — requires cross-artifact documentation updates and backlog reorganization (PO + Developer coordination), with zero runtime code rollback.
- **Handoff Recipients & Responsibilities:**
  1. **Product Owner / Developer (Immediate Execution on Approval):** Apply all 6 approved documentation/spec/epic edits, run `sprint_plan.py generate` + `validate` + `status` to update `sprint-status.yaml`, and verify `python3 scripts/check_no_pii.py` exits `0`.
  2. **Developer Agent (Next Sprint Execution):**
     - Complete Story `7-4-interactive-3-state-bet-slip-x-ray-histogram-overlaid-filter` (`ready-for-dev`) to close Epic 7.
     - Immediately stage and execute **Epic 11** (`11-1` through `11-6`) ahead of Epics 8–10 by creating Story `11-1` (`ready-for-dev`) right after `7-4` closes.
     - Proceed to **Epic 8** (`8-1`..`8-4`), **Epic 9**, **Epic 10**, **Epic 12** (including Story `12.6` full doc reconciliation), and **Epics 13–15**.
- **Success Criteria:**
  - `/bmad-sprint-planning` readiness gate returns **PASS** (zero dead upstream sources, zero orphan stories, zero unscheduled specs, zero duplicate active remediation trackers).
  - `sprint_plan.py validate` and `sprint_plan.py status` report `0` errors, `0` warnings, `0` illegal/unrecognized keys, and zero phantom `epic-0` entries.
  - `7-4` remains the immediate recommended story, and Epic 11 is unambiguously documented as the next priority epic immediately following `7-4`.
  - `python3 scripts/check_no_pii.py` exits `0`.
