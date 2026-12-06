---
id: 13
type: story
title: "Wave 3: External World-Correlation Sandbox with Bundled Offline CSVs & Opt-In Fetcher Plugins"
parent: epic-exploratory-global-lottery-observatory
covers: [R5]
okrs: []
invariants: []
context:
  - engine/modules/observatory.py
  - engine/cli/commands/observatory.py
  - engine/modules/cosmic.py
  - engine/modules/global_fringe_benchmark.py
  - tests/test_popperian_governance.py
  - docs/adr/0005-fringe-crazy-theories-and-popperian-falsification.md
  - THIRD_PARTY_NOTICES.md
  - DESIGN.md
  - EXPERIENCE.md
after: [8]
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the observatory SPEC, capability CAP-8 (stories.yaml entry 13; architecture AD-7; ADR-0005). Requirement IDs cite epic R5. -->

# Wave 3: External World-Correlation Sandbox with Bundled Offline CSVs & Opt-In Fetcher Plugins

## Description

Curious users want to test whether a real-world series, such as moon phase, correlates with draws. This story adds a sandbox that runs lag correlation and permutation tests on a CSV. It ships small offline sample files. Fetcher plugins that use the network stay opt-in.

## Requirements

- **R5-a — Bundled samples:** WHEN the user picks a bundled CSV, the sandbox shall run lag correlation and a permutation test against the draw history.
- **R5-b — Permutation p-value:** The sandbox shall report a permutation p-value with its number of permutations.
- **R5-c — Fetcher plugin:** WHEN the user enables a fetcher plugin, the sandbox shall run the same tests on the series that the plugin returns.
- **R5-d — Opt-in:** The sandbox shall make no network call unless the user enables a fetcher plugin.
- **R5-e — No key needed:** The sandbox shall need no API key for a bundled CSV.
- **R5-f — Bad CSV:** IF a CSV lacks a required column, THEN the sandbox shall name the column in plain English.
- **R5-g — Fallback:** IF a CSV is invalid, THEN the sandbox shall offer the bundled sample as a one-step fallback.
- **R5-h — Isolation:** The sandbox shall keep any lens it creates out of the production auto-ensembles (ADR-0005).
- **R5-i — Offline mark:** WHILE no plugin is enabled, the sandbox shall show an Offline mode pill.
- **R5-j — Null wording:** WHEN a result is not significant, the sandbox shall say so in plain words.
- **R5-k — Cause wording:** WHEN a result is significant, the sandbox shall state that correlation is not a cause.

## Invariants & Boundaries

- Must not change: scorer weights and the production auto-ensembles.
- Must not call the network in tests. Use a stub plugin.
- Must not ship a CSV without a recorded source and terms in `THIRD_PARTY_NOTICES.md`. Generate synthetic samples when the terms are unclear.
- Must not assume a game. Test `br/mega-sena`, `br/lotofacil` and `us/powerball`.
- Out of scope: real fetcher plugins for lunar, geomagnetic, weather and seismic data. Ship one stub and the plugin contract.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R5-a, R5-b | bundled lunar sample on the three reference games | p-value and permutation count | Parametrized test |
| R5-c, R5-d | stub plugin on, then off | network call only when on | Test with a socket guard |
| R5-e | no key set | bundled run works | Automated test |
| R5-f, R5-g | CSV without the date column | column named; fallback offered | Negative test |
| R5-h | a significant result | lens not in auto-ensembles | `tests/test_popperian_governance.py` |
| R5-i, R5-j | output text | pill shown; neutral wording | Text test |

Verify: Run the bundled lunar sample on each reference game with the network blocked. Then load a CSV with a missing column. The message names the column and offers the sample.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/epic-exploratory-global-lottery-observatory.md, section Requirements
- architecture — _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md (AD-7)
- adr — docs/adr/0005-fringe-crazy-theories-and-popperian-falsification.md
- policy — AGENTS.md, section Third-Party Content & Licensing Policy

## Notes

- Risk: `medium`. The story adds data files and a plugin hook that can reach the network. A data file with unclear terms breaks the licensing policy. The router tier rises. The thorough review does not start.
- Decision: The plan has a human checkpoint (`plan_checkpoint = true`). The loop stops after the plan.
- Assumption: `engine/modules/cosmic.py` already computes lunar phase. The builder may generate the lunar sample from it with no outside data.
- Assumption: Many lag tests raise the false-positive rate. The sandbox applies the Bonferroni correction of story 14.8 when it runs several lags.
