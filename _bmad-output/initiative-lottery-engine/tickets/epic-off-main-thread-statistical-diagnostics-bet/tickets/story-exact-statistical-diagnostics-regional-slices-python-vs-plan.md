---
ticket: 2
status: done
title: 'Story 7.2: Exact statistical diagnostics, regional slices and Python-vs-TS golden-master parity CI'
type: 'feature'
created: '2026-12-05'
baseline_revision: '76c087fe78a4724f0b6fc9302627507d752e3d8e'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/_bmad-output/initiative-lottery-engine/archive-v6/epic-7-context.md'
warnings: [oversized]
deferred:
  - summary: >-
      Fix inflated chi-square degrees of freedom in eraScope 'all' when an older wider era has zero draws
    evidence: |-
      In web/src/engine/analyze.ts:190 (pre-existing before Story 7.2) and mirrored in scripts/export_web_data.py:632,
      df is hardcoded to size - 1 instead of (count of cells with expArr[k] > 0) - 1. On us-powerball.json, era-2002
      (bonusMax 42) has 0 draws so cells 40..42 have zero expected count, inflating df from 38 to 41 and shifting
      all-scope bonus pValue from 0.6591 to 0.7758. Story 7.2's intent contract forbids changing existing analyze outputs.
    location: >-
      web/src/engine/analyze.ts:190
    severity: medium
---

<intent-contract>

## Intent

**Problem:** Most of Story 7.2 already exists: `web/src/engine/analyze.ts` (chi-square via Lanczos `lnGamma`, delay Z, bands, 5-bucket cycles, co-occurrence, era and weekday data), the Dexie `analyses` cache (`storage/index.ts`, used by `GameContext`), and `tests/parity.test.ts` against four per-game fixtures. These parts of the contract are missing:
- `web/scripts/run-parity-ci.ts` and `parity-fixture.v1.json` do not exist.
- The Python golden has no values for the `digit` band, `weekdayFreq` (EU day-of-week split), rolling windows 20/50/100/All, co-occurrence tables, `eraScope: 'all'`, or a chi-square tail grid.
- The Asia "digit-root sum" slice has no metric. `digit` is a digit sum, not a digital root.

**Approach:** Close these gaps without changing any existing numeric result. Add a digital-root-of-sum band to `analyze` (anchored on Python `signature_audit.digital_root`), extend the Python golden, add a versioned parity manifest and one shared comparator used by both `vitest` and the CI runner script.

## Boundaries & Constraints

**Always:**
- Keep existing `analyze` outputs and the `digit` metric unchanged (`generate.ts` filters on `digit`). Add new fields only.
- The Python golden stays an independent implementation (stdlib, numpy, scipy). Python edits are LF only. Run the exporter with `--out` and `--fixtures` set to scratch dirs while experimenting, then write the committed fixtures once.
- One tolerance (`<= 1e-9`, relative for magnitudes above 1) lives in the manifest and is read by both checkers.
- No new npm dependency (no `tsx`). `src/ui` imports no engine value. Generic fixtures only. `python3 scripts/check_no_pii.py` passes.

**Never:**
- No edits to `sprint-status.yaml`, no `git push`, no new CLI.
- Do not change `chi2Sf`, `lnGamma` or `cycles` numerics.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Digital root | ticket sum `0`, `9`, `10`, `60` | `0`, `9`, `1`, `6` (`1 + (n-1) % 9`) | none |
| Tail grid | df 24/59/68/79/99, x from df/4 to 4*df | `chi2Sf` and `lnGamma` within tolerance of scipy/`math.lgamma` | none |
| All-era scope | Powerball fixture spans eras 2009, 2012, 2015 | freq, chi2, p, delayZ match Python with per-era expected counts | none |
| Window slices | `20`, `50`, `100`, `all` | `windowFreq` equals Python tail sums | none |
| Window larger than data | window `100` on fewer observations | clamps to all observations | none |
| Dense co-occurrence | Lotofacil 15/25, Lotomania 20/100 | depth 2, `triples` and `quads` empty | none |
| Tampered fixture | per-game file hash differs from manifest | runner exits 1 and names the file | prints mismatch |
| Drift | any value differs by more than tolerance | runner exits 1, lists pipeline, label and diff | prints table |

