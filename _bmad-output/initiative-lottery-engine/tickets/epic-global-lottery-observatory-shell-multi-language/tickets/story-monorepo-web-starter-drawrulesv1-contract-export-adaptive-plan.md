---
ticket: 1
status: done
title: 'Story 6.1: Monorepo web/ starter, DrawRulesV1 contract export and adaptive Observatory tokens'
type: 'feature'
created: '2026-12-04'
baseline_revision: '9eec89f4c3b8972e4dbae9c1dc52223d227bf98e'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/_bmad-output/initiative-lottery-engine/archive-v6/epic-6-context.md'
  - '{project-root}/DESIGN.md'
warnings: [oversized]
deferred:
  - summary: >-
      Exporter override tables (MAX_PICK, ERAS, BONUS_IDS, Lotomania drawCount 20 / pick 50) are not cross-checked against the engine's own DrawRules/GameDefinition behavior.
    evidence: |-
      The tables moved unchanged from scripts/export_web_data.py. Tests pin the output to the committed JSON and check a few archetype fields only. A divergence from engine/ rules would go unnoticed.
    location: >-
      web/scripts/export-draw-rules.py
    severity: low
---

<intent-contract>

## Intent

**Problem:** `web/` already exists (built 2026-12-01 from an earlier spec) and covers most of Story 6.1, but it deviates from the story's contract: the `DrawRulesV1` exporter lives in root `scripts/export_web_data.py` instead of `web/scripts/export-draw-rules.py`; `toUrlSlug()` is a blind string replace and two build scripts bypass the helpers with `replace('/', '-')`; tokens live in `global.css` (no `tokens.css`) and one Light token (`accent-tint`) drifts from `DESIGN.md`; Dependabot bumped the pins to `typescript@7` and `vitest@5`, against the required `5.x` / `4.x`.

**Approach:** Close each gap in place, without a rewrite: extract the rules exporter into `web/scripts/export-draw-rules.py` (root exporter delegates to it), make `contracts/` the only slug converter (validated against the registered list), split tokens into `web/src/styles/tokens.css` guarded by a test against `DESIGN.md`, restore the version pins, and stop Dependabot from re-bumping those two majors.

## Boundaries & Constraints

**Always:** `<cc>/<game>` is the only internal key; `<cc>-<game>` appears only in URL segments and `web/public/data/` filenames. Generated `web/public/data/rules/*.json` stay byte-identical (no behavior change). Read and write existing tracked files as bytes (mixed CRLF/LF repo). Keep all 183 existing web tests and `tsc --noEmit` green. Generic mock data only; `python3 scripts/check_no_pii.py` passes.

**Never:** No new CLI or `bin` entry in `web/`; no Playwright/dispatch code in `web/`; no external font CDN; no `comlink`, no Pyodide; no physical `left`/`right` CSS properties; no edits to `sprint-status.yaml`; no rewrite of the existing engine, worker, UI views or SSG beyond the slug-helper call sites.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Export all rules | `python3 web/scripts/export-draw-rules.py --out <dir>` | 10 `<cc>-<game>.json` + `index.json` (`{"slugs": [...10]}`) | No error expected |
| Lotomania | `br/lotomania` | `mainPool.min=0,max=99,drawCount=20,minPick=maxPick=50,zeroPad=2` | — |
| Powerball | `us/powerball` | main `1..69` draw 5; one bonus pool `1..26` draw 1 | — |
| Dupla Sena | `br/dupla-sena` | `drawsPerEvent=2` | — |
| Dia de Sorte | `br/dia-de-sorte` | one categorical pool `month` with codes 1..12 | — |
| Unknown slug export | registry lacks a slug | non-zero exit, message names the slug | `SystemExit` |
| `toUrlSlug('us/powerball')` | registered | `us-powerball` | — |
| `toUrlSlug('xx/nope')` | unregistered | throws `Error` naming the slug | throw |
| `fromUrlSlug('us-nope')` / `'br-mega/sena'` | unregistered / malformed | `null` | — |
| `validateDrawRules(bad)` | e.g. `min > max`, `drawCount > pool size`, `drawsPerEvent < 1` | non-empty list of error strings | returns errors, never throws |

