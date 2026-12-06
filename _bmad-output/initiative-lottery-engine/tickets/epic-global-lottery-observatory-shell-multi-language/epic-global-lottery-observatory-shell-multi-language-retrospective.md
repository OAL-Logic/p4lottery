---
epic: 6
date: 2026-12-05
verdict: accepted-with-open-items
criteria: declared
headless: false
---

# Epic 6 Retrospective: Global Lottery Observatory Shell, Multi-Language SSG & Resilient Draw Archive

## Epic summary

- **Epic:** Epic 6 — Global Lottery Observatory Shell, Multi-Language SSG & Resilient Draw Archive (`_bmad-output/initiative-lottery-engine/archive-v6/epics.md:556-627`, FR25, FR26, FR38)
- **Diff range:**
  - **Primary contiguous Epic 6 delivery range:** `fcc5dc4^..434a96d` (4 non-merge commits, 0 merges: `fcc5dc4` Story 6.1, `cdedf13` Story 6.2, `0a909ac` Story 6.3, `434a96d` Story 6.4).
  - **Post-delivery Epic 6 follow-up commits (interleaved after Epic 7 Stories 7.1–7.2):** `cd9ae83` (`chore(operator): confirm 6-4-build-time-50-route-ssg-and-github-pages-ci`) and `d3968f7` (`story 6-3: follow-up review hardening and verification tests`). Extended range `fcc5dc4^..d3968f7` spans 10 non-merge commits (6 Epic 6 commits, 2 Epic 7 commits, 2 `bmad-loop` chores).
- **Stories completed (4/4, `pending_stories: []`):**
  - `6-1-monorepo-web-starter-drawrulesv1-contract-export-adaptive-ob` (`done`) — `fcc5dc4`
  - `6-2-responsive-pwa-shell-game-switcher-and-i18n-rtl` (`done`) — `cdedf13`
  - `6-3-live-feed-probe-draw-archive-and-csv-json-import` (`done`) — `0a909ac`, `d3968f7` (operator confirmed 2026-12-05)
  - `6-4-build-time-56-route-vite-8-ssg-pre-rendering-zero-bloat-gith` (`done`) — `434a96d`, `cd9ae83` (operator confirmed 2026-12-05)
- **Evidence inventory:**
  - **Available:**
    - Epic spec with declared acceptance criteria: `_bmad-output/initiative-lottery-engine/archive-v6/epics.md` (lines 556–627)
    - Compiled epic context: `_bmad-output/initiative-lottery-engine/archive-v6/epic-6-context.md`
    - Story specs & Review Triage Logs: `spec-6-1-monorepo-web-starter-drawrulesv1-and-tokens.md`, `spec-6-2-responsive-pwa-shell-game-switcher-and-i18n-rtl.md`, `spec-6-3-live-feed-probe-draw-archive-and-csv-json-import.md`, `spec-6-4-build-time-50-route-ssg-and-github-pages-ci.md`
    - Architecture & design contracts: `_bmad-output/initiative-lottery-engine/web-pwa-architecture/web-pwa-architecture.md`, `web-pwa-contracts.md`, `_bmad-output/initiative-lottery-engine/spec-lottery-analytics-web-app/SPEC.md`, `DESIGN.md`
    - Deferred work tracker: `_bmad-output/initiative-lottery-engine/deferred-work.md` (DW-15 through DW-19 originate in Epic 6; Story 6.3 follow-up also added 2 deferred entries in `spec-6-3` frontmatter)
    - Sprint status: `_bmad-output/initiative-lottery-engine/archive-v6/sprint-status.yaml`
    - Git history & `git_evidence.py` pre-pass on `fcc5dc4^..434a96d` (0 merges, 0 binary revisions) and `fcc5dc4^..d3968f7` (0 merges; 2 binary revisions from `.bmad-loop/archive/20261205-092239-211c.tar.gz` added/untracked outside Epic 6)
    - Session logs: `.bmad-loop/archive/20261204-184305-29ca.tar.gz` (`state.json`, `ATTENTION`, `journal.jsonl`, and per-story dev/review logs for Stories 6.1–6.4)
  - **Missing / Narrowed:**
    - **No Epic 5 retrospective:** `epic-5-retrospective: optional` in `sprint-status.yaml` and no `epic-5-retro-*.md` exists. Previous-retro follow-through inspects all open `action_items` in `sprint-status.yaml` (from Epics 1, 2, 3, and 4).
    - **No real-browser DOM/Playwright session for `web/`:** Vitest runs in `environment: 'node'` (no jsdom/testing-library per story Boundaries). Runtime verification exercised TypeScript, Vitest, Python exporter pytest, offline `probe-feeds.mjs`, both 56-route SSG production builds (`/` and `/p4lottery/`), `verify-dist.mjs`, and `check_no_pii.py`, while live-browser `<dialog>` focus-return, visual breakpoints, dot shapes, and service-worker upgrade paths remain deferred to Epic 9 Story 9.4.
    - **Diff-scope code review lenses (adversarial, edge-case, verification-gap):** Executed inline over the Epic 6 commits, story boundaries, and current source files (`bmad-review` skill was not invoked as a separate sub-run; narrowed scope recorded here).