</intent-contract>

## Code Map

- `web/src/engine/analyze.ts` -- `analyze()`, `structureMetrics()`, `band()`/`hist()`; add `root` metric (digital root of sum) to `bands`, `hist`; `cooccurrence()` depth rule (`dense = d/size>0.3 || d>=15`, else depth 4 if `d<=8` else 3), tie-break count desc then offset tuple asc, top 20.
- `web/src/engine/math.ts` -- `lnGamma`, `gammaQ`, `chi2Sf` (read-only).
- `web/src/storage/index.ts:206-227`, `web/src/ui/GameContext.tsx:175-187` -- Dexie `analyses` cache keyed `(slug, revision, variant)`, invalidated on revision bump (already covered by `tests/storage.test.ts`; read-only).
- `web/src/ui/views/Dashboard.tsx:142`, `XRay.tsx:54` -- consume `bands[key]`; check a new `root` key breaks nothing.
- `scripts/export_web_data.py` -- `golden_analyze`, `structure`, `build_golden`, `main()`; writes `web/tests/fixtures/<cc>-<game>.json`. Baseline: regenerated output is byte-identical to committed fixtures (checked 2026-12-05).
- `engine/cli/commands/signature_audit.py:23` -- `digital_root(n)`: `0 if n == 0 else 1 + (n - 1) % 9`.
- `web/tests/parity.test.ts`, `web/tests/helpers.ts` -- current parity suite and fixture loaders.
- `.github/workflows/ci.yml` `web-edition` job (lines ~99-160) -- `git diff --exit-code -- web/tests/fixtures` guard; add a parity step.
- `web/package.json`, `web/vite.config.ts`, `web/tsconfig.json` -- scripts; `tsconfig` `include` has no `scripts/`.

## Tasks & Acceptance

**Execution:**
- `web/src/engine/analyze.ts` -- add `digitRoot(n)`, `root` in `structureMetrics`, `bands.root`, `hist.root` (`intHist` 0..9) -- Asia digit-root slice.
- `scripts/export_web_data.py` -- add `golden_slices` (digit/root bands + hist, `weekdayFreq`, windows 20/50/100/all, co-occurrence top lists, `eraScope: 'all'` analyze with per-era expected) and `golden_math` (chi2 sf and lgamma grid); wire into `build_golden`/`main`; write `web/tests/fixtures/parity-fixture.v1.json` (`schema`, `tolerance`, `games[]` with slug, file, draws, sha256, `math` grid). Regenerate fixtures.
- `web/tests/parity-core.ts` -- new: shared comparator `runParity(name)` returning rows `{game, pipeline, label, maxDiff, ok}`; migrates every check of `parity.test.ts` plus the new ones.
- `web/tests/parity.test.ts` -- thin wrapper over `parity-core` (one `it` per pipeline per game, plus manifest hash and math grid).
- `web/scripts/run-parity-ci.ts` -- new: loads `tests/parity-core.ts` through Vite `createServer().ssrLoadModule`, verifies the manifest hashes, prints a per-pipeline max-diff table, exits non-zero on any failure.
- `web/package.json`, `.github/workflows/ci.yml` -- `npm run parity` (`node scripts/run-parity-ci.ts`, verified on the local Node and the CI Node 22 flag need) and a CI step after the golden-current check.
- `web/tests/engine.test.ts` -- digital-root unit cases and `root` band on three archetypes.
- Re-time `ANALYZE` on full bundled feeds with the new fields and record the numbers in `deferred` only if over 200 ms.
- `CHANGELOG.md` -- `[Unreleased]` entry.

