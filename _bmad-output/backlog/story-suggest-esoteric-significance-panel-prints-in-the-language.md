---
type: story
title: "Suggest esoteric significance panel prints in the language"
context: ["engine/cli/commands/suggest.py", "engine/cli/utils.py", "engine/i18n/locales/en.yaml", "tests/test_cli_suggest_weather_seed.py", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-seed-panels-and-astronomical-bulletin-print-ephemeris-text-in-the-language.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Suggest esoteric significance panel prints in the language

## Description

The panel of `./p4lottery suggest --esoteric-mode` prints its title, bucket line, verdict, disclaimer and warnings in the selected language. A `pt_br` or `zh_cn` run then shows the honest verdict, which says the test describes the past and does not forecast the draw, in that language.

## Requirements

- **REQ-01 — Panel title:** WHEN `suggest --esoteric-mode` prints the panel, the command shall print the catalog title with the literal `--esoteric-mode`.
- **REQ-02 — Bucket line:** WHEN the panel prints, the command shall print the catalog bucket line with the target date, lunar bucket, moon name and solar bucket.
- **REQ-03 — Solar bucket:** WHEN the panel prints the solar bucket, the command shall print the text that the `detect-patterns` overlay prints for it.
- **REQ-04 — No solar data:** IF the solar bucket is missing, THEN the command shall print the catalog not-available text.
- **REQ-05 — Matched draws:** WHEN the panel prints, the command shall print the catalog matched-draws line with the count.
- **REQ-06 — Significant verdict:** WHEN the p-value is below 0.05, the command shall print the catalog significant verdict.
- **REQ-07 — Not significant verdict:** WHEN the p-value is 0.05 or above, the command shall print the catalog not-significant verdict.
- **REQ-08 — Disclaimer:** WHEN the panel prints, the command shall print the catalog disclaimer that the test describes past data and does not forecast the draw.
- **REQ-09 — Skipped check:** IF the check has too few matching draws, THEN the command shall print the catalog skip warning with the translated reason and the minimum count.
- **REQ-10 — Missing reason:** IF a skipped check has no reason, THEN the command shall print the catalog text for an unknown reason.
- **REQ-11 — Failed check:** IF the check raises an error, THEN the command shall print the catalog warning with the cause.
- **REQ-12 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, every line of this story shall use that language.
- **REQ-13 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, the panel shall print none of the inventory literals in English.
- **REQ-14 — English text kept:** WHERE the active language is `en`, each catalog text shall equal the text that the command prints today.
- **REQ-15 — Statistics kept:** The panel shall print the same chi-squared value, p-value, matched count and buckets in every language.
- **REQ-16 — Result kept:** The significance helper shall return every existing key and value unchanged.
- **REQ-17 — Strategy kept:** The panel shall leave the selected strategy, the tickets and the seed identical in every language.
- **REQ-18 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-19 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-20 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` shall pass.
- **REQ-21 — Existing tests:** The tests in `tests/test_cli_suggest_weather_seed.py` shall pass with the language pinned to `en`.

## Invariants & Boundaries

- Must not change: the statistics and the helper result. `esoteric_significance` keeps its keys and English `reason` text. The print step may read an added reason code, and nothing else reads the helper.
- Must not change: the meaning of the disclaimer and of the verdicts. Each translation of the disclaimer shall say that the test describes the past dataset and does not forecast the next draw. The project forbids any claim of a statistical edge.
- Must not change: the moon name in the bucket line. The moon-name story wires it. This story only gives its template a slot.
- Must not change: the seed panel above it. The ephemeris story owns it.
- Out of scope: the `--esoteric-mode` and `--weather-seed` option help text and the Typer `--help` text.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 to REQ-08 | `suggest <game> --esoteric-mode --locale pt_br`, with `esoteric_significance` stubbed to a significant result, then to a not-significant one | Panel holds the `pt_br` text of every new key and the stub numbers | Automated CliRunner test |
| REQ-03, REQ-04 | Stub a solar bucket of `quiet (Kp<3)`, then `None` | The overlay text, then the not-available text | Automated test |
| REQ-09, REQ-10 | Stub a skipped result with the English reason, then without a reason | Translated skip warning with the minimum count, then the unknown text | Automated test |
| REQ-11 | Stub the helper to raise an error | Translated warning with the cause | Negative test |
| REQ-12 | `P4_LOCALE=zh_cn`, no flag | The panel is in Chinese | Automated test |
| REQ-13 | Same runs in `pt_br` and `zh_cn` | No inventory literal in English, except listed cognates | Automated test |
| REQ-14 | Same runs in `en` | Text reads as today | Automated test |
| REQ-15, REQ-17 | Same stub in `en` and `pt_br` | Numbers, buckets, strategy line, tickets and seed match | Automated test |
| REQ-16 | Call the helper before and after the change on three archetypes | Same keys and values | Automated test against saved output |
| REQ-08 | Read the five translations of the disclaimer | Each says past data and no forecast | Manual read |
| REQ-18 to REQ-21 | `pytest tests/test_i18n.py tests/test_cli_suggest_weather_seed.py` | Parity, placeholder, English-text and existing tests pass | Automated test |

Verify: `./p4lottery suggest <game> --esoteric-mode --locale zh_cn` prints the panel in Chinese with the disclaimer, and `pytest tests/test_i18n.py tests/test_cli_suggest_weather_seed.py` passes.

## References

- predecessor — _bmad-output/backlog/story-seed-panels-and-astronomical-bulletin-print-ephemeris-text-in-the-language.md, Invariants & Boundaries (out of scope list)
- predecessor — _bmad-output/backlog/story-commands-print-the-moon-phase-name-in-the-locale.md, REQ-06 (moon name in the bucket panel)
- predecessor — _bmad-output/backlog/story-detect-patterns-stability-and-overlay-section-prints-all-labels-from-the-locale-catalog.md, REQ-15 (solar bucket words)
- source — engine/cli/utils.py, `esoteric_significance`
- guide — docs/user_guides/i18n.md

## Notes

- Literal inventory (12 new keys, each with 5 translations):
  - Panel: title `🔭 Esoteric Significance Check (--esoteric-mode)`; bucket line `Target date ({date}) lunar bucket: {bucket} ({moon})   Solar bucket: {solar}`; `Matched historical draws in this bucket: {n}`; and the statistics line template `χ²={chi2}   p={p}   → {verdict}`.
  - Verdicts: `SIGNIFICANT (p<0.05)` and `not significant — consistent with random draws`.
  - Disclaimer: `Tests whether numbers historically drawn under this lunar bucket differ from the overall frequency distribution. This describes the past dataset — it does NOT forecast the next draw, and no result here changes which strategy is used below.`
  - Warnings: `⚠ Esoteric check skipped: {reason}`, the reason `insufficient matching historical draws for a meaningful test (need >= {min})`, the fallback `unknown`, and `⚠ Esoteric significance check failed: {cause}`.
  - Value: `n/a` for a missing solar bucket.
- Reused text, no new key: the solar bucket display text of the overlay story. The helper returns the label `quiet (Kp<3)`, `unsettled (Kp 3–5)` or `storm (Kp≥5)`, the same label that the overlay shows.
- Notation that stays: `--esoteric-mode`, `χ²`, `p`, `Q1 (0–20%)` to `Q5 (80–100%)`, `Kp` and the `p<0.05` threshold.
- Finding: the only reason text in the helper is `insufficient matching historical draws for a meaningful test (need >= 20)`. The print step needs a stable key, so the builder adds a reason code to the result next to the English `reason`. Nothing else calls the helper.
- Finding: the five tests in `tests/test_cli_suggest_weather_seed.py` pass today, with real `br/lotofacil` data and no tracked file changed. They assert the panel text `Esoteric Significance Check` and the word `significant`. They pass only because the panel prints in English in every language.
- Finding: the panel prints only when the check succeeds or skips. The `unknown` fallback has no reachable path today, since the helper sets a reason whenever it returns no statistic. The story keeps it as a guard.
- Pitfall: the existing tests run `suggest` on real data. New tests stub `esoteric_significance` at `engine.cli.utils`, so each branch has a fixed result and no tracked file changes.
- Decision: 2026-12-07, user. Scope is the whole panel and its two warnings, except the option help text.
- Decision: 2026-12-07, user. The solar bucket text comes from the overlay story, so this story needs no new words for it.
- Decision: 2026-12-07, user. The disclaimer meaning is checked by manual read in this story. Native-speaker review stays accepted residual risk.
- Decision: 2026-12-07, user. The story follows the ephemeris story, because both edit `suggest.py` and `tests/test_cli_suggest_weather_seed.py`.
