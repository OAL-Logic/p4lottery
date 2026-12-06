---
id: 1
type: story
title: "Swarm Hibernation Lifecycle, Distillation Fallback & Store Guards"
parent: epic-epics-3-6-retrospective-remediation
covers: [R1, R2]
okrs: []
invariants: []
context: ["engine/swarm/cluster.py", "engine/swarm/hibernation.py", "engine/swarm/distillation.py", "engine/modules/ledger.py", "app/stores/useResonanceStore.ts", "app/utils/equalizer.ts", "tests/test_swarm_cluster.py", "tests/test_swarm_hibernation.py", "tests/test_swarm_distillation.py", "pyproject.toml"]
after: []
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the Epic 3 retrospective, findings F-01, F-03, F-04, F-05, F-06 and F-07. Requirement IDs cite epic R1 and R2. -->

# Swarm Hibernation Lifecycle, Distillation Fallback & Store Guards

## Description

A hibernated agent still shifts the manifold, and its Ray actor stays in memory. The default distillation pipeline fails on a machine without quantum libraries. Hibernation events sit outside the hash-chained ledger. This story closes those gaps and guards the Expo store against stale telemetry.

## Requirements

- **R2-a — No evolution:** WHEN `SwarmCluster.evolve()` receives a signal from a hibernated agent, it shall ignore that signal.
- **R2-b — Actor release:** WHEN `record_lifts()` hibernates an agent, it shall terminate that agent's Ray actor.
- **R2-c — Downscale order:** WHEN `scale_to()` removes agents, it shall remove hibernated slots first.
- **R2-d — Ledger event:** WHEN `HibernationMonitor` hibernates an agent, it shall write an `agent_hibernated` event to the hash-chained `ForensicLedger`.
- **R1-a — Default pipeline:** WHEN `DistillationPipeline().run()` runs with no teacher and no quantum library, it shall finish with the local fallback.
- **R1-b — Fallback marked:** WHEN the pipeline uses the fallback, its result shall name the fallback as the teacher source.
- **R1-c — Declared dependency:** The package metadata shall list `cryptography` as a dependency of the swarm channel.
- **R1-d — Stale epoch:** WHEN `setManifoldState` receives an epoch not above the stored epoch, the store shall keep its weights.
- **R1-e — Finite weights:** IF a weight is not a finite number, THEN `rebalanceWeights` and `setEqualizerWeight` shall reject it.
- **R1-f — CI:** WHEN the CI workflow runs, it shall run all `tests/test_swarm_*.py` suites.

## Invariants & Boundaries

- Must not change: the active-agent behavior of `run_round()` and the health report shape.
- Must not require PennyLane or Braket. The fallback runs without them.
- Must not change: the Forensic Ledger hash chain for existing event types.
- Must not edit `engine/modules/cosmic.py`. Story 11.6 fixes `QuantumSidecar`. This story adds the local fallback inside the pipeline.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R2-a | hibernated agent 0, one signal for agent 0 | manifold unchanged, `applied` excludes it | Cross-story regression test |
| R2-b, R2-c | `record_lifts` then `scale_to(n-1)` | actor killed; hibernated slot removed first | Automated test with a Ray stub that records `kill` |
| R2-d | hibernation event | ledger `verify()` passes and holds `agent_hibernated` | Automated test |
| R1-a, R1-b | no teacher, PennyLane import blocked | run completes, teacher source is the fallback | Default-wiring smoke test |
| R1-d | epochs 5 then 4 | weights from epoch 5 kept | `bun test` |
| R1-e | `Infinity`, `NaN` | rejected | `bun test` |
| R1-f | CI file | the four swarm suites are collected | CI run |

Verify: Run `pytest tests/test_swarm_cluster.py tests/test_swarm_hibernation.py tests/test_swarm_distillation.py` in a venv without PennyLane. All pass, including the default-teacher smoke test.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/epic-epics-3-6-retrospective-remediation.md, section Requirements
- evidence — _bmad-output/initiative-lottery-engine/tickets/epic-bio-cosmic-intelligence-swarm/epic-bio-cosmic-intelligence-swarm-retrospective.md, findings F-01, F-03, F-04, F-05, F-06, F-07

## Notes

- Risk: `medium`. The change touches the shared orchestrator and the audit ledger. The router tier rises. The thorough review does not start.
- Assumption: The CI file is `.github/workflows/ci.yml`. Story 11.2 and story 11.6 also edit it. Merge conflicts there are likely when epics 11 and 12 run in parallel lanes. Keep both sides.
- Assumption: The `app/` tests use `bun:test` and the `app/` test harness is broken (retrospective F-06). Verify R1-d and R1-e with a minimal runnable test. Repairing the `app/` harness is out of scope.
- Assumption: The two ledgers (`JsonlLedger` and `ForensicLedger`) merge by adding a hibernation adapter to `ForensicLedger`. Removing `JsonlLedger` is out of scope.
