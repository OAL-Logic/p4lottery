---
tracker_id: ""
type: epic
title: "Engine Services Single Implementation: one copy of analyze, odds, prune, wheel and suggest"
parent: initiative-lottery-engine
covers: ["R56"]
sources:
  - _bmad-output/initiative-lottery-engine/architecture-review-2026-12-07/architecture-review-2026-12-07.html
  - docs/agents/pii-policy.md
companions: []
after: []
refined: true
risk: high
---

# Engine Services Single Implementation: one copy of analyze, odds, prune, wheel and suggest

## Description

Analyze, odds, prune, wheel and suggest each exist twice: once in a CLI command and once inline in a handler of `engine/api/main.py`. The odds math is repeated line for line, and the CLI `analyze` supports five modules where the API supports one. This epic gives each function one service in `engine/services/` that the CLI and the API both call. It uses the game lookup that `epic-engine-services-interface` builds in its story 1.

## Outcome

Players and clients get the same results for analyze, odds, prune, wheel and suggest from the CLI and the API, and a defect gets fixed once.

## Invariants

- **INV-1 — Framework-free:** The services module shall import no Typer, Rich or FastAPI package.
- **INV-2 — Game-agnostic:** The services module shall read pool size, pick count and ticket cost from `DrawRules`, never from constants.
- **INV-3 — Behavior kept:** IF a refactor changes any CLI or API output for the same inputs and seed, THEN the change shall be a recorded `Decision:`.

## Requirements

- **R1 (parent R56) — Services:** The engine shall provide framework-free services for analyze, odds, prune, wheel and suggest in the services module.
- **R2 (parent R56) — API uses services:** The FastAPI app shall call the services module for analyze, odds, prune, wheel and suggest.
- **R3 (parent R56) — CLI renders:** The analyze, odds, prune, wheel and suggest commands shall render the results returned by the services module.
- **R4 (parent R56) — CLI thin:** The five commands shall hold no computation beyond argument parsing and rendering.
- **R5 (parent R56) — Equivalence:** IF a service result differs from the recorded pre-change result for the same game, seed and inputs, THEN the equivalence test shall fail.
- **R6 (parent R56) — Archetypes:** The equivalence tests shall run on Mega-Sena 6/60, Lotofácil 15/25 and Powerball 5/69+1/26 fixtures.
- **R7 (parent R56) — Typed errors:** WHEN a service receives an unknown game, strategy or wheel type, it shall raise a typed error.
- **R8 (parent R56) — Error mapping:** The CLI and the API shall each map a typed service error to their own response.
- **R9 (parent R56) — Dataclass results:** Each service shall return a dataclass result.
- **R10 (parent R56) — Silent services:** Each service shall write nothing to the terminal.
- **R11 (parent R56) — No PII in output:** WHEN the suggestion service receives a full name or birth date, it shall write neither to a log or an export.

## Done when

- The CLI and the API return the same results for the five functions on the three archetype fixtures.
- The five API handlers hold no computation; they call a service and map its errors.
- Each of the five commands holds only argument parsing and rendering.
- The existing CLI and API tests pass unchanged.
- `python3 scripts/check_no_pii.py` passes.

## Boundaries

- Non-goal: changing any API response schema, CLI flag or CLI output.
- Non-goal: game lookup, calibrate, tune and expert-suggest (`epic-engine-services-interface`).
- Non-goal: other commands in `engine/cli/commands/`.
- Touch point: game lookup and typed errors from story 1 — consumed here; owner: epic-engine-services-interface.

## References

- review — _bmad-output/initiative-lottery-engine/architecture-review-2026-12-07/architecture-review-2026-12-07.html, candidate 1
- adr — docs/adr/0007-backtest-services-layer.md
- adr — docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
- policy — docs/agents/pii-policy.md
- parent — _bmad-output/initiative-lottery-engine/initiative-lottery-engine.md

## Notes

- Decision: 2026-12-08 this epic was split from `epic-engine-services-interface` on the user's yes. That epic closes on one check (FastAPI imports nothing from the CLI) that UI and automation epics wait on. `suggest` (1,183 CLI lines) would have held it open.
- Decision: 2026-12-08 the user placed this epic right after epic 16 and ahead of the Arena epic.
- Decision: 2026-12-08 the stories wait only on story 16.1 (game lookup). Table order is the lane for edits to `engine/api/main.py`.
- Decision: 2026-12-08 plan checkpoint on story 3 (suggest): the largest command, and it takes a name and a birth date.
- Assumption: The CLI-only budget and test modes of `wheel` stay where they are until story 2 is detailed; the story names what moves.
- Assumption: Equivalence tests compare against outputs recorded before the first extraction.
- Assumption: The epic 2 retrospective action item to redact PII in `BaseStrategy.suggest` metadata is a separate remediation; its status is not verified here.