**Acceptance Criteria:**
- Given the four archetypes (`br/mega-sena`, `br/lotofacil`, `us/powerball`, `br/lotomania`), when `npm run parity` and `npx vitest run` run, then every deterministic pipeline and slice matches Python within `1e-9` and the script exits 0.
- Given a fixture value changed by more than tolerance, when `npm run parity` runs, then it exits 1 and names pipeline and label.
- Given `tsc`, `vitest`, `npm run build`, `npm run build:project-site` and `python3 scripts/check_no_pii.py`, then all pass and `python3 scripts/export_web_data.py` leaves `web/tests/fixtures` unchanged on a second run.

## Spec Change Log

## Review Triage Log

### 2026-12-05 — Review pass
- verdicts: 34 findings — high 0, medium 4, low 28, false 2, maybe-false 0
- findings:
  - `[low]` `[patch]` (blind) cache-key bump `a2` incomplete: no doc, old rows stay — CHANGELOG item added; orphan rows are bounded by the next revision bump (no purge code).
  - `[false]` `[reject]` (blind) `root` key not wired or may break `Dashboard`/`XRay` — both iterate fixed key lists (`Dashboard.tsx:35`, `XRay.tsx:13`) and `tsc` passes; wiring belongs to Stories 7.3 and 7.4.
  - `[medium]` `[patch]` (blind) runner exit code and tamper path untested at CLI level — new `web/tests/parity-runner.test.ts` spawns the runner (exit 0 on committed fixtures, exit 1 naming game and label on a drifted copy).
  - `[low]` `[patch]` (blind) a throw in one pipeline hides all rows — `runParityAll` catches per game and pushes a failed `<error>` row; runner prints the stack.
  - `[low]` `[patch]` (blind) `GAME_PIPELINES` can drift from `runParity` rows — test asserts row names equal the list.
  - `[low]` `[patch]` (blind) runner `Row` duplicates `ParityRow` — runner now uses `import type { ParityRow }`.
  - `[low]` `[reject]` (blind) one label per pipeline — the worst difference is the useful one; exact failures all have diff 1 and the pipeline still fails.
  - `[medium]` `[patch]` (blind) math grid tolerance is absolute below 1 so tail values pass trivially — chi2Sf grid now uses relative error; grid gained df 1, 2, 3, 5, 10 and lgamma arguments below 0.5; worst relative diff 2.9e-14.
  - `[low]` `[reject]` (blind) some golden fields (`windows[].observations`, `df`) never compared — redundant with compared `freq` and `size`.
  - `[low]` `[reject]` (blind) depth-3 co-occurrence branch and density boundary untested — no bundled archetype has 9 to 14 draws on a sparse pool; the fix needs a new fixture family.
  - `[low]` `[reject]` (blind) Python golden copies TS rules — spec requires an independent re-implementation of the same documented definition.
  - `[low]` `[patch]` (blind) test comment claims "unchanged" over a `p90 > p10` check — comment reworded; `digit` golden parity lives in `parity-core`.
  - `[low]` `[reject]` (blind) runtime pinning and double run of parity in CI — the script passes `--experimental-strip-types`; runtime is under 1 s.
  - `[low]` `[reject]` (blind) SHA-256 gives weaker protection than implied — CHANGELOG states only what the manifest holds; the CI `git diff` step is the regeneration guard.
  - `[low]` `[patch]` (blind) CHANGELOG sentence over 25 words and missing cache note — split into a vertical list.
  - `[medium]` `[patch]` (edge) absolute tolerance hides tail errors — same root as the math grid row; patched there.
  - `[low]` `[patch]` (edge) TS pool count vs golden pool count unchecked — `pools.length` exact checks added.
  - `[low]` `[patch]` (edge) TS hist keys absent from golden unchecked — sorted `hist.keys` check added.
  - `[low]` `[patch]` (edge) pipeline with zero checks passes vacuously — `ok` now requires `checks > 0`.
  - `[low]` `[patch]` (edge) manifest game list not cross-checked in the runner — `verifyManifest` compares with `ARCHETYPES`.
  - `[low]` `[patch]` (edge) one throw hides the table — same root as the thrown-error row.
  - `[low]` `[reject]` (edge) `runMathParity()` runs at collection time — a missing manifest fails loudly; no hidden state.
  - `[low]` `[reject]` (edge) unpinned scipy may change last-ulp goldens — the same exposure already existed for the `pValue` goldens; not new.
  - `[low]` `[reject]` (edge) orphan cache rows — same as the first row.
  - `[false]` `[reject]` (edge) all-scope capacity wrong for bonus pool index 2 or more — TS `maxAcrossEras` has the same per-era rule for pools 0 and 1 only; no launch game has more.
  - `[low]` `[reject]` (edge) no golden for all-scope bands, hist, weekday, window and combined outcome — beyond the story contract; era cutoff is covered by the all-scope pool checks.
  - `[low]` `[reject]` (edge) two tolerance sources (manifest and sanity check) — the sanity check only bounds the manifest value.
  - `[medium]` `[patch]` (verification-gap) runner exit-code and drift path untested — same root as the runner row; patched there.
  - `[low]` `[patch]` (verification-gap) runner passes when manifest lists no games — same root as the manifest game list row.
  - `[low]` `[reject]` (verification-gap other) no UI reader of `root` and no test of the cache bump — nothing observes either yet.
  - `[low]` `[reject]` (intent) tests call `analyze()` directly, not the Worker/Dexie surface — Worker `ANALYZE` and the `analyses` store are covered by `rpc.test.ts` and `storage.test.ts`; this change adds no new Worker or storage behavior.
  - `[low]` `[reject]` (intent) `parity-fixture.v1.json` is only a manifest — spec decision: draws are not duplicated; golden values stay in the per-game fixtures that the manifest hashes.
  - `[low]` `[reject]` (intent) oracle is an exporter re-implementation, not `engine/` — pre-existing design of the golden masters; only `digital_root` is anchored to `engine/`.
  - `[low]` `[reject]` (intent) stochastic pipelines use exact SplitMix64 reproduction only — the epic allows that option.

