---
ticket: 3
status: done
title: 'Story 6.3: Pre-lock live feed probe, monotonic draw archive and first-class CSV/JSON import'
type: 'feature'
created: '2026-12-04'
operator_actions:
  - "Push main to GitHub so the updated Web Edition - Data Sync workflow is on the default branch."
  - "Run the Web Edition - Data Sync workflow once from the Actions tab (workflow_dispatch) to execute the pre-lock probe on a GitHub-hosted runner."
  - "Open the run's step summary or feed-probe-report.json on the data branch and confirm us/powerball and us/mega-millions report LOCKED_AUTOMATED from the runner IP."
  - "If a locked feed reports MANUAL_IMPORT_ONLY (WAF block) on the runner, set its lock to false in web/data-feeds.json and commit."
  - "Confirm the run created the orphan data branch with one commit and that the chained Pages deploy finished."
baseline_revision: 'cdedf13e69923d3ddc6d6abc828d317faa258f28'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/_bmad-output/initiative-lottery-engine/archive-v6/epic-6-context.md'
  - '{project-root}/_bmad-output/initiative-lottery-engine/web-pwa-contracts/web-pwa-contracts.md'
warnings: [oversized]
deferred:
  - summary: >-
      Per-row import errors are English strings shown inside localized Settings UI.
    evidence: |-
      importers.ts builds row errors as English text ("line 4: invalid date") since before Story 6.3; ImportOutcome.errors passes them through. Localizing needs error codes with parameters.
    location: >-
      web/src/storage/importers.ts
    severity: low
  - summary: >-
      settings.importOk, importHelp and importOverride exist only in en-US; the other 4 locales fall back to English.
    evidence: |-
      Baseline pt-BR settings section held only importFile and importTitle; the gap predates Story 6.3.
    location: >-
      web/src/i18n/locales/pt-BR.json
    severity: low
  - summary: >-
      Imported files with duplicate contest ids keep both records; checkDuplicates only warns.
    evidence: |-
      checkDuplicates in importers.ts pushes an error but leaves the record in parsed.records; behavior predates Story 6.3.
    location: >-
      web/src/storage/importers.ts
    severity: low
  - summary: >-
      loadGame swallows acceptSnapshot errors (pack or backend failure) as if the feed were offline.
    evidence: |-
      The try block wraps fetchDraws and acceptSnapshot together; the same structure existed inline in GameContext before Story 6.3.
    location: >-
      web/src/storage/index.ts (loadGame)
    severity: low
  - summary: >-
      parseJson rejects valid JSON files starting with a UTF-8 BOM even though parseDrawFile routes them to parseJson.
    evidence: |-
      parseDrawFile uses trimStart() (which strips U+FEFF) to detect JSON, while parseJson calls JSON.parse(text) without stripping a leading BOM; parseCsv already strips it. Pre-existing in importers.ts.
    location: >-
      web/src/storage/importers.ts:157-164
    severity: low
  - summary: >-
      Importing an older draw history whose lastContestId is below the bundled snapshot is overwritten on reload by loadGame.
    evidence: |-
      GameContext.importText calls setReload after acceptSnapshot(..., 'import', { override: true }); the reload effect invokes loadGame, and acceptSnapshot accepts the bundled official snapshot whenever incomingLast > stored.lastContestId. Pre-existing in GameContext and acceptSnapshot.
    location: >-
      web/src/ui/GameContext.tsx:222-228
    severity: medium
---

<intent-contract>

## Intent

**Problem:** The data pipeline exists but misses the Story 6.3 contract: `probe-feeds.mjs` writes an ad-hoc report (`{schema, feeds[{ok,wafBlocked}]}`), not `FeedProbeReportV1` (no verdict, latency, WAF/timeout signature, freshness); `data-feeds.json` lists only 3 of the 10 adapters; synced snapshots carry no `freshness`/`integrity` metadata and a CI run re-seeds from the older bundled snapshot, so a feed rollback can lower the data branch's last contest id. In the browser, `GameContext` (UI) calls `fetchDraws` and `parseDrawFile` itself, so `storage/` is not the sole loader, and the import has no file-size or row bound and shows only the first parser error.

**Approach:** Upgrade the probe to emit `FeedProbeReportV1` with a pure, tested verdict rule over candidate endpoints for all 10 adapters; drive sync from `verdict === 'LOCKED_AUTOMATED'`; stamp `freshness`/`integrity` on snapshots and seed sync from the previous data-branch snapshot when it is newer (monotonic). Move draw loading and file import into `P4Storage` (`loadGame`, `importDrawFile` with byte and row bounds and stable error codes), and render localized, listed validation feedback in Settings.

## Boundaries & Constraints

**Always:** `<cc>/<game>` canonical keys; `toUrlSlug()` for file names; probe and sync never throw on network errors (one bad feed never fails the run); report JSON matches the `FeedProbeReportV1` field set in `web-pwa-contracts.md` §5.2 exactly (no extra keys); snapshots keep the compact wire `draws` (`[id, date, outcomes[], attrs?]`) — only `freshness` and `integrity` objects are added beside it; the monotonic guard stays in `acceptSnapshot`; user import is the explicit override (`override: true`); new UI strings in all 5 locale bundles with identical placeholders; generic data only; `python3 scripts/check_no_pii.py` passes; preserve line endings of edited files; existing web tests, `tsc --noEmit` and the 56-route build stay green.

