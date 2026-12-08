# Quick review prompt for story 16.1 (paste into a separate session)

This file stands alone. The session that runs it shares no filesystem with the build. Each file named in the prompt is inlined below, between BEGIN FILE and END FILE markers, under the path the prompt uses. The unified diff is inlined as `/home/ag/ws/lottery/_bmad-output/initiative-lottery-engine/tickets/epic-engine-services-interface/tickets/story-16.1.diff`. The diff leaves out generated fixtures: tests/fixtures/calibration/golden_pre_change.json, tests/fixtures/calibration/history_lotofacil.json, tests/fixtures/calibration/history_mega_sena.json, tests/fixtures/calibration/history_powerball.json. Context files that the plan lists but that are not inlined are not needed to judge the diff; where a finding depends on one, say so.

---

Read `/home/ag/ws/lottery/_bmad-output/initiative-lottery-engine/tickets/epic-engine-services-interface/tickets/story-calibration-and-game-lookup-run-from-the-services-module-plan.md` — the plan holding the acceptance criteria and intent — and the files its frontmatter `context:` lists. Read the agent instruction files (`AGENTS.md`, `CLAUDE.md`, or equivalents) at the repository root and in the directories the diff touches; those are the rules. Then read the unified diff at `/home/ag/ws/lottery/_bmad-output/initiative-lottery-engine/tickets/epic-engine-services-interface/tickets/story-16.1.diff` — it is the change under review.

Report unmet requirements, invariants, OKR measurement checks, or legacy acceptance criteria (citing traced IDs when present), broken rules, and bugs. Each finding: the location, what goes wrong, and evidence checked against the surrounding code. Output a Markdown list of findings only — no severity, priority, or ranking.

Review by inspection only. Do not modify code, run builds or tests, or invoke quality gates. Do not invoke any skill, and do not spawn subagents of your own — you are the reviewer. Return your findings as text in your final message; do not route them through any findings-reporting tool the host may offer.


===== BEGIN FILE: /home/ag/ws/lottery/_bmad-output/initiative-lottery-engine/tickets/epic-engine-services-interface/tickets/story-calibration-and-game-lookup-run-from-the-services-module-plan.md =====
---
title: 'Calibration and game lookup run from the services module'
type: refactor
ticket: '1'
created: '2026-12-08'
status: in-review
baseline_revision: 'd55d5b4cb4d11baadceac4b60057e673c01ddb73'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: []
review_loop_iteration: 0
context:
  - engine/api/main.py
  - engine/cli/utils.py
  - engine/cli/commands/calibrate.py
  - engine/cli/commands/backtest.py
  - engine/services/backtest.py
  - desktop/src/telemetry/manager.py
  - tests/test_cli_commands_smoke.py
  - tests/test_api_backtest.py
  - tests/conftest.py
  - docs/adr/0007-backtest-services-layer.md
  - docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11, INV-1, INV-2, INV-3

**Problem:** `engine/api/main.py` imports the game lookup and the `calibrate` command body from `engine/cli`. The lookup imports Typer and Rich, prints, and raises `typer.Exit`. The backtest service imports the same lookup, so it breaks INV-1 today, and a backtest on an unknown game answers HTTP 500.

**Approach:** Add a framework-free game lookup and a calibration service under `engine/services/`. The CLI keeps a thin wrapper and renders the result. The API calls the services. The first task records the pre-change rows and CLI text, so every later task proves equal output.

## Boundaries & Constraints

**Always:** INV-1, INV-2, INV-3. Move the calibration code verbatim: same arithmetic expressions, same row order (first-success order, then stable sort), a fresh `get_strategy` per draw, and a broad `except Exception` on strategy validation and on each draw. Pass the raw `lottery` string to the prize table and the export. Keep `calibrate()` flags, defaults and help text, `engine.cli.utils.get_adapter` as a wrapper, and `ADAPTER_MAP` importable from `engine.cli.utils`.

**Never:** Touch `_save_cache`, `load_calibration_weights` or their readers, and do not add `import json` to `calibrate.py` (bug ticket `bug-calibration-results-are-never-saved`). Do not change `tune` or `expert-suggest` or their `engine.cli` imports in the API (stories 16.2 and 16.3). Do not touch epic 18 stories or the parked modules. Do not add an up-front 404 to the calibrate endpoint, or a seed to any strategy. No test shall use the network or write under `data/`.

**Decisions (2026-12-08, answered at planning):**
- `default` keeps today's behavior: it expands through the `default` preset (10 strategies). The unreachable six-strategy branch in `calibrate.py` is dropped. Story clause "R8 — Default group" and its `cycle` assumption are superseded by this decision.
- The frozen history is synthetic: seeded draws, generated once, labeled synthetic, using the real adapter rules and the real column set and dtypes. No `THIRD_PARTY_NOTICES.md` entry is added.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R1 (lookup) | Known id or alias | `br/lotofacil` | Adapter returned | — |
| R8 (unknown game), R9 | Unknown id | `xx/nope` | Typed error with `game_id` and `available` | CLI: existing message, exit 1. Backtest API: 404, detail "Unknown or unavailable game: xx/nope" |
| R1 (guard), INV-1 | Any module under `engine/services` | Parse with `ast.walk` | No `engine.cli`, Typer, Rich or FastAPI import, including function-level imports | Guard test fails |
| R6, R7 (equivalence) | Frozen history ×3 archetypes | weighted, markov, bayesian, spectral; draws 5; window 30 | Rows equal the recorded rows | Test fails on any figure |
| R6 (random strategy) | `monte_carlo` | Same history | Row present; n ≤ 5; hits within 0..pick count | — |
| R8 (default group, expanded groups) | `default`; `fast`; `all`; `weighted,weighted,markov` | `default` and `fast` give their preset lists; `all` gives every registered strategy; duplicates run once, in first-seen order | — |
| R8 (skipped) | `weighted,nonsense` | Frozen history | Row for `weighted`; `nonsense` in `skipped` | — |
| R8 (no valid strategy) | `nonsense` | Frozen history | Typed error carrying `skipped` | CLI: skip line, "No valid strategies.", exit 1 |
| R8 (too little history) | min training at or above history | Frozen history | Typed error with needed and available | CLI: "Not enough draws. Need ≥N, have M.", exit 1 |
| R8 (no results) | `--limit 20 --min-training 30` | Frozen history | Typed error carrying strategies and target count | CLI: header line, "No results produced.", exit 1 |
| R6 (strategy failure, blind testing) | Stub that raises; stub that records its input | Frozen history | No row for the raising stub; the recorder sees only earlier draws, at most `window` | — |
| R10, R11 (silent, progress) | Output captured; 2 strategies, 3 targets | Frozen history | Dataclass result, nothing written; callback called 6 times in draw order | — |
| R4 (output, export) | Lotofácil, weighted,markov, draws 5, limit 30 | Console width 200, no color, locale `en` | Text equals the recording; export equals the recording except the date | — |
| R2, R3 (API) | `POST /games/br/lotofacil/calibrate` | Service patched | 200, "Calibration started for br/lotofacil", service called once; no `engine.cli` lookup or `calibrate` import | — |

</frozen-after-approval>

## Code Map

- `engine/cli/commands/calibrate.py` -- all logic moves to the service; keeps `calibrate()`, `_save_cache`, `load_calibration_weights`, rendering, `_append_md`. The module attribute `console` keeps its name.
- `engine/cli/utils.py:217` -- `get_adapter` becomes a wrapper; `ADAPTER_MAP` (line 75) moves and is re-exported.
- `engine/services/backtest.py:19,219` -- swap `get_adapter` for the new lookup.
- `engine/api/main.py:19,43-52,91,187-209,294-308` -- lookup import, `_adapter_or_404`, list handler, backtest handler, calibrate handler. Lines 315 and 395 (`tune`, `expert_suggest`) stay.
- `tests/conftest.py` -- restores `data/` and `tuned/` after the session, so a clean `git status` proves nothing; tests must guard `data/` themselves.
- `tests/test_adapters_registry_consistency.py`, `test_cli_suggest_kelly.py`, `test_daemon.py`, `test_i18n.py` -- patch or import `get_adapter` and `ADAPTER_MAP`; must pass unchanged.
- `desktop/src/telemetry/manager.py` -- calls `run_backtest` in `try/except Exception`; no edit.

## Tasks & Acceptance

**Execution:**
- [x] `tests/fixtures/calibration/`, `tests/calibration_frozen.py`, `.scratch/record_calibration.py` -- on unchanged code, build synthetic histories and record goldens: rows per archetype (captured from `_save_cache`), the Lotofácil CLI text and export, and the four error paths -- the pre-change proof; no engine edit
- [x] `engine/services/games.py` -- `ADAPTER_MAP`, `UnknownGameError(LookupError)`, `get_game_adapter`; CLI wrapper, `_adapter_or_404`, list handler, `run_backtest` and the backtest 404 use it -- tracer bullet for the seam
- [x] `tests/test_services_import_guard.py`, `tests/test_services_games.py` -- guard and lookup tests, CLI exit 1, API 404
- [x] `engine/services/calibration.py` -- `run_calibration`, `CalibrationRow`, `CalibrationResult`, `CalibrationError` and three subclasses, moved prize helpers
- [x] `engine/cli/commands/calibrate.py` -- thin command; renders result and errors
- [x] `engine/api/main.py` -- calibrate endpoint runs a background job around the service
- [x] `tests/test_services_calibration.py`, `tests/test_calibration_equivalence.py`, `tests/test_api_calibrate.py` -- remaining matrix rows
- [x] `CHANGELOG.md` -- one line under Unreleased

**Acceptance Criteria:**
- R3: WHEN `engine/api/main.py` is searched, it shall hold no import of `get_adapter` or of `engine.cli.commands.calibrate`.
- R1 (guard): WHEN `engine/services` is searched, no module shall import `engine.cli`, Typer, Rich or FastAPI.
- R9: WHEN `POST /games/xx/nope/backtest` runs, the app shall answer 404 where it answered 500.
- INV-3: WHEN the recorded goldens are compared after the last task, every recorded figure and text shall match.
- R8: WHEN the selection is `default`, the service shall expand it through the `default` preset, and `calibrate.py` shall hold no six-strategy branch.

## Implementation Notes

