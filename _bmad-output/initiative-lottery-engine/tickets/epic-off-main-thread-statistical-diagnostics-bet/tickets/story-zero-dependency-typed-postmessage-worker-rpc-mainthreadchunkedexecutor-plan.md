---
ticket: 1
status: done
title: 'Story 7.1: Typed Worker RPC, resilient MainThreadChunkedExecutor fallback and universal bitmask engine'
type: 'feature'
created: '2026-12-05'
baseline_revision: '8242b3dbe00de3e8a9b404b6098d555d0c67cacf'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/_bmad-output/initiative-lottery-engine/archive-v6/epic-7-context.md'
warnings: [oversized]
deferred:
  - summary: >-
      ANALYZE stays synchronous in the host (no cooperative generator), so a CANCEL cannot interrupt it.
    evidence: |-
      Measured on 2026-12-05 (node, cold first call and best of 5, analyze + trimAnalysis, default params): bundled test fixtures br-mega-sena 500 draws 15 ms, br-lotofacil 500 draws 6 ms, us-powerball 1200 draws 9 ms, br-lotomania 400 draws 10 ms. Full bundled feeds br-mega-sena 3003 draws 59 ms, br-lotofacil 3674 draws 37 ms, us-powerball 2052 draws 7 ms. All are under the 200 ms threshold, so the sync path is kept. Revisit if a feed grows about 3x or co-occurrence depth defaults change in Story 7.2.
    location: >-
      web/src/worker/host.ts ANALYZE case
    severity: low
  - summary: >-
      Calls made after RpcClient.dispose() are queued and never settle.
    evidence: |-
      dispose() terminates the Worker and clears pending, but enqueue() still adds later jobs and flushes them to a terminated Worker or disposed executor. The old rpcClient.ts behaved the same, so this predates Story 7.1. GameContext disposes only on unmount.
    location: >-
      web/src/worker/client.ts enqueue()/dispose()
    severity: low
  - summary: >-
      Nothing automated checks that the entry chunk holds no engine code or that src/ui has no static edge to engine/.
    evidence: |-
      The only guard is a manual grep in the spec Verification section. Changing the lazy import('./executor') to a static import would pass vitest and the build. A build-output or import-graph check fits verify-dist (Epic 6 pipeline), not this story.
    location: >-
      web/scripts/verify-dist.mjs
    severity: low
---

<intent-contract>

## Intent

**Problem:** The typed Worker RPC, fence and `INIT` hydration already exist in `web/src/worker/`, but several parts of the Story 7.1 contract fail:
- The client file is `rpcClient.ts`, not `web/src/worker/client.ts`. No `MainThreadChunkedExecutor` symbol exists.
- After a Worker crash (`onerror`), the fallback host gets no `INIT`. Later calls fail with `NOT_INITIALIZED` and in-flight jobs never settle. A failed `postMessage` (`DataCloneError`) also leaves a job pending forever.
- `init()` re-sends the full draw history even when `(gameSlug, datasetRevision)` is unchanged.
- `RANK` is synchronous, so latest-wins cannot pre-empt it.
- `Bitset` has no callers and no tests; the claimed N = 25/60/69/80/100 coverage does not exist.

**Approach:** Close these gaps in place. Rename the client, add a named lazily imported executor, record the last `INIT` payload and replay it into the fallback, settle every pending job on failure, skip duplicate `INIT`, make `RANK` cooperative, and route `EVER_WON` hit counting through `Bitset` with tests across five pool sizes.

## Boundaries & Constraints

**Always:**
- Keep `engine/` imported only by `worker/host.ts` (and tests). `src/ui` keeps `import type` only. The client reaches the host only through lazy `import()`.
- Pool bitsets index by 0-based offset (`value - pool.min`); `00-99` uses `min = 0`.
- Keep the `Fence` envelope `(jobId, gameSlug, datasetRevision)` and the existing `Request`/`Response` shapes.
- Preserve the line endings of edited files (all LF today).
- Generic fixtures only. `python3 scripts/check_no_pii.py` must pass.
- Existing `tsc`, `vitest`, `npm run build` and `npm run build:project-site` stay green.

