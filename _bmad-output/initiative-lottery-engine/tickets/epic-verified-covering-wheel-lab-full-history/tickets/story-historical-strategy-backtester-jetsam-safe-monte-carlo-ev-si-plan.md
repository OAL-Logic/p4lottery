---
title: 'Backtest and Monte Carlo: processed/total progress, Esc cancel, backtest cancel UI'
type: feature
ticket: '4'
created: '2026-12-06'
status: done
baseline_revision: 'ad93060bdca29e1bd068bde9b77d0db4abdbdc6e'
route: full
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context:
  - DESIGN.md
  - EXPERIENCE.md
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Traces:** R4

**Problem:** The Dashboard Simulations card already runs `BACKTEST` and `MONTE_CARLO` in the worker, but `PROGRESS` frames carry only a `fraction`, so `{components.worker-progress-bar}` shows a percentage and never `processed` / `total`. `Esc` does not cancel. The backtest has no progress bar or `Cancel`. Backtest yields every 200 draws instead of about every 40 ms. No test pins progress, cancel or the mobile cap on `br/mega-sena`, `br/lotofacil` and `us/powerball`.

**Approach:** Add `processed` and `total` to `PROGRESS` frames from both engines, show them in the progress bar, bind `Esc` to the bar's cancel, and give the backtest the same bar and `Cancel`. Pin all of it with tests on the three archetypes. The Monte Carlo and backtest maths stay unchanged.

</intent-contract>

## Boundaries & Constraints

**Always:** Engine code stays game-agnostic (`DrawRules`, `Dataset`); no pool size, pick count or indexing assumption. Results (`BacktestResult`, `MonteCarloResult`) stay bit-identical for the same input and seed. Engine yields stay macrotask based, about `YIELD_MS` (40 ms). Cancel stays by `jobId` or by `gameSlug` / revision change. Honesty copy (`noEdgeClaim`, `HonestyNotice`) stays. Every new user string goes into all five locale files (`en-US`, `pt-BR`, `de`, `es`, `fr`) and goes through `t()`. Text in committed files must contain no PII.

**Never:** Change the Python engine. Add a CLI or a second worker. Claim an edge from a backtest. Add jsdom or a new test dependency. Change the `RANK` / `GENERATE` latest-wins rule. Touch Wheel Lab (story 8.2) or Ever-Won (story 8.3) views.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R4-01 | MC progress | `MONTE_CARLO` 100,000 trials, three archetypes | Every `PROGRESS` frame has integer `processed`, `total = 100000`, `fraction = processed / total`; `processed` strictly rises; last frame `<= total` | No error expected |
| R4-02 | Backtest progress | `BACKTEST` hot and overdue, three archetypes | `total` = tested-draw count (`observations - warm-up`), `processed <= total`, strictly rising, `fraction = processed / total` | No error expected |
| R4-03 | Cancel by job | `job.cancel()` while a job runs | Promise rejects `CANCELLED` within 140 ms; no `RESULT` frame follows | No error expected |
| R4-04 | Cancel by game change | `init()` for another `gameSlug` while a job runs | Running job rejects `CANCELLED` or `SUPERSEDED`; the new game's job is unaffected | No error expected |
| R4-05 | Esc | `Escape` key while a bar with `onCancel` is mounted | `onCancel` runs once; a bar without `onCancel` ignores it; a key event with `defaultPrevented` is ignored | No error expected |
| R4-06 | Mobile cap | `trialCap = 25000`, request 100,000 | `total = 25000` in frames and bar; cap notice visible | No error expected |
| R4-07 | Cancelled partial | Cancel before completion | Partial result is not shown as final; the cancelled note shows the processed count | No error expected |

## Code Map

