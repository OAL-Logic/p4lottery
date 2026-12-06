---
id: 6
type: story
title: "Harden `QuantumSidecar` Fallback, `EnvironmentalService` Client Lifecycle & Epic 1 CI Tests"
parent: epic-shared-core-remediation-from-the-epic
covers: [R1, R7]
okrs: []
invariants: []
context: ["engine/modules/cosmic.py", "engine/modules/environment.py", "tests/test_cosmic_quantum.py", "tests/test_cosmic.py", "tests/test_kabbalistic.py", ".github/workflows/ci.yml"]
after: []
refined: true
hitl: false
risk: low
---

<!-- Refined Story: source is the Epic 1 retrospective and the Epic 2 retrospective, finding F-11. Requirement IDs cite epic R1 and R7. -->

# Harden `QuantumSidecar` Fallback, `EnvironmentalService` Client Lifecycle & Epic 1 CI Tests

## Description

`QuantumSidecar.distill_entropy` loads PennyLane before it reaches the fallback path, so a machine without the quantum libraries raises `ModuleNotFoundError`. `EnvironmentalService` never closes its HTTP client and uses a deprecated UTC call. Two of three quantum tests fail, and CI does not run them. This story fixes the three defects.

## Requirements

- **R7-a — Fallback without libraries:** WHEN `distill_entropy` runs and PennyLane or Braket is not installed, it shall return the `_vae_fallback` result.
- **R7-b — Forced fallback:** WHEN `force_fallback=True`, `distill_entropy` shall return the fallback result without loading a quantum library.
- **R1-a — Device size:** WHEN PennyLane is installed, `distill_entropy` shall create the local device with `wires` equal to the `qubits` argument.
- **R1-b — Result shape:** WHEN `distill_entropy` returns, the result shall hold the same keys for the quantum path and the fallback path.
- **R7-c — Client close:** WHEN a caller closes `EnvironmentalService`, it shall close its HTTP client.
- **R7-d — Context use:** WHEN a caller uses `EnvironmentalService` in a `with` block, it shall close the client at the end of the block.
- **R7-e — UTC time:** The environment module shall create timestamps with timezone-aware UTC time and raise no deprecation warning.
- **R1-c — Real assertions:** Each test in `tests/test_cosmic_quantum.py` shall assert a value that a wrong build changes.
- **R7-f — CI:** WHEN the CI workflow runs, it shall run `tests/test_cosmic_quantum.py` and `tests/test_kabbalistic.py` without PennyLane installed.

## Invariants & Boundaries

- Must not change: the trace-distance rule (fallback above 0.05).
- Must not make PennyLane or Braket a required dependency. They stay lazy and optional.
- Must not change: the timestamp format that consumers parse, apart from the explicit UTC offset. Keep ISO 8601.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R7-a, R7-b | PennyLane import blocked, `qubits=4` | fallback result, no exception | Automated test |
| R1-a | PennyLane installed (skip if absent), `qubits=6` | device has 6 wires | Automated test, skip when missing |
| R1-b | quantum and fallback results | same keys | Automated test |
| R7-c, R7-d | `with EnvironmentalService() as s` | client closed after the block | Automated test |
| R7-e | `python -W error -c "import engine.modules.environment"` and a call that builds a timestamp | no `DeprecationWarning` | Command check |
| R7-f | CI job on a clean venv with `.[ml,api]` | the two test files pass | CI run |

Verify: Run `pytest tests/test_cosmic_quantum.py tests/test_kabbalistic.py -W error::DeprecationWarning` in a venv without PennyLane. All tests pass.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-shared-core-remediation-from-the-epic/epic-shared-core-remediation-from-the-epic.md, section Requirements
- evidence — _bmad-output/initiative-lottery-engine/tickets/epic-the-resonance-bridge/epic-the-resonance-bridge-retrospective.md; _bmad-output/initiative-lottery-engine/tickets/epic-the-oracles-retina/epic-the-oracles-retina-retrospective.md, finding F-11

## Notes

- Assumption: "Epic 1's Python tests" are `tests/test_cosmic_quantum.py` and the cosmic tests that the Epic 1 retrospective names. The builder reads that retrospective for the full list and adds any file it names.
- Assumption: Some `tests/test_cosmic_quantum.py` cases fail today with `ModuleNotFoundError: pennylane`. The fix makes them pass without the library and skips the library-only case.
