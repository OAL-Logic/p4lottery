---
title: 'Offline PWA Resilience, Safari 7-Day ITP Vault Portability & Plain-Paper A4 Cut-Out Printable Slips'
type: feature
ticket: '3'
created: '2026-12-06'
status: done
baseline_revision: '10546fb74e732601beab32dd9c178665d9e2b241'
route: full
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context: ['DESIGN.md', 'EXPERIENCE.md']
warnings: ['oversized']
deferred: []
---

<intent-contract>

## Intent

**Traces:** R3, R4

**Problem:** The service worker, offline banner, update prompt, Vault JSON and `#v1=` backup and `PrintSlips` already exist but are barely pinned. Gaps: the first page a visitor opens is never put in the `p4-pages` cache (the SW does not control that first navigation), so an immediate offline reload fails. Slips are A4 only, have no contest or price metadata, silently stop at 40, mark picks with a black fill that vanishes when the browser drops background graphics, and the print rule only hides content (`visibility`), so blank pages print. No test covers banners, the SW caching output or the print layout.

**Approach:** Keep the Workbox tiers (`scripts/pwa-caching.mjs`). Add a tested `src/pwa.ts` that registers the SW and warms the current page into `p4-pages`. Extract the offline and update banners for tests. Add `clientsClaim` so the first session is cached too. Fix the Safari-unsafe Vault download. Rebuild slips as fixed-cell, border-marked, A4 or Letter cut-outs with metadata and remove blank print pages. Pin it with tests on Mega-Sena, Lotofacil, Powerball, Lotomania and Dia de Sorte.

## Boundaries & Constraints

**Always:** Copy exists in en-US, pt-BR, es, fr, de with key parity and passes the hype ban in `tests/site.test.tsx`. Money shows through `fmt.cur`. Core logic stays game-agnostic (`DrawRulesV1`). Slips and backups carry no PII. Keep LF endings.

**Never:** Change the Workbox tier order, `PRECACHE_GLOBS`, `skipWaiting` behaviour (the update prompt stays) or the Dexie schema. Widen the "engine for types only" guard in `tests/site.test.tsx`. Change Vault export/import or `#v1=` formats. Add dependencies, payment, accounts, operator links or external URLs. Build the end-to-end browser suite, WCAG audit or compliance gate (story 9.4).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R3-1 | Slip content | Mega-Sena, Lotofacil, Powerball, Lotomania (50 picks), Dia de Sorte ticket | One slip per ticket; cells = pool size, columns = `min(boardCols, 10)`; exactly the picked cells carry the mark class; Lotomania `00`; bonus pool and month-of-luck marked | No error expected |
| R3-2 | Metadata | Game loaded; Mega-Sena ticket of 7 picks | Slip shows game name, slug, `Ticket n / N`, the ticket's real cost via `ticketPrice` + `fmt.cur` (7 picks = 7 x base price; passed as `meta.costs[]` strings), next contest id (`lastContestId + 1`) | Contest line omitted without a game |
| R3-3 | Paper size | `paper` a4 / letter; locale en-US vs other | Print CSS holds `@page { size: A4 }` or `Letter`; default Letter for en-US, A4 otherwise; Vault offers an A4 / Letter switch (Vault-only override, in-memory state); XRay and Wheels use the locale default | Unknown value falls back to A4 |
| R3-4 | Many tickets | 250 tickets | First 200 slips print, a visible note states "200 of 250" | No silent cap |
| R3-5 | Ink and isolation | Print stylesheet | Marks use border and weight, not background; every element outside the slips is `display: none` in print | Old `visibility` rule stays as fallback |
| R4-1 | Warm first page | SW ready, page `/p4lottery/en-US/us-powerball/?view=odds#x` | `p4-pages` gets the URL without search and hash | `caches` missing or `add` rejects: no throw |
| R4-2 | Register | Dev, no `serviceWorker`, or register throws | No registration, no throw | Silent |
| R4-3 | Offline banner | `online` false / true | `Offline · Cached Archive Active` (role status) in all five locales / absent | No error expected |
| R4-4 | Update prompt | `UpdateBanner` with `onReload` prop | Banner with Reload button; the test finds the button in the element tree and calls its `onClick`, which calls `onReload` | No error expected |
| R4-5 | Build gate | pure `checkServiceWorker(sw, globs)` in `scripts/dist-checks.mjs`, used by `verify-dist` | Returns problems when the precache holds no `.woff2`, no worker chunk, no rules file, or `sw.js` lacks `p4-draws`, `p4-covering`, `p4-pages` or `clientsClaim`; unit-tested with synthetic `sw.js` strings missing each item | Problems listed |
| R4-6 | Backup round trip | Vault with paper-trade and syndicate presets; tickets in a `#v1=` pack | Export then import into a fresh store restores every preset, PII scan finds nothing; pack decodes to the same tickets | PII input rejected |
| R4-7 | ITP notice | iOS Safari UA, not standalone | Vault shows the 7-day notice banner with the Home Screen hint | Plain text on other browsers |
| R4-8 | Safari download | Vault export click | Anchor is attached to the DOM, clicked, removed; `URL.revokeObjectURL` runs after a delay (about 40 s), not on the same tick | No error expected |

