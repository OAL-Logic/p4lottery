# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Public Semantic Versioning restarted at `0.1.0` on `2026-11-27`.
Pre-public internal releases (`1.0.0` through `11.13.0`) live in [docs/CHANGELOG-legacy.md](docs/CHANGELOG-legacy.md).

## [Unreleased]

### Changed

- **Calibration and game lookup run from the services module (Story 16.1)**:
  - Added `engine/services/games.py`. It holds the game lookup without Typer or Rich and the typed `UnknownGameError`. `engine.cli.utils.get_adapter` now wraps it and still prints the "not available" message and exits with code 1.
  - Added `engine/services/calibration.py`. `run_calibration` returns a `CalibrationResult` and raises typed errors. The `calibrate` command renders that result. Its output is unchanged for the same arguments and history.
  - `POST /games/{name}/calibrate` runs the service in a background task. The API no longer imports the game lookup or the `calibrate` command from the CLI. The `tune` and `expert-suggest` imports stay until stories 16.2 and 16.3.
  - `POST /games/{name}/backtest` on an unknown game now answers HTTP 404 with the detail "Unknown or unavailable game: <id>". It answered HTTP 500 before.
  - `engine.services.backtest` no longer imports the CLI.
- **One normalization path for `--locale` and `P4_LOCALE` (Story 10.5)**:
  - `resolve_locale` now normalizes `P4_LOCALE` with `normalize_locale`. The duplicate prefix loop is gone. An unsupported `P4_LOCALE` tag, such as `ja`, is still skipped.
  - Added the optional `default` parameter to `normalize_locale`. `default=None` returns `None` for an empty or unsupported tag. The default value stays `en`.
  - Documented that Traditional Chinese tags (`zh-TW`, `zh-HK`, `zh_Hant`) use the Simplified Chinese catalog, and the order of precedence, in the new `docs/user_guides/i18n.md`.
  - Reworded the `--locale` help text to state the order of precedence.

### Added

- **Simplified Chinese README and language switcher (Story 10.4)**:
  - Added `README.zh-CN.md`, a Simplified Chinese translation of `README.md`. Commands, code blocks, paths, URLs, and official lottery names stay unchanged. Mermaid labels are translated.
  - Added a language switcher on the first line of `README.md` and of `README.zh-CN.md`.
  - Added `tests/test_readme_language_switcher.py` to check the switchers, the section parity, the code blocks, and the links.
  - Recorded the translated README as a permitted exception in the documentation language policy.

- **Diverse Top-N ranking, histogram range sliders and the `r` shortcut in the Bet-Slip X-Ray (Story 7.4)**:
  - Added `diversifyRanked`, `DiversityParams` and `ticketKey` to `web/src/engine/rank.ts`. The step deduplicates tickets on every pool and attribute, then keeps the best by score. It drops a ticket that shares `>= maxShared` main-pool numbers with a kept ticket (the Python `same_number_reduction` rule) or reaches `maxJaccard`.
  - Added the optional `diversity` parameter to `RANK`. Without it the result is unchanged. With it each entry carries `index`.
  - Added the `RangeSlider` primitive: two overlaid thumbs on the histogram, with the p10-p90 band shaded. Replaced the two separate range inputs in the filter card.
  - Added the `r` shortcut for `Recommended` with `isRecommendKey`. It ignores editable targets and modifier keys. The button carries `aria-keyshortcuts="r"`.
  - Changed `Generate` to draw `count * 5` candidates (maximum 200) and show the diverse Top-N. Added the max-shared control. Fixed numbers raise the limit to `fixedCount + 1`, and a hint shows when that applies.
  - Added the labels in all five locales and `web/tests/xray.test.tsx` (6/60, 15/25, 5/69+1/26 and 00-99 archetypes, Python cross-check list).

