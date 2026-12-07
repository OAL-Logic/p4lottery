---
type: story
title: "Detect-patterns deep views print all labels from the language catalog"
context: ["engine/cli/commands/detect_patterns.py", "engine/i18n/locales/en.yaml", "tests/test_i18n.py", "tests/test_cli_commands_smoke.py", "docs/user_guides/i18n.md"]
after: ["story-detect-patterns-views-3-to-5-print-their-titles-from-the-locale-catalog.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Detect-patterns deep views print all labels from the language catalog

## Description

The deep correlation views of `./p4lottery detect-patterns` print their column headers, summary lines and skip warning in the selected language. The six catalogs gain the missing keys, so a `pt_br` or `zh_cn` run shows no English labels in these views.

## Requirements

- **REQ-01 — Target marker:** WHEN view 1 marks the target moon phase, the command shall print the catalog text for `(TARGET)`.
- **REQ-02 — View 2 headers:** WHEN view 2 renders, the command shall print the catalog text for its four column headers `Ticket Sum`, `Odd Parity`, `Prime Count` and `Spread`.
- **REQ-03 — View 3 headers:** WHEN view 3 renders, the command shall print the catalog text for its dimension header and its top-numbers header.
- **REQ-04 — Ranking line:** WHEN the composite ranking panel renders, the command shall print the catalog text for its `Top 12 Composite…` lead line.
- **REQ-05 — Twin table headers:** WHEN the twin-moments table renders, the command shall print the catalog text for its `Draw`, `Date`, `Sun Lon` and numbers headers.
- **REQ-06 — Moon phase header reuse:** WHEN the twin-moments table renders, the command shall print the existing `col_moon_phase` text for its moon phase header.
- **REQ-07 — Twin summary lines:** WHEN the twin-moments view renders, the command shall print catalog text for its frequent-numbers, co-occurring-pairs and structural-envelope lines.
- **REQ-08 — Sum header:** WHEN the twin table or view 7 renders, the command shall print one shared catalog text for the `Sum` header.
- **REQ-09 — Skip warning:** IF the deep views fail with an error, THEN the command shall print the catalog warning text with the error message.
- **REQ-10 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, the deep views shall print none of the inventory literals in English.
- **REQ-11 — English text kept:** WHERE the active language is `en`, each catalog text shall equal the literal that the command prints today.
- **REQ-12 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-13 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-14 — Notation kept:** The command shall keep the statistical symbols and abbreviations of the inventory notes unchanged in every language.
- **REQ-15 — Output data kept:** The command shall print the same numbers, rankings and `--export-md` content in every language.
- **REQ-16 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` shall pass.

## Invariants & Boundaries

- Must not change: titles of views 1 to 7, which the prior story wires. This story starts after it.
- Must not change: the pipeline in `engine/modules/esoteric_pipeline.py`, including regime labels, phase names, tide, season and weekday words.
- Must not change: the stability and overlay section of the command (rolling windows, chi-squared line, node table, convergence summary). It prints about 20 more English strings and is its own story.
- Must not change: JSON output and `--export-md` content.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 to REQ-09 | A stubbed correlation result that fills every branch, run with `--locale pt_br` | Output holds the `pt_br` text of every new key | Automated CliRunner test |
| REQ-10 | Same run with `pt_br` and `zh_cn` | Output holds no inventory literal in English, except listed cognates | Automated test |
| REQ-11 | Same run with `--locale en` | Output holds each inventory literal as printed today | Automated test |
| REQ-09 | The stub raises an error | Output holds the translated warning and the error message | Negative test |
| REQ-12, REQ-13, REQ-16 | `pytest tests/test_i18n.py` | Parity, placeholder and English-text tests pass | Automated test |
| REQ-14, REQ-15 | `git diff` of the command | Symbol strings and data expressions unchanged | Manual read |

Verify: `./p4lottery detect-patterns <game> --target-date <date> --locale zh_cn` shows no English column header in views 2 to 7, and `pytest tests/test_i18n.py tests/test_cli_commands_smoke.py` passes.

## References

- predecessor — _bmad-output/backlog/story-detect-patterns-views-3-to-5-print-their-titles-from-the-locale-catalog.md, Invariants & Boundaries (out of scope list)
- deferred work — _bmad-output/initiative-lottery-engine/deferred-work.md, DW-32
- guide — docs/user_guides/i18n.md

## Notes

- Literal inventory (about 19 strings, each with 5 translations): `(TARGET)`; `Ticket Sum`, `Odd Parity`, `Prime Count`, `Spread`; `Target Regime Dimension`, `Top Correlated Numbers in Past Periods (Z-score / Lift%)`; `Top 12 Composite Multi-Metric Correlated Numbers:`; `Draw`, `Date`, `Sun Lon`, `Winning Numbers Drawn in Twin Period`; `Sum`; `Most Frequent Numbers in Twin Orbital+Lunar Periods:`; `Top Co-Occurring Pairs in Twin Periods:`; `Twin Structural Sweet-Spot:` with its `Sum IQR`, `Median`, `Mean Odds`, `Mean Primes`, `Mean Spread` labels (one key with placeholders keeps word order free); `Deep lunar/metric correlation view skipped:`.
- Inventory notes, notation that stays: `n`, `χ² (p-val)`, `Z`, `Zc`, `Lift%`, `Lun`, `Orb`, `Tide`, `H`, `J`, `Ψ`, `Tun`, `Lag`, `r=`, `p=`, `λ`.
- Decision: 2026-12-07, user. Scope is the labels in the deep view block of `detect_patterns.py` only. The overlay section and the pipeline labels become later stories.
- Decision: 2026-12-07, user. The notation in the inventory notes stays untranslated.
- Decision: 2026-12-07, user. One story holds all 19 strings, because they share one file and one test set.