### 2026-12-05 — Review pass
- verdicts: 30 findings — high 0, medium 10, low 18, false 2, maybe-false 0
- findings:
  - `[medium]` `[patch]` (blind) manifest tolerance `>= 1` bypasses `Pipe.exact` (`diff = 1`) and `verifyManifest` checks — `Pipe.exact` now records `Infinity`, `Pipe.record` fails on non-finite diffs, and `verifyManifest` uses `tol = 0` with finite bounds validation plus a regression test in `parity.test.ts`.
  - `[medium]` `[patch]` (blind) lossy/order-sensitive `JSON.stringify` in `Pipe.exact` and `Object.is`/`NaN` before `Number.isFinite` in `Pipe.num`/`rel`/`arr` — `Pipe.exact` now uses `node:util` `isDeepStrictEqual` rejecting `undefined`, and `num`/`rel`/`arr` check `Number.isFinite` before `Object.is`.
  - `[low]` `[reject]` (blind) `pValue` uses `num` vs `rel` and `df`/`delay`/`expected` unchecked — all fixture `pValue`s are 0.59–0.99 where hybrid and relative differ negligibly, tail p-values use `rel` in `math.chi2Sf`, `df` is carried as redundant with `size`, and `delay`/`expected` are not in the golden schema.
  - `[medium]` `[defer]` (blind) inflated `df = size - 1` in `eraScope: 'all'` when an older wider era has zero draws (Powerball `era-2002`, `df` 41 vs 38, `pValue` 0.7758 vs 0.6591) — pre-existing in `web/src/engine/analyze.ts:190` before baseline; `<intent-contract>` forbids changing existing `analyze` outputs, so deferred in frontmatter.
  - `[low]` `[reject]` (blind) `root` metric unwired from `generate.ts`, `Dashboard`, `XRay`, and i18n — carried: UI wiring belongs to Stories 7.3 and 7.4 and `<intent-contract>` keeps `generate.ts` on `digit`.
  - `[low]` `[patch]` (blind) exported `digitRoot(n)` uses JS signed remainder and accepts non-integers — `web/src/engine/analyze.ts` now normalizes via `Math.trunc(n)` and non-negative modulo `((((k - 1) % 9) + 9) % 9)` with negative/fractional cases in `engine.test.ts`.
  - `[low]` `[reject]` (blind) `a2` cache tag untested, leaves stale rows, and lives in `GameContext.tsx` — carried: orphan rows and missing cache-bump test were rejected in pass 1; `GameContext.tsx` is the sole caller of `getAnalysis`/`putAnalysis` in `web/src/`.
  - `[low]` `[reject]` (blind) parity slice and archetype gaps (`windows[].observations`, pre-existing band `min`/`max`, `repetition`, all-scope non-pool fields, depth-3/extra archetypes) — carried: `observations`, all-scope non-pool fields, and depth-3/extra archetypes were rejected in pass 1; `repetition` equals checked `bands.repeats.{mean,sd}`.
  - `[low]` `[reject]` (blind) math grid omits `x = 0`, exact `x = df + 2`, small-df deeper tails, `lgamma < 0.1` and `> 198` — `math.ts` is unchanged and the grid already covers both `gammaQ` series/CF branches, reflection `< 0.5`, and exceeds the intent matrix.
  - `[low]` `[patch]` (blind) `verifyManifest` throws uncaught on missing/corrupt fixture, skips `g.slug`, and `Pipe` keeps one label — added per-game `try/catch` and `g.slug` check in `verifyManifest`; single label per pipeline is carried from pass 1.
  - `[medium]` `[patch]` (blind) CI freshness check, runner `rows.length === 0`, `--experimental-strip-types`, `parity-runner.test.ts` stale-hash drift/top-level `mkdtempSync`/`r.error`, and `runMathParity()` collection time — patched `run-parity-ci.ts` (`rows.length === 0`, nullable `failure`) and `parity-runner.test.ts` (`beforeAll`, `r.error`, split stdout/stderr, valid-hash drift test, hash-only tamper test); `git diff --exit-code` is pre-existing and Node flag/`runMathParity()` are carried from pass 1.
  - `[low]` `[reject]` (blind) `CHANGELOG.md` `69 ms` measurement lacks sample size/hardware details — matches the concise Story 7.1 `CHANGELOG.md` convention on line 38 and states a local measurement rather than a statistical claim.
  - `[medium]` `[patch]` (edge) manifest `tolerance >= 1` bypasses `Pipe.exact` (`diff = 1`) — same root as blind finding 1; patched via `Infinity` mismatch diff and `tol = 0` in `verifyManifest`.
  - `[low]` `[patch]` (edge) exported `digitRoot(n)` negative/non-integer divergence — same root as blind finding 6; patched in `analyze.ts` with `Math.trunc` and non-negative modulo.
  - `[low]` `[patch]` (edge) `run-parity-ci.ts` exits 0 on empty thrown error or zero rows — patched `failure: string | null = null` and `if (rows.length === 0) process.exit(1)`.
  - `[low]` `[patch]` (edge) missing `gp` guard after `pools.length` check in `analyze` and `slices.all-scope` — added `if (!gp) return;` guards in `parity-core.ts` so pool-count mismatches do not crash with `TypeError`.
  - `[low]` `[patch]` (edge) missing `a.hist[k]` guard after `hist.keys` check in `slices.structure` — added `const ah = a.hist[k]; if (!ah) continue;` guard in `parity-core.ts`.
  - `[medium]` `[patch]` (edge) `Pipe.rel`/`arr` compare matching `NaN`/`Infinity` via `Object.is` before finiteness check — same root as blind finding 2; moved `Number.isFinite` ahead of `Object.is` in `num`, `rel`, and `arr`.
  - `[medium]` `[patch]` (edge) `Pipe.exact` uses order-sensitive/lossy `JSON.stringify` — same root as blind finding 2; switched to `isDeepStrictEqual` with `actual !== undefined`.
  - `[low]` `[patch]` (edge) uncaught throw in `verifyManifest` on missing/corrupt fixture aborts `runParityAll` — same root as blind finding 10; wrapped per-game verification in `try/catch` returning a failed `ParityRow`.
  - `[low]` `[reject]` (edge) `band_full([])` returns `float('nan')` from `band()` on empty observations — mirrors TS `percentile([]) === NaN` and pre-existing `golden_analyze`; unreachable on non-empty fixture datasets and returning `0.0` would diverge from TS.
  - `[low]` `[reject]` (verification-gap) `ANALYSIS_CACHE_SCHEMA` (`a2`) in `GameProvider` has no test coverage — carried: prior pass rejected "no test of the cache bump" because no UI reader observes `root` yet, and `GameContext.tsx:11,175` is unchanged.
  - `[medium]` `[patch]` (verification-gap) process-level drift test in `parity-runner.test.ts` leaves manifest hash stale and merges stdout/stderr — same root as blind finding 11; updated `parity-runner.test.ts` to update temp manifest SHA-256 for drift, split stdout/stderr, and assert `stderr` contains `br-lotofacil / analyze / pools[0].chi2` without `manifest.sha256`.
  - `[medium]` `[patch]` (verification-gap other) `Pipe.exact` `diff = 1` vs unvalidated `m.tolerance` lets `tolerance >= 1` bypass all exact and SHA-256 checks — same root as blind finding 1; patched via `Infinity` diff and `tol = 0` in `verifyManifest`.
  - `[medium]` `[patch]` (intent) tampered-fixture and drift CLI runner tests do not isolate hash-only tamper vs valid-hash drift or check stderr labels — same root as verification-gap finding 23; patched `parity-runner.test.ts` with isolated valid-hash drift and hash-only tamper subprocess tests checking stderr.
  - `[low]` `[reject]` (intent) `root` slice not wired into Dashboard/XRay/generate/i18n — carried: UI wiring belongs to Stories 7.3 and 7.4 and `<intent-contract>` keeps `generate.ts` on `digit`.
  - `[low]` `[reject]` (intent) `a2` cache invalidation and Worker/Dexie boundary untested for `root` — carried: no new Worker/storage behavior was added and cache-bump test was already rejected.
  - `[false]` `[reject]` (intent) window clamp tested with `100000`/`all.observations + 500` instead of `window: 100` on `< 100` draws — `analyze.ts:275` uses `Math.min(params.window, nObs)` uniformly for any `window > nObs`, so the exact same clamping branch is exercised.
  - `[false]` `[reject]` (intent) `math.chi2Sf` uses `Pipe.rel` instead of hybrid `|a - e| / max(1, |e|)` — intentional tightening from pass 1 using the single manifest `1e-9` tolerance so tiny tail survival probabilities cannot pass trivially.
  - `[low]` `[reject]` (intent) math grid adds extra small `df`/`< 0.5` points and `df` unchecked in `analyze`/`slices.all-scope` — carried: unchecked `df` is redundant with `size`, and the extra math points are strictly stronger than the minimum matrix.