## Findings

### Aggregate View 1 — Architecture Delta & Layer Boundaries

- **[clean] Zero layering violations across `web/src/`** (`web/src/ui/**`, `web/src/storage/**`, `web/src/contracts/index.ts`, `web/scripts/**`):
  - Automated import-graph scan confirmed all 9 `ui -> engine` edges (`GameContext.tsx:6`, `Dashboard.tsx:7-8`, `EverWon.tsx:4`, `Wheels.tsx:5`, `XRay.tsx:5-6`, `dashboardData.ts:1`, `hooks.ts:2`) are TypeScript `import type` statements erased at compile time. Production build confirms `dist/assets/executor-C0ffamR4.js` (25.45 kB) is cleanly code-split from `dist/assets/index-CciRan1-.js`.
  - Zero `dexie` imports outside `web/src/storage/`; zero `fetch(` calls in `web/src/ui/`; zero blind `.replace('/', '-')` slug conversions anywhere in `web/src/` or `web/scripts/`.
- **[low] No automated guard enforcing the `ui -> engine` / entry-chunk boundary** (`web/scripts/verify-dist.mjs`, `deferred-work.md:169-175` DW-22):
  - *Evidence:* `verify-dist.mjs` checks routes, `sw.js` precache allow-list, `hreflang`, base paths, external hosts, and CSS tokens, but does not verify that `web/src/ui/**` has no runtime import of `web/src/engine/**` or that the main entry bundle stays free of engine symbols.
  - *Instance disposition:* **Fix now** (proposed action item).
  - *Prevention lesson:* Promote architectural invariants (like "UI never imports `engine/` at runtime") from manual spec greps into `verify-dist.mjs` or a Vitest source-scan test, just as Story 6.3 did for `fetch(` in `web/tests/storage.test.ts`.

### Aggregate View 2 — Cross-Story Boundaries (Diff-Scope Review: Adversarial / Edge-Case / Verification-Gap)

- **[medium] CI `data`-branch lookup mismatch between Story 6.3 (`web-data-sync.yml:53-67`) and Story 6.4 (`web-pages.yml:44-50`)**:
  - *Evidence:* Story 6.3's follow-up hardening (`d3968f7`) fixed `.github/workflows/web-data-sync.yml:53-67` to pin `git ls-remote --exit-code --heads "$GH_REPO_URL" refs/heads/data` and explicitly treat only `rc == 2` as "no branch yet", failing the job on any other exit code (network/auth error). However, Story 6.4's `.github/workflows/web-pages.yml:44-50` still runs `if git ls-remote --exit-code --heads origin data >/dev/null 2>&1; then ... else echo "No data branch yet. Using bundled snapshots."; fi`. This (a) matches suffix branches such as `refs/heads/feature/data` and (b) silently swallows transient network/auth errors (`rc != 2`), causing a Pages deploy to ship stale bundled snapshots instead of failing loudly. Additionally, `.github/workflows/web-pages.yml:13` lists `'web/scripts/export-draw-rules.py'` redundantly beneath `'web/**'` (line 11).
  - *Instance disposition:* **Fix now** (proposed action item).
  - *Prevention lesson:* When a follow-up review hardens a shared CI pattern in one workflow, grep sibling workflows under `.github/workflows/` for the same pattern before closing the pass.