**Never:** No new npm dependency; no change to Dexie schema version or store list; no browser fetch from GitHub Releases or the `data` branch; no Caixa or EU feed set to `lock: true` (contest-id reconciliation is not done); no `git push`, no workflow dispatch from the agent; no edits to `sprint-status.yaml`; no new CLI.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Locked healthy feed | `lock:true`, HTTP 200, parsable body, latest draw 1 day old, cadence 3 | `verdict: LOCKED_AUTOMATED`, `parseValid: true`, `latestDrawDate` set | — |
| WAF block | HTTP 403, or HTTP 4xx/2xx body with Akamai/Cloudflare/captcha marker | `wafBlocked: true`, `wafSignature` e.g. `akamai-403`/`http-403`, `verdict: MANUAL_IMPORT_ONLY` | — |
| Timeout | fetch aborts | `httpStatus: null`, `wafSignature: 'timeout'`, `verdict: DEGRADED` | caught |
| Probe-only feed | `lock:false`, healthy | `verdict: MANUAL_IMPORT_ONLY`, note says probe only | — |
| Locked but stale | `lock:true`, healthy, latest draw older than `3 × cadenceDays` | `verdict: DEGRADED`, note `stale` | — |
| Bad payload | HTTP 200, unparsable / empty | `parseValid: false`, `verdict: DEGRADED` | — |
| Sync rollback | previous data-branch snapshot last id 2060, bundled 2052, feed returns nothing new | output keeps 2060 draws (base = newer snapshot) | — |
| Import too large | file > `MAX_IMPORT_BYTES` (5 MiB) | `{ok:false, code:'TOO_LARGE'}`; file not read in Settings | localized message |
| Import too many rows | > `MAX_IMPORT_ROWS` (50 000) non-empty lines / items | `{ok:false, code:'TOO_MANY_ROWS'}` | localized message |
| Import partial | 10 rows, 2 invalid | stores 8, `{ok:true, n:8, rejected:2, errors:[…]}`; UI lists up to 5 errors + "and N more" | — |
| Import nothing valid | all rows invalid / empty file | `{ok:false, code:'NO_DRAWS', errors:[…]}` | localized message + list |

</intent-contract>

## Code Map

- `web/scripts/feeds-lib.mjs` (+ `feeds-lib.d.mts`) -- pure helpers: `classifyProbe` (l.6, returns `{ok,wafBlocked}`; replace with contract result), `sodaRow`, `mergeDraws` (monotonic append, assigns `lastId+1`), `isStale(lastDate, cadenceDays, now)` (3× cadence). Add: `wafSignature`, `parseProbeBody(adapter, body)`, `probeVerdict`, `buildProbeReport`, `snapshotMeta`, `pickBase`.
- `web/scripts/probe-feeds.mjs` -- fetch loop; body sliced to 4000 chars (breaks Caixa JSON; raise to 200 000); writes `{schema:'p4lottery.feed-probe'}`. Rewrite to `FeedProbeReportV1`, latency via `performance.now()`, optional markdown table to `$GITHUB_STEP_SUMMARY`, console grouped by jurisdiction.
- `web/scripts/sync-draws.mjs` -- reads `report.feeds` + `probe.ok`; switch to `report.endpoints` + `verdict`; add optional 3rd arg `<previous-dir>`; stamp `freshness`/`integrity` on every snapshot it writes; only SODA adapters fetch rows.
- `web/data-feeds.json` -- 3 feeds; expand to 10 with `provider`, `adapter`, `url`, `cadenceDays`, `lock`. Caixa: `https://servicebus2.caixa.gov.br/portaldeloterias/api/<megasena|lotofacil|quina|lotomania|duplasena|diadesorte|maismilionaria>` (JSON: `numero`, `dataApuracao` `DD/MM/YYYY`), `lock:false`. EuroMillions: UK operator CSV `https://www.national-lottery.co.uk/results/euromillions/draw-history/csv` (`DrawDate` `DD-Mon-YYYY`, `DrawNumber`), adapter `csv-draw-history`, `lock:false`.
- `.github/workflows/web-data-sync.yml` -- order today: export → probe → sync → clone prev + compare + force-push. Move the previous-branch clone before sync, pass it as `<previous-dir>`, compare with `jq 'del(.generatedAt, .freshness.lastSyncedAt)'`.
- `web/src/storage/index.ts:105-138` -- `acceptSnapshot` (guard). Add `loadGame(rules)` (fetch via `loader.fetchDraws`, accept, return `{game, rejected?}`) and `importDrawFile(rules, text, filename, byteSize?)`; export `MAX_IMPORT_BYTES`, `MAX_IMPORT_ROWS`, `ImportOutcome`.
- `web/src/storage/loader.ts:18-28` -- `DrawFeed` type: add optional `freshness`/`integrity`.
- `web/src/storage/importers.ts` -- `parseCsv`/`parseJson`/`parseDrawFile`; per-row English error strings (keep as detail).
- `web/src/ui/GameContext.tsx:126-145,231-243` -- inline fetch+accept and `importText`; replace with `storage.loadGame` / `storage.importDrawFile`; widen `importText` result to `ImportOutcome`.
- `web/src/ui/views/Settings.tsx:20-31,72-83` -- `onFile` and feedback; add size pre-check from `File.size`, code→`settings.importError.*`, `<ul>` of first 5 errors, rejected count.
- `web/src/ui/App.tsx:133-145,224-225,407-420` -- freshness pill (`fresh.lastSynced` = `Last Synced: Draw #{{id}} ({{date}})`) and stale banner with `?view=settings` CTA already meet AC 3; read-only.
- `web/tests/feeds.test.ts`, `web/tests/storage.test.ts` -- existing patterns (`fake-indexeddb/auto`, `loadFixture('br-mega-sena')`, `spawnSync` offline sync run that passes `{feeds:[…]}` — update to `endpoints`).

