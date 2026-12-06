---
title: 'Core CLI Output, Tables & Report Translation Rollout'
type: feature
ticket: '3'
created: '2026-12-06'
status: done
baseline_revision: '8b5e4ce5fd6f74d92f9bc5971c0857d8edeada62'
route: full
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran:
  - quick
review_loop_iteration: 0
followup_review_recommended: false
context:
  - engine/i18n/__init__.py
  - tests/test_i18n.py
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Traces:** R1

**Problem:** Only seven CLI files currently use `engine.i18n.t()`, leaving core commands (`analyze`, `scan`, `backtest`, `wheel`, `fetch`, `data-status`, `odds`, `check`, `games`, `dashboard`, `report`), shared Rich table/panel helpers, and generated Markdown report headings hardcoded in English.

**Approach:** Add structured translation keys across all six YAML locale catalogs (`en`, `pt_br`, `zh_cn`, `es`, `fr`, `de`) and route human-facing headings, Rich table titles/columns, status banners, and Markdown report titles through `engine.i18n.t()`, while keeping machine-readable JSON outputs and embedded `data-payload` schemas locale-independent.

## Boundaries & Constraints

**Always:**
- R1: Render human-facing CLI headings, Rich table column labels, status banners, and report titles via `engine.i18n.t()` in the active locale (`en`, `pt_br`, `zh_cn`, `es`, `fr`, `de`), respecting `--locale` > `P4_LOCALE` > `en` precedence.
- Maintain exact key and `string.Formatter` placeholder parity across all six YAML catalogs in `engine/i18n/locales/`.
- Keep all machine-readable JSON outputs (`quick --json`, `export --format json`, `_export_budget_wheel_json`, `log_export`, and `data-payload` YAML frontmatter JSON) strictly canonical and identical across all locales.

**Never:**
- Translate or alter JSON keys, canonical enum values (`"GO"`, `"NO-GO"`, `"FORCED"`), or `data-payload` schemas.
- Translate repository documentation (`README.zh-CN.md` or other docs) — out of scope for this ticket.
- Modify `engine/i18n/__init__.py` locale resolution precedence unless a helper bug blocks CLI propagation.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R1 | Localized CLI table & banner | `./p4lottery --locale pt_br games` or `P4_LOCALE=zh_cn` | Table title, column headers, and status labels render in target locale via `t()` | Missing key falls back to `en` without crashing |
| R1 | Localized report headings | `scan --export-md` or `backtest` under `es`/`fr`/`de` | Markdown report title and table column headers render in active locale | Missing locale falls back to `en` |
| R1 | JSON stability across locales | `quick --json` or `export --format json` with `--locale zh_cn` vs `--locale en` | Byte-for-byte identical JSON keys and canonical verdict strings | Invalid `--locale` handled per `resolve_locale` |
| R1 | Catalog parity | All 6 `*.yaml` files in `engine/i18n/locales/` | Identical nested key sets, non-empty strings, matching `{placeholder}` fields | `pytest tests/test_i18n.py` fails on any mismatch |

</intent-contract>

## Code Map

- `engine/i18n/__init__.py` -- `t(key, locale=None, **kwargs)` and `resolve_locale()`; reuse directly (read-only).
- `engine/i18n/locales/{en,pt_br,zh_cn,es,fr,de}.yaml` -- 6 parity-checked YAML catalogs; add new namespaces for CLI, tables, banners, and reports.
- `engine/cli/utils.py` -- `select_lottery_ui`, `append_analysis_index`, `print_command_summary`, `get_adapter`, `ui_dummy_block`.
- `engine/cli/main.py` -- `games`, `strategies_cmd`, `cockpit`, `_timeout_handler`.
- `engine/cli/commands/analyze.py` & `engine/modules/{frequency,deviation,correlation,weekday,regime}.py` -- `analyze` summary lines and `print_report()` Rich tables.
- `engine/cli/commands/scan.py` -- `scan()` status, diagnostic matrix table/panels, `_append_md()`.
- `engine/cli/commands/backtest.py` -- `backtest()` rule/summary table, `_append_md_backtest()`.
- `engine/cli/commands/management.py` -- `history`, `audit_data`, `export`, `compare_bets`, `simulate`, `_format_budget_wheel_output`, `wheel`, `savings`, `optimize`; keep `_export_budget_wheel_json` and `export --format json` canonical.
- `engine/cli/commands/{fetch,data_status,odds,check,quick}.py` -- status banners, Rich tables, audit reports; keep `quick --json` canonical.
- `engine/cli/commands/{suggest,report,dashboard}.py` -- remaining hardcoded panels/rules/Markdown headings; keep `suggest._write_md` `data-payload` canonical.
- `tests/test_i18n.py` -- `test_locale_catalogs_parity` and CLI localization + JSON stability tests.