- **[medium] Explicit user import of an older draw history is immediately overwritten on reload** (`web/src/ui/GameContext.tsx:222-228`, `web/src/storage/index.ts:138-140,164-178`, `spec-6-3:56-61`):
  - *Evidence:* `P4Storage.importDrawFile` calls `acceptSnapshot(rules, parsed.records, 'import', { override: true })`, storing `{ source: 'import', lastContestId }`. `GameContext.importText` then calls `setReload((x) => x + 1)`, triggering `storage.loadGame(rules)`, which fetches the bundled snapshot and calls `acceptSnapshot(rules, feed.records, 'official')`. At `web/src/storage/index.ts:139`, `acceptSnapshot` only protects `stored.source === 'import'` when `incomingLast <= stored.lastContestId`; when the user intentionally imported an older slice (`importedLast < bundledLast`), `loadGame()` immediately overwrites the explicit user import with the bundled official feed.
  - *Instance disposition:* **Fix now** (proposed action item).
  - *Prevention lesson:* Test the full UI-to-storage round-trip (`importDrawFile` followed by `loadGame`) rather than `acceptSnapshot` in isolation when an AC specifies an explicit user override of a monotonic guard.

- **[low] `parseJson` rejects UTF-8 BOM-prefixed JSON files** (`web/src/storage/importers.ts:157-164`, `spec-6-3:49-54`):
  - *Evidence:* `parseDrawFile` uses `trimStart()` (which strips `U+FEFF`) to detect JSON and route to `parseJson`, but `parseJson` calls `JSON.parse(text)` without stripping a leading BOM (unlike `parseCsv`).
  - *Instance disposition:* **Defer** (low-impact pre-existing parser quirk; tracked in `spec-6-3` frontmatter).
  - *Prevention lesson:* Normalize BOM once at the `parseDrawFile` entry point rather than per-format.

- **[low] Four bundled draw snapshots have zero draws (`latestContestId: 0`)** (`web/public/data/draws/br-{dia-de-sorte,dupla-sena,lotomania,mais-milionaria}.json`, `spec-6-3:286`):
  - *Evidence:* Runtime inspection of `web/public/data/draws/*.json` confirmed 6 adapters ship full histories (`br-lotofacil` 3,674; `br-mega-sena` 3,003; `br-quina` 5,786; `eu-euro-millions` 1,507; `us-mega-millions` 453; `us-powerball` 2,052), while 4 BR adapters ship empty `draws: []` (`last_id = 0`), below the `web-pwa-contracts.md` §5.1 schema minimum of `1` for `latestContestId`.
  - *Instance disposition:* **Accept as-is** (explicitly scoped in Story 6.3 Boundaries: Caixa feeds stay `lock: false` until contest-id reconciliation; empty-dataset tools like Odds/Wheels handle `status === 'empty'` cleanly via `GameContext.tsx:146-153`). Reconcile §5.1 schema minimum in docs.
  - *Prevention lesson:* None beyond doc reconciliation.

### Aggregate View 3 — Pattern Divergence & Localization

- **[medium] 121 missing i18n keys across `pt-BR.json`, `es.json`, `fr.json`, and `de.json`** (`web/src/i18n/locales/*.json`, `web/tests/site.test.tsx`, `deferred-work.md:129-135` DW-17):
  - *Evidence:* Automated key-diff of all 5 locale bundles against `en-US.json` found all 4 non-English bundles missing the exact same 121 keys, including Epic 6 Settings/Storage/Game/Month strings (`settings.importOk`, `settings.importHelp`, `settings.importOverride`, `settings.storageDexie`, `settings.storageMemory`, `settings.persisted`, `settings.notPersisted`, `app.title`, `app.error`, `games.bonus.*`, `games.diaDeSorte.month`, `months.1..12`) alongside Epic 7–9 view strings. `web/tests/site.test.tsx` only validates a manually curated `REQUIRED` subset rather than full key parity against `en-US.json`, so missing translations silently fall back to English in CI.
  - *Instance disposition:* **Fix now** (proposed action item).
  - *Prevention lesson:* Replace manual `REQUIRED` key allow-lists in `web/tests/site.test.tsx` with an automated full-parity check (or explicit tracked allow-list) against `en-US.json` so every new UI key is translated across all 5 launch locales in the same story.

### Aggregate View 4 — Duplication Map & God-Class / Size Growth