## Design Notes

`all`-scope analysis sizes arrays to the largest era and spreads each draw's expected count over its own era's range (`d / eraSize` for offsets inside that range). Python mirrors that rule independently. The `parity-fixture.v1.json` manifest holds hashes and the math grid, not a second copy of the draws.

## Verification

**Commands:**
- `cd web && npx tsc --noEmit -p tsconfig.json` -- expected: exit 0
- `cd web && npx vitest run` -- expected: all tests pass
- `cd web && npm run parity` -- expected: exit 0
- `cd web && npm run build && npm run build:project-site` -- expected: 56 routes each, `verify-dist` passes
- `python3 scripts/check_no_pii.py` -- expected: exit 0
- `grep -rn "from '.*engine" web/src/ui | grep -v "import type"` -- expected: no match

## Auto Run Result

Status: done

**Summary:** Follow-up review pass on Story 7.2 hardened the shared Python-vs-TS parity comparator, CI runner, `digitRoot` helper, and process-level runner tests without changing any existing `analyze` numerics or fixtures.
- `web/tests/parity-core.ts`: `Pipe.exact` now records `Infinity` on mismatch and uses `node:util` `isDeepStrictEqual` (rejecting `undefined`); `Pipe.record` fails on any non-finite diff; `Pipe.num`/`rel`/`arr` reject non-finite values before `Object.is`; `verifyManifest` runs at `tol = 0` with finite tolerance bounds, checks `g.slug`, and catches per-fixture read/parse errors as failed `ParityRow`s; guarded pool and histogram loops after length/key checks.
- `web/scripts/run-parity-ci.ts`: uses nullable `failure` and exits 1 if `rows.length === 0`.
- `web/src/engine/analyze.ts`: `digitRoot(n)` truncates and uses non-negative modulo (`0..9`) to match Python `digital_root` on negative/non-integer inputs while keeping all non-negative integers unchanged.
- `web/tests/parity-runner.test.ts`, `web/tests/parity.test.ts`, `web/tests/engine.test.ts`: isolated valid-hash golden drift and hash-only tamper CLI subprocess tests (checking `stderr` separately and `r.error`, with temp dir in `beforeAll`), added a `tolerance: 1` manifest tamper test, and added negative/fractional `digitRoot` unit cases.

