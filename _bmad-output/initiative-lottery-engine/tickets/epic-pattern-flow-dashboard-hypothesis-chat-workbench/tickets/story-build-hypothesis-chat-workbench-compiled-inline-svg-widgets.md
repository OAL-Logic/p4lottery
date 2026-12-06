---
id: 4
type: story
title: "Build Hypothesis Chat Workbench & Compiled Inline SVG Widgets"
parent: epic-pattern-flow-dashboard-hypothesis-chat-workbench
covers: [R2]
okrs: []
invariants: []
context: ["web/src/ui/App.tsx", "web/src/ui/GameContext.tsx", "web/src/ui/components.tsx", "web/src/worker/client.ts", "web/src/storage/index.ts", "web/tests/site.test.tsx", "web/tests/storage.test.ts", "DESIGN.md", "EXPERIENCE.md"]
after: [2, 3]
refined: true
hitl: false
risk: high
---

<!-- Refined Story: source is the pattern-flow SPEC, capabilities CAP-3 and CAP-4 (companion `flow-tool-contract-and-runtime.md`, sections 2 and 3). Requirement IDs cite epic R2. -->

# Build Hypothesis Chat Workbench & Compiled Inline SVG Widgets

## Description

Players want to test a hypothesis about number flow by asking questions. This story adds a chat panel on the `/flow` route. A user key held in memory runs full tool calls against the Worker tools. Chrome's built-in model answers read-only questions over a summary. Every answer follows the rule that no ticket has better odds.

## Requirements

- **R2-a — Providers:** The workbench shall accept a session key for OpenRouter, OpenAI, Anthropic with direct CORS and Google Gemini only.
- **R2-b — Memory only:** WHEN the user enters a key, the workbench shall hold it in memory and write it to no browser storage.
- **R2-c — Key gone:** WHEN the page reloads or closes, the workbench shall hold no key.
- **R2-d — No server:** The workbench shall send the key to the chosen provider only and to no `p4lottery` server.
- **R2-e — Tool calls:** WHEN a key is set, the model shall call the Worker tools of `flow_tools.v1.json` in several steps.
- **R2-f — Widgets:** WHEN a tool returns a result, the workbench shall render the matching compiled inline SVG widget.
- **R2-g — Built-in AI:** WHEN only Chrome's built-in model is available, the workbench shall answer plain-text questions over the precomputed summary and run no tool.
- **R2-h — Label:** WHILE the built-in model answers, the panel shall label the mode as read-only summary Q&A.
- **R2-i — Odds guardrail:** IF a prompt asks for better single-ticket odds or an "overdue" number, THEN the workbench shall reframe the answer around `1/C(N,k)`.
- **R2-j — No AI prompt:** WHEN no AI is set, the panel shall show a calm setup prompt.
- **R2-l — No AI page:** WHEN no AI is set, the rest of the page shall stay usable.
- **R2-k — Same widgets:** The widget bundles shall compile once in `web/` so story 15.5 can serve the same files.

## Invariants & Boundaries

- Must not change: the matrix of story 15.3 and the Dashboard of story 15.1.
- Must not persist a key in `localStorage`, `IndexedDB`, a cookie or the service-worker cache.
- Must not log a key. A test fails if the key text appears in any log call.
- Must not recommend tickets. Recommendations and hosted servers are out of scope (epic Boundaries).
- Must not assume a game. Test prompts for `br/mega-sena`, `br/lotofacil` and `us/powerball`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R2-a | provider list | the four providers only | `vitest` |
| R2-b, R2-c | enter a key, read all storage, reload | key in no store; panel asks again | Browser test |
| R2-d | network log during a chat | key goes to the provider host only | Test with a stub fetch |
| R2-e, R2-f | stub provider asks for two tool calls | two results, two widgets | `vitest` |
| R2-g, R2-h | built-in model stub | plain text; no tool call; label shown | `vitest` |
| R2-i | prompt "which number is overdue?" | reframed answer with `1/C(N,k)` | Test with a stub model, 3 games |
| R2-j | no AI | setup prompt; matrix works | Component test |

Verify: Run the web tests. Then open the flow page, enter a test key for a stub provider and ask for a pair analysis. Reload and read `localStorage` and `IndexedDB`. Both hold no key.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/epic-pattern-flow-dashboard-hypothesis-chat-workbench.md, section Done when
- spec — _bmad-output/initiative-lottery-engine/tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/spec-pattern-flow-dashboard-and-chat/flow-tool-contract-and-runtime.md, sections 2 and 3
- design — DESIGN.md; EXPERIENCE.md

## Notes

- Risk: `high`. The story handles a paid API key and gives answers about winning odds. A leak or a wrong promise harms the user. Check beyond the criteria: search the built bundle and the browser storage for the test key after a chat.
- Assumption: A Chrome Built-in AI check uses the `LanguageModel` API when it exists. If the API is absent, the mode shows as unavailable.
- Assumption: Prompt text for the stub model and the exact wording of the reframing come from the builder. A copy review by the user at pickup is useful. No hype copy (the site test checks it).
- Decision: The story declares `after` on stories 15.2 (tools) and 15.3 (the route). It cannot run without them.
