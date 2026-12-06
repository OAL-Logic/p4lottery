---
id: 6
type: story
title: "Translate untranslated `pt_br` strings and add a parity check for English text in translated catalogs"
parent: epic-cli-internationalization-multilingual-repository-documentation
covers: [R1]
okrs: []
invariants: []
context: ["engine/i18n/locales/pt_br.yaml", "engine/i18n/locales/en.yaml", "tests/test_i18n.py"]
after: []
refined: true
hitl: false
risk: low
---

<!-- Refined Story: follow-up to story 10.1. Requirement IDs cite epic R1. -->

# Translate untranslated `pt_br` strings and add a parity check for English text in translated catalogs

## Description

The `pt_br` catalog keeps English text in the `detect_patterns` view titles. The parity test checks keys and placeholders only, so it cannot see this. This story translates the strings and adds a check that finds long strings equal to English.

## Requirements

- **R1-a — Translated titles:** The `pt_br` catalog shall hold a Portuguese text for `detect_patterns.view1_title` to `view7_title`.
- **R1-b — Placeholders kept:** The `pt_br` view titles shall keep the same placeholders as `en` (for example `{count}` and `{date}`).
- **R1-c — English check:** WHEN `pytest` runs, the parity test shall fail for each non-English string of 20 characters or more that equals its `en` string.
- **R1-d — Allowlist:** WHERE a string is on the allowlist, the parity test shall accept it.
- **R1-e — Reason:** The allowlist shall give one reason for each entry (cognate, proper noun, or format string).
- **R1-f — Cognate:** The allowlist shall not need an entry for `fr` `detect_patterns.col_variation`, which has 17 characters and is below the limit.
- **R1-g — Stale entry:** IF an allowlist entry matches no equal string, THEN the parity test shall fail.
- **R1-h — Other catalogs:** WHEN the check finds an equal string in `zh_cn`, `es`, `fr` or `de`, the builder shall allowlist it with a reason or translate it.

## Invariants & Boundaries

- Must not change: catalog keys, placeholders, and the existing checks of `test_locale_catalogs_parity`.
- Must not change: `en.yaml`.
- Must not add new locales.
- Do not translate words that are exact technical names, such as `Pearson` and `Z_comp`. Allowlist or keep them inside the translated sentence.
- No personal data in any string or test fixture.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R1-a, R1-b | `pt_br` `detect_patterns.view1_title` to `view7_title` | differ from `en`; same placeholders | Automated test |
| R1-c | temporary copy of `pt_br` with one `en` string restored | the check fails and names the key | Negative test |
| R1-d, R1-e | allowlisted string | the check passes; each entry has a reason | Automated test |
| R1-f | `fr` `col_variation` | accepted without an entry | Automated test |
| R1-g | allowlist entry for a translated string | the check fails | Negative test |
| R1-h | all five non-English catalogs | no unlisted equal string of 20 characters or more | Automated test |

Verify: Run `pytest tests/test_i18n.py`. Restore one English string in `pt_br`. The test fails and names that key.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-cli-internationalization-multilingual-repository-documentation/epic-cli-internationalization-multilingual-repository-documentation.md, section Requirements
- evidence — merged story 10.1 (`d8b8bd2`)

## Notes

- Assumption: The limit is 20 characters. At 12 characters the check also flags `fr` `col_variation` (a cognate) and many short format strings. The builder may change the limit if the evidence says so.
- Assumption: At 20 characters, today's equal strings are the 7 `pt_br` view titles, `cli.prompt_choose` in every catalog, and a few in `pt_br`, `es` and `de` (`scan.cluster_detail`, `backtest.md_heading`, `report.md_ensemble`). The builder judges each one.
- Assumption: Portuguese wording follows the existing `pt_br` terms. A native speaker may review the titles later.
