---
id: 3
type: story
title: "Wave 1: Modular Lens Patchbay & Selectable Entropy Flavors"
parent: epic-exploratory-global-lottery-observatory
covers: [R1]
okrs: []
invariants: []
context:
  - DESIGN.md
  - EXPERIENCE.md
  - docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
  - docs/adr/0005-fringe-crazy-theories-and-popperian-falsification.md
  - _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md
  - _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/observatory-concepts.md
after: []
refined: true
hitl: false
risk: low
---

# Wave 1: Modular Lens Patchbay & Selectable Entropy Flavors

## Description

As a player blending several analytical and random approaches, I want a game-agnostic lens patchbay with the 8 lens categories and at least 4 offline Pure Random entropy flavors. Weights auto-normalize in the same way every time.

## Requirements

- **R1 — Eight categories:** The patchbay shall offer lenses in Pure Random, Weighted, Analytical, Algorithmic, Heuristic, Statistical, Scientific-Paper and Esoteric.
- **R1 — Entropy flavors:** The patchbay shall offer at least 4 Pure Random flavors: OS hardware, Lorenz chaos, local quantum simulation and fractal noise.
- **R1 — Offline:** The patchbay shall run every lens with no network call and no API key.
- **R1 — Normalize:** WHEN the user changes one weight, the patchbay shall rescale the unlocked weights so all weights sum to 100%.
- **R1 — Deterministic:** The patchbay shall return the same normalized vector for the same inputs.
- **R1 — Locked weights:** WHEN a weight is locked, the patchbay shall leave it unchanged.
- **R1 — Tier isolation:** The patchbay shall exclude Esoteric lenses from every production auto-ensemble (ADR-0005).
- **R1 — Bad input:** IF a lens name or weight is invalid, THEN the CLI shall exit non-zero and list the valid lens names.
- **R1 — Game agnostic:** The patchbay shall take pool size, pick count and bonus pools from `DrawRules` only.

## Invariants & Boundaries

- Binding invariants: none beyond the epic. ADR-0004 and ADR-0005 bind this story through the context list.
- Must not change: the existing `--lenses` string format, such as `markov:50,weighted:30,random:20`. The `--lenses` flag loses its `-l` short form to `--locale`.
- Out of scope: Devil's Advocate falsification (story 14.8) and the Paper Card recipes (story 14.12).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| Eight categories | List the lens catalog | Each of the 8 categories has at least one lens | Automated test |
| Entropy flavors | Run each flavor on 3 games | 4 or more flavors give rule-valid tickets offline | Parametrized test |
| Normalize | Set one of 3 weights to 60 with one locked | Unlocked weights rescale, total is exactly 100% | Unit test |
| Deterministic | Same weights twice | Equal vectors | Unit test |
| Tier isolation | Build an auto-ensemble | No Esoteric lens appears | Unit test |
| Bad input | `--lenses nope:10` | Non-zero exit, valid names listed | Negative test |

Verify: Run the patchbay on `br/mega-sena`, `br/lotofacil` and `us/powerball` with a blend of 3 categories and an entropy flavor. Each run prints rule-valid tickets and weights that sum to 100%.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/epic-exploratory-global-lottery-observatory.md, section Requirements
- design — DESIGN.md, section Components (Modular Lens Patchbay)
- design — EXPERIENCE.md, section Component Patterns
- architecture — _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md (AD-4)
- decision — docs/adr/0005-fringe-crazy-theories-and-popperian-falsification.md

## Notes

- Decision: 2026-12-06 Registry tiers map to lens categories as follows. `statistical` to Statistical, `ml` and `deep` to Algorithmic, `foundation` to Analytical, `fun` to Esoteric, and the `weighted` strategy to Weighted. Heuristic gets the `pattern` strategy. Scientific-Paper lenses arrive in story 14.12. Chosen by the user's rule: use the most common convention.
- Decision: 2026-12-06 `-l` means `--locale` on every command, as in the rest of the CLI. `observatory --lenses` keeps only its long flag. The existing `observatory` tests and help text change to match.
- Assumption: Lorenz chaos, local quantum simulation and fractal noise can reuse the existing entropy and quantum modules. Check at pickup.