- **Observatory Dashboard with inline SVG charts and accessible data tables (Story 7.3)**:
  - Added the chart primitives `BoardHeatmap` and `MatrixChart`. Extended `BarChart` with typed `xs`, `xUnit`, `yUnit`, `pad`, `reference` and `tableOpen`.
  - Routed every tick, band, legend and data-table cell through one `formatUnit` path. Each chart is an inline `<svg>` with `role="img"`, `<title>`, `<desc>` and a `View Data Table` toggle.
  - Paired each heat cell with a level glyph and the numeral. Colour is never the only signal.
  - Added the frequency chart, the SVG board heatmap, the `root` histogram and the pair co-occurrence matrix to the Dashboard.
  - Added the weekday control. A weekday choice uses `weekdayFreq` and pauses the rolling window.
  - Added `cooccurrence.pairMatrix` (packed upper triangle) and `pairIndex()` to `analyze`. Existing outputs and Python parity are unchanged.
  - Bumped the analysis cache schema tag to `a3`. Cached analyses without `pairMatrix` are not reused.
  - Made the frequency heatmap follow the weekday and rolling-window choice. Delay Z ignores the weekday and shows a note.
  - Changed the cycle-stage chart to percent formatting with one decimal.
  - Added the helper `frequencySource` in `web/src/ui/views/dashboardData.ts`. It takes the draw count from the analysis series.
  - Wrapped wide charts in a focusable scroll region so text stays readable on small screens.
  - Added the labels in all five locales and the test files `web/tests/charts.test.tsx` and `web/tests/dashboard.test.tsx`.

- **Exact statistical diagnostics and Python-vs-TypeScript parity CI (Story 7.2)**:
  - Added the `root` band and histogram to `analyze`. The value is the digital root of the ticket sum (`0..9`).
  - Followed `digital_root` in `engine/cli/commands/signature_audit.py`. Existing outputs and the `digit` band are unchanged.
  - Prefixed the Dexie analysis cache variant in `GameContext.tsx` with a schema tag (`a2`). Cached analyses without `root` are not reused. Rows with an older tag stay until the next dataset revision bump.
  - Extended the Python golden masters in `scripts/export_web_data.py` with these items:
    - The `digit` and `root` bands.
    - Histograms of every structure metric.
    - The weekday split.
    - The windows 20, 50, 100 and All, and a window above the data size.
    - Co-occurrence tables.
    - The `eraScope: 'all'` analysis with per-era expected counts.
    - A chi-square tail grid (scipy) and a log-gamma grid (`math.lgamma`). The grids include small degrees of freedom and arguments below 0.5.
  - Added the manifest `web/tests/fixtures/parity-fixture.v1.json`. It holds one tolerance (`1e-9`, relative above 1), the SHA-256 of each fixture and the math grid. The chi-square grid uses relative error.
  - Added the shared comparator `web/tests/parity-core.ts`. `web/tests/parity.test.ts` is now a thin wrapper with one test per pipeline per game.
  - Added `npm run parity` (`web/scripts/run-parity-ci.ts`) and a CI step after the golden-current check. It prints the maximum difference per pipeline and exits 1 on a hash mismatch or drift. `P4_PARITY_FIXTURES=<dir>` checks another fixture directory.
  - Measured `ANALYZE` on the bundled feeds at 69 ms or less.
  - Tested on Mega-Sena 6/60, Lotofácil 15/25, Powerball 5/69+1/26 (three eras) and Lotomania 20/100 (`web/tests/parity.test.ts`, `web/tests/engine.test.ts`).
- **Typed Worker RPC fallback, replay and universal bitmasks (Story 7.1)**:
  - Renamed `web/src/worker/rpcClient.ts` to `client.ts`. Added `MainThreadChunkedExecutor` in `web/src/worker/executor.ts`. The client loads it with a dynamic `import()` only when `Worker` is missing or crashes.
  - Changed the client to keep the last `INIT` payload. After a Worker crash at any time, it replays `INIT` into the fallback and re-sends in-flight jobs once. A `postMessage` failure rejects only that job with a recoverable `INTERNAL` error.
  - Changed `init()` to send one `INIT` per `(gameSlug, datasetRevision)`. A repeat call with the same pair resolves at once. Stale frames are now counted in `droppedFrames` even when the job is gone.
  - Changed `RANK` to run as a cooperative loop, so a newer `RANK` or a `CANCEL` pre-empts it. The host now reports a throwing request as an `INTERNAL` error.
  - Added `clear`, `setValues` and `hasValue` to `Bitset`. Every method now ignores an offset outside the pool. `EVER_WON` counts hits with `Bitset.andCount`. Results are unchanged.
  - Kept `ANALYZE` synchronous. Measured at 59 ms or less on the bundled feeds.
  - Documented a naming drift: the epics write `pool.minNumber`, the contract field is `min`.
  - Tested pool sizes 25, 60, 69, 80 and 100 (including `00-99`) against `Set` and `BigInt` references. Tested `EVER_WON` equivalence on Mega-Sena 6/60, Lotofácil 15/25, Lotomania 50/100 and Powerball 5/69+1/26 (`web/tests/bitset.test.ts`, `web/tests/rpc-worker.test.ts`, `web/tests/rpc-noexecutor.test.ts`, `web/tests/rpc.test.ts`).