## Tasks & Acceptance

**Execution:**
- [x] `engine/i18n/locales/{en,pt_br,zh_cn,es,fr,de}.yaml` -- Add translation keys for `cli`, `analyze`, `scan`, `backtest`, `management`, `fetch`, `data_status`, `odds`, `check`, `report`, `dashboard`, and remaining `suggest` headings with identical keys and placeholders across all 6 catalogs -- Establishes complete catalog parity before wiring CLI callers.
- [x] `engine/cli/utils.py`, `engine/cli/main.py` -- Route `select_lottery_ui`, `print_command_summary`, `get_adapter`, `append_analysis_index`, `ui_dummy_block`, `games`, `strategies_cmd`, `cockpit`, and `_timeout_handler` strings through `t()` -- Localizes shared UI helpers and root CLI commands.
- [x] `engine/cli/commands/analyze.py`, `engine/modules/{frequency,deviation,correlation,weekday,regime}.py` -- Route `analyze()` banners/labels and each module's `print_report()` Rich table title and column headers through `t()` -- Localizes statistical analysis tables and CLI output.
- [x] `engine/cli/commands/scan.py`, `engine/cli/commands/backtest.py` -- Route `scan()` and `backtest()` rules, Rich tables, panels, and `_append_md` / `_append_md_backtest` report headings through `t()` -- Localizes diagnostic scan, backtest comparison, and their Markdown reports.
- [x] `engine/cli/commands/management.py` -- Route `history`, `audit_data`, `export`, `compare_bets`, `simulate`, `_format_budget_wheel_output`, `wheel`, `savings`, and `optimize` banners/tables through `t()`, leaving JSON export functions untouched -- Localizes wheel/management commands while preserving JSON stability.
- [x] `engine/cli/commands/{fetch,data_status,odds,check,quick,suggest,report,dashboard}.py` -- Route remaining human-facing Rich tables, panels, status banners, and Markdown report headings through `t()`, keeping `quick --json` and `suggest` `data-payload` JSON canonical -- Completes core CLI rollout without altering machine-readable JSON.
- [x] `tests/test_i18n.py` -- Add unit/CLI tests covering localized Rich table/heading/report rendering across non-English locales and asserting identical JSON output across locales -- Verifies R1 end-to-end.

**Acceptance Criteria:**
- R1: WHEN a user runs core CLI commands (`games`, `analyze`, `scan`, `backtest`, `wheel`, `fetch`, `data-status`, `odds`, `check`, `suggest`) with `--locale` or `P4_LOCALE` set to any supported non-English locale, human-facing headings, Rich table column labels, and status banners shall render via `engine.i18n.t()` in that locale.
- R1: WHEN `scan` or `backtest` or `suggest` writes a Markdown report under an active non-English locale, report titles and human-facing table headers shall render in the active locale while embedded `data-payload` JSON remains canonical.
- R1: WHEN `quick --json` or `export --format json` is invoked under any supported locale, the emitted JSON structure, keys, and canonical verdict values shall be identical to `en`.
- R1: WHEN `uv run pytest tests/test_i18n.py` runs, all catalog parity checks across all six locales and CLI localization tests shall pass.

## Implementation Notes