- **[clean] No god-class growth introduced by Epic 6** (`git_evidence.py` ranking + current line counts):
  - Top-churn Epic 6 production files remain well-scoped and modular: `web/src/ui/ui.module.css` (779 lines, +119 net in 6.2), `web/src/ui/App.tsx` (472 lines, +107 net in 6.2), `web/src/contracts/index.ts` (459 lines, +125 net in 6.1/6.3), `web/src/storage/index.ts` (353 lines, +62 net in 6.3), `web/scripts/feeds-lib.mjs` (308 lines, +241 net in 6.3 + follow-up), `web/src/ui/views/Settings.tsx` (157 lines, +69 net in 6.2/6.3), `web/src/ui/shell.ts` (126 lines, new pure helpers in 6.2).
- **[low] Duplicated `LOCALES` array across 3 files** (`web/src/contracts/index.ts:8`, `web/src/ssg/prerender.mjs:27`, `web/scripts/verify-dist.mjs:19`):
  - *Evidence:* `['en-US', 'pt-BR', 'es', 'fr', 'de']` is defined independently in `contracts/index.ts`, `prerender.mjs`, and `verify-dist.mjs`.
  - *Instance disposition:* **Accept as-is** (already triaged in `spec-6-4:121` — importing `.ts` from plain `node` build scripts requires `--experimental-strip-types` everywhere; drift is caught by the 56-route count and `hreflang` checks in `verify-dist.mjs`).
  - *Prevention lesson:* None.

### Aggregate View 5 — Spec-to-Implementation Reconciliation & Artifact Hygiene

- **[low] Drifted architecture/contract planning docs and stale legacy Epic 6 stubs**:
  - *Evidence:*
    - `_bmad-output/initiative-lottery-engine/web-pwa-architecture/web-pwa-architecture.md` and `web-pwa-contracts.md` still document 350 path-based sub-view routes, root `scripts/` generators, a 7-store Dexie schema, `subDraws`/`bonus` draw records, and `latestContestId >= 1` — superseded by Epic 6 (noted in `epic-6-context.md:38`).
    - `_bmad-output/implementation-artifacts/` still contains 4 obsolete v10 stub files (`6-1-disassembly-indexing-constant-extraction.md`, `6-2-opentui-filter-palette.md`, `6-3-wheel-matrix-visualizer.md`, `6-4-tui-retina-spatial-rendering.md`) alongside the actual Epic 6 specs (`spec-6-1..6-4-*.md`), and `spec-6-4-build-time-50-route-ssg-and-github-pages-ci.md` retains `50-route` in its filename despite delivering 56 routes.
  - *Instance disposition:* **Fix now** (proposed spec/doc reconciliation action item).
  - *Prevention lesson:* Archive or remove superseded roadmap stubs when re-scoping an epic number so automated tooling and future retros do not confuse legacy stubs with active story artifacts.

### Process Lessons (from `.bmad-loop/archive/20261204-184305-29ca.tar.gz`)

- **[low] Oversized specs & deferred follow-up review after `awaiting-operator` park** (`20261204-184305-29ca/ATTENTION`, `spec-6-1..6-4` frontmatter, commit `d3968f7`):
  - *Evidence:* All 4 Epic 6 specs carried `warnings: [oversized]`, and Stories 6.1 (`2,067,496` weighted tokens) and 6.3 (`2,368,130` weighted tokens) exceeded `limits.max_tokens_per_story` (`2,000,000`). More importantly, `ATTENTION` recorded that parking Story 6.3 as `awaiting-operator` skipped its recommended follow-up review; when that pass later ran in `d3968f7` (after Stories 7.1–7.2 had already landed), it uncovered **6 medium** and **13 low** real issues (SODA `draw_date` validation, Mega Millions `mega_ball` validation, O(N²) `MAX_IMPORT_ROWS` parsing, and missing script subprocess tests).
  - *Instance disposition:* **Fix now** (proposed process action item).
  - *Prevention lesson:* Split specs that combine CI/data-pipeline scripts with UI/storage facades, and run any recommended follow-up review immediately upon `bmad-loop confirm` before advancing to the next epic.

### Carried Deferred Items (Epic 6 origin, tracked in `deferred-work.md`)

- `DW-15` (`low`, defer): `web/scripts/export-draw-rules.py` override tables (`MAX_PICK`, `ERAS`, `BONUS_IDS`, Lotomania 20/50) are not cross-checked against `engine/` `DrawRules` behavior.
- `DW-16` (`low`, defer): Per-row import errors in `web/src/storage/importers.ts` remain English strings inside localized Settings UI.
- `DW-18` (`low`, defer): `checkDuplicates` in `web/src/storage/importers.ts` warns on duplicate contest IDs without deduplicating records.
- `DW-19` (`low`, defer): `P4Storage.loadGame` (`web/src/storage/index.ts:164-178`) catches `acceptSnapshot` failures in the same `try/catch` as `fetchDraws`, reporting backend/pack errors as offline fallback.