**Never:**
- Do not rename `DrawRulesV1` fields (`min` stays; the epic text `minNumber` is a naming drift, documented only).
- No new npm dependency, no `SharedArrayBuffer`, no new CLI, no `git push`, no edits to `sprint-status.yaml`.
- No change to numeric results of `EVER_WON`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Worker ctor throws | `new Worker` throws | Fallback executor starts, `mode === 'fallback'`, calls succeed | none |
| Worker crash after INIT | `onerror` with 0 or more pending jobs | Fallback replays last `INIT`; pending jobs re-sent or rejected `RpcClientError` (recoverable); later calls succeed | none |
| Crash before INIT | `onerror`, nothing hydrated | Fallback starts; `init()` later hydrates it | none |
| postMessage throws | `DataCloneError` on send | That job rejects `INTERNAL` (recoverable); no unhandled rejection | job removed from `pending` |
| Duplicate init | `init()` with same slug + revision | No second `INIT` is sent; resolves at once | none |
| Revision bump | `init()` with new revision | `INIT` sent; older pending jobs rejected `SUPERSEDED` | none |
| Stale frame | response with other slug or revision | Dropped, `droppedFrames++` | none |
| RANK superseded | newer `RANK` while one runs | older rejects `CANCELLED`, newer resolves | none |
| Bitset sizes | N = 25, 60, 69, 80, 100 (incl. `00-99`) | `set/has/count/andCount` match a `Set` and BigInt reference at bits 0, 31, 32, 63, 64, N-1 | out-of-range offset ignored |

</intent-contract>

## Code Map

- `web/src/worker/rpcClient.ts` -- `RpcClient`: `start()` builds the Worker, `onerror` calls `switchToFallback()` only if `pending.size`, `switchToFallback()` creates `createHost` with no `INIT`, `dispatchJob()` calls `send` inside `ready.then` with no catch, `init()` always sends. Rename to `client.ts`.
- `web/src/worker/host.ts` -- `createHost(post)`: shared handler. `RANK` is a sync `map` over tickets; `ANALYZE` is sync (`analyze()` then `trimAnalysis()`); `coop()` wraps `drive()` with `YIELD_MS`.
- `web/src/worker/worker.ts`, `web/src/worker/protocol.ts` -- worker entry, `WorkerKind` (no `CANCEL` kind; `CANCEL` is a `Request` variant), `LATEST_WINS`, `YIELD_MS`.
- `web/src/engine/rank.ts` -- `rankTicket(a, t, last, drawCount, min)`: pure per-ticket. Loop in the host with `drive`/generator.
- `web/src/engine/cooperative.ts` -- `Steps<T>`, `drain`, `drive`.
- `web/src/engine/bitset.ts` -- `Bitset` (multi-word `Uint32Array`), `popcount32`. Unused except `popcount32` in `wheels.ts`. Add `clear()`, bounds-safe `hasValue`, `setValues`.
- `web/src/engine/everWon.ts:59,79` -- per-draw match count uses `Set.has`; replace with a ticket `Bitset` per pool plus a scratch draw `Bitset` and `andCount`.
- `web/src/ui/GameContext.tsx:5,117,145,152` -- only importer of `RpcClient`; `init()` runs from a `reload`-dependent effect.
- `web/tests/rpc.test.ts` -- all cases use `forceFallback`; worker-mode code is untested. Add the fake-Worker suite in a new file.
- `web/tests/helpers.ts`, `web/tests/fixtures/` -- `loadFixture`, `fixtureRecords` for `br-mega-sena`, `br-lotomania`, `us-powerball`.
- `web/src/contracts/index.ts:80-97,157-168,217-222,331-340` -- `DrawOutcome.pools/attributes`, `DrawRecord.contestId`, `RpcErrorCode` (add nothing unless needed), `Fence`, `CompactDraws`.

## Tasks & Acceptance