## Tasks & Acceptance

**Execution:**
- `web/scripts/feeds-lib.mjs` + `feeds-lib.d.mts` -- add the pure helpers above; `probeVerdict({lock, httpStatus, wafBlocked, parseValid, latestDrawDate, cadenceDays, now})` implements the matrix (order: WAF → `MANUAL_IMPORT_ONLY`; not 2xx or not parsable → `DEGRADED`; `!lock` → `MANUAL_IMPORT_ONLY`; stale → `DEGRADED`; else `LOCKED_AUTOMATED`); `buildProbeReport` fills `schemaVersion:'feed-probe-report.v1'`, `runId`, `runnerOs`, `summary`; `snapshotMeta(snapshot, cadenceDays, lastSyncedAt)` returns `freshness` + `integrity` (`sha256` of `JSON.stringify(draws)` via `node:crypto`, strict-ascending check, min/max, gap count); `pickBase(bundled, previous)` returns the snapshot with the higher last contest id (previous wins ties).
- `web/scripts/probe-feeds.mjs` -- rewrite on the helpers; never exits non-zero for feed failures.
- `web/scripts/sync-draws.mjs` -- verdict gate, previous-dir base, metadata stamp for every snapshot written (keep previous `lastSyncedAt` when no draw was added).
- `web/data-feeds.json` -- 10 entries, one per launch adapter.
- `.github/workflows/web-data-sync.yml` -- reorder as in Code Map.
- `web/src/storage/index.ts`, `loader.ts` -- `loadGame`, `importDrawFile` with bounds and codes `TOO_LARGE | TOO_MANY_ROWS | NO_DRAWS | STALE_CONTEST`.
- `web/src/ui/GameContext.tsx`, `web/src/ui/views/Settings.tsx` -- use the facade; localized feedback list.
- `web/src/i18n/locales/{en-US,pt-BR,es,fr,de}.json` -- `settings.importError.{TOO_LARGE,TOO_MANY_ROWS,NO_DRAWS,STALE_CONTEST,NOT_READY}`, `settings.importRejected`, `settings.importMore`.
- `web/tests/feeds.test.ts` -- matrix rows for `probeVerdict`/`wafSignature`/`parseProbeBody` (SODA, Caixa JSON, CSV); report shape has exactly the contract keys; `data-feeds.json` covers all 10 registered slugs and only SODA feeds are locked; `snapshotMeta` on a Powerball and a Mega-Sena snapshot (sha256 hex 64, monotonic, gaps); `pickBase` rollback row; offline sync run with `endpoints` + previous dir keeps the newer snapshot and writes `freshness`/`integrity`.
- `web/tests/storage.test.ts` -- `importDrawFile` rows: too large, too many rows, partial, nothing valid, across Mega-Sena, Lotofácil (CSV), Powerball (JSON); `loadGame` with stubbed `fetch` (accept, stale reject); a source scan: no file under `src/ui/` references `fetchDraws`, `parseDrawFile`, `parseCsv`, `parseJson` or `fetch(`.
- `CHANGELOG.md` -- `[Unreleased]` entry.

**Acceptance Criteria:**
- Given `data-feeds.json`, when `node scripts/probe-feeds.mjs out.json` runs (online or offline), then it exits 0 and `out.json` is a `FeedProbeReportV1` with one endpoint per configured feed covering all 10 adapters, each with `httpStatus`, `wafBlocked`/`wafSignature`, `latestDrawDate` and a `verdict`.
- Given a probe report, when `sync-draws.mjs` runs, then only `LOCKED_AUTOMATED` feeds are fetched, no snapshot's last contest id is lower than the previous data-branch snapshot, and each written snapshot carries `freshness` and `integrity`.
- Given the Settings view, when the user picks an over-size, invalid or partly invalid file, then the outcome is shown as a localized message with the listed row errors, and valid draws are stored through `P4Storage` only.
- Given `web/`, when `npx tsc --noEmit -p tsconfig.json`, `npx vitest run` and `npm run build` run, then all pass with 56 routes.

## Spec Change Log

## Review Triage Log