- **PWA caching tiers, `hreflang` and monotonic Pages ingest (Story 6.4)**:
  - Moved the Workbox precache globs and runtime tiers into `web/scripts/pwa-caching.mjs`. The Vite config, `verify-dist` and the tests use this one module.
  - Limited the precache to the JS/CSS shell, `.woff2` fonts, `DrawRulesV1` and `manifest.webmanifest`. Manifest icons are no longer precached.
  - Added content hashes to `web/public/data/covering/index.json` (`hashes`). The Wheels view fetches `k<k>.json?v=<hash>`. Only versioned tables use `CacheFirst`; `index.json` and unversioned tables use `NetworkFirst`.
  - Added the 5 locale `hreflang` alternates and `x-default` to the root route.
  - Added `web/scripts/ingest-draws.mjs`. The Pages workflow copies a data-branch snapshot only when its last contest id is not lower than the bundled value. A missing or corrupt file keeps the bundled snapshot.
  - Added `verify-dist` gates for the precache list, and the `hreflang` set on all 56 routes. The Pages artifact is the whole published site, so the 50 MB gate also keeps the site below 1 GB. Added a PII guardrail step to the Pages workflow.
  - Tested on Mega-Sena 6/60, Lotofácil 15/25 and Powerball 5/69+1/26 (`web/tests/feeds.test.ts`, `web/tests/pwa.test.ts`, `web/tests/engine.test.ts`).
- **Feed probe, monotonic draw archive and CSV/JSON import bounds (Story 6.3)**:
  - Changed `web/scripts/probe-feeds.mjs` to write a `FeedProbeReportV1` report. Each endpoint records its HTTP status, latency, WAF signature, latest draw and verdict.
  - Set the verdict order to WAF block, then HTTP or payload error, then probe-only feed, then stale data. The rule is in `web/scripts/feeds-lib.mjs` and has unit tests.
  - Extended `web/data-feeds.json` to all 10 adapters. Only the 2 SODA feeds have `lock: true`. The Caixa and EuroMillions feeds stay probe-only until contest ids are reconciled.
  - Changed `sync-draws.mjs` to fetch only `LOCKED_AUTOMATED` feeds. Each run starts from the newer of the bundled snapshot and the previous `data` branch snapshot. A feed rollback cannot lower the last contest id.
  - Added `freshness` and `integrity` metadata (SHA-256, monotonic check, gap count) to each written snapshot. The `web-data-sync` workflow clones the previous `data` branch before the sync.
  - Added `P4Storage.loadGame` and `P4Storage.importDrawFile`. The UI no longer fetches or parses draw files itself.
  - Added import bounds: 5 MiB and 50,000 rows. The import returns the codes `TOO_LARGE`, `TOO_MANY_ROWS` and `NO_DRAWS`.
  - Settings shows a localized message, the rejected row count and the first 5 row errors. The strings are in all 5 locales.
  - Tested on Mega-Sena 6/60, Lotofácil 15/25 and Powerball 5/69+1/26 (`web/tests/feeds.test.ts`, `web/tests/storage.test.ts`).
- **Web shell layout, Game Switcher groups and freshness pill (Story 6.2)**:
  - Added a navigation drawer below `1024px`. It uses a native modal `<dialog>` that holds all 7 tool links. On Mobile it also holds the locale and theme controls.
  - Limited the Mobile (`< 768px`) bottom bar to `Dashboard | X-Ray | Wheels | Vault`. Tablet no longer shows a bottom bar.
  - Grouped the Game Switcher by jurisdiction with `<optgroup>` labels from `Intl.DisplayNames`.
  - Added a fresh, stale or offline status dot with screen-reader text to the freshness pill. The pill now shows at all widths.
  - Put shell numerals in `dir="ltr"` spans and added pure helpers in `web/src/ui/shell.ts`.
  - Tested on Mega-Sena 6/60, Lotofácil 15/25 and Powerball 5/69+1/26 (`web/tests/shell.test.tsx`).
