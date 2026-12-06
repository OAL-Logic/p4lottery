---
tracker_id: ""
type: epic
title: "Shared-Core Remediation from the Epic 1 & Epic 2 Retrospectives"
parent: initiative-lottery-engine
covers: ["R2", "R4", "R5", "R16", "R17", "R18", "R19"]
sources: []
companions: []
after: []
refined: true
risk: low
---

# Shared-Core Remediation from the Epic 1 & Epic 2 Retrospectives

## Description

Close the live shared-core defects that the Epic 2 retrospective (`_bmad-output/initiative-lottery-engine/tickets/epic-the-oracles-retina/epic-the-oracles-retina-retrospective.md`, verdict `rejected`) and Epic 1 retrospective (`_bmad-output/initiative-lottery-engine/tickets/epic-the-resonance-bridge/epic-the-resonance-bridge-retrospective.md`, verdict `accepted-with-open-items`) marked **Fix now**: raw PII in strategy metadata and sovereign-hash length, the gateway WebSocket/cache-auth/rotation path, unconditional muon/Kp side effects, multi-archetype API contract gaps, `data/` hygiene, and `QuantumSidecar`/`EnvironmentalService` resilience & CI coverage. Each story adds boundary tests that exercise the real call path (no stubs at the boundary under test), so the fix cannot regress silently.

## Outcome

The shared engine, gateway and API paths stay private, opt-in and tested end to end, so the Epic 1 and Epic 2 retrospective fixes cannot regress silently.

## Requirements

- R1 (parent R2): The system shall ingest real-time hardware-distilled entropy from physical QPUs.
- R2 (parent R4): The system shall adjust the sampling temperature automatically from real-time Solar (Kp-Index) and Seismic (USGS) jitter.
- R3 (parent R5): The system shall simulate Muon Strikes (quantum bit-flips) during Riemannian projection.
- R4 (parent R16): The gateway shall terminate PQC-level TLS (Kyber) to protect agent tunnels.
- R5 (parent R17): The system shall process sensitive hashing data (Name, Birth Date) on the local device.
- R6 (parent R18): The system shall rotate crypto-algorithms without interrupting the live predictive swarm.
- R7 (parent R19): When latency or noise exceeds its threshold, the system shall switch between Cloud QPU and Local VAE simulators.

## Done when

- Every story of this epic is done.
- Each fix is proven by a test that runs the real call path, with no stub at the boundary under test.
- Two runs with the same seed and inputs return identical tickets unless the user opts in to muon strikes or live Kp.
- `python3 scripts/check_no_pii.py` reports no hit, and no suggestion metadata holds raw name or birth date.


## Boundaries

- Epic 3 to 6 retrospective fixes belong to epic 12 and are out of scope.
- New quantum or astro features are out of scope. This epic only fixes and gates existing ones.


## References

- parent - _bmad-output/initiative-lottery-engine/initiative-lottery-engine.md

## Notes

- Decision: Migrated from v6 `epics.md` Epic 11 on 2026-12-06.
- Source: Epic 2 retrospective action items 2, 3, 4 and 5 (findings F-01, F-03, F-04, F-07, F-11), plus Epic 1 retrospective action items 1, 2, 3, 4, 5, 6 (partial: `gateway/gateway-bin`), and 8 (findings F-01, F-03, F-04, F-06, F-07, F-08, F-09). Story 11.5 adds the `data/` hygiene that makes loop runs, worktrees, and tests reproducible (operator decision, 2026-12-05). Epic 2 action item 1 is done (`de79f8e`). Epic 2 action items 6–7 and Epic 1 action item 7 (spec reconciliation / story header cleanup) remain process decisions outside this epic.
- Decision: 2026-12-06 Refined with the user (Sofia). Parent lines and existing specs settle the scope, so no epic PRD is needed. Stories 11.4 and 11.5 trace to no requirement: they are API-contract and repository hygiene work. Story 11.4 is verified on 3 archetypes under NFR19.
