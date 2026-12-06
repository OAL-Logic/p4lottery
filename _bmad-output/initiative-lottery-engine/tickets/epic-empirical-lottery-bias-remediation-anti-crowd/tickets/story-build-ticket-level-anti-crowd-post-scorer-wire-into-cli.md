---
id: 3
type: story
title: "Build Ticket-Level Anti-Crowd Post-Scorer & Wire Into CLI"
parent: epic-empirical-lottery-bias-remediation-anti-crowd
covers: [R1]
okrs: []
invariants: []
context: ["engine/modules/geometry.py", "engine/strategies/statistical/crowd_avoidance.py", "engine/cli/commands/suggest.py", "engine/cli/commands/combo_rank.py", "engine/cli/commands/observatory.py", "engine/cli/commands/genetic_wheel.py", "engine/adapters/__init__.py"]
after: [1]
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the empirical bias SPEC, capabilities CAP-3 and CAP-4 (companion `brownfield-remediation.md`). Requirement IDs cite epic R1. -->

# Build Ticket-Level Anti-Crowd Post-Scorer & Wire Into CLI

## Description

Strategies score single balls. Nothing scores a whole ticket for crowding patterns such as a full row, a diagonal or a past winning combination. This story adds one ticket-level post-scorer, shows it in the CLI commands that rank tickets and adds the opt-in flag for regional priors.

## Requirements

- **R1-a — Product score:** WHEN the scorer rates a ticket, it shall multiply the unpopularity factor of each ball.
- **R1-b — Geometry:** WHEN a ticket forms a full row, a full column or a diagonal on the game board, the scorer shall penalize it.
- **R1-c — Board from rules:** The scorer shall read the board width from `DrawRules.board_cols`.
- **R1-d — History:** WHEN a ticket equals a past winning combination, the scorer shall block it or apply a heavy penalty.
- **R1-e — Fixed odds:** WHEN the game is `fixed` in `payout_structure`, the scorer shall emit no positive crowd multiplier.
- **R1-f — Scope text:** WHEN the CLI prints a crowd score, it shall state that the score covers pari-mutuel prize tiers only.
- **R1-g — Flag:** WHEN a user passes `--regional-priors` to `suggest`, `combo-rank`, `wheel` or `observatory`, the command shall enable the opt-in priors.
- **R1-h — Default off:** WHEN a user omits `--regional-priors`, the command shall apply no regional prior.
- **R1-i — JSON stable:** WHEN a command prints JSON, it shall keep every existing field and add the crowd score as a new field.

## Invariants & Boundaries

- Must not change: tickets chosen by a command without the new score, unless the user asks for crowd ranking.
- Must not claim a higher chance to win (epic Boundaries). The score tells which tickets share a prize with fewer players.
- Must not add a second CLI. The code lives in `engine/` and `./p4lottery` (`AGENTS.md`, Single Canonical CLI Policy).
- Must not hardcode pool size, pick count or one-based indexing. Support the zero-indexed `br/lotomania` pool.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R1-a | two tickets with different ball factors | score equals the product | Unit test |
| R1-b, R1-c | a full row on boards of 10 and 5 columns | penalized in both | Unit test |
| R1-d | a past winner of `br/mega-sena` | blocked or penalized | Automated test |
| R1-e | a `fixed` game | no multiplier above 1.0 | Automated test |
| R1-g, R1-h | each of the four commands, with and without the flag | priors only with the flag | CLI test |
| R1-b on 3 games | `br/mega-sena`, `br/lotofacil`, `us/powerball` | patterns found on each | Automated test |
| R1-i | `--json` output before and after | old fields identical | Regression test |

Verify: Run `./p4lottery suggest --game br/mega-sena --json` with and without `--regional-priors`. Both run. Only the second one lists priors with their source.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-empirical-lottery-bias-remediation-anti-crowd/epic-empirical-lottery-bias-remediation-anti-crowd.md, section Requirements
- spec — _bmad-output/initiative-lottery-engine/tickets/epic-empirical-lottery-bias-remediation-anti-crowd/spec-empirical-bias-and-validation-upgrades/brownfield-remediation.md, row "New ticket-level module"

## Notes

- Risk: `medium`. The score ranks tickets that users may buy. The router tier rises. The thorough review does not start.
- Assumption: The new module is `engine/modules/anti_crowd.py`. The path is new. The brownfield spec allows a filter tier instead. The builder picks one and records it in the plan.
- Assumption: The `wheel` command in the SPEC maps to `engine/cli/commands/genetic_wheel.py` or to the `wheels` package. The builder confirms the command name with `./p4lottery --help`.
- Decision: The story declares `after` on story 13.1, because R1-e needs the `payout_structure` field.