</intent-contract>

## Code Map

- `scripts/export_web_data.py:38-152` -- holds `LAUNCH_SLUGS`, `MAX_PICK`, `ERAS`, `BONUS_IDS`, `MONTHS`, `url_slug`, `build_rules`; `main()` (l.684) writes rules, draws, fixtures. Move the rules part out; keep draws/fixtures/golden here and import `build_rules`/`LAUNCH_SLUGS` from the new file via `importlib.util.spec_from_file_location` (hyphenated filename).
- `engine/adapters/registry.py` -- `registry.get_game(slug)`: the Python single source of truth (read-only).
- `web/src/contracts/index.ts:9-24,184-198` -- `LAUNCH_SLUGS`, `toUrlSlug` (blind replace today), `fromUrlSlug`. File has no imports and only erasable TS syntax, so Node can load it with `--experimental-strip-types`.
- `web/src/ssg/prerender.mjs:23,35` and `web/scripts/sync-draws.mjs:23` -- blind `replace('/', '-')` call sites to route through `toUrlSlug`.
- `web/src/ssg/entry-server.tsx` -- SSR bundle entry that prerender imports; re-export `toUrlSlug` from here for prerender.
- `.github/workflows/web-data-sync.yml:51` -- runs `node scripts/sync-draws.mjs` (Node 22 in CI); `ci.yml:49,134` and `web-pages.yml:12` reference `scripts/export_web_data.py` path filters.
- `web/src/styles/global.css:1-176` -- `@font-face` blocks + `:root` Light tokens + Dark (`prefers-color-scheme` and `[data-theme='dark']`); rest is base styles. Imported once in `web/src/main.tsx:6`.
- `DESIGN.md` frontmatter `colors:` -- authoritative Light keys and `*-dark` keys; `chart-band-p10-p90` maps to CSS `--chart-band`. CSS-only extras (`--accent-text`, `--control-border`, `--shadow-offset`, `--backdrop`) are allowed.
- `web/package.json`, `web/package-lock.json` -- `typescript ~7.0.2`, `vitest ^5.1.2` (Dependabot commits `ceb2ce5`, `28ff05d`); `node_modules` already holds 5.9.3 / 4.1.12.
- `.github/dependabot.yml` `/web` entry -- add `ignore` rules for the two majors.
- `web/tests/storage.test.ts:22-25`, `web/tests/site.test.tsx` -- existing slug tests to extend; `tests/` (pytest root) for the Python test.

## Tasks & Acceptance