### 2026-12-04 — Review pass
- verdicts: 42 findings — high 0, medium 6, low 31, false 5, maybe-false 0
- findings:
  - `[medium]` `[patch]` (blind) a failed clone of the data branch reads as "no branch yet", so sync re-seeds from older bundled data and the force-push can roll back contests — clone step now uses `set -euo pipefail` + `git ls-remote --exit-code`; a missing branch (exit 2) is the only fallback, any other failure stops the job.
  - `[low]` `[reject]` (blind) `pickBase` lets the previous snapshot win ties, so a correction to an old bundled draw never ships — the tie rule is a spec decision (Tasks, `pickBase`); fixing it means editing this spec, and corrections without a new contest are rare.
  - `[low]` `[reject]` (blind) `freshness`/`integrity` are written but nothing reads them — no named user harm: the pill reads the stored game, and snapshots fed back to sync are produced by `mergeDraws`, monotonic by construction; a consumer is future work.
  - `[low]` `[patch]` (blind) `loadGame` returns an unused `feedReached` — field and its test assertions deleted.
  - `[low]` `[patch]` (blind) `STALE_CONTEST` is documented as an import outcome but `override: true` makes it unreachable — CHANGELOG now lists only `TOO_LARGE`, `TOO_MANY_ROWS`, `NO_DRAWS`; defensive mapping kept.
  - `[low]` `[patch]` (blind) the row bound counts the CSV header, so header + 50,000 draws is rejected — pre-count removed; the bound now applies to `parsed.rows` (data rows); test covers 50,000 accepted / 50,001 rejected.
  - `[low]` `[patch]` (blind) "1 rows were rejected" — `settings.importRejected` rephrased plural-neutrally ("Rejected rows: {{n}}") in 5 locales.
  - `[low]` `[defer]` (blind) per-row import errors stay English in localized UI — pre-existing parser behavior; deferred.
  - `[low]` `[defer]` (blind) `importOk`/`importHelp`/`importOverride` exist only in en-US — pre-existing (baseline pt-BR lacks them); deferred.
  - `[low]` `[reject]` (blind) `rejected` count can differ from the error list (duplicate-id warnings) — needs duplicate ids in an import; aligning needs dedupe logic, more than a direct fix.
  - `[low]` `[patch]` (blind) `toIsoDate` accepts impossible dates and a NaN age is never stale — `toIsoDate` now round-trips through `Date.UTC`; `isStale` returns true for an unparsable date; tests added.
  - `[low]` `[reject]` (blind) WAF markers miss 503 challenge pages — Design Notes scope markers to 2xx/4xx; current Caixa/SODA blocks answer 403; adding 5xx scanning reverses a spec decision.
  - `[false]` `[reject]` (blind) `lastSyncedAt` keeps the old value when nothing changed — the data branch is pushed only on change, so the persisted value equals the last push either way; the spec mandates it.
  - `[low]` `[reject]` (blind) probe reads the whole body before slicing — endpoints return small latest-result payloads; streaming adds a reader loop.
  - `[medium]` `[patch]` (blind) untested paths: LOCKED fetch path, NOT_READY, Settings rendering, workflow — same root as the verification-gap rows; see those patches.
  - `[low]` `[patch]` (edge) SODA non-date `draw_date` → NaN → never stale — same root as the `toIsoDate`/`isStale` patch.
  - `[low]` `[patch]` (edge) `toIsoDate` ISO branch accepts `2026-13-45` — same patch.
  - `[low]` `[patch]` (edge) `toIsoDate` accepts `31/02/2026` — same patch.
  - `[medium]` `[patch]` (edge) clone failure bypasses the monotonic base — same as the first blind row.
  - `[low]` `[reject]` (edge) a corrupt previous snapshot silently falls back to bundled — previous files are written by this script and the clone now fails loudly; adding a corrupt-file branch guards an unshown state.
  - `[low]` `[reject]` (edge) pickBase tie — same as the blind row.
  - `[low]` `[reject]` (edge) a non-monotonic snapshot is still written — snapshots come from the sorted export and `mergeDraws`; a guard would cover an unshown state.
  - `[low]` `[patch]` (edge) `lastContestId` assumes sorted draws — now returns the max contest id.
  - `[low]` `[patch]` (edge) without `<data-dir>` sync rewrites committed `public/data` snapshots — `<report.json>` and `<data-dir>` are now required (usage, exit 2); test added.
  - `[false]` `[reject]` (edge) missing `cadenceDays` writes NaN — `feeds.test.ts` requires every feed entry to carry numeric `cadenceDays`.
  - `[low]` `[reject]` (edge) large body buffered — same as the blind row.
  - `[low]` `[reject]` (edge) a 200,000-char cut can leave a partial last CSV row — operator payloads are far below the cap; a truncation branch adds code for an unshown case.
  - `[low]` `[reject]` (edge) quoted commas in the operator CSV — date and number columns carry no commas; a quote-aware splitter is more than a direct fix.
  - `[low]` `[patch]` (edge) header counted in the row bound — same as the blind row.
  - `[low]` `[defer]` (edge) duplicate contest ids are stored — pre-existing `checkDuplicates` behavior; deferred.
  - `[low]` `[defer]` (edge) `loadGame` swallows `acceptSnapshot` errors — same structure existed inline in `GameContext`; deferred.
  - `[low]` `[reject]` (edge) error list without a heading when only warnings exist — needs duplicate-only warnings; a heading adds a locale key in 5 bundles.
  - `[low]` `[patch]` (edge claim) `STALE_CONTEST` claim — same as the blind row.
  - `[medium]` `[patch]` (edge claim) monotonic guarantee broken by clone failure — same as the first blind row.
  - `[low]` `[patch]` (edge claim) 50,000-row claim — same as the blind row.
  - `[medium]` `[patch]` (verification-gap) the `LOCKED_AUTOMATED` fetch gate and stamp rule never run in tests — extracted `shouldFetch(feed, endpoints)` and `stampSnapshot(...)` into `feeds-lib.mjs`; tests cover locked+LOCKED → fetch, MANUAL/DEGRADED/missing → no fetch, and both stamp branches.
  - `[low]` `[patch]` (verification-gap) `ImportOutcome` → visible message mapping is untested — extracted `importFeedback(outcome, t, fmt)` in `Settings.tsx`; tests cover all 5 codes and success with `createI18n('en-US')`, no raw keys.
  - `[medium]` `[patch]` (verification-gap other) clone failure rollback — same as the first blind row.
  - `[low]` `[patch]` (intent) the pre-lock probe must run on a GitHub Actions runner, which the agent cannot do — finalized as `awaiting-operator` with `operator_actions`; the local probe run (10 endpoints, exit 0) is recorded as non-runner evidence.
  - `[false]` `[reject]` (intent) the probe can only demote feeds; locks stay static — the epic asks that only non-WAF-blocked feeds sync, which the verdict gate enforces; promoting Caixa/EU needs contest-id reconciliation (Boundaries: Never).
  - `[false]` `[reject]` (intent) new metadata does not reach the header — the pill already shows `Last Synced: Draw #N (YYYY-MM-DD)` from the stored game and the stale banner links to `?view=settings` (Story 6.2).
  - `[false]` `[reject]` (intent) pre-existing parts (orphan push, `workflow_dispatch`, Dexie stores, `persist()`) were not re-checked — unchanged code with existing tests (`storage.test.ts` dexie/memory, `feeds.test.ts`); not a defect.