- `web/src/worker/protocol.ts` -- `Response` `PROGRESS` frame: add `processed`, `total`.
- `web/src/worker/host.ts` -- `progress` helper (line ~86) posts frames for `BACKTEST` and `MONTE_CARLO`; `coop` and `yieldMacrotask` already do the 40 ms macrotask yield.
- `web/src/worker/client.ts` -- `Pending.onProgress`, `onResponse`, `call()` and `enqueue()` options; widen to `(fraction, info)` while keeping one-argument callers valid.
- `web/src/engine/montecarlo.ts` -- `onYield(frac)` at the `(t & 1023) === 0 && now() - lastYield >= 40` check; pass `t` and `trials`.
- `web/src/engine/backtest.ts` -- yields every 200 tested draws (`tested % 200`); switch to a `now()` 40 ms rule (add an injectable `now` hook like Monte Carlo) and pass `tested` and `n - W`.
- `web/src/ui/components.tsx` -- `Progress` (line ~44): add `processed` / `total` text and the `Esc` binding.
- `web/src/ui/views/Dashboard.tsx` -- `Simulations` (line ~307): store progress info, add backtest progress bar and `Cancel`, cancel on unmount or game change.
- `web/src/i18n/locales/{en-US,pt-BR,de,es,fr}.json` -- `dash.progressCount`, `dash.btCancelled`.
- `web/tests/rpc.test.ts`, `web/tests/engine.test.ts`, `web/tests/helpers.ts` -- patterns: `setup()` with a fixture, `ARCHETYPES`, the 100 ms cancel timing assertions.
- `web/tests/wheel-lab.test.tsx` -- pattern for SSR rendering of view pieces (no jsdom).
- `DESIGN.md` `{components.worker-progress-bar}` (line ~255, ~370) -- tabular mono count, `Cancel` secondary button, muted cap note.

## Tasks & Acceptance

**Execution:**
- [x] `web/src/worker/protocol.ts`, `web/src/worker/host.ts`, `web/src/worker/client.ts` -- carry `processed` / `total` end to end; keep `fraction`; one-argument `onProgress` callers still work -- R4-01, R4-02
- [x] `web/src/engine/montecarlo.ts`, `web/src/engine/backtest.ts` -- report `processed` / `total` at each yield; backtest yields on a 40 ms clock with an injectable `now`; results unchanged -- R4-01, R4-02
- [x] `web/src/ui/components.tsx` -- `Progress` shows `processed / total` (locale numerals, tabular), exposes `aria-keyshortcuts="Escape"` on `Cancel`, and cancels on `Escape` through an exported pure `isCancelKey` -- R4-05
- [x] `web/src/ui/views/Dashboard.tsx` -- feed `Progress` from the new info; add the backtest bar and `Cancel`; cancel running jobs on unmount; show the cancelled note for a cancelled backtest -- R4-06, R4-07
- [x] `web/src/i18n/locales/*.json` -- add the two keys in all five locales
- [x] `web/tests/progress-cancel.test.tsx` -- new tests for R4-01 to R4-07 on `br/mega-sena`, `br/lotofacil` and `us/powerball`, using an injected clock where timing matters

**Acceptance Criteria:**
- R4-01: WHEN a Monte Carlo job runs, the host shall post `PROGRESS` frames whose `processed` and `total` are integers with `processed <= total`.
- R4-02: WHEN a backtest job runs, the host shall post `PROGRESS` frames with `total` equal to the number of tested draws.
- R4-03: WHEN the user presses `Cancel` or `Esc` on a running bar, the job shall reject `CANCELLED` within 140 ms of the cancel call.
- R4-04: WHEN the active game changes, the system shall cancel jobs of the old game.
- R4-05: WHILE a bar has a cancel handler, the bar shall render `processed / total` and a `Cancel` button that announces the `Escape` shortcut.
- R4-06: WHILE the mobile cap is active, the bar total shall equal the cap and the cap notice shall show.
- R4-07: IF a job is cancelled, THEN the card shall show the cancelled note and no final-result claim.

## Implementation Notes