**Execution:**
- `web/src/worker/rpcClient.ts` -> `web/src/worker/client.ts` -- `git mv`; update `GameContext.tsx` and tests. Keep export names.
- `web/src/worker/executor.ts` -- new: `MainThreadChunkedExecutor` class wrapping `createHost` with `post`/`handle`/`dispose`; each frame and request crosses a macrotask hop. Client loads it with `await import('./executor')`.
- `web/src/worker/client.ts` -- remember last `INIT` (uncloned `rules`, `draws`, `designs`, revision). On `onerror` (any time) and on constructor failure: switch to the executor, replay `INIT`, then re-send pending non-INIT jobs whose fence still matches, else reject recoverably. Guard `send` with try/catch: on throw reject that job `INTERNAL` and drop it. Skip `INIT` when `(gameSlug, datasetRevision)` equals the active hydrated pair. Make the `Worker` factory injectable for tests (`opts.workerFactory`).
- `web/src/worker/host.ts` -- `RANK` through a cooperative loop (`coop`) so `CANCEL` and latest-wins pre-empt it. Record the `ANALYZE` decision (measure the slowest fixture; if under ~200 ms keep it sync and log a `deferred` entry with the timing).
- `web/src/engine/bitset.ts` -- add `clear`, `setValues`, `hasValue(v, min)` with bounds checks; JSDoc the 0-based offset rule.
- `web/src/engine/everWon.ts` -- count hits with `Bitset.andCount`; results identical.
- `web/tests/bitset.test.ts` -- new: N in {25, 60, 69, 80, 100}, zero-indexed `00-99`, bits 0/31/32/63/64/N-1, min/max values, `andCount` across sizes, out-of-range ignored, BigInt reference equivalence.
- `web/tests/everwon-bitset.test.ts` or `rpc.test.ts` -- equivalence of `everWon` against an inline `Set` reference on `br-mega-sena`, `br-lotomania`, `us-powerball`.
- `web/tests/rpc-worker.test.ts` -- new: fake `Worker` (MessageChannel + real `createHost`) through `workerFactory`: transfer + stale-frame discard, ctor throws, `onerror` after INIT then a later call succeeds, `onerror` with an in-flight job, send throws, duplicate-revision `init()` sends one `INIT`.
- `web/tests/rpc.test.ts` -- rank latest-wins case.
- `CHANGELOG.md` -- `[Unreleased]` entry.

**Acceptance Criteria:**
- Given `web/src/worker/client.ts`, when the Worker crashes after `INIT`, then a following `ANALYZE` still resolves through the lazily imported executor and every in-flight job settles.
- Given an unchanged `(gameSlug, datasetRevision)`, when `init()` runs twice, then the host receives exactly one `INIT`.
- Given two `RANK` calls, when the second starts while the first runs, then the first rejects `CANCELLED` and the second resolves.
- Given pool sizes 25, 60, 69, 80 and 100 (including `00-99`), when masks are built from offsets, then `count` and `andCount` equal the `Set`/BigInt references.
- Given `web/`, when `npx tsc --noEmit -p tsconfig.json`, `npx vitest run`, `npm run build` and `npm run build:project-site` run, then all pass and `src/ui` holds no value import of `engine/`.

## Spec Change Log

## Review Triage Log

