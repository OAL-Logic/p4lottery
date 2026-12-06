---
tracker_id: ""
type: epic
title: "Verified Covering Wheel Lab, Full-History Checker & Monte Carlo Simulator"
parent: initiative-lottery-engine
covers: ["R31", "R32", "R33", "R34"]
sources: []
companions: []
after: []
refined: true
risk: low
status: done
---

# Verified Covering Wheel Lab, Full-History Checker & Monte Carlo Simulator

## Description

Verified Covering Wheel Lab, Full-History Checker & Monte Carlo Simulator

## Outcome

Players build verified covering wheels, prove the guarantee on simulated draws, check any ticket against every past draw, and run backtests and Monte Carlo off the main thread.

## Requirements

- R1 (parent R31): The web app shall construct mathematically verified covering wheels in full, abbreviated, key and budget modes, with exact ticket counts and cost savings.
- R2 (parent R32): The web app shall walk the user through Pick, Generate and Check, and prove the wheel guarantee on simulated draws.
- R3 (parent R33): When the user enters a ticket, the web app shall report tier-by-tier hit counts and dates across every draw since Draw #1.
- R4 (parent R34): The web app shall run multi-era historical backtests and 100,000-trial Monte Carlo EV simulations off the main thread, with progress and cancel.

## Done when

- Every story of this epic is done.
- Deterministic results match the Python golden master within 1e-9.
- Monte Carlo runs 100,000 trials with progress and cancel.
- Each capability passes on `br/mega-sena`, `br/lotofacil` and `us/powerball`.

## Boundaries

- No algorithm here claims better win odds.
- Changes to the Python engine are out of scope.

## References

- parent - _bmad-output/initiative-lottery-engine/initiative-lottery-engine.md

## Notes

- Decision: Migrated from v6 `epics.md` Epic 8 on 2026-12-06.
- Decision: 2026-12-06 Refined with the user (Sofia). Parent lines and existing specs settle the scope, so no epic PRD is needed.
- Decision: 2026-12-06 Closed as done by Sofia's closure check, run for the bmad-loop orchestrator. The retrospective verdict is `accepted-with-open-items`. Evidence, re-run on `main` at `600f254`: all 4 stories done; `tickets.py trace` clean for R1-R4; 685 of 685 web tests pass; `npm run parity` matches Python on 63 pipelines within 1e-9. Monte Carlo (100,000 trials, progress, cancel) and the Wheel Lab are tested on `br/mega-sena`, `br/lotofacil` and `us/powerball`. Boundaries held: `engine/` is unchanged and no win-odds claim is made.
- Decision: 2026-12-06 Open items from the retrospective do not block closure, because none is in `Done when`. They are deferred, not dropped. They carry to later work.
  - Open question: Add a DOM test runner or Playwright smoke tests for click, `Escape` and game-change paths? Today SSR and unit tests cover them. Retrospective finding 5.
  - Open question: Write an ADR to keep `ever-won-archetypes.v1.json` outside `PARITY_SLUGS`? Retrospective decision record.
  - Decision: 2026-12-06 The user answered both open questions yes. They chose a DOM runner over Playwright. The work is in two backlog stories: `_bmad-output/backlog/story-interactive-web-views-are-tested-in-a-simulated-dom.md` and `_bmad-output/backlog/story-adr-keeps-ever-won-archetype-fixtures-outside-the-parity-manifest.md`. The epic stays done.
  - Deferred: Duplicate `(v,k,t,m)` guard, `everWon.datesToggle` plural keys and missing non-English wheel-lab keys, and `<li>` windowing in `EverWon.tsx`. All are in `_bmad-output/initiative-lottery-engine/deferred-work.md`.