**Execution:**
- `web/scripts/export-draw-rules.py` -- create: stdlib-only exporter with the moved constants and `build_rules`, an `export_rules(out_dir)` function and `main()` (`--out`, default `web/public/data`) writing `rules/<cc>-<game>.json` (indent as today) and `rules/index.json`; docstring states it is a build-time generator, not a CLI product -- story-mandated location, single rules source.
- `scripts/export_web_data.py` -- delegate: load the new module via importlib, drop the duplicated constants/`build_rules`, call `export_rules(out)` from `main()` -- one source, `npm run data` unchanged.
- `web/package.json` -- add `"rules": "python3 scripts/export-draw-rules.py"`; pin `typescript` `~5.9.3`, `vitest` `^4.1.12`; run `npm install` so `package-lock.json` matches -- AC version pins.
- `.github/dependabot.yml` -- `/web` entry: ignore `typescript` `>=6` and `vitest` `>=5` -- keep pins from drifting.
- `web/src/contracts/index.ts` -- `toUrlSlug` throws on unregistered slugs; add `isGameSlug` and `validateDrawRules(x: unknown): string[]` (pool bounds, `drawCount <= size`, `minPick<=maxPick`, `drawsPerEvent>=1`, slug registered, categorical codes unique) -- contracts enforce the key.
- `web/src/ssg/entry-server.tsx`, `web/src/ssg/prerender.mjs` -- re-export and use `toUrlSlug` -- remove blind replace.
- `web/scripts/sync-draws.mjs`, `.github/workflows/web-data-sync.yml` -- import `toUrlSlug` from `../src/contracts/index.ts`; run with `node --experimental-strip-types` -- remove blind replace.
- `.github/workflows/ci.yml`, `.github/workflows/web-pages.yml` -- add `web/scripts/export-draw-rules.py` beside the existing exporter path filters -- CI triggers.
- `web/src/styles/tokens.css`, `web/src/styles/global.css`, `web/src/main.tsx` -- move `@font-face` + all token blocks into `tokens.css`, fix `--accent-tint` Light to `#fceae2`, import `tokens.css` before `global.css` -- AC tokens file.
- `web/tests/contracts.test.ts` -- new: slug matrix rows; every `public/data/rules/*.json` passes `validateDrawRules` and its filename equals `toUrlSlug(rules.slug)`; `index.json` slugs equal `LAUNCH_SLUGS`; archetype rows from the I/O matrix.
- `web/tests/tokens.test.ts` -- new: parse `DESIGN.md` `colors:`; every Light key equals `:root` value and every `-dark` key equals the value in both dark blocks (`prefers-color-scheme` and `[data-theme='dark']`) of `tokens.css` (case-insensitive); fonts are `.woff2` under `src/assets/fonts`; no `http(s)://` in `tokens.css`/`global.css`/`index.html` font rules; no physical `margin|padding|border-(left|right)` or `left:/right:` in `src/**/*.css`; `package.json` has no `bin`, no `comlink`/`pyodide`/`playwright` deps.
- `tests/test_web_export_draw_rules.py` -- new pytest: run `export_rules(tmp_path)`; 10 files, archetype rows, output equals committed `web/public/data/rules/*.json`.

**Acceptance Criteria:**
- Given a clean checkout, when `python3 web/scripts/export-draw-rules.py --out <tmp>` runs, then it writes valid `DrawRulesV1` JSON for all 10 adapters, identical to the committed files.
- Given `web/`, when `npx tsc --noEmit` and `npx vitest run` run, then both pass with TypeScript 5.x and Vitest 4.x reported.
- Given the built app, when served, then fonts load only from same-origin `.woff2` assets and Light/Dark colors equal `DESIGN.md`.
- Given the repo, when `python3 scripts/check_no_pii.py` runs, then it passes.

## Spec Change Log

## Review Triage Log