### 2026-12-05 — Review pass
- verdicts: 30 findings — high 0, medium 6, low 23, false 1, maybe-false 0
- findings:
  - `[medium]` `[patch]` (blind) job cancelled before a Worker crash is re-sent by replay and runs to completion — `cancelRequested` flag on `Pending`; `replay()` settles such jobs `CANCELLED`; test added.
  - `[low]` `[patch]` (blind) any `onerror` demotes the client to the main thread for good, and `messageerror` is unhandled — demotion is the specified design (reject); `onmessageerror` now wired to the fallback switch (patch, same root as the edge `messageerror` row).
  - `[low]` `[reject]` (blind) EVER_WON "unchanged" is untrue for malformed draws with duplicate numbers — draws are unique number sets by contract and importers validate them; equivalence is tested on 4 archetypes.
  - `[low]` `[reject]` (blind) ANALYZE sync decision rests on desktop timings — measured worst case 59 ms and recorded in `deferred`; a mobile slowdown is speculative, cooperative ANALYZE needs engine rewrites.
  - `[low]` `[patch]` (blind) RANK latest-wins and fake-Worker tests use wall-clock waits — first RANK now 2M entries so it outlives the 120 ms wait; rpc-worker waits gate on settled state.
  - `[low]` `[patch]` (blind) only Bitset/EVER_WON tests span 3 archetypes — added `br-lotofacil` to the EVER_WON equivalence and a 3-archetype RANK equivalence test; replay/dedupe logic is game-independent.
  - `[low]` `[patch]` (blind) several new paths have no direct test — `rankTicketsSteps`, host try/catch, executor-unavailable and cancel-after-crash tests added; the unreachable "crashed again" branch removed.
  - `[low]` `[defer]` (blind) calls after `dispose()` hang — same behavior in the old client; recorded in `deferred`.
  - `[low]` `[reject]` (blind) `lastInit` keeps a second copy of the draw history — a few hundred KB for the largest bundled feed; replay needs the data.
  - `[low]` `[reject]` (blind) the spec grep misses barrel imports (`from '../engine'`) — fix is editing the spec; a stricter grep (`from '.*engine'` minus `import type`) was run and found no value import.
  - `[low]` `[patch]` (blind) epic-7 context says `pool.minNumber`, narrow fallback and "discards" wording — context file now says `pool.min`, crash replay and `SUPERSEDED`.
  - `[low]` `[patch]` (blind) `Bitset.set/has` accept non-integer offsets — `set/has` now ignore them; test added.
  - `[false]` `[reject]` (blind) "56 routes" vs a 50-route title — the epic-6 context and both builds say 56 routes; the "50" is a story-title typo.
  - `[medium]` `[patch]` (edge) cancel then crash resurrects the job — same root as the first blind row; patched there.
  - `[low]` `[reject]` (edge) a failed replay INIT leaves the host unhydrated while same-pair `init()` returns the resolved promise — the same data already hydrated the Worker; no reachable failing state was shown.
  - `[medium]` `[patch]` (edge) `messageerror` never handled, job pends forever — `onmessageerror` wired and tested.
  - `[low]` `[defer]` (edge) call/init after `dispose()` never settles — same as the deferred dispose entry.
  - `[low]` `[reject]` (edge) `active` stays set after a failed INIT so `call()` reaches the host — the host answers `NOT_INITIALIZED` loudly; no hang.
  - `[low]` `[reject]` (edge) replay INIT result increments `droppedFrames` after a dataset change — diagnostics counter only.
  - `[low]` `[patch]` (edge) non-integer `Bitset.set/has` — same as the blind row.
  - `[low]` `[patch]` (edge) timing-dependent RANK test — same as the blind row.
  - `[medium]` `[patch]` (verification-gap) host try/catch (throwing request becomes INTERNAL) untested — createHost test and client `init()` rejection test added.
  - `[medium]` `[patch]` (verification-gap) "Fallback executor unavailable" path untested — `rpc-noexecutor.test.ts` mocks a failing chunk load and asserts non-recoverable INTERNAL.
  - `[medium]` `[patch]` (verification-gap) RANK results after `rankTicketsSteps` not compared with `rankTicket` — 130-ticket equivalence on Mega-Sena, Lotofacil and Powerball.
  - `[low]` `[defer]` (verification-gap) the no-engine-in-entry-chunk invariant is a manual grep — recorded in `deferred`; fits `verify-dist`.
  - `[low]` `[patch]` (verification-gap other) unreachable `replayed` branch and misleading message — deleted.
  - `[low]` `[patch]` (verification-gap other) timing-dependent RANK test — same as the blind row.
  - `[low]` `[reject]` (intent) `defaultWorkerFactory` (real `new Worker`) never runs in a test — cannot run in node; both builds emit the worker chunk.
  - `[low]` `[reject]` (intent) only EVER_WON uses `Bitset`, ANALYZE/GENERATE/WHEEL do not — AC demands the tested bitset engine and hot-path use; converting numerics validated against Python parity is a larger change with parity risk.
  - `[low]` `[reject]` (intent) GameContext reload dedupe tested at client level only; N=25/80 engine path — client dedupe is the contract surface; `br-lotofacil` (N=25) now covers the engine path.

