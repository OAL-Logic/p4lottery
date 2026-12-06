# Epic 6 Remediation Scope & File Map

Companion to [SPEC.md](SPEC.md). Holds the concrete file targets, verification matrix, and `sprint-status.yaml` action-item mapping for `CAP-1` through `CAP-5`.

## Target Surface by Capability

| Capability | Files | Exact Change | Verification |
|------------|-------|--------------|--------------|
| **CAP-1** | `.github/workflows/web-pages.yml` (`L13`, `L44-50`) | Pin `git ls-remote --exit-code --heads origin refs/heads/data`; handle `rc == 0` (fetch), `rc == 2` (fallback to bundled), else `exit $rc` (matching `.github/workflows/web-data-sync.yml:53-67`); delete redundant `'web/scripts/export-draw-rules.py'` path filter on `L13` (covered by `'web/**'` on `L11`). | Static workflow assertion in `web/tests/site.test.tsx`. |
| **CAP-2** | `web/src/storage/index.ts` (`L138-178`), `web/src/storage/importers.ts` (`L157-165`), `web/src/ui/GameContext.tsx` (`L133-169`, `L222-230`), `web/src/ui/views/Settings.tsx`, `web/tests/storage.test.ts` | Keep `stored.source === 'import'` sticky in `loadGame()` / `acceptSnapshot()` regardless of `officialLast`; add `resetToOfficial(rules)` (deletes stored import or accepts official snapshot with override, invalidating cached analyses); expose active-import indicator + "Reset to official archive" button in Settings; strip leading `\uFEFF` in `parseJsonImpl()`. | Unit tests in `web/tests/storage.test.ts`: older import survives `loadGame()`, newer official does not silently overwrite active import, reset restores official + invalidates analyses, BOM-prefixed JSON parses cleanly. |
| **CAP-3** | `web/src/i18n/locales/{en-US,pt-BR,es,fr,de}.json`, `web/tests/site.test.tsx` (`L66-105`) | Add new Settings reset/active-import keys to `en-US.json`; translate all 121 missing keys + new keys in `pt-BR.json`, `es.json`, `fr.json`, `de.json`; replace manual `REQUIRED` subset check in `site.test.tsx` with full-key parity against `Object.keys(enFlat)`. | `npx vitest run tests/site.test.tsx` enforces zero missing keys, zero orphan keys, identical `{{placeholder}}` sets, and zero hype copy across all 5 locales. |
| **CAP-4** | `web/scripts/verify-dist.mjs`, `web/tests/site.test.tsx` (`L190-195`) | Extend `verify-dist.mjs` to assert that the main client entry bundle (`dist/assets/index-*.js`) contains no compute-engine symbols (confirming `executor-*.js` stays lazy-split) and keep/tighten the source scan in `site.test.tsx` blocking any non-type `ui -> engine` import (including dynamic `import()`). Closes `DW-22`. | `npm run build` & `npm run build:project-site` (`verify-dist.mjs` passes on both bases) + `vitest run`. |
| **CAP-5** | `_bmad-output/initiative-lottery-engine/web-pwa-architecture/web-pwa-architecture.md`, `_bmad-output/initiative-lottery-engine/web-pwa-contracts/web-pwa-contracts.md`, `_bmad-output/implementation-artifacts/6-{1..4}-*.md` | Update conflicting sections in place with a top reconciliation header (56 routes with `?view=`, `web/scripts/`, 6 Dexie stores, `draws[].pools[][]`, `latestContestId >= 0` for empty bundled snapshots); delete `6-1-disassembly-indexing-constant-extraction.md`, `6-2-opentui-filter-palette.md`, `6-3-wheel-matrix-visualizer.md`, `6-4-tui-retina-spatial-rendering.md`; keep `spec-6-4-build-time-50-route-ssg-and-github-pages-ci.md` filename unchanged. | File existence check + `python3 scripts/check_no_pii.py`. |

## Verification Gate

All commands must pass before retiring action items:

1. `cd web && npx tsc --noEmit -p tsconfig.json`
2. `cd web && npx vitest run`
3. `python3 -m pytest tests/test_web_export_draw_rules.py -q`
4. `cd web && npm run build && npm run build:project-site`
5. `python3 scripts/check_no_pii.py`

## Sprint-Status Action-Item Retirement Map

Once verified, retire the completed Epic 6 action items via `sprint_status.py update --set-action-status` (item 6 is a standing process rule for Epics 7–9):

- `CAP-1` → Epic 6 retro item 1 (`Align .github/workflows/web-pages.yml:44-50...`)
- `CAP-2` → Epic 6 retro item 2 (`Preserve explicit user CSV/JSON imports...`)
- `CAP-3` → Epic 6 retro item 3 (`Translate missing Epic 6 Settings, Storage, Game, and Month i18n keys...`)
- `CAP-4` → Epic 6 retro item 4 (`Add an automated architecture-boundary check in web/scripts/verify-dist.mjs...`)
- `CAP-5` → Epic 6 retro item 5 (`Reconcile web-pwa-architecture.md and web-pwa-contracts.md...`)
