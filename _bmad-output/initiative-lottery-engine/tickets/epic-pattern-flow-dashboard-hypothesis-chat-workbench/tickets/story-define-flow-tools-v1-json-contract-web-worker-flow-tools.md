---
id: 2
type: story
title: "Define `flow_tools.v1.json` Contract & Web Worker Flow Tools"
parent: epic-pattern-flow-dashboard-hypothesis-chat-workbench
covers: [R2, R3]
okrs: []
invariants: []
context: ["web/src/worker/protocol.ts", "web/src/worker/executor.ts", "web/src/worker/client.ts", "web/src/engine/analyze.ts", "web/src/engine/cooperative.ts", "web/src/contracts/index.ts", "web/tests/parity-runner.test.ts", "web/tests/progress-cancel.test.tsx"]
after: []
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the pattern-flow SPEC, capabilities CAP-2 to CAP-5 (companion `flow-tool-contract-and-runtime.md`, sections 1 and 2). Requirement IDs cite epic R2 and R3. -->

# Define `flow_tools.v1.json` Contract & Web Worker Flow Tools

## Description

The workbench in the browser and the MCP server need one tool contract. This story writes `flow_tools.v1.json` and implements the tools in the Web Worker with job fencing, cooperative cancellation and parity fixtures. The Python host comes in story 15.5.

## Requirements

- **R2-a — One contract:** The repository shall hold one `flow_tools.v1.json` that names each tool with its input schema and output schema.
- **R2-b — Mandatory metadata:** WHEN a tool returns a pair or flow-anomaly result, the result shall carry `fdr_method`, a q-value and a p-value for each finding.
- **R2-c — Odds note:** WHEN a tool returns a result, the result shall carry `invariant_odds_note`, which states that every single ticket keeps the probability `1/C(N,k)`.
- **R2-d — Scope enum:** WHEN a tool returns a result, `optimization_scope` shall be one of `anti-crowd-ev`, `play-style-hygiene` or `covering-wheel`.
- **R2-e — Fencing:** WHEN a tool call carries `(jobId, gameSlug, datasetRevision)`, the Worker shall drop a result whose revision no longer matches.
- **R2-f — Cancellation:** WHEN the host cancels a job, the Worker shall stop within about 40 ms.
- **R2-g — Schema check:** IF a tool call breaks its input schema, THEN the Worker shall return a typed error and run no computation.
- **R3-a — Parity fixtures:** The repository shall hold golden-master fixtures that the Python host reuses in story 15.5.
- **R3-b — Archetypes:** WHEN the parity tests run, they shall cover at least three game archetypes.

## Invariants & Boundaries

- Must not change: the existing Worker RPC protocol and its typed `postMessage` wrapper. Add tools. Do not replace the wrapper.
- Must not allow a tool that returns a single-ticket win probability.
- Must not store a key or personal data in a tool result.
- Must not assume a game. Tools take the game from `DrawRules`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R2-a | the JSON file | valid against a meta-schema; each tool has both schemas | `vitest` |
| R2-b, R2-c, R2-d | a pair-correlation call | all three metadata fields present, enum valid | `vitest` |
| R2-e | result for an old `datasetRevision` | dropped | `vitest` |
| R2-f | cancel during a long job | stops in 40 ms (test limit 100 ms) | `vitest` |
| R2-g | call with a missing field | typed error | Negative test |
| R3-a, R3-b | `br/mega-sena`, `br/lotofacil`, `us/powerball` | outputs equal the fixtures within tolerance | Parity test |

Verify: Run `cd web && npx vitest run tests/parity-runner.test.ts tests/progress-cancel.test.tsx`. All pass. The contract file lists each tool.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/epic-pattern-flow-dashboard-hypothesis-chat-workbench.md, section Requirements
- spec — _bmad-output/initiative-lottery-engine/tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/spec-pattern-flow-dashboard-and-chat/flow-tool-contract-and-runtime.md, section 1

## Notes

- Risk: `medium`. The contract is a public interface that two hosts and external MCP clients depend on. Changing it later is costly. The router tier rises. The thorough review does not start.
- Assumption: The contract file path is `web/src/contracts/flow_tools.v1.json`, next to the existing contracts folder. The builder may pick another path inside `web/` and the Python host reads the same file at build time. Record the path in the plan.
- Assumption: The list of tools (names and count) comes from the SPEC capability list. The SPEC names classes of tools (slices, pairs, flow, anti-crowd, hygiene, wheel) and no final names. The builder proposes the names and the user confirms them at pickup, because they become public.