### 2026-12-04 — Review pass
- verdicts: 27 findings — high 0, medium 6, low 16, false 5, maybe-false 0
- findings:
  - `[medium]` `[patch]` (blind) `py_ignore` drops `web/`, so the new pytest never runs in CI; the added `web_match` entry is redundant — grouped with the CI rules-drift entry: the web job now runs `diff -r "$RUNNER_TEMP/web-data/rules" web/public/data/rules`, and the redundant `web_match` alternative is removed.
  - `[low]` `[patch]` (blind) exporter docstring says "stdlib only", but the registry imports PyYAML — docstring corrected to name the engine dependencies.
  - `[low]` `[patch]` (blind) no test runs the script entry point that the AC names — added `test_script_entry_point` (subprocess, `--out tmp_path`).
  - `[low]` `[reject]` (blind) `export_rules(out, subset)` overwrites `index.json` with the subset — the only callers are `main()` (full list) and a test that uses `tmp_path`. A developer would rarely hit this, and the fix adds a branch.
  - `[medium]` `[patch]` (blind) no test covers the `.ts` import from `sync-draws.mjs` under Node type stripping — grouped with the strip-types entry: a vitest test spawns `node --experimental-strip-types` to import `src/contracts/index.ts`, and a header comment requires the file to stay import-free and erasable-only.
  - `[low]` `[reject]` (blind) the token test checks only one direction (no allow-list check for CSS-only extras) — the spec allows the extras, and the fix adds an allow-list mechanism for drift a developer would rarely cause.
  - `[low]` `[patch]` (blind) the logical-properties guard misses `text-align`, `float`, `clear` and corner radii — no current violations (grep is clean); the regex is extended.
  - `[low]` `[reject]` (blind) `validateDrawRules` skips currency, enum and era fields — no current caller passes untrusted rules (the runtime reads generated files). Import validation belongs to Story 6.3, and widening the validator adds surface.
  - `[false]` `[reject]` (blind) `toUrlSlug` throwing can crash UI render sites — every render-time slug is registered: catalog entries come from rules, `#v1=` pack slugs are validated against `LAUNCH_SLUGS` in `storage/urlpack.ts:66`, and `fetchDraws` is already `async` (it rejects, it does not throw synchronously).
  - `[low]` `[reject]` (blind) the Python test uses a plain replace for the expected names; `fromUrlSlug` is linear; `LAUNCH_SLUGS` is duplicated in Python and TS — the test oracle is independent by design, the scan covers 10 items, and the duplication existed before and is pinned by the `index.json == LAUNCH_SLUGS` test.
  - `[low]` `[reject]` (blind) the Dependabot ignore rules give no rationale or end date — the comment names the Story 6.1 pins. Cosmetic.
  - `[low]` `[patch]` (blind) no CHANGELOG entry — added an `[Unreleased]` → Changed entry.
  - `[low]` `[reject]` (blind) `assert` on the importlib spec is stripped by `python -O` — the scripts never run under `-O`. Negligible.
  - `[false]` `[reject]` (edge) `sync-draws` throws on an unregistered feed slug — all 3 feeds in `data-feeds.json` are registered. A loud failure on a config error the program cannot reach is correct behavior, and CI writes to a temp dir, so a failed job pushes nothing.
  - `[medium]` `[patch]` (edge) CI does not verify a change to only the exporter or the rules files — same CI group; fixed by the rules diff in the web job, which `web/**` triggers.
  - `[low]` `[patch]` (edge) stdlib-only claim — same as the docstring row; corrected.
  - `[medium]` `[patch]` (verification-gap) the committed rules can drift from the generator for 6 slugs that the fixtures do not cover, and CI stays green — the web job now diffs the rules.
  - `[medium]` `[patch]` (verification-gap) nothing in CI runs the type-stripping import — the vitest spawn test now runs in the web job.
  - `[low]` `[patch]` (verification-gap other) redundant `web_match` entry — removed.
  - `[false]` `[reject]` (verification-gap other) an unregistered feed crashes sync — same refutation as the edge row.
  - `[medium]` `[patch]` (intent) the TS slug list agrees with the Python registry only through the committed JSON — the CI rules diff now ties the committed JSON to a fresh registry export on every web change.
  - `[low]` `[defer]` (intent) exporter overrides (`MAX_PICK`, `ERAS`, Lotomania 20/50) are not compared with engine behavior — they existed before the story and moved unchanged.
  - `[low]` `[reject]` (intent) tokens use in CSS Modules, the served build and `tabular-nums` are not asserted — checked by hand: `npm run build` emits the corrected token and self-hosted `.woff2` only. A built-output test would be heavy.
  - `[low]` `[patch]` (intent) the "no Playwright" check scans only dependencies — added a source scan of `web/src/**/*.{ts,tsx,mjs}`.
  - `[low]` `[reject]` (intent) only the TS/Vitest pins are asserted — the other pins in `package.json` are already exact and were not changed by this story.
  - `[false]` `[reject]` (intent) the PII scan is not exercised by the diff — `python3 scripts/check_no_pii.py` ran and passed during verification. It also runs in pre-commit and CI.
  - `[false]` `[reject]` (intent) out-of-surface changes (`fetchRules` async, `npm run rules`, Dependabot, CI filters) — descriptive only, with no bad outcome. Each one supports an AC.

