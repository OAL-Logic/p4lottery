---
ticket: 4
status: done
title: 'Story 6.4: Build-time 56-route SSG pre-rendering and zero-bloat GitHub Pages CI/CD'
type: 'feature'
created: '2026-12-04'
operator_actions:
  - "Push main to GitHub so the updated Web Edition - GitHub Pages workflow and the ingest script reach the default branch."
  - "In repository Settings > Pages, set Source to GitHub Actions (not Deploy from a branch)."
  - "Run the Web Edition - GitHub Pages workflow once from the Actions tab (workflow_dispatch) and confirm the build, PII and deploy steps pass."
  - "In that run's log, confirm the ingest-draws step reports ingested/kept/skipped counts and verify-dist reports 56 routes below 50 MB at the Pages base path."
  - "Open the deployed site and confirm /, one /<locale>/ hub and one /<locale>/<game>/ route return HTTP 200 at the published base URL."
baseline_revision: '0a909acf3ce773d8ff9c94ee662f2764e049faed'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/_bmad-output/initiative-lottery-engine/archive-v6/epic-6-context.md'
warnings: [oversized]
deferred: []
---

<intent-contract>

## Intent

**Problem:** The 56-route SSG, base-path build and Pages workflow already exist and pass, but four parts of the Story 6.4 contract are not met:
- The `CacheFirst` rule matches every `/data/covering/` URL. This includes the mutable `index.json`, and the table files have unversioned names (`k6.json`). A user can keep stale covering tables forever.
- The precache also holds the manifest icons, so it is not limited to the app shell, fonts and `DrawRulesV1`.
- The root `/` route has no `hreflang` alternates.
- The Pages build copies data-branch snapshots over the bundled ones without a monotonic check. An older data branch can lower a game's last contest id.

**Approach:**
- Version the covering tables with content hashes in `index.json`, and use `CacheFirst` only for versioned table URLs.
- Move the caching tiers into one testable module.
- Add root alternates.
- Replace the inline ingest copy with a monotonic `ingest-draws.mjs` that uses the existing `pickBase`.
- Extend `verify-dist` to gate the precache list, the `hreflang` set and the 1 GB site budget.

## Boundaries & Constraints

**Always:**
- Use canonical `<cc>/<game>` keys and `toUrlSlug()` file names.
- Keep exactly 56 `index.html` routes.
- Resolve every URL from `import.meta.env.BASE_URL` / `VITE_BASE` (root and `/p4lottery/`).
- Keep the `?view=` routing and `dashboard`-first hydration unchanged.
- Workbox `urlPattern` functions must be self-contained. Workbox serializes them into `sw.js`, so they cannot use imported helpers.
- `ingest-draws.mjs` never throws on a missing or corrupt data-branch file. It keeps the bundled file and logs.
- Preserve the line endings of edited files.
- Use generic data only, and `python3 scripts/check_no_pii.py` must pass.
- Existing `tsc`, `vitest`, `npm run build` and `npm run build:project-site` stay green.

**Never:**
- No new npm dependency.
- No `404.html`, no `HashRouter`, no `gh-pages` branch.
- No browser fetch from GitHub Releases or from the `data` branch.
- Do not regenerate covering designs (content stays byte-identical; only `index.json` gains `hashes`).
- No `git push`, no workflow dispatch, no edits to `sprint-status.yaml`, no new CLI.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Versioned table | `GET <base>data/covering/k6.json?v=<hash>` | `CacheFirst` (`p4-covering`) | — |
| Covering index | `GET <base>data/covering/index.json` | `NetworkFirst` (not `CacheFirst`) | falls back to cache |
| Unversioned table | `GET <base>data/covering/k6.json` | `NetworkFirst` | — |
| Draw snapshot | `GET <base>data/draws/us-powerball.json` | `NetworkFirst` (`p4-draws`) | falls back to cache |
| Navigation | `request.mode === 'navigate'` | `NetworkFirst` (`p4-pages`) | — |
| Ingest newer | data branch last id 2060, bundled 2052 | `public/data/draws/<f>` = data-branch file | — |
| Ingest older | data branch last id 2040, bundled 2052 | bundled kept, log line names the file | — |
| Ingest corrupt / missing | unparsable JSON, or no data-branch dir | bundled kept, exit 0 | logged |
| Ingest new file | data-branch file not bundled | copied | — |

</intent-contract>

## Code Map

