---
id: 2
type: story
title: "Repair Per-Ball Popularity/Lag-1 Weights & Isolate Opt-In Regional Priors"
parent: epic-empirical-lottery-bias-remediation-anti-crowd
covers: [R2]
okrs: []
invariants: []
context: ["engine/strategies/statistical/crowd_avoidance.py", "engine/strategies/statistical/nash_equilibrium.py", "engine/adapters/__init__.py", "engine/adapters/br/caixa_base.py", "engine/modules/geometry.py"]
after: [1]
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the empirical bias SPEC, capabilities CAP-2 and CAP-3 (companion `brownfield-remediation.md`). Requirement IDs cite epic R2. -->

# Repair Per-Ball Popularity/Lag-1 Weights & Isolate Opt-In Regional Priors

## Description

`crowd_avoidance.py` penalizes trailing zeros and hardcodes a lucky-number set, and `nash_equilibrium.py` penalizes last-draw numbers on the claim that players repeat them. The cited studies say the opposite. This story repairs the weights, moves unverified cultural priors behind an opt-in adapter hook and makes the Nash strategy reuse the repaired scorer.

## Requirements

- **R2-a — No core cultural prior:** WHEN regional priors are off, `crowd_avoidance` shall apply no cultural number bias.
- **R2-b — Opt-in hook:** WHEN regional priors are on, `crowd_avoidance` shall read priors from the jurisdiction adapter hook and label each prior with its source.
- **R2-c — Trailing zero:** WHEN a number ends in 0, `crowd_avoidance` shall apply no extra penalty for that digit.
- **R2-d — Calendar bias:** WHERE the pool ceiling is above 31, `crowd_avoidance` shall weight numbers 1 to 31 as popular and add a smaller tier for 1 to 12.
- **R2-e — Small pool:** WHERE the pool ceiling is 31 or below, `crowd_avoidance` shall apply no calendar bias.
- **R2-f — Row decay:** WHEN a number sits in a ticket-slip row, `crowd_avoidance` shall decay its weight by the normalized row position.
- **R2-g — Lag-1 boost:** WHEN a number appeared in the last draw, `crowd_avoidance` shall give it a mild contrarian boost.
- **R2-h — Hot streak:** WHEN a number appeared in several consecutive weeks, `crowd_avoidance` shall penalize it.
- **R2-i — Delegation:** `nash_equilibrium` shall call `crowd_avoidance` for its per-ball scores and keep its strategy name.
- **R2-j — Fixed odds:** WHEN the game is `fixed` in `payout_structure`, `crowd_avoidance` shall emit no positive crowd multiplier.

## Invariants & Boundaries

- Must not change: the strategy names, so leaderboards and backtests keep working.
- Must not claim a higher chance to win. Scores shift prize-sharing odds only.
- Must not hardcode a pool size or a pick count. Read `DrawRules`.
- Must not add real PII. Priors are about numbers and not about people.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R2-a, R2-b | regional priors off, then on | no prior; priors with labels | Automated test |
| R2-c | numbers 10, 20, 30 | no digit-based penalty | Perturbation test |
| R2-d, R2-e | `br/mega-sena` (60), `br/lotofacil` (25), `us/powerball` (69) | calendar tiers on 60 and 69; none on 25 | Automated test on 3 archetypes |
| R2-g, R2-h | history with a repeat and a streak | boost for lag-1; penalty for the streak | Perturbation test |
| R2-i | same input to both strategies | `nash_equilibrium` scores equal the delegated scores | Automated test |
| R2-j | a `fixed` game | no multiplier above 1.0 | Automated test |

Verify: Run the new strategy tests for the three archetypes, then `./p4lottery suggest --strategy nash_equilibrium` for `br/mega-sena`. The command runs and the scores come from `crowd_avoidance`.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-empirical-lottery-bias-remediation-anti-crowd/epic-empirical-lottery-bias-remediation-anti-crowd.md, section Requirements
- spec — _bmad-output/initiative-lottery-engine/tickets/epic-empirical-lottery-bias-remediation-anti-crowd/spec-empirical-bias-and-validation-upgrades/brownfield-remediation.md, rows `crowd_avoidance.py` and `nash_equilibrium.py`
- research — docs/research/empirical-lottery-bias-and-validation-studies.md

## Notes

- Risk: `medium`. The change alters scores of two shipped strategies and the user may act on them. The router tier rises. The thorough review does not start.
- Assumption: No test exists today for these two strategies (a search of `tests/` found none). The builder writes the tests listed above first.
- Assumption: The size of the lag-1 boost and the streak penalty comes from the cited studies in the research note. The builder states the values and the sample sizes in the strategy docstring. No claim of an edge without out-of-sample evidence (`AGENTS.md`, Scientific Rigor).
- Decision: The story declares `after` on story 13.1, because R2-j needs the `payout_structure` field.