- Full route; one implementing subagent. `createHost(post, { now })` takes an optional clock so tests drive the 40 ms yield deterministically. `PROGRESS` stays additive (`processed` / `total` optional on the type).
- `Progress` binds `Escape` through one `document` listener while `onCancel` is set; it also stays quiet while a `<dialog>` is open (the native drawer keeps its own Esc).
- Monte Carlo cancel used to be a no-op in the card: the host answers a cancel with `CANCELLED`, so the old `!mc.completed` note never showed. The note now comes from the `CANCELLED` path with the last processed count. Added missing `dash.cancelled` to the four non-English locales.
- `Simulations` is exported with `initial*` seed props so SSR tests can reach running and cancelled states (repo has no jsdom).

## Plan Change Log

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 7 findings — high 0, medium 0, low 6, false 1, maybe-false 0
- findings:
  - `[low]` `[reject]` One Esc cancels every running bar (MC and backtest together) — cancelling all heavy jobs on Esc is the expected reading of the ticket; scoping to one bar adds focus logic for a rare case.
  - `[low]` `[patch]` `isCancelKey` comment claims "without modifiers" but code checks none — comment corrected to match code.
  - `[low]` `[patch]` Stale backtest result stays under the cancelled note (R4-07) — `setBt(null)` at start of `runBt`.
  - `[low]` `[reject]` Cancel within the first 40 ms shows "0 of 0 draws" — needs a click before the first frame; fix would add an early yield or new state, not worth it.
  - `[low]` `[patch]` Game switch keeps old `mc`, `bt` and cancelled notes — cleanup effect now clears all four.
  - `[low]` `[reject]` Tests do not drive the Dashboard click/effect paths — repo has no jsdom and the plan forbids adding one; contracts are pinned through the host, client, engines and SSR renders. Recorded as residual risk.
  - `[false]` `[reject]` Extra `dialog[open]` guard is outside the plan — a native `<dialog>` handles Esc after keydown without setting `defaultPrevented`, so the guard is needed for the drawer to keep its Esc; no defect.

## Design Notes

`PROGRESS` stays additive: `{ type: 'PROGRESS', fence, fraction, processed, total }`. Old one-argument `onProgress` callers and the existing synthetic-frame tests (`fraction` only) must keep passing, so the client passes `info` as `undefined` when a frame lacks the fields.

Keep the two engine `onYield` hooks separate instead of a shared base: they differ in unit (trials versus draws) and are only two. Both call `onYield(fraction, processed, total)`.

`Esc` handling lives in `Progress` as one `keydown` listener on `document`, added only while `onCancel` is set. It ignores events already handled (`defaultPrevented`), so the native `<dialog>` drawer keeps its own `Esc`.

## Auto Run Result

Status: built

- Summary: `PROGRESS` frames now carry `processed` and `total` from both engines through the host and client. The progress bar shows `processed / total` and cancels on `Esc`. The backtest has its own bar, `Cancel` and cancelled note, and yields on a 40 ms clock. Running jobs cancel on unmount and game change. The 100,000-trial Monte Carlo and backtest results are unchanged.
- Files changed: `web/src/worker/{protocol,host,client}.ts`, `web/src/engine/{montecarlo,backtest}.ts`, `web/src/ui/components.tsx`, `web/src/ui/views/Dashboard.tsx`, five `web/src/i18n/locales/*.json`, `web/tests/progress-cancel.test.tsx` (new, 40 tests), this plan.
- Review: 3 patches applied (low), 0 deferred, 4 rejected (3 low with reasons in the triage log, 1 false).
- Follow-up review recommendation: false.
- Verification: `npx vitest run` 685 passed; `tsc --noEmit` clean; `scripts/check_no_pii.py` passed.
- Residual risks: the `document` Esc listener, the `Simulations` click path and the game-change cleanup are not exercised in a DOM (no jsdom); they rely on pure helpers, SSR renders and RPC tests. One Esc cancels every visible bar.

## Verification

**Commands:**
- `cd web && npx vitest run tests/progress-cancel.test.tsx tests/rpc.test.ts tests/engine.test.ts tests/rpc-worker.test.ts` -- expected: all pass
- `cd web && npx vitest run` -- expected: all pass
- `cd web && npx tsc --noEmit -p tsconfig.json` -- expected: no output
- `python3 scripts/check_no_pii.py` -- expected: passed
