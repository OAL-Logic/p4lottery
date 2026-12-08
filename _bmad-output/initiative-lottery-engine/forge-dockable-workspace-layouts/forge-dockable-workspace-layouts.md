---
idea: "Retrofit the app with IDE-style movable, resizable, saveable panel layouts (spec + phased plan)"
goal: "Test whether the plan holds up and make it better; produce the 8-section rebuild spec"
status: hardened
spec: spec-dockable-workspace-layouts.md
---

## Locked
- One UI codebase: TypeScript/React (`web/`) serves desktop and web. Python engine stays behind the existing FastAPI. The Qt Cockpit is rebuilt in React, kept alive until parity, then retired.
- PWA is isolated and fully works with no backend (TS Worker engine). Python-engine features are on in the desktop bundle and opt-in in the PWA. One build, capability-driven.
- One layout model, one JSON format, one docking integration. Adopt dockview (MIT) behind a Phase 0 spike (license incl. no Enterprise-tier features, React 19 + SSG/hydration, hook coverage). Spike failure falls back to a minimal in-house split tree.
- Panels have a `kind`: `workspace` (centre: today's 7 web views and the Cockpit modes) or `tool` (dock regions, rails, auto-hide drawers). Docking is opt-in and desktop widths only (>= 1024 px). Default = today's one-view behaviour.
- Panels whose capability is missing stay in the layout as placeholder tabs ("Connect engine"). Never removed.
- Naming: Express/Studio/Lab = "modes". "Perspective" = user-saved named layout.
- Personas: Jimmy (visual, mobile) and Ky (CLI-first, automation-driven display).
- Automation drives the UI only through declarative view specs. No imperative step commands in v1. A spec lands in an inbox and never alters the live layout. Auto-open is opt-in per source. Transport: `POST /ui/views` + SSE on the engine.
- Hard lines: automation never places, pays or dispatches a bet. The Math-Honesty Floor applies.

## Rejected
- QtAds, native `QDockWidget` fallback, and a two-store "shared rules only" design: superseded by the one-UI decision (one layout engine, one storage model).
- Rust or Python-UI rewrite of the front end: no Rust in the repo, no dockview equivalent, a Python UI cannot produce the offline static PWA.
- Sub-view panels on the web, and docking on narrow viewports: not in v1.
- LLM step commands and "teach me" tours: parked. The user has no use for them today (the CLI works well). Revive through the same registry if needed.
- Floating windows: schema slot reserved, not built in v1.

## Weak points
- Web docking value is unproven: no concrete workflow needing two views side by side was named. Ky and Jimmy justify it, but neither has evidence yet.
- Cockpit parity in React is the dominant cost. Only `telemetry` is a registered dock today. The other nine named dock IDs are not built, and Studio/Lab use fixed splitters.
- Two live Qt trees (`cockpit/`, `desktop/`) with different launch doors. Baseline choice and keep/port/drop for Esoteric, Printer, backtest dialog and OpenGL 3D are unanswered.
- dockview features (hook coverage, rails, React 19 peer range) come from its public docs, not verified in the repo.
- PWA opt-in connection to a local engine: browser constraints unverified (mixed content, Local Network Access, Safari, Firefox). Kept out of v1.
- Desktop shell (PyInstaller + pywebview) is a hypothesis, not a decision.
- Ky is not yet documented in `EXPERIENCE.md`.
