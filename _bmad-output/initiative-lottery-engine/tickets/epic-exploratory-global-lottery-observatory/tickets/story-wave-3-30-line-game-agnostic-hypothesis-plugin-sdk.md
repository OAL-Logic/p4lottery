---
id: 14
type: story
title: "Wave 3: 30-Line Game-Agnostic Hypothesis Plugin SDK"
parent: epic-exploratory-global-lottery-observatory
covers: [R5]
okrs: []
invariants: []
context:
  - engine/modules/observatory.py
  - engine/cli/commands/observatory.py
  - engine/adapters/__init__.py
  - engine/modules/global_fringe_benchmark.py
  - tests/test_popperian_governance.py
  - tests/test_observatory.py
  - docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
  - docs/adr/0005-fringe-crazy-theories-and-popperian-falsification.md
  - DESIGN.md
  - EXPERIENCE.md
after: [3, 4, 6, 8]
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the observatory SPEC, capabilities CAP-8 and CAP-1 (stories.yaml entry 14; architecture AD-6; ADR-0004 and ADR-0005). Requirement IDs cite epic R5. -->

# Wave 3: 30-Line Game-Agnostic Hypothesis Plugin SDK

## Description

Advanced users want to write their own hypothesis in a few lines. This story defines a small plugin contract: a function from `DrawRules` to a weight vector. `./p4lottery` loads the plugin, runs it on any game and sends it through the hygiene filter, the X-Ray and the Devil's Advocate.

## Requirements

- **R5-a — Contract:** The SDK shall define a plugin as a function that takes `DrawRules` and returns a weight for each number.
- **R5-b — Sample plugin:** The repository shall hold a sample plugin of at most 30 lines.
- **R5-c — Load:** WHEN the user loads a plugin through `./p4lottery`, the command shall run it on the chosen game.
- **R5-d — Normalize:** WHEN a plugin returns weights, the SDK shall normalize them to a valid weight vector.
- **R5-e — Bonus pool:** WHERE the game has a bonus pool, the contract shall let the plugin return a second vector.
- **R5-f — Zero-indexed pool:** WHEN the pool starts at 0, the SDK shall pass the correct number range to the plugin.
- **R5-g — Pipeline:** WHEN a plugin runs, its output shall pass the hygiene filter, the X-Ray and the Devil's Advocate.
- **R5-h — Bad plugin:** IF a plugin is invalid, THEN the SDK shall print a clear diagnostic and keep the observatory running.
- **R5-i — Isolation:** The SDK shall keep each plugin out of the production auto-ensembles until the Devil's Advocate rejects `H0`.
- **R5-j — Offline:** The SDK shall run a plugin with no network access.

## Invariants & Boundaries

- Must not change: production scorers and the auto-ensembles.
- Must not add a second CLI or a standalone plugin runner (Single Canonical CLI policy).
- Must not run plugin code with network access in tests.
- Must not assume a game. Test `br/mega-sena`, `br/lotofacil` and `us/powerball`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R5-a, R5-b | sample plugin file | contract met; 30 lines or fewer | Unit test with a line count |
| R5-c, R5-d | sample plugin on the three reference games | rule-valid tickets; weights sum to 1 | Parametrized test |
| R5-e | `us/powerball` | second vector accepted | Unit test |
| R5-f | `br/lotomania` | numbers 0 to 99 offered | Unit test |
| R5-g | plugin through the pipeline | hygiene audit, X-Ray and a Devil's Advocate report | Integration test |
| R5-h | a plugin that raises, and one that returns NaN | diagnostic printed; process continues | Negative test |
| R5-i | a passing plugin | absent from the auto-ensemble list | `tests/test_popperian_governance.py` |

Verify: Load the sample plugin on each reference game. Then load a broken plugin. The diagnostic names the fault and the observatory keeps running.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/epic-exploratory-global-lottery-observatory.md, section Requirements
- architecture — _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md (AD-6)
- adr — docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md; docs/adr/0005-fringe-crazy-theories-and-popperian-falsification.md

## Notes

- Risk: `medium`. The SDK runs code the user wrote. A bad plugin must not crash or leak into production scoring. The router tier rises. The thorough review does not start. Check beyond the criteria: run a plugin that loops or raises at import time.
- Decision: The plan has a human checkpoint and the story has a done checkpoint (both `true` in `tickets.toml`). The loop stops after the plan and after the build.
- Assumption: A plugin has no sandbox. It runs with the user's rights, as local code that the user chose. The docs say so. A stronger sandbox is a later story.
- Assumption: Story 14.12 may reuse this contract for recipes. If so, the first of the two stories to merge defines the contract and the other follows it.
