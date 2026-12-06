---
title: 'Multi-Language Global Lottery Analytics Web App (p4lottery Web Edition)'
type: 'feature'
created: '2026-12-01'
status: 'done'
baseline_revision: '9c346ca887d573f616b163b4a01ce28d48a1e522'
review_loop_iteration: 0
followup_review_recommended: true
context:
  - '{project-root}/_bmad-output/initiative-lottery-engine/spec-lottery-analytics-web-app/SPEC.md'
  - '{project-root}/_bmad-output/initiative-lottery-engine/spec-lottery-analytics-web-app/stack-and-architecture.md'
  - '{project-root}/_bmad-output/initiative-lottery-engine/spec-lottery-analytics-web-app/game-archetypes-and-features.md'
  - '{project-root}/_bmad-output/initiative-lottery-engine/spec-lottery-analytics-web-app/failure-modes-and-compliance.md'
  - '{project-root}/DESIGN.md'
  - '{project-root}/EXPERIENCE.md'
  - '{project-root}/AGENTS.md'
warnings: [multiple-goals, oversized]
deferred:
  - summary: >-
      ANALYZE and RANK still run as one synchronous block and cannot be cancelled mid-run.
    evidence: |-
      EVER_WON, WHEEL build and WHEEL simulate were made cooperative (src/engine/cooperative.ts). ANALYZE and RANK were left synchronous; not timed on large pools.
    location: >-
      web/src/worker/host.ts
    severity: low (unverified)
  - summary: >-
      Python parity is against an independent scipy/numpy re-implementation, not engine/; Dupla Sena, Dia de Sorte, Mais Milionaria, Mega Millions and EuroMillions have no golden master.
    evidence: |-
      Stated by the implementer and the intent-alignment and edge-case reviewers; spec AD-3 expects engine/ parity.
    location: >-
      scripts/export_web_data.py
    severity: medium
  - summary: >-
      Wheel tables are verified greedy covers, not MIT covering-design-records blocks; no design carries a recordSize.
    evidence: |-
      Implementer cloned the MIT repo and found no block data in it. Spec AD-4 names the MIT source.
    location: >-
      web/scripts/build-covering-designs.mjs
    severity: medium
  - summary: >-
      Data sync/ingest hardening: ingested data-branch snapshots are not validated, stale data-branch copies can overwrite fresher bundled ones, sync-draws has no timeout or error handling, push uses a token URL without a concurrency group, actions are tag-pinned.
    evidence: |-
      Blind and edge reviewers; read from workflow and script text, not executed.
    location: >-
      .github/workflows/web-pages.yml, .github/workflows/web-data-sync.yml, web/scripts/sync-draws.mjs
    severity: medium (unverified)
  - summary: >-
      No browser-level tests for GameProvider load flow, real Worker, service worker/offline, hydration, Dexie on real IndexedDB; contrast ratios are checked on tokens only; CAP-6 tax and paper-trade logic lacks tests.
    evidence: |-
      Verification-gap and intent-alignment reviewers; the implementer reported manual Chromium checks only.
    location: >-
      web/tests/
    severity: medium
  - summary: >-
      Repo governance docs missing: no ADR, README/CHANGELOG entry, Vale vocabulary update or docs/agents page for web/; web/ is not scanned by check_no_pii.py.
    evidence: |-
      Blind reviewer; implementer confirmed none were added.
    location: >-
      docs/, scripts/check_no_pii.py
    severity: medium
  - summary: >-
      Smaller edge cases (about 70 listed): importer CSV parsing and date validation, PII scanner gaps and false positives, URL-pack error reasons, generator duplicates and seed normalization, Monte Carlo categorical keys, Odds view tier cap and input clamps, Wheels stale keys, UI unhandled rejections, rolling-window selector unused, Dia de Sorte revision hash ignoring attrs, locale ar fallback.
    evidence: |-
      Edge-case reviewer list; not individually verified. Settle by reproducing each trigger_condition.
    location: >-
      web/src/engine/, web/src/storage/, web/src/ui/views/
    severity: medium (unverified)
  - summary: >-
      Four games ship without draw history (Lotomania synthetic fixture, Dupla Sena, Dia de Sorte, Mais Milionaria); bundled feeds are stale and Caixa feed is probe-only.
    evidence: |-
      Implementer report; spec CAP-1 expects freshness for the launch adapters.
    location: >-
      web/public/data/draws/
    severity: medium
---

<intent-contract>

## Intent

**Problem:** `p4lottery` has no browser or PWA surface. Existing web lottery tools are single-country, capped at pool size 60, and make odds-improvement claims.