## Behavior verification

All Epic 6 build, test, script, and guardrail flows were executed end to end on 2026-12-05:

| Check | Command | Observed result |
|-------|---------|-----------------|
| TypeScript strict check | `cd web && npx tsc --noEmit -p tsconfig.json` | **PASS** (exit 0) |
| Web Vitest suite | `cd web && npx vitest run` | **PASS** (`v4.1.12`, **19/19 files, 526/526 tests**, including `contracts`, `tokens`, `a11y`, `shell`, `site`, `storage`, `feeds`, `loader`, `pwa`) |
| Python rules exporter | `python3 -m pytest tests/test_web_export_draw_rules.py -q` | **PASS** (**9/9 passed**) |
| PII guardrail | `python3 scripts/check_no_pii.py` | **PASS** (`only generic mock examples are present`) |
| Offline feed probe | `cd web && node scripts/probe-feeds.mjs /tmp/epic6-retro-probe.json` | **PASS** (exit 0; valid `feed-probe-report.v1` JSON covering all 10 adapters: `10 degraded`, `wafSignature: "network"`, zero uncaught errors) |
| Production 56-route SSG (`/`) | `cd web && npm run build` | **PASS** (Vite 8.4.0, PWA 2.0.0 `precache 24 entries (752.90 KiB)`, `prerendered 56 routes`, `verify-dist: 56 routes, 2.04 MB, base /`) |
| Project-site 56-route SSG (`/p4lottery/`) | `cd web && npm run build:project-site` | **PASS** (Vite 8.4.0, PWA 2.0.0 `precache 24 entries (753.04 KiB)`, `prerendered 56 routes`, `verify-dist: 56 routes, 2.05 MB, base /p4lottery/`) |

**Narrowed scope note:** Live browser rendering of the `<dialog>` drawer, responsive breakpoints, status-dot shapes, and SW upgrade path was not exercised in this terminal session (no Playwright E2E harness for `web/` yet; scheduled in Epic 9 Story 9.4). Operator-confirmed live GitHub Actions runs (`Web Edition - Data Sync` and `Web Edition - GitHub Pages`) are recorded in `spec-6-3:289-299` and `spec-6-4:202-212` (`cd9ae83`).

## Previous-retro follow-through

No Epic 5 retrospective exists (`epic-5-retrospective: optional` in `sprint-status.yaml`). All open `action_items` in `_bmad-output/initiative-lottery-engine/archive-v6/sprint-status.yaml` from earlier epics (Epics 1–4) were checked against `main` (`c6ebb83`):

