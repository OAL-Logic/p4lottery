---
type: story
title: "Omni prints its context panel, tables, errors and status lines from the catalog"
context: ["engine/cli/commands/omni.py", "engine/i18n/locales/en.yaml", "tests/test_omni_generator.py", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-omni-correlation-table-prints-its-labels-and-phase-names-in-the-locale.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Omni prints its context panel, tables, errors and status lines from the catalog

## Description

`./p4lottery omni` prints its whole screen in the selected language: context panel, ticket table, audit table, variation table, errors and status lines. A `pt_br` or `zh_cn` run then shows no English prose, and the Portuguese-default games stop mixing two languages.

## Requirements

- **REQ-01 — Context labels:** WHEN `omni` prints the context panel, the command shall print the catalog text for each of its labels.
- **REQ-02 — Context phase name:** WHEN the context panel prints the moon phase, the command shall print the catalog phase name with its emoji.
- **REQ-03 — Ticket headers:** WHEN the ticket table renders, the command shall print the catalog text for its five column headers.
- **REQ-04 — Parity cell:** WHEN a ticket row prints its even and odd counts, the command shall use the catalog template for that cell.
- **REQ-05 — Audit headers:** WHEN the audit table renders, the command shall print the catalog text for its `Metric` and `Value` headers.
- **REQ-06 — Audit cells:** WHEN the audit table prints a count, guarantee or ticket-count cell, the command shall use the catalog template for that cell.
- **REQ-07 — Guarantee flag:** WHEN the audit table prints the guarantee flag, the command shall print the catalog text for yes or for partial coverage.
- **REQ-08 — Variation table:** WHEN `--variations` is set, the command shall print the catalog title and the four column headers of the variation table.
- **REQ-09 — Error lines:** IF the game is invalid, the data is unreadable or the wheel fails, THEN the command shall print the catalog error with the cause.
- **REQ-10 — Ingestion guide:** WHEN the ingestion guide prints, the command shall print the catalog panel title and the catalog cache-table line.
- **REQ-11 — Status lines:** WHEN `--playwright` or `--materialize` starts a step, the command shall print the catalog status line for that step.
- **REQ-12 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, every line of this story shall use that language.
- **REQ-13 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, the command shall print none of the inventory literals in English.
- **REQ-14 — English text kept:** WHERE the active language is `en`, each catalog text shall equal today's text, except the three known display changes.
- **REQ-15 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-16 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-17 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` shall pass.
- **REQ-18 — Data kept:** The command shall produce the same tickets, numbers, order, audit values and exit codes in every language.
- **REQ-19 — Files kept:** The `--export` file and the dispatch payload file shall be identical in every language.
- **REQ-20 — Other output kept:** The command shall leave the correlation table, the `--help` text and the docstring unchanged.

## Invariants & Boundaries

- Must not change: tickets, wheel, audit numbers, `--export` JSON and the payload that goes to the dispatcher. The payload `descricao` text is data, not display.
- Must not change: the 8-phase correlation table, which the predecessor owns.
- Known display change: the context label `Target Date/Time:` becomes the shared `Target Date:`. The time still shows in the value.
- Known display change: the variation table title takes the heading text above it, so `1 Ticket Per Dimension` becomes `1 Ticket per Dimension`.
- Known display change: the variation table header `Force / Variation` becomes the shared `Variation / Force`.
- Out of scope: Typer `--help` text and the command docstring. The help strings load before the language is known and need another mechanism. The `--locale` help still says `(en, pt_br)`, which is stale.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 to REQ-08, REQ-10 | `omni <game> --variations --locale pt_br`, with a small fixture history | Output holds the `pt_br` text of every new key | Automated test |
| REQ-11 | `--playwright` and `--materialize`, with dispatch and materialize stubbed | Output holds the translated status lines | Automated test |
| REQ-09 | Invalid game, unreadable data, forced wheel error | Translated error with the cause, exit code 1 | Negative test |
| REQ-12 | `P4_LOCALE=zh_cn`, no flag | The screen is in Chinese | Automated test |
| REQ-13 | Same runs with `pt_br` and `zh_cn` | Output holds no inventory literal in English, except listed cognates | Automated test |
| REQ-14 | Same run with `--locale en` | Text reads as today, except the three known changes | Automated test |
| REQ-15 to REQ-17 | `pytest tests/test_i18n.py` | Parity, placeholder and English-text tests pass | Automated test |
| REQ-18, REQ-19 | Runs in `en` and `pt_br` with `--export` | Tickets, audit values, exit codes and files match | Automated test |
| REQ-20 | `git diff` of `omni.py` | No change in the correlation block, help strings or docstring | Manual read |

Verify: `./p4lottery omni br/mega-sena --variations --locale zh_cn` shows no English prose, and `pytest tests/test_i18n.py tests/test_omni_generator.py` passes.

## References

- predecessor — _bmad-output/backlog/story-omni-correlation-table-prints-its-labels-and-phase-names-in-the-locale.md, Invariants & Boundaries
- guide — docs/user_guides/i18n.md

## Notes

- Literal inventory (about 21 new keys, each with 5 translations):
  - Ticket table: `Tkt #`, `Numbers`, `Evens / Odds`, `Mean S(n)`, and the cell template `{e}E / {o}O`. `Sum` reuses the shared key from the deep-views story.
  - Audit table: `Metric`, `Value`; cell templates `{n} numbers`, `Match {t} of {m}`, `{n} tickets`; flags `✅ YES` and `❌ NO (Partial Coverage)`.
  - Variation table: header `Score`. The title reuses `omni.variations_header`, and `Force / Variation` reuses `col_variation`.
  - Errors: `Invalid lottery game`, `Failed to access historical draw data`, `Wheel Generation Error`, each with the cause.
  - Ingestion guide: panel title `Ingestion Guide` and the `Cache Table` line.
  - Status lines: `Dispatching {file} (budget {budget})` and `Launching Materialization Session...`.
- Reused existing keys: the context panel labels and moon names reuse `management.ctx_*` and `management.moon_*`. Their text equals the omni literals, except `Target Date/Time:`.
- Notation that stays: `S(n)`, `E` and `O` inside the parity template only as the translated template decides, `SHA-256`, `DuckDB`, `draws` and `wheel_cache`.
- Finding: the default language of Brazilian games is `pt_br`. A plain `omni br/mega-sena` run today mixes Portuguese catalog text with English literals. The existing test accepts `Auditoria Combinatória de Cobertura` or `Coverage`, so it keeps passing.
- Decision: 2026-12-07, user. Scope is everything in `omni.py` that the predecessor leaves out, except the Typer help text and the docstring.
- Decision: 2026-12-07, user. The story reuses shared keys and accepts the three display changes, as the predecessor did.
- Decision: 2026-12-07, user. One story holds all 21 keys, because they share one file, one run and one test set.
