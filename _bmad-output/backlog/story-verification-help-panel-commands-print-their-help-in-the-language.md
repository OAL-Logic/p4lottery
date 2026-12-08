---
type: story
title: "Verification help panel commands print their help in the language"
context: ["engine/cli/main.py", "engine/i18n/locales/en.yaml", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-primary-help-panel-commands-print-their-help-in-the-language.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Verification help panel commands print their help in the language

## Description

The 14 commands of the `✅ Verification & Tools` panel print their description and option help in the selected language. The mechanism story prints the screen chrome and the shared strings in that language, and the Primary panel story adds the first 19 commands. This story adds these 14 commands to the same catalogs and the same coverage guard.

## Requirements

- **REQ-01 — Descriptions:** WHEN a help screen of a Verification command renders, the CLI shall print the catalog description of that command.
- **REQ-02 — Option help:** WHEN a help screen lists an option or argument, the CLI shall print its catalog help text.
- **REQ-03 — Shared strings reused:** IF an option uses a string of the mechanism story, THEN the screen shall print that catalog text.
- **REQ-04 — Primary strings reused:** IF an option uses a string of the Primary panel story, THEN the screen shall print that catalog text.
- **REQ-05 — Notation kept:** Each translated text shall keep command names, option names, choice values, `YYYY-MM-DD`, `HH:MM`, `CSV`, `.md` and `unique_ids`.
- **REQ-06 — Choice values:** WHEN `session --help` and `property-tests --help` list a value, the text shall keep the literals `default`, `fast`, `statistical` and `all`.
- **REQ-07 — Entertainment label:** WHEN `signature --help` renders, the description shall say that the analysis is for entertainment.
- **REQ-08 — Marker brackets:** IF a translated text holds bracketed words, THEN each bracket shall render on screen and not vanish as Rich markup.
- **REQ-09 — Leading symbol:** WHERE a description starts with an emoji, each translation shall start with the same emoji sequence.
- **REQ-10 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, every help screen of this story shall use that language.
- **REQ-11 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, a Verification help screen shall print none of the inventory strings in English.
- **REQ-12 — English text kept:** WHERE the active language is `en`, each Verification help screen shall print the text that the decorators and docstrings hold today.
- **REQ-13 — Covered list:** The coverage guard shall list the 14 Verification commands.
- **REQ-14 — Guard failure:** IF a Verification command lacks a catalog text in a language, THEN the guard test shall fail and name the command and option.
- **REQ-15 — Behavior kept:** The CLI shall parse the same options, defaults and exit codes, and print the same command output, in every language.
- **REQ-16 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-17 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-18 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` and the guard test shall pass.

## Invariants & Boundaries

- Must not change: command names, option names, defaults, choice values, exit codes and command output. This story changes help screens only.
- Must not change: the English decorator text and docstrings. They stay the source of the `en` screen and of the drift guard.
- Must not change: the key scheme, the lookup and the guard of the mechanism story. This story only adds keys and covered commands.
- Must not add: a new key for a string that the mechanism story or the Primary panel story already translates.
- Must not change: the meaning of the `calendar` and `signature` texts. Each translation shall keep the label that the analysis is for entertainment or numerology, and shall claim no forecast.
- Out of scope: the `seed-audit --locale` help. The mechanism story owns it.
- Out of scope: the other four panels and the two nested groups. Later panel stories own them.
- Out of scope: the prose that the commands print when they run. The earlier output stories own it, including the `seed-audit` story.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02 | `--locale pt_br <command> --help` for each of the 14 commands, with `COLUMNS` wide | Description and option help hold the `pt_br` catalog text | Automated CliRunner test |
| REQ-03, REQ-04 | Read the new keys; render `seed-audit --help` and `check --help` | No new key for a shared or Primary string; both screens print the catalog text | Manual read, automated test |
| REQ-05, REQ-06 | Same runs in `pt_br` and `zh_cn` | Names, formats and the values `default`, `fast`, `statistical` and `all` unchanged | Automated test |
| REQ-07 | Read the five translations of the `signature` description | Each says entertainment | Manual read |
| REQ-08 | Render each translation that holds brackets through Rich | The plain text of the screen holds each bracket | Automated test |
| REQ-09 | Compare the first emoji sequence of each description in `en` and `pt_br` | Same sequence, including the joiner of `filter-assistant` | Automated test |
| REQ-10 | `P4_LOCALE=zh_cn`, no flag | The `validate --help` screen is in Chinese | Automated test |
| REQ-11 | Same runs in `pt_br` and `zh_cn` | No inventory string in English, except listed cognates | Automated test |
| REQ-12 | Same runs in `en` | Text equals decorators and docstrings | Automated test |
| REQ-13, REQ-14 | Guard test with one text removed from `fr` | The test fails and names the command and option | Negative test |
| REQ-15 | List name, flags, default and type of every option of the 14 commands from the click tree before and after the change; run `validate` and `signature` in `en` and `pt_br`, with the adapter stubbed | The two lists are equal; options, defaults, exit codes and output match | Automated test |
| REQ-16 to REQ-18 | `pytest tests/test_i18n.py` and the guard test | Parity, placeholder, English-text and guard tests pass | Automated test |

Verify: `./p4lottery --locale zh_cn check --help` and `./p4lottery --locale pt_br filter-funnel --help` print Chinese and Portuguese descriptions and option help, and `pytest tests/test_i18n.py` passes.

## References

- predecessor — _bmad-output/backlog/story-primary-help-panel-commands-print-their-help-in-the-language.md, Invariants & Boundaries (out of scope list)
- predecessor — _bmad-output/backlog/story-help-screens-print-in-the-language-through-one-render-time-mechanism.md, Notes (panel stories to follow)
- guide — docs/user_guides/i18n.md
- source — engine/cli/main.py, the commands with `rich_help_panel=PANEL_VERIFY`

## Notes

- Inventory, counted on 2026-12-07 with the click tree (44 new keys, each with 5 translations):
  - 14 command descriptions, all one line, from docstrings.
  - 45 option and argument usages, 37 distinct strings. 5 are shared strings of the mechanism story, and 2 come from the Primary panel story: `--wind-kmh` and `--pressure-hpa`. That leaves 30 new strings.
  - Options per command: `seed-audit` 6, `session` 6, `filter-funnel` 6, `ticket-grade` 4, `calendar` 4, `coverage-check` 4, `check` 3, `batch-grade` 3, `validate` 2, `signature-audit` 2, `ticket-backtest` 2, `signature` 1, `filter-assistant` 1, `property-tests` 1.
- Notation that stays: command and option names, `--weather-seed`, `--list-filters`, `--export-md`, choice values (`default | fast | statistical`, `all`), `YYYY-MM-DD`, `HH:MM`, `CSV`, `.md`, `unique_ids`, and the `(1-5)` and `(1-12)` ranges.
- Finding: three new strings end in `[Required]`: `Space or comma-separated numbers`, `Numbers to validate` and `Tickets as quoted space-separated strings`. A lowercase translation of the bracket would vanish, as the Primary panel story records.
- Finding: `session --strategies` shows `Strategy group: default | fast | statistical`, and its default value is `fast`. The word `default` is a literal value there. A translation of the word would give a wrong value. REQ-06 keeps it.
- Finding: six descriptions start with an emoji that carries a variation selector or a joiner: `✔️`, `✍️`, `🗺️`, `🕳️`, `⏮️` and `🧙‍♂️`. A translation that drops the invisible character changes the symbol. REQ-09 compares the full sequence.
- Finding: no existing test asserts the help text of these 14 commands, and `docs/reference` holds no copy of it.
- Pitfall: Rich wraps help text at the terminal width. Tests set `COLUMNS` wide enough, or compare text after the whitespace is collapsed.
- Pitfall: a screen test must not run the command. `--help` exits before the command body. The REQ-15 runs stub the adapter, because a real run can write to the tracked files `data/lottery.db` and `data/inspections/br_lotofacil/2026.json`.
- Decision: 2026-12-07, user. One story covers the whole panel. It is small: 44 keys.
- Decision: 2026-12-07, user. The story follows the Primary panel story. The wind and pressure strings come from it, and both stories add keys to the same six catalogs and the same covered list.
- Decision: 2026-12-07, user. Risk is `low`. The story adds text and no mechanism. Only `risk: high` starts the thorough review.