- `web/vite.config.ts:31-58` -- inline `workbox` block: `globPatterns`, 4 `runtimeCaching` rules; the covering rule matches `pathname.includes('/data/covering/')`, so `index.json` is included. Replace with imports from the new module; add `includeManifestIcons: false` (VitePWA option).
- `web/scripts/build-covering-designs.mjs:211-226` -- writes `k<k>.json` (`JSON.stringify({designs})`) and `index.json` `{version:1, designs}`. Add `hashes: {"<k>": sha256(fileText).slice(0,16)}` computed from the exact string written (`createHash` already imported l.17).
- `web/public/data/covering/index.json` -- add `hashes` now from the current `k4,k5,k6,k7,k15.json` bytes (one-off, same rule as the generator; no regeneration).
- `web/src/storage/loader.ts:33-43` -- `CoveringIndexEntry`, `fetchCoveringIndex`, `fetchCoveringDesigns(k)`. Index type gains `hashes?: Record<string,string>`; `fetchCoveringDesigns(k, hash?)` appends `?v=<hash>` when given.
- `web/src/ui/views/Wheels.tsx:31-35,94` -- keep `index.hashes` in state; pass `hashes[String(kPrime)]` to `fetchCoveringDesigns`.
- `web/src/ssg/prerender.mjs:37-43` -- alternates only when `route.kind !== 'root'`. For root: 5 `hreflang=<locale>` → `<base><locale>/` plus `x-default` → `<base>`.
- `web/scripts/verify-dist.mjs` -- existing 56-route, 50 MB, `404.html`, HTTP 200, base, external-host checks. Add: 1 GB site total; each route has 5 locale alternates + `x-default`; `sw.js` precache URLs all match `PRECACHE_GLOBS` (or are `manifest.webmanifest`); `sw.js` contains `NetworkFirst` and `CacheFirst`.
- `web/scripts/feeds-lib.mjs:233,267` -- `lastContestId`, `pickBase(bundled, previous)` (previous wins ties). Reuse for ingest.
- `.github/workflows/web-pages.yml:41-55` -- inline ingest `cp`; replace with `node scripts/ingest-draws.mjs ../.data-branch/draws public/data/draws` (after Node setup). Add a `python3 scripts/check_no_pii.py` step guarded by `!inputs.skip-tests`.
- `web/tests/feeds.test.ts` -- has a `spawnSync` sync-script pattern and snapshot fixtures; add ingest rows there.
- `web/tests/engine.test.ts:152-160` -- `publicJson('covering/...')` helper; add the hash-drift test here.

## Tasks & Acceptance

**Execution:**
- `web/scripts/pwa-caching.mjs` (+ `pwa-caching.d.mts`) -- new: export `PRECACHE_GLOBS` (`['assets/**/*.{js,css,woff2}','data/rules/*.json']`) and `runtimeCaching` (matrix order: versioned covering `CacheFirst` → `/data/covering/` `NetworkFirst` → draws `NetworkFirst` → navigate `NetworkFirst`, cache names unchanged). This is the single source for the config and the tests.
- `web/vite.config.ts` -- use the module and set `includeManifestIcons: false`.
- `web/scripts/build-covering-designs.mjs`, `web/public/data/covering/index.json` -- add `hashes`.
- `web/src/storage/loader.ts`, `web/src/ui/views/Wheels.tsx` -- versioned table fetch.
- `web/src/ssg/prerender.mjs` -- root alternates.
- `web/scripts/ingest-draws.mjs` -- new: `<data-branch-draws-dir> <public-draws-dir>`. Pick per file with `pickBase(bundled, branch)`. Print a summary of ingested, kept-bundled and skipped files. Exit 2 on a usage error and 0 otherwise.
- `.github/workflows/web-pages.yml` -- ingest via the script; PII gate.
- `web/scripts/verify-dist.mjs` -- new gates above.
- `web/tests/pwa.test.ts` -- new: each matrix row through `runtimeCaching[i].urlPattern` (first match wins) at base `/` and `/p4lottery/`; `PRECACHE_GLOBS` excludes html, draws, covering and png.
- `web/tests/feeds.test.ts` -- ingest rows: newer, older, corrupt, missing dir, new file, usage error. Use Powerball and Mega-Sena snapshots plus a Lotofácil file.
- `web/tests/engine.test.ts` -- every `hashes[k]` equals the sha256 prefix of `covering/k<k>.json`, and each `k` in `designs` has a hash.
- `CHANGELOG.md` -- `[Unreleased]` entry.

