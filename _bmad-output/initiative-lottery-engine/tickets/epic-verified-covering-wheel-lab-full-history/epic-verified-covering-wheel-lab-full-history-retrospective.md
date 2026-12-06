---
epic: epic-verified-covering-wheel-lab-full-history
date: 2026-12-06
verdict: accepted-with-open-items
criteria: declared
headless: true
---

# Retrospective — Epic 8: Verified Covering Wheel Lab, Full-History Checker & Monte Carlo Simulator

## Epic summary

- **Epic:** `epic-verified-covering-wheel-lab-full-history` ([epic-verified-covering-wheel-lab-full-history.md](epic-verified-covering-wheel-lab-full-history.md))
- **Tickets:** 4 total, 4 `done`, 0 `built`, 0 unfinished (`pending_tickets` is empty).

| Ref | Title | Status / State | Covers | Plan | Diff range |
|-----|-------|----------------|--------|------|------------|
| 8.1 | Verified Covering Design Build-Time Compiler & $C(v,k,t,m)$ Wheel Engine | `done` / `done` | R1 | [story-8.1-plan](tickets/story-verified-covering-design-build-time-compiler-c-v-k-t-m-wheel-plan.md) | `7c2fde176d05..7c2efa724534` (commits `a7909bf`, merge `7c2efa7`) |
| 8.2 | 3-Step Interactive Covering Wheel Lab & Live Conditional-Guarantee Simulator | `done` / `done` | R2 | [story-8.2-plan](tickets/story-3-step-interactive-covering-wheel-lab-live-conditional-guara-plan.md) | `7c2efa724534..a471ac70aa26` (commits `251b6b4`, merge `a471ac7`) |
| 8.3 | 1-Click *"Have My Numbers Ever Won?"* Full-History Checker | `done` / `done` | R3 | [story-8.3-plan](tickets/story-1-click-have-my-numbers-ever-won-full-history-checker-plan.md) | `a471ac70aa26..ad93060bdca2` (commits `772d032`, merge `ad93060`) |
| 8.4 | Historical Strategy Backtester & Jetsam-Safe Monte Carlo EV Simulator | `done` / `done` | R4 | [story-8.4-plan](tickets/story-historical-strategy-backtester-jetsam-safe-monte-carlo-ev-si-plan.md) | `ad93060bdca2..HEAD` (`70e49c2`, inferred; commits `ee248f6`, merge `70e49c2`) |

- **Whole-epic diff range:** `7c2fde176d05dbba60a2e4ac3129a1ca9bd51eeb..70e49c2` (8 commits: 4 implementation commits, 4 merges; `merges_measured = 4 / 4`, `binary_revisions = 0`).
- **`tickets.py trace` summary:** `clean: true`. Declared IDs `R1`, `R2`, `R3`, `R4` are all covered (`uncovered_ids: []`, `dangling_covers: []`, `covers_drift: []`). All 4 plans are linked with `missing_ids: []` and `missing_context: []`. No `OKR` or `INV` declarations in this epic (legacy/clean).
- **Evidence inventory:**
  - **Available:** Epic file, `tickets.toml` entries (`tickets.py status` / `find` / `trace`), all 4 story plans with Review Triage Logs and Auto Run Results, full git history and `git_evidence.py` metrics for all 4 ranges, and live test/parity/typecheck/PII verification.
  - **Missing / narrowed:**
    - No separate story files (`story_file: null` for all 4 tickets; requirements live in `tickets.toml` and the epic file).
    - No run folders (`<type>-*/`) or companions listed in the epic file.
    - No session logs available; process-lesson analysis from session transcripts is skipped.
    - No previous retrospective file exists for `epic-off-main-thread-statistical-diagnostics-bet`.
    - `bmad-review` was not invoked as a separate sub-agent pass; diff-scope review lenses (adversarial, edge-case, verification-gap) were run inline over the epic diff (`7c2fde176d05..HEAD`) and consolidated with the per-story Review Triage Logs.

## Findings

### Aggregate views

1. **Architecture delta — clean layering, Python engine untouched**
   - **Source:** `git diff --stat 7c2fde176d05..HEAD -- engine/` (empty); `web/src/ui/views/wheelLab.ts` (extracted pure helpers from `Wheels.tsx`); `web/src/worker/{protocol,host,client}.ts` (additive `ProgressInfo`).
   - **Observation:** No new cross-cutting dependencies or layering violations were introduced. `engine/` (Python engine) was not modified; `scripts/export_web_data.py` was extended only for web golden fixtures.
   - **Disposition:** Accept as-is (no defect).

