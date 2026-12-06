---
title: 'Translate untranslated pt_br strings and add an English-text parity check'
type: feature
ticket: '6'
created: '2026-12-06'
status: done
baseline_revision: '90dc9ffa385d50d4d3b1046017af6986be8cd444'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context: ["engine/i18n/locales/pt_br.yaml", "engine/i18n/locales/en.yaml", "tests/test_i18n.py"]
warnings: []
deferred:
  - summary: >-
      detect_patterns.py prints hardcoded English for views 3 and 4 and never uses the catalog titles view3 to view5.
    evidence: |-
      engine/cli/commands/detect_patterns.py:434 and :465 use f-strings with English text. Only view1, view2, view6 and view7 call t(). The hardcoded text also differs from the catalog text. This predates the change. Fixing it is code wiring, outside this catalog-only story.
    location: >-
      engine/cli/commands/detect_patterns.py:434
    severity: medium
---

<intent-contract>

## Intent

**Traces:** R1 (R1-a to R1-h)

**Problem:** `pt_br` keeps English text in `detect_patterns.view1_title` to `view7_title`. The parity test checks keys and placeholders only, so it cannot see English text left in a translated catalog.

**Approach:** Translate the seven titles, keeping placeholders. Add a test that fails for each non-English string of 20 characters or more that equals its `en` string, with a reasoned allowlist and a stale-entry check.

</intent-contract>

## Implementation Notes

Oneshot: about 80 lines (7 YAML lines, one test block). Evidence at 20 characters: 7 `pt_br` titles, plus format strings `cli.prompt_choose` (all five catalogs), `scan.cluster_detail` (`pt_br`, `de`), `backtest.md_heading` (`pt_br`, `es`, `de`). `report.md_ensemble` equals `en` in `de` only ("Ensemble" is a German cognate). `fr` `col_variation` has 17 characters, so it needs no entry.

## Verification

**Commands:**
- `python3 -m pytest tests/test_i18n.py -q` -- expected: all pass
- `python3 scripts/check_no_pii.py` -- expected: no hits

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 5 findings — high 0, medium 1, low 3, false 1, maybe-false 0
- findings:
  - `[medium]` `[defer]` views 3 to 5 are hardcoded English in detect_patterns.py — pre-existing; the story translates the catalog only; recorded in `deferred`.
  - `[low]` `[patch]` allowlist reason not limited to the three kinds of R1-e — the test now requires a reason that starts with `cognate:`, `proper noun:` or `format string:`.
  - `[low]` `[patch]` `backtest.md_heading` labelled "proper noun" although it is a format string — relabelled `format string:`.
  - `[low]` `[patch]` cognate test loaded the catalogs twice and did not check equality with en — loads once and asserts `fr` equals `en`.
  - `[false]` `[reject]` `_equal_english_strings` silent for keys missing in en — `test_locale_catalogs_parity` already fails on missing or extra keys.


## Auto Run Result

Status: built

- Summary: Repair pass. The plan frontmatter `ticket` named the story file stem; verification expected the ticket id `6`. Set `ticket: '6'`. Code and tests from commit 8aa268a are unchanged: `pt_br` `detect_patterns.view1_title` to `view7_title` translated, and the English-text parity check with a reasoned allowlist.
- Files changed: this plan file only (frontmatter `ticket`).
- Follow-up review recommended: false.
- Verification: `python3 -m pytest tests/test_i18n.py -q` gives 89 passed. `python3 scripts/check_no_pii.py` passed.
- Residual risks: A native speaker should review the Portuguese titles. See `deferred` for views 3 and 4 hardcoded in code.