</intent-contract>

## Code Map

- `web/src/ui/components.tsx:795` -- `PrintSlips` (cap 40, `slipCellOn`, `t('print.*')`). Add `paper`, `meta` props, header and footer metadata, cap 200 with note, `paperForLocale`. Add `GameSlips` (uses `useGame`) so Vault, XRay (`:392`) and Wheels (`:309`) share one call. `site.test.tsx:161` renders `PrintSlips` without a provider: keep it prop-only.
- `web/src/ui/ui.module.css:805-830` -- `.slips`, `.slip`, `.slipGrid`, `.slipCell`, `.slipCellOn`. Fixed 6.5mm cells, tabular numerals, border/weight marks.
- `web/src/styles/global.css:63-90` -- print rules; remove the hard-coded `@page { size: A4 }` (the injected `<style>` owns the size); add the `:has()` isolation under `@media print` with `visibility` kept as fallback. `tests/a11y.test.ts:104` asserts `@media print` and `print-only`.
- `web/src/ui/views/Vault.tsx` -- paper switch (state, default from locale), `GameSlips`, and `download` (Safari-safe, R4-8). `onImport`, `share`, `isIosSafari`: read only.
- `web/vite.config.ts` -- add `clientsClaim: true` to `workbox` (no `skipWaiting`).
- `web/src/pwa.ts` -- NEW: `registerPwa()` (moved from `main.tsx:21-30`) and `warmPageCache()`; cache name `p4-pages` must equal the tier in `scripts/pwa-caching.mjs`.
- `web/src/main.tsx` -- call `registerPwa()`.
- `web/src/ui/App.tsx:397-406` -- offline banner and update prompt: extract `OfflineBanner` (new `.bannerOffline`: `--primary-tint` background, `--primary` border, per `{components.status-banner-offline}` in `DESIGN.md:245`) and `UpdateBanner` with an `onReload` prop (exported).
- `web/src/storage/syndicate.ts` -- `ticketPrice(rules, ticket)` for slip cost; reuse, do not change.
- `web/scripts/dist-checks.mjs` (+ `.d.mts`) -- NEW pure `checkServiceWorker`; `web/scripts/verify-dist.mjs` calls it in place of its inline sw checks.
- `web/src/i18n/locales/*.json` -- `print.*` keys (`paper`, `a4`, `letter`, `truncated`, `next`, `ticketOf`, `price`), Vault paper switch label.
- Tests: `web/tests/print-offline.test.tsx` (new). Patterns: `tests/helpers.ts`, `vi.mock('../src/ui/GameContext')` + `renderToString` as in `tests/ledger-syndicate.test.tsx`. `tests/pwa.test.ts` already pins the tiers.

## Tasks & Acceptance

