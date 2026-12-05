---
title: 'Story 6.3: Pre-lock live feed probe, monotonic draw archive and first-class CSV/JSON import'
type: 'feature'
created: '2026-12-04'
status: done
operator_actions:
  - "Push main to GitHub so the updated Web Edition - Data Sync workflow is on the default branch."
  - "Run the Web Edition - Data Sync workflow once from the Actions tab (workflow_dispatch) to execute the pre-lock probe on a GitHub-hosted runner."
  - "Open the run's step summary or feed-probe-report.json on the data branch and confirm us/powerball and us/mega-millions report LOCKED_AUTOMATED from the runner IP."
  - "If a locked feed reports MANUAL_IMPORT_ONLY (WAF block) on the runner, set its lock to false in web/data-feeds.json and commit."
  - "Confirm the run created the orphan data branch with one commit and that the chained Pages deploy finished."
baseline_revision: 'cdedf13e69923d3ddc6d6abc828d317faa258f28'
review_loop_iteration: 0
followup_review_recommended: true
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-6-context.md'
  - '{project-root}/_bmad-output/planning-artifacts/architecture/web-pwa-contracts.md'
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

Status: awaiting-operator

**Summary:** Story 6.3 brought the existing data pipeline and import up to the story contract:
- `probe-feeds.mjs` writes a `FeedProbeReportV1` (contracts §5.2 keys only) for candidate endpoints of all 10 adapters, with a tested verdict rule: WAF block → `MANUAL_IMPORT_ONLY`; timeout, HTTP error or bad payload → `DEGRADED`; probe-only feed → `MANUAL_IMPORT_ONLY`; stale → `DEGRADED`; else `LOCKED_AUTOMATED`.
- `sync-draws.mjs` fetches only `LOCKED_AUTOMATED` feeds, starts from the newer of the bundled and previous data-branch snapshot, and stamps `freshness` and `integrity` metadata. The workflow clones the previous `data` branch first and fails loudly when an existing branch cannot be cloned.
- `P4Storage.loadGame` and `P4Storage.importDrawFile` make `storage/` the sole loader. The import enforces 5 MiB and 50,000 data rows and returns stable codes. Settings shows a localized message, the rejected row count and the first 5 row errors.
- The agent cannot run the probe on a GitHub-hosted runner or push. Those steps are listed under `operator_actions`.

**Files changed:**
- `.github/workflows/web-data-sync.yml`: previous-branch clone before sync with an `ls-remote` guard; comparison ignores `freshness.lastSyncedAt`.
- `web/data-feeds.json`: 10 feeds with provider; only the 2 SODA feeds locked.
- `web/scripts/feeds-lib.mjs` + `.d.mts`: WAF signature, probe body parsers (SODA, Caixa JSON, operator CSV/XML), verdict, report builder, snapshot metadata, `pickBase`, `shouldFetch`, `stampSnapshot`, date validation.
- `web/scripts/probe-feeds.mjs`: `FeedProbeReportV1` writer, jurisdiction-grouped log, step summary table.
- `web/scripts/sync-draws.mjs`: verdict gate, monotonic base, metadata stamp, required arguments.
- `web/src/contracts/index.ts`: `FeedProbeReportV1`, `FeedProbeEndpointResult`, `SnapshotFreshness`, `SnapshotIntegrity` types.
- `web/src/storage/index.ts`, `importers.ts`, `loader.ts`: `loadGame`, `importDrawFile`, bounds, `rows` count, optional snapshot metadata type.
- `web/src/ui/GameContext.tsx`, `web/src/ui/views/Settings.tsx`: facade use, `importFeedback`, `errorPreview`, `exceedsImportBytes`, size check before read.
- `web/src/i18n/locales/*.json`: `settings.importError.*`, `importRejected`, `importMore` in 5 locales.
- `web/tests/feeds.test.ts`, `web/tests/storage.test.ts`: I/O matrix, contract shape, sync script runs, import bounds across Mega-Sena, Lotofácil and Powerball, layering scan.
- `CHANGELOG.md`: `[Unreleased]` entry.

**Review findings:** 42 in total: 0 high, 6 medium, 31 low, 5 false.
- Patched (by root entry): clone rollback guard (medium); sync fetch-gate and stamp tests (medium); row bound on data rows; unused `feedReached`; CHANGELOG code list; plural-neutral rejected text; date validation and NaN stale; max contest id; required sync arguments; `importFeedback` tests; operator finalization.
- Deferred: 4 low pre-existing items (English row errors, missing non-English import strings, duplicate ids kept, `loadGame` error swallowing).
- Rejected: `pickBase` tie rule (spec decision, rare); unread metadata (no named harm); rejected-count vs warnings mismatch (rare, needs dedupe); 503 WAF markers (spec scope); body buffering (small payloads); corrupt previous snapshot, non-monotonic write, CSV truncation, quoted commas, warning heading (unshown states or more than direct fixes); 5 `false` rows with refutations in the Review Triage Log.

**Follow-up review recommendation:** true. Patched entries by verdict: high 0, medium 2, low 9. Unverified risk: the workflow's `ls-remote`/clone guard and the `LOCKED_AUTOMATED` fetch-and-push path have never run on a GitHub-hosted runner.

**Verification:**
- `npx tsc --noEmit -p tsconfig.json`: OK.
- `npx vitest run`: 11 files, 353 tests pass.
- `npm run build`: 56 routes, `verify-dist` passes (2.02 MB).
- `node scripts/probe-feeds.mjs <scratch>/report.json`: exit 0, 10 endpoints (2 locked, 8 manual import only, 0 degraded) from a developer network, not a runner IP.
- `python3 scripts/check_no_pii.py`: passes.

**Residual risks:**
- WAF behavior from GitHub runner IPs is unknown until the operator runs the workflow.
- The EuroMillions operator CSV URL currently redirects to XML; the parser reads both, but the format can change.
- The four bundled snapshots with no draws get `latestContestId: 0`, below the §5.1 schema minimum of 1.
- The Settings import and drawer UI were not exercised in a real browser.

## Operator Confirmation

Confirmed 2026-12-05: the external actions this story owed were carried out.

- Push main to GitHub so the updated Web Edition - Data Sync workflow is on the default branch.
- Run the Web Edition - Data Sync workflow once from the Actions tab (workflow_dispatch) to execute the pre-lock probe on a GitHub-hosted runner.
- Open the run's step summary or feed-probe-report.json on the data branch and confirm us/powerball and us/mega-millions report LOCKED_AUTOMATED from the runner IP.
- If a locked feed reports MANUAL_IMPORT_ONLY (WAF block) on the runner, set its lock to false in web/data-feeds.json and commit.
- Confirm the run created the orphan data branch with one commit and that the chained Pages deploy finished.

_Appended by the bmad-loop orchestrator (`bmad-loop confirm`, #335): a human confirmed these external actions out of band, and the story was advanced from `awaiting-operator` to `done`._
