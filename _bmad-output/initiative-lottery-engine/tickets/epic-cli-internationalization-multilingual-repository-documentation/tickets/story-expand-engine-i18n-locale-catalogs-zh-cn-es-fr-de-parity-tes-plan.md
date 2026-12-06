---
title: 'Expand engine/i18n Locale Catalogs (zh_cn, es, fr, de) & Parity Test Suite'
type: feature
ticket: '1'
created: '2026-12-06'
status: done
baseline_revision: '2aa5398b1c0b41d143d22d618471b023045352b5'
route: full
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

**Problem:** `engine/i18n` currently supports only `"en"` and `"pt_br"` in `SUPPORTED_LOCALES` and `engine/i18n/locales/`, leaving international users without Simplified Chinese (`zh_cn`), Spanish (`es`), French (`fr`), or German (`de`) translations.

**Approach:** Expand `SUPPORTED_LOCALES` and `normalize_locale()` in `engine/i18n/__init__.py` to support `zh_cn`, `es`, `fr`, and `de` alongside `en` and `pt_br`, ship complete translated YAML catalogs for all four new locales, and add a key/placeholder parity test suite in `tests/test_i18n.py`.

## Boundaries & Constraints

**Always:**
- `SUPPORTED_LOCALES` must equal `("en", "pt_br", "zh_cn", "es", "fr", "de")`.
- Every locale catalog in `engine/i18n/locales/` must preserve the exact nested key structure, 7-item `weekdays_short`/`weekdays_full` lists, and Python `.format()` placeholder names from `en.yaml`.
- Comply with the repository No-PII policy (only generic mock values such as `"1990-01-01"` or `"TREVO DA SORTE"`).

**Never:**
- Do not modify CLI global flag wiring (`--locale` / `P4_LOCALE`), `README.md`, or `README.zh-CN.md` (covered by later tickets in this epic).
- Do not alter `resolve_locale()` jurisdiction heuristics or existing `en` / `pt_br` translation keys.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R1 | Canonical & variant tag normalization | `"zh-CN"`, `"zh"`, `"zh_Hans"`, `"es-MX"`, `"fr-CA"`, `"de-AT"`, `"pt-BR"`, `"en-US"` | Maps to `"zh_cn"`, `"es"`, `"fr"`, `"de"`, `"pt_br"`, `"en"` | No error expected |
| R1 | Unknown or empty locale tag | `"unknown_lang"`, `"ja"`, `""`, `None` | Falls back to `DEFAULT_LOCALE` (`"en"`) | No error expected |
| R1 | Translation & formatting in new locales | `t("suggest.title", locale=loc)` and formatted keys (`suggest.lucky_clover_profile`, `variations.extension`) for `loc` in `("zh_cn", "es", "fr", "de")` | Returns localized string with interpolated placeholders | Missing key falls back to `"en"` then key string |
| R1 | Catalog parity validation | All 6 files in `engine/i18n/locales/` | Identical nested key trees, 7-element weekday lists, and identical `.format()` field names vs `en.yaml` | Pytest fails with diff of missing/extra keys or mismatched placeholders |

</intent-contract>

## Code Map

- `engine/i18n/__init__.py` -- `SUPPORTED_LOCALES` (line 18) and `normalize_locale()` (lines 26-35) normalize locale tags to canonical keys.
- `engine/i18n/locales/en.yaml` -- Reference English catalog (217 lines); defines all canonical keys, 7-element weekday lists, and `{placeholder}` fields.
- `engine/i18n/locales/pt_br.yaml` -- Existing Portuguese catalog (217 lines); reference for translation style and formatting.
- `tests/test_i18n.py` -- Unit tests for `normalize_locale`, `resolve_locale`, `t`, and `get_weekday_names`.

## Tasks & Acceptance

**Execution:**
- [x] `engine/i18n/__init__.py` -- Expand `SUPPORTED_LOCALES` to `("en", "pt_br", "zh_cn", "es", "fr", "de")` and update `normalize_locale()` to map language/region variants (`zh`/`zh_*` -> `zh_cn`, `es`/`es_*` -> `es`, `fr`/`fr_*` -> `fr`, `de`/`de_*` -> `de`, `pt`/`pt_*` -> `pt_br`, `en`/`en_*` -> `en`) with fallback to `DEFAULT_LOCALE` (`"en"`) -- Enables loading and normalizing all 6 locales.
- [x] `engine/i18n/locales/zh_cn.yaml` -- Create complete Simplified Chinese translation catalog matching every key, weekday list length, and format placeholder in `en.yaml` -- Ships `zh_cn` CLI translations.
- [x] `engine/i18n/locales/es.yaml` -- Create complete Spanish translation catalog matching every key, weekday list length, and format placeholder in `en.yaml` -- Ships `es` CLI translations.
- [x] `engine/i18n/locales/fr.yaml` -- Create complete French translation catalog matching every key, weekday list length, and format placeholder in `en.yaml` -- Ships `fr` CLI translations.
- [x] `engine/i18n/locales/de.yaml` -- Create complete German translation catalog matching every key, weekday list length, and format placeholder in `en.yaml` -- Ships `de` CLI translations.
- [x] `tests/test_i18n.py` -- Add normalization tests for all 6 locales and unknown tags, smoke translation/weekday tests for `zh_cn`/`es`/`fr`/`de`, and a catalog parity test verifying key-tree equality, 7-day weekday lists, and format-placeholder parity across all `SUPPORTED_LOCALES` -- Verifies `R1` and prevents catalog drift.