- **ASD-STE100 style policy and offline Vale linting (`e8d5538`)**:
  - Added the ASD-STE100 and Scientific Rigor guide (`docs/agents/documentation-style.md`) and agent rule (`.agents/rules/documentation-style.md`).
  - Linked the style policy from `AGENTS.md` and `README.md`.
  - Added `.vale.ini`, five offline rules under `.vale/styles/ASD-STE100/`, and the `TechnicalNames` vocabulary (`accept.txt`, `reject.txt`).
  - Added `.github/workflows/docs-style.yml` to lint core documentation on pushes, pull requests, and manual runs.
- **`asd-ste100` agent skill (`f0313e0`)**: Installed `.agents/skills/asd-ste100/` with `.claude/skills/asd-ste100` and `.hermes/skills/asd-ste100` symlinks and updated `skills-lock.json`.
- **Empirical lottery bias research and remediation spec (`faeb585`, `bdd9111`)**: Added an empirical bias literature review, BibTeX bibliography, remediation specification, and validation story breakdown.
- **Web PWA architecture and specifications (`cf225b1`, `c8c148e`, `4129a8f`, `c0bbd62`, `f00504e`)**: Added deep-recon research, UX extensions, hardened architecture spine (`AD-1`–`AD-11`), Pattern-Flow Dashboard and Hypothesis Chat Workbench specs, and Epics 6–9 stories.

- **Number cycle tooling**:
  - Added `engine/modules/cycle.py` with cycle state, the exact chance that a cycle closes inside a window, a walk-forward null check, and a deterministic ticket builder.
  - Added the `cycle_completion` strategy. Missing numbers rank above numbers already seen in the current cycle.
  - Added `./p4lottery cycle <game> --draws <W> [--evidence] [--ticket]`.
  - Added the `lottery-teimosinha-cycle` agent skill with a `.claude/skills` symlink.
  - Tested on Mega-Sena 6/60, Lotofácil 15/25, Powerball 5/69+1/26, and Lotomania 00-99 (`tests/test_cycle.py`).
  - Result on real history: the walk-forward check found no edge (Mega-Sena $N$ = 2892, $z$ = -1.71; Lotofácil $N$ = 3642, $z$ = +0.80).
- **Line-ending policy in `.gitattributes` (`d831a57`)**: Git stores text files with LF. Repository entrypoints and hooks (`p4lottery`, `.githooks/*`, `scripts/*.sh`, `packaging/*.sh`, `.devcontainer/*.sh`) stay LF. Windows `*.bat` files use CRLF. `data/drawings/**` keeps its exact bytes. The rule does not renormalize files that are already committed with CRLF. About 1,350 files (mostly third-party skill bundles) would change if someone renormalizes them.
- **Loteca, Timemania, +Milionária, and Super Sete in the Caixa dispatcher**:
  - `./p4lottery dispatch` fills Loteca tickets (14 marks of `1`, `X`, `2`, with doubles and triples). Before the cart, it checks five items on the page: contest number, team grid, marks, counters, and bet value. If one check fails, it skips the ticket.
  - Timemania tickets select the mandatory Time do Coração (`time_do_coracao`). If the club is not selected, the dispatcher skips the ticket.
  - The budget and the summary price Loteca by combinations (R$ 2,00 each, minimum 2). One price table (`CUSTOS_UNITARIOS`) replaces two copies.
  - +Milionária tickets select the 2 mandatory trevos (`trevos`). Super Sete tickets mark 1 digit in each of the 7 columns. The dispatcher checks the digit of each cell, each mark, and the bet value.
  - The dispatcher closes the tutorial dialog (`#abreTutorial`) that blocked the first clicks on the +Milionária page.
  - New game ids: `br/loteca`, `br/timemania`, `br/mais-milionaria`, `br/super-sete`. Tests: `tests/test_caixa_dispatch_loteca.py`, `tests/test_caixa_dispatch_timemania.py`, `tests/test_caixa_dispatch_milionaria_supersete.py`. The tests also cover Mega-Sena 6/60, Lotofácil 15/25, and Dia de Sorte 7/31 + month.