**Execution:**
- [x] `web/src/ui/components.tsx` -- new `PrintSlips` layout, `paperForLocale`, `GameSlips` -- R3-1..R3-4
- [x] `web/src/ui/ui.module.css`, `web/src/styles/global.css` -- fixed cells, border marks, `:has()` isolation, A4/Letter `@page` via a `<style>` in `PrintSlips` -- R3-3, R3-5
- [x] `web/src/ui/views/{Vault,XRay,Wheels}.tsx` -- use `GameSlips`; Vault paper switch and Safari-safe `download` -- R3-3, R4-8
- [x] `web/src/pwa.ts`, `web/src/main.tsx`, `web/vite.config.ts` -- register, warm the page cache, `clientsClaim` -- R4-1, R4-2
- [x] `web/src/ui/App.tsx` + `ui.module.css` -- export `OfflineBanner`, `UpdateBanner` -- R4-3, R4-4
- [x] `web/scripts/dist-checks.mjs`, `web/scripts/verify-dist.mjs` -- pure service-worker gate -- R4-5
- [x] `web/src/i18n/locales/*.json` -- new keys in five locales
- [x] `web/tests/print-offline.test.tsx` -- cover R3-1..R3-5 and R4-1..R4-8 (backup round trip on memory backend; ITP via stubbed `navigator.userAgent`)

**Acceptance Criteria:**
- R3: WHEN the user prints, the system shall show only the slips, one dashed cut-out per ticket, with fixed square cells and the picked numbers marked without background graphics.
- R3: WHEN the paper is A4 or Letter, the system shall set the page size to match.
- R4: WHEN the app has loaded once with the service worker ready, the system shall keep that page (and files fetched later in the same session) and its precached shell, fonts, `DrawRulesV1`, draw snapshots and covering tables available offline.
- R4: WHILE the browser is offline, the system shall show `Offline · Cached Archive Active`.
- R4: WHEN a new service worker waits, the system shall show a Reload prompt without reloading by itself.
- R4: WHEN the user exports then imports the Vault or opens a `#v1=` link, the system shall restore the data with no PII.

## Implementation Notes

- Added `web/src/pwa.ts` (`registerPwa`, `warmPageCache`, `PAGES_CACHE`), `web/scripts/dist-checks.mjs` (pure `checkServiceWorker`, used by `verify-dist`), `clientsClaim: true` in `vite.config.ts` (no `skipWaiting`), exported `OfflineBanner` (new `.bannerOffline`) and `UpdateBanner` in `App.tsx`, Safari-safe `saveBlob` in `Vault.tsx` (anchor attached, revoke after 40 s).
- `PrintSlips` now takes `paper` and `meta`; `GameSlips` binds it to the game for Vault, XRay and Wheels. Paper defaults to Letter for en-US and A4 elsewhere; only Vault has the switch (in-memory). Cap is 200 slips with a visible note. Marks use border and weight; print CSS hides everything outside the slips with `:has()` and keeps the `visibility` fallback; the hard-coded `@page` moved into the injected `<style>`.
- Tests: `web/tests/print-offline.test.tsx` (44 tests, R3-1 to R4-8). The suite runs in node with no DOM, so the update-banner click is tested by calling the component and reading its element tree, and the download by stubbing `document` and `URL`.
- Left alone on purpose: the `xray.print` label still says "Print A4 slips" (en-US now defaults to Letter).

## Plan Change Log

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 5 findings — high 0, medium 0, low 5, false 0, maybe-false 0
- findings:
  - `[low]` `[patch]` `GameSlips` rebuilds up to 200 hidden slips on every context update (XRay worker progress) — real; fixed by memoizing the element on tickets, rules, fmt, next contest id, paper and locale (`components.tsx`). Tests and typecheck re-run green.
  - `[low]` `[reject]` `warmPageCache` fetches the page on every load and bypasses the `maxEntries: 60` cap — the plan's Design Notes prescribe it; keys are page paths without search, so the cache holds at most 56 entries, and a fresh copy per load helps. A `match`-first guard would also stop refreshing stale HTML.
  - `[low]` `[reject]` XRay and Wheels wiring is checked by source text — a render of those views needs heavy mocks; `GameSlips` locale default and the Vault override are tested by rendering.
  - `[low]` `[reject]` `print.truncated` uses "boletas/boletos", "bulletins/tickets", "volantes/bilhetes" together — deliberate: the printed sheet is a slip, the bet is a ticket, as in en-US ("slips" and "tickets"); the locale `mark` strings already use the slip words.
  - `[low]` `[reject]` Redundant `normalizePaper` in the Vault switch — harmless noise; no defect.

