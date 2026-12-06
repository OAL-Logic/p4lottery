---
id: 4
type: story
title: "Multi-Archetype Suggest API Contract (Lotomania 500, Bonus Tickets, Slug & Full-Pool Guard)"
parent: epic-shared-core-remediation-from-the-epic
covers: []
okrs: []
invariants: []
context: ["engine/api/main.py", "engine/api/models.py", "app/utils/muon-strike.ts", "app/utils/__tests__/muon-strike.test.ts", "tests/test_api_suggest_gap.py"]
after: []
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the Epic 2 retrospective, finding F-07. The story traces to no epic requirement. Requirement IDs are local (S4-). -->

# Multi-Archetype Suggest API Contract (Lotomania 500, Bonus Tickets, Slug & Full-Pool Guard)

## Description

`POST /games/br/lotomania/suggest` returns HTTP 500. The response model drops `bonus_tickets`, so Powerball bonus balls never reach a client. The muon client utility has a wrong slug for EuroMillions and strikes a full pool without effect. This story fixes the four defects and proves them on four archetypes.

## Requirements

- **S4-a — Lotomania:** WHEN a client requests suggestions for `br/lotomania`, the API shall answer HTTP 200 with tickets of 50 numbers from 00 to 99.
- **S4-b — Zero-indexed pool:** WHEN the pool starts at 0, the API shall return tickets that hold 0 and 99 as valid values.
- **S4-c — Bonus tickets:** WHEN the game has a bonus pool, the response shall carry `bonus_tickets` with one bonus list for each ticket.
- **S4-d — No bonus:** WHEN the game has no bonus pool, the response shall carry an empty `bonus_tickets` list.
- **S4-e — Slug:** The muon client utility shall use the registry slug `eu/euro-millions`.
- **S4-f — Full pool:** WHEN a ticket holds every number of the pool, the muon client utility shall return the ticket and report no strike.
- **S4-g — Unknown game:** IF the slug is not in the registry, THEN the API shall answer HTTP 404 with the unknown slug in the message.

## Invariants & Boundaries

- Must not change: the request and response fields that clients use today. `bonus_tickets` is a new field.
- Must not hardcode a game. Pool range, pick count and bonus rules come from `DrawRules`.
- Out of scope: the dynamic `/games` selector in `app/` and the `DrawRules` fetch. The retrospective deferred them.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| S4-a, S4-b | `br/lotomania` request, 20 draws of history | 200, 50 numbers each, values inside 0 to 99 | API contract test |
| S4-c | `us/powerball` request | `bonus_tickets` has one list of 1 number in 1 to 26 per ticket | API contract test |
| S4-d | `br/mega-sena` request | `bonus_tickets` equals `[]` | API contract test |
| S4-e | muon utility with `eu/euro-millions` | the game rules resolve | Unit test (`bun test`) |
| S4-f | ticket of 15 numbers in a pool of 15 | ticket unchanged, no strike | Unit test (`bun test`) |
| S4-g | slug `xx/none` | 404 | Negative test |

Verify: Post a request for `br/lotomania` and one for `us/powerball`. The first returns 200 with 50 numbers. The second returns a `bonus_tickets` list.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-shared-core-remediation-from-the-epic/epic-shared-core-remediation-from-the-epic.md, section Notes
- evidence — _bmad-output/initiative-lottery-engine/tickets/epic-the-oracles-retina/epic-the-oracles-retina-retrospective.md, finding F-07
- doc — data/registry.yaml, slug `eu/euro-millions`

## Notes

- Risk: `medium`. The change touches a public API contract. A wrong response shape breaks clients, but tests show it at once.
- Assumption: The failing request is the one in the retrospective, an index error with message `index 20 is out of bounds for axis 1 with size 20`. The builder reproduces it first. If it no longer fails, the story keeps the tests and adds proof that no fix is needed.
- Assumption: The `app/` unit tests run with `bun test`. The retrospective found `app/` tests broken (missing `blakejs`). If the harness still fails, the builder verifies S4-e and S4-f with a minimal runnable test. Fixing the `app/` test harness is out of scope.