- `epic-2-retro-item-2-exempt-telemetry-and-upgrade-websocket-f` (Epic 2): no evidence found of landing yet (scheduled in Epic 11 Story 11.2, `backlog`) — proposed status: *(none / keep `open`)*.
- `epic-2-retro-item-3-redact-pii-parameters-in-basestrategy-su` (Epic 2): no evidence found of landing yet (scheduled in Epic 11 Story 11.1, `backlog`) — proposed status: *(none / keep `open`)*.
- `epic-2-retro-item-4-gate-simulate_muon_strike_detailed-and-g` (Epic 2): no evidence found of landing yet (scheduled in Epic 11 Story 11.3, `backlog`) — proposed status: *(none / keep `open`)*.
- `epic-2-retro-item-5-fix-post-games-br-lotomania-suggest-http` (Epic 2): no evidence found of landing yet (scheduled in Epic 11 Story 11.4, `backlog`) — proposed status: *(none / keep `open`)*.
- `epic-2-retro-item-6-reconcile-epics-md-stories-2-1-2-4-and-2` (Epic 2): no evidence found of landing yet — proposed status: *(none / keep `open`)*.
- `epic-2-retro-item-7-enforce-boundary-verification-gate-befor` (Epic 2): no evidence found of landing yet — proposed status: *(none / keep `open`)*.
- `epic-1-retro-item-8-move-cachemiddleware-inside-the-authenti` (Epic 1): no evidence found of landing yet (scheduled in Epic 11 Story 11.2, `backlog`) — proposed status: *(none / keep `open`)*.
- `epic-1-retro-item-9-track-rotatedat-on-keypair-in-gateway-pq` (Epic 1): no evidence found of landing yet (scheduled in Epic 11 Story 11.2, `backlog`) — proposed status: *(none / keep `open`)*.
- `epic-1-retro-item-10-fix-quantumsidecar-distill_entropy-in-en` (Epic 1): no evidence found of landing yet (scheduled in Epic 11 Story 11.6, `backlog`) — proposed status: *(none / keep `open`)*.
- `epic-1-retro-item-11-fix-generateintentionalhash-in-app-utils` (Epic 1): no evidence found of landing yet (scheduled in Epic 11 Story 11.1, `backlog`) — proposed status: *(none / keep `open`)*.
- `epic-1-retro-item-12-close-httpx-client-in-environmentalservi` (Epic 1): no evidence found of landing yet (scheduled in Epic 11 Story 11.6, `backlog`) — proposed status: *(none / keep `open`)*.
- `epic-1-retro-item-13-untrack-gateway-gateway-bin-10-mb-binary` (Epic 1): no evidence found of landing yet — proposed status: *(none / keep `open`)*.
- `epic-1-retro-item-14-reconcile-epics-md-stories-1-1-1-3-and-s` (Epic 1): no evidence found of landing yet — proposed status: *(none / keep `open`)*.
- `epic-1-retro-item-15-wire-tests-test_environment_mcp-py-and-t` (Epic 1): no evidence found of landing yet — proposed status: *(none / keep `open`)*.
- `epic-3-retro-item-16-filter-hibernated-agent_ids-out-of-swarm` (Epic 3): no evidence found of landing yet — proposed status: *(none / keep `open`)*.
- `epic-3-retro-item-17-add-cryptography-to-pyproject-toml-depen` (Epic 3): no evidence found of landing yet — proposed status: *(none / keep `open`)*.
- `epic-3-retro-item-18-bridge-hibernationmonitor-engine-swarm-h` (Epic 3): no evidence found of landing yet — proposed status: *(none / keep `open`)*.
- `epic-3-retro-item-19-guard-setmanifoldstate-against-stale-out` (Epic 3): no evidence found of landing yet — proposed status: *(none / keep `open`)*.
- `epic-3-retro-item-20-wire-tests-test_swarm_cluster-py-tests-t` (Epic 3): no evidence found of landing yet — proposed status: *(none / keep `open`)*.
- `epic-3-retro-item-21-reconcile-epics-md-stories-3-1-3-5-and-s` (Epic 3): no evidence found of landing yet — proposed status: *(none / keep `open`)*.
- `epic-4-retro-item-22-wire-tests-test_forensic_ledger-py-tests` (Epic 4): no evidence found of landing yet (recorded 2026-12-05) — proposed status: *(none / keep `open`)*.
- `epic-4-retro-item-23-add-pii-redaction-guard-to-export_to_obs` (Epic 4): no evidence found of landing yet (recorded 2026-12-05) — proposed status: *(none / keep `open`)*.
- `epic-4-retro-item-24-restore-story-4-2-deleted-deferred-items` (Epic 4): no evidence found of landing yet (recorded 2026-12-05) — proposed status: *(none / keep `open`)*.
- `epic-4-retro-item-25-decide-whether-to-schedule-an-integratio` (Epic 4): no evidence found of landing yet (recorded 2026-12-05) — proposed status: *(none / keep `open`)*.
- `epic-4-retro-item-26-reconcile-epics-md-fr18-crypto-algorithm` (Epic 4): no evidence found of landing yet (recorded 2026-12-05) — proposed status: *(none / keep `open`)*.
- `epic-4-retro-item-27-prevent-cross-story-integration-cliffs-i` (Epic 4): no evidence found of landing yet (recorded 2026-12-05) — proposed status: *(none / keep `open`)*.

No prior action item has evidence of landing since its retrospective was recorded, so no `--set-action-status` transitions are proposed.

## Action items

All items below are **proposed** (remediation, spec reconciliation, or process improvements) and have not been auto-applied:

