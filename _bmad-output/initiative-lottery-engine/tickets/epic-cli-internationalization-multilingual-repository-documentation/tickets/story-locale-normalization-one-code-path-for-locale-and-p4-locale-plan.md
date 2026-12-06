---
title: 'Locale normalization: one code path for --locale and P4_LOCALE'
type: refactor
ticket: '5'
created: '2026-12-06'
status: done
baseline_revision: '9ac1a6ae4a3ae6e41d3a8dedf9537468331d7617'
route: oneshot
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context: ["engine/i18n/__init__.py", "tests/test_i18n.py"]
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Traces:** R1 (R1-a to R1-g)

**Problem:** The `P4_LOCALE` branch of `resolve_locale` repeats the prefix loop of `normalize_locale`. Traditional Chinese behavior and the order of precedence are undocumented. No i18n guide exists.

**Approach:** Give `normalize_locale` a `default` parameter so `resolve_locale` can call it for `P4_LOCALE` and get `None` for an unsupported tag. Document the behavior in the docstring and a new `docs/user_guides/i18n.md`. Add tests for R1-a to R1-g.

</intent-contract>

## Implementation Notes

Oneshot: about 60 changed lines in three files. No design choice is open. Order stays `--locale`, config, `P4_LOCALE`, game default, then `LOTTERY_LOCALE`/`LANG`, then `en` (user decisions in the story). `normalize_locale(x)` keeps returning `en` for unsupported tags, so the 42 old tests are unaffected. No Traditional Chinese catalog is added.

## Plan Change Log

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 6 findings — high 0, medium 0, low 5, false 0, maybe-false 0 (1 finding `medium`)
- findings:
  - `[medium]` `[patch]` Guide said the CLI skips every unsupported input; only `P4_LOCALE` is skipped — guide reworded; added a line that an unsupported `--locale` or config tag gives `en`.
  - `[low]` `[reject]` `--locale` help text is compressed — the story allows rewording; a longer help string adds noise for a cosmetic gain.
  - `[low]` `[patch]` Guide said `br/*` only — reworded to Brazilian games with a `br/mega-sena` example.
  - `[low]` `[patch]` Guide named a config input without a key — `config_locale` has no caller in `engine/`, so the guide now says that.
  - `[low]` `[patch]` R1-a had no direct test — added `test_resolve_locale_p4_locale_uses_normalize_locale` (spy on `normalize_locale`, whitespace and `zh-TW` cases).
  - `[low]` `[patch]` No CHANGELOG entry — added a `Changed` entry under `[Unreleased]`.

## Verification

**Commands:**
- `python3 -m pytest tests/test_i18n.py -q` -- expected: all old and new tests pass
- `python3 scripts/check_no_pii.py` -- expected: no hits

## Auto Run Result

Status: built

- Summary: `resolve_locale` normalizes `P4_LOCALE` with `normalize_locale`. `normalize_locale` takes an optional `default` (`None` marks an unsupported tag), so `P4_LOCALE=ja` is still skipped. Traditional Chinese tags return `zh_cn` and are documented. Order stays `--locale`, config, `P4_LOCALE`, game default, `LOTTERY_LOCALE`/`LANG`, `en`.
- Files changed:
  - `engine/i18n/__init__.py` — single normalization path, `default` parameter with typing overloads, docstrings.
  - `engine/cli/main.py` — `--locale` help text states the order of precedence.
  - `tests/test_i18n.py` — new tests for R1-a to R1-g on three games (file total 83 passing, was 42).
  - `docs/user_guides/i18n.md` — new CLI language guide (the guide did not exist before).
  - `docs/index.md`, `docs/README.md` — index row for the guide.
  - `CHANGELOG.md` — `Changed` entry.
- Review: pinned `quick`, one lens. 6 findings: 4 low and 1 medium patched, 1 low rejected (help text wording, cosmetic). 0 deferred.
- Follow-up review recommendation: false.
- Verification: `python3 -m pytest tests/test_i18n.py` — 83 passed. `python3 scripts/check_no_pii.py` — passed. `vale docs/user_guides/i18n.md` — 0 alerts. Other test files fail at collection because `duckdb`, `torch`, `astropy`, `xgboost` are not installed; the failure does not touch this change.
- Residual risks: the epic note asks whether `risk: medium` triggers the thorough review. This run used `review: quick` (pinned by the orchestrator), so the journal shows quick, not thorough. Raise 10.5 to `high` or change the policy value if the thorough review is wanted. `config_locale` has no caller in `engine/`; no CLI command reads a config key for it.
