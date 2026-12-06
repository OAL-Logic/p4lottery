---
id: 5
type: story
title: "Implement Local `./p4lottery mcp` Server & MCP UI App Host"
parent: epic-pattern-flow-dashboard-hypothesis-chat-workbench
covers: [R3]
okrs: []
invariants: []
context: ["engine/cli/main.py", "pyproject.toml", "web/src/contracts/index.ts", "web/tests/fixtures/parity-fixture.v1.json", "AGENTS.md"]
after: [2, 4]
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the pattern-flow SPEC, capabilities CAP-4 and CAP-5 (Phase 2, companion `flow-tool-contract-and-runtime.md`, section 5). Requirement IDs cite epic R3. -->

# Implement Local `./p4lottery mcp` Server & MCP UI App Host

## Description

External chat clients that speak MCP should get the same flow tools and the same guardrails as the web app. This story adds the subcommand `./p4lottery mcp`. It runs the tools of `flow_tools.v1.json` in Python and serves the compiled widgets as static MCP UI App resources.

## Requirements

- **R3-a — Subcommand:** WHEN a user runs `./p4lottery mcp`, the command shall start a local MCP server.
- **R3-b — Every tool:** WHEN a client lists tools, the server shall list each tool of `flow_tools.v1.json` with its schemas.
- **R3-c — Parity:** WHEN the golden-master fixtures run, the Python output shall equal the Web Worker output within the fixture tolerance.
- **R3-d — Guardrails:** WHEN a tool returns a result, the result shall carry the q-value, the odds note and the optimization scope of the contract.
- **R3-e — Widgets:** WHEN a client requests a widget resource, the server shall return the precompiled static HTML from `web/`.
- **R3-f — No PII:** WHEN a tool takes input or returns output, the server shall hold and return no personal data.
- **R3-g — Local only:** The server shall listen on the local machine only.
- **R3-h — Schema check:** IF a call breaks the input schema, THEN the server shall return a typed error.
- **R3-i — One CLI:** The command shall live in `engine/cli` and add no second entrypoint.

## Invariants & Boundaries

- Must not change: the contract file written by story 15.2.
- Must not host the server in the static PWA or on a remote host (epic Boundaries).
- Must not recommend tickets or claim a higher chance to win.
- Must not assume a game. Parity tests cover `br/mega-sena`, `br/lotofacil` and `us/powerball`.
- Must follow the Single Canonical CLI Policy of `AGENTS.md`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R3-a, R3-b | start the server; list tools | tools equal the contract | MCP client test |
| R3-c | fixtures on 3 archetypes | Python equals TypeScript | Parity CI |
| R3-d | a pair tool call | q-value, odds note, scope present | Automated test |
| R3-e | request the widget resource | static HTML from the `web/` build | Automated test |
| R3-g | read the bind address | loopback only | Automated test |
| R3-h | call with a missing field | typed error | Negative test |

Verify: Start `./p4lottery mcp` and connect an MCP-capable client. List the tools, run one pair tool on `br/lotofacil` and open one widget.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/epic-pattern-flow-dashboard-hypothesis-chat-workbench.md, section Requirements
- spec — _bmad-output/initiative-lottery-engine/tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/spec-pattern-flow-dashboard-and-chat/flow-tool-contract-and-runtime.md, section 5
- policy — AGENTS.md, section Single Canonical CLI Policy

## Notes

- Risk: `medium`. The server is a new public interface. It runs locally, so the exposure is small. The router tier rises. The thorough review does not start.
- Assumption: `pyproject.toml` already lists `mcp` and `fastmcp`. The builder picks one and records the choice in the plan.
- Assumption: The widgets exist after story 15.4. The server reads the compiled bundles from the `web/` build output. The path comes from the build. If `web/` is not built, the server returns a clear error for the widget resource.
- Decision: The story declares `after` on stories 15.2 (contract) and 15.4 (compiled widgets).
