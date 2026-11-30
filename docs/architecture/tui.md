# Architecture: terminal-cockpit (TUI)

> **Status:** Experimental / Prototype (not wired to `./p4lottery`).
> See [ADR-0008: TUI Framework](../adr/0008-tui-framework.md) for the framework decision.
> Real code: standalone OpenTUI prototype in `tui/src/index.ts`; implemented Rich TUI (`./p4lottery tui`) in `engine/tui/fringe_inspector.py`.

The experimental TypeScript terminal cockpit prototype.

## 🏛️ Technical Stack
- **Framework**: OpenTUI (@opentui/core)
- **3D Engine**: @opentui/three (Zig-accelerated Three.js)
- **Language**: TypeScript

## 📐 Responsibility
- **Real-time Monitoring**: Low-latency terminal dashboards for live analysis.
- **Filter Palette**: High-fidelity UI for fuzzy-searching 121 vectorized filters.
- **Wheel Matrix**: High-density ASCII heatmaps of combinatorial coverage.

---
_Generated: 2026-05-14_