### 2026-12-05 — Review pass (follow-up)
- verdicts: 30 findings — high 0, medium 11, low 19, false 0, maybe-false 0
- findings:
  - `[medium]` `[patch]` (blind) `init()` hangs forever if `dispose()` runs while `this.ready` is pending — checked `if (this.disposed) throw new RpcClientError('CANCELLED', 'Disposed')` after awaiting `this.ready` in `web/src/worker/client.ts`; test added in `web/tests/rpc-worker.test.ts`.
  - `[medium]` `[patch]` (blind) `init()` falsely resolves after a runtime Worker crash whose fallback chunk fails to load — cleared `this.initFlight = null` and `this.lastInit = null` in the `switchToFallback()` catch block; test added in `web/tests/rpc-noexecutor.test.ts`.
  - `[low]` `[patch]` (blind) `init()` deduplication ignores `designs`, dropping newly supplied covering designs — guarded dedupe with `(!designs || designs === this.lastInit?.designs)`; test added in `web/tests/rpc-worker.test.ts`.
  - `[medium]` `[patch]` (blind) `flush()` ignores `p.cancelRequested`, allowing synchronously cancelled jobs to run and sync jobs to resolve — settled `CANCELLED` in `flush()` before sending when `p.cancelRequested` is set; test added in `web/tests/rpc-worker.test.ts`.
  - `[low]` `[patch]` (blind) `dispose()` leaves Worker handlers attached, omits `try/catch` on `terminate()`, and retains `lastInit` buffers — detached Worker handlers, guarded `terminate()`, and cleared `worker`/`executor`/`send`/`initFlight`/`lastInit` in `dispose()`; test added in `web/tests/rpc-worker.test.ts`.
  - `[low]` `[patch]` (blind) `replay()` computes `hasInitJob` before filtering and duplicates `flush()`, and drops replay hydration errors — narrowed `hasInitJob` to active non-cancelled matching-dataset entries and collapsed the duplicate branch; carried replay-error drop rejection from pass 1.
  - `[low]` `[reject]` (blind) `worker.onerror` discards crash diagnostics and does not call `preventDefault()` — unlikely to hurt everyday use; suppressing console errors hides crash diagnostics and adding a diagnostic property expands public surface.
  - `[low]` `[patch]` (blind) `host.ts` `INIT` cancels running jobs before `buildDataset` succeeds, and `handle()` throws on malformed requests — moved `buildDataset()` before cancelling prior jobs and guarded `!req || !req.fence` in `dispatch()` and `handle()`; test added in `web/tests/rpc-worker.test.ts`.
  - `[low]` `[reject]` (blind) `RANK` emits no `PROGRESS` frames and `rankTicketsSteps` rebuilds invariant `Set`s per ticket — `XRay` ranks small candidate batches without `onProgress`, `<intent-contract>` does not require `RANK` progress frames, and hoisting Sets adds internal parameters/complexity.
  - `[low]` `[reject]` (blind) `Bitset` constructor does not validate `size` — `poolCapacity()` always supplies positive integers from `DrawRulesV1`; adding constructor guards adds complexity for an unreachable state.
  - `[medium]` `[patch]` (blind) `MainThreadChunkedExecutor` schedules timers after `dispose()` and lacks direct disposal tests — early-returned in `hop()` when `this.disposed`, and added `MainThreadChunkedExecutor.dispose()`, `createHost().cancelAll()`, and `RpcClient.dispose()` active-work tests in `web/tests/rpc.test.ts`.
  - `[low]` `[patch]` (blind) fixed-sleep waits in `rpc-worker.test.ts` and missing `onProgress`/`everWon` checks — replaced sleeps with `FakeWorker.waitFor()`, added `onProgress` test and `byOutcome`/`skippedByEra` checks in `bitset.test.ts`; carried RANK timing verdict from pass 1.
  - `[low]` `[patch]` (blind) `CHANGELOG.md` omits Lotofácil and `rpc-noexecutor.test.ts`, and `epic-7-context.md` omits `pool.minNumber` drift note — updated `CHANGELOG.md` and added the `pool.minNumber` drift note in `epic-7-context.md`.
  - `[medium]` `[patch]` (edge) runtime Worker crash + fallback import throw leaves stale `initFlight` — same root cause as blind row 2; patched in `switchToFallback()` and tested in `rpc-noexecutor.test.ts`.
  - `[low]` `[patch]` (edge) Worker crash while `init()` awaits stale `this.ready` resolves duplicate `init()` early — replaced `await this.ready` with a re-check loop until `r === this.ready` in `web/src/worker/client.ts`.
  - `[medium]` `[patch]` (edge) `dispose()` while `init()` awaits `this.ready` hangs — same root cause as blind row 1; patched in `init()` and tested in `rpc-worker.test.ts`.
  - `[low]` `[patch]` (edge) second `init()` for same revision with new `designs` skipped — same root cause as blind row 3; patched in `init()` and tested in `rpc-worker.test.ts`.
  - `[medium]` `[patch]` (edge) synchronous `job.cancel()` before `flush()` runs and resolves sync jobs — same root cause as blind row 4; patched in `flush()` and tested in `rpc-worker.test.ts`.
  - `[low]` `[patch]` (edge) `dispose()` throwing `terminate()` skips cleanup and handlers stay attached (patched with blind row 5); carried post-dispose call hang deferral from pass 1.
  - `[low]` `[patch]` (edge) malformed message lacking `req` or `req.fence` throws in `host.handle()` — same root cause as blind row 8; patched in `host.ts` and tested in `rpc-worker.test.ts`.
  - `[medium]` `[patch]` (verification-gap) `everWon` bitset capacity for shrunken historical matrix eras is unverified — added pre-shrink `us-powerball` bonus `30 > 26` equivalence test in `web/tests/bitset.test.ts`.
  - `[medium]` `[patch]` (verification-gap) `MainThreadChunkedExecutor.dispose()` and `createHost().cancelAll()` are unverified against active fallback work — grouped with blind row 11; added active-job disposal and `cancelAll()` tests in `web/tests/rpc.test.ts`.
  - `[medium]` `[patch]` (verification-gap) `switchToFallback()` catch path for in-flight pending jobs when fallback chunk import fails is never executed — added runtime-crash-with-in-flight-job test in `web/tests/rpc-noexecutor.test.ts`.
  - `[medium]` `[patch]` (verification-gap) `init()` rejection identity guard (`this.initFlight === flight`) for overlapping revisions is unverified — added overlapping-revision `init()` test asserting dedupe and crash replay for the winning revision in `web/tests/rpc-worker.test.ts`.
  - `[low]` `[reject]` (intent) `defaultWorkerFactory` and `worker.ts` never run in node tests — carried: cannot run real browser module `Worker` in node vitest; both builds emit the worker chunk.
  - `[low]` `[defer]` (intent) no automated check enforces entry-chunk/static-import isolation — carried: already recorded in frontmatter `deferred`; fits `verify-dist`.
  - `[low]` `[patch]` (intent) `MainThreadChunkedExecutor.dispose()` untested (patched under verification-gap row 2) and `rpc.test.ts:28` title says `RANK` while calling `GENERATE` — fixed test title to `GENERATE`; `ensureAnalysis` preamble stays sync like `ANALYZE`.
  - `[low]` `[reject]` (intent) `active` stays set after failed `INIT` and `sendQuiet()` ignores replay `INIT` error — carried: both claims were verified and rejected in pass 1 and the code still reads as described.
  - `[low]` `[patch]` (intent) `everWon` equivalence omits `byOutcome`/`skippedByEra` (patched with blind row 12) — carried N=80 engine-fixture and duplicate-drawn-values rejections from pass 1.
  - `[low]` `[patch]` (intent) `min`/`minNumber` drift documented only in `CHANGELOG.md` — patched with blind row 13 in `epic-7-context.md`; other footprint observations are standard artifacts or carried from pass 1.