**Acceptance Criteria:**
- Given `web/`, when `npm run build` and `npm run build:project-site` run, then both emit 56 routes. `verify-dist` passes with the new precache, `hreflang` and size gates at base `/` and `/p4lottery/`.
- Given a built `dist/sw.js`, when its precache list is read, then it holds only `assets/**/*.{js,css,woff2}`, `data/rules/*.json` and `manifest.webmanifest`.
- Given a changed `k6.json`, when the generator runs, then `index.json` holds a new hash. The Wheels view then fetches a new `?v=` URL, so `CacheFirst` cannot serve the old table.
- Given the Pages workflow, when a data branch exists, then each snapshot in `web/public/data/draws/` has a last contest id `>=` its bundled value before the build. Deploy stays `configure-pages` → `upload-pages-artifact` (`retention-days: 1`) → `deploy-pages` with `workflow_dispatch`.
- Given `web/`, when `npx tsc --noEmit -p tsconfig.json` and `npx vitest run` run, then all pass.

## Spec Change Log

## Review Triage Log

### 2026-12-04 — Review pass
- verdicts: 25 findings — high 0, medium 1, low 20, false 4, maybe-false 0
- findings:
  - `[low]` `[patch]` (blind) 1 GB check tests the same `total` as the 50 MB check (dead code) — deleted; docstring and CHANGELOG say the Pages artifact is the whole site, so 50 MB also bounds 1 GB.
  - `[low]` `[patch]` (blind) root `x-default` = root but hubs `x-default` = `en-US/` (inconsistent cluster) — hub routes now point `x-default` at the root chooser; game routes unchanged.
  - `[low]` `[reject]` (blind) `verify-dist` checks `hreflang` presence, not targets — `prerender.mjs` is the only generator; target checks add parsing branches for a state not shown.
  - `[low]` `[reject]` (blind) `LOCALES` duplicated in `verify-dist` — `prerender.mjs` already held a copy; importing the TS contracts from the plain `node` build step needs strip-types on every build; more than a direct fix.
  - `[low]` `[reject]` (blind) ingest accepts any JSON with a `draws` array (no schema/slug/integrity check) — data branch is written only by `sync-draws.mjs`; a wrong-but-parsable file is an unshown state; schema validation adds guards.
  - `[low]` `[reject]` (blind) PII step skipped on data refresh and no `PII_BLOCKLIST` secret — scanner reads only `.py/.yaml/.yml/.toml/.md`, so it never reads JSON snapshots; data refreshes change only snapshots; `ci.yml` already runs it on code changes.
  - `[low]` `[reject]` (blind) old unversioned entries linger in `p4-covering` — they count against `maxEntries: 24` until evicted; negligible; after the cache-name patch they also serve as offline fallback.
  - `[low]` `[patch]` (blind) self-contained `urlPattern` test exercises one URL only — now runs each rebuilt function on versioned table, `index.json`, draws and navigate.
  - `[low]` `[reject]` (blind) `verify-dist` gates and `globToRegExp` have no unit tests / glob gaps (`?`, unclosed `{`) — current globs use none of those; gates were checked by a deliberately broken `dist` during implementation.
  - `[low]` `[patch]` (blind) `not.toMatch` loop after exact `toEqual` cannot fail — deleted.
  - `[false]` `[reject]` (blind) empty `draws` can replace a bundled snapshot — `lastContestId([])` is 0, so a non-empty bundled file wins `pickBase`; a corrupt bundled file reads as `null` and `lastContestId(null)` is 0.
  - `[low]` `[reject]` (edge) tie with a shorter data-branch history overwrites the bundled file — sync starts from `pickBase(bundled, previous)`, so the branch is a superset in normal runs; guard covers an unshown state.
  - `[low]` `[reject]` (edge) malformed ids with no bundled file get copied — all 10 games ship a bundled file; unshown state.
  - `[false]` `[reject]` (edge) empty data-branch file ingested when bundled exists — bundled file with draws has a higher last id and is kept (same refutation as the blind row).
  - `[low]` `[patch]` (edge) after the SW update, offline Wheels misses `index.json` stored in old `p4-covering` — the NetworkFirst covering rule now uses `cacheName: 'p4-covering'`.
  - `[low]` `[patch]` (edge claim) separate 1 GB budget claim — same as the first blind row.
  - `[low]` `[reject]` (edge claim) PII gate does not scan `web/` content — same as the blind PII row.
  - `[low]` `[patch]` (edge claim) "cache names unchanged" broken by `p4-covering-index` — removed by the cache-name patch.
  - `[medium]` `[patch]` (verification-gap) `fetchCoveringDesigns` `?v=` URL and its CacheFirst routing untested — new `web/tests/loader.test.ts` stubs `fetch`, asserts versioned and plain URLs, and routes the versioned URL to `CacheFirst`.
  - `[low]` `[patch]` (verification-gap other) dead 1 GB check — same as the first blind row.
  - `[low]` `[patch]` (intent) deploy AC needs a real Pages run, which the agent cannot do — finalized as `awaiting-operator` with `operator_actions`.
  - `[low]` `[reject]` (intent) caching is tested on the source module, not routing inside `sw.js` — the serialization test proves the functions survive stringification; `verify-dist` checks the built precache list and handlers.
  - `[low]` `[patch]` (intent) size budgets checked as one quantity — same as the first blind row.
  - `[false]` `[reject]` (intent) builds not shown to run — both `npm run build` and `npm run build:project-site` ran: 56 routes each, `verify-dist` passed.
  - `[false]` `[reject]` (intent) no commit / finalization — the audit ran before the finalize step; this run commits and sets `awaiting-operator`.