### 2026-12-04 — Review pass
- verdicts: 36 findings — high 0, medium 0, low 26, false 10, maybe-false 0
- findings:
  - `[false]` `[reject]` (blind) `toUrlSlug` throwing can crash `App.tsx`/`Settings.tsx` render — carried: every render-time slug is registered (catalog from rules, `#v1=` packs checked in `storage/urlpack.ts`); code unchanged since the last pass.
  - `[false]` `[reject]` (blind) one unregistered feed stops the whole sync — carried: all feeds in `data-feeds.json` are registered, and a loud failure on an unreachable config error is correct. This pass also adds a test that every feed slug is registered.
  - `[low]` `[reject]` (blind) Python `url_slug` accepts any engine slug while TS accepts only `LAUNCH_SLUGS` — the only callers pass `LAUNCH_SLUGS` or a test subset; a developer would rarely hit it, and the fix adds a second check.
  - `[low]` `[reject]` (blind) `export_rules` writes file by file and never prunes stale files — generated output is tracked in git, so a partial write shows in `git status`; the fix adds build-then-write and prune logic for a rare failure.
  - `[low]` `[reject]` (blind) `validateDrawRules` skips eras, `zeroPad`, `currency`, pool-id uniqueness and accepts `Infinity` — carried for the field coverage (import validation is Story 6.3). `Infinity` cannot come from `JSON.parse`, the only source of rules.
  - `[low]` `[reject]` (blind) the validator tests miss some branches (jurisdiction, `min < 0`, non-integer, negative cost) — no defect shown; each branch is a one-line guard, and adding cases is test volume, not a fix.
  - `[low]` `[reject]` (blind) token test reads `#hex` only, skips `--shadow-offset`/`--backdrop` and the CSS-only extras — carried (allow-list rejected); those tokens have no `DESIGN.md` key to compare with.
  - `[false]` `[reject]` (blind) `tokens.css` repeats the dark palette — CSS cannot merge a `prefers-color-scheme` media rule and a `[data-theme='dark']` selector into one block; the test checks both blocks against `DESIGN.md`.
  - `[false]` `[reject]` (blind) `web-pages.yml` misses `engine/adapters/**` — Pages deploys the committed JSON; an engine change reaches the site only after the rules are regenerated under `web/**`, which triggers the deploy.
  - `[low]` `[reject]` (blind) no stated rationale or end date for the TS 5.x / Vitest 4.x pins — carried: the Dependabot comment names the Story 6.1 pins. Cosmetic.
  - `[low]` `[reject]` (blind) `sync-draws.mjs` has no npm entry, and the flag warns on Node ≥22.18 — the header documents the command; the warning is harmless; the new spawn test now covers the flag and the import.
  - `[low]` `[reject]` (blind) CHANGELOG entry has no commit hash and no breaking-change note — cosmetic; `toUrlSlug` has no external consumers.
  - `[low]` `[reject]` (blind) `assert` on the importlib spec under `-O`; `PARITY_SLUGS` not checked as a subset of `LAUNCH_SLUGS` — carried for `assert`; a non-launch parity slug would still build, because `build_rules` checks the registry.
  - `[low]` `[reject]` (blind) tests hard-code `10` and spawns have no timeout — a new game fails loudly with a count mismatch; the job has a 20-minute timeout. The new feeds spawn test sets a 30 s timeout.
  - `[false]` `[reject]` (edge) `sync-draws` throws on an unregistered feed slug — carried, as the blind row above.
  - `[low]` `[reject]` (edge) unregistered slug after valid ones leaves the output half-updated — same root as the blind `export_rules` row; rejected for the same reason.
  - `[low]` `[reject]` (edge) duplicate slugs in the `slugs` argument — the only caller passes `LAUNCH_SLUGS`, pinned by the `index.json == LAUNCH_SLUGS` test.
  - `[false]` `[reject]` (edge) `ticketCost: Infinity` passes validation — JSON cannot encode `Infinity`, and rules only come from JSON files.
  - `[low]` `[reject]` (edge) malformed `matrixEras` entries pass validation — carried (era fields belong to Story 6.3 import validation).
  - `[low]` `[reject]` (edge) duplicate bonus/categorical pool ids pass validation — the spec asks for unique categorical codes; no untrusted input exists until Story 6.3, and the fix widens the validator.
  - `[low]` `[patch]` (edge) the `DESIGN.md` color parser silently skips a line it cannot parse (double quotes, 3- or 8-digit hex), so that token could drift unnoticed — `designColors()` in `web/tests/tokens.test.ts` now throws on any non-blank, non-comment `colors:` line that does not parse.
  - `[low]` `[patch]` (edge) `tests/test_web_export_draw_rules.py` never runs in CI — the web job now installs `pytest` and runs it in a new "Rules exporter entry point" step (`.github/workflows/ci.yml`).
  - `[low]` `[reject]` (edge) a Windows checkout with `core.autocrlf=true` turns the rules JSON into CRLF and breaks the byte comparison — development runs on Linux/WSL and CI on Ubuntu; the fix changes the repo line-ending policy for one path.
  - `[low]` `[patch]` (edge claim) "stdlib-only exporter" — carried: the docstring was corrected last pass; the leftover wording is in the spec, and a spec edit is out of scope.
  - `[low]` `[patch]` (edge claim) the spec says `ci.yml` adds the exporter path filter, but the Python job still ignores `web/` — same group as the CI pytest row; the web job, which `web/**` triggers, now runs the exporter test.
  - `[low]` `[patch]` (verification-gap) `sync-draws.mjs` never runs in any test, though it changed its import and its slug call — `web/tests/feeds.test.ts` now spawns `node --experimental-strip-types scripts/sync-draws.mjs` with every probe ok and an empty data dir (offline, exit 0, `synced 0 new draws`). It also checks that every `data-feeds.json` slug passes `isGameSlug`.
  - `[low]` `[patch]` (verification-gap) the move to `tokens.css` is checked only in source; dropping the `main.tsx` import would ship unstyled pages with CI green — `web/scripts/verify-dist.mjs` now reads the home route's CSS and reports a problem unless it contains `--surface-base:` and `@font-face`.
  - `[low]` `[patch]` (verification-gap) the exporter's `main()` and unknown-slug path have no CI coverage — same group as the CI pytest row; fixed by the new web-job pytest step.
  - `[low]` `[reject]` (verification-gap other) `validateUrlPack` uses `LAUNCH_SLUGS.includes`, not `isGameSlug` — identical behavior; refactor only.
  - `[false]` `[reject]` (verification-gap other) `fetchRules` became `async` — nothing in `web/src` or `web/tests` calls it, so no caller sees a change.
  - `[low]` `[reject]` (intent) Python keeps a second `<cc>-<game>` converter for the `draws/` filenames, not pinned against `toUrlSlug` — the Design Notes explain why Python cannot call the TS helper; both give the same string for every registered slug, and the rules diff pins the rules filenames.
  - `[low]` `[reject]` (intent) the unknown-slug matrix row is tested on the function, not the command — the script takes only `--out`, so the function is the only surface that can reach the error; aligning the matrix row is a spec edit.
  - `[false]` `[reject]` (intent) the new throw is tested on the helper, not at its call sites — carried for render sites; the build runs `prerender.mjs` over all 56 routes, and the new spawn test runs `sync-draws.mjs`.
  - `[false]` `[reject]` (intent) work the intent does not mention (workflows, the import-free constraint, CHANGELOG, pytest) — carried: descriptive only, each item supports an AC.
  - `[low]` `[reject]` (intent) the token test covers colors only, not typography, spacing or radii — carried: the AC and the spec name colors and fonts; fonts are checked as self-hosted `.woff2`.
  - `[false]` `[reject]` (intent) the diff cannot show that the existing tests stay green — the suite ran this pass: 277 tests pass (a superset of the 183). The `sprint-status.yaml` change is the orchestrator's.