**Files changed (since baseline):**
- `web/src/engine/analyze.ts`: `digitRoot` (with truncation and non-negative modulo), `root` metric, band and histogram.
- `web/src/ui/GameContext.tsx`: `a2` analysis cache variant schema prefix.
- `scripts/export_web_data.py`: `golden_slices`, `golden_math`, manifest writer.
- `web/tests/fixtures/*.json`, `web/tests/fixtures/parity-fixture.v1.json`: regenerated goldens (`golden.slices`) and versioned manifest.
- `web/tests/parity-core.ts`, `web/tests/parity.test.ts`, `web/tests/parity-runner.test.ts`: shared comparator (`isDeepStrictEqual`, finiteness/tolerance hardening, per-game manifest error handling), vitest wrapper, and isolated process-level drift/tamper tests.
- `web/scripts/run-parity-ci.ts`, `web/package.json`, `web/tsconfig.json`, `.github/workflows/ci.yml`: CI parity runner (empty-result/error guards), `npm run parity`, CI step.
- `web/tests/engine.test.ts`: digital root (including negative/fractional), root band on three archetypes, window clamp, dense co-occurrence.
- `CHANGELOG.md`: `[Unreleased]` entry.

**Review findings breakdown (follow-up pass):** 30 findings — 0 high, 10 medium, 18 low, 2 false, 0 maybe-false.
- Patched (8 grouped entries: 0 high, 3 medium, 5 low):
  - `[medium]` manifest `tolerance >= 1` bypassing `Pipe.exact` / `verifyManifest` checks (`parity-core.ts`, `parity.test.ts`).
  - `[medium]` `Pipe.exact` order-sensitive/lossy `JSON.stringify` and `Pipe.num`/`rel`/`arr` non-finite `Object.is` (`parity-core.ts`).
  - `[medium]` `parity-runner.test.ts` stale-hash drift test, merged stdout/stderr, missing hash-only tamper CLI test, top-level `mkdtempSync`, and dropped `r.error` (`parity-runner.test.ts`).
  - `[low]` exported `digitRoot(n)` signed remainder / non-integer behavior (`analyze.ts`, `engine.test.ts`).
  - `[low]` `run-parity-ci.ts` falsy empty failure string and zero-row exit 0 (`run-parity-ci.ts`).
  - `[low]` missing `gp` guard after `pools.length` check in `analyze` and `slices.all-scope` (`parity-core.ts`).
  - `[low]` missing `a.hist[k]` guard after `hist.keys` check in `slices.structure` (`parity-core.ts`).
  - `[low]` uncaught per-fixture read/parse throw and unchecked `g.slug` in `verifyManifest` (`parity-core.ts`).