- **PII blocklist maintenance rule (`74c0b90`)**: Agents add every new real identifier to `.pii-blocklist.local` in the same turn. Then they run `scripts/check_no_pii.py` and report the hits without printing terms. See `AGENTS.md`, `.agents/rules/no-pii.md`, and `docs/agents/pii-policy.md` section 7.
- **`LICENSE`, `CONTRIBUTING.md`, and `SECURITY.md` (`a81385a`)**: Add the MIT license text, the contribution guide, and the security policy. The README states that the MIT license covers only the code, tests, and documentation that the project wrote. Third-party material keeps its own license or copyright.
- **Own-words research discovery notes (`e0a17a0`)**: Add `docs/research/discovery/` with an index of 58 third-party pages and 7 notes. The notes keep the ideas, the checkable facts, and the closest p4lottery feature. They replace the full-text copies of those pages.
- **`THIRD_PARTY_NOTICES.md` and a third-party content rule (`2873a35`)**: List the third-party licenses that we verified and the ones that we did not. Add the rule against full-text copies, copy by paraphrase, and files that forbid redistribution (`AGENTS.md` and `.agents/rules/third-party-content.md`). The CLI and desktop release archives now hold `LICENSE` and `THIRD_PARTY_NOTICES.md`. The workflow change has not run yet.
- **History rewritten (2026-12-01, `e291a22`)**: Rewrite the Git history with `git filter-repo` to remove third-party content and personal data from every commit. The rewrite removes these items: the four Anthropic document skills, the third-party clippings and their images, 31 documents that copied vendor text, and one Gemini transcript. It replaces the blocklisted terms in text files with `[REDACTED PII]`. It leaves `data/inspections/` and `data/drawings/` as they are, because they hold official draw cities and dates. The tree of the last commit did not change. Every commit hash changed, and the tag `v0.1.0` moved to its rewritten commit. Clone the repository again if you cloned it before this date.
- **Dependency license audit (`e53e78f`)**: `THIRD_PARTY_NOTICES.md` now lists the verified licenses of the Python, Go, and JavaScript dependencies. Only `pyinstaller` is strong copyleft, with an exception for the programs that it builds. PySide6 and Qt are LGPL. The five skills that name a GPL license document GPL libraries and hold none of their code.
- **GPL-3.0 and LGPL-3.0 texts in the desktop archive (`ea0ac1c`)**: Add `licenses/GPL-3.0.txt` and `licenses/LGPL-3.0.txt`, verbatim copies of the Free Software Foundation texts. The workflow `build-desktop.yml` copies the folder into the archive. PySide6 is available under the LGPL-3.0, and the LGPL asks for the license text with each copy.
- **`pytest-qt` in the `dev` extra (`11ee9fd`)**: Fourteen desktop tests use the `qtbot` fixture, and no extra listed the package.
- **Tests for four filter rewrites (`20d8560`)**: `tests/test_filter_lookup_tables.py` compares each rewritten filter with the direct NumPy expression on four game types, on sorted and unsorted tickets, on three-digit numbers, and on empty input.

### Changed

- **Web Edition Story 6.1 contract and token alignment**:
  - Moved the `DrawRulesV1` exporter to `web/scripts/export-draw-rules.py`. Run it with `npm run rules`. `scripts/export_web_data.py` calls it.
  - `toUrlSlug()` now throws an error on an unregistered slug. Added `isGameSlug()` and `validateDrawRules()`.
  - Moved the fonts and color tokens to `web/src/styles/tokens.css`. Set the Light `--accent-tint` to `#fceae2` to match `DESIGN.md`.
  - Restored the TypeScript 5.x and Vitest 4.x pins. Dependabot ignores the next major versions.

