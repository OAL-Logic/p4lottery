---
tracker_id: ""
type: epic
title: "Empirical Lottery Bias Remediation, Anti-Crowd Scorer & Validation Stack"
parent: initiative-lottery-engine
covers: ["R42", "R43", "R44", "R45"]
sources:
  - _bmad-output/initiative-lottery-engine/tickets/epic-empirical-lottery-bias-remediation-anti-crowd/spec-empirical-bias-and-validation-upgrades/SPEC.md
companions:
  - _bmad-output/initiative-lottery-engine/tickets/epic-empirical-lottery-bias-remediation-anti-crowd/spec-empirical-bias-and-validation-upgrades/.memlog.md
  - _bmad-output/initiative-lottery-engine/tickets/epic-empirical-lottery-bias-remediation-anti-crowd/spec-empirical-bias-and-validation-upgrades/brownfield-remediation.md
after: []
refined: true
risk: low
---

# Empirical Lottery Bias Remediation, Anti-Crowd Scorer & Validation Stack

## Description

Repair finite-population uniformity math, crowd-avoidance / lag-1 behavioral inversions, and multi-strategy backtest data-snooping controls in place across `engine/` and `./p4lottery`.

## Outcome

Crowd-avoidance scoring, uniformity diagnostics and multi-strategy backtests give honest, finite-population results on every supported game, with no claim of a higher win probability.

## Requirements

- R1 (parent R42): When the user scores or filters a candidate ticket, the system shall penalize combination-level crowding patterns and shall scope every crowd-avoidance claim to pari-mutuel prize tiers.
- R2 (parent R43): Where the user has not enabled regional priors, the system shall apply no unverified cultural number bias.
- R3 (parent R44): The system shall test draw-archive uniformity and serial independence with finite-population statistics for any (N, k) game.
- R4 (parent R45): When the user backtests more than one strategy, the system shall report each strategy's significance with a multiple-testing correction.

## Done when

- Every story of this epic is done.
- Every adapter declares a `payout_structure`, and fixed-odds games emit no positive crowd multiplier.
- Adjusted chi-square on 15/25 Lotofacil equals exactly 2.4 times the unadjusted statistic.
- Backtests of more than one strategy report BH-FDR q-values.
- Each capability passes on `br/mega-sena`, `br/lotofacil` and `us/powerball`.


## Boundaries

- No algorithm here claims to change fair draw probabilities.
- Proprietary Caixa bet-slip microdata is out of scope.
- A standalone CLI or new UI framework is out of scope.


## References

- spec - _bmad-output/initiative-lottery-engine/tickets/epic-empirical-lottery-bias-remediation-anti-crowd/spec-empirical-bias-and-validation-upgrades/SPEC.md (contract and stories.yaml; migrated as written)
- parent - _bmad-output/initiative-lottery-engine/initiative-lottery-engine.md

## Notes

- Decision: Migrated from v6 `epics.md` Epic 13 on 2026-12-06.
- Source: `_bmad-output/initiative-lottery-engine/tickets/epic-empirical-lottery-bias-remediation-anti-crowd/spec-empirical-bias-and-validation-upgrades/SPEC.md` (`CAP-1`–`CAP-6`) and `stories.yaml` (companion: `brownfield-remediation.md`, `docs/research/empirical-lottery-bias-and-validation-studies.md`).
- Decision: 2026-12-06 Refined with the user (Sofia). Parent lines and existing specs settle the scope, so no epic PRD is needed. Stories trace to R1-R4 per the SPEC capabilities CAP-1 to CAP-6. Note: spec_lint warns on R1 (two shall clauses, 26 words); R1 keeps parent R42 wording and is unchanged.
