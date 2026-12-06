---
tracker_id: ""
type: epic
title: "Epics 3–6 Retrospective Remediation"
parent: initiative-lottery-engine
covers: ["R6", "R10", "R12", "R15", "R20", "R22", "R23", "R24", "R26", "R38", "R39"]
sources:
  - _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/spec-epic-5-remediation/SPEC.md
  - _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/spec-epic-6-remediation/SPEC.md
companions:
  - _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/spec-epic-5-remediation/.memlog.md
  - _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/spec-epic-5-remediation/remediation-map.md
  - _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/spec-epic-6-remediation/.memlog.md
  - _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/spec-epic-6-remediation/remediation-scope.md
after: []
refined: false
risk: low
---

# Epics 3–6 Retrospective Remediation

## Description

Close the remaining open defects, PII/architecture guardrails, CI coverage gaps, and documentation drifts surfaced by the Epic 3, Epic 4, Epic 5, and Epic 6 retrospectives (`epic-3-retro-2026-12-05.md` through `epic-6-retro-2026-12-05.md`).

## Outcome

Close the remaining open defects, PII/architecture guardrails, CI coverage gaps, and documentation drifts surfaced by the Epic 3, Epic 4, Epic 5, and Epic 6 retrospectives (`epic-3-retro-2026-12-05.md` through `epic-6-retro-2026-12-05.md`).

## Requirements

- R1 (parent R6): The system shall deploy a distributed swarm of MARL agents to model the lottery manifold.
- R2 (parent R10): While an agent underperforms, the system shall hibernate it automatically using recursive alpha-pruning.
- R3 (parent R12): The system shall maintain a persistent, append-only Forensic Audit Ledger of all calculations.
- R4 (parent R15): The system shall export narratives to Obsidian with deep-links to the Geodesic Evidence Panel.
- R5 (parent R20): The system shall score combinations with a game-theory based expected value model.
- R6 (parent R22): The system shall integrate XGBoost, LightGBM and CatBoost into one unified regressor tier.
- R7 (parent R23): The desktop client shall provide a multi-platform PySide6 interface with tabbed analysis.
- R8 (parent R24): The system shall extract features from draw history with sliding-window time-series extraction.
- R9 (parent R26): The web app shall load pre-synced static draw snapshots, show a freshness badge, and accept client-side CSV/JSON draw import.
- R10 (parent R38): The web app shall serve 56 pre-rendered routes in 5 locales with `?view=` tool routing, `Intl` formatting and RTL layout support.
- R11 (parent R39): The web app shall operate cached games and tools fully offline, with portable PII-free Vault backup export and import.

## Done when

- Every story of this epic is done.
- The goal above holds on the code (drafted by the migration; unconfirmed).

## Boundaries

- Stories of sibling epics are out of scope.

## References

- spec - _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/spec-epic-5-remediation/SPEC.md (contract and stories.yaml; migrated as written)
- spec - _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/spec-epic-6-remediation/SPEC.md (contract and stories.yaml; migrated as written)
- parent - _bmad-output/initiative-lottery-engine/initiative-lottery-engine.md

## Notes

- Decision: Migrated from v6 `epics.md` Epic 12 on 2026-12-06.
- Source: Action items 16–39 in `_bmad-output/initiative-lottery-engine/archive-v6/sprint-status.yaml` (plus remaining spec reconciliation items 6 and 14 from Epics 1–2). Stale v10 story files previously listed in items 24, 32, and 39 were removed on `2026-12-05` (`e5f0da5`) and summarized in the archived v10.0 Historical Baseline.
