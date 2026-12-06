---
id: 11
type: story
title: "Wave 3: Global Lottery Atlas, Universal Lens Teleport & Draw-Fairness Observatory"
parent: epic-exploratory-global-lottery-observatory
covers: [R1]
okrs: []
invariants: []
context:
  - engine/adapters/registry.py
  - engine/adapters/__init__.py
  - data/registry.yaml
  - engine/modules/observatory.py
  - engine/modules/hardware_entropy.py
  - engine/modules/dispatch/caixa.py
  - docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
  - DESIGN.md
  - EXPERIENCE.md
after: [2, 3]
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the observatory SPEC, capabilities CAP-1 and CAP-8 (stories.yaml entry 11; ADR-0004). Requirement IDs cite epic R1. -->

# Wave 3: Global Lottery Atlas, Universal Lens Teleport & Draw-Fairness Observatory

## Description

Players want to browse world lotteries and reuse one saved lens recipe on any of them. This story adds an Atlas of registered games with rules and exact odds, a fairness view of each draw archive, and a one-step teleport of a recipe to another game.

## Requirements

- **R1-a — Atlas list:** WHEN the user opens the Atlas, the command shall list each registered game with its rules and exact odds.
- **R1-b — Odds source:** The Atlas shall compute odds from `DrawRules` and hold no per-game constant.
- **R1-c — Fairness view:** WHEN the user opens a game, the Atlas shall show a draw-fairness result for its local archive.
- **R1-d — Fairness facts:** The fairness view shall show the number of draws, the test used and its p-value.
- **R1-e — Wording:** WHEN a test flags a deviation, the Atlas shall describe it as a statistical result and not as proof of an unfair draw.
- **R1-f — Teleport:** WHEN the user teleports a saved lens recipe to another game, the command shall produce rule-valid tickets for that game.
- **R1-g — No manual change:** WHEN the command teleports a recipe, the user shall change no other setting.
- **R1-h — Offline mark:** WHILE the archive is local, the Atlas shall show an offline-archive mark.
- **R1-i — Dispatch scope:** The Atlas shall offer assisted browser dispatch for `br/*` games only.
- **R1-j — Shortcut:** WHEN the user presses `g` then `a` in the TUI, the TUI shall open the Atlas.

## Invariants & Boundaries

- Must not change: the adapters under `engine/adapters/`. The Atlas reads them through the registry.
- Must not hardcode a pool size, a pick count or an indexing base.
- Must not claim a game is "rigged" or "due". The page states each draw is independent.
- Must not add a dispatcher for a non-Brazilian game (Browser Dispatch policy of `AGENTS.md`).
- Out of scope: Desktop and Web Atlas views (parked in the epic Notes).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R1-a, R1-b | every game of the registry | one row each with rules and odds | CLI test |
| R1-c, R1-d | `br/mega-sena` archive | draw count, test name, p-value | CLI test |
| R1-e | a synthetic biased archive | neutral wording, no "rigged" | Text test |
| R1-f, R1-g | one recipe teleported to `br/mega-sena`, `br/lotofacil`, `us/powerball` | rule-valid tickets | Parametrized test |
| R1-f | zero-indexed `br/lotomania` | tickets inside 0 to 99 | Unit test |
| R1-h | local archive | mark shown | CLI test |
| R1-i | `us/powerball` | no dispatch action | CLI test |

Verify: Open the Atlas, teleport one recipe to each reference game and read the fairness note for `br/mega-sena`. Then run `python3 scripts/check_no_pii.py`.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/epic-exploratory-global-lottery-observatory.md, section Requirements
- adr — docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
- policy — AGENTS.md, section Browser Dispatch & Playwright Automation Policy

## Notes

- Risk: `medium`. The story spans every registered game. A hidden game assumption breaks one of them. The router tier rises. The thorough review does not start.
- Assumption: A "saved lens recipe" is the lens spec string that `parse_lens_spec` reads in `engine/modules/observatory.py`, saved to a local file. Story 14.3 settles its format. Hence the `after` link on story 14.3.
- Assumption: The fairness test is a chi-square test of number frequencies for each pool. The builder may add a second test. The report names each test and the sample size.
- Open question: The Atlas lists only games in `data/registry.yaml`. A game with no local archive shows rules and odds but no fairness result. Confirm this at pickup.
