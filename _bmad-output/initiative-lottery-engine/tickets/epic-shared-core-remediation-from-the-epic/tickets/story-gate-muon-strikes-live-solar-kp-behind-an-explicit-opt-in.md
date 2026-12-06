---
id: 3
type: story
title: "Gate Muon Strikes & Live Solar Kp Behind an Explicit Opt-In"
parent: epic-shared-core-remediation-from-the-epic
covers: [R2, R3]
okrs: []
invariants: []
context: ["engine/strategies/__init__.py", "engine/strategies/fun/kabbalistic.py", "engine/modules/cosmic.py", "tests/test_cosmic.py", "tests/test_kabbalistic.py"]
after: []
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the Epic 2 retrospective, findings F-04 and F-11. Requirement IDs cite epic R2 and R3. -->

# Gate Muon Strikes & Live Solar Kp Behind an Explicit Opt-In

## Description

`BaseStrategy.suggest` runs the muon-strike mutation and a live Solar Kp fetch on every call. Deterministic strategies and backtests get mutated tickets and a blocking network call. This story runs both only when the caller opts in with the existing `chaos` argument.

## Requirements

- **R3-a — Muon off by default:** WHEN `suggest` runs with `chaos=False`, it shall return tickets with no muon-strike mutation.
- **R3-b — Muon on:** WHEN `suggest` runs with `chaos=True`, it shall apply the muon-strike simulation to the tickets.
- **R2-a — No live Kp by default:** WHEN `suggest` runs with `chaos=False`, it shall make no request for the live Solar Kp.
- **R2-b — Live Kp on:** WHEN `suggest` runs with `chaos=True` and no seed, it shall read the live Solar Kp.
- **R2-c — Kp recorded:** WHEN `suggest` runs with `chaos=True`, it shall record the Solar Kp value it used in `metadata`.
- **R3-c — Determinism:** WHEN two calls use the same seed, history and strategy with `chaos=False`, `suggest` shall return identical tickets.
- **R3-d — Metadata on strike:** WHEN a muon strike occurs, `suggest` shall set the muon keys in `metadata`.
- **R3-f — No metadata without strike:** WHEN no muon strike occurs, `suggest` shall set no muon key in `metadata`.
- **R2-d — Kabbalistic:** WHEN `KabbalisticStrategy.suggest` runs with `chaos=True`, it shall not pin the Kp to `3.0`.
- **R3-e — Unmocked tests:** The tests of the muon path shall call the real `simulate_muon_strike_detailed`.

## Invariants & Boundaries

- Must not change: the `chaos` flag meaning for the environmental jitter (`env_jitter`), which `--chaos` already enables.
- Must not change: ticket validity. A mutated ticket stays inside the game pool and keeps its pick count.
- Must not assume a game. Test on `br/mega-sena` (6/60), `br/lotofacil` (15/25) and `us/powerball` (5/69 plus bonus).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R3-a, R2-a | 200 calls, `chaos=False`, Kp fetch patched to raise | no strike, no fetch, no error | Automated test |
| R3-b, R2-b | `chaos=True`, no seed, Kp fetch counted | fetch called once, strikes possible | Automated test |
| R3-c | same seed, two calls, three games | identical tickets | Automated test |
| R3-d | forced strike with a real `simulate_muon_strike_detailed` and rate 1.0 | `muon_strike` key present | Automated test |
| R2-d | `KabbalisticStrategy`, `chaos=True` | Kp passed on is the live value | Automated test |

Verify: Run `pytest tests/test_cosmic.py tests/test_kabbalistic.py`. Run `./p4lottery suggest` twice with `--seed 42` and no `--chaos`. The two outputs match.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-shared-core-remediation-from-the-epic/epic-shared-core-remediation-from-the-epic.md, section Requirements
- evidence — _bmad-output/initiative-lottery-engine/tickets/epic-the-oracles-retina/epic-the-oracles-retina-retrospective.md, findings F-04 and F-11
- doc — engine/cli/main.py, option `--chaos`

## Notes

- Risk: `medium`. Wrong gating changes ticket content for every strategy, but a test run shows it at once. The router tier rises. The thorough review does not start.
- Assumption: The opt-in is the existing `chaos` argument of `suggest` and the `--chaos` CLI flag. No new flag. The help text of `--chaos` names muon strikes and live Kp after the change. Confirm at pickup.
- Assumption: With `chaos=True` and a seed, the live Kp makes the result differ between two runs even with the same seed. The seed fixes the random draws only. R2-c records the Kp value so a run can be repeated. If the user wants a seeded chaos run to be fully repeatable, that needs a decision on a Kp override.
- Assumption: The story does not add the API field for chaos. The API default is off. Story 11.4 owns API contract changes.
