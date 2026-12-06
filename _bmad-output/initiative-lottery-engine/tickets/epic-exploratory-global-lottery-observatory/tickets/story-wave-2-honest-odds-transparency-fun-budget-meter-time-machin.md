---
id: 10
type: story
title: "Wave 2: Honest Odds Transparency, Fun-Budget Meter, Time-Machine Regret Shield & Streak Cool-Down"
parent: epic-exploratory-global-lottery-observatory
covers: [R4]
okrs: []
invariants: []
context:
  - engine/modules/observatory.py
  - engine/cli/commands/observatory.py
  - engine/modules/discrete_math.py
  - tests/test_observatory.py
  - DESIGN.md
  - EXPERIENCE.md
  - docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
  - _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md
after: [2, 9]
refined: true
hitl: false
risk: high
---

<!-- Refined Story: source is the observatory SPEC, capability CAP-7 (stories.yaml entry 10). Requirement IDs cite epic R4. Scope follows the epic Decision of 2026-12-06: CLI/TUI and shared engine only. -->

# Wave 2: Honest Odds Transparency, Fun-Budget Meter, Time-Machine Regret Shield & Streak Cool-Down

## Description

Players should see the true odds, set their own spending cap and see how luck behaves over 100 draws. This story adds exact odds, a voluntary budget meter, a 100-draw replay and a calm cool-down card after a lucky streak. It must never push a player to play more.

## Requirements

- **R4-a — Exact odds:** WHEN the CLI shows odds, it shall compute them from `DrawRules` as an exact hypergeometric value.
- **R4-b — No win percentage:** The CLI shall print no win-percentage claim and no phrase that suggests a guaranteed win.
- **R4-c — Budget meter:** WHEN the user sets a fun-budget cap, the CLI shall show the spent amount, the cap and the rest.
- **R4-d — Cap lock:** WHEN the spent amount reaches the cap, the CLI shall refuse to generate real tickets.
- **R4-e — League open:** WHILE the cap lock holds, the Paper League and the Blind Taste Test shall stay usable.
- **R4-f — Voluntary:** WHEN the user has set no cap, the CLI shall apply no lock.
- **R4-g — Regret Shield:** WHEN the user starts the replay, the CLI shall replay 100 historical draws and show the budget path.
- **R4-h — Sample note:** The replay shall state that the result describes past draws and not a forecast.
- **R4-i — Cool-Down:** WHEN a simulated or real run hits 4 of 6 or an equal share of the pick count, the CLI shall show the Cool-Down card.
- **R4-j — Calm style:** The Cool-Down card shall carry no alarm color, no "HOT" badge and no bet-again prompt.
- **R4-k — Cost from game:** WHEN the CLI computes spending, it shall take each ticket price from `GameDefinition`.

## Invariants & Boundaries

- Must not change: the odds of any game. The story only displays them.
- Must not nudge the user to spend. A test fails on any prompt that invites a new bet after a win.
- Must not store a name or a birth date. The meter stores amounts only.
- Must not assume a game. Test `br/mega-sena`, `br/lotofacil` and `us/powerball`.
- Out of scope: Desktop, Web and Mobile versions of these cards (parked in the epic Notes).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R4-a | `br/mega-sena`, `br/lotofacil`, `us/powerball` | `1 in 50,063,860`, `1 in 3,268,760`, `1 in 292,201,338` | Unit test |
| R4-b | all new output strings | no banned phrase from a fixed list | Text test |
| R4-c, R4-d | cap of 3 tickets, 3 generated | lock on the fourth request | CLI test |
| R4-e | locked state, open the league | league works | CLI test |
| R4-f | no cap, 50 tickets | no lock | CLI test |
| R4-g, R4-h | 100 draws of `br/lotofacil` | path shown with the past-draws note | Automated test |
| R4-i, R4-j | simulated 4-of-6 run on `br/mega-sena` | card shown, no alarm styling | Snapshot test |

Verify: Set a cap of two tickets and generate three on `br/lotofacil`. The third request is refused and the league still opens. Then trigger the simulated streak and read the card.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/epic-exploratory-global-lottery-observatory.md, section Requirements
- design — DESIGN.md (Odds Reality and Fun-Budget card, Dome Shutter card); EXPERIENCE.md (voice)
- adr — docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md

## Notes

- Risk: `high`. The story shows odds and money amounts to players and locks real-ticket generation. A wrong number or a nudge harms the user. Check beyond the criteria: compare the three odds values with the published prize rules of each lottery, and read every new string aloud for hype.
- Decision: The plan has a human checkpoint and the story has a done checkpoint (both `true` in `tickets.toml`). The loop stops after the plan and after the build.
- Assumption: Exact odds come from `rules.jackpot_odds` or `engine/modules/discrete_math.py` (story 12.4 uses the same source). The builder reuses them and writes no new odds formula.
- Assumption: "Spent amount" is the count of tickets generated times the game price, as in the pilot flags `--budget-used` and `--budget-cap`. Real purchases are not visible to the engine.
- Assumption: The ASD-STE100 style applies to CLI help text in `engine/` (`AGENTS.md`). New strings follow short, active sentences.
