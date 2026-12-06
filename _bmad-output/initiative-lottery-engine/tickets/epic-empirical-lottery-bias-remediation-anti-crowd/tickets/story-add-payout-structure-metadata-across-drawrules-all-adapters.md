---
id: 1
type: story
title: "Add `payout_structure` Metadata Across `DrawRules` & All Adapters"
parent: epic-empirical-lottery-bias-remediation-anti-crowd
covers: [R1]
okrs: []
invariants: []
context: ["engine/adapters/__init__.py", "engine/adapters/registry.py", "engine/adapters/br/caixa_base.py", "engine/adapters/br/mega_sena.py", "engine/adapters/br/lotofacil.py", "engine/adapters/us/powerball.py", "engine/adapters/us/mega_millions.py", "engine/adapters/eu/euro_millions.py", "tests/test_adapters_registry_consistency.py", "tests/test_new_adapters.py"]
after: []
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the empirical bias SPEC, capability CAP-1 (companion `brownfield-remediation.md`). Requirement IDs cite epic R1. -->

# Add `payout_structure` Metadata Across `DrawRules` & All Adapters

## Description

Crowd avoidance only pays in pari-mutuel prize tiers. `DrawRules` has no field that says how a game pays, so later scorers cannot tell a pari-mutuel game from a fixed-odds game. This story adds the field to every registered adapter. Stories 13.2 and 13.3 read it.

## Requirements

- **R1-a — Field:** `DrawRules` shall carry `payout_structure` with the values `parimutuel`, `hybrid` or `fixed`, and `parimutuel` as the default.
- **R1-b — Tiers:** WHERE a game is `hybrid`, `DrawRules` shall list the pari-mutuel tiers in `parimutuel_tiers`.
- **R1-c — Every adapter:** The registry consistency test shall fail for an adapter that has no valid `payout_structure`.
- **R1-d — Invalid value:** IF an adapter sets a value outside the three names, THEN `DrawRules` shall raise an error that names the adapter.
- **R1-e — Export:** WHEN the web export writes draw rules, it shall include `payout_structure`.

## Invariants & Boundaries

- Must not change: draw odds, pool sizes, pick counts and prices of any game.
- Must not claim that the field changes the chance to win. It scopes crowd-avoidance claims to prize tiers (epic Boundaries).
- Must not add scoring logic. Stories 13.2 and 13.3 own the consumers.
- Value assignment per game needs the published prize rules of each lottery. Cite the source in the adapter docstring.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R1-a, R1-c | every adapter in the registry | each exposes a valid value | Registry consistency test |
| R1-b | one hybrid game | `parimutuel_tiers` is not empty | Automated test |
| R1-d | an adapter with value `jackpot` | error names the adapter | Negative test |
| R1-e | `tests/test_web_export_draw_rules.py` | field present in the export | Automated test |

Verify: Run `pytest tests/test_adapters_registry_consistency.py tests/test_new_adapters.py tests/test_web_export_draw_rules.py`. All pass. Then list the field for every game with the CLI.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-empirical-lottery-bias-remediation-anti-crowd/epic-empirical-lottery-bias-remediation-anti-crowd.md, section Requirements
- spec — _bmad-output/initiative-lottery-engine/tickets/epic-empirical-lottery-bias-remediation-anti-crowd/spec-empirical-bias-and-validation-upgrades/brownfield-remediation.md, row `engine/adapters`

## Notes

- Risk: `medium`. The field gates anti-crowd claims that affect money decisions. The router tier rises. The thorough review does not start.
- Assumption: Which game is `parimutuel`, `hybrid` or `fixed` comes from public prize rules. Where a rule is not clear to the builder, it keeps the default `parimutuel` and records `Open question:` in the adapter plan. A wrong value changes later scores, so the user confirms the list at pickup.
- Decision: Stories 13.2 and 13.3 declare `after` on this story, because their scorers need the field to scope the crowd multiplier.