- **Canonical CLI standardization (`36297b2`)**: Standardized `pyproject.toml`, `engine/cli/main.py`, `packaging/install.sh`, `README.md`, and installer tests on `p4lottery`.
- **Dependency lockfile and metadata (`7126cc7`)**: Updated `uv.lock` and `lottery_engine.egg-info` metadata.
- **`geo_sync` strategy uses the official draw venue (`57a5437`)**: The strategy no longer hardcodes a personal location. It now uses the coordinates of Caixa Espaço da Sorte in São Paulo (`DRAW_VENUE_LATITUDE`, `DRAW_VENUE_LONGITUDE`). Scores of `geo_sync` change as a result. The strategy list entry and the PDF report text no longer name a city.
- **PII blocklist scan skips public draw data (`57a5437`)**: `scripts/check_no_pii.py` skips `data/inspections/` and `data/drawings/` in the index scan and in the commit-range scan. Commit authors and messages stay scanned. Tests: `tests/test_pii_blocklist.py`.
- **Historical transcripts redacted (`57a5437`)**: Replaced blocklisted terms with `[REDACTED PII]` in four files under `docs/sessions/` (13 lines). Line endings are unchanged. The history rewrite removed the original text from older commits.
- **"Clean-room" wording replaced in 70 files (`d80c1da`)**: The term names a legal process (one team writes a specification from the original product, another team writes code without access to it). The repository records no such process. The reference docs, the portal, and one engine docstring now use plain names, such as "Python Reference Code" and "Engineering Epics". Third-party skill files keep their own wording. The statements "reverse-engineered" and "Feature Extraction & Rebuild Plan" in `docs/reference/` and in ADR-0002 are still there. A legal review should decide what those pages may claim.
- **Four filters use lookup tables (`20d8560`)**: `algebraic_digit_space_123`, `positional_quadrant_balance`, `positional_matrix_spatial`, and `algebraic_mixed_parity_digits` took 1.05 to 1.69 ms for 10,000 tickets. AC 2.1.4 sets the bound at 1 ms. They now take 0.21 to 0.67 ms with the same results. The slowest of the 121 filters takes 0.87 ms. `test_filter_performance_threshold` uses the best of seven runs.
- **Desktop spec excludes Qt WebEngine and Qt PDF (`ea0ac1c`)**: `packaging/lottery-desktop.spec` excludes the modules and also drops `libQt6Pdf`, which the `libqpdf` image plugin pulls in. A local Linux build gave a 1.6 GB bundle without those files, and the app started. No CI build has run yet.
- **Tests restore `data/` and `tuned/` (`38950d5`)**: The session fixture copies both folders and restores them after the run. A run used to leave about 2,400 changed lines in tracked files.

### Removed

- **Redundant `lottery` CLI alias (`36297b2`)**: Removed the root `lottery` wrapper script, `lottery` console entrypoint in `pyproject.toml`, and `lottery` symlink logic in `packaging/install.sh`.
- **Four proprietary Anthropic skills (`57c27d4`)**: Stop tracking `docx`, `pdf`, `pptx`, and `xlsx` under `.agents/skills/` (186 files and 4 symlinks). Their license says "All rights reserved" and forbids redistribution. The files stay on disk and Git ignores them. The history rewrite removed them from older commits.
- **Third-party web clippings (`013eab2`)**: Remove 67 full-text copies of third-party pages (65 under `docs/research/clippings` and 2 under `docs/wiki`). Remove the 100 portal entries that embedded them. The portal now lists 185 documents instead of 285. The copies live in the maintainer's private vault. The history rewrite removed them from older commits.
- **Eighteen skills with a GPL or an unknown license field (`e03c807`)**: Stop tracking 18 skills under `.agents/skills/` (99 files). Five name a GPL license, and the field names the license of the library that the skill documents. Thirteen say `Unknown`. The files stay on disk and Git ignores them.
- **Vendor screenshots (`2997fca`)**: Remove 236 images from `docs/attachments/` that the Web Clipper downloaded with the third-party pages. They show the windows of third-party programs. The copies live in the maintainer's private vault.
- **One archived Gemini transcript and two more clipper images (`20787f4`)**: Move `docs/sessions/gemini/gemini-plan-2026-05-06-21-49.md` and two `.webp` clipper images to the maintainer's private vault. About 40% of the 8-word sequences of the transcript match vendor pages. Remove its row from `docs/sessions/INDEX.md`.
- **Reference manual and guides rewritten from our own code (`eb1adfe`)**: 39 documents under `docs/reference/guides` and `docs/reference/manual` shared 40% to 92% of their 8-word sequences with third-party vendor pages. Replace them with 20 manual pages and 7 guides that we wrote from the behavior of p4lottery and from standard mathematics. Remove the 29 guides that taught a vendor product. An 8-word overlap scan now finds no document above 6% in `docs/` and `reports/`. The dynamic portal drops from 285 to 161 documents. The history rewrite removed the old pages from older commits.

### Fixed

- **Multi-archetype suggest API contract (Story 11.4)**:
  - Fixed `POST /games/br/lotomania/suggest`. The route now answers HTTP 200 and not HTTP 500. The `weighted` position score now counts slots up to the draw width of the data. Lotomania picks 50 numbers but draws 20.
  - Added `bonus_tickets` to `SuggestionResponse`. It holds one list of bonus numbers per ticket, such as the Powerball ball in 1..26. It is `[]` for a game without a bonus pool. The other fields keep their meaning.
  - Changed the EuroMillions key in `app/utils/muon-strike.ts` to the registry slug `eu/euro-millions`. The old key `eu/euromillions` now gets the default rules.
  - Changed `buildSimulatedMuonStrike` to accept a slug or explicit `GameTicketRules`. When the ticket holds every number in the pool, it reports no strike: `bitFlipValue` is 0 and the ticket does not change.
  - Added contract tests in `tests/test_api_suggest_gap.py` (Mega-Sena 6/60, Lotofácil 15/25, Powerball 5/69+1/26, Lotomania 50/00-99) and in `app/utils/__tests__/muon-strike.test.ts`.