- Deferred (1 entry: 1 medium): pre-existing `df = size - 1` in `eraScope: 'all'` (`web/src/engine/analyze.ts:190`, mirrored in `scripts/export_web_data.py:632`) when an older wider era has zero draws.
- Rejected (13 findings: 11 low, 2 false): 7 carried from pass 1 (`root` UI/i18n wiring [blind, intent], `a2` cache-bump test & orphan rows [blind, verification-gap, intent], slice/archetype scope gaps [blind], unchecked `df` & extra math grid [intent]), 4 other low rejected (`pValue` `num` vs `rel` on 0.59–0.99 fixtures, math grid deep-tail points beyond contract, `CHANGELOG.md` 69 ms style, `band_full([])` matching TS `percentile([]) === NaN`), and 2 false (`window > nObs` clamping branch equivalence, intentional `Pipe.rel` on `math.chi2Sf`).

**Follow-up review recommendation:** `false`. Follow-up pass patched 0 high, 3 medium, and 5 low grouped entries (0 high → converged).

**Verification:**
- `cd web && npx tsc --noEmit -p tsconfig.json`: exit 0.
- `cd web && npx vitest run`: 17 test files, 483 tests passed.
- `cd web && npm run parity`: 59 pipelines match Python within tolerance (worst diff `2.92e-14` vs `1e-9`).
- `cd web && npm run build`: 56 routes, `verify-dist` passed (2.03 MB, base `/`).
- `cd web && npm run build:project-site`: 56 routes, `verify-dist` passed (2.04 MB, base `/p4lottery/`).
- `python3 scripts/check_no_pii.py`: passed.
- `grep -rn "from '.*engine" web/src/ui | grep -v "import type"`: no match.
- `python3 scripts/export_web_data.py --out <scratch>`: `web/tests/fixtures` byte-identical.