**Approach:** Build a zero-backend static React/TypeScript site under `web/`. Compute runs in pure TS Web Workers on `DrawRulesV1` contracts. Vite 8 pre-renders 56 routes for GitHub Pages. The canonical contract is `SPEC.md` and its three companions (see `context:`); this spec adds the Code Map and task order.

## Boundaries & Constraints

**Always:** Follow every constraint in `SPEC.md` (AD-1 to AD-11) and the companions. Keep all logic game-agnostic on `DrawRulesV1` (0-based pool offset, N > 64). Validate each module on Mega-Sena 6/60, Lotofácil 15/25, Powerball 5/69+1/26, plus Lotomania 00-99. Show the inline equal-probability notice in every generator, filter and wheel view. Use generic mock PII only. Keep `./p4lottery` the only CLI.

**Never:** No backend, accounts, telemetry, ads, affiliate or operator links, or external font CDNs. No prediction or odds-improvement claims. No Pyodide, SharedArrayBuffer or Playwright dispatch in the default bundle. No `HashRouter` or `404.html` SPA hacks. No unverified random wheel closures. Do not edit Python `engine/` behavior; only add export scripts.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Archetype load | Mega-Sena, Lotofácil, Powerball, Lotomania snapshots | Analysis runs; zero pool-size or index errors | No error expected |
| Stale contest | Payload `contestId` below stored | Payload rejected, stored data kept | Visible error; CSV import may override |
| Cancel | `CANCEL` during 100k Monte Carlo | Stops within 100 ms of next yield | `CANCELLED` envelope |
| Revision fence | Response with old `datasetRevision` | Discarded | Silent drop |
| Unsupported wheel | `(v,k,t,m)` absent from table | Preset disabled in UI | `RpcError WHEEL_DESIGN_UNAVAILABLE`, recoverable |
| Oversized pack | `#v1=` payload over 4 KB | Prompt to download Vault JSON | No hash written |
| PII in import | Vault JSON with `email` field | Field stripped or file rejected | Schema error shown |

</intent-contract>

## Code Map

- `engine/adapters/registry.py` -- `GameDefinition`/`LotteryRegistry`; source for exporting `DrawRulesV1` for the 10 adapters (`engine/adapters/{br,us,eu}/`).
- `engine/odds/`, `engine/wheels/` -- Python reference for odds and wheel golden masters.
- `engine/modules/{frequency,skips,sum_range,patterns,correlation,deviation,weekday}.py` -- Python reference for `ANALYZE` parity.
- `scripts/check_no_pii.py` -- required CI gate; `.github/workflows/ci.yml`, `docs-style.yml` -- existing CI to extend.
- `DESIGN.md`, `EXPERIENCE.md` -- authoritative tokens, voice and states.
- `web/` -- does not exist; greenfield. Node 26 and npm 11 are available locally.

## Tasks & Acceptance

**Execution:**
- `web/package.json`, `vite.config.ts`, `tsconfig.json` -- scaffold Vite 8, React 19, strict TS, Vitest -- stack per companion
- `web/src/contracts/` -- `DrawRulesV1`, `UrlPackPayloadV1`, `VaultExportV1`, `RpcError`, `toUrlSlug`/`fromUrlSlug` -- single typed contract
- `scripts/export_web_data.py` -- export `DrawRulesV1` JSON, draw snapshots and golden fixtures from `engine/` -- parity source
- `web/src/engine/` -- bitsets, BigInt/log-gamma odds, chi-square, delay, cycles, scorer, ever-won, backtest, Monte Carlo (SplitMix64), wheels -- pure TS compute
- `web/src/worker/` -- typed RPC, fencing, 40 ms yields, cancel, lazy main-thread fallback -- AD-2
- `web/src/storage/` -- Dexie 4 six stores, Map fallback, persist, theme mirror, Vault, URL pack, CSV/JSON import, PII allowlist -- AD-7
- `web/scripts/build-covering-designs.*` -- compile `covering-design-records` to 0-based `CoveringDesignV1` -- AD-4
- `web/src/ui/`, `web/src/i18n/` -- Observatory components, charts, five locales, RTL, print slips, disclaimers -- CAP-6/7/9
- `web/src/ssg/` -- Vite SSR prerender of 56 routes with `BASE_URL`, `?view=` routing -- AD-5
- `.github/workflows/web-pages.yml`, `web-data-sync.yml` -- Pages deploy, feed probe, `workflow_dispatch` sync -- AD-6
- `web/tests/` -- unit, 4-archetype, parity, PII, route and accessibility tests -- verification bar

