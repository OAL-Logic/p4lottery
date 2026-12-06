---
title: 'Global --locale / -l Flag & P4_LOCALE Environment Fallback on ./p4lottery'
type: feature
ticket: '2'
created: '2026-12-06'
status: done
baseline_revision: 'fd221b666d8fdf0b447f0c205f7810f346db9c47'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context: []
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Traces:** R1

**Problem:** Operators cannot pass `--locale` / `-l` once at the root `./p4lottery` command or configure `P4_LOCALE` in the shell because `main_callback` lacks a `--locale` option and `resolve_locale()` does not read `P4_LOCALE` or the root CLI context.

**Approach:** Add `--locale` / `-l` with `envvar="P4_LOCALE"` to `main_callback` in `engine/cli/main.py`, activate the resolved locale via `set_locale(resolve_locale(cli_locale=locale))` before command execution while storing the root value in the Click context, and update `resolve_locale()` in `engine/i18n/__init__.py` to check `P4_LOCALE` and the root Click context.

</intent-contract>

## Implementation Notes

- Route `oneshot` selected (~70 lines across `engine/i18n/__init__.py`, `engine/cli/main.py`, and `tests/test_i18n.py`).
- `click.get_current_context(silent=True)` returned `None` inside subcommands under Typer's `CliRunner`, so root `--locale` propagation uses `set_cli_locale_override()` in `engine/i18n/__init__.py` paired with `ctx.call_on_close(_restore_locale)` in `main_callback` to restore both `_cli_locale_override` and `_current_locale` on context close.

## Plan Change Log

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 2 findings — high 0, medium 1, low 1, false 0, maybe-false 0
- findings:
  - `medium` `patch` `P4_LOCALE` precedence differed between CLI `main_callback` (`envvar="P4_LOCALE"`) and direct `resolve_locale()` calls, and the docstring listed `P4_LOCALE` in both tier 1 and tier 4 — removed `envvar="P4_LOCALE"` from `main_callback`'s option so only explicit `--locale` / `-l` sets `_cli_locale_override`, moved `P4_LOCALE` to tier 3 in `resolve_locale()` (above `game_id`, only matching supported locales), and updated the docstring.
  - `low` `patch` `main_callback` mutated `_current_locale` via `set_locale()` without restoring the prior locale on context close — saved `prev_locale = get_locale()` and restored it in `ctx.call_on_close(_restore_locale)` alongside clearing `_cli_locale_override`.

## Verification

**Commands:**
- `uv run --no-sync pytest tests/test_i18n.py` -- expected: all tests pass, covering `P4_LOCALE`, root `--locale` / `-l`, `--locale` overriding `P4_LOCALE`, and subcommand inheritance.
- `python3 scripts/check_no_pii.py` -- expected: exit 0 with no PII hits.

## Auto Run Result

- Status: built
- Summary: Added global `--locale` / `-l` option to `main_callback` in `engine/cli/main.py` and `P4_LOCALE` / root CLI override support to `resolve_locale()` in `engine/i18n/__init__.py` so the active locale is resolved and activated via `set_locale(resolve_locale(...))` before command execution and propagates cleanly to subcommands.
- Files changed:
  - `engine/i18n/__init__.py` -- Added `set_cli_locale_override()`, unified `P4_LOCALE` precedence at tier 3 in `resolve_locale()`, and updated its docstring.
  - `engine/cli/main.py` -- Added `--locale` / `-l` to `main_callback`, activated the resolved locale before command execution, and restored prior state on context close.
  - `tests/test_i18n.py` -- Added unit and `CliRunner` tests for `P4_LOCALE`, root `--locale` / `-l`, `--locale` overriding `P4_LOCALE`, invalid locale fallback, and subcommand inheritance.
  - `_bmad-output/initiative-lottery-engine/tickets/epic-cli-internationalization-multilingual-repository-documentation/tickets/story-global-locale-l-flag-p4-locale-environment-fallback-on-p4lot-plan.md` -- Ticket plan, triage log, and run result.
- Review findings breakdown: 2 patched (1 `medium`, 1 `low`), 0 deferred, 0 rejected.
- Follow-up review recommendation: false (patched counts: high 0, medium 1, low 1).
- Verification performed:
  - `uv run --no-sync pytest tests/test_i18n.py` -- 42 passed in 6.27s.
  - `python3 scripts/check_no_pii.py` -- passed (exit 0).
- Residual risks: None identified for this scope.
