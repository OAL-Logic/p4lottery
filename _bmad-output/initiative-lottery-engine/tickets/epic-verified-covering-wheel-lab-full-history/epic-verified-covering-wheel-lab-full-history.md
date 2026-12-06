---
tracker_id: ""
type: epic
title: "Verified Covering Wheel Lab, Full-History Checker & Monte Carlo Simulator"
parent: initiative-lottery-engine
covers: ["R31", "R32", "R33", "R34"]
sources: []
companions: []
after: []
refined: false
risk: low
---

# Verified Covering Wheel Lab, Full-History Checker & Monte Carlo Simulator

## Description

Verified Covering Wheel Lab, Full-History Checker & Monte Carlo Simulator

## Outcome

Verified Covering Wheel Lab, Full-History Checker & Monte Carlo Simulator

## Requirements

- R1 (parent R31): Verified $C(v,k,t,m)$ Covering Wheels & Budget/Key Modes: Construct mathematically verified covering wheels (`full`, `abbreviated`, `key`, `budget`) from build-compiled exhaustively verified `CoveringDesignV1` tables (`web/public/data/covering/`, `source: 'mit-records' | 'generated-verified'`, with optional MIT `WynandVStaden/covering-design-records` component ingest and `recordSize` annotation) storing 0-based indices (`0..v-1`), explicit secondary/categorical attachment (`fixed`/`round-robin`/`cartesian`), recoverable `WHEEL_DESIGN_UNAVAILABLE` errors, and exact ticket counts/cost savings vs. full wheels.
- R2 (parent R32): 3-Step Live Wheel Walkthrough & Guarantee Simulator: Execute `Pick → Generate → Check` with a `"Draw another simulated result"` button proving the conditional $t$-if-$m$ guarantee live on highlighted wheel tickets.
- R3 (parent R33): *"Have My Numbers Ever Won?"* Full-History Checker: Scan any single or multi-pick ticket (including bonus pools, categorical attributes, and multi-draw sub-draws) against every draw since Draw #1 using per-draw `matrixEra` ruleset lookup, reporting exact tier-by-tier hit counts and draw dates.
- R4 (parent R34): Historical Strategy Backtesting & Monte Carlo EV Simulation: Run multi-era historical backtests (per-draw `matrixEra` lookup) and `O(1)` streaming 100,000-trial Monte Carlo EV convergence simulations safely on desktop and mobile (capping above-100k stress runs on constrained devices with an inline notice) off-main-thread with streaming `PROGRESS`, macrotask `~40 ms` cooperative `CANCEL`, and `SplitMix64` stochastic parity.

## Done when

- Every story of this epic is done.
- The goal above holds on the code (drafted by the migration; unconfirmed).

## Boundaries

- Stories of sibling epics are out of scope.

## References

- parent - _bmad-output/initiative-lottery-engine/initiative-lottery-engine.md

## Notes

- Decision: Migrated from v6 `epics.md` Epic 8 on 2026-12-06.