## Design Notes

Python cannot call the TS helpers, so the Python exporter keeps its own `<cc>-<game>` filename rule; the TS contract test is the enforcement point (each filename must equal `toUrlSlug(slug)` and every slug must be registered). `sync-draws.mjs` imports the `.ts` contract directly because CI uses Node 22 (type stripping on by default from 22.18, flag-enabled on 22.12+), which avoids a second JS copy of the helpers.

## Verification

**Commands:**
- `cd web && npx tsc --noEmit -p tsconfig.json` -- expected: exit 0
- `cd web && npx vitest run` -- expected: all tests pass, header shows `v4.x`
- `python3 -m pytest tests/test_web_export_draw_rules.py -q` -- expected: pass
- `python3 scripts/export_web_data.py --out "$TMP/x" --fixtures "$TMP/y" && diff -r "$TMP/x/rules" web/public/data/rules` -- expected: no diff
- `cd web && npm run build` -- expected: 56 routes, verify-dist passes
- `python3 scripts/check_no_pii.py` -- expected: exit 0

## Auto Run Result

Status: done (follow-up review pass)

**Summary:** Story 6.1 closed the gaps between the existing `web/` app and the story contract, without a rewrite (commit `14ffdd5f3aec0972e9d9a7c476cbad1b5b75caf8`):
- The `DrawRulesV1` exporter lives in `web/scripts/export-draw-rules.py`, and its output is byte-identical to before.
- `contracts/` is the only TS/JS slug converter, and it checks every slug against the registered list.
- The tokens are split into `tokens.css`, guarded by a test against `DESIGN.md`. The Light `--accent-tint` drift is fixed.
- The TypeScript 5.x and Vitest 4.x pins are restored, with Dependabot guards.

