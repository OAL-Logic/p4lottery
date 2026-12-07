---
type: story
title: "News prints its panel, ingestion guide and results table in the language"
context: ["engine/cli/commands/news.py", "engine/i18n/locales/en.yaml", "tests/test_omni_generator.py", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-seed-panels-and-astronomical-bulletin-print-ephemeris-text-in-the-language.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# News prints its panel, ingestion guide and results table in the language

## Description

`./p4lottery news` prints its outer panel, ingestion guide and results table in the selected language. With the ephemeris story, a `pt_br` or `zh_cn` run then shows no English prose in the command, and the English guide matches the one in `omni`.

## Requirements

- **REQ-01 — Panel heading:** WHEN `news` prints its outer panel, the command shall print the catalog text for the bulletin heading.
- **REQ-02 — Portal line:** WHEN the outer panel prints, the command shall print the catalog portal-and-API line with both addresses.
- **REQ-03 — Guide title:** WHEN the ingestion guide prints, the command shall print the `omni` catalog title of the ingestion guide.
- **REQ-04 — Guide steps:** WHEN the guide prints, the command shall print the `omni` catalog text of steps 1 to 4 with the game name.
- **REQ-05 — Game placeholder:** IF no game argument is given, THEN the guide shall print `<game>` in its command lines.
- **REQ-06 — Storage line:** WHEN the guide prints step 5, the command shall print the catalog storage line with the database path.
- **REQ-07 — Table headers:** WHEN the results table renders, the command shall print the catalog text for its five column headers.
- **REQ-08 — Missing values:** IF a draw has no id or no date, THEN the command shall print the catalog text for not available.
- **REQ-09 — Jackpot fallback:** IF a game has no jackpot estimate, THEN the command shall print the catalog text to check the Caixa portal.
- **REQ-10 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, every line of this story shall use that language.
- **REQ-11 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, the command shall print none of the inventory literals in English.
- **REQ-12 — English text kept:** WHERE the active language is `en`, each catalog text shall equal today's text, except the known display changes.
- **REQ-13 — Data kept:** The command shall print the same rows, draw ids, dates, numbers, jackpot values, addresses and exit code in every language.
- **REQ-14 — Literals kept:** The guide shall print its command lines, paths and table names unchanged in every language.
- **REQ-15 — Bulletin kept:** The command shall leave the astronomical bulletin and its failure warning as the ephemeris story prints them.
- **REQ-16 — Omni kept:** The `omni` ingestion guide shall print the same text as before this story.
- **REQ-17 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-18 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-19 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` shall pass.

## Invariants & Boundaries

- Must not change: the draws, the numbers, the jackpot values and the `--locale` routing. The text of the jackpot values is data, not display.
- Must not change: the astronomical bulletin. The ephemeris story owns it.
- Must not change: the `omni` ingestion guide and its catalog text. This story only reads it.
- Known display change: the guide steps take the `omni` text. The bold step labels (`Download:`, `Staging:`, `Sync to DuckDB:`, `Live Auto-Sync:`) go away, step 2 also names `./data/drawings/`, and the step wording changes.
- Known display change: the column header `Drawn Numbers` becomes the shared `Winning Numbers`.
- Known display change: the fallback `Consulte Caixa`, which prints in Portuguese in every language today, becomes catalog text in the active language.
- Out of scope: the Typer `--help` text and the module docstring.
- Out of scope: the static jackpot values. They are not fetched data. See the Findings.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 to REQ-09 | `news br/mega-sena --locale pt_br`, with adapter and environment stubbed to return one draw | Output holds the `pt_br` text of every new and shared key | Automated CliRunner test |
| REQ-05 | `news --locale pt_br` with no game argument | Guide command lines hold `<game>` | Automated test |
| REQ-08, REQ-09 | Stub a draw without id and date, and a game without an estimate | Translated not-available text and translated portal hint | Automated test |
| REQ-10 | `P4_LOCALE=zh_cn`, no flag | The screen is in Chinese | Automated test |
| REQ-11 | Same runs in `pt_br` and `zh_cn` | Output holds no inventory literal in English, except listed cognates | Automated test |
| REQ-12 | Same run in `en` | Text reads as today, except the three known changes | Automated test |
| REQ-13, REQ-14 | Runs in `en` and `pt_br` | Rows, values, addresses, commands, paths and exit code match | Automated test |
| REQ-15 | `git diff` of `news.py` | No change in the bulletin block | Manual read |
| REQ-16 | `omni` ingestion guide in `en` and `pt_br`, before and after this story | Same text | Automated test |
| REQ-17 to REQ-19 | `pytest tests/test_i18n.py` | Parity, placeholder and English-text tests pass | Automated test |

Verify: the stubbed `news br/mega-sena --locale zh_cn` test shows the panel, guide and table in Chinese, and `pytest tests/test_i18n.py tests/test_omni_generator.py` passes.

## References

- predecessor — _bmad-output/backlog/story-seed-panels-and-astronomical-bulletin-print-ephemeris-text-in-the-language.md, Invariants & Boundaries (out of scope list)
- source — engine/i18n/locales/en.yaml, `omni.help_ingestion_*`
- guide — docs/user_guides/i18n.md

## Notes

- Literal inventory (about 7 new keys, each with 5 translations):
  - Outer panel: the heading `🏛️ LOTERIAS CAIXA — OFFICIAL BULLETIN & DRAW INTELLIGENCE`, and the line `Portal: {portal} | API: {api}`.
  - Guide: step 5 `Storage Status: DuckDB {path} (Tables: draws, wheel_cache)`.
  - Table: headers `Last Draw #` and `Estimated Jackpot`; text `N/A`; and the jackpot fallback.
- Reused keys, no new text: `omni.help_ingestion_title` and `omni.help_ingestion_step1` to `step4`; `odds.col_lottery`; `management.col_date`; `management.col_winning_numbers`; and the existing `news.panel_title`, `news.ingestion_guide` and `news.latest_results`.
- Notation that stays: `DuckDB`, `draws`, `wheel_cache`, `./data/history/`, `./p4lottery import-drawings`, `./p4lottery fetch`, `R$` and the portal and API addresses.
- Finding: the guide in `news` repeats the `omni` guide, which is already in six languages. Reuse removes the duplicate text and keeps one source for the instructions.
- Finding: the jackpot values are a fixed dictionary (`R$ 105.000.000,00`, `R$ 1.700.000,00`, `R$ 4.200.000,00`) under the header `Estimated Jackpot`. The command never fetches them, and their date is unknown. This is a data-quality defect and needs its own decision: fetch real values, or label them as samples.
- Finding: `news.next_draws` and `news.sync_active` exist in all six catalogs and no code calls them. The module docstring promises an upcoming-draw schedule that the code does not print. `sync_active` also claims `Status: Synced` without a check. The story leaves the keys as they are.
- Finding: the existing test `test_p4lottery_news_cli` starts the real launcher with the real adapter. It can fetch draws and write to the tracked files `data/lottery.db` and `data/inspections/br_lotofacil/2026.json`. The new tests stub the adapter in process instead.
- Finding: `news` falls back to `br/mega-sena` for language resolution when no game is given, so it prints `pt_br` by default.
- Pitfall: tests must stub `get_adapter` and `build_environmental_seed` in `engine.cli.commands.news`.
- Decision: 2026-12-07, user. Scope is everything in `news.py` that the ephemeris story leaves out, except the help text and the docstring.
- Decision: 2026-12-07, user. The guide reuses the `omni` text and accepts the three display changes.
- Decision: 2026-12-07, user. The static jackpot values stay as they are, and a separate decision covers them.
- Decision: 2026-12-07, user. The story follows the ephemeris story, because both edit `news.py`.