- Task 1 done on `d55d5b4` with no engine edit. Goldens: `tests/fixtures/calibration/golden_pre_change.json`. Recorder: `.scratch/record_calibration.py` (git-ignored). Each row set was recorded twice and was equal. `data/` stat snapshot was equal before and after.
- Deviation from the matrix, evidence-based: at window 30 the strategies `markov`, `spectral` and `monte_carlo` raise (`requires >= 50 draws`) and `cycle` needs 100, so they leave no row. The story assumption that markov and spectral compare at window 30 is wrong. The tests cover window 30 as written (weighted, bayesian rows) and add window 50, where all four exact strategies and `monte_carlo` have rows. The frozen block is unchanged.
- The unknown-game golden hides the registry id list and count (`Available: <LIST>`), because they change when a game is added.
- Tasks 2 to 8 done. Order kept: lookup seam first, then calibration service, thin CLI, API job, remaining tests.
- `get_adapter` in `engine/cli/utils.py` is now a wrapper over `get_game_adapter`; `report_unknown_game` holds the message and exit 1 and `calibrate` reuses it. The backtest CLI command needs no catch: it looks the game up through the wrapper before it calls the service.
- The status line starts at the first progress call (`_run_with_status`), not before the service call. The service fetches history inside the call, and a spinner running over the adapter's own fetch messages could garble a terminal.
- The calibrate endpoint no longer wraps `add_task` in `try/except ValueError`; `add_task` cannot raise it, so that branch was dead code.
- `markov`, `spectral` and `monte_carlo` need 50 draws, so the tests run window 30 (as the matrix says) and window 50 (all four exact strategies have rows). Recorded in the Task 1 note above.
- Mutation check: a wrong lift formula failed 16 equivalence tests; swapping the skip lines and the header failed 1. Both were reverted and 24 pass.
- Pre-existing failure, not from this change: `tests/test_cli_suggest_kelly.py::test_suggest_kelly_smoke` fails on `d55d5b4` too (a `MagicMock` reaches a strategy). Seven test files fail at collection in this environment because `duckdb`, `xgboost`, `websockets`, `torch` or `astropy` is not installed.
- Full suite after the change: 1666 passed, 17 failed, 28 errors (14 min 41 s). 16 of the 17 failures fail the same way on `d55d5b4` (missing `pennylane`/`torch`, Portuguese output under this machine's locale config, live-data counts). The 17th, `test_prune_redundancy`, passes in isolation; its table depends on live draw data. The 28 errors are missing `duckdb`, `xgboost`, `websockets`, `torch`, `astropy` and Qt display errors. The suite rewrote `reports/br/studies/fringe-theories-swarm-telemetry.md`; restored with `git checkout -- <path>`. `git status --short data/` printed nothing.
- My own probe that ran `prune` outside pytest did a live fetch and changed `data/inspections/br_lotofacil/2026.json`; restored with `git checkout -- <path>`. Same class of slip as the earlier probe (see the story's check beyond criteria).

## Plan Change Log

## Review Triage Log

## Design Notes

- **Signature:** `run_calibration(lottery, *, draws, strategies, window, min_training, metric, history=None, on_progress=None)`. `history=None` means the service calls `adapter.fetch()`; tests pass a frozen frame. `on_progress(position, total, strategy)` fires before each strategy on each target draw, so a draw skipped for short training fires nothing.
- **Errors:** every `CalibrationError` carries `skipped`; `NotEnoughHistoryError` carries needed and available; `NoResultsError` also carries the tested strategies and target count. The CLI prints skip lines, then the header when the error is `NoResultsError`, then the red line.
- **Rows:** `CalibrationRow` fields match the old dict keys, so `asdict(row)` feeds `_save_cache` and `_append_md` unchanged.
- **Terminal timing:** the skip lines and the "Testing N strategies…" line print after the run, not before it. Captured and piped output is identical in order. On a terminal they appear when the spinner ends. This is a named INV-3 deviation; veto it at approval.
- **Repeated code:** `_TYPICAL_LOWER` exists in `calibrate.py`, `tune.py` and `prize_ev.py`. Move the `calibrate.py` copy as is and keep repeating; story 16.2 owns `tune.py`.
- **API job:** it discards the result and logs one line. `_save_cache` is no longer reached from the endpoint; that is equal today because the cache is never written (see the bug ticket's second open question).
- **Test seams:** patch the adapter class `fetch` (valid before and after the move); patch `calibrate.console` and call `rich.reconfigure` for width 200 and no color; pin locale `en` with `set_locale`; point `_CAL_CACHE` and `_DATA_DIR` at `tmp_path`; block `socket.socket.connect`; stat-snapshot `data/`. A mini Typer app avoids the root callback, which can read the user's config locale.

## Verification

**Commands:**
- `python3 -m pytest tests/test_services_import_guard.py tests/test_services_games.py tests/test_services_calibration.py tests/test_calibration_equivalence.py tests/test_api_calibrate.py tests/test_api_backtest.py tests/test_adapters_registry_consistency.py -q` -- expected: all pass
- `python3 -m pytest tests/test_cli_commands_smoke.py -q -k calibrate` and `python3 -m pytest tests/test_cli_suggest_kelly.py tests/test_daemon.py tests/test_i18n.py -q` -- expected: pass unchanged
- `python3 scripts/check_no_pii.py` -- expected: pass
- `git status --short data/` -- expected: empty

**Manual checks (if no CLI):**
- `git diff --stat` shows no whole-file churn in the edited files (the repo mixes CRLF and LF; these files are LF).

===== END FILE: /home/ag/ws/lottery/_bmad-output/initiative-lottery-engine/tickets/epic-engine-services-interface/tickets/story-calibration-and-game-lookup-run-from-the-services-module-plan.md =====


===== BEGIN FILE: /home/ag/ws/lottery/AGENTS.md =====
## Agent skills

### Issue tracker

Issues live as local markdown files under `.scratch/<feature-slug>/`, matching the existing convention. See `docs/agents/issue-tracker.md`.

### Triage labels

Default canonical label vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context — one `CONTEXT.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.

### UX & Design contracts

Two-file living UX contract at the repo root — `DESIGN.md` (visual identity, adaptive Light/Dark tokens, CLI/TUI parity) and `EXPERIENCE.md` (IA, Jimmy's journeys, voice/tone, states, accessibility). No separate `UX.md`. Visual archives live in `_bmad-output/initiative-lottery-engine/ux-lottery-engine-2026-11-26/`.

### BMAD Customization Register

Every change to the BMAD method or to `bmad-loop` is listed in `BMAD.md` at the repo root. Read it before you edit `_bmad/custom/`, `.agents/skills/`, `.bmad-loop/`, or the dev-model router in `scripts/bmad_loop_router.py`. Add or update its register row in the same commit as the change. Keep machine-specific values in git-ignored files (`*.user.toml`, `.bmad-loop/*.local.toml`).

### Privacy & No-PII Policy (Zero Personal Identifiable Information)

**STRICT RULE — NEVER PERSIST OR COMMIT PII IN REPOSITORY FILES**:
1. **No Real PII in Tracked Files**: Never write, persist, or commit real user Personal Identifiable Information (PII) in tracked files.
   - Forbidden PII:
     - Real birth dates (`YYYY-MM-DD`), full names, and government IDs (CPF/SSN)
     - Personal addresses, exact home GPS coordinates, emails, and phone numbers
     - Personal bankroll or account identifiers
   - Covered paths:
     - Source code (`engine/`, `desktop/`, `cockpit/`, `tui/`) and unit tests (`tests/`)
     - YAML configs (`*.yaml`), documentation (`docs/`), and committed reports (`reports/`)
2. **Use Generic Mock Examples Only**: Use approved generic mocks whenever examples require personal numerology or esoteric inputs. This covers example configs (`personal.example.yaml`, `*_backtest.yaml`), fallback defaults, docstring examples, report examples, and unit test fixtures:
   - Generic mock names: `"JANE DOE"`, `"JOHN DOE"`, `"TEST USER"`, `"GEMINI ENGINE"`, `"TREVO DA SORTE"`
   - Generic mock birth dates: `"1990-01-01"` (canonical default) or synthetic test fixtures (`"2000-04-16"`, `"1990-05-01"`, `"1985-05-15"`)
3. **Runtime & Local-Only PII Input**: Pass real user parameters only at runtime via CLI flags (`--birth-date`, `--full-name`). Otherwise, store them in git-ignored local files (`personal.local.yaml`, `*.local.yaml`, `lottery_personal.toml`).
4. **Redact PII in Exported Reports, Logs, and Guardrail**: Any file written to disk via `--export-md`, JSON/CSV exports, `data/*.jsonl` logs (such as `ticket_log.jsonl`), `.scratch/`, or `reports/` must redact raw PII (`[REDACTED PII]`). The repository runs `python3 scripts/check_no_pii.py` in `.git/hooks/pre-commit` and `pytest`. See `docs/agents/pii-policy.md`, `.agents/rules/no-pii.md`, and `personal.example.yaml`.
5. **Blocklist Maintenance (Mandatory for Agents)**: A user can share a real name, birth date, birthplace, address, or ID in a session. Add the terms to `.pii-blocklist.local` in the same turn. Add the `YYYY-MM-DD`, `DD/MM/YYYY`, and `YYYYMMDD` forms of each date. Then run `python3 scripts/check_no_pii.py` and report the hits without printing any term. This applies to third-party data and to data in a handoff file. Never bypass a hook, rewrite history, or edit the scanner without the user's approval. See section 7 of `docs/agents/pii-policy.md`.

### Global Game Compatibility & Jurisdiction Isolation

**STRICT RULE — UNIVERSAL LOTTERY COMPATIBILITY & JURISDICTION ISOLATION**:
1. **Universal Core Architecture (Zero Hardcoded Assumptions)**: Keep every feature game-agnostic and bind it to abstract contracts (`DrawRules`, `GameDefinition`, `LotteryAdapter`).
   - Scope: filters, generators, analyzers, wheel algorithms, UI dashboards, export tools, CLI commands, and strategies.
   - Forbidden core assumptions: pool size $N=60$, pick count $k=6$, 1-based indexing, single-draw events, fixed ticket costs, or absent bonus balls.
2. **Modular Jurisdiction & Game Structuring**: Isolate jurisdiction-specific rules, APIs, and syndicate mechanics under `engine/adapters/<country_code>/` (e.g., `engine/adapters/br/` for Caixa Loterias, `engine/adapters/us/`, `engine/adapters/eu/`). Shared national rules belong in `<jurisdiction>_base.py` (e.g., `caixa_base.py`), while game-specific rules live in `<game_slug>.py`.
3. **Pluggable Feature Overrides (Hook Pattern)**: Provide pluggable hook or parameter overrides with analytical fallbacks instead of scattered inline conditionals. Use hooks for game-specific behavior:
   - Lotomania 00-99 mirroring and Lotofácil high-density clustering
   - Dupla Sena dual draws, Dia de Sorte Month of Luck, and Powerball bonus pool
4. **Multi-Archetype Support & Verification Bar**: Support all global lottery archetypes:
   - Sparse single-pool, high-density single-pool, and multi-pool or bonus ball
   - Zero-indexed pools, multi-draw games, categorical attributes, and multiple bets
   Validate every new or modified feature across at least 3 distinct game archetypes. Example set: Mega-Sena 6/60, Lotofácil 15/25, and Powerball 5/69+1/26. See `docs/agents/game-compatibility.md`, `.agents/rules/game-compatibility.md`, and `docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md`.

### Reports Organization & Naming Rules

**STRICT RULE — JURISDICTION HIERARCHY & TAXONOMY**:
1. **Directory Structure**: Reports must be structured by jurisdiction and game under `reports/<country_code>/<game_slug>/` (or `reports/<country_code>/studies/`, `reports/<country_code>/teimosinha/`). Never write loose, unorganized reports directly to `reports/`.
2. **Standard File Taxonomy**:
   - Target draw reports: `draw-<ID>-<type>.md` (e.g. `draw-3690-resonance.md`, `draw-3027-cycle.md`, `draw-7117-unfolded-bets.md`)
   - Strategy presets: `strategy-<name>.md` (e.g. `strategy-random-forest.md`, `strategy-bayesian.md`)
   - Narrative examples: `story.example.md`
   - Empirical studies: `reports/<country_code>/studies/<topic>.md`
   - Recurring syndicate runs: `YYYY-MM-DD_<subtype>.md`
3. **Zero Redundant Prefixes**: Never prefix files with `<game_slug>_` when already residing within `<game_slug>/`.
4. **Git Maintenance & PII Bar**: Curated markdown reports are tracked in version control. Ephemeral local drafts (`*.local.*`, `*.tmp.*`, `.scratch/`) are git-ignored. All committed reports must strictly comply with the No-PII policy (`python3 scripts/check_no_pii.py`). See `docs/agents/reports.md` and `.agents/rules/reports.md`.

### Single Canonical CLI Policy (`p4lottery` / `lottery`)

**STRICT RULE — `p4lottery` IS THE ONLY CLI UTILITY IN THIS PROJECT**:
1. **No Standalone or Parallel CLIs**: Never create separate CLI utilities, standalone root-level entrypoints (e.g., `cli.py`, `lottery-omni-generator`), or shadow top-level packages (`core/`, `combinatorics/`, `db/`) outside `engine/`. `./p4lottery` (and its Python package entrypoint alias `lottery` in `engine/cli/main.py`) is the single canonical CLI utility for the entire repository.
2. **Embed Engine Features into `p4lottery`**: Integrate every new engine capability directly into `engine/` (`engine/cli/`, `engine/modules/`, `engine/strategies/`, `engine/wheels/`) and expose it through `./p4lottery` (`lottery`). This includes prediction strategies, statistical or contextual scorers, combinatorial wheel algorithms, budget reduction modes, and data ingestion modules.
3. **Targeted Scripts vs. CLI Engine**: Put targeted tasks outside the core CLI engine in isolated scripts under `scripts/` (or `.scratch/` for ephemeral experiments). Examples include repository guardrails and one-off benchmarks. Browser dispatchers live in `engine/modules/dispatch/` and run through `./p4lottery dispatch`. Never create a competing CLI.
4. **Skills Orchestrate `p4lottery`**: Implement agent workflows and multi-step pipelines as Agent Skills under `.agents/skills/` that invoke `./p4lottery` (`lottery`). Examples include `.agents/skills/lottery-omni-generator/SKILL.md`, `lottery-suggest`, `lottery-wheel`, `lottery-backtest`, `lottery-analyze`, and `lottery-scan`. See `docs/agents/cli-policy.md` and `.agents/rules/cli-policy.md`.

### Browser Dispatch & Playwright Automation Policy

**STRICT RULE — ASSISTED BROWSER DISPATCH FOR CAIXA LOTERIAS**:
1. **Canonical Browser Dispatchers**: Use `./p4lottery dispatch --game <id>` (registry in `engine/modules/dispatch/`) to automate, dispatch, or inject generated bets via Playwright. Today the only dispatcher is Caixa Loterias (`br/*`); run `./p4lottery dispatch --list` for games and options. Pass `--file <path_to_bets.json>` or dynamic presets for `br/*` registry games (such as `br/mega-sena`, `br/lotofacil`, and `br/quina`).
2. **Human-in-the-Loop Architecture (Assisted, Never Autonomous)**: The script runs interactively with a visible browser (`headless=False`) and persistent profile default `--profile-dir .scratch/browser_session`. It pauses for the user to authenticate (CPF/password) and confirm payment. It does NOT bypass credentials, solve CAPTCHAs, or execute financial transactions autonomously; it merely automates mechanical number-filling on the bet slip.
3. **Jurisdiction Scoping**: Each dispatcher serves one jurisdiction and keeps its URLs, selectors, prices, and options inside its own module. `engine/modules/dispatch/caixa.py` targets Caixa Econômica Federal (Brazil) only. Add a new `Dispatcher` subclass for each other jurisdiction. It must keep the safeguards above. Use manual mark sheets when no dispatcher exists. See `docs/agents/browser-dispatch.md` and `.agents/rules/browser-dispatch.md`.

### Documentation Language Policy (English Primary)

**STRICT RULE — ENGLISH PRIMARY FOR `README.md` & CORE DOCS**:
1. **Primary English Standard**: Write core documentation primarily in **English**. This covers `README.md`, `AGENTS.md`, `CONTEXT.md`, ADRs (`docs/adr/`), reference manuals (`docs/reference/`), guides, and agent rules. Keep official regional lottery names (*Lotofácil*, *Mega-Sena*, *Teimosinha*) as proper nouns. Never mix non-English sections into `README.md` or core English docs.
2. **Permitted Exceptions**: Reports under `reports/<country_code>/` may use a regional language when appropriate. Generated outputs and reports may also use another language when a language parameter or user preference requests it. Historical session transcripts (`docs/sessions/`, `docs/gemini-session/`) and raw external clippings (`docs/raw/`) are exempt from retroactive translation. Historical Portuguese reports in `docs/wiki/04-reports-and-forecasts/` remain tolerated until migrated to `reports/<country_code>/`. The file `README.zh-CN.md` is a Simplified Chinese translation of `README.md`. The first line of `README.md` holds the language switcher that links to it. Write Mermaid diagram labels in English docs in English. See `docs/agents/documentation-language.md` and `.agents/rules/documentation-language.md`.

### Documentation Style Policy (ASD-STE100 + Scientific Rigor)

**STRICT RULE — ASD-STE100 PROSE WITH SCIENTIFIC ACCURACY**:

1. **ASD-STE100 Prose**: Write core English documentation in **ASD-STE100 Simplified Technical English**:
   - Use active voice and simple tenses.
   - Limit procedural sentences to 20 words (one instruction per sentence).
   - Limit descriptive sentences to 25 words.
   - Use one word for one meaning.
   - Use vertical lists for 3 or more items.
2. **Technical Names Exemption (TN/TV)**: Keep exact mathematical, statistical, combinatorial, software, and lottery terms as approved Technical Names (TN) and Technical Verbs (TV). Apply ASD-STE100 to the surrounding prose. Update `.vale/styles/config/vocabularies/TechnicalNames/accept.txt` when you add new approved terms.
3. **Scientific Rigor**:
   - State sample sizes ($N$), assumptions, confidence levels, and known limits.
   - Separate mathematical properties, empirical results, and heuristic methods.
   - Keep formulas, units, notation, and citations exact.
   - Distinguish correlation from causation.
   - Never claim a statistical edge without significant out-of-sample evidence.
4. **Scope and Exceptions**: Apply this rule to core Markdown docs (`README.md`, `AGENTS.md`, `CONTEXT.md`, `CHANGELOG.md`, `docs/adr/`, `docs/agents/`, `.agents/rules/`, `docs/architecture/`, `docs/reference/`, `docs/filters/`, `docs/tui/`, `docs/user_guides/`, `docs/wiki/`), CLI help, and docstrings. CI fails only on `error`-level Vale alerts (`ASD-STE100.ScientificHype` and `Vale.Avoid`). These sources are exempt:
   - Localized or narrative reports in `reports/<country_code>/`
   - Archived transcripts and raw clippings in `docs/sessions/`, `docs/gemini-session/`, and `docs/raw/`
   - Working and archival directories: `docs/wayfinder/`, `docs/research/`, `docs/versions/`, and `docs/memory/`
   - Verbatim external quotes

See `docs/agents/documentation-style.md` and `.agents/rules/documentation-style.md` for full rules and Technical Names.

### Third-Party Content & Licensing Policy

**STRICT RULE — DO NOT COMMIT WORKS THAT THE PROJECT CANNOT REDISTRIBUTE**:
1. **No full-text copies**: Never commit a full-text copy of a third-party web page, article, vendor manual, or forum post. Write an own-words note in `docs/research/discovery/`. Keep the original in a private vault.
2. **No copy by paraphrase**: Do not rewrite a vendor manual sentence by sentence. State facts and ideas in your own structure. Compare a new document with its sources by 8-word overlap. Investigate any document above 15%.
3. **Check the license first**: Before you add a skill, a dataset, or a vendored file, read its `LICENSE` file or its `license:` field. Do not add material that forbids redistribution. The Anthropic `docx`, `pdf`, `pptx`, and `xlsx` skills are an example.
4. **Record the source**: When you add a data file, record its source and its terms of use in `THIRD_PARTY_NOTICES.md`.
5. **Ship the notices**: Each release archive holds `LICENSE` and `THIRD_PARTY_NOTICES.md`.

See `.agents/rules/third-party-content.md` and `THIRD_PARTY_NOTICES.md`.

===== END FILE: /home/ag/ws/lottery/AGENTS.md =====


===== BEGIN FILE: /home/ag/ws/lottery/_bmad-output/initiative-lottery-engine/tickets/epic-engine-services-interface/tickets/story-16.1.diff =====
diff --git a/CHANGELOG.md b/CHANGELOG.md
index 2b1b78b..9940b05 100644
--- a/CHANGELOG.md
+++ b/CHANGELOG.md
@@ -12,6 +12,12 @@ Pre-public internal releases (`1.0.0` through `11.13.0`) live in [docs/CHANGELOG
 
 ### Changed
 
+- **Calibration and game lookup run from the services module (Story 16.1)**:
+  - Added `engine/services/games.py`. It holds the game lookup without Typer or Rich and the typed `UnknownGameError`. `engine.cli.utils.get_adapter` now wraps it and still prints the "not available" message and exits with code 1.
+  - Added `engine/services/calibration.py`. `run_calibration` returns a `CalibrationResult` and raises typed errors. The `calibrate` command renders that result. Its output is unchanged for the same arguments and history.
+  - `POST /games/{name}/calibrate` runs the service in a background task. The API no longer imports the game lookup or the `calibrate` command from the CLI. The `tune` and `expert-suggest` imports stay until stories 16.2 and 16.3.
+  - `POST /games/{name}/backtest` on an unknown game now answers HTTP 404 with the detail "Unknown or unavailable game: <id>". It answered HTTP 500 before.
+  - `engine.services.backtest` no longer imports the CLI.
 - **One normalization path for `--locale` and `P4_LOCALE` (Story 10.5)**:
   - `resolve_locale` now normalizes `P4_LOCALE` with `normalize_locale`. The duplicate prefix loop is gone. An unsupported `P4_LOCALE` tag, such as `ja`, is still skipped.
   - Added the optional `default` parameter to `normalize_locale`. `default=None` returns `None` for an empty or unsupported tag. The default value stays `en`.
diff --git a/engine/api/main.py b/engine/api/main.py
index 9ab999a..5a176ed 100644
--- a/engine/api/main.py
+++ b/engine/api/main.py
@@ -16,7 +16,8 @@ from engine.api.models import (
 )
 from engine import __version__
 from engine.adapters.registry import registry as game_registry
-from engine.cli.utils import get_adapter
+from engine.services.calibration import CalibrationError, run_calibration
+from engine.services.games import UnknownGameError, get_game_adapter
 from engine.modules.frequency import analyze as analyze_frequency
 from engine.strategies import get_strategy, list_strategies
 import engine.strategies.statistical # Trigger registration
@@ -41,15 +42,11 @@ UNIFORMITY_ALPHA = 0.05
 
 
 def _adapter_or_404(name: str):
-    """Return the adapter for a game id. Map an unknown game to HTTP 404.
-
-    `get_adapter` is a CLI helper. For an unknown game it prints a message and
-    raises `typer.Exit`, which a handler does not catch, so the client got HTTP 500.
-    """
-    game = game_registry.get_game(name)
-    if not game or not game.data_available:
+    """Return the adapter for a game id. Map an unknown game to HTTP 404."""
+    try:
+        return get_game_adapter(name)
+    except UnknownGameError:
         raise HTTPException(status_code=404, detail=f"Unknown or unavailable game: {name}")
-    return get_adapter(name)
 
 @app.middleware("http")
 async def timeout_middleware(request: Request, call_next):
@@ -88,7 +85,7 @@ async def list_games(details: bool = False):
         summary = GameSummary(name=game.id, description=game.name)
         if details:
             try:
-                df = get_adapter(game.id).fetch()
+                df = get_game_adapter(game.id).fetch()
                 summary.total_draws = len(df)
                 if not df.empty:
                     last_draw = df.iloc[-1]
@@ -201,6 +198,8 @@ async def backtest_strategy(name: str, request: BacktestRequest):
         return BacktestResponse.model_validate(result)
     except UnknownStrategyError as e:
         raise HTTPException(status_code=400, detail=str(e))
+    except UnknownGameError:
+        raise HTTPException(status_code=404, detail=f"Unknown or unavailable game: {name}")
     except HTTPException:
         raise
     except ValueError as e:
@@ -291,23 +290,35 @@ async def prune_strategies(name: str, window: int = 30, threshold: float = 0.02)
     except ValueError as e:
         raise HTTPException(status_code=404, detail=str(e))
 
-@app.post("/games/{name:path}/calibrate")
-async def calibrate_game(name: str, request: CalibrateRequest, background_tasks: BackgroundTasks):
+def _run_calibration_job(name: str, request: CalibrateRequest) -> None:
+    """Run one calibration in a background task and log how it ended.
+
+    The result is not stored. The service writes nothing, and the CLI owns the cache write.
+    """
+    logger = logging.getLogger(__name__)
     try:
-        from engine.cli.commands.calibrate import calibrate as calibrate_impl
-        # Run calibrate in background as it is slow
-        background_tasks.add_task(
-            calibrate_impl, 
-            name, 
-            request.draws, 
-            request.strategies, 
-            request.limit, 
-            None, # export_md
-            request.min_training
+        result = run_calibration(
+            name,
+            draws=request.draws,
+            strategies=request.strategies,
+            window=request.limit,
+            min_training=request.min_training,
         )
-        return {"message": f"Calibration started for {name}"}
-    except ValueError as e:
-        raise HTTPException(status_code=404, detail=str(e))
+    except (UnknownGameError, CalibrationError) as exc:
+        logger.warning("Calibration for %s failed: %s", name, exc)
+        return
+    best = result.rows[0]
+    logger.info(
+        "Calibration for %s finished: %d strategies over %d draws, best %s (lift %.3f)",
+        name, len(result.rows), result.n_targets, best.name, best.lift,
+    )
+
+
+@app.post("/games/{name:path}/calibrate")
+async def calibrate_game(name: str, request: CalibrateRequest, background_tasks: BackgroundTasks):
+    # Run calibrate in background as it is slow
+    background_tasks.add_task(_run_calibration_job, name, request)
+    return {"message": f"Calibration started for {name}"}
 
 @app.post("/games/{name:path}/tune")
 async def tune_game(name: str, request: TuneRequest, background_tasks: BackgroundTasks):
diff --git a/engine/cli/commands/calibrate.py b/engine/cli/commands/calibrate.py
index 82577d9..ccdc1d9 100644
--- a/engine/cli/commands/calibrate.py
+++ b/engine/cli/commands/calibrate.py
@@ -4,28 +4,9 @@ Calibrate Command 🎯
 Empirical strategy calibration — ranks strategies by real hit rates against
 historical draws rather than statistical proxies.
 
-Algorithm (strict out-of-sample)
----------------------------------
-For each target draw d in the last N draws:
-  1. Training data = all draws BEFORE d (no lookahead)
-  2. Run strategy.suggest() on training data → top pick_count numbers
-  3. Count hits = |predicted ∩ actual|
-
-Aggregate across all target draws:
-  • mean_hits  — average match count
-  • hit_rate   — mean_hits / pick_count  (fraction of picks that matched)
-  • baseline   — expected random hit rate = pick_count / pool_size
-  • lift       — hit_rate / baseline  (> 1 = above random)
-  • lift_pct   — (lift − 1) × 100
-
-Comparison
-----------
-  Leaderboard:  statistical proxies (stability × discrimination)
-  Calibrate:    real outcomes (did the strategy's picks appear?)
-
-These are complementary — a strategy can score well on one but not the other.
-High lift with low leaderboard score = overfitted. High leaderboard score with
-lift ≈ 1 = statistically clean but not predictive.
+The computation lives in `engine/services/calibration.py`. This module parses
+the arguments, calls the service, renders the result, saves the cache and
+exports the report.
 
 Example
 -------
@@ -37,56 +18,30 @@ Example
 
 from __future__ import annotations
 
-import time
-from collections import defaultdict
+from dataclasses import asdict
 from datetime import date as _date
 from pathlib import Path
 from typing import Annotated, Optional
 
-import numpy as np
 import typer
 from rich.console import Console
 from rich.panel import Panel
-from rich.rule import Rule
 from rich.table import Table
 
-from engine.cli.utils import get_adapter, print_command_summary
-from engine.strategies import get_strategy, STRATEGY_PRESETS, list_strategies
+from engine.cli.utils import print_command_summary, report_unknown_game
+from engine.services.calibration import (
+    CalibrationError,
+    CalibrationResult,
+    NoResultsError,
+    run_calibration,
+)
+from engine.services.games import UnknownGameError
 
 console = Console()
 
 _DATA_DIR = Path(__file__).parent.parent.parent.parent / "data"
 _CAL_CACHE = _DATA_DIR / "calibration_cache.json"
 
-# --- Typical Prizes and Payout Helpers ---
-_TYPICAL_LOWER: dict[str, dict[int, float]] = {
-    "br/mega-sena":  {4: 1_400.0,  5: 36_000.0, 6: 10_000_000.0},
-    "br/lotofacil":  {11: 6.0, 12: 25.0, 13: 120.0, 14: 1_200.0, 15: 1_500_000.0},
-    "us/powerball":  {3: 7.0,    4: 100.0, 5: 1_000_000.0, 6: 40_000_000.0},
-    "us/megamillions": {3: 10.0, 4: 150.0, 5: 1_000_000.0, 6: 40_000_000.0},
-}
-
-def _hyp_prob(pool: int, pick: int, match: int) -> float:
-    from math import comb
-    denom = comb(pool, pick)
-    if denom == 0:
-        return 0.0
-    numer = comb(pick, match) * comb(pool - pick, pick - match)
-    return numer / denom
-
-def calculate_simulated_prize(game_id: str, hits: int, rules: Any) -> float:
-    prizes = _TYPICAL_LOWER.get(game_id, {})
-    if hits in prizes:
-        return prizes[hits]
-    if hits in rules.prize_tiers:
-        lo, hi = rules.number_range
-        pool = hi - lo + 1
-        pick = rules.pick_count
-        prob = _hyp_prob(pool, pick, hits)
-        if prob > 0:
-            return min(10_000_000.0, rules.ticket_price * 0.5 / prob)
-    return 0.0
-
 
 def calibrate(
     lottery: Annotated[str, typer.Argument(help="Lottery name [Required]")],
@@ -115,148 +70,71 @@ def calibrate(
     """
     print_command_summary("calibrate", lottery, strategies=strategies, draws=draws, window=window)
 
-    adapter = get_adapter(lottery)
-    df = adapter.fetch()
-    rules = adapter.rules
-    lo, hi = rules.number_range
-    pool_size = hi - lo + 1
-    pick_count = rules.pick_count
-
-    # Resolve strategy list (Smart Expansion)
-    raw_names = [s.strip() for s in strategies.split(",") if s.strip()]
-    strat_names = []
-    
-    for name in raw_names:
-        if name == "all":
-            strat_names.extend([s["name"] for s in list_strategies()])
-        elif name in STRATEGY_PRESETS:
-            strat_names.extend(STRATEGY_PRESETS[name])
-        elif name == "default":
-            # Calibrate specific default group
-            strat_names.extend(["weighted", "markov", "bayesian", "monte_carlo", "spectral", "cycle"])
-        else:
-            strat_names.append(name)
-            
-    # Deduplicate while preserving order
-    strat_names = list(dict.fromkeys(strat_names))
-
-    # Validate strategies up front
-    valid: list[str] = []
-    for name in strat_names:
-        try:
-            get_strategy(name)
-            valid.append(name)
-        except Exception:
-            console.print(f"  [dim]skip {name} (not available)[/dim]")
-    strat_names = valid
-
-    if not strat_names:
-        console.print("[red]No valid strategies.[/red]")
+    try:
+        result = _run_with_status(
+            lottery, draws=draws, strategies=strategies, window=window,
+            min_training=min_training, metric=metric,
+        )
+    except UnknownGameError as exc:
+        report_unknown_game(exc)
+    except CalibrationError as exc:
+        _print_skipped(exc.skipped)
+        if isinstance(exc, NoResultsError):
+            _print_header(len(exc.strategies), exc.n_targets, window)
+        console.print(f"[red]{exc}[/red]")
         raise typer.Exit(1)
 
-    # Select target draws (last N, with enough training history before each)
-    all_rows = df.reset_index(drop=True)
-    n_total  = len(all_rows)
-    target_indices: list[int] = []
-    for i in range(n_total - draws, n_total):
-        if i < min_training:
-            continue
-        target_indices.append(i)
-
-    if not target_indices:
-        console.print(f"[red]Not enough draws. Need ≥{draws + min_training}, have {n_total}.[/red]")
-        raise typer.Exit(1)
+    _print_skipped(result.skipped)
+    _print_header(len(result.strategies), result.n_targets, window)
+    _print_table(result)
+    _print_summary(result, window)
+
+    # Save to cache (used by forecast --use-calibration)
+    rows = [asdict(r) for r in result.rows]
+    _save_cache(lottery, rows)
+    console.print(f"[dim]✔ Calibration cached to {_CAL_CACHE.name}[/dim]")
+
+    if export_md:
+        _append_md(export_md, lottery, result.game_name, _date.today(), rows,
+                   result.n_targets, window, result.baseline, result.pick_count,
+                   result.pool_size, result.currency)
+        console.print(f"[green]✔ Calibration report appended to {export_md}[/green]")
+
+
+def _run_with_status(lottery: str, **options) -> CalibrationResult:
+    """Run the service with a status line that shows the draw position and strategy name."""
+    status = console.status("")
+    spinning = False
+
+    def on_progress(position: int, total: int, name: str) -> None:
+        nonlocal spinning
+        if not spinning:
+            status.start()
+            spinning = True
+        status.update(f"[dim]draw {position}/{total}  strategy {name}…[/dim]")
+
+    try:
+        return run_calibration(lottery, on_progress=on_progress, **options)
+    finally:
+        if spinning:
+            status.stop()
 
-    n_targets = len(target_indices)
+
+def _print_skipped(skipped: list[str]) -> None:
+    for name in skipped:
+        console.print(f"  [dim]skip {name} (not available)[/dim]")
+
+
+def _print_header(n_strategies: int, n_targets: int, window: int) -> None:
     console.print(
-        f"\n[dim]Testing {len(strat_names)} strategies over {n_targets} target draws "
+        f"\n[dim]Testing {n_strategies} strategies over {n_targets} target draws "
         f"(training window ≤ {window} draws each)...[/dim]\n"
     )
 
-    # Random baseline: expected hits when randomly picking pick_count from pool
-    baseline = pick_count * pick_count / pool_size  # E[hits] if strategy == random
-
-    # ── Main calibration loop ─────────────────────────────────────────────────
-    results: dict[str, list[int]] = defaultdict(list)
-
-    with console.status("") as status:
-        for t_idx, target_pos in enumerate(target_indices):
-            target_row   = all_rows.iloc[target_pos]
-            actual_nums  = set(target_row["numbers"])
-            # Training: draws strictly before target_pos, capped at window
-            train_start  = max(0, target_pos - window)
-            train_df     = all_rows.iloc[train_start:target_pos]
-
-            if len(train_df) < min_training:
-                continue
-
-            for name in strat_names:
-                status.update(
-                    f"[dim]draw {t_idx+1}/{n_targets}  strategy {name}…[/dim]"
-                )
-                try:
-                    strat  = get_strategy(name)
-                    res    = strat.suggest(train_df, rules, count=1, temperature=0.0)
-                    ticket = sorted(res.tickets[0]) if res.tickets else []
-                    hits   = len(set(ticket) & actual_nums)
-                    results[name].append(hits)
-                except Exception:
-                    pass
-
-    if not results:
-        console.print("[red]No results produced.[/red]")
-        raise typer.Exit(1)
-
-    # ── Build ranked table ────────────────────────────────────────────────────
-    rows: list[dict] = []
-    for name, hit_list in results.items():
-        if not hit_list:
-            continue
-        mean_h  = float(np.mean(hit_list))
-        std_h   = float(np.std(hit_list))
-        hr      = mean_h / pick_count
-        lift    = hr / (baseline / pick_count) if baseline > 0 else 1.0
-        lift_pct = (lift - 1.0) * 100.0
-        best    = max(hit_list)
-        n       = len(hit_list)
-        
-        # Simulated financials
-        ticket_cost = rules.ticket_price if rules.ticket_price > 0 else 1.0
-        total_payout = sum(calculate_simulated_prize(lottery, h, rules) for h in hit_list)
-        total_cost = len(hit_list) * ticket_cost
-        profit = total_payout - total_cost
-        roi = (total_payout / total_cost * 100.0) if total_cost > 0 else 0.0
-        
-        # Precision metric (hypergeometric/exponential weighting of hits)
-        min_win_tier = min(rules.prize_tiers) if rules.prize_tiers else 3
-        precision = float(np.mean([2**(h - min_win_tier + 1) if h >= min_win_tier else 0.0 for h in hit_list]))
-        
-        rows.append({
-            "name":      name,
-            "mean_hits": mean_h,
-            "std":       std_h,
-            "hit_rate":  hr,
-            "lift":      lift,
-            "lift_pct":  lift_pct,
-            "best":      best,
-            "profit":    profit,
-            "roi":       roi,
-            "precision": precision,
-            "n":         n,
-        })
-
-    # Sort by chosen metric
-    sort_key = (
-        "profit" if metric == "profit"
-        else "roi" if metric == "roi"
-        else "precision" if metric == "precision"
-        else "mean_hits" if metric == "hits"
-        else "lift"
-    )
-    rows.sort(key=lambda r: r[sort_key], reverse=True)
 
+def _print_table(result: CalibrationResult) -> None:
     table = Table(
-        title=f"Strategy Calibration — {rules.name}  ({n_targets} draws)",
+        title=f"Strategy Calibration — {result.game_name}  ({result.n_targets} draws)",
         box=None, padding=(0, 1), header_style="bold",
     )
     table.add_column("#",         justify="right",  style="dim")
@@ -272,73 +150,64 @@ def calibrate(
     table.add_column("Best",      justify="right",  style="dim")
     table.add_column("N",         justify="right",  style="dim")
 
-    for rank, r in enumerate(rows, 1):
-        lift_str  = f"{r['lift']:.3f}"
+    for rank, r in enumerate(result.rows, 1):
+        lift_str  = f"{r.lift:.3f}"
         lift_fmt  = (
-            f"[bold green]{lift_str}[/bold green]" if r["lift"] >= 1.05
-            else f"[green]{lift_str}[/green]" if r["lift"] >= 1.01
-            else f"[red]{lift_str}[/red]" if r["lift"] < 0.97
+            f"[bold green]{lift_str}[/bold green]" if r.lift >= 1.05
+            else f"[green]{lift_str}[/green]" if r.lift >= 1.01
+            else f"[red]{lift_str}[/red]" if r.lift < 0.97
             else f"[dim]{lift_str}[/dim]"
         )
-        lp        = r["lift_pct"]
+        lp        = r.lift_pct
         lp_str    = f"{'+'if lp >= 0 else ''}{lp:.1f}%"
         lp_fmt    = (
             f"[green]{lp_str}[/green]" if lp >= 1
             else f"[red]{lp_str}[/red]" if lp < -1
             else f"[dim]{lp_str}[/dim]"
         )
-        profit_style = "bold green" if r["profit"] > 0 else "green" if r["profit"] == 0 else "red"
-        roi_style = "bold green" if r["roi"] > 100 else "green" if r["roi"] > 0 else "red"
-        
+        profit_style = "bold green" if r.profit > 0 else "green" if r.profit == 0 else "red"
+        roi_style = "bold green" if r.roi > 100 else "green" if r.roi > 0 else "red"
+
         table.add_row(
             str(rank),
-            r["name"],
-            f"{r['mean_hits']:.3f}",
-            f"±{r['std']:.3f}",
-            f"{r['hit_rate']:.4f}",
+            r.name,
+            f"{r.mean_hits:.3f}",
+            f"±{r.std:.3f}",
+            f"{r.hit_rate:.4f}",
             lift_fmt,
             lp_fmt,
-            f"[{profit_style}]{rules.currency} {r['profit']:.2f}[/]",
-            f"[{roi_style}]{r['roi']:.1f}%[/]",
-            f"{r['precision']:.2f}",
-            str(r["best"]),
-            str(r["n"]),
+            f"[{profit_style}]{result.currency} {r.profit:.2f}[/]",
+            f"[{roi_style}]{r.roi:.1f}%[/]",
+            f"{r.precision:.2f}",
+            str(r.best),
+            str(r.n),
         )
 
     console.print()
     console.print(table)
 
+
+def _print_summary(result: CalibrationResult, window: int) -> None:
     # Baseline row
-    bl_hits = baseline
     console.print(
-        f"\n[dim]Random baseline: {bl_hits:.3f} expected hits/draw  "
-        f"(pick {pick_count} from {pool_size})  |  "
+        f"\n[dim]Random baseline: {result.baseline:.3f} expected hits/draw  "
+        f"(pick {result.pick_count} from {result.pool_size})  |  "
         f"Lift > 1.0 = above random[/dim]"
     )
 
     # Best strategy summary
-    if rows:
-        top = rows[0]
-        verdict = "above" if top["lift"] > 1.0 else "at or below"
+    if result.rows:
+        top = result.rows[0]
         console.print()
         console.print(Panel(
-            f"Best: [bold cyan]{top['name']}[/bold cyan]  "
-            f"mean hits={top['mean_hits']:.3f}  lift={top['lift']:.3f}  "
-            f"Net Profit=[bold]{rules.currency} {top['profit']:.2f}[/] (ROI: {top['roi']:.1f}%) · Precision={top['precision']:.2f}\n"
-            f"[dim]Tested {n_targets} draws  ·  training window ≤ {window}[/dim]",
+            f"Best: [bold cyan]{top.name}[/bold cyan]  "
+            f"mean hits={top.mean_hits:.3f}  lift={top.lift:.3f}  "
+            f"Net Profit=[bold]{result.currency} {top.profit:.2f}[/] (ROI: {top.roi:.1f}%) · Precision={top.precision:.2f}\n"
+            f"[dim]Tested {result.n_targets} draws  ·  training window ≤ {window}[/dim]",
             title="🎯 Calibration Summary",
             border_style="cyan",
         ))
 
-    # Save to cache (used by forecast --use-calibration)
-    _save_cache(lottery, rows)
-    console.print(f"[dim]✔ Calibration cached to {_CAL_CACHE.name}[/dim]")
-
-    if export_md:
-        _append_md(export_md, lottery, rules.name, _date.today(), rows,
-                   n_targets, window, baseline, pick_count, pool_size, rules.currency)
-        console.print(f"[green]✔ Calibration report appended to {export_md}[/green]")
-
 
 def _save_cache(lottery: str, rows: list[dict]) -> None:
     """Persist calibration lift scores to data/calibration_cache.json."""
diff --git a/engine/cli/utils.py b/engine/cli/utils.py
index 8e102b7..6887f70 100644
--- a/engine/cli/utils.py
+++ b/engine/cli/utils.py
@@ -6,12 +6,11 @@ Common helper functions for the Lottery Engine CLI.
 
 from __future__ import annotations
 
-import importlib
 import math
 import json
 import time
 from pathlib import Path
-from typing import Any, Optional, Callable, Awaitable, TYPE_CHECKING
+from typing import Any, Optional, Callable, Awaitable, NoReturn, TYPE_CHECKING
 
 import typer
 from rich import print as rprint
@@ -25,6 +24,7 @@ if TYPE_CHECKING:
 
 from engine._paths import DATA_DIR
 from engine.adapters.registry import registry
+from engine.services.games import ADAPTER_MAP, UnknownGameError, get_game_adapter  # noqa: F401  (ADAPTER_MAP is re-exported)
 from engine.i18n import t
 
 _PERSONAL_CONFIG_KEYS = ("full_name", "birth_date")
@@ -67,24 +67,6 @@ def load_local_config() -> dict[str, Any]:
 
 console = Console()
 
-# Adapter short-name (registry.yaml's `adapter:` field) -> fully-qualified class path.
-# Module-level (rather than local to get_adapter()) so it can be cross-checked against
-# data/registry.yaml directly — see tests/test_adapters_registry_consistency.py, added
-# after dupla_sena/dia_de_sorte/lotomania sat here fully wired but missing from the
-# registry, making them unreachable from the CLI despite being fully implemented.
-ADAPTER_MAP = {
-    "mega_sena": "engine.adapters.br.mega_sena.MegaSenaAdapter",
-    "lotofacil": "engine.adapters.br.lotofacil.LotofacilAdapter",
-    "quina": "engine.adapters.br.quina.QuinaAdapter",
-    "dupla_sena": "engine.adapters.br.dupla_sena.DuplaSenaAdapter",
-    "dia_de_sorte": "engine.adapters.br.dia_de_sorte.DiaDeSorteAdapter",
-    "mais_milionaria": "engine.adapters.br.mais_milionaria.MaisMilionariaAdapter",
-    "lotomania": "engine.adapters.br.lotomania.LotomaniaAdapter",
-    "powerball": "engine.adapters.us.powerball.PowerballAdapter",
-    "mega_millions": "engine.adapters.us.mega_millions.MegaMillionsAdapter",
-    "euro_millions": "engine.adapters.eu.euro_millions.EuroMillionsAdapter",
-}
-
 # --- Caching Primitives 🗄️ ---
 
 def get_cached_data(cache_name: str, fetch_func: Callable[[], Any], ttl: int = 3600) -> Any:
@@ -214,32 +196,22 @@ def format_confidence(score: float) -> str:
     return f"[{color}]{score:.3f} ({pct:.1f}%)[/{color}]"
 
 
+def report_unknown_game(exc: UnknownGameError) -> NoReturn:
+    """Print the "not available" message for an unknown game and exit with code 1."""
+    available = exc.available
+    rprint(
+        f"[red]{t('cli.err_not_available', lottery_id=exc.game_id)}[/red]\n"
+        + t("cli.available_list", items=", ".join(available[:15]), more=len(available) - 15)
+    )
+    raise typer.Exit(1)
+
+
 def get_adapter(lottery_id: str):  # type: ignore[return]
-    """Dynamically load an adapter by name (canonical or alias)."""
-    # Ensure lottery_id is a string
-    lottery_id = str(lottery_id)
-    
-    game = registry.get_game(lottery_id)
-    if not game or not game.data_available:
-        available = [g.id for g in registry.list_games(only_available=True)]
-        rprint(
-            f"[red]{t('cli.err_not_available', lottery_id=lottery_id)}[/red]\n"
-            + t("cli.available_list", items=", ".join(available[:15]), more=len(available) - 15)
-        )
-        raise typer.Exit(1)
-
-    # Resolve adapter class path if explicit adapter specified
-    if game.adapter:
-        path = ADAPTER_MAP.get(game.adapter, game.adapter)
-        if path and "." in path:
-            module_path, class_name = path.rsplit(".", 1)
-            module = importlib.import_module(module_path)
-            cls = getattr(module, class_name)
-            return cls()
-
-    # Fallback to generic adapter using registry rules and draw_file/storage
-    from engine.adapters import GenericLotteryAdapter
-    return GenericLotteryAdapter(game)
+    """Load an adapter by name (canonical or alias). On an unknown game, print and exit 1."""
+    try:
+        return get_game_adapter(lottery_id)
+    except UnknownGameError as exc:
+        report_unknown_game(exc)
 
 
 def resolve_strategies(
diff --git a/engine/services/backtest.py b/engine/services/backtest.py
index 132be09..56bdaad 100644
--- a/engine/services/backtest.py
+++ b/engine/services/backtest.py
@@ -16,7 +16,7 @@ from typing import Any, Callable
 
 import pandas as pd
 
-from engine.cli.utils import get_adapter
+from engine.services.games import get_game_adapter
 from engine.strategies import STRATEGY_PRESETS, get_strategy, list_strategies
 
 
@@ -216,7 +216,7 @@ def run_backtest(
         except KeyError as exc:
             raise UnknownStrategyError(f"Unknown strategy '{name}'.") from exc
 
-    adapter = get_adapter(lottery)
+    adapter = get_game_adapter(lottery)
     df = adapter.fetch()
 
     target_rows = _resolve_target_rows(df, draw_id, prev)
diff --git a/engine/services/calibration.py b/engine/services/calibration.py
new file mode 100644
index 0000000..5c5944c
--- /dev/null
+++ b/engine/services/calibration.py
@@ -0,0 +1,330 @@
+"""
+Calibration Service 🎯
+======================
+Empirical strategy calibration — ranks strategies by real hit rates against
+historical draws rather than statistical proxies.
+
+Framework-agnostic: no Typer, Rich or FastAPI, and no terminal output. The CLI
+renders the result (engine/cli/commands/calibrate.py). The API runs the same
+function in a background task (engine/api/main.py).
+
+Algorithm (strict out-of-sample)
+---------------------------------
+For each target draw d in the last N draws:
+  1. Training data = all draws BEFORE d (no lookahead)
+  2. Run strategy.suggest() on training data → top pick_count numbers
+  3. Count hits = |predicted ∩ actual|
+
+Aggregate across all target draws:
+  • mean_hits  — average match count
+  • hit_rate   — mean_hits / pick_count  (fraction of picks that matched)
+  • baseline   — expected random hit rate = pick_count / pool_size
+  • lift       — hit_rate / baseline  (> 1 = above random)
+  • lift_pct   — (lift − 1) × 100
+
+Comparison
+----------
+  Leaderboard:  statistical proxies (stability × discrimination)
+  Calibrate:    real outcomes (did the strategy's picks appear?)
+
+These are complementary — a strategy can score well on one but not the other.
+High lift with low leaderboard score = overfitted. High leaderboard score with
+lift ≈ 1 = statistically clean but not predictive.
+"""
+
+from __future__ import annotations
+
+from collections import defaultdict
+from dataclasses import dataclass, field
+from typing import Any, Callable
+
+import numpy as np
+import pandas as pd
+
+from engine.services.games import get_game_adapter
+from engine.strategies import STRATEGY_PRESETS, get_strategy, list_strategies
+
+# --- Typical Prizes and Payout Helpers ---
+_TYPICAL_LOWER: dict[str, dict[int, float]] = {
+    "br/mega-sena":  {4: 1_400.0,  5: 36_000.0, 6: 10_000_000.0},
+    "br/lotofacil":  {11: 6.0, 12: 25.0, 13: 120.0, 14: 1_200.0, 15: 1_500_000.0},
+    "us/powerball":  {3: 7.0,    4: 100.0, 5: 1_000_000.0, 6: 40_000_000.0},
+    "us/megamillions": {3: 10.0, 4: 150.0, 5: 1_000_000.0, 6: 40_000_000.0},
+}
+
+
+def _hyp_prob(pool: int, pick: int, match: int) -> float:
+    from math import comb
+    denom = comb(pool, pick)
+    if denom == 0:
+        return 0.0
+    numer = comb(pick, match) * comb(pool - pick, pick - match)
+    return numer / denom
+
+
+def calculate_simulated_prize(game_id: str, hits: int, rules: Any) -> float:
+    prizes = _TYPICAL_LOWER.get(game_id, {})
+    if hits in prizes:
+        return prizes[hits]
+    if hits in rules.prize_tiers:
+        lo, hi = rules.number_range
+        pool = hi - lo + 1
+        pick = rules.pick_count
+        prob = _hyp_prob(pool, pick, hits)
+        if prob > 0:
+            return min(10_000_000.0, rules.ticket_price * 0.5 / prob)
+    return 0.0
+
+
+# --- Results and errors ---
+
+
+@dataclass
+class CalibrationRow:
+    """The figures of one strategy over all target draws."""
+
+    name: str
+    mean_hits: float
+    std: float
+    hit_rate: float
+    lift: float
+    lift_pct: float
+    best: int
+    profit: float
+    roi: float
+    precision: float
+    n: int
+
+
+@dataclass
+class CalibrationResult:
+    """The ranked rows of one calibration run, with the game facts a caller needs to show them.
+
+    `strategies` lists every strategy that was tested, in first-seen order.
+    `skipped` lists the names that were not available. `rows` holds one row for
+    each strategy that produced a result, best first.
+    """
+
+    game_name: str
+    strategies: list[str]
+    n_targets: int
+    baseline: float
+    pick_count: int
+    pool_size: int
+    currency: str
+    skipped: list[str] = field(default_factory=list)
+    rows: list[CalibrationRow] = field(default_factory=list)
+
+
+class CalibrationError(Exception):
+    """Base class of the calibration errors. `skipped` lists the names that were not available."""
+
+    def __init__(self, message: str, skipped: list[str] | None = None) -> None:
+        super().__init__(message)
+        self.skipped = list(skipped or [])
+
+
+class NoValidStrategiesError(CalibrationError):
+    """Raised when no strategy in the selection is available."""
+
+    def __init__(self, skipped: list[str] | None = None) -> None:
+        super().__init__("No valid strategies.", skipped)
+
+
+class NotEnoughHistoryError(CalibrationError):
+    """Raised when no target draw has the minimum number of earlier draws."""
+
+    def __init__(self, needed: int, available: int, skipped: list[str] | None = None) -> None:
+        self.needed = needed
+        self.available = available
+        super().__init__(f"Not enough draws. Need ≥{needed}, have {available}.", skipped)
+
+
+class NoResultsError(CalibrationError):
+    """Raised when no strategy produced a result on any target draw.
+
+    `strategies` and `n_targets` hold what the run tested.
+    """
+
+    def __init__(
+        self, strategies: list[str], n_targets: int, skipped: list[str] | None = None
+    ) -> None:
+        self.strategies = list(strategies)
+        self.n_targets = n_targets
+        super().__init__("No results produced.", skipped)
+
+
+# --- Service ---
+
+
+def expand_strategies(selection: str) -> list[str]:
+    """Expand a comma-separated selection into strategy names.
+
+    `all` gives every registered strategy and a preset name gives its members.
+    Each name appears once, in first-seen order.
+    """
+    names: list[str] = []
+    for name in (s.strip() for s in selection.split(",") if s.strip()):
+        if name == "all":
+            names.extend([s["name"] for s in list_strategies()])
+        elif name in STRATEGY_PRESETS:
+            names.extend(STRATEGY_PRESETS[name])
+        else:
+            names.append(name)
+    return list(dict.fromkeys(names))
+
+
+def run_calibration(
+    lottery: str,
+    *,
+    draws: int = 15,
+    strategies: str = "default",
+    window: int = 50,
+    min_training: int = 30,
+    metric: str = "lift",
+    history: pd.DataFrame | None = None,
+    on_progress: Callable[[int, int, str], None] | None = None,
+) -> CalibrationResult:
+    """Test each strategy on the last `draws` draws of `lottery`, one draw at a time.
+
+    "Blind" testing: a strategy sees only the draws before the target draw,
+    at most `window` of them. A target draw with fewer than `min_training`
+    earlier draws is not tested. A strategy that raises an error on a target
+    draw leaves that draw out of its figures.
+
+    `history` is the draw frame. When it is `None`, the function reads it with
+    `adapter.fetch()`. `on_progress(position, total, strategy)` runs before
+    each strategy on each target draw; `position` counts from 1.
+
+    Raise `UnknownGameError`, `NoValidStrategiesError`, `NotEnoughHistoryError`
+    or `NoResultsError`. Rank rows by `metric`: lift, hits, profit, roi or
+    precision. Any other value ranks by lift.
+    """
+    adapter = get_game_adapter(lottery)
+    df = history if history is not None else adapter.fetch()
+    rules = adapter.rules
+    lo, hi = rules.number_range
+    pool_size = hi - lo + 1
+    pick_count = rules.pick_count
+
+    # Resolve strategy list (Smart Expansion)
+    strat_names = expand_strategies(strategies)
+
+    # Validate strategies up front
+    valid: list[str] = []
+    skipped: list[str] = []
+    for name in strat_names:
+        try:
+            get_strategy(name)
+            valid.append(name)
+        except Exception:
+            skipped.append(name)
+    strat_names = valid
+
+    if not strat_names:
+        raise NoValidStrategiesError(skipped)
+
+    # Select target draws (last N, with enough training history before each)
+    all_rows = df.reset_index(drop=True)
+    n_total  = len(all_rows)
+    target_indices: list[int] = []
+    for i in range(n_total - draws, n_total):
+        if i < min_training:
+            continue
+        target_indices.append(i)
+
+    if not target_indices:
+        raise NotEnoughHistoryError(draws + min_training, n_total, skipped)
+
+    n_targets = len(target_indices)
+
+    # Random baseline: expected hits when randomly picking pick_count from pool
+    baseline = pick_count * pick_count / pool_size  # E[hits] if strategy == random
+
+    # ── Main calibration loop ─────────────────────────────────────────────────
+    results: dict[str, list[int]] = defaultdict(list)
+
+    for t_idx, target_pos in enumerate(target_indices):
+        target_row   = all_rows.iloc[target_pos]
+        actual_nums  = set(target_row["numbers"])
+        # Training: draws strictly before target_pos, capped at window
+        train_start  = max(0, target_pos - window)
+        train_df     = all_rows.iloc[train_start:target_pos]
+
+        if len(train_df) < min_training:
+            continue
+
+        for name in strat_names:
+            if on_progress is not None:
+                on_progress(t_idx + 1, n_targets, name)
+            try:
+                strat  = get_strategy(name)
+                res    = strat.suggest(train_df, rules, count=1, temperature=0.0)
+                ticket = sorted(res.tickets[0]) if res.tickets else []
+                hits   = len(set(ticket) & actual_nums)
+                results[name].append(hits)
+            except Exception:
+                pass
+
+    if not results:
+        raise NoResultsError(strat_names, n_targets, skipped)
+
+    # ── Build ranked table ────────────────────────────────────────────────────
+    rows: list[CalibrationRow] = []
+    for name, hit_list in results.items():
+        if not hit_list:
+            continue
+        mean_h  = float(np.mean(hit_list))
+        std_h   = float(np.std(hit_list))
+        hr      = mean_h / pick_count
+        lift    = hr / (baseline / pick_count) if baseline > 0 else 1.0
+        lift_pct = (lift - 1.0) * 100.0
+        best    = max(hit_list)
+        n       = len(hit_list)
+
+        # Simulated financials
+        ticket_cost = rules.ticket_price if rules.ticket_price > 0 else 1.0
+        total_payout = sum(calculate_simulated_prize(lottery, h, rules) for h in hit_list)
+        total_cost = len(hit_list) * ticket_cost
+        profit = total_payout - total_cost
+        roi = (total_payout / total_cost * 100.0) if total_cost > 0 else 0.0
+
+        # Precision metric (hypergeometric/exponential weighting of hits)
+        min_win_tier = min(rules.prize_tiers) if rules.prize_tiers else 3
+        precision = float(np.mean([2**(h - min_win_tier + 1) if h >= min_win_tier else 0.0 for h in hit_list]))
+
+        rows.append(CalibrationRow(
+            name=name,
+            mean_hits=mean_h,
+            std=std_h,
+            hit_rate=hr,
+            lift=lift,
+            lift_pct=lift_pct,
+            best=best,
+            profit=profit,
+            roi=roi,
+            precision=precision,
+            n=n,
+        ))
+
+    # Sort by chosen metric
+    sort_key = (
+        "profit" if metric == "profit"
+        else "roi" if metric == "roi"
+        else "precision" if metric == "precision"
+        else "mean_hits" if metric == "hits"
+        else "lift"
+    )
+    rows.sort(key=lambda r: getattr(r, sort_key), reverse=True)
+
+    return CalibrationResult(
+        game_name=rules.name,
+        strategies=strat_names,
+        n_targets=n_targets,
+        baseline=baseline,
+        pick_count=pick_count,
+        pool_size=pool_size,
+        currency=rules.currency,
+        skipped=skipped,
+        rows=rows,
+    )
diff --git a/engine/services/games.py b/engine/services/games.py
new file mode 100644
index 0000000..319ff19
--- /dev/null
+++ b/engine/services/games.py
@@ -0,0 +1,80 @@
+"""
+Game Lookup Service 🎲
+======================
+Finds the adapter for a game id or alias.
+
+Framework-agnostic: no Typer, Rich or FastAPI. A caller that needs terminal or
+HTTP behavior catches `UnknownGameError` and maps it. The CLI prints the
+"not available" message and exits with code 1 (`engine.cli.utils.get_adapter`).
+The API answers HTTP 404 (`engine.api.main`).
+"""
+
+from __future__ import annotations
+
+import importlib
+from typing import Any
+
+from engine.adapters.registry import registry
+
+# Adapter short-name (registry.yaml's `adapter:` field) -> fully-qualified class path.
+# Module-level (rather than local to get_game_adapter()) so it can be cross-checked against
+# data/registry.yaml directly — see tests/test_adapters_registry_consistency.py, added
+# after dupla_sena/dia_de_sorte/lotomania sat here fully wired but missing from the
+# registry, making them unreachable from the CLI despite being fully implemented.
+ADAPTER_MAP = {
+    "mega_sena": "engine.adapters.br.mega_sena.MegaSenaAdapter",
+    "lotofacil": "engine.adapters.br.lotofacil.LotofacilAdapter",
+    "quina": "engine.adapters.br.quina.QuinaAdapter",
+    "dupla_sena": "engine.adapters.br.dupla_sena.DuplaSenaAdapter",
+    "dia_de_sorte": "engine.adapters.br.dia_de_sorte.DiaDeSorteAdapter",
+    "mais_milionaria": "engine.adapters.br.mais_milionaria.MaisMilionariaAdapter",
+    "lotomania": "engine.adapters.br.lotomania.LotomaniaAdapter",
+    "powerball": "engine.adapters.us.powerball.PowerballAdapter",
+    "mega_millions": "engine.adapters.us.mega_millions.MegaMillionsAdapter",
+    "euro_millions": "engine.adapters.eu.euro_millions.EuroMillionsAdapter",
+}
+
+_MESSAGE_ID_LIMIT = 15
+
+
+class UnknownGameError(LookupError):
+    """Raised when a game id is not in the registry or has no data.
+
+    `game_id` holds the id as the caller gave it. `available` holds the ids of
+    every game that has data.
+    """
+
+    def __init__(self, game_id: str, available: list[str]) -> None:
+        self.game_id = game_id
+        self.available = list(available)
+        shown = ", ".join(self.available[:_MESSAGE_ID_LIMIT])
+        more = len(self.available) - _MESSAGE_ID_LIMIT
+        suffix = f" (+{more} more)" if more > 0 else ""
+        super().__init__(f"Unknown or unavailable game: {game_id}. Available: {shown}{suffix}")
+
+
+def get_game_adapter(game_id: Any) -> Any:
+    """Return the adapter for a game id or alias.
+
+    Raise `UnknownGameError` when the game is not in the registry or has no data.
+    """
+    game_id = str(game_id)
+
+    game = registry.get_game(game_id)
+    if not game or not game.data_available:
+        available = [g.id for g in registry.list_games(only_available=True)]
+        raise UnknownGameError(game_id, available)
+
+    # Resolve adapter class path if explicit adapter specified
+    if game.adapter:
+        path = ADAPTER_MAP.get(game.adapter, game.adapter)
+        if path and "." in path:
+            module_path, class_name = path.rsplit(".", 1)
+            module = importlib.import_module(module_path)
+            cls = getattr(module, class_name)
+            return cls()
+
+    # Fallback to generic adapter using registry rules and draw_file/storage
+    from engine.adapters import GenericLotteryAdapter
+
+    return GenericLotteryAdapter(game)
diff --git a/relatorio_quina_7051.md b/relatorio_quina_7051.md
new file mode 100644
index 0000000..7dcc3c3
--- /dev/null
+++ b/relatorio_quina_7051.md
@@ -0,0 +1,92 @@
+# 🏆 Relatório de Otimização e Previsão: Quina de São João (Concurso 7173)
+
+Este relatório apresenta o processo de busca, sintonia fina de hiperparâmetros, testes retrospectivos (backtests) e a geração de bilhetes otimizados de alta probabilidade para o concurso especial da **Quina de São João** (próximo concurso: **7173**).
+
+---
+
+## 📊 1. Frequência Histórica de Dezenas (Quina)
+
+### Números Mais Sorteados (Top 15)
+| Dezena | Sorteios | Frequência Relativa |
+|:---:|:---:|:---:|
+| **04** | 511 | 7.12% |
+| **26** | 499 | 6.96% |
+| **52** | 492 | 6.86% |
+| **44** | 489 | 6.82% |
+| **49** | 487 | 6.79% |
+| **16** | 483 | 6.73% |
+| **29** | 482 | 6.72% |
+| **31** | 480 | 6.69% |
+| **53** | 479 | 6.68% |
+| **05** | 478 | 6.66% |
+| **56** | 477 | 6.65% |
+| **42** | 476 | 6.64% |
+| **39** | 475 | 6.62% |
+| **15** | 473 | 6.60% |
+| **09** | 473 | 6.60% |
+
+### Pares de Dezenas Mais Comuns (Top 5)
+| Par de Dezenas | Ocorrências Históricas |
+|:---:|:---:|
+| 09 - 24 | 39 |
+| 04 - 15 | 38 |
+| 42 - 62 | 38 |
+| 09 - 63 | 38 |
+| 28 - 30 | 37 |
+
+---
+
+## 🧪 2. Leaderboard de Backtesting & Sintonia Fina (Últimos 40 Sorteios)
+
+Avaliamos as estratégias em modo de simulação cega (out-of-sample) para medir sua precisão e retorno financeiro simulado.
+
+| Rank | Estratégia | Parâmetros | Filtros Ativos | Média Hits | Precisão Ponderada | Lucro Simulado | ROI % |
+|:---:|---|---|---|:---:|:---:|:---:|:---:|
+| 1 | **weighted** | `w_frequency=1.0, w_gap=0.5, w_position=0.2` | `structural_odd_count, structural_even_count` | 0.400 | 0.100 | R$ -113.00 | 5.8% |
+| 2 | **weighted** | `w_frequency=0.5, w_gap=1.0, w_position=0.5` | `Nenhum` | 0.425 | 0.100 | R$ -113.00 | 5.8% |
+| 3 | **weighted** | `w_frequency=0.5, w_gap=1.0, w_position=0.5` | `structural_odd_count` | 0.425 | 0.100 | R$ -113.00 | 5.8% |
+| 4 | **weighted** | `w_frequency=0.5, w_gap=1.0, w_position=0.5` | `structural_even_count` | 0.425 | 0.100 | R$ -113.00 | 5.8% |
+| 5 | **weighted** | `w_frequency=0.5, w_gap=1.0, w_position=0.5` | `structural_odd_count, structural_even_count` | 0.425 | 0.100 | R$ -113.00 | 5.8% |
+| 6 | **weighted** | `w_frequency=1.0, w_gap=0.5, w_position=0.2` | `Nenhum` | 0.350 | 0.050 | R$ -116.50 | 2.9% |
+
+---
+
+## 🎟️ 3. Palpites Otimizados Sugeridos (Concurso 7173)
+
+Geramos os bilhetes de maior afinidade matemática combinando as melhores configurações identificadas no leaderboard de backtest.
+
+### Bilhete 01 ➔ ` 04 05 26 73 78 `
+- **Origem**: Configuração Rank #1 (weighted)
+- **Filtros Aplicados**: `['structural_odd_count', 'structural_even_count']`
+
+### Bilhete 02 ➔ ` 02 21 56 77 80 `
+- **Origem**: Configuração Rank #1 (weighted)
+- **Filtros Aplicados**: `['structural_odd_count', 'structural_even_count']`
+
+### Bilhete 03 ➔ ` 02 04 05 79 80 `
+- **Origem**: Configuração Rank #2 (weighted)
+- **Filtros Aplicados**: `[]`
+
+### Bilhete 04 ➔ ` 02 04 05 78 80 `
+- **Origem**: Configuração Rank #2 (weighted)
+- **Filtros Aplicados**: `[]`
+
+### Bilhete 05 ➔ ` 02 04 05 79 80 `
+- **Origem**: Configuração Rank #3 (weighted)
+- **Filtros Aplicados**: `['structural_odd_count']`
+
+### Bilhete 06 ➔ ` 01 02 08 77 79 `
+- **Origem**: Configuração Rank #3 (weighted)
+- **Filtros Aplicados**: `['structural_odd_count']`
+
+
+---
+
+## 🧠 4. Diretrizes Estratégicas de Validação
+
+1. **Paridade Balenceada**:
+   - Evite bilhetes extremos (5 pares ou 5 ímpares). Bilhetes balanceados (3 pares / 2 ímpares ou 2 pares / 3 ímpares) cobrem cerca de 65% dos sorteios reais da Quina.
+2. **Distribuição do Volante (Quadrantes)**:
+   - Divida a cartela da Quina em 4 quadrantes de 20 dezenas (Q1: 1-20, Q2: 21-40, Q3: 41-60, Q4: 61-80). O bilhete ótimo possui dezenas espalhadas em pelo menos 3 quadrantes.
+3. **Sequências Consecutivas**:
+   - Sorteios da Quina raramente contêm dezenas coladas. A probabilidade de ocorrer números em sequência direta é de apenas ~10%. Recomendamos manter distância mínima de 1 entre as dezenas.
diff --git a/tests/calibration_frozen.py b/tests/calibration_frozen.py
new file mode 100644
index 0000000..8097fca
--- /dev/null
+++ b/tests/calibration_frozen.py
@@ -0,0 +1,179 @@
+"""Frozen history and a CLI harness for the calibration equivalence tests.
+
+The histories are synthetic (see `fixtures/calibration/generate_history.py`).
+The harness runs the real `calibrate` command against a frozen frame. It
+works before and after the move of the calibration code to `engine/services`.
+It patches only names that exist in both versions:
+
+* the adapter class `fetch`, so no network request happens;
+* `calibrate.console` and the global Rich console, for width 200 and no color;
+* the active locale, set to `en`;
+* `calibrate._save_cache`, to capture the full-precision rows;
+* `calibrate._CAL_CACHE` and `calibrate._DATA_DIR`, set to a temp folder.
+"""
+
+from __future__ import annotations
+
+import json
+import re
+import socket
+from contextlib import ExitStack, contextmanager
+from pathlib import Path
+from typing import Iterator
+from unittest.mock import patch
+
+import pandas as pd
+
+FIXTURE_DIR = Path(__file__).parent / "fixtures" / "calibration"
+GOLDEN_PATH = FIXTURE_DIR / "golden_pre_change.json"
+
+# game id -> history file slug
+GAMES = {
+    "br/mega-sena": "mega_sena",
+    "br/lotofacil": "lotofacil",
+    "us/powerball": "powerball",
+}
+
+# Strategies that give equal results on equal history (checked by the recorder).
+EXACT_STRATEGIES = "weighted,markov,bayesian,spectral"
+# `markov`, `spectral` and `monte_carlo` need at least 50 draws and `cycle` needs 100,
+# so they leave no row at window 30. Window 50 gives all of them a row.
+CLI_BASE = ["--draws", "5", "--limit", "30"]
+CLI_W50 = ["--draws", "5", "--limit", "50"]
+
+
+def load_history(game: str) -> pd.DataFrame:
+    """Return the frozen history of `game` with the column set and dtypes of a real fetch."""
+    raw = json.loads((FIXTURE_DIR / f"history_{GAMES[game]}.json").read_text(encoding="utf-8"))
+    draws = raw["draws"]
+    frame = pd.DataFrame(
+        {
+            "draw_id": pd.Series([d["draw_id"] for d in draws], dtype="int64"),
+            "draw_date": [d["draw_date"] for d in draws],
+            "numbers": [list(d["numbers"]) for d in draws],
+            "bonus": [list(d["bonus"]) for d in draws],
+        }
+    )
+    if game == "br/mega-sena":
+        frame["raw_json"] = [{"synthetic": True, "concurso": d["draw_id"]} for d in draws]
+    frame["date"] = pd.to_datetime(frame["draw_date"], utc=True).astype("datetime64[us, UTC]")
+    return frame
+
+
+def adapter_for(game: str):
+    """Return the real adapter object for `game` (no network request)."""
+    from engine.cli.utils import get_adapter
+
+    return get_adapter(game)
+
+
+@contextmanager
+def block_network() -> Iterator[None]:
+    def refuse(*_args, **_kwargs):
+        raise RuntimeError("network request blocked by the calibration test harness")
+
+    with patch.object(socket.socket, "connect", refuse):
+        yield
+
+
+def data_stat_snapshot(root: Path | None = None) -> dict[str, tuple[int, int]]:
+    """Map every file under `data/` to (size, mtime_ns), without reading content."""
+    data_dir = root or Path(__file__).parent.parent / "data"
+    snapshot: dict[str, tuple[int, int]] = {}
+    for path in data_dir.rglob("*"):
+        if path.is_file():
+            stat = path.stat()
+            snapshot[path.relative_to(data_dir).as_posix()] = (stat.st_size, stat.st_mtime_ns)
+    return snapshot
+
+
+@contextmanager
+def frozen_cli_env(game: str, cache_dir: Path, captured_rows: list) -> Iterator[None]:
+    """Patch the CLI so `calibrate` reads the frozen history of `game` and nothing else."""
+    import rich
+    from rich.console import Console
+
+    from engine.cli.commands import calibrate as calibrate_mod
+    from engine.i18n import get_locale, set_locale
+
+    known = game in GAMES
+    adapter_cls = type(adapter_for(game)) if known else None
+    frame = load_history(game) if known else None
+
+    def fake_fetch(self, limit=None):
+        return frame.copy()
+
+    def capture_rows(lottery, rows):
+        captured_rows.append((lottery, [dict(r) for r in rows]))
+
+    global_console = rich.get_console()
+    saved_global = dict(global_console.__dict__)
+    saved_locale = get_locale()
+    saved_local = calibrate_mod.console
+    try:
+        rich.reconfigure(width=200, no_color=True, force_terminal=False, color_system=None)
+        calibrate_mod.console = Console(width=200, no_color=True, force_terminal=False, color_system=None)
+        set_locale("en")
+        with ExitStack() as stack:
+            stack.enter_context(block_network())
+            if adapter_cls is not None:
+                stack.enter_context(patch.object(adapter_cls, "fetch", fake_fetch))
+            stack.enter_context(patch.object(calibrate_mod, "_save_cache", capture_rows))
+            stack.enter_context(patch.object(calibrate_mod, "_CAL_CACHE", cache_dir / "calibration_cache.json"))
+            stack.enter_context(patch.object(calibrate_mod, "_DATA_DIR", cache_dir))
+            yield
+    finally:
+        calibrate_mod.console = saved_local
+        global_console.__dict__.clear()
+        global_console.__dict__.update(saved_global)
+        set_locale(saved_locale)
+
+
+def run_calibrate_cli(game: str, args: list[str], cache_dir: Path) -> tuple[int, str, list]:
+    """Run the real `calibrate` command; return (exit code, output, captured rows)."""
+    import typer
+    from typer.testing import CliRunner
+
+    from engine.cli.commands import calibrate as calibrate_mod
+
+    app = typer.Typer()
+    app.command()(calibrate_mod.calibrate)
+    captured: list = []
+    with frozen_cli_env(game, cache_dir, captured):
+        result = CliRunner().invoke(app, [game, *args])
+    return result.exit_code, result.output, captured
+
+
+def normalize_report(text: str, export_path: Path | None = None) -> str:
+    """Replace the run date and the export path, so a recording stays stable."""
+    text = re.sub(r"\d{4}-\d{2}-\d{2}", "<DATE>", text)
+    if export_path is not None:
+        text = text.replace(str(export_path), "<EXPORT_PATH>")
+    return text
+
+
+def normalize_unknown_game(text: str) -> str:
+    """Hide the registry id list and its count, which change when a game is added."""
+    return re.sub(r"Available:.*?\(\+\d+ more\)", "Available: <LIST>", text, flags=re.S)
+
+
+def load_golden() -> dict:
+    return json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
+
+
+__all__ = [
+    "CLI_BASE",
+    "CLI_W50",
+    "EXACT_STRATEGIES",
+    "GAMES",
+    "GOLDEN_PATH",
+    "adapter_for",
+    "block_network",
+    "data_stat_snapshot",
+    "frozen_cli_env",
+    "load_golden",
+    "load_history",
+    "normalize_report",
+    "normalize_unknown_game",
+    "run_calibrate_cli",
+]
diff --git a/tests/fixtures/calibration/generate_history.py b/tests/fixtures/calibration/generate_history.py
new file mode 100644
index 0000000..07a37fb
--- /dev/null
+++ b/tests/fixtures/calibration/generate_history.py
@@ -0,0 +1,62 @@
+"""Generate the synthetic draw histories for the calibration equivalence tests.
+
+The draws are synthetic. A fixed seed produces them. They are not real lottery
+results, and they carry no third-party data. Run this script once to rewrite
+the three `history_*.json` files. Do not run it again after the goldens are
+recorded, because the goldens depend on these exact draws.
+
+    python3 tests/fixtures/calibration/generate_history.py
+"""
+
+from __future__ import annotations
+
+import json
+import random
+from datetime import date, timedelta
+from pathlib import Path
+
+HERE = Path(__file__).parent
+N_DRAWS = 60
+
+# game id -> (file slug, seed, first draw id, first date, days between draws,
+#             pool low, pool high, pick count, bonus pool high, bonus count)
+GAMES = {
+    "br/mega-sena": ("mega_sena", 20260101, 3000, date(2026, 1, 3), 3, 1, 60, 6, 0, 0),
+    "br/lotofacil": ("lotofacil", 20260102, 3600, date(2026, 1, 1), 1, 1, 25, 15, 0, 0),
+    "us/powerball": ("powerball", 20260103, 1000, date(2026, 1, 3), 3, 1, 69, 5, 26, 1),
+}
+
+
+def build(game: str) -> dict:
+    slug, seed, first_id, first_date, step, lo, hi, pick, bonus_hi, bonus_n = GAMES[game]
+    rng = random.Random(seed)
+    draws = []
+    for i in range(N_DRAWS):
+        numbers = sorted(rng.sample(range(lo, hi + 1), pick))
+        bonus = sorted(rng.sample(range(1, bonus_hi + 1), bonus_n)) if bonus_n else []
+        draws.append(
+            {
+                "draw_id": first_id + i,
+                "draw_date": (first_date + timedelta(days=step * i)).isoformat(),
+                "numbers": numbers,
+                "bonus": bonus,
+            }
+        )
+    return {
+        "synthetic": True,
+        "note": "Synthetic draws from a fixed seed. Not real lottery results.",
+        "game": game,
+        "seed": seed,
+        "draws": draws,
+    }
+
+
+def main() -> None:
+    for game, spec in GAMES.items():
+        path = HERE / f"history_{spec[0]}.json"
+        path.write_text(json.dumps(build(game), indent=1) + "\n", encoding="utf-8")
+        print(f"wrote {path.name}")
+
+
+if __name__ == "__main__":
+    main()
diff --git a/tests/test_api_calibrate.py b/tests/test_api_calibrate.py
new file mode 100644
index 0000000..050c881
--- /dev/null
+++ b/tests/test_api_calibrate.py
@@ -0,0 +1,74 @@
+"""POST /games/{name}/calibrate runs the calibration service in a background task (R2, R3)."""
+
+from __future__ import annotations
+
+import ast
+import logging
+from pathlib import Path
+from unittest.mock import MagicMock
+
+import pytest
+from fastapi.testclient import TestClient
+
+import engine.api.main as api_main
+from engine.api.main import app
+from engine.services.calibration import CalibrationResult, CalibrationRow, NoValidStrategiesError
+
+client = TestClient(app)
+GAME = "br/lotofacil"
+
+
+def _result() -> CalibrationResult:
+    row = CalibrationRow(
+        name="weighted", mean_hits=9.2, std=0.4, hit_rate=0.61, lift=1.02, lift_pct=2.2,
+        best=10, profit=-17.5, roi=0.0, precision=0.0, n=5,
+    )
+    return CalibrationResult(
+        game_name="Lotofácil", strategies=["weighted"], n_targets=5, baseline=9.0,
+        pick_count=15, pool_size=25, currency="BRL", rows=[row],
+    )
+
+
+@pytest.fixture
+def service(monkeypatch):
+    mock = MagicMock(return_value=_result())
+    monkeypatch.setattr(api_main, "run_calibration", mock)
+    return mock
+
+
+def test_endpoint_starts_the_service_once_and_answers_at_once(service):
+    response = client.post(f"/games/{GAME}/calibrate", json={})
+    assert response.status_code == 200
+    assert response.json() == {"message": f"Calibration started for {GAME}"}
+    service.assert_called_once_with(GAME, draws=15, strategies="default", window=50, min_training=30)
+
+
+def test_endpoint_passes_the_request_fields_to_the_service(service):
+    body = {"draws": 7, "strategies": "weighted,markov", "limit": 40, "min_training": 20}
+    assert client.post(f"/games/{GAME}/calibrate", json=body).status_code == 200
+    service.assert_called_once_with(GAME, draws=7, strategies="weighted,markov", window=40, min_training=20)
+
+
+def test_endpoint_still_answers_200_for_any_game_name(service):
+    """Behavior kept: the endpoint does not check the game before it starts the job."""
+    response = client.post("/games/xx/nope/calibrate", json={})
+    assert response.status_code == 200
+    assert response.json() == {"message": "Calibration started for xx/nope"}
+
+
+def test_a_failed_job_is_logged_and_does_not_break_the_response(monkeypatch, caplog):
+    monkeypatch.setattr(api_main, "run_calibration", MagicMock(side_effect=NoValidStrategiesError(["nonsense"])))
+    with caplog.at_level(logging.WARNING, logger="engine.api.main"):
+        response = client.post(f"/games/{GAME}/calibrate", json={"strategies": "nonsense"})
+    assert response.status_code == 200
+    assert "No valid strategies." in caplog.text
+
+
+def test_the_api_imports_neither_the_game_lookup_nor_the_calibrate_command_from_the_cli():
+    source = Path(api_main.__file__).read_text(encoding="utf-8")
+    for node in ast.walk(ast.parse(source)):
+        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("engine.cli"):
+            assert node.module != "engine.cli.commands.calibrate"
+            assert not (node.module == "engine.cli.utils" and any(a.name == "get_adapter" for a in node.names))
+        if isinstance(node, ast.Import):
+            assert all(not a.name.startswith("engine.cli.commands.calibrate") for a in node.names)
diff --git a/tests/test_calibration_equivalence.py b/tests/test_calibration_equivalence.py
new file mode 100644
index 0000000..d1090f9
--- /dev/null
+++ b/tests/test_calibration_equivalence.py
@@ -0,0 +1,111 @@
+"""Equivalence of the calibration service with the run recorded before the move (R4, R6, R7).
+
+The goldens in `fixtures/calibration/golden_pre_change.json` come from commit
+`d55d5b4`, before any calibration code moved to `engine/services`. The history
+is synthetic. These tests read frozen history, block the network, and leave
+every file under `data/` unchanged.
+"""
+
+from __future__ import annotations
+
+from dataclasses import asdict
+
+import pytest
+
+import calibration_frozen as cf
+from engine.services.calibration import run_calibration
+
+GOLDEN = cf.load_golden()
+WINDOWS = {"w30": 30, "w50": 50}
+
+
+@pytest.fixture(autouse=True)
+def offline_and_data_untouched():
+    before = cf.data_stat_snapshot()
+    with cf.block_network():
+        yield
+    assert cf.data_stat_snapshot() == before, "a calibration test changed a file under data/"
+
+
+def assert_rows_equal(actual: list[dict], expected: list[dict]) -> None:
+    """Compare rows figure by figure: exact for names and counts, tight tolerance for floats."""
+    assert [r["name"] for r in actual] == [r["name"] for r in expected]
+    for got, want in zip(actual, expected):
+        assert got.keys() == want.keys()
+        for key, value in want.items():
+            if isinstance(value, float):
+                assert got[key] == pytest.approx(value, rel=1e-12, abs=1e-12), (want["name"], key)
+            else:
+                assert got[key] == value, (want["name"], key)
+
+
+@pytest.mark.parametrize("game", sorted(cf.GAMES))
+@pytest.mark.parametrize("tag", sorted(WINDOWS))
+def test_service_rows_equal_the_recorded_rows(game, tag):
+    result = run_calibration(
+        game,
+        draws=5,
+        strategies=cf.EXACT_STRATEGIES,
+        window=WINDOWS[tag],
+        history=cf.load_history(game),
+    )
+    assert_rows_equal([asdict(r) for r in result.rows], GOLDEN["rows"][tag][game])
+
+
+@pytest.mark.parametrize("game", sorted(cf.GAMES))
+@pytest.mark.parametrize("tag", sorted(WINDOWS))
+def test_cli_rows_equal_the_recorded_rows(game, tag, tmp_path):
+    args = ["--strategies", cf.EXACT_STRATEGIES, *GOLDEN["cli_args"][tag]]
+    code, _out, captured = cf.run_calibrate_cli(game, args, tmp_path)
+    assert code == 0
+    assert len(captured) == 1 and captured[0][0] == game
+    assert_rows_equal(captured[0][1], GOLDEN["rows"][tag][game])
+
+
+def test_window_30_leaves_no_row_for_strategies_that_need_50_draws():
+    """`markov`, `spectral` and `monte_carlo` raise below 50 draws, so no row appears."""
+    for game in cf.GAMES:
+        names = [r["name"] for r in GOLDEN["rows"]["w30"][game]]
+        assert "markov" not in names and "spectral" not in names
+
+
+@pytest.mark.parametrize("game", sorted(cf.GAMES))
+def test_monte_carlo_row_has_the_expected_structure(game):
+    """`monte_carlo` is not seeded, so only the structure is checked."""
+    result = run_calibration(game, draws=5, strategies="monte_carlo", window=50, history=cf.load_history(game))
+    assert [r.name for r in result.rows] == ["monte_carlo"]
+    row = result.rows[0]
+    assert 0 < row.n <= 5
+    assert 0 <= row.best <= result.pick_count
+    assert 0 <= row.mean_hits <= result.pick_count
+    assert GOLDEN["monte_carlo_w50"][game][0]["n"] == 5
+
+
+def _cli_case(name: str) -> tuple[str, list[str]]:
+    case = GOLDEN["cli"][name]
+    args = list(case["args"])
+    if name == "unknown_game":
+        return args[0], args[1:]
+    return "br/lotofacil", args
+
+
+@pytest.mark.parametrize(
+    "name", ["happy", "happy_w50", "skipped_ok", "no_valid", "too_few_draws", "no_results", "unknown_game"]
+)
+def test_cli_text_equals_the_recording(name, tmp_path):
+    game, args = _cli_case(name)
+    code, out, _captured = cf.run_calibrate_cli(game, args, tmp_path)
+    if name == "unknown_game":
+        out = cf.normalize_unknown_game(out)
+    assert code == GOLDEN["cli"][name]["exit_code"]
+    assert out == GOLDEN["cli"][name]["output"]
+
+
+def test_cli_export_equals_the_recording_except_the_date(tmp_path):
+    case = GOLDEN["cli"]["export"]
+    export = tmp_path / "report.md"
+    args = [str(export) if a == "<EXPORT_PATH>" else a for a in case["args"]]
+    code, out, _captured = cf.run_calibrate_cli("br/lotofacil", args, tmp_path)
+    assert code == case["exit_code"]
+    assert cf.normalize_report(out, export) == case["output"]
+    assert cf.normalize_report(export.read_text(encoding="utf-8")) == case["report"]
diff --git a/tests/test_services_calibration.py b/tests/test_services_calibration.py
new file mode 100644
index 0000000..7080d33
--- /dev/null
+++ b/tests/test_services_calibration.py
@@ -0,0 +1,270 @@
+"""Calibration service: groups, errors, blind testing, ranking, silence and progress (R1, R6, R8, R10, R11).
+
+Most tests use stub strategies, so each figure follows from the frozen history
+and a fixed ticket. The history is synthetic (see `fixtures/calibration`).
+"""
+
+from __future__ import annotations
+
+from dataclasses import asdict, fields
+from pathlib import Path
+
+import pytest
+
+import calibration_frozen as cf
+from engine.services import calibration as svc
+from engine.services.calibration import (
+    CalibrationResult,
+    CalibrationRow,
+    NoResultsError,
+    NoValidStrategiesError,
+    NotEnoughHistoryError,
+    expand_strategies,
+    run_calibration,
+)
+from engine.services.games import UnknownGameError
+from engine.strategies import STRATEGY_PRESETS, list_strategies
+
+GAME = "br/lotofacil"  # 15 of 25; the frozen history has 60 draws with ids 3600..3659
+FIRST_ID = 3600
+
+
+class _Result:
+    def __init__(self, tickets):
+        self.tickets = tickets
+
+
+class FixedTicket:
+    """A stub strategy that always picks the same numbers."""
+
+    numbers: list[int] = []
+
+    def suggest(self, train_df, rules, count=1, temperature=0.0):
+        return _Result([list(self.numbers)])
+
+
+class LowHalf(FixedTicket):
+    numbers = list(range(1, 16))
+
+
+class HighHalf(FixedTicket):
+    numbers = list(range(11, 26))
+
+
+class MiddleBand(FixedTicket):
+    numbers = list(range(5, 20))
+
+
+class Boom:
+    def suggest(self, train_df, rules, count=1, temperature=0.0):
+        raise RuntimeError("stub failure")
+
+
+class Recorder(FixedTicket):
+    numbers = list(range(1, 16))
+    seen: list[tuple[int, int]] = []
+
+    def suggest(self, train_df, rules, count=1, temperature=0.0):
+        Recorder.seen.append((int(train_df["draw_id"].max()), len(train_df)))
+        return super().suggest(train_df, rules, count, temperature)
+
+
+STUBS = {"low": LowHalf, "high": HighHalf, "mid": MiddleBand, "boom": Boom, "recorder": Recorder}
+
+
+@pytest.fixture
+def stubs(monkeypatch):
+    """Replace strategy lookup in the service with the stub table; any other name is unknown."""
+
+    def fake_get_strategy(name, **kwargs):
+        if name not in STUBS:
+            raise KeyError(name)
+        return STUBS[name]()
+
+    monkeypatch.setattr(svc, "get_strategy", fake_get_strategy)
+    Recorder.seen = []
+
+
+@pytest.fixture(scope="module")
+def history():
+    return cf.load_history(GAME)
+
+
+@pytest.fixture(autouse=True)
+def offline():
+    with cf.block_network():
+        yield
+
+
+# --- groups and expansion (R8) ---
+
+
+def test_default_expands_through_the_default_preset():
+    assert expand_strategies("default") == list(dict.fromkeys(STRATEGY_PRESETS["default"]))
+
+
+def test_a_preset_name_expands_to_its_members():
+    assert expand_strategies("fast") == list(dict.fromkeys(STRATEGY_PRESETS["fast"]))
+
+
+def test_all_expands_to_every_registered_strategy():
+    assert expand_strategies("all") == list(dict.fromkeys(s["name"] for s in list_strategies()))
+
+
+def test_each_strategy_appears_once_in_first_seen_order():
+    assert expand_strategies("weighted, weighted ,markov,,weighted") == ["weighted", "markov"]
+    assert expand_strategies("markov,fast")[0] == "markov"
+    assert expand_strategies("markov,fast").count("markov") == 1
+
+
+def test_the_command_module_holds_no_six_strategy_branch():
+    source = (Path(svc.__file__).parent.parent / "cli" / "commands" / "calibrate.py").read_text(encoding="utf-8")
+    assert "monte_carlo" not in source and "STRATEGY_PRESETS" not in source
+
+
+# --- errors (R8) ---
+
+
+def test_an_unavailable_strategy_is_skipped_and_the_others_run(stubs, history):
+    result = run_calibration(GAME, draws=3, strategies="low,nonsense", window=30, history=history)
+    assert [r.name for r in result.rows] == ["low"]
+    assert result.skipped == ["nonsense"]
+    assert result.strategies == ["low"]
+
+
+def test_no_available_strategy_raises_a_typed_error(stubs, history):
+    with pytest.raises(NoValidStrategiesError) as caught:
+        run_calibration(GAME, draws=3, strategies="nonsense,other", window=30, history=history)
+    assert caught.value.skipped == ["nonsense", "other"]
+    assert str(caught.value) == "No valid strategies."
+
+
+def test_too_little_history_raises_a_typed_error_with_the_counts(stubs, history):
+    with pytest.raises(NotEnoughHistoryError) as caught:
+        run_calibration(GAME, draws=5, strategies="low,nonsense", window=30, min_training=100, history=history)
+    error = caught.value
+    assert (error.needed, error.available) == (105, 60)
+    assert error.skipped == ["nonsense"]
+    assert str(error) == "Not enough draws. Need ≥105, have 60."
+
+
+def test_no_result_raises_a_typed_error(stubs, history):
+    """A window below the minimum training leaves every target draw untested."""
+    with pytest.raises(NoResultsError) as caught:
+        run_calibration(GAME, draws=5, strategies="low", window=20, min_training=30, history=history)
+    assert caught.value.strategies == ["low"] and caught.value.n_targets == 5
+    assert str(caught.value) == "No results produced."
+
+
+def test_an_unknown_game_raises_before_any_strategy_check(stubs, history):
+    with pytest.raises(UnknownGameError):
+        run_calibration("xx/nope", draws=3, strategies="nonsense", history=history)
+
+
+# --- blind testing and failures (R6) ---
+
+
+def test_a_strategy_sees_only_earlier_draws_capped_at_the_window(stubs, history):
+    run_calibration(GAME, draws=5, strategies="recorder", window=30, history=history)
+    expected = [(FIRST_ID + pos - 1, 30) for pos in range(55, 60)]
+    assert Recorder.seen == expected
+
+
+def test_a_failing_strategy_leaves_no_row_and_other_rows_stay_equal(stubs, history):
+    alone = run_calibration(GAME, draws=5, strategies="low", window=30, history=history)
+    mixed = run_calibration(GAME, draws=5, strategies="boom,low", window=30, history=history)
+    assert [r.name for r in mixed.rows] == ["low"]
+    assert mixed.rows == alone.rows
+    assert mixed.strategies == ["boom", "low"]
+
+
+@pytest.mark.parametrize(
+    "metric,key",
+    [
+        ("lift", "lift"),
+        ("hits", "mean_hits"),
+        ("profit", "profit"),
+        ("roi", "roi"),
+        ("precision", "precision"),
+        ("nonsense", "lift"),
+    ],
+)
+def test_rows_are_ordered_by_the_chosen_metric_highest_first(stubs, history, metric, key):
+    result = run_calibration(GAME, draws=5, strategies="low,high,mid", window=30, metric=metric, history=history)
+    values = [getattr(r, key) for r in result.rows]
+    assert len(values) == 3
+    assert values == sorted(values, reverse=True)
+
+
+def test_an_unknown_metric_ranks_like_lift(stubs, history):
+    by_lift = run_calibration(GAME, draws=5, strategies="low,high,mid", window=30, metric="lift", history=history)
+    by_other = run_calibration(GAME, draws=5, strategies="low,high,mid", window=30, metric="nonsense", history=history)
+    assert [r.name for r in by_other.rows] == [r.name for r in by_lift.rows]
+
+
+# --- result shape and silence (R10, R11) ---
+
+
+def test_the_result_is_a_dataclass_with_the_game_facts(stubs, history):
+    result = run_calibration(GAME, draws=5, strategies="low,high", window=30, history=history)
+    assert isinstance(result, CalibrationResult)
+    assert result.game_name == "Lotofácil"
+    assert (result.pick_count, result.pool_size, result.currency) == (15, 25, "BRL")
+    assert result.n_targets == 5
+    assert result.baseline == pytest.approx(15 * 15 / 25)
+    assert all(isinstance(r, CalibrationRow) for r in result.rows)
+
+
+def test_each_row_holds_the_eleven_figures(stubs, history):
+    row = run_calibration(GAME, draws=5, strategies="low", window=30, history=history).rows[0]
+    assert {f.name for f in fields(row)} == {
+        "name", "mean_hits", "std", "hit_rate", "lift", "lift_pct", "best", "profit", "roi", "precision", "n",
+    }
+    assert row.n == 5 and set(asdict(row)) == {f.name for f in fields(CalibrationRow)}
+
+
+def test_the_service_writes_nothing_to_the_terminal(stubs, history, capsys):
+    run_calibration(GAME, draws=5, strategies="low,boom,nonsense", window=30, history=history)
+    captured = capsys.readouterr()
+    assert captured.out == "" and captured.err == ""
+
+
+def test_the_service_reads_the_adapter_when_no_history_is_given(stubs, history, monkeypatch):
+    calls = []
+
+    class FakeAdapter:
+        rules = cf.adapter_for(GAME).rules
+
+        def fetch(self, limit=None):
+            calls.append(limit)
+            return history
+
+    monkeypatch.setattr(svc, "get_game_adapter", lambda game_id: FakeAdapter())
+    result = run_calibration(GAME, draws=5, strategies="low", window=30)
+    assert calls == [None] and result.n_targets == 5
+
+
+# --- progress (R11) ---
+
+
+def test_progress_runs_before_each_strategy_on_each_target_draw(stubs, history):
+    calls = []
+    run_calibration(
+        GAME, draws=3, strategies="low,high", window=30, history=history,
+        on_progress=lambda position, total, name: calls.append((position, total, name)),
+    )
+    assert calls == [
+        (1, 3, "low"), (1, 3, "high"),
+        (2, 3, "low"), (2, 3, "high"),
+        (3, 3, "low"), (3, 3, "high"),
+    ]
+
+
+def test_progress_does_not_run_for_a_draw_with_too_little_training(stubs, history):
+    calls = []
+    with pytest.raises(NoResultsError):
+        run_calibration(
+            GAME, draws=5, strategies="low", window=20, min_training=30, history=history,
+            on_progress=lambda *args: calls.append(args),
+        )
+    assert calls == []
diff --git a/tests/test_services_games.py b/tests/test_services_games.py
new file mode 100644
index 0000000..ce593e4
--- /dev/null
+++ b/tests/test_services_games.py
@@ -0,0 +1,96 @@
+"""Game lookup service: typed error, CLI mapping and API mapping (R1, R8, R9)."""
+
+from __future__ import annotations
+
+import pytest
+import typer
+from fastapi.testclient import TestClient
+
+from engine.api.main import app
+from engine.cli.utils import ADAPTER_MAP as CLI_ADAPTER_MAP
+from engine.cli.utils import get_adapter
+from engine.i18n import get_locale, set_locale
+from engine.services.backtest import run_backtest
+from engine.services.games import ADAPTER_MAP, UnknownGameError, get_game_adapter
+
+client = TestClient(app)
+
+
+@pytest.fixture
+def english():
+    saved = get_locale()
+    set_locale("en")
+    yield
+    set_locale(saved)
+
+
+def test_lookup_returns_the_adapter_for_a_game_id():
+    adapter = get_game_adapter("br/lotofacil")
+    assert adapter.rules.pick_count == 15
+
+
+def test_lookup_resolves_an_alias_to_the_same_adapter_class():
+    assert type(get_game_adapter("lotofacil")) is type(get_game_adapter("br/lotofacil"))
+
+
+def test_lookup_error_names_the_id_and_the_available_ids():
+    with pytest.raises(UnknownGameError) as caught:
+        get_game_adapter("xx/nope")
+    error = caught.value
+    assert error.game_id == "xx/nope"
+    assert "br/lotofacil" in error.available
+    assert "xx/nope" in str(error)
+    assert "br/lotofacil" in str(error)
+
+
+def test_lookup_error_converts_a_non_string_id():
+    with pytest.raises(UnknownGameError) as caught:
+        get_game_adapter(1)
+    assert caught.value.game_id == "1"
+
+
+def test_lookup_writes_nothing_to_the_terminal(capsys):
+    with pytest.raises(UnknownGameError):
+        get_game_adapter("xx/nope")
+    get_game_adapter("br/lotofacil")
+    captured = capsys.readouterr()
+    assert captured.out == "" and captured.err == ""
+
+
+def test_cli_still_exports_the_adapter_map():
+    assert CLI_ADAPTER_MAP is ADAPTER_MAP
+
+
+def test_cli_wrapper_prints_the_existing_message_and_exits_with_code_1(capsys, english):
+    with pytest.raises(typer.Exit) as caught:
+        get_adapter("xx/nope")
+    assert caught.value.exit_code == 1
+    out = capsys.readouterr().out
+    assert "Lottery 'xx/nope' is not available in the registry." in out
+    assert "Available: br/mega-sena" in out
+
+
+def test_cli_wrapper_returns_the_adapter_for_a_known_game():
+    assert type(get_adapter("br/lotofacil")) is type(get_game_adapter("br/lotofacil"))
+
+
+def test_backtest_service_raises_the_typed_error_for_an_unknown_game():
+    with pytest.raises(UnknownGameError):
+        run_backtest("xx/nope", prev="1", strategy_names=["weighted"])
+
+
+def test_backtest_endpoint_answers_404_for_an_unknown_game():
+    response = client.post("/games/xx/nope/backtest", json={"strategy": "weighted", "prev": "1"})
+    assert response.status_code == 404
+    assert response.json() == {"detail": "Unknown or unavailable game: xx/nope"}
+
+
+def test_backtest_endpoint_keeps_400_for_an_unknown_strategy_on_a_known_game():
+    response = client.post("/games/br/lotofacil/backtest", json={"strategy": "not-a-real-strategy", "prev": "1"})
+    assert response.status_code == 400
+
+
+def test_other_endpoints_still_answer_404_for_an_unknown_game():
+    response = client.post("/games/xx/nope/check", json={"numbers": [1, 2, 3, 4, 5, 6]})
+    assert response.status_code == 404
+    assert response.json() == {"detail": "Unknown or unavailable game: xx/nope"}
diff --git a/tests/test_services_import_guard.py b/tests/test_services_import_guard.py
new file mode 100644
index 0000000..07950fe
--- /dev/null
+++ b/tests/test_services_import_guard.py
@@ -0,0 +1,82 @@
+"""Import guard for `engine/services` (INV-1).
+
+No module under `engine/services` may import `engine.cli`, Typer, Rich or
+FastAPI. The guard reads import statements with `ast.walk`, so it also finds an
+import inside a function. It does not follow transitive imports.
+"""
+
+from __future__ import annotations
+
+import ast
+from pathlib import Path
+
+import pytest
+
+SERVICES_DIR = Path(__file__).parent.parent / "engine" / "services"
+FORBIDDEN = ("engine.cli", "typer", "rich", "fastapi")
+
+
+def _is_forbidden(module: str) -> bool:
+    return any(module == name or module.startswith(name + ".") for name in FORBIDDEN)
+
+
+def forbidden_imports(source: str, package: str = "engine.services") -> list[str]:
+    """Return the forbidden module names that `source` imports, at any depth."""
+    found: list[str] = []
+    for node in ast.walk(ast.parse(source)):
+        if isinstance(node, ast.Import):
+            found.extend(alias.name for alias in node.names if _is_forbidden(alias.name))
+        elif isinstance(node, ast.ImportFrom):
+            base = node.module or ""
+            if node.level:
+                parts = package.split(".")
+                parts = parts[: len(parts) - (node.level - 1)]
+                base = ".".join(parts + ([node.module] if node.module else []))
+            if _is_forbidden(base):
+                found.append(base)
+            else:
+                # `from engine import cli` imports the module `engine.cli`.
+                found.extend(
+                    f"{base}.{alias.name}" for alias in node.names if _is_forbidden(f"{base}.{alias.name}")
+                )
+    return sorted(set(found))
+
+
+def test_guard_finds_a_top_level_import():
+    assert forbidden_imports("import typer\n") == ["typer"]
+
+
+def test_guard_finds_a_function_level_import():
+    source = "def f():\n    from rich.console import Console\n"
+    assert forbidden_imports(source) == ["rich.console"]
+
+
+def test_guard_finds_a_from_import_of_the_cli_package():
+    assert forbidden_imports("from engine import cli\n") == ["engine.cli"]
+    assert forbidden_imports("from engine.cli.utils import get_adapter\n") == ["engine.cli.utils"]
+
+
+def test_guard_finds_a_relative_import_of_the_cli_package():
+    assert forbidden_imports("from ..cli import utils\n") == ["engine.cli"]
+
+
+def test_guard_finds_fastapi():
+    assert forbidden_imports("from fastapi import HTTPException\n") == ["fastapi"]
+
+
+def test_guard_accepts_allowed_imports():
+    source = "import pandas as pd\nfrom engine.services.games import get_game_adapter\nfrom engine import strategies\n"
+    assert forbidden_imports(source) == []
+
+
+def test_services_folder_holds_modules():
+    assert sorted(path.name for path in SERVICES_DIR.glob("*.py")) != []
+
+
+@pytest.mark.parametrize(
+    "path",
+    sorted(SERVICES_DIR.rglob("*.py")),
+    ids=lambda path: path.relative_to(SERVICES_DIR).as_posix(),
+)
+def test_service_module_imports_no_framework(path: Path):
+    assert forbidden_imports(path.read_text(encoding="utf-8")) == []

===== END FILE: /home/ag/ws/lottery/_bmad-output/initiative-lottery-engine/tickets/epic-engine-services-interface/tickets/story-16.1.diff =====


===== BEGIN FILE: /home/ag/ws/lottery/engine/api/main.py =====
from fastapi import FastAPI, HTTPException, BackgroundTasks
from typing import List, Dict, Any
import pandas as pd
from datetime import date

from engine.api.models import (
    GameRulesSchema, GameSummary, AnalysisResultSchema,
    SuggestionRequest, SuggestionResponse, BacktestRequest, BacktestResponse, CheckRequest,
    OddsResponse, OddsTier, PruningResponse, PruningMetricsSchema,
    CalibrateRequest, TuneRequest,
    SacredManifoldRequest, SacredManifoldResponse, APIExpertSuggestRequest,
    SumDistributionResponse, GapAnalysisResponse,
    CompareResponse, CompareItem,
    WheelRequest, WheelResponse,
    TicketGradeRequest, HealthResponse
)
from engine import __version__
from engine.adapters.registry import registry as game_registry
from engine.services.calibration import CalibrationError, run_calibration
from engine.services.games import UnknownGameError, get_game_adapter
from engine.modules.frequency import analyze as analyze_frequency
from engine.strategies import get_strategy, list_strategies
import engine.strategies.statistical # Trigger registration
import engine.strategies.fun         # Trigger registration

import logging
import time
import asyncio
from fastapi import FastAPI, HTTPException, BackgroundTasks, Request
from starlette.responses import JSONResponse

app = FastAPI(
    title="Prediction Engine Sidecar",
    description="REST API for lottery analysis and ticket suggestion.",
    version=__version__
)

_APP_START_TIME = time.time()

# Significance level of the Chi-squared uniformity test behind `is_predictive`.
UNIFORMITY_ALPHA = 0.05


def _adapter_or_404(name: str):
    """Return the adapter for a game id. Map an unknown game to HTTP 404."""
    try:
        return get_game_adapter(name)
    except UnknownGameError:
        raise HTTPException(status_code=404, detail=f"Unknown or unavailable game: {name}")

@app.middleware("http")
async def timeout_middleware(request: Request, call_next):
    deadline_header = request.headers.get("X-Request-Deadline")
    if deadline_header:
        try:
            deadline = float(deadline_header)
            timeout = deadline - time.time()
            if timeout <= 0:
                return JSONResponse(status_code=408, content={"detail": "Request deadline already exceeded"})
            
            # Enforce timeout for the entire request
            return await asyncio.wait_for(call_next(request), timeout=timeout)
        except asyncio.TimeoutError:
            return JSONResponse(status_code=408, content={"detail": "Propagated request deadline exceeded"})
        except ValueError:
            pass # Ignore malformed headers
            
    return await call_next(request)

@app.get("/")
async def root():
    return {"message": "Prediction Engine Sidecar is active", "status": "online"}

@app.get("/games", response_model=List[GameSummary])
async def list_games(details: bool = False):
    """List the games of the registry that have data.

    By default the list holds only the registry fields, so the call is fast and
    never touches the network. Pass `details=true` to add the last draw and the
    draw count. That option loads the draws of every game, and one game that
    fails to load keeps its registry fields only.
    """
    results = []
    for game in game_registry.list_games(only_available=True):
        summary = GameSummary(name=game.id, description=game.name)
        if details:
            try:
                df = get_game_adapter(game.id).fetch()
                summary.total_draws = len(df)
                if not df.empty:
                    last_draw = df.iloc[-1]
                    summary.last_draw_id = int(last_draw["draw_id"])
                    summary.last_draw_date = pd.to_datetime(last_draw["date"]).date()
            except Exception as exc:  # one broken game must not fail the whole list
                logging.getLogger(__name__).warning("Skip details for %s: %s", game.id, exc)
        results.append(summary)
    return results


@app.post("/games/{name:path}/fetch")
async def fetch_game_data(name: str, background_tasks: BackgroundTasks):
    try:
        adapter = _adapter_or_404(name)
        # Run fetch in background as it might be slow
        background_tasks.add_task(adapter.fetch_data)
        return {"message": f"Fetch started for {name}"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.get("/games/{name:path}/analysis", response_model=AnalysisResultSchema)
async def analyze_game(name: str):
    try:
        adapter = _adapter_or_404(name)
        df = adapter.fetch()
        if df.empty:
            raise HTTPException(status_code=400, detail="No data available for analysis. Run fetch first.")

        freq = analyze_frequency(df, adapter.rules)
        return AnalysisResultSchema(
            game=name,
            draw_count=freq.total_draws,
            hot_numbers=freq.hot,
            cold_numbers=freq.cold,
            expected_frequency=float(freq.table["expected_freq"].iloc[0]),
            chi_squared_p_value=freq.chi2_p_value,
            # True when the Chi-squared test rejects uniform draws at UNIFORMITY_ALPHA.
            # It does not mean that any strategy can predict a draw.
            is_predictive=freq.chi2_p_value < UNIFORMITY_ALPHA,
            summary=f"Analysis based on {freq.total_draws} draws."
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/games/{name:path}/suggest", response_model=SuggestionResponse)
async def suggest_tickets(name: str, request: SuggestionRequest):
    try:
        adapter = _adapter_or_404(name)
        df = adapter.fetch()
        
        # Build strategy kwargs from request
        kwargs = {}
        if request.full_name: kwargs["full_name"] = request.full_name
        if request.birth_date: kwargs["birth_date"] = request.birth_date
        if request.topic: kwargs["topic"] = request.topic
        if request.adaptive_window: kwargs["adaptive_window"] = True
        
        # Handle comma-separated strategies (Ensemble)
        strat_names = [s.strip() for s in request.strategy.split(",")]
        
        # ── (v10.0) High-Fidelity Ensemble Support ───────────────────────────
        if len(strat_names) > 1:
            from engine.strategies.ml.ensemble import VotingEnsemble
            strat = VotingEnsemble(members=strat_names)
        else:
            strat = get_strategy(strat_names[0], **kwargs)
        
        result = strat.suggest(
            df, 
            adapter.rules,
            count=request.count,
            temperature=request.temperature,
            history_limit=request.history_limit,
            seed=request.seed,
            pick=request.pick,
            pool=request.pool,
            key=request.key,
            filters=request.filters
        )
        
        return SuggestionResponse(
            tickets=result.tickets,
            confidence=result.confidence,
            metadata=result.metadata,
            strategy_used=request.strategy,
            bonus_tickets=list(getattr(result, "bonus_tickets", None) or []),
        )
    except HTTPException:
        raise  # keep the status of an HTTP error, such as 404 for an unknown game
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/games/{name:path}/backtest", response_model=BacktestResponse)
async def backtest_strategy(name: str, request: BacktestRequest):
    from engine.services.backtest import UnknownStrategyError, run_backtest
    try:
        strategy_names = ["all"] if request.strategy.lower() == "all" else [s.strip() for s in request.strategy.split(",")]
        result = run_backtest(
            lottery=name,
            draw_id=request.draw_ids,
            prev=request.prev,
            strategy_names=strategy_names,
            count=request.count,
            temperature=request.temperature,
            limit=request.limit,
        )
        return BacktestResponse.model_validate(result)
    except UnknownStrategyError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except UnknownGameError:
        raise HTTPException(status_code=404, detail=f"Unknown or unavailable game: {name}")
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/games/{name:path}/check")
async def check_ticket(name: str, request: CheckRequest):
    try:
        from engine.modules.filters import get_root_sum, get_odd_count, get_decade_metrics
        adapter = _adapter_or_404(name)
        
        # Basic check logic
        res = {
            "numbers": request.numbers,
            "sum": sum(request.numbers),
            "odd_count": get_odd_count(request.numbers),
            "even_count": len(request.numbers) - get_odd_count(request.numbers),
            "root_sum": get_root_sum(request.numbers),
            "decades": get_decade_metrics(request.numbers)
        }
        return res
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.get("/games/{name:path}/odds", response_model=OddsResponse)
async def get_odds(name: str):
    try:
        from math import comb
        adapter = _adapter_or_404(name)
        rules = adapter.rules
        
        def _hyp_prob(pool, pick, match):
            denom = comb(pool, pick)
            if denom == 0: return 0.0
            return (comb(pick, match) * comb(pool - pick, pick - match)) / denom

        lo, hi = rules.number_range
        pool_size = hi - lo + 1
        tiers = []
        
        for t in sorted(rules.prize_tiers, reverse=True):
            p = _hyp_prob(pool_size, rules.pick_count, t)
            tiers.append(OddsTier(
                tier=t,
                probability=p,
                odds_1_in_x=1.0/p if p > 0 else 0
            ))
            
        return OddsResponse(
            game=name,
            tiers=tiers,
            ticket_price=rules.ticket_price,
            currency=rules.currency
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.post("/games/{name:path}/prune", response_model=PruningResponse)
async def prune_strategies(name: str, window: int = 30, threshold: float = 0.02):
    try:
        from engine.modules.pruning import run_pruning_audit
        adapter = _adapter_or_404(name)
        
        # Use default strategies for API pruning
        from engine.strategies import CURATED_PRESETS
        s_list = CURATED_PRESETS.get("default", ["weighted", "markov", "bayesian"])
        
        metrics = run_pruning_audit(adapter, s_list, window=window, threshold=threshold)
        
        schema_metrics = [
            PruningMetricsSchema(
                strategy_name=m.strategy_name,
                lift_over_random=m.lift_over_random,
                avg_rank=m.avg_rank,
                best_hit=m.best_hit,
                is_hibernated=m.is_hibernated
            ) for m in metrics
        ]
        
        return PruningResponse(
            game=name,
            window=window,
            threshold=threshold,
            metrics=schema_metrics
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

def _run_calibration_job(name: str, request: CalibrateRequest) -> None:
    """Run one calibration in a background task and log how it ended.

    The result is not stored. The service writes nothing, and the CLI owns the cache write.
    """
    logger = logging.getLogger(__name__)
    try:
        result = run_calibration(
            name,
            draws=request.draws,
            strategies=request.strategies,
            window=request.limit,
            min_training=request.min_training,
        )
    except (UnknownGameError, CalibrationError) as exc:
        logger.warning("Calibration for %s failed: %s", name, exc)
        return
    best = result.rows[0]
    logger.info(
        "Calibration for %s finished: %d strategies over %d draws, best %s (lift %.3f)",
        name, len(result.rows), result.n_targets, best.name, best.lift,
    )


@app.post("/games/{name:path}/calibrate")
async def calibrate_game(name: str, request: CalibrateRequest, background_tasks: BackgroundTasks):
    # Run calibrate in background as it is slow
    background_tasks.add_task(_run_calibration_job, name, request)
    return {"message": f"Calibration started for {name}"}

@app.post("/games/{name:path}/tune")
async def tune_game(name: str, request: TuneRequest, background_tasks: BackgroundTasks):
    try:
        from engine.cli.commands.tune import tune as tune_impl
        # Run tune in background as it is extremely slow
        background_tasks.add_task(
            tune_impl,
            name,
            request.draws,
            request.limit,
            request.strategies,
            False, # no_grid
            request.metric,
            request.top,
            "flat", # fmt
            None, # output
            None, # export_md
            30 # min_training
        )
        return {"message": f"Optimization (tuning) started for {name}"}
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))

@app.get("/strategies")
async def get_strategies():
    return list_strategies()

@app.post("/games/{name:path}/sacred-manifold", response_model=SacredManifoldResponse)
async def get_sacred_manifold(name: str, request: SacredManifoldRequest):
    try:
        from engine.modules.geometry import get_manifold_coords, calculate_symmetry_metrics
        adapter = _adapter_or_404(name)
        rules = adapter.rules
        
        coords = {}
        for num in request.numbers:
            x, y, z = get_manifold_coords(num, rules, request.manifold)
            coords[num] = [x, y, z]
            
        metrics = calculate_symmetry_metrics(request.numbers, rules, request.manifold)
        
        return SacredManifoldResponse(
            game=name,
            numbers=request.numbers,
            manifold=request.manifold,
            coordinates=coords,
            center_of_mass=list(metrics["center_of_mass"]),
            resonance=metrics["resonance"],
            reflection_h=metrics["reflection_h"],
            reflection_v=metrics["reflection_v"],
            symmetry_grade=metrics["symmetry_grade"]
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/games/{name:path}/sacred-manifold/transits")
async def get_sacred_manifold_transits(name: str):
    try:
        from engine.modules.environment import EnvironmentalService
        env = EnvironmentalService()
        jitter = env.get_jitter()
        
        import time
        t = time.time()
        celestial_angle = (int(t) % 360)
        
        return {
            "game": name,
            "celestial_angle": celestial_angle,
            "solar_kp": jitter.get("kp", 3.0),
            "seismic_mag": jitter.get("seismic_mag", 0.0),
            "total_boost": jitter.get("total_boost", 0.0)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/games/{name:path}/expert-suggest")
async def api_expert_suggest(name: str, request: APIExpertSuggestRequest, background_tasks: BackgroundTasks):
    try:
        from engine.cli.commands.expert_suggest import expert_suggest as expert_suggest_impl
        background_tasks.add_task(
            expert_suggest_impl,
            name,
            request.budget,
            request.draws,
            request.start_bankroll,
            None,
            None
        )
        return {"message": f"Expert Suggestion & Portfolio Simulation started for {name}"}
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Sprint 2 Gap Closure Endpoints ───────────────────────────────────────────


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Service health check with uptime, version, and resource counts."""
    from engine.adapters.registry import registry as reg
    strategy_count = len(STRATEGY_REGISTRY) if 'STRATEGY_REGISTRY' in dir() else 0
    try:
        from engine.strategies import STRATEGY_REGISTRY
        strategy_count = len(STRATEGY_REGISTRY)
    except Exception:
        pass

    return HealthResponse(
        status="healthy",
        version=__version__,
        uptime_seconds=round(time.time() - _APP_START_TIME, 2),
        registered_games=len(reg.list_games()),
        registered_strategies=strategy_count
    )


@app.get("/games/{name:path}/sum-distribution", response_model=SumDistributionResponse)
async def get_sum_distribution(name: str, coverage: float = 0.70):
    """Sum probability distribution (PMF) with 70% most-probable range."""
    try:
        from engine.modules.sum_range import most_probable_range, pmf, moments
        adapter = _adapter_or_404(name)
        rules = adapter.rules

        lo_sum, hi_sum, midpoint, sigma = most_probable_range(rules, coverage=coverage)

        # Compute PMF (can be expensive for large pools — limit to manageable sizes)
        lo, hi = rules.number_range
        pool_size = hi - lo + 1
        sum_pmf = {}
        if pool_size <= 70:  # Only compute exact PMF for reasonable pool sizes
            sum_pmf = pmf(rules)
            # Convert numpy keys to int for JSON serialisation
            sum_pmf = {int(k): round(float(v), 8) for k, v in sum_pmf.items()}

        return SumDistributionResponse(
            game=name,
            midpoint=round(midpoint, 2),
            sigma=round(sigma, 2),
            range_lo=lo_sum,
            range_hi=hi_sum,
            coverage=coverage,
            pmf=sum_pmf
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/games/{name:path}/gap/{number}", response_model=GapAnalysisResponse)
async def get_gap_analysis(name: str, number: int):
    """Per-number gap (recency / overdue) analysis."""
    try:
        from engine.modules.deviation import analyze as analyze_deviation
        adapter = _adapter_or_404(name)
        df = adapter.fetch()
        if df.empty:
            raise HTTPException(status_code=400, detail="No data available. Run fetch first.")

        rules = adapter.rules
        lo, hi = rules.number_range
        if not (lo <= number <= hi):
            raise HTTPException(status_code=400, detail=f"Number {number} out of range [{lo}, {hi}]")

        result = analyze_deviation(df, rules)

        # Find the row for this specific number
        row = result.table[result.table["number"] == number]
        if row.empty:
            raise HTTPException(status_code=404, detail=f"Number {number} not found in analysis")

        row = row.iloc[0]
        gap_info = result.gap_stats.get(number, {})

        return GapAnalysisResponse(
            game=name,
            number=number,
            last_seen_draw=int(row["last_seen_draw"]),
            draws_since_last=int(row["draws_since_last"]),
            expected_interval=float(row["expected_interval"]),
            deviation_ratio=float(row["deviation_ratio"]),
            gap_mean=gap_info.get("mean"),
            gap_std=gap_info.get("std"),
            gap_max=gap_info.get("max"),
            gap_min=gap_info.get("min"),
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/games/compare", response_model=CompareResponse)
async def compare_games():
    """Cross-game odds comparison ranked by jackpot odds."""
    try:
        from engine.adapters.registry import ADAPTERS
        from engine.odds.comparator import compare_lotteries

        rules_list = []
        for adapter_name, adapter_cls in ADAPTERS.items():
            try:
                adapter = adapter_cls()
                rules_list.append(adapter.rules)
            except Exception:
                continue

        results = compare_lotteries(rules_list)
        items = [
            CompareItem(
                name=r.name,
                jackpot_odds=r.jackpot_odds,
                ticket_price=r.ticket_price,
                currency=r.currency,
                efficiency_score=round(r.efficiency_score, 4)
            ) for r in results
        ]
        return CompareResponse(games=items)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/games/{name:path}/wheel", response_model=WheelResponse)
async def generate_wheel(name: str, request: WheelRequest):
    """Generate a covering-design wheel for the given pool of numbers."""
    try:
        from engine.wheels import generate_full_wheel, generate_key_wheel, generate_abbreviated_wheel
        adapter = _adapter_or_404(name)
        rules = adapter.rules

        pool = sorted(request.pool)

        if request.wheel_type == "full":
            tickets = generate_full_wheel(pool, rules.pick_count)
        elif request.wheel_type == "key":
            key = request.key_number or pool[0]
            tickets = generate_key_wheel(pool, rules.pick_count, [key])
        elif request.wheel_type == "abbreviated":
            guarantee = request.guarantee or (rules.pick_count - 1)
            tickets = generate_abbreviated_wheel(pool, rules.pick_count, guarantee)
        else:
            raise HTTPException(status_code=400, detail=f"Unknown wheel type: {request.wheel_type}")

        return WheelResponse(
            game=name,
            wheel_type=request.wheel_type,
            ticket_count=len(tickets),
            tickets=[sorted(t) for t in tickets]
        )
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/games/{name:path}/ticket-grade")
async def grade_ticket(name: str, request: TicketGradeRequest):
    """Grade a user-submitted ticket across multiple quality dimensions."""
    try:
        from engine.modules.filters import get_root_sum, get_odd_count, get_decade_metrics
        from engine.modules.sum_range import most_probable_range, classify

        adapter = _adapter_or_404(name)
        rules = adapter.rules
        numbers = sorted(request.numbers)

        # Validate
        if not rules.validate(numbers):
            raise HTTPException(status_code=400, detail="Invalid ticket for this game")

        # Structural metrics
        odd_count = get_odd_count(numbers)
        even_count = len(numbers) - odd_count
        total_sum = sum(numbers)
        root_sum = get_root_sum(numbers)
        decades = get_decade_metrics(numbers)

        # Sum range analysis
        lo_sum, hi_sum, midpoint, sigma = most_probable_range(rules)
        sum_class, z_score = classify(numbers, rules)

        # Parity balance (ideal: close to 50/50)
        parity_ratio = min(odd_count, even_count) / max(odd_count, even_count) if max(odd_count, even_count) > 0 else 0

        # Decade spread
        decade_set = set(n // 10 for n in numbers)
        decade_spread = len(decade_set)

        # Consecutive check
        sorted_nums = sorted(numbers)
        consecutive_pairs = sum(1 for i in range(len(sorted_nums) - 1) if sorted_nums[i + 1] - sorted_nums[i] == 1)

        # Grade logic
        grade_points = 0
        max_points = 5
        notes = []

        if sum_class == "in":
            grade_points += 1
            notes.append("✅ Sum within 70% probable range")
        else:
            notes.append(f"⚠️ Sum {sum_class} 70% range (z={z_score:.2f})")

        if 0.4 <= parity_ratio <= 1.0:
            grade_points += 1
            notes.append("✅ Good parity balance")
        else:
            notes.append("⚠️ Extreme odd/even imbalance")

        if decade_spread >= 3:
            grade_points += 1
            notes.append(f"✅ Spans {decade_spread} decades")
        else:
            notes.append(f"⚠️ Only {decade_spread} decade(s)")

        if consecutive_pairs <= 2:
            grade_points += 1
            notes.append("✅ Few consecutive numbers")
        else:
            notes.append(f"⚠️ {consecutive_pairs} consecutive pairs")

        # Spread check
        spread = sorted_nums[-1] - sorted_nums[0]
        lo, hi = rules.number_range
        pool_range = hi - lo
        if spread >= pool_range * 0.5:
            grade_points += 1
            notes.append("✅ Good number spread")
        else:
            notes.append("⚠️ Numbers clustered too tightly")

        # Letter grade
        grade_map = {5: "A+", 4: "A", 3: "B", 2: "C", 1: "D", 0: "F"}
        letter_grade = grade_map.get(grade_points, "F")

        return {
            "game": name,
            "numbers": numbers,
            "grade": letter_grade,
            "score": grade_points,
            "max_score": max_points,
            "metrics": {
                "sum": total_sum,
                "sum_classification": sum_class,
                "z_score": round(z_score, 3),
                "sum_range": [lo_sum, hi_sum],
                "odd_count": odd_count,
                "even_count": even_count,
                "parity_ratio": round(parity_ratio, 3),
                "root_sum": root_sum,
                "decades": decades,
                "decade_spread": decade_spread,
                "consecutive_pairs": consecutive_pairs,
                "spread": spread,
            },
            "notes": notes
        }
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/games/{name:path}", response_model=GameRulesSchema)
async def get_game_rules(name: str):
    try:
        adapter = _adapter_or_404(name)
        rules = adapter.rules
        return GameRulesSchema(
            name=rules.name,
            pick_count=rules.pick_count,
            number_range=[rules.number_range[0], rules.number_range[1]],
            bonus_count=rules.bonus_count,
            bonus_range=[rules.bonus_range[0], rules.bonus_range[1]] if rules.bonus_range else None,
            prize_tiers=rules.prize_tiers,
            ticket_price=rules.ticket_price,
            currency=rules.currency
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))



===== END FILE: /home/ag/ws/lottery/engine/api/main.py =====


===== BEGIN FILE: /home/ag/ws/lottery/engine/services/backtest.py =====
"""
Backtest Service 🔬
===================
Evaluates one or more strategies against one or more historical draws.

Framework-agnostic: no Rich, no FastAPI/Pydantic. The CLI renders this to
the terminal (engine/cli/commands/backtest.py); the API serializes it to
JSON (engine/api/main.py). Both call `run_backtest()` and get the same
`BacktestResult` back.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable

import pandas as pd

from engine.services.games import get_game_adapter
from engine.strategies import STRATEGY_PRESETS, get_strategy, list_strategies


class UnknownStrategyError(ValueError):
    """Raised when a requested strategy name isn't registered."""


@dataclass
class StrategyDrawResult:
    hits: list[int]
    avg_rank: float
    top_n: int


@dataclass
class DrawResult:
    draw_id: int
    date: str | None
    winning_numbers: list[int]
    strategies: dict[str, StrategyDrawResult] = field(default_factory=dict)
    errors: dict[str, str] = field(default_factory=dict)
    attempted_strategies: list[str] = field(default_factory=list)


@dataclass
class StrategySummary:
    avg_rank: float
    top_n_capture: int
    capture_pct: float
    best_hit: int
    win_rate_pct: float


@dataclass
class BacktestResult:
    lottery: str
    game_name: str
    strategy_names: list[str]
    draws: list[DrawResult] = field(default_factory=list)
    summary: dict[str, StrategySummary] = field(default_factory=dict)


def _resolve_strategy_names(strategy_names: list[str] | None) -> list[str]:
    if not strategy_names:
        return ["weighted"]
    expanded: list[str] = []
    for s in strategy_names:
        s_clean = s.strip()
        if not s_clean:
            continue
        if s_clean.lower() == "all":
            expanded.extend([st["name"] for st in list_strategies()])
        elif s_clean in STRATEGY_PRESETS:
            expanded.extend(STRATEGY_PRESETS[s_clean])
        else:
            expanded.append(s_clean)
    return expanded or ["weighted"]


def _resolve_target_rows(df: pd.DataFrame, draw_id: str | None, prev: str | None) -> list[pd.Series]:
    target_rows: list[pd.Series] = []

    if prev is not None:
        indices: list[int] = []
        for part in prev.split(","):
            if ".." in part:
                start, end = part.split("..")
                indices.extend(range(int(start), int(end) + 1))
            elif "-" in part:
                start, end = part.split("-")
                indices.extend(range(int(start), int(end) + 1))
            else:
                indices.append(int(part))
        for idx in indices:
            try:
                target_rows.append(df.iloc[-idx])
            except IndexError:
                continue

    elif draw_id is not None:
        ids_to_fetch: list[Any] = []
        for part in draw_id.split(","):
            if ".." in part:
                start, end = part.split("..")
                ids_to_fetch.extend(range(int(start), int(end) + 1))
            elif "-" in part and not part.startswith("-"):
                start, end = part.split("-")
                ids_to_fetch.extend(range(int(start), int(end) + 1))
            else:
                ids_to_fetch.append(part)
        for val in ids_to_fetch:
            try:
                tid = int(val)
                matches = df[df["draw_id"] == tid]
                if not matches.empty:
                    target_rows.append(matches.iloc[0])
            except ValueError:
                matches = df[df["date"].astype(str).str.contains(str(val))]
                if not matches.empty:
                    target_rows.append(matches.iloc[0])
    else:
        raise ValueError("Provide either draw_id or prev.")

    target_rows.sort(key=lambda r: int(r["draw_id"]))
    return target_rows


def _strategy_kwargs_for(name: str, base: dict[str, Any] | None, draw_date: Any) -> dict[str, Any]:
    kwargs = dict(base or {})
    if draw_date is None:
        return kwargs
    if name in ("weather", "moon_phase"):
        kwargs["upcoming_draw_date"] = draw_date
    elif name in ("numerology", "esoteric_statistical"):
        kwargs["target_date"] = str(draw_date)[:10]
    elif name in (
        "biorhythm",
        "zodiac",
        "planetary_transits",
        "solar",
        "seismic",
        "refraction",
        "kabbalistic",
        "trevo_sorte",
    ):
        kwargs["draw_date"] = draw_date
    return kwargs


def _summarize(
    strategy_names: list[str],
    draws: list[DrawResult],
    pick_count: int,
    odds: dict,
) -> dict[str, StrategySummary]:
    min_win = min(odds.keys()) if odds else pick_count - 1
    summary: dict[str, StrategySummary] = {}

    for name in strategy_names:
        all_ranks: list[float] = []
        total_top_n = 0
        best_hit = 0
        wins = 0
        total_tickets = 0

        for draw in draws:
            data = draw.strategies.get(name)
            if data is None:
                continue
            all_ranks.append(data.avg_rank)
            total_top_n += data.top_n
            best_hit = max(best_hit, max(data.hits) if data.hits else 0)
            wins += sum(1 for h in data.hits if h >= min_win)
            total_tickets += len(data.hits)

        if not all_ranks:
            continue

        summary[name] = StrategySummary(
            avg_rank=sum(all_ranks) / len(all_ranks),
            top_n_capture=total_top_n,
            capture_pct=(total_top_n / (len(all_ranks) * pick_count)) * 100,
            best_hit=best_hit,
            win_rate_pct=(wins / total_tickets * 100) if total_tickets > 0 else 0.0,
        )

    return summary


def run_backtest(
    lottery: str,
    draw_id: str | None = None,
    prev: str | None = None,
    strategy_names: list[str] | None = None,
    strategy_kwargs: dict[str, dict[str, Any]] | None = None,
    count: int = 1,
    temperature: float = 0.0,
    limit: int | None = None,
    on_draw: Callable[[DrawResult], None] | None = None,
) -> BacktestResult:
    """
    Evaluate `strategy_names` against the historical draw(s) selected by
    `draw_id` and/or `prev` (same string formats as the CLI/API accept:
    single id, comma list, or `start-end`/`start..end` range).

    "Blind" testing: each strategy only sees draws before the one being
    tested. `on_draw` fires once per evaluated draw, in draw_id order, so a
    caller can render progress without waiting for the full result.
    """
    if draw_id is None and prev is None:
        raise ValueError("Provide either draw_id or prev.")

    names = _resolve_strategy_names(strategy_names)
    for name in names:
        try:
            get_strategy(name)
        except KeyError as exc:
            raise UnknownStrategyError(f"Unknown strategy '{name}'.") from exc

    adapter = get_game_adapter(lottery)
    df = adapter.fetch()

    target_rows = _resolve_target_rows(df, draw_id, prev)
    if not target_rows:
        raise ValueError("No draws found to test.")

    draws: list[DrawResult] = []

    for target_row in target_rows:
        t_id = int(target_row["draw_id"])
        t_date = target_row["date"]
        if pd.isna(t_date):
            t_date = None
        elif hasattr(t_date, "date"):
            t_date = t_date.date()

        train_df = df[df["draw_id"] < t_id].copy()
        if train_df.empty:
            continue

        winning_numbers = sorted(int(n) for n in target_row["numbers"])
        draw_result = DrawResult(
            draw_id=t_id,
            date=str(t_date) if t_date is not None else None,
            winning_numbers=winning_numbers,
        )

        for name in names:
            draw_result.attempted_strategies.append(name)
            kwargs = _strategy_kwargs_for(name, (strategy_kwargs or {}).get(name), t_date)
            try:
                strat_obj = get_strategy(name, **kwargs)
                result = strat_obj.suggest(
                    train_df,
                    adapter.rules,
                    count=count,
                    temperature=temperature,
                    history_limit=limit,
                )
            except Exception as exc:
                draw_result.errors[name] = str(exc)
                continue

            hits = [len(set(ticket) & set(winning_numbers)) for ticket in result.tickets]
            sorted_scores = sorted(result.scores.items(), key=lambda x: x[1], reverse=True)
            ranks = {num: rank + 1 for rank, (num, _score) in enumerate(sorted_scores)}
            top_n = sum(1 for n in winning_numbers if ranks.get(n, 999) <= adapter.rules.pick_count)
            avg_rank = sum(ranks.get(n, 0) for n in winning_numbers) / len(winning_numbers)

            draw_result.strategies[name] = StrategyDrawResult(hits=hits, avg_rank=avg_rank, top_n=top_n)

        draws.append(draw_result)
        if on_draw is not None:
            on_draw(draw_result)

    summary = _summarize(names, draws, adapter.rules.pick_count, adapter.rules.odds)

    return BacktestResult(
        lottery=lottery,
        game_name=adapter.rules.name,
        strategy_names=names,
        draws=draws,
        summary=summary,
    )

===== END FILE: /home/ag/ws/lottery/engine/services/backtest.py =====


===== BEGIN FILE: /home/ag/ws/lottery/docs/adr/0007-backtest-services-layer.md =====
# ADR-0007: Introduce `engine/services/` for Backtest Logic

**Status:** Accepted  
**Date:** 2026-08-12  
**Deciders:** Operator D

## Context

`POST /games/{name}/backtest` returned a canned `{"message": "Backtest completed"}` payload regardless of the computed results. Per-draw and per-strategy results only reached a `console.print()` call inside `engine/cli/commands/backtest.py`. The API imported and called that CLI function directly for its side effects. Because the CLI function returned nothing, the API had no structured payload to return. [ADR-0001](./0001-architecture-evaluation.md) flagged this endpoint as a dead stub (R1); the missing return value remained unresolved until this change.

## Decision

We extract backtest computation into `engine/services/backtest.py::run_backtest()`. The function is framework-agnostic (no Rich, no FastAPI, no Pydantic) and returns a `BacktestResult` dataclass. The CLI renders `BacktestResult` to the terminal. The API serializes it to JSON via a `BacktestResponse` Pydantic model. Both entry points call the same service function, and neither depends on the other.

This module is the first component under `engine/services/`. We rejected adding a second helper inside `engine/cli/commands/backtest.py` for the API to import. That alternative would preserve backwards layering, where one delivery adapter depends on another delivery adapter. Introducing `engine/services/` fixes the dependency direction: both CLI and API sit above the service layer.

## Consequences

Future shared CLI and API logic now has a clear home under `engine/services/`. Contributors no longer need to decide ad hoc where shared business logic belongs.

===== END FILE: /home/ag/ws/lottery/docs/adr/0007-backtest-services-layer.md =====