## Design Notes

`onerror` after a crash cannot know whether the dead Worker processed a job, so replayed jobs are safe only because every engine job is pure for a given `(draws, params)`. `GENERATE`/`MONTE_CARLO` carry a `seed`. Replay re-sends a pending job once; a second crash rejects it.

Naming drift (documented, not changed): epics say `pool.minNumber`; the contract field is `min`. `DrawRecord` uses `contestId`, `draws[].pools[][]` and optional `attributes`, matching the epic.

## Verification

**Commands:**
- `cd web && npx tsc --noEmit -p tsconfig.json` -- expected: exit 0
- `cd web && npx vitest run` -- expected: all tests pass
- `cd web && npm run build && npm run build:project-site` -- expected: 56 routes each, `verify-dist` passes
- `python3 scripts/check_no_pii.py` -- expected: exit 0
- `grep -rnE "^import [^t].*engine/" web/src/ui` -- expected: no value import

## Auto Run Result

Status: done

**Summary:** Story 7.1 closed the gaps between the existing Worker RPC and the epic contract, and this follow-up review pass hardened client/host lifecycle edge cases and closed four verification gaps:
- The client is `web/src/worker/client.ts` and `MainThreadChunkedExecutor` (`web/src/worker/executor.ts`) wraps `createHost` and loads only through dynamic `import()`.
- The client retains the last `INIT` payload, replays `INIT` and active non-cancelled in-flight jobs after a Worker crash (`onerror`/`onmessageerror`), guards `init()` against `dispose()` during fallback startup and concurrent `this.ready` swaps, clears `initFlight`/`lastInit` when fallback chunk import fails, respects newly supplied `designs` on `init()`, short-circuits synchronously cancelled jobs in `flush()`, and cleans up handlers/buffers safely on `dispose()`.
- `RANK` runs cooperatively via `rankTicketsSteps`. `host.ts` validates `buildDataset()` before cancelling prior jobs and ignores malformed requests lacking `req`/`fence`. `MainThreadChunkedExecutor.hop()` skips scheduling timers after disposal.
- `Bitset` is bounds-safe and integer-safe across pool sizes 25, 60, 69, 80, and 100 (`00-99`), and `EVER_WON` counts hits with `Bitset.andCount` including shrunken historical matrix eras (`poolCapacity`).
- `ANALYZE` stays synchronous (<= 59 ms on full bundled feeds, recorded in `deferred`). Epic naming drift (`pool.minNumber` vs contract `min`) is documented in `CHANGELOG.md` and `epic-7-context.md`.