This follow-up pass closed four verification gaps. It made no change to app behavior. No operator-only actions are in scope.

**Files changed in this pass:**
- `web/tests/feeds.test.ts`: runs `sync-draws.mjs` offline under `--experimental-strip-types`, and checks that every `data-feeds.json` slug is registered.
- `web/tests/tokens.test.ts`: the `DESIGN.md` color parser throws on a line it cannot parse.
- `web/scripts/verify-dist.mjs`: the built home CSS must contain `--surface-base:` and `@font-face`.
- `.github/workflows/ci.yml`: the web job installs `pytest` and runs `tests/test_web_export_draw_rules.py`.

**Files changed by the story (first pass):** `web/scripts/export-draw-rules.py`, `scripts/export_web_data.py`, `web/src/contracts/index.ts`, `web/src/ssg/entry-server.tsx`, `web/src/ssg/prerender.mjs`, `web/scripts/sync-draws.mjs`, `web/src/storage/loader.ts`, `web/src/styles/tokens.css`, `web/src/styles/global.css`, `web/src/main.tsx`, `web/package.json`, `web/package-lock.json`, `.github/dependabot.yml`, `.github/workflows/{ci,web-data-sync,web-pages}.yml`, `web/tests/{contracts,tokens,a11y}.test.ts`, `tests/test_web_export_draw_rules.py`, `CHANGELOG.md`.

**Review findings (this pass):** 36 in total: 0 high, 0 medium, 26 low, 10 false.
- Patched: 4 entries (7 rows), all `low`:
  - DESIGN.md parser (1 row)
  - exporter pytest in CI (4 rows, including the carried docstring claim)
  - `sync-draws` spawn test (1 row)
  - built-CSS token check (1 row)
