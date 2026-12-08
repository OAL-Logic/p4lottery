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

Today `engine/api/main.py` imports the command bodies of `calibrate`, `tune` and `expert_suggest` from `engine/cli/commands/`, and the game lookup `get_adapter` from `engine/cli/utils.py`. That lookup imports Typer and Rich, prints, and raises `typer.Exit`. The one extracted service, `engine/services/backtest.py` (ADR-0007), imports the same lookup. This epic moves the lookup and the three commands into `engine/services/`, so FastAPI imports nothing from the CLI. Epic 18 covers the five functions that exist twice.

## Outcome

Clients reach game lookup, calibrate, tune and expert-suggest through the services module, and FastAPI no longer depends on the CLI.

## Invariants

- **INV-1 — Framework-free:** The services module shall import no Typer, Rich or FastAPI package.
- **INV-2 — Game-agnostic:** The services module shall read pool size, pick count and ticket cost from `DrawRules`, never from constants.
- **INV-3 — Behavior kept:** IF a refactor changes any CLI or API output for the same inputs and seed, THEN the change shall be a recorded `Decision:`.

## Requirements

- **R1 (parent R54) — One module:** The engine shall provide framework-free services for game lookup, calibrate, tune and expert-suggest in the services module.
- **R2 (parent R54) — API uses services:** The FastAPI app shall call the services module for game lookup, calibrate, tune and expert-suggest.
- **R3 (parent R54) — API decoupled:** The FastAPI app shall import nothing from `engine/cli`.
- **R4 (parent R54) — CLI renders:** The calibrate, tune and expert-suggest commands shall render the results returned by the services module.
- **R5 (parent R54) — CLI thin:** The three commands shall hold no computation beyond argument parsing and rendering.
- **R6 (parent R54) — Equivalence:** IF a service result differs from the recorded pre-change result for the same game, seed and inputs, THEN the equivalence test shall fail.
- **R7 (parent R54) — Archetypes:** The equivalence tests shall run on Mega-Sena 6/60, Lotofácil 15/25 and Powerball 5/69+1/26 fixtures.
- **R8 (parent R54) — Typed errors:** WHEN a service receives an unknown game, or a strategy list with no available strategy, it shall raise a typed error.
- **R9 (parent R54) — Error mapping:** The CLI and the API shall each map a typed service error to their own response.
- **R10 (parent R54) — Dataclass results:** Each service shall return a dataclass result.
- **R11 (parent R54) — Silent services:** Each service shall write nothing to the terminal.

## Done when

- A search of `engine/api` finds no import from `engine.cli`.
- No file under `engine/services` imports `engine.cli`, `typer`, `rich` or `fastapi`.
- Each of the calibrate, tune and expert-suggest commands holds only argument parsing and rendering.
- Equivalence tests pass on the three archetype fixtures.
- The existing CLI and API tests pass unchanged.

## Boundaries

- Non-goal: deduplicating the two Qt `EngineBridge` trees or choosing the Cockpit baseline.
- Non-goal: the `EngineClient` interface for the UI, the TypeScript engine, and the `POST /ui/views` endpoint (separate epics).
- Non-goal: analyze, odds, prune, wheel and suggest (`epic-engine-services-single-implementation`).
- Non-goal: other commands in `engine/cli/commands/`.
- Touch point: `engine/services/backtest.py` — the first service (ADR-0007), changed here only to drop its CLI import; owner: this epic.

## References

- review — _bmad-output/initiative-lottery-engine/architecture-review-2026-12-07/architecture-review-2026-12-07.html, candidate 1
- adr — docs/adr/0007-backtest-services-layer.md
- adr — docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
- parent — _bmad-output/initiative-lottery-engine/initiative-lottery-engine.md

## Notes

- Decision: 2026-12-08 the user placed this epic first in build order, ahead of epic 18, the Arena epic and the 15 ready stories, and rated it risk high.
- Decision: 2026-12-08 the user accepted a split. The stories for analyze, odds, prune, wheel and suggest moved to epic 18, which sits right after this epic. This epic closes on one check that the UI and automation epics wait on, and `suggest` (1,183 CLI lines) would have held it open.
- Decision: 2026-12-08 stories 2 and 3 wait only on story 1, because calibrate, tune and expert-suggest share no code. Table order is the lane for edits to `engine/api/main.py`.
- Decision: 2026-12-08 plan checkpoint on story 1, which sets the pattern for the rest.
- Source conflict: 2026-12-08 R8 says WHEN a service receives an unknown game or strategy, it shall raise a typed error. The `calibrate` command skips an unavailable strategy with a notice and fails only when none is left. Options: (a) keep the skip, which keeps behavior under INV-3, and amend R8 to name an unknown game or no available strategy; (b) raise on any unknown strategy, which changes behavior. Settled by the first Decision below. The `tune` and `expert-suggest` commands are not checked yet.
- Decision: 2026-12-08 the user chose option (a): the `calibrate` skip of an unavailable strategy stays, and R8 was amended to name an unknown game or a strategy list with no available strategy.
- Decision: 2026-12-08 the missing `json` import in `calibrate.py` stays out of story 16.1. The bug ticket `bug-calibration-results-are-never-saved` owns it and waits on story 16.1.
- Decision: 2026-12-08 the user confirmed that a backtest on an unknown game answers HTTP 404 instead of HTTP 500. This is a recorded behavior change under INV-3.
- Parked: `engine/modules/fringe_swarm.py`, `global_fringe_benchmark.py` and `dispatch/caixa.py` import `get_adapter` from the CLI, and `esoteric_pipeline.py` and `regime.py` import other CLI helpers. Repoint them after story 1 in a later chore.
- Assumption: Game lookup, calibrate, tune and expert-suggest are the full scope of this epic.
- Assumption: The Qt `EngineBridge` stays unchanged until the Cockpit is retired (forge decision, 2026-12-08).
- Assumption: Equivalence tests compare against outputs recorded before the first extraction.
- Assumption: Calibrate and tune give equal results for equal history; not verified. Expert-suggest uses an unseeded `random.shuffle`, so story 3 adds an optional seed.