### 2026-12-05 — Review pass
- verdicts: 48 findings — high 0, medium 13, low 29, false 6, maybe-false 0
- findings:
  - `[false]` `[reject]` (blind) workflow change detection ignores `feed-probe-report.json` and deleted draw files — workflow intentionally pushes and chains Pages deploy only when a draw snapshot changes (workflow header comment, pre-existing loop), and `export_web_data.py` emits all 10 adapters on every run.
  - `[low]` `[patch]` (blind) `git ls-remote --heads "$GH_REPO_URL" data` matches suffix branches like `backup/data` — changed refspec to `refs/heads/data` in `.github/workflows/web-data-sync.yml:53`.
  - `[medium]` `[patch]` (blind) `sodaRow` and `parseProbeBody` do not validate `draw_date` — `sodaRow` now validates `draw_date` via `toIsoDate` and `parseProbeBody` reuses its validated date; tests added.
  - `[low]` `[reject]` (blind) `wafSignature` scans CDN-branded 4xx bodies and 2xx CSV/XML bodies — 4xx marker scanning is required by the intent I/O matrix; 2xx CSV/XML draw payloads do not contain WAF vendor tokens in everyday use and format-specific exemptions risk missing HTML block pages.
  - `[low]` `[patch]` (blind) `snapshotMeta` spreads `ids` into `Math.min`/`Math.max`, uses `draws.at(-1)` for latest draw, and marks single invalid IDs monotonic — replaced with a single loop tracking min, max, max-ID draw, and positive-integer monotonicity; tests added.
  - `[low]` `[reject]` (blind) `parseProbeBody` omits Caixa `listaDezenas`, CSV quoted commas, and reordered XML tags — Caixa `numero` + `dataApuracao` matches the spec contract and existing tests; CSV quoted commas is carried reject; XML tag reordering is unobserved on the live UK feed and adds regex complexity.
  - `[low]` `[patch]` (blind) `isStale` accepts calendar rollover dates (`2026-02-30`) — `isStale` now validates `lastDate` via `toIsoDate`; test added.
  - `[low]` `[patch]` (blind) `probe-feeds.mjs` lacks `mkdirSync` for nested output paths (also notes parallel Caixa probes, body buffering, Markdown escaping) — added `mkdirSync(dirname(out), { recursive: true })` before `writeFileSync`; body buffering/truncation is carried, Markdown fields are static internal templates, and Caixa rate-limiting is unshown.
  - `[low]` `[patch]` (blind) `sync-draws.mjs` appends `?$limit=...` without checking existing query params (also notes non-monotonic write, invalid report, `lastSyncedAt`) — `fetchRows` now checks `f.url.includes('?')`; non-monotonic write and `lastSyncedAt` are carried, and invalid reports log `verdict=none` per feed.
  - `[medium]` `[patch]` (blind) `MAX_IMPORT_ROWS` is enforced only after full parsing — added internal `parseDrawFileBounded` short-circuiting before the per-row loop (zero public surface added) and replaced O(N²) `errors.some` in `parseJson` with O(1) `errors.length` check; test added.
  - `[low]` `[defer]` (blind) unlocalized English parser errors leak into localized UI and `STALE_CONTEST` is unreachable — carried: pre-existing parser English strings already deferred in prior pass; defensive `STALE_CONTEST` mapping kept per prior pass.
  - `[low]` `[reject]` (blind) `loadGame` ignores `freshness`/`integrity` metadata and swallows fetch failures — carried: unread metadata rejected and error swallowing deferred in prior pass; no client-side game switcher exists so `AbortSignal` is N/A.
  - `[low]` `[patch]` (blind) `Settings.tsx` file import lacks input reset, error handling, single `errorPreview` call, and live region on partial rejections — reset `e.currentTarget.value = ''`, wrapped `onFile` in `try/catch`, computed `preview` once, and added `role={failure ? undefined : 'status'}` on `import-errors` (game-switch cleanup is N/A on static per-game pages).
  - `[medium]` `[patch]` (blind) broken offline-fallback test, missing `probe-feeds`/`sync-draws`/`Settings`/locale tests, uncleaned temp dirs — fixed `loadGame` fallback test, added offline subprocess tests for `probe-feeds.mjs` and `sync-draws.mjs` (`LOCKED_AUTOMATED` add + 503), added `importSelectedFile` and 5-locale `importFeedback` tests, and cleaned up temp dirs in `finally`.
  - `[low]` `[patch]` (edge) `git ls-remote --heads "$GH_REPO_URL" data` matches `feature/data` — same root as blind #2 (`refs/heads/data`).
  - `[low]` `[patch]` (edge) `toIsoDate` matches `YYYY-MM-DD` with trailing digits/text — anchored ISO branch with `(?:$|[T\s])`; test added.
  - `[low]` `[patch]` (edge) `posInt(true)` coerces boolean `true` to `1` — `posInt` now rejects non-number/non-string and blank strings; test added.
  - `[medium]` `[patch]` (edge) SODA row with non-ISO `draw_date` passes `parseProbeBody` and poisons `mergeDraws` — same root as blind #3.
  - `[medium]` `[patch]` (edge) Mega Millions SODA row with null/blank `mega_ball` coerces to `[0]` — `sodaRow` now rejects null/blank/`< 1` `mega_ball`; tests added.
  - `[low]` `[reject]` (edge) XML draw-results with reordered `<draw-date>` / `<draw-number>` or intervening tags — same root as blind #6; unobserved on live feed and adds regex complexity.
  - `[low]` `[patch]` (edge) `probeVerdict` called with `httpStatus: NaN` bypasses `< 200 || >= 300` — changed to `!(httpStatus >= 200 && httpStatus < 300)`; test added.
  - `[false]` `[reject]` (edge) `isStale` with `NaN`/non-positive `cadenceDays` or `NaN` `now` — `feeds.test.ts` enforces numeric `cadenceDays > 0` for all feeds and callers pass `Date.now()` or omit `now`; unreachable.
  - `[low]` `[patch]` (edge) `snapshotMeta` spreads `ids` into `Math.min`/`Math.max` — same root as blind #5.
  - `[low]` `[patch]` (edge) `snapshotMeta` single `NaN`/non-positive contestId or unsorted `draws` — same root as blind #5.
  - `[false]` `[reject]` (edge) `pickBase` with truthy non-array `draws` — `readSnap` requires `Array.isArray(s.draws)` before calling `pickBase`; unreachable.
  - `[low]` `[reject]` (edge) `probe-feeds.mjs` unbounded `res.text()` read — carried: endpoints return small latest-result payloads; streaming adds a reader loop.
  - `[low]` `[patch]` (edge) `probe-feeds.mjs` fails with `ENOENT` on missing parent directory — same root as blind #8 (`mkdirSync`).
  - `[low]` `[reject]` (edge) `sync-draws.mjs` corrupt previous snapshot silently falls back to bundled — carried: previous files are written by this script and the clone fails loudly; guarding covers an unshown state.
  - `[false]` `[reject]` (edge) `sync-draws.mjs:86` null/undefined element in `report.endpoints` — `probe-feeds.mjs` always populates `endpoints` with `probeEndpoint` objects; unreachable.
  - `[low]` `[reject]` (edge) `sync-draws.mjs:90-94` writes non-monotonic snapshot — carried: snapshots come from sorted export and `mergeDraws`; guard covers an unshown state.
  - `[low]` `[defer]` (edge) `parseJson` rejects UTF-8 BOM-prefixed JSON files — pre-existing in `importers.ts`; deferred.
  - `[false]` `[reject]` (edge) `importDrawFile` with `NaN` or negative `byteSize` — `byteSize` comes from browser `File.size` or is omitted; unreachable.
  - `[medium]` `[patch]` (edge) 5 MiB file with >50,000 JSON objects triggers O(N²) `errors.some` / full parse before `TOO_MANY_ROWS` — same root as blind #10.
  - `[medium]` `[defer]` (edge) importing older draw history is immediately overwritten on `setReload` → `loadGame` — pre-existing in `GameContext` and `acceptSnapshot`; deferred.
  - `[low]` `[patch]` (edge) `Settings.tsx` `onFile` unhandled rejection on file read or storage failure — same root as blind #13 (`try/catch` clears stale feedback and sets failure).
  - `[medium]` `[patch]` (verification-gap) `probe-feeds.mjs` has no automated execution or schema-wiring verification — added offline `spawnSync` test with `--import` fetch stub covering `FeedProbeReportV1`, SODA URL/headers, timeout vs network, nested output path, and `GITHUB_STEP_SUMMARY`.
  - `[medium]` `[patch]` (verification-gap) `sync-draws.mjs` `LOCKED_AUTOMATED` fetch-merge and fetch-failure paths are never executed — added two offline `spawnSync` tests with `--import` fetch stubs covering `added === 2` merge/stamping and HTTP 503 preserving newer `previous`.
  - `[medium]` `[patch]` (verification-gap) `P4Storage.loadGame` feed-failure fallback test runs on empty storage — updated test to seed storage via `acceptSnapshot` and verify fallback on both HTTP 503 and rejected `fetch` (plus empty storage).
  - `[low]` `[patch]` (verification-gap) `P4Storage.importDrawFile` `NO_DRAWS` `rows` contract is unasserted — asserted expected `rows` (`2`, `0`, `1`) on all `NO_DRAWS` cases in `storage.test.ts`.
  - `[low]` `[patch]` (verification-gap) `Settings.tsx` `onFile` before-read size guard is only tested via `exceedsImportBytes` — extracted `importSelectedFile` helper called by `onFile` and tested with spy `text`/`importText` callbacks.
  - `[low]` `[patch]` (verification-gap) `probeVerdict` precedence for `lock: false` feeds on non-2xx, bad payload, and stale data is untested — added all three `lock: false` precedence assertions in `feeds.test.ts`.
  - `[low]` `[patch]` (verification-gap) non-`en-US` locale bundles are not checked for presence of the new `settings.import*` keys — added all 7 keys to `REQUIRED` in `site.test.tsx`.
  - `[medium]` `[patch]` (intent) `probe-feeds.mjs` executable script untested at script surface — same root as verification-gap #1.
  - `[medium]` `[patch]` (intent) `sync-draws.mjs` fetch/rollback path untested at script surface — same root as verification-gap #2.
  - `[false]` `[reject]` (intent) CI workflow monotonic clone & diff-gate surface untested locally — GitHub Actions workflow execution cannot be unit-tested offline; static checks exist in `site.test.tsx` and live runner execution was confirmed by the operator on 2026-12-05.
  - `[low]` `[patch]` (intent) Settings & GameContext React/DOM surface vs pure-helper tests — patched `onFile` control-flow coverage via `importSelectedFile` spy test (full DOM events cannot run without adding a forbidden npm dependency).
  - `[low]` `[patch]` (intent) five-locale coverage surface (`importFeedback` tested with `en-US` only; `REQUIRED` lacks new keys) — same root as verification-gap #7, plus ran `importFeedback` across all 5 `LAUNCH_LOCALES` in `storage.test.ts`.
  - `[medium]` `[patch]` (intent) behavioral divergences against R3 strict sub-readings (R3a pre-parse row bound, R3d SODA date validation; R3b intentional; R3c/R3e carried) — patched R3a pre-parse row short-circuit and R3d SODA date validation (blind #3 and #10); R3b 2xx JSON exemption is intentional and R3c/R3e are carried.

## Design Notes

Verdict order matters: a WAF block is a permanent property of the runner IP, so it routes to manual import even for a locked feed; a timeout or 5xx is transient, so it is `DEGRADED` (kept for retry, not demoted). `wafSignature` is `<vendor>-<status>` when a marker matches (`akamai-403`), `http-403`/`http-429` without a marker, `timeout` on abort, `network` on other fetch errors, else `null`.

The bundled snapshot on `main` is older than the data branch by design (zero history growth), so each run must start from the newer of the two — `pickBase` is the monotonic CI guard from contracts §5.1 rule 3.

## Verification

**Commands:**
- `cd web && npx tsc --noEmit -p tsconfig.json` -- expected: exit 0
- `cd web && npx vitest run` -- expected: all tests pass
- `cd web && npm run build` -- expected: 56 routes, verify-dist passes
- `cd web && node scripts/probe-feeds.mjs <scratch-dir>/report.json` -- expected: exit 0, 10 endpoints
- `python3 scripts/check_no_pii.py` -- expected: exit 0

## Auto Run Result

Status: done

**Summary:** Story 6.3 brought the data pipeline and CSV/JSON import up to the story contract, and this follow-up review pass hardened edge cases and closed script/storage/i18n verification gaps:
- `probe-feeds.mjs` writes a `FeedProbeReportV1` (contracts §5.2 keys only) for candidate endpoints of all 10 adapters, ensures the output parent directory exists, and is now exercised end-to-end offline with stubbed `fetch`.
- `feeds-lib.mjs` validates SODA `draw_date` via `toIsoDate` (anchored against trailing characters), rejects null/blank/zero Mega Millions `mega_ball` and boolean `posInt` inputs, rejects `NaN` HTTP status in `probeVerdict` and calendar rollover dates in `isStale`, and computes `snapshotMeta` in a single stack-safe loop matching the max contest id.
- `sync-draws.mjs` fetches only `LOCKED_AUTOMATED` SODA feeds (preserving query-bearing URLs), starts from the newer of bundled and previous snapshots, stamps `freshness`/`integrity`, and is now verified offline on both `added > 0` and HTTP 503 failure paths. `.github/workflows/web-data-sync.yml` checks `refs/heads/data` explicitly in `git ls-remote`.
- `P4Storage.importDrawFile` now short-circuits `MAX_IMPORT_ROWS` before per-row parsing (eliminating O(N²) error scanning on oversized invalid JSON files), and `Settings.tsx` resets the file input, catches read/storage failures, announces partial rejections via `role="status"`, and verifies the before-read `File.size` guard via `importSelectedFile`.

**Files changed (follow-up pass):**
- `.github/workflows/web-data-sync.yml`: pin `git ls-remote` lookup to `refs/heads/data`.
- `web/scripts/feeds-lib.mjs`: anchor `toIsoDate`, harden `posInt`, validate SODA `draw_date` and `mega_ball`, reject `NaN` in `probeVerdict`, validate rollover dates in `isStale`, rewrite `snapshotMeta` as a single stack-safe loop tracking max-ID draw.
- `web/scripts/probe-feeds.mjs`: create parent directory with `mkdirSync(dirname(out), { recursive: true })` before writing the report.
- `web/scripts/sync-draws.mjs`: check `f.url.includes('?')` before appending SoQL parameters in `fetchRows`.
- `web/src/storage/importers.ts` & `web/src/storage/index.ts`: add internal `parseDrawFileBounded` (zero public surface added) to short-circuit `MAX_IMPORT_ROWS` before row loops; fix O(N²) `errors.some` check in `parseJson`.
- `web/src/ui/views/Settings.tsx`: extract `importSelectedFile`, reset `<input type="file">` value on change, catch file/storage rejections, compute `errorPreview` once, and set `role="status"` on partial-rejection errors.
- `web/tests/feeds.test.ts`: add offline subprocess tests for `probe-feeds.mjs` and `sync-draws.mjs` (`LOCKED_AUTOMATED` append + HTTP 503 fallback), `probeVerdict` `lock: false` precedence tests, helper edge-case tests, and temp-dir cleanup.
- `web/tests/storage.test.ts`: fix `loadGame` offline-fallback test to seed storage (HTTP 503 and rejected fetch), assert `NO_DRAWS` `rows`, test pre-parse `TOO_MANY_ROWS` short-circuit, test `importSelectedFile` spy guard, and test `importFeedback` across all 5 locales.
- `web/tests/site.test.tsx`: require all 7 new `settings.import*` keys in every launch locale bundle.

**Review findings (2026-12-05 follow-up pass):** 48 in total: 0 high, 13 medium, 29 low, 6 false, 0 maybe-false (5 carried from prior pass).
- Patched (by root entry — 0 high, 6 medium, 13 low): SODA `draw_date` validation (medium); Mega Millions `mega_ball` validation (medium); pre-parse `MAX_IMPORT_ROWS` short-circuit + O(1) JSON error check (medium); `probe-feeds.mjs` offline subprocess test (medium); `sync-draws.mjs` `LOCKED_AUTOMATED` add & 503 tests (medium); `loadGame` seeded fallback test (medium); `refs/heads/data` ls-remote refspec (low); `snapshotMeta` single-loop stack/unsorted/invalid-ID fix (low); `isStale` calendar rollover (low); `probe-feeds.mjs` `mkdirSync` (low); `sync-draws.mjs` query separator (low); `Settings.tsx` input reset/catch/preview/a11y (low); `toIsoDate` trailing-char anchor (low); `posInt` boolean guard (low); `probeVerdict` `NaN` status (low); `NO_DRAWS` `rows` assertion (low); `importSelectedFile` spy test (low); `probeVerdict` `lock: false` precedence tests (low); 5-locale `REQUIRED` + `importFeedback` coverage & temp-dir cleanup (low).
- Deferred (2 new pre-existing items; 1 carried): `parseJson` UTF-8 BOM handling (low, pre-existing); `GameContext` reload overwriting an older explicit import (medium, pre-existing); English parser error strings (low, carried).
- Rejected (12 rows — 6 false, 6 low incl. 4 carried): workflow change check on `feed-probe-report.json` (false: push/deploy intentionally gated on draw changes); `isStale` invalid `cadenceDays`/`now` (false: enforced by `feeds.test.ts` and callers); `pickBase` non-array `draws` (false: `readSnap` checks `Array.isArray`); `sync-draws.mjs` null endpoint element (false: unreachable from `probe-feeds.mjs`); `importDrawFile` `NaN`/negative `byteSize` (false: from `File.size` or omitted); local CI workflow execution (false: operator confirmed live run on 2026-12-05); `wafSignature` 4xx/2xx CSV/XML scanning (low: 4xx mandated by intent matrix, CSV/XML unlikely); Caixa `listaDezenas` / XML tag reordering (low: Caixa matches spec, XML reordering unobserved); plus 4 carried low rejects (unread `freshness`/`integrity`, full-body buffering, corrupt previous snapshot, non-monotonic write).

**Follow-up review recommendation:** false. Follow-up pass patched 0 high, 6 medium, 13 low entries; no high-severity patch was required, so the work has converged.

**Verification:**
- `cd web && npx tsc --noEmit -p tsconfig.json`: exit 0.
- `cd web && npx vitest run`: 17 files, 486 tests pass.
- `cd web && npm run build`: prerendered 56 routes, `verify-dist` passes (2.03 MB).
- `cd web && node scripts/probe-feeds.mjs <scratch>/report.json`: exit 0, 10 endpoints (offline sandbox, nested output directory created).
- `python3 scripts/check_no_pii.py`: passes.

**Residual risks:**
- The EuroMillions operator CSV URL redirects to XML; the parser reads both, but upstream format changes remain possible.
- The four bundled snapshots with no draws get `latestContestId: 0`, below the §5.1 schema minimum of 1.
- Full browser DOM file-input interaction in Settings is not exercised in Vitest (`environment: 'node'`, no DOM test library added per Boundaries); the before-read size guard and feedback mapping are covered by `importSelectedFile` and `importFeedback` unit tests.

## Operator Confirmation

Confirmed 2026-12-05: the external actions this story owed were carried out.

- Push main to GitHub so the updated Web Edition - Data Sync workflow is on the default branch.
- Run the Web Edition - Data Sync workflow once from the Actions tab (workflow_dispatch) to execute the pre-lock probe on a GitHub-hosted runner.
- Open the run's step summary or feed-probe-report.json on the data branch and confirm us/powerball and us/mega-millions report LOCKED_AUTOMATED from the runner IP.
- If a locked feed reports MANUAL_IMPORT_ONLY (WAF block) on the runner, set its lock to false in web/data-feeds.json and commit.
- Confirm the run created the orphan data branch with one commit and that the chained Pages deploy finished.

_Appended by the bmad-loop orchestrator (`bmad-loop confirm`, #335): a human confirmed these external actions out of band, and the story was advanced from `awaiting-operator` to `done`._

## Criteria from epics.md

As an analytical player relying on up-to-date draw histories,
I want transparent draw freshness indicators and first-class manual CSV/JSON draw import backed by probe-verified feeds,
So that upstream lottery WAF blocks, 60-day Actions cron-rot, or stale scrapers never prevent me from analyzing my games.

**Acceptance Criteria:**
- **Given** candidate official draw endpoints across the 10 launch adapters
- **When** the pre-lock GitHub Actions probe script runs (`FeedProbeReportV1`, `AD-6`)
- **Then** it records HTTP status, WAF/timeout failures, and freshness per jurisdiction so only non-WAF-blocked feeds are enabled for automated sync, and the sync workflow persists incremental snapshots exclusively to a **single-commit force-pushed orphan `data` branch** (ingested into `web/public/data/` at Pages build time, never browser-fetched directly from GitHub Releases) with a `workflow_dispatch` manual sync trigger countering GitHub's 60-day cron auto-disable
- **And** `web/src/storage/` is the sole loader of draw snapshots and CSV/JSON overrides, encapsulating Dexie 4 (`games`, `cache`, `metadata` stores) with transparent in-memory `Map` fallback, `navigator.storage?.persist?.()` on initialization (`AD-7`), and a monotonic `contestId` guard that rejects stale regressions unless explicitly overridden by user CSV/JSON import
- **And** every game header displays `Last Synced: Draw #N (YYYY-MM-DD)` in `{components.freshness-pill}`, surfaces `{components.status-banner-stale}` via cadence-derived stale-feed alerts, and lets the user import a schema- and size-validated custom CSV/JSON draw file in `/<locale>/<game>/?view=settings` with clear validation feedback.