- **Gateway WebSocket `/telemetry` through the real router stack (Story 11.2)**:
  - Fixed `GET /telemetry` on the production router. The route now answers HTTP 101 and not HTTP 501.
  - Added `newRouter` in `gateway/main.go`. `main()` and the tests mount the same router constructor.
  - Added `isWebSocketUpgrade`. A request with the two upgrade header tokens (`Connection` token `upgrade` and `Upgrade` token `websocket`) skips the 60 s request timeout.
  - Changed `CacheMiddleware` to skip each request whose `Upgrade` header holds the token `websocket`. Other GET requests keep the 10 s cache, and `/health` stays outside the cache.
  - Added a `sync.RWMutex` around the response cache. Stored headers are copies.
  - Changed `TelemetryHub.Subscribe` to call `CloseRead`. The hub removes the subscriber of a disconnected client at once, without a broadcast.
  - Changed `TelemetryHub.StartUDPListener` to broadcast a copy of each datagram. The listener reuses its read buffer, so the next datagram could overwrite a queued message.
  - Added `gateway/router_test.go` with real-router tests for the upgrade, cache, timeout, `/health`, concurrency, disconnect, and UDP datagram cases.
  - Added the `gateway` CI job. It runs `go vet ./...` and `go test -race ./...` in `gateway/` on every workflow run.

- **`breadth` filter rejected every Lotofácil ticket**: The filter demanded four decades for tickets of ten or more numbers. The 1-25 pool has three decades, so the `balanced` preset could never pass. The filter now caps the demand at the decades the pool offers. A real Lotofácil draw now passes.
- **`birthday_bias` filter rejected every ticket in pools up to 31**: Every number of Lotofácil and Dia de Sorte is a calendar day. The filter now passes when the pool maximum is 31 or less.
- **Two fake Lotofácil draws in `data/inspections/br_lotofacil/2026.json`**: Removed rows with `draw_id` 2 and 3 (numbers 1-15, dated 2026-08-21 and 2026-08-22). They duplicated old ids and disturbed the draw order.
- **Wrong flags in agent skills**: `lottery-backtest` now uses `--prev 1-N` instead of `--depth`. `lottery-analyze` now uses `--module` instead of `--text-only`.
- **Weak Lotofácil filter test**: `test_lotofacil_accepts_typical` passed even when the filter rejected the ticket. It now asserts acceptance.
- **Windows PowerShell 5.1 installer extraction (`f73ed61`)**: Replaced `Expand-Archive` in `packaging/install.ps1` with `tar.exe` and `.NET ZipFile` fallback. Shortened the temporary extraction path to avoid Windows path-length errors.
- **Commit-range PII scan counted removed lines**: `scan_blocklist_range` in `scripts/check_no_pii.py` matched removed and context lines of a diff. The `pre-push` hook then rejected a commit that deletes a blocklisted term. The scan now counts added lines only, as `docs/agents/pii-policy.md` states. File names in diff headers stay scanned. Tests: `tests/test_pii_blocklist.py`.
- **API analysis, suggest, and gap endpoints returned HTTP 500 (`c7cf79f`)**: The handlers called `adapter.load_data()`, which no adapter defines. They now use `fetch()`. The analysis handler also read dict keys from the `FrequencyResult` dataclass. It now reads the attributes. `is_predictive` is true when the Chi-squared test rejects uniform draws at 0.05. It does not mean that a strategy can predict a draw. An unknown game now returns HTTP 404 instead of 500. `GET /games` still fails. Tests: `tests/test_api_analysis.py` and `tests/test_api_suggest_gap.py`.
- **Blind baseline study overstated a Lotofácil lift (`be2a529`)**: The text claimed a "genuine, consistent positive lift" and named an optimal strategy per game. The tables show no strategy with a significant positive pooled lift. The text now states the result, the number of tests, and the limits. The tables are unchanged.
- **Desktop AC view used a wrong largest AC value (`5fc5f63`)**: The view used $\binom{k}{2} - (k - 1)$, which gives 91 for Lotofácil. A pool of $N$ numbers limits the value to $N - k$, so the largest value is 10. The view marked almost every Lotofácil draw as low complexity. The new `get_max_ac_value` returns the pool-aware bound. Tests: `tests/test_ac_bound.py`.
- **`GET /games` and routes with an unknown game returned HTTP 500 (`fa2c23d`)**: `GET /games` imported the removed name `ADAPTERS`. Nine routes called the CLI helper `get_adapter`, which exits the process for an unknown game. The list now comes from the registry (`details=true` adds the last draw and the draw count), and every route with a game in the path answers 404.
- **`daily --export-md` failed for an export in `/tmp` (`451a9d4`)**: The command wrote the report and then tried to create `/docs/analysis-index.md`. Both `daily` and `suggest` now update the index with one best-effort helper.
- **Desktop failed with `NameError: TelemetryClient` without the `websockets` package (`af32c6a`)**: `main.py` hid the import error. A missing package now shows a message in the telemetry panel. The retry wait of the client also ends when the window closes.
- **Desktop tests aborted the pytest process (`11ee9fd`)**: The dashboards left a running telemetry thread. The tests now close their windows and do not start the thread.
- **Analysis tab crashed the process after many table refills**: Repeated refills of the `QTableWidget` of the analysis tab corrupted the heap (SIGSEGV or SIGABRT, 3 of 4 runs of 500 refills, also with PySide6 6.10.1, numpy 2.3.5, and matplotlib 3.10.8). The tab now uses `StatsTable` (`desktop/src/widgets/stats_table.py`), a `QTableView` over a model that keeps plain Python text and colors, so no Qt item exists per cell. The same loop ran 8 of 8 times without a crash, and `test_desktop_integrity.py` passed 6 of 6 runs with the real chart. The test fixture no longer replaces `update_chart`.
- **Strategies missing from the guides (`1f57132`)**: `hazard_weibull`, `trevo_sorte`, and `sacred_manifold` now appear in the user guide and the technical spec, as `test_docs_contain_all_strategies` requires.
- **Stale odds comparator test (`65d65de`)**: The test expected a game with no odds table to be skipped. `DrawRules.jackpot_odds` computes the odds from the pool in that case. The test now checks that value on four game types.