**Acceptance Criteria:**
- Given the four archetype fixtures, when `ANALYZE`, `RANK`, `EVER_WON` and odds run in TS, then results match Python within 1e-9.
- Given a wheel table, when simulated draws run, then the stated t-if-m guarantee holds in every trial.
- Given a 100k Monte Carlo job, when cancelled or completed, then memory stays bounded and `CANCEL` is honored.
- Given the production build, when routes are listed, then 56 `index.html` files exist and each returns HTTP 200 under `/` and `/<repo>/`.
- Given Vault or URL-pack input with PII fields, when imported, then fields are stripped or rejected; `scripts/check_no_pii.py` passes.
- Given Light and Dark themes, when audited, then contrast meets WCAG 2.2 AA and numbers use tabular monospace.

## Verification

**Commands:**
- `cd web && npm ci && npm run typecheck && npm test` -- expected: all pass
- `cd web && npm run build` -- expected: 56 prerendered routes, output under 50 MB
- `python3 scripts/check_no_pii.py` -- expected: zero violations

**Manual checks (if no CLI):**
- Open a built route offline after first load; confirm cached games and tools work.

## Review Triage Log

### 2026-12-01 — Review pass
- verdicts: ~140 findings from 4 layers (Blind 10+, Edge ~100, Verification-gap 5 + 4 extras, Intent-alignment descriptive) — only the items below were individually verified; the remainder were NOT verified one by one (see Auto Run Result, residual risks)
- findings:
  - `[high]` `patch` verify-dist flags canonical/hreflang links as external when SITE_ORIGIN is set, so the Pages build would fail — reproduced with `SITE_ORIGIN=https://example.github.io npm run build`; fixed by matching whole `<link>` tags; build now passes
  - `[medium]` `patch` web-pages.yml deploys after a failed/cancelled Data Sync run — read workflow_run trigger, no conclusion check; added `if` guard on the build job
  - `[medium]` `patch` acceptSnapshot lets a bundled feed with equal last contest id replace a user import on reload — read storage/index.ts guard (`<` only); added equal-id rejection when stored source is `import`; no new regression test written
  - `[medium]` `defer` synchronous jobs not cancellable, era pool-size inconsistency, parity source, wheel data source, sync hardening, test gaps, missing docs, ~70 smaller edge cases, missing draw histories — recorded in `deferred`; most unverified
  - `[low]` `patch` .honesty callout used a 3px side-tab border (design hook) — replaced with 1px full border; `.xray` rail kept per DESIGN.md:351 and ignored in `.impeccable/config.json`

## Auto Run Result

Status: done (with substantial deferred work)

Summary: Built the `web/` static React/TS app (engine, worker RPC, storage, 7 views, 5 locales, 56 prerendered routes, PWA, workflows, Python exporter).
Files changed: `web/**` (greenfield), `scripts/export_web_data.py`, `.github/workflows/{web-pages,web-data-sync,ci}.yml`, `.gitignore`, `.impeccable/config.json`.
Review: 3 verified patches applied plus 1 design fix; remaining findings deferred (see frontmatter), none rejected as false.
Follow-up review recommended: true — a large share of edge-case findings (era sizing, uncancellable sync jobs, importer validation) were never individually verified.
Verification: `npm run typecheck`, `npm test` (177 pass), `npm run build` with and without `SITE_ORIGIN` (56 routes), `check_no_pii.py` passed before the final patches.
Residual risks: wheel data and Python parity deviate from the spec as listed in `deferred`; the app was only checked in headless Chromium; the Pages and sync workflows were never run.

### 2026-12-01 — Follow-up: era findings
- `[high]` `patch` importer rejected historic numbers above the current pool max (Powerball bonus 27-42) — reproduced by reading `inRange`; now uses `maxAcrossEras`; test added
- `[high]` `patch` `analyze` with eraScope 'all' dropped values beyond the active era pool (Mega Millions 71-75) and biased chi-square — fixed with era-aware sizing and per-number expected counts; test added
- `[medium]` `patch` `backtest` sized frequency arrays by the current max — sizing fixed, but the NaN failure the reviewer described did NOT reproduce in my test (it passes without the fix), so that claim is unconfirmed
- not changed: Wheels/EverWon grid size — shipped rules already use the latest era max

### 2026-12-01 — Follow-up: cancel for synchronous jobs
- `[medium]` `patch` EVER_WON, WHEEL build (budget reduction) and WHEEL simulate ignored CANCEL — converted to step generators driven with 40 ms macrotask yields; tests added, simulate test confirmed failing against the old synchronous path
- not changed: ANALYZE and RANK (still synchronous)