**Files changed (since baseline):**
- `CHANGELOG.md`: `[Unreleased]` Story 7.1 summary updated to include Lotofácil 15/25 and `rpc-noexecutor.test.ts`.
- `_bmad-output/initiative-lottery-engine/archive-v6/epic-7-context.md`: compiled Epic 7 context with `pool.min` / `pool.minNumber` naming-drift note.
- `web/src/worker/client.ts` (renamed from `rpcClient.ts`): crash replay, `onmessageerror`, `init()` dedupe (`designs`-aware) and `this.ready`/`disposed` guards, stale `initFlight` cleanup on unavailable fallback, synchronous-cancel short-circuit in `flush()`, safe `dispose()`, and injectable `workerFactory`.
- `web/src/worker/executor.ts`: `MainThreadChunkedExecutor` with post-dispose timer guard in `hop()`.
- `web/src/worker/host.ts`: cooperative `RANK`, `cancelAll()`, `buildDataset`-first `INIT`, and malformed-request guard.
- `web/src/engine/rank.ts`: `rankTicketsSteps` cooperative generator.
- `web/src/engine/bitset.ts`, `web/src/engine/everWon.ts`: bounds-safe `Bitset` (`clear`, `setValues`, `hasValue`) and `Bitset.andCount` hit counting.
- `web/src/ui/GameContext.tsx`: updated client import path.
- `web/tests/bitset.test.ts`, `rpc-worker.test.ts`, `rpc-noexecutor.test.ts`, `rpc.test.ts`: full bitset/era equivalence (including pre-shrink `us-powerball` bonus > 26), executor/host disposal, crash + failed fallback load, overlapping-revision `init()`, `designs` re-hydration, sync cancel, and deterministic fake-Worker tests.

**Review findings breakdown (follow-up pass):** 30 findings — 0 high, 11 medium, 19 low, 0 false, 0 maybe-false.
- Patched (15 grouped entries: 0 high, 7 medium, 8 low): `init()` dispose-during-ready hang; stale `initFlight` after runtime crash + failed fallback load; `flush()` ignoring `cancelRequested`; `MainThreadChunkedExecutor.hop()` post-dispose guard and disposal/`cancelAll()` tests; pre-shrink `us-powerball` `everWon` bitset capacity test; `switchToFallback()` in-flight pending rejection test on failed chunk load; overlapping-revision `init()` identity-guard test; `designs`-aware `init()` dedupe; `dispose()` handler/buffer cleanup and `terminate()` try/catch; `replay()` `hasInitJob` filter and collapsed branch; `host.ts` `buildDataset` order and malformed-request guard; `init()` `this.ready` re-await loop; `FakeWorker.waitFor()` / `onProgress` / `byOutcome`/`skippedByEra` tests; `rpc.test.ts:28` test title; `CHANGELOG.md` and `epic-7-context.md` accuracy.
- Deferred (0 new; 1 carried): entry-chunk / static-import isolation check (already in `deferred` frontmatter; preserved unchanged).
- Rejected (5 findings — 3 new, 2 carried): `worker.onerror` `preventDefault()`/diagnostics (hides console errors / adds public surface); `RANK` `PROGRESS` frames and hoisted `Set`s (unrequested complexity for small UI batches); `Bitset` constructor `size` validation (unreachable from `poolCapacity`); carried `defaultWorkerFactory` node limitation; carried `active`/replay-error claims.