## Design Notes

Workbox stringifies `urlPattern` functions into `sw.js`, so each function must use only its arguments. Example: `({ url }) => /\/data\/covering\/k\d+\.json$/.test(url.pathname) && url.searchParams.has('v')`. `CacheFirst` keys include the query string, so a new hash is a new cache entry. `expiration.maxEntries: 24` evicts the old entries.

The `pickBase` tie rule (previous wins) comes from Story 6.3. Here the data branch is "previous", so on a tie the data-branch file wins and keeps its `freshness`/`integrity` stamps.

## Verification

**Commands:**
- `cd web && npx tsc --noEmit -p tsconfig.json` -- expected: exit 0
- `cd web && npx vitest run` -- expected: all tests pass
- `cd web && npm run build && npm run build:project-site` -- expected: 56 routes each, `verify-dist` passes
- `python3 scripts/check_no_pii.py` -- expected: exit 0

## Auto Run Result

Status: awaiting-operator

**Summary:** The 56-route SSG, base-path builds and the Pages workflow already existed. Story 6.4 closed the remaining contract gaps:
- Covering tables are versioned by content hash (`index.json` `hashes`, `k<k>.json?v=<hash>`). Only versioned tables use `CacheFirst`; `index.json` and unversioned tables use `NetworkFirst`, all in the existing `p4-covering` cache.
- The precache holds only the JS/CSS shell, `.woff2` fonts, `DrawRulesV1` and `manifest.webmanifest` (no manifest icons). The tiers live in one module, `web/scripts/pwa-caching.mjs`.
- The root route and hubs form one `hreflang` cluster with `x-default` at the root chooser. Game routes keep `x-default` at `en-US/<game>/`.
- The Pages build ingests data-branch snapshots through `ingest-draws.mjs`, monotonic per file via `pickBase`.
- `verify-dist` gates the precache list, `hreflang` on all 56 routes and the 50 MB artifact. The Pages workflow gains a PII step.
- The agent cannot push, enable Pages or run the workflow. Those steps are listed under `operator_actions`.

**Files changed:**
- `.github/workflows/web-pages.yml`: fetch data branch, then `ingest-draws.mjs` after Node setup; PII step.
- `CHANGELOG.md`: `[Unreleased]` entry.
- `web/public/data/covering/index.json`: `hashes` per `k` (tables unchanged).
- `web/scripts/build-covering-designs.mjs`: writes `hashes` from the exact table text.
- `web/scripts/ingest-draws.mjs`: new monotonic ingest.
- `web/scripts/pwa-caching.mjs` + `.d.mts`: precache globs and runtime tiers.
- `web/scripts/verify-dist.mjs`: precache, `hreflang` and handler gates.
- `web/src/ssg/prerender.mjs`: root and hub `hreflang` alternates.
- `web/src/storage/loader.ts`, `web/src/ui/views/Wheels.tsx`: versioned table fetch.
- `web/vite.config.ts`: uses the tiers module, `includeManifestIcons: false`.
- `web/tests/pwa.test.ts`, `web/tests/loader.test.ts` (new), `web/tests/feeds.test.ts`, `web/tests/engine.test.ts`: matrix rows, versioned URL, ingest cases, hash drift.