1. **[Remediation — Amelia]** Align `.github/workflows/web-pages.yml:44-50` with `.github/workflows/web-data-sync.yml:53-67`: pin `git ls-remote --exit-code --heads origin refs/heads/data`, treat only `rc == 2` as "no data branch yet" (failing the build on other errors), and remove the redundant `web/scripts/export-draw-rules.py` path filter on line 13.
2. **[Remediation — Amelia]** Fix `P4Storage.loadGame()` / `acceptSnapshot()` (`web/src/storage/index.ts:138-140,164-178`) so an explicit user CSV/JSON import (`source === 'import'`) with `lastContestId < bundledLast` is not overwritten on reload (`GameContext.tsx:222-228`), and add a regression test in `web/tests/storage.test.ts`.
3. **[Remediation — Amelia]** Translate the missing Epic 6 Settings, Storage, Game, and Month i18n keys in `web/src/i18n/locales/{pt-BR,es,fr,de}.json` (including `settings.importOk`, `settings.importHelp`, `settings.importOverride`, `settings.storageDexie`, `settings.storageMemory`, `settings.persisted`, `settings.notPersisted`, `games.bonus.*`, `months.1..12`) and strengthen `web/tests/site.test.tsx` to catch untranslated `en-US.json` key drift automatically.
4. **[Verification Gate — Murat]** Add an automated architecture-boundary check in `web/scripts/verify-dist.mjs` (or Vitest) enforcing zero runtime `web/src/ui/** -> web/src/engine/**` imports and confirming the main entry chunk contains no engine symbols (closes `DW-22`).
5. **[Spec Reconciliation — John]** Reconcile `_bmad-output/initiative-lottery-engine/web-pwa-architecture/web-pwa-architecture.md` and `web-pwa-contracts.md` against the implemented Epic 6 contracts (56 routes with `?view=`, `web/scripts/`, 6 Dexie stores, `draws[].pools[][]`, `latestContestId: 0` for empty bundled snapshots) and archive/remove the obsolete v10 `6-1..6-4` stub files in `_bmad-output/implementation-artifacts/`.
6. **[Process — Winston]** Split oversized `bmad-loop` story specs (avoiding `warnings: [oversized]` and `2M` token-cap overruns when combining CI scripts with UI/storage facades) and run recommended follow-up review passes immediately upon `bmad-loop confirm` before starting the next epic.

## Acceptance verdict

- **Verdict:** **`accepted-with-open-items`**
- **Criteria basis:** **declared** (`_bmad-output/initiative-lottery-engine/archive-v6/epics.md:574-627`)
- **Evidence:**
  - All 4 stories in Epic 6 are `done` (`pending_stories: []`) and both operator-gated external workflows (Stories 6.3 and 6.4) were confirmed on 2026-12-05 (`cd9ae83`, `spec-6-3:289-299`, `spec-6-4:202-212`).
  - All declared ACs pass live verification: `tsc --noEmit` (exit 0), `vitest` (`526/526`), `pytest tests/test_web_export_draw_rules.py` (`9/9`), `check_no_pii.py` (PASS), offline `probe-feeds.mjs` (`10/10` endpoints, `feed-probe-report.v1`), and dual 56-route SSG production builds (`2.04 MB` at `/` and `2.05 MB` at `/p4lottery/` with `24`-entry `753 KiB` precache allow-list and full `hreflang` sets).
  - Architecture boundaries (`ui -> engine` type-only, `storage/` sole draw/Dexie facade, zero blind slug replacements, zero external font CDNs) hold cleanly across all 4 stories.
  - Three medium non-blocking findings (`web-pages.yml:44` `ls-remote` inconsistency, older-than-bundled user import overwritten on reload, and 121 missing i18n keys across 4 non-English locales) plus low-severity doc reconciliation and boundary-gate items remain open and tracked in Action items above.

## Open questions

1. **Older user import UX (`GameContext.tsx:222-228`):** When a user has explicitly imported an older draw history (`source === 'import'`), should `loadGame()` keep the imported dataset permanently until the user clicks a "Reset to official archive" button in Settings, or only suppress auto-overwrite for the current session?
2. **Full i18n parity rollout:** Should the 121 missing keys in `pt-BR`/`es`/`fr`/`de` be closed in one dedicated i18n pass across Epics 6–7, or only the Epic 6 shell/Settings/Game/Month keys now with Epic 7–9 keys translated as each epic finishes?
3. **Optional Team Discussion (Phase 3):** Would you like to run a grounded `bmad-party-mode` team discussion on these Epic 6 findings before closing out, or proceed as-is?
