# ADR-0007: Introduce `engine/services/` for Backtest Logic

**Status:** Accepted  
**Date:** 2026-08-12  
**Deciders:** Operator D

## Context

`POST /games/{name}/backtest` returned a canned `{"message": "Backtest completed"}` payload regardless of the computed results. Per-draw and per-strategy results only reached a `console.print()` call inside `engine/cli/commands/backtest.py`. The API imported and called that CLI function directly for its side effects. Because the CLI function returned nothing, the API had no structured payload to return. [ADR-0001](./0001-architecture-evaluation.md) flagged this endpoint as a dead stub (R1); the missing return value remained unresolved until this change.

## Decision

We extract backtest computation into `engine/services/backtest.py::run_backtest()`. The function is framework-agnostic (no Rich, no FastAPI, no Pydantic) and returns a `BacktestResult` dataclass. The CLI renders `BacktestResult` to the terminal. The API serializes it to JSON via a `BacktestResponse` Pydantic model. Both entry points call the same service function, and neither depends on the other.

This module is the first component under `engine/services/`. We rejected adding a second helper inside `engine/cli/commands/backtest.py` for the API to import. That alternative would preserve backwards layering, where one delivery adapter depends on another delivery adapter. Introducing `engine/services/` fixes the dependency direction: both CLI and API sit above the service layer.

## Consequences

Future shared CLI and API logic now has a clear home under `engine/services/`. Contributors no longer need to decide ad hoc where shared business logic belongs.
