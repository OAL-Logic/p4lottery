---
id: 12
type: story
title: "Wave 3: Paper-to-Strategy Recipe Book with Explicit Null Hypotheses"
parent: epic-exploratory-global-lottery-observatory
covers: [R1, R3]
okrs: []
invariants: []
context:
  - engine/modules/observatory.py
  - engine/cli/commands/observatory.py
  - engine/modules/global_fringe_benchmark.py
  - engine/services/backtest.py
  - tests/test_popperian_governance.py
  - docs/adr/0005-fringe-crazy-theories-and-popperian-falsification.md
  - DESIGN.md
  - EXPERIENCE.md
after: [3, 8]
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the observatory SPEC, capability CAP-8 (stories.yaml entry 12; ADR-0005). Requirement IDs cite epic R1 and R3. -->

# Wave 3: Paper-to-Strategy Recipe Book with Explicit Null Hypotheses

## Description

Researchers publish ideas about lottery numbers. This story packages each idea as a Paper Card with its citation, its null hypothesis, a short method note and a corrected significance threshold. A Lab user can load a recipe into the Patchbay and test it with the Devil's Advocate.

## Requirements

- **R1-a — Paper Card:** WHEN a Lab user opens a recipe, the CLI shall show the citation, the null hypothesis `H0`, a method summary and the Bonferroni threshold.
- **R1-b — Lab only:** WHILE the altitude is Ritual, the CLI shall hide Paper Cards.
- **R1-c — Offline:** WHEN the user runs a recipe, the CLI shall run it offline against `DrawRules`.
- **R1-d — Patchbay:** WHEN the user loads a recipe, the CLI shall add it to the lens blend as a lens of category Scientific-Paper.
- **R1-e — Falsify:** WHEN the user starts the Devil's Advocate for a recipe, the CLI shall test it against Pure Random.
- **R3-a — Isolation:** The CLI shall keep each recipe out of the production auto-ensembles until the Devil's Advocate rejects `H0`.
- **R3-b — Source:** The CLI shall record the citation of each recipe with a title, authors and year, and invent none.
- **R3-c — Shortcut:** WHEN the user presses `g` then `l` in the TUI, the TUI shall open the recipe book.

## Invariants & Boundaries

- Must not change: scoring behavior of existing lenses.
- Must not copy paper text. Write each method summary in own words (Third-Party Content policy of `AGENTS.md`).
- Must not claim a recipe predicts draws. The card states `H0` and the result on past draws only.
- Must not assume a game. Test `br/mega-sena`, `br/lotofacil` and `us/powerball`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R1-a | each bundled recipe | card with the four fields | CLI test |
| R1-b | Ritual altitude | no Paper Card | CLI test |
| R1-c | each recipe on the three reference games | rule-valid tickets, no network | Parametrized test |
| R1-d, R1-e | load a recipe, run the Devil's Advocate | report with corrected p-value | Integration test |
| R3-a | a recipe not yet rejected | absent from the auto-ensemble list | `tests/test_popperian_governance.py` |
| R3-b | citation fields | title, authors and year present | Data test |
| R3 | overlap check against each source text | at most 15% 8-word overlap | Script, once |

Verify: Open the recipe book at the Lab altitude, run one recipe on each reference game and falsify it. The card shows `H0` and the threshold. Ritual shows none of it.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/epic-exploratory-global-lottery-observatory.md, section Requirements
- adr — docs/adr/0005-fringe-crazy-theories-and-popperian-falsification.md
- policy — AGENTS.md, section Third-Party Content & Licensing Policy

## Notes

- Open question: Which papers go in the first set? The tickets name none. A person picks two or three and checks their license and citation at pickup. The builder must not invent a paper.
- Assumption: A recipe is a Python class with fixed metadata fields (citation, `H0`, method note). The loader reads recipes from a folder under `engine/`. Story 14.14 may later reuse the same contract.
- Decision: The story depends on stories 14.3 (Patchbay) and 14.8 (Devil's Advocate).
