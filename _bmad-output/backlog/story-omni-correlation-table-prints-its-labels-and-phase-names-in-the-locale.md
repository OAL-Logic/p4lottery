---
type: story
title: "Omni correlation table prints its labels and phase names in the language"
context: ["engine/cli/commands/omni.py", "engine/i18n/locales/en.yaml", "tests/test_omni_generator.py", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-detect-patterns-prints-celestial-and-metric-names-in-the-locale.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Omni correlation table prints its labels and phase names in the language

## Description

The 8-phase lunar table of `./p4lottery omni --correlation` prints its title, column headers and moon phase names in the selected language. It then matches the same table in `detect-patterns`, and a `pt_br` or `zh_cn` run shows no English in it.

## Requirements

- **REQ-01 — Table title:** WHEN `omni --correlation` renders the 8-phase table, the command shall print the catalog text for its title.
- **REQ-02 — Shared headers:** WHEN the table renders, the command shall print the catalog text that `detect-patterns` uses for the phase, mean-sum, odd-percent, primes and top-numbers headers.
- **REQ-03 — Draws header:** WHEN the table renders, the command shall print the catalog text for the draw-count header.
- **REQ-04 — Phase names:** WHEN a row prints a moon phase, the command shall print the catalog phase name that `detect-patterns` uses.
- **REQ-05 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, the table shall use that language.
- **REQ-06 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, the table shall print none of the inventory literals in English.
- **REQ-07 — English text kept:** WHERE the active language is `en`, the title and draw-count header shall equal the text that the command prints today.
- **REQ-08 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-09 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-10 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` shall pass.
- **REQ-11 — Data kept:** The table shall print the same rows, numbers, order and target marker in every language.
- **REQ-12 — Rest of omni kept:** The command shall print the context panel, ticket table, audit table and variation table as it does today.

## Invariants & Boundaries

- Must not change: the correlation analysis and its result. This story changes display text only.
- Must not change: the rest of the `omni` output. It holds more English prose and needs its own story.
- Known display change: three headers adopt the shared `detect-patterns` text. `Phase` becomes `Moon Phase`, `Odd %` becomes `Odd%`, and `Top Positive Z Numbers (Z-score / Lift%)` becomes `Top Positively Correlated Numbers (Z-score / Lift%)`.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 to REQ-05 | `omni <game> --correlation --locale pt_br`, with a stubbed correlation result of four rows and one target phase | Output holds the `pt_br` title, headers and phase names | Automated CliRunner test |
| REQ-05 | `P4_LOCALE=zh_cn`, no flag | The table is in Chinese | Automated test |
| REQ-06 | Same run with `pt_br` and `zh_cn` | Output holds no inventory literal in English, except listed cognates | Automated test |
| REQ-07 | Same run with `--locale en` | Title and draw-count header read as today | Automated test |
| REQ-08 to REQ-10 | `pytest tests/test_i18n.py` | Parity, placeholder and English-text tests pass | Automated test |
| REQ-11 | Same stub, `en` and `pt_br` | Rows, numbers, order and target marker match | Automated test |
| REQ-12 | `git diff` of `omni.py` | Only the correlation table block changed | Manual read |

Verify: `./p4lottery omni <game> --correlation --locale zh_cn` shows no English in the 8-phase table, and `pytest tests/test_i18n.py tests/test_omni_generator.py` passes.

## References

- predecessor — _bmad-output/backlog/story-detect-patterns-prints-celestial-and-metric-names-in-the-locale.md, Invariants & Boundaries (out of scope list)
- guide — docs/user_guides/i18n.md

## Notes

- Literal inventory: title `8-Phase Historical Lunar Correlation`; headers `Phase`, `Draws (n)`, `Mean Sum (d)`, `Odd %`, `Primes`, `Top Positive Z Numbers (Z-score / Lift%)`. Two new keys (title and draw count) with 5 translations each. The five other headers reuse the `detect-patterns` keys, and the phase names reuse the shared names that the predecessor adds.
- Notation that stays: `n`, `d`, `Z`, `Lift%`, the `★` target marker and the per-row `Z=` and percent format.
- Finding: the rest of `omni.py` still prints English in five places: the context panel, the ticket and audit table columns, the variation table title and columns, the error lines and the dispatch lines. The ticket table title and the variations heading already use the catalog. The context panel has matching `management.ctx_*` and `management.moon_*` keys already. A later story can cover them.
- Decision: 2026-12-07, user. Scope is the correlation table only. The rest of the `omni` output becomes a later story.
- Decision: 2026-12-07, user. The table reuses the shared `detect-patterns` header keys and accepts the three display changes.
- Decision: 2026-12-07, user. This story comes after the celestial-names story, because it needs the shared phase names.