## [0.1.0] - 2026-11-27

### Added

- **First public cross-platform release (`v0.1.0`)**: Restarted public Semantic Versioning at `0.1.0` for the inaugural public release. Ships standalone `p4lottery` CLI binaries (Linux, macOS, Windows), Python wheel (`lottery_engine-0.1.0-py3-none-any.whl`), and Desktop Studio bundles.
- **Installers and portable runtime**: Added one-line installers (`packaging/install.sh`, `packaging/install.ps1`), SHA-256 verification, and portable data-directory support via frozen-aware path resolution (`engine/_paths.py`).
- **Universal lottery analysis CLI (`p4lottery`)**: Baseline includes 100+ CLI commands, 80+ strategies across statistical, ML, deep, foundation (`timesfm`, `tabfm`), and exploratory tiers, plus 100+ structural filters. Also includes combinatorial wheels, backtesting, calibration, and strategy-roster selection.
- **Multi-jurisdiction adapters and storage**: Baseline includes DuckDB analytical storage, YAML game registry, and adapters for Brazilian Caixa games (`br/*`), US games (`us/powerball`, `us/mega-millions`), and `eu/euro-millions`.
- **Desktop Studio and API sidecar**: Baseline includes the PySide6 Desktop Studio cockpit, FastAPI sidecar, and MCP server integration. Desktop tools include 15 statistics views, Filter Assistant Wizard, Position Tickets, WRG reduction, Predict Center, and Verification Desk.

### Fixed

- **Desktop optional dependencies (`81894f4`)**: Added missing `pyqtgraph>=0.13` to the `desktop` and `all` optional dependency extras in `pyproject.toml`.
- **Windows CLI UTF-8 stdio and Linux desktop bundle (`fe0229a`)**: Configured UTF-8 stdio handling in `engine/cli/main.py` with tests (`tests/test_cli_encoding.py`). Trimmed `packaging/lottery-desktop.spec` and `.github/workflows/build-desktop.yml` for a leaner Linux desktop bundle.

[unreleased]: https://github.com/OAL-Logic/p4lottery/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/OAL-Logic/p4lottery/releases/tag/v0.1.0
