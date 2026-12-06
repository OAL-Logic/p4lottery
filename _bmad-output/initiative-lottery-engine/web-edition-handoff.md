# Web Edition handoff (as of 2026-12-01)

Spec: `_bmad-output/initiative-lottery-engine/spec-lottery-analytics-web-app.md` (status `done`, follow-up review recommended).
Contract: `_bmad-output/initiative-lottery-engine/spec-lottery-analytics-web-app/SPEC.md` and companions.
Code: `web/` (run `cd web && npm ci && npm run typecheck && npm test && npm run build`; 183 tests, 56 routes).

## Done
- Full app under `web/`, Python exporter `scripts/export_web_data.py`, workflows `web-pages.yml` and `web-data-sync.yml`.
- Review fixes: SITE_ORIGIN build, deploy-on-failed-sync guard, import-vs-feed equal-id guard, matrix-era sizing (importer, analyze, backtest), cancellable EVER_WON and WHEEL jobs, sync-draws timeout/array check, sync concurrency group.
- No unresolved high-severity finding is known. Many edge-case findings were never verified.

## Pending (priority order)
1. Verify the ~70 unverified edge-case findings (spec `deferred` list, "smaller edge cases"): importer CSV parsing and date validation, PII scanner gaps, URL-pack error reasons, generator duplicates, Monte Carlo categorical keys, Odds tier cap and clamps, Wheels stale keys, unhandled promise rejections in views.
2. Worker robustness: onerror fallback re-INIT, INIT/postMessage try-catch, ANALYZE and RANK still uncancellable.
3. Data pipeline: validate ingested data-branch snapshots (schema, monotonic id), prevent stale data-branch copies overwriting fresher bundled ones, token via checkout credentials, pin actions to SHAs, stale-feed alert.
4. Spec deviations: wheel tables are greedy verified covers, not MIT records; Python parity is a scipy/numpy re-implementation (not `engine/`) and only 4 of 10 games have golden masters; 4 games ship no draw history; Caixa feed probe-only.
5. Test gaps: GameProvider load flow, real Worker, service worker offline, Dexie on real IndexedDB, computed contrast, CAP-6 tax and paper-trade tests, equal-id guard regression test.
6. Governance: ADR for web edition, README/CHANGELOG, Vale vocabulary, extend `check_no_pii.py` to `web/`.
7. Never checked: Safari/WebKit, dark theme in a browser, running the GitHub workflows.

## Next session start
Read this file and the spec's `deferred` list, then run a fresh `/bmad-build-auto` or `bmad-code-review` follow-up pass.
