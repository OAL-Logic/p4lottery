---
tracker_id: ""
type: epic
title: "Pattern Flow Dashboard, Hypothesis Chat Workbench & Local MCP Server"
parent: initiative-lottery-engine
covers: ["R51", "R52", "R53"]
sources:
  - _bmad-output/initiative-lottery-engine/tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/spec-pattern-flow-dashboard-and-chat/SPEC.md
companions:
  - _bmad-output/initiative-lottery-engine/tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/spec-pattern-flow-dashboard-and-chat/.memlog.md
  - _bmad-output/initiative-lottery-engine/tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/spec-pattern-flow-dashboard-and-chat/flow-tool-contract-and-runtime.md
after: []
refined: true
risk: low
---

# Pattern Flow Dashboard, Hypothesis Chat Workbench & Local MCP Server

## Description

Extend the existing Web PWA Dashboard with locked structural slices and FDR-corrected conditional pairs, launch the dedicated `/<locale>/<game>/flow` Longitudinal Cycle & Flow Matrix + Hypothesis Chat Workbench (session-memory BYOK tool-calling + Chrome Built-in AI read-only Q&A), and ship Phase 2 local `./p4lottery mcp` with shared `flow_tools.v1.json` parity and compiled interactive SVG MCP UI App resources.

## Outcome

Players study structural slices, conditional pairs and cycle flow for any game, and test hypotheses in a chat. An MCP client gets the same tools and guardrails.

## Requirements

- R1 (parent R51): The web app shall show structural number-class slices and conditional pair probabilities with FDR-corrected q-values on the game dashboard.
- R2 (parent R52): The web app shall show a longitudinal cycle-and-flow view for each game, with a chat workbench for testing hypotheses.
- R3 (parent R53): Where an MCP client connects to `./p4lottery mcp`, the system shall expose the same flow tools and the same guardrails as the web app.

## Done when

- Every story of this epic is done.
- Python and Worker outputs match on the golden-master fixtures.
- A prompt for higher single-ticket odds is refused or reframed.
- No API key is stored after a chat session.
- Each capability passes on `br/mega-sena`, `br/lotofacil` and `us/powerball`.

## Boundaries

- Ticket recommendations and hosted servers are out of scope.

## References

- spec - _bmad-output/initiative-lottery-engine/tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/spec-pattern-flow-dashboard-and-chat/SPEC.md (contract and stories.yaml; migrated as written)
- parent - _bmad-output/initiative-lottery-engine/initiative-lottery-engine.md

## Notes

- Decision: Migrated from v6 `epics.md` Epic 15 on 2026-12-06.
- Source: `_bmad-output/initiative-lottery-engine/tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/spec-pattern-flow-dashboard-and-chat/SPEC.md` (`CAP-1`–`CAP-5`), `flow-tool-contract-and-runtime.md`, and `stories.yaml`.
- Decision: 2026-12-06 Refined with the user (Sofia). Parent lines and existing specs settle the scope, so no epic PRD is needed.