2. **Size growth / shared module watch (`scripts/export_web_data.py` and `web/src/ui/components.tsx`)**
   - **Source:** `git_evidence.py` whole-epic `files` + `wc -l`:
     - `scripts/export_web_data.py`: 901 lines (+87 / -8, +79 net in `772d032`).
     - `web/src/ui/components.tsx`: 834 lines (+50 / -5, +45 net in `ee248f6`).
     - `web/src/ui/views/Dashboard.tsx`: 495 lines (+94 / -17, +77 net in `ee248f6`).
     - `web/src/ui/views/Wheels.tsx`: 360 lines (+79 / -60, +19 net in `251b6b4`, with 53 lines extracted to `wheelLab.ts`).
     - `web/src/ui/views/EverWon.tsx`: 206 lines (+140 / -51, +89 net in `772d032`).
   - **Observation:** Neither `export_web_data.py` nor `components.tsx` became a god-class in this epic, but both are approaching 900–1,000 lines and accumulate changes across epics.
   - **Disposition:** Defer (monitor; split by concern if future epics add another ~200 lines to either file). **Upstream lesson:** None yet.

3. **Duplication map & pattern divergence — no cross-ticket duplication**
   - **Source:** Diff across `web/src/` in `7c2fde176d05..HEAD`.
   - **Observation:** All three UI views (`Wheels.tsx`, `EverWon.tsx`, `Dashboard.tsx`) follow the same pattern: pure helper extraction + exported sub-components for SSR testing, localized error handling via `t()`, and `HonestyNotice` retention.
   - **Disposition:** Accept as-is (no defect).