**Acceptance Criteria:**
- R1: WHEN `SUPPORTED_LOCALES` is inspected from `engine.i18n`, it shall equal `("en", "pt_br", "zh_cn", "es", "fr", "de")`.
- R1: WHEN `normalize_locale()` receives any regional or short tag for the six supported locales, it shall return its canonical key, and WHEN it receives an unknown or empty tag, it shall return `"en"`.
- R1: WHEN the i18n parity test suite runs, every catalog in `SUPPORTED_LOCALES` shall load valid YAML, contain the exact same nested key set and format placeholders as `en.yaml`, and provide 7 weekday names for both `weekdays_short` and `weekdays_full`.

## Implementation Notes

- Expanded `SUPPORTED_LOCALES` and `_LOCALE_PREFIX_MAP` in `engine/i18n/__init__.py` to normalize `en`, `pt_br`, `zh_cn`, `es`, `fr`, and `de` variants with fallback to `DEFAULT_LOCALE` (`"en"`).
- Added `zh_cn.yaml`, `es.yaml`, `fr.yaml`, and `de.yaml` under `engine/i18n/locales/` with full key and placeholder parity against `en.yaml`.
- Added normalization, smoke translation/weekday, and full catalog parity tests in `tests/test_i18n.py`.

## Plan Change Log

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 0 findings — high 0, medium 0, low 0, false 0, maybe-false 0
- findings: none

## Design Notes

- In `normalize_locale()`, match exact base codes or `<code>_*` prefixes (`clean == "zh" or clean.startswith("zh_")`) rather than bare `.startswith("zh")` so unrelated tags are not misclassified.
- For parity testing, use `string.Formatter().parse()` to extract placeholder field names from every string leaf in `en.yaml` and compare against each target locale, catching accidental translation of `{placeholder}` identifiers or dropped format specifiers.

## Verification

**Commands:**
- `uv run pytest tests/test_i18n.py` -- expected: all tests pass (0 failures).
- `python3 scripts/check_no_pii.py` -- expected: exits 0 with no PII findings.


## Auto Run Result

Status: built

- **Summary of implemented change:** Expanded `engine/i18n` to support `zh_cn`, `es`, `fr`, and `de` alongside `en` and `pt_br`, shipped complete translated YAML catalogs for all four new locales, and added normalization, smoke, and full catalog parity tests in `tests/test_i18n.py`.
- **Files changed:**
  - `engine/i18n/__init__.py` -- Expanded `SUPPORTED_LOCALES` to `("en", "pt_br", "zh_cn", "es", "fr", "de")` and updated `normalize_locale()` using `_LOCALE_PREFIX_MAP`.
  - `engine/i18n/locales/zh_cn.yaml` -- Added Simplified Chinese translation catalog matching `en.yaml` keys and placeholders.
  - `engine/i18n/locales/es.yaml` -- Added Spanish translation catalog matching `en.yaml` keys and placeholders.
  - `engine/i18n/locales/fr.yaml` -- Added French translation catalog matching `en.yaml` keys and placeholders.
  - `engine/i18n/locales/de.yaml` -- Added German translation catalog matching `en.yaml` keys and placeholders.
  - `tests/test_i18n.py` -- Added `test_supported_locales`, parameterized `test_normalize_locale`, `test_new_locales_smoke_translations_and_weekdays`, and `test_locale_catalogs_parity`.
- **Review findings breakdown:** 0 findings (0 patches applied, 0 deferred, 0 rejected).
- **Follow-up review recommendation:** `false` (patched counts: high 0, medium 0, low 0).
- **Verification performed:**
  - `uv run --frozen --no-sync pytest tests/test_i18n.py` -- 40 passed in 5.41s.
  - `python3 scripts/check_no_pii.py` -- exited 0 (`PII Guardrail Check PASSED`).
- **Residual risks:** None.