## Design Notes

Marking by `border: 0.8mm solid; font-weight: 700` survives "background graphics off" and spends less ink than a black fill. `:has()` isolation: `@media print { *:not(:has(.print-only)):not(.print-only):not(.print-only *) { display: none !important } }` keeps ancestors of the slips and hides everything else, so no blank pages. `warmPageCache`: `const c = await caches.open('p4-pages'); await c.add(location.origin + location.pathname)`, run after `navigator.serviceWorker.ready`; the tier uses `ignoreSearch`. Real print preview and offline reload need a browser (story 9.4).

## Verification

**Commands:**
- Build output (`dist`, `dist-ssr`) is git-ignored; run the build only to confirm, and report an environment failure as an `Environment fault:` line.
- `cd web && npx vitest run tests/print-offline.test.tsx tests/pwa.test.ts tests/site.test.tsx tests/a11y.test.ts` -- expected: all pass
- `cd web && npx tsc --noEmit -p tsconfig.json` -- expected: exit 0
- `cd web && npx vitest run` -- expected: full suite passes (report any pre-existing failure)
- `cd web && npm run build` -- expected: exit 0, `verify-dist` prints no problems
- `python3 scripts/check_no_pii.py` -- expected: exit 0

## Auto Run Result

Status: built

- Summary: The service worker, banners, Vault backup and slips already existed. This change warms the first page into the `p4-pages` cache and claims the first session (`clientsClaim`), extracts the offline and update banners, makes the Vault download Safari-safe, and rebuilds the slips as fixed-cell, border-marked A4 or Letter cut-outs with game, ticket, cost and next-contest metadata, a visible 200-slip cap and `:has()` print isolation. A pure `checkServiceWorker` build gate and 44 tests pin it on Mega-Sena, Lotofacil, Powerball, Lotomania and Dia de Sorte.
- Files changed:
  - `web/src/pwa.ts` (new), `web/src/main.tsx`, `web/vite.config.ts` -- registration, cache warm-up, `clientsClaim`.
  - `web/src/ui/App.tsx`, `web/src/ui/ui.module.css` -- `OfflineBanner`, `UpdateBanner`, slip styles.
  - `web/src/ui/components.tsx`, `web/src/styles/global.css` -- `PrintSlips`, `GameSlips`, `paperForLocale`, print isolation.
  - `web/src/ui/views/{Vault,XRay,Wheels}.tsx` -- `GameSlips`, paper switch, `saveBlob`.
  - `web/scripts/dist-checks.mjs` (+ `.d.mts`, new), `web/scripts/verify-dist.mjs` -- service-worker gate.
  - `web/src/i18n/locales/{en-US,pt-BR,es,fr,de}.json` -- `print.*` keys.
  - `web/tests/print-offline.test.tsx` (new) -- 44 tests.
- Review: 1 patch applied (low: memoize `GameSlips`), 0 deferred, 4 rejected as low (reasons in the triage log).
- Follow-up review recommended: false.
- Verification: `npx tsc --noEmit` exit 0; `npx vitest run` 27 files, 772 tests passed; `npm run build` exit 0 with `verify-dist` clean (56 routes); `python3 scripts/check_no_pii.py` passed.
- Residual risks: No real browser run. Print preview, the `@page` size, `:has()` isolation, an offline reload and the Safari download are untested until story 9.4. Browsers without `:has()` fall back to `visibility` and may print blank trailing pages. Slips beyond 200 need a second print batch.