4. **Spec-to-implementation reconciliation — plan checkbox drift in 8.3**
   - **Source:** [story-8.3-plan](tickets/story-1-click-have-my-numbers-ever-won-full-history-checker-plan.md#L83) (`- [ ] regenerate with python3 scripts/export_web_data.py ...` left unchecked) vs. Implementation Notes (line 99) and commit `772d032` (regenerated fixtures + `ever-won-archetypes.v1.json`).
   - **Observation:** Cosmetic plan-file checkbox was not ticked after fixture regeneration; shipped fixtures and parity tests match.
   - **Disposition:** Accept as-is. **Upstream lesson:** None.

### Diff-scope review lenses (inline) & carried-forward review items

5. **Verification gap — no DOM interaction tests for UI click/keyboard/effect paths (cross-ticket)**
   - **Source:** [story-8.2-plan](tickets/story-3-step-interactive-covering-wheel-lab-live-conditional-guara-plan.md#L71), [story-8.3-plan](tickets/story-1-click-have-my-numbers-ever-won-full-history-checker-plan.md#L138), [story-8.4-plan](tickets/story-historical-strategy-backtester-jetsam-safe-monte-carlo-ev-si-plan.md#L125); `web/tests/{wheel-lab,ever-won,progress-cancel}.test.tsx`.
   - **Observation:** Because `web/` has no DOM test library (`jsdom` / `happy-dom`), click wiring (`Generate`, `Draw another simulated result`, `runSaved`), the `document` `Escape` keydown listener in `Progress`, and `Simulations` game-change cleanup effects are verified only via SSR rendering (`renderToStaticMarkup`), pure helper unit tests, and worker RPC tests.
   - **Disposition:** Defer (tracked as an open item). **Upstream lesson:** Decide whether to add Playwright E2E smoke tests or a lightweight DOM runner for interactive web views.

6. **Edge case — duplicate `(v,k,t,m)` component ingest in covering compiler (from 8.1)**
   - **Source:** `web/scripts/build-covering-designs.mjs:ingestComponents`; [story-8.1-plan](tickets/story-verified-covering-design-build-time-compiler-c-v-k-t-m-wheel-plan.md#L18-L25).
   - **Observation:** Two component files for the same `(v,k,t,m)` with different `b` would both be emitted into `index.json`. Pre-existing; no real MIT records directory is present to trigger it.
   - **Disposition:** Defer (already logged in `_bmad-output/initiative-lottery-engine/deferred-work.md`). **Upstream lesson:** None.

7. **i18n gaps — pre-existing wheel keys and singular/plural form for `everWon.datesToggle` (from 8.2 & 8.3)**
   - **Source:** `web/src/i18n/locales/{de,es,fr,pt-BR}.json` (`unavailablePreset`, `keyGuarantee`, `recordSize`, `budgetNote`); `web/src/i18n/locales/*.json` (`everWon.datesToggle` renders `"Show 1 draws"` for a single hit).
   - **Disposition:** Defer (already logged in `_bmad-output/initiative-lottery-engine/deferred-work.md`). **Upstream lesson:** Add pluralized i18next keys when introducing count-interpolated UI strings.

8. **Edge case — uncapped `<li>` list in `EverWonResults` `<details>` (from 8.3)**
   - **Source:** `web/src/ui/views/EverWon.tsx`; [story-8.3-plan](tickets/story-1-click-have-my-numbers-ever-won-full-history-checker-plan.md#L26-L32).
   - **Observation:** Frequent tiers (e.g. Mega-Sena `0+0` over ~3,000 draws) mount ~1,500 `<li>` nodes inside `<details>`. Acceptable for now; windowing can be added if profiling shows a bottleneck.
   - **Disposition:** Defer (already logged in `_bmad-output/initiative-lottery-engine/deferred-work.md`). **Upstream lesson:** None.

## Behavior verification

All verification commands were executed end to end against `HEAD` (`70e49c2`):

- `cd web && npx vitest run`: **24 test files passed, 685 tests passed** (including `covering-compiler.test.ts`, `wheel-lab.test.tsx`, `ever-won.test.tsx`, `progress-cancel.test.tsx`, `parity.test.ts`, `rpc.test.ts`, `engine.test.ts`).
- `cd web && npx tsc --noEmit -p tsconfig.json`: **0 errors**.
- `cd web && npm run parity`: **63 pipelines match Python within tolerance (`<= 1e-9`)**, including `ever-won` on all 4 core games and `ever-won-archetypes` on `br/dupla-sena`, `br/dia-de-sorte`, and `eu/euro-millions` (max observed numeric drift `2.15e-14` on `us-powerball` `analyze`).
- `cd web && node scripts/build-covering-designs.mjs && git status --short public`: wrote 118 designs in 5 files with **no git diff** (deterministic).
- `python3 scripts/check_no_pii.py`: **PASSED**.
- Note: Interactive browser DOM clicks and `Escape` keydown events were not exercised in a live browser in this headless run (see Finding #5).

## Previous-retro follow-through

No previous retrospective file exists for the preceding epic (`epic-off-main-thread-statistical-diagnostics-bet`), so there were no prior action items to follow through on.

## Action items

No blocking `fix now` items were found. Proposed deferred / follow-up items (awaiting human prioritization):

1. **Add DOM or Playwright E2E smoke coverage for interactive web views** — Owner: QA / Dev (`web/`). Covers click wiring, `Escape` cancel, and game-change cleanup across Wheel Lab, Ever-Won, and Dashboard Simulations (Finding #5).
2. **Track existing deferred-work entries** — Owner: Dev (`web/`). Duplicate-tuple ingest guard in `build-covering-designs.mjs`, pluralized `everWon.datesToggle` and missing non-English wheel-lab keys, and optional list windowing in `EverWon.tsx` (Findings #6–#8; already recorded in `deferred-work.md`).

## Decision records

- **Proposed (not written — headless run):**
  - **Keep `ever-won-archetypes.v1.json` outside `PARITY_SLUGS` and `parity-fixture.v1.json`** — Source: [story-8.3-plan](tickets/story-1-click-have-my-numbers-ever-won-full-history-checker-plan.md#L119), commit `772d032`, governs `R3`. Separates multi-draw (`br/dupla-sena`), categorical (`br/dia-de-sorte`), and bonus-pool matrix-era (`eu/euro-millions`) ever-won parity fixtures from the four-game manifest so all 60+ core parity pipelines remain scoped to the four core games. Proposed for human approval; no ADR file was written.

## Acceptance verdict

- **Verdict:** `accepted-with-open-items`
- **Criteria:** `declared` (from [epic-verified-covering-wheel-lab-full-history.md](epic-verified-covering-wheel-lab-full-history.md))
- **Evidence:**
  - Every story of this epic is `done` (4/4; `pending_tickets` empty).
  - Deterministic results match the Python golden master within `1e-9` (`npm run parity`: 63/63 pipelines pass).
  - Monte Carlo runs 100,000 trials off the main thread with `processed`/`total` progress and `Cancel` / `Esc` support (`tests/progress-cancel.test.tsx`: 40/40 pass).
  - Each capability passes on `br/mega-sena`, `br/lotofacil`, and `us/powerball`.
  - Boundaries honored: no win-odds edge claims, `engine/` untouched, PII guardrail clean.
  - Open items are low-severity deferred items and the acknowledged lack of DOM interaction tests (no blocking defects).

## Open questions

1. Should `web/` adopt a DOM test runner (`happy-dom`/`jsdom`) or Playwright E2E smoke tests to cover interactive click and keyboard paths across Wheel Lab, Ever-Won, and Simulations?
2. Should the proposed ADR for separating `ever-won-archetypes.v1.json` from `PARITY_SLUGS` be written to `docs/adr/`?

## Assumptions

- **Headless mode (`-H`):** Ran without interactive confirmations or team discussion.
- **Epic resolution:** Resolved `epic-verified-covering-wheel-lab-full-history` directly from the invocation argument to `_bmad-output/initiative-lottery-engine/tickets/epic-verified-covering-wheel-lab-full-history/`.
- **Machine verdict:** Rendered `accepted-with-open-items` on the evidence alone with no human override.
- **Proposed items and ADR:** All action items and the candidate ADR are proposed only; no code, ticket, status, or ADR file was written.
