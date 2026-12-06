---
tracker_id: ""
type: epic
title: "Global Lottery Observatory Shell, Multi-Language SSG & Resilient Draw Archive"
parent: initiative-lottery-engine
covers: ["R25", "R26", "R38"]
sources: []
companions: []
after: []
status: done
refined: false
risk: low
---

# Global Lottery Observatory Shell, Multi-Language SSG & Resilient Draw Archive

## Description

Global Lottery Observatory Shell, Multi-Language SSG & Resilient Draw Archive

## Outcome

Global Lottery Observatory Shell, Multi-Language SSG & Resilient Draw Archive

## Requirements

- R1 (parent R25): Universal 6-Archetype Game Selection & `DrawRulesV1`: Select any of `p4lottery`'s 10 launch adapters across all 6 global archetypes (sparse single-pool, high-density single-pool, zero-indexed `00–99`, multi-pool/bonus ball, multi-draw, categorical attributes) using `<cc>/<game>` canonical internal keys (mapped to `<cc>-<game>` URLs/filenames via `toUrlSlug()`/`fromUrlSlug()`), canonical `contestId` records (`draws: DrawOutcome[]`, ordered `pools: number[][]` + optional `attributes`), and 0-based `BigInt`/multi-word `Uint32Array` bitmasks (`value - pool.minNumber`, $N > 64$).
- R2 (parent R26): Resilient Draw Ingestion & First-Class CSV/JSON Import: Load pre-synced static draw snapshots (CI-ingested from the single-commit force-pushed orphan `data` branch into `web/public/data/`, never browser-fetched from GitHub Releases) with visible `Last Synced: Draw #N (YYYY-MM-DD)` freshness badges, cadence-derived stale-feed alerts, `workflow_dispatch` manual sync triggers, monotonic `contestId` guard rejecting stale regressions, and client-side manual CSV/JSON draw import.
- R3 (parent R38): 5-Locale SSG Routes, `?view=` Query Routing, `Intl` & RTL Plumbing: Serve 56 pre-rendered Vite 8 SSR + `react-dom/server` routes (`/`, 5 `/<locale>/` hubs, 50 `/<locale>/<game>/` routes) across 5 launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`) with `import.meta.env.BASE_URL` resolution, `?view=<tool>` query routing (`dashboard`, `xray`, `wheels`, `ever-won`, `odds`, `vault`, `settings`) reserving `window.location.hash` exclusively for `#v1=` `UrlPackPayloadV1`, deterministic `dashboard` hydration, `Intl.NumberFormat`/`Intl.DateTimeFormat`, localized prize tiers/disclaimers, and `<html dir="rtl|ltr">` logical-layout plumbing.

## Done when

- Every story of this epic is done.
- The goal above holds on the code (drafted by the migration; unconfirmed).

## Boundaries

- Stories of sibling epics are out of scope.

## References

- parent - _bmad-output/initiative-lottery-engine/initiative-lottery-engine.md

## Notes

- Decision: Migrated from v6 `epics.md` Epic 6 on 2026-12-06.
- Retrospective: epic-global-lottery-observatory-shell-multi-language-retrospective.md