- Deferred: none new. The existing deferred entry is unchanged.
- Rejected: 29 rows. Each reason is in the Review Triage Log. In short:
  - 10 are `false`, mostly carried refutations, plus three new ones: `Infinity` cannot come from JSON, CSS cannot merge the two dark blocks, and Pages deploys only committed JSON.
  - 19 are `low` and either unlikely in everyday use or would add guard complexity. These cover the validator scope (Story 6.3), atomic and pruning writes, CRLF on Windows, the Python slug converter, and cosmetic CHANGELOG or pin notes.
- Patched entries by verdict: high 0, medium 0, low 4.

**Follow-up review recommendation:** false. This was a follow-up pass and it patched no `high` entry.

**Verification:**
- `npx tsc --noEmit -p tsconfig.json`: OK.
- `npx vitest run`: v4.1.12, 10 files, 277 tests pass (2 new).
- `python3 -m pytest tests/test_web_export_draw_rules.py -q`: 9 pass.
- `export_web_data.py` to a temp dir, then `diff -r` against `web/public/data/rules`: no differences.
- `npm run build`: 56 routes, `verify-dist` passes with the new CSS check (1.93 MB).
- `python3 scripts/check_no_pii.py`: passes.

**Residual risks:**
- The new CI step and the `sync-draws` spawn test were run locally on Node 26 only. They have not yet run on the CI runner's Node 22.
- `toUrlSlug` throws. Future callers that pass user-supplied slugs must check with `isGameSlug` first.
- `validateDrawRules` checks structure only. Story 6.3 must extend it before it validates user imports.
- `sprint-status.yaml` has an uncommitted orchestrator change. It is not part of this commit, because the orchestrator owns that file.

## Criteria from epics.md

As a `p4lottery` user opening the web app,
I want a fast, cleanly themed Observatory foundation backed by the exact same universal game rules as `./p4lottery`,
So that every global lottery archetype loads accurately in Light or Dark mode with zero hardcoded pool limits or external font dependencies.

**Acceptance Criteria:**
- **Given** the `p4lottery` monorepo root (`AD-1`)
- **When** the `web/` workspace is initialized with `node >= 22.12.0` (`npm`), `vite@8.4.0`, `react@19.3.1`, `react-dom@19.3.1`, `typescript@5.x` (strict mode), `vitest@4.x`, `react-i18next@18.0.3`, `i18next@27.2.10`, `dexie@4.4.7`, and `vite-plugin-pwa@2.0.0` (zero `comlink`, zero Pyodide in default bundle per `AD-9`)
- **Then** `web/scripts/export-draw-rules.py` exports valid `DrawRulesV1` JSON for all 10 existing BR/US/EU adapters covering all 6 archetypes (including `br/lotomania` `00–99` $N=100$, `us/powerball` `5/69+1/26`, `br/dupla-sena` multi-draw, and `br/dia-de-sorte` categorical), and `web/src/contracts/` enforces `<cc>/<game>` as the sole canonical internal key while converting to/from `<cc>-<game>` URL segments and flat filenames exclusively via `toUrlSlug()` / `fromUrlSlug()` (matched against the registered adapter list, never blind regex)
- **And** `web/src/styles/tokens.css` and CSS Modules (`*.module.css`) implement all `DESIGN.md` Light (`#FAF4EA`) and Dark (`#15121F`) tokens, self-hosted `.woff2` `Space Grotesk` / `Hanken Grotesk` / `JetBrains Mono` fonts (`tabular-nums`, strictly zero external font CDNs per `AD-10`), and CSS Logical Properties (`margin-inline-start`, `border-inline-start`)
- **And** `web/` exposes no competing CLI utility, never embeds desktop Playwright dispatch, and passes `python3 scripts/check_no_pii.py`.