**Residual risks:**
- Pre-existing `df = size - 1` in `eraScope: 'all'` (`web/src/engine/analyze.ts:190`) shifts Powerball all-scope bonus `pValue` when an older wider era has zero draws; tracked in `deferred` because Story 7.2 forbids changing existing `analyze` outputs.
- `parity-runner.test.ts` runs `node --experimental-strip-types` locally; CI Node 22.x behaviour is validated on push in the `web-edition` workflow.
- Older-tag Dexie analysis rows stay in IndexedDB until the next dataset revision bump.

## Criteria from epics.md

As a data-minded user comparing web results against `./p4lottery` CLI/Desktop,
I want mathematically exact uniformity tests, delay Z-scores, cycle tracking, co-occurrence tables, and regional slices that match Python outputs,
So that I can trust every metric across any lottery archetype without silent numerical drift.

**Acceptance Criteria:**
- **Given** a loaded draw archive (`DrawOutcome[]`/`pools[][]`) and `DrawRulesV1` for any supported game
- **When** `ANALYZE` runs in the Worker (cached in Dexie's `analyses` store keyed by `(gameSlug, datasetRevision)` and invalidated on revision bumps per `AD-7`)
- **Then** it computes exact upper-tail $\chi^2$ p-values (Lanczos `lnGamma` + regularized incomplete gamma), per-number delay/gap Z-scores, p10–p90 bands, 5-bucket cycle-stage fresh-share, depth-capped co-occurrence tables (pairs/triples/quads), and regional slices (US `matrixEras[]` cutoff defaulting to `eraScope: 'active'`, EU day-of-week splits & `20/50/100/All` rolling windows, Asia AC value/span/digit-root sums)
- **And** `vitest` and `web/scripts/run-parity-ci.ts` assert `<= 1e-9` golden-master parity against Python `parity-fixture.v1.json` across `br/mega-sena`, `br/lotofacil`, `us/powerball`, and `br/lotomania` for deterministic pipelines (`ANALYZE`, `RANK`, `EVER_WON`, deterministic `BACKTEST`, and `BigInt`/log-gamma hypergeometric odds), while stochastic pipelines (`GENERATE`, `MONTE_CARLO`) validate parity via a shared deterministic `SplitMix64` PRNG or bounded statistical convergence tolerances (`AD-3`).