**Review findings:** 25 in total: 0 high, 1 medium, 20 low, 4 false.
- Patched (by root entry): the `?v=` loader test (medium); dead 1 GB check removed; `hreflang` `x-default` aligned for hubs; covering NetworkFirst rule reuses `p4-covering`; stronger serialization test and a redundant assertion deleted; operator finalization.
- Deferred: none.
- Rejected: `hreflang` target checks, duplicated `LOCALES`, ingest schema validation, PII step scope, lingering old cache entries, `globToRegExp` gaps, short-history tie, malformed ids without a bundled file, `sw.js` routing test (reasons in the Review Triage Log); 4 `false` rows with refutations.

**Follow-up review recommendation:** false. Patched entries by verdict: high 0, medium 1, low 6.

**Verification:**
- `npx tsc --noEmit -p tsconfig.json`: OK.
- `npx vitest run`: 13 files, 376 tests pass.
- `npm run build`: 56 routes, `verify-dist` passes (2.02 MB, base `/`).
- `npm run build:project-site`: 56 routes, `verify-dist` passes (2.03 MB, base `/p4lottery/`).
- `python3 scripts/check_no_pii.py`: passes.

**Residual risks:**
- The ingest step, the PII step and the deploy have not run on a GitHub-hosted runner.
- The generator's hash code has not run, because covering tables were not regenerated; `engine.test.ts` guards hash drift.
- The service-worker upgrade path (old `CacheFirst` entries to the new tiers) was not exercised in a real browser.

## Operator Confirmation

Confirmed 2026-12-05: the external actions this story owed were carried out.

- Push main to GitHub so the updated Web Edition - GitHub Pages workflow and the ingest script reach the default branch.
- In repository Settings > Pages, set Source to GitHub Actions (not Deploy from a branch).
- Run the Web Edition - GitHub Pages workflow once from the Actions tab (workflow_dispatch) and confirm the build, PII and deploy steps pass.
- In that run's log, confirm the ingest-draws step reports ingested/kept/skipped counts and verify-dist reports 56 routes below 50 MB at the Pages base path.
- Open the deployed site and confirm /, one /<locale>/ hub and one /<locale>/<game>/ route return HTTP 200 at the published base URL.

_Appended by the bmad-loop orchestrator (`bmad-loop confirm`, #335): a human confirmed these external actions out of band, and the story was advanced from `awaiting-operator` to `done`._

## Criteria from epics.md

As a user discovering the app via search or sharing a localized game link,
I want every localized hub and game URL to return HTTP 200 with localized metadata, tiered offline caching, and zero-bloat GitHub Pages deployment,
So that deep links work reliably on root or `/<repo>/` paths, search engines index every locale, and daily data updates never bloat the repository.

**Acceptance Criteria:**
- **Given** the 5 launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`) and 10 launch adapters
- **When** `npm run build` executes in `web/`
- **Then** a zero-extra-framework Vite 8 SSR (`vite build --ssr`) + `react-dom/server` prerender script in `web/src/ssg/` emits **56** real pre-rendered `index.html` files — `/` (site root locale chooser/redirect), 5 `/<locale>/` locale hubs, and 50 `/<locale>/<game>/index.html` routes (using `<cc>-<game>` slugs via `toUrlSlug()`) — with localized `<title>`, `<meta name="description">`, `hreflang` alternates, `<html lang="..." dir="ltr|rtl">`, `import.meta.env.BASE_URL` resolution for root and `/<repo>/` project-site paths, `?view=<tool>` query routing (reserving `window.location.hash` exclusively for `#v1=`), and deterministic `dashboard` hydration before client-only `?view=`/`#v1=` activation (zero `404.html` redirect hacks and zero `HashRouter` URLs per `AD-5`)
- **And** `vite-plugin-pwa@2.0.0` enforces tiered caching (`AD-6`): `Precache` only the shared JS/CSS app shell, self-hosted `.woff2` fonts, and `DrawRulesV1`; `NetworkFirst` (falling back to cache/Dexie) for mutable draw snapshots; `CacheFirst` for immutable versioned `CoveringDesignV1` tables; plus a non-disruptive SW update prompt
- **And** the GitHub Actions workflow deploys via `actions/configure-pages` → `actions/upload-pages-artifact` (`retention-days: 1`) → `actions/deploy-pages`, ingesting snapshots at CI build time from the locked **single-commit force-pushed orphan `data` branch** into `web/public/data/` (never browser-fetched from GitHub Releases) with `workflow_dispatch` support, initial artifact `< 50 MB`, and total published site size `< 1 GB`.