## Plan Change Log

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 3 findings — high 0, medium 1, low 2, false 0, maybe-false 0
- findings:
  - `medium` `patch` `uv.lock` unrelated lockfile modification from `uv run` — restored `uv.lock` via `git checkout -- uv.lock` and used `uv run --frozen` for verification.
  - `low` `patch` `engine/cli/commands/dashboard.py` `PATTERN_CONFIG` display names and `p_badge` hardcoded in English — added `dashboard.p_value` and `dashboard.pattern_*` keys to all 6 YAML catalogs and routed them through `t()`.
  - `low` `patch` `engine/cli/commands/suggest.py` Kelly panel body, `_print_evidence_panel`, and `_print_explain_panel` hardcoded in English — added `suggest_extra.kelly_*` and `suggest_extra.explain_*` keys to all 6 YAML catalogs, reused `suggest.*_evidence` keys, and updated `tests/test_cli_suggest_kelly.py` to pass `--locale en` for `br/mega-sena`.

## Design Notes

- Always call `t(key, ...)` without hardcoding `locale="en"`; rely on the active locale set by the root callback (`set_cli_locale_override` / `resolve_locale`). When a command accepts its own `--locale` option, resolve with `resolve_locale(cli_locale=locale, game_id=...)` and pass `locale=active_loc` to `t()`.
- Preserve Rich markup tags (`[bold cyan]...[/bold cyan]`) either around `t(...)` or inside catalog strings consistently with existing `en.yaml` entries; keep `{placeholder}` names identical across all 6 YAML files so `test_locale_catalogs_parity` passes.
- Reuse existing keys in `en.yaml` where already defined (e.g., `suggest.correlation_title`, `omni.context_title`, `omni.table_tickets_title`, `omni.audit_title`, `omni.metric_*`) rather than duplicating keys.

## Verification

**Commands:**
- `uv run --frozen pytest tests/test_i18n.py -q` -- expected: all tests pass including `test_locale_catalogs_parity` and new CLI/JSON tests.
- `uv run --frozen pytest tests/test_cli_commands_smoke.py -q` -- expected: CLI smoke tests pass with zero regressions.

## Auto Run Result

Status: built

- **Summary of implemented change:** Rolled out `engine.i18n.t()` localization across core CLI commands, shared Rich UI helpers, statistical module `print_report()` tables, and generated Markdown report headings across all 6 supported locales (`en`, `pt_br`, `zh_cn`, `es`, `fr`, `de`) while keeping machine-readable JSON outputs and `data-payload` schemas canonical.
- **Files changed:**
  - `engine/i18n/locales/{en,pt_br,zh_cn,es,fr,de}.yaml` — added parity-checked translation keys for `cli`, `analyze`, `scan`, `backtest`, `management`, `fetch`, `data_status`, `odds`, `check`, `report`, `dashboard`, and `suggest_extra`.
  - `engine/cli/utils.py`, `engine/cli/main.py` — localized `select_lottery_ui`, `append_analysis_index`, `print_command_summary`, `get_adapter`, `ui_dummy_block`, `_timeout_handler`, `cockpit`, `strategies_cmd`, and `games`.
  - `engine/cli/commands/analyze.py`, `engine/modules/{frequency,deviation,correlation,weekday,regime}.py` — localized `analyze` banners/labels and each module's `print_report()` Rich table.
  - `engine/cli/commands/{scan,backtest,management,fetch,data_status,odds,check,suggest,report,dashboard}.py` — localized human-facing Rich tables, panels, rules, status banners, and Markdown report headings while preserving canonical JSON outputs.
  - `tests/test_i18n.py`, `tests/test_cli_suggest_kelly.py` — added CLI/Markdown/JSON localization tests and passed `--locale en` for `br/mega-sena` Kelly test.
- **Review findings breakdown:** 3 findings from `quick` lens — 3 patched (`uv.lock` medium, `dashboard.py` low, `suggest.py` low), 0 deferred, 0 rejected.
- **Follow-up review recommendation:** `false` (patched counts by verdict: high 0, medium 1, low 2).
- **Verification performed:**
  - `uv run --frozen pytest tests/test_i18n.py tests/test_cli_dashboard.py tests/test_cli_suggest.py tests/test_cli_suggest_kelly.py -q` → 64 passed.
  - `uv run --frozen pytest tests/test_cli_commands_smoke.py -q` → 183 passed, 1 skipped.
  - `python3 scripts/check_no_pii.py` → PASSED.
- **Residual risks:** None blocking; `quick.py` and `log_export.py` machine-readable outputs and `br/*` default `pt_br` locale resolution remain unchanged by design.
