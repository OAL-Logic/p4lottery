---
tracker_id: ""
type: epic
title: "Engine Services Interface: one framework-free module for the CLI, the API and later clients"
parent: initiative-lottery-engine
covers: ["R54"]
sources:
  - _bmad-output/initiative-lottery-engine/architecture-review-2026-12-07/architecture-review-2026-12-07.html
companions: []
after: []
refined: true
risk: high
---

# Engine Services Interface: one framework-free module for the CLI, the API and later clients

## Description

Today `engine/api/main.py` imports command bodies from `engine/cli/commands/` (`calibrate`, `tune`, `expert_suggest`), so the CLI is the implementation and every other client reaches the engine through it or around it. Only `engine/services/backtest.py` has been extracted (ADR-0007). This epic moves the computation of nine functions into `engine/services/`, so the CLI and FastAPI become two thin adapters over one interface.

## Outcome

Contributors and clients get the same results from one services module, and the CLI keeps only argument parsing and rendering.

## Invariants

- **INV-1 — Framework-free:** The services module shall import no Typer, Rich or FastAPI package.
- **INV-2 — Game-agnostic:** The services module shall read pool size, pick count and ticket cost from `DrawRules`, never from constants.
- **INV-3 — Behavior kept:** IF a refactor changes any CLI or API output for the same inputs and seed, THEN the change shall be a recorded `Decision:`.

## Requirements

- **R1 (parent R54) — One module:** The engine shall provide one framework-free services module for suggest, analyze, backtest, odds, wheel, prune, calibrate, tune and expert-suggest.
- **R2 (parent R54) — API uses services:** The FastAPI app shall call the services module for every function the module covers.
- **R3 (parent R54) — API decoupled:** The FastAPI app shall import nothing from `engine/cli`.
- **R4 (parent R54) — CLI renders:** The CLI commands shall render the results returned by the services module.
- **R5 (parent R54) — CLI thin:** The CLI commands shall hold no computation beyond argument parsing and rendering.
- **R6 (parent R54) — Equivalence:** IF a service result differs from the recorded pre-change result for the same game, seed and inputs, THEN the equivalence test shall fail.
- **R7 (parent R54) — Archetypes:** The equivalence tests shall run on Mega-Sena 6/60, Lotofácil 15/25 and Powerball 5/69+1/26 fixtures.
- **R8 (parent R54) — Typed errors:** WHEN a service receives an unknown game or strategy, it shall raise a typed error.
- **R9 (parent R54) — Error mapping:** The CLI and the API shall each map a typed service error to their own response.
- **R10 (parent R54) — Dataclass results:** Each service shall return a dataclass result.
- **R11 (parent R54) — Silent services:** Each service shall write nothing to the terminal.

## Done when

- A search of `engine/api` finds no import from `engine.cli`.
- Each of the nine named commands holds only argument parsing and rendering.
- Equivalence tests pass on the three archetype fixtures.
- The existing CLI and API tests pass unchanged.

## Boundaries

- Non-goal: deduplicating the two Qt `EngineBridge` trees or choosing the Cockpit baseline.
- Non-goal: the `EngineClient` interface for the UI, the TypeScript engine, and the `POST /ui/views` endpoint (separate epics).
- Non-goal: moving every command in `engine/cli/commands/`; only the nine named functions.
- Touch point: `engine/services/backtest.py` — the first service (ADR-0007); owner: this epic.

## References

- review — _bmad-output/initiative-lottery-engine/architecture-review-2026-12-07/architecture-review-2026-12-07.html, candidate 1
- adr — docs/adr/0007-backtest-services-layer.md
- adr — docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
- parent — _bmad-output/initiative-lottery-engine/initiative-lottery-engine.md

## Notes

- Decision: 2026-12-08 the user placed this epic first in build order, ahead of the Arena epic and the 15 ready stories, and rated it risk high.
- Assumption: The nine named functions are the full scope; other commands move in later epics.
- Assumption: The Qt `EngineBridge` stays unchanged until the Cockpit is retired (forge decision, 2026-12-08).
- Assumption: Equivalence tests compare against outputs recorded before the first extraction.