**Follow-up review recommendation:** false (follow-up pass patched 0 high, 7 medium, 8 low grouped entries; work has converged).

**Verification:**
- `cd web && npx tsc --noEmit -p tsconfig.json`: exit 0.
- `cd web && npx vitest run`: 16 test files, 445 tests passed.
- `cd web && npm run build`: 56 routes, `verify-dist` passed (2.03 MB, base `/`, separate `worker-*.js` and `executor-*.js` chunks).
- `cd web && npm run build:project-site`: 56 routes, `verify-dist` passed (2.04 MB, base `/p4lottery/`).
- `python3 scripts/check_no_pii.py`: passed.
- `grep -rn "from '.*engine" web/src/ui | grep -v "import type"`: no matches.

**Residual risks:**
- Real browser `new Worker(new URL('./worker.ts', import.meta.url), { type: 'module' })` execution and service-worker chunk loading are not exercised in Node Vitest (both Vite builds emit the worker and lazy executor chunks).
- Replay assumes engine operations remain pure per `(draws, params)` with explicit seeds for stochastic pipelines.

## Criteria from epics.md

As an analytical player switching rapidly between world lotteries,
I want all heavy computations to run off the UI thread with live progress, instant cancellation, revision fencing, and automatic fallback,
So that the interface never freezes and stale results from a previous game or dataset revision never overwrite the active view.

**Acceptance Criteria:**
- **Given** a compute request dispatched from the UI via `web/src/worker/client.ts` (`AD-2`)
- **When** the dedicated TypeScript Web Worker runs (`INIT`, `ANALYZE`, `GENERATE`, `RANK`, `EVER_WON`, `BACKTEST`, `MONTE_CARLO`, `WHEEL`, `CANCEL`)
- **Then** it communicates via zero-dependency discriminated envelopes (`PROGRESS`, `RESULT`, `ERROR`, `CANCELLED`) carrying `(jobId, gameSlug, datasetRevision)` (`gameSlug` in canonical `<cc>/<game>` format), discarding any response whose `gameSlug` or `datasetRevision` mismatches the active dataset
- **And** `web/src/storage/` acts as the sole draw loader, transferring draws to the Worker once per `(gameSlug, datasetRevision)` via `INIT` (compact typed arrays / Transferables) without re-sending them on subsequent compute messages
- **And** long loops yield to the macrotask queue (`setTimeout(resolve, 0)` or `MessageChannel`) every `~40 ms` so `Esc` or the `Cancel` button on `{components.worker-progress-bar}` aborts cleanly; interactive requests (`RANK`, `GENERATE`) use latest-wins superseding per operation type while long jobs (`BACKTEST`, `MONTE_CARLO`, `WHEEL`) cancel by `jobId` or `gameSlug` change, and `trimAnalysis()` strips raw draw arrays before `postMessage` (`AD-2`, `AD-7`)
- **And** when `Worker` construction fails, `MainThreadChunkedExecutor` loads `web/src/engine/` via lazy dynamic `import()` so heavy math never bloats the initial UI chunk (and UI components never import `web/src/engine/` directly); canonical contest records use single monotonic `contestId` with `draws: DrawOutcome[]`, ordered `pools: number[][]` + optional `attributes`, and hot-path `BigInt` / multi-word `Uint32Array` bitsets index by 0-based pool offset (`value - pool.minNumber`), passing unit tests for $N = 25, 60, 69, 80, 100$ (including zero-indexed `00–99` per `AD-3`).
