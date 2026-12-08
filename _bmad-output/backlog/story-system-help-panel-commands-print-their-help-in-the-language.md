---
type: story
title: "System help panel commands print their help in the language"
context: ["engine/cli/main.py", "engine/i18n/locales/en.yaml", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-monitoring-help-panel-commands-print-their-help-in-the-language.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# System help panel commands print their help in the language

## Description

The 23 commands of the `⚙️ System & Optimization` panel print their description and option help in the selected language. The mechanism story prints the screen chrome, the shared strings and the `profile` group. The Primary, Verification and Monitoring stories add 45 commands. This story adds these 23 commands to the same catalogs and the same coverage guard.

## Requirements

- **REQ-01 — Descriptions:** WHEN a help screen of a System command renders, the CLI shall print the catalog description of that command.
- **REQ-02 — Option help:** WHEN a help screen lists an option or argument, the CLI shall print its catalog help text.
- **REQ-03 — Shared strings reused:** IF an option uses a string of the mechanism story, THEN the screen shall print that catalog text.
- **REQ-04 — One key per string:** IF two System commands use the same help string, THEN both shall read one catalog key.
- **REQ-05 — No help text:** IF an option has no help text today, THEN its help line shall stay without text in every language.
- **REQ-06 — Notation kept:** Each translated text shall keep command names, option names, `YYYY-MM-DD`, `DuckDB`, `JSON`, `CSV`, `YAML`, `ISO`, `ID`, `.csv`, `.json`, `.txt`, `.dat` and `.md`.
- **REQ-07 — Choice values:** WHEN a help text lists values, it shall keep the literals of the metric, format, preset and `all` lists.
- **REQ-08 — Literal text:** WHEN a help text holds a path or a command, it shall keep `tuned/<lottery>.yaml` and `--strategies roster` as written.
- **REQ-09 — Marker brackets:** IF a translated text holds bracketed words, THEN each bracket shall render on screen and not vanish as Rich markup.
- **REQ-10 — Leading symbols:** WHERE a description starts with emoji, each translation shall start with the same symbols, including selectors and joiners.
- **REQ-11 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, every help screen of this story shall use that language.
- **REQ-12 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, a System help screen shall print none of the inventory strings in English.
- **REQ-13 — English text kept:** WHERE the active language is `en`, each System help screen shall print the text that the decorators and docstrings hold today.
- **REQ-14 — Covered list:** The coverage guard shall list the 23 System commands.
- **REQ-15 — Guard failure:** IF a System command lacks a catalog text in a language, THEN the guard test shall fail and name the command and option.
- **REQ-16 — Behavior kept:** The CLI shall parse the same options, defaults and exit codes, and print the same command output, in every language.
- **REQ-17 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-18 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-19 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` and the guard test shall pass.

## Invariants & Boundaries

- Must not change: command names, option names, defaults, choice values, exit codes and command output. This story changes help screens only.
- Must not change: the English decorator text and docstrings. They stay the source of the `en` screen and of the drift guard.
- Must not change: the key scheme, the lookup and the guard of the mechanism story. This story only adds keys and covered commands.
- Must not add: a new key for a string that an earlier help story already translates.
- Out of scope: the `profile` group and its five commands. The mechanism story owns them.
- Out of scope: the other two panels, Betting and Analytics. Later panel stories own them.
- Out of scope: the prose that the commands print when they run, such as the `CONFIG CHECK` and `DATA STATUS` screens. The output stories own it.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02 | `--locale pt_br <command> --help` for each of the 23 commands, with `COLUMNS` wide | Description and option help hold the `pt_br` catalog text | Automated CliRunner test |
| REQ-03, REQ-04 | Read the new keys; render `calibrate --help` and `tune --help` | No new key for a shared string; the repeated training-window and minimum-training lines read one key | Manual read, automated test |
| REQ-05 | `--locale pt_br serve --help` | The `--host`, `--port` and `--reload` lines carry no help text | Automated test |
| REQ-06, REQ-07 | Same runs in `pt_br` and `zh_cn` | Names, formats and the values of the metric, format, preset and `all` lists unchanged | Automated test |
| REQ-08 | `--locale zh_cn tune --help` and `select-strategies --help` | `tuned/<lottery>.yaml` and `--strategies roster` unchanged | Automated test |
| REQ-09 | Render each translation that holds brackets through Rich | The plain text of the screen holds each bracket | Automated test |
| REQ-10 | Compare the leading symbols of each description in `en` and `pt_br` | Same sequence, including `storage-consistency`, `data-status` and `tune` with two symbols | Automated test |
| REQ-11 | `P4_LOCALE=zh_cn`, no flag | The `record --help` screen is in Chinese | Automated test |
| REQ-12 | Same runs in `pt_br` and `zh_cn` | No inventory string in English, except listed cognates | Automated test |
| REQ-13 | Same runs in `en` | Text equals decorators and docstrings | Automated test |
| REQ-14, REQ-15 | Guard test with one text removed from `es` | The test fails and names the command and option | Negative test |
| REQ-16 | List name, flags, default and type of every option of the 23 commands from the click tree before and after the change; run `export <game> --format csv --console` with the adapter stubbed, and `daemon --interval abc`, in `en` and `pt_br` | The two lists are equal; same CSV output and same exit codes | Automated test |
| REQ-17 to REQ-19 | `pytest tests/test_i18n.py` and the guard test | Parity, placeholder, English-text and guard tests pass | Automated test |

Verify: `./p4lottery --locale zh_cn optimize --help` and `./p4lottery --locale pt_br record --help` print Chinese and Portuguese descriptions and option help, and `pytest tests/test_i18n.py` passes.

## References

- predecessor — _bmad-output/backlog/story-monitoring-help-panel-commands-print-their-help-in-the-language.md, Invariants & Boundaries (out of scope list)
- predecessor — _bmad-output/backlog/story-help-screens-print-in-the-language-through-one-render-time-mechanism.md, Notes (panel stories to follow)
- guide — docs/user_guides/i18n.md
- source — engine/cli/main.py, the commands with `rich_help_panel=PANEL_SYSTEM`

## Notes

- Inventory, counted on 2026-12-07 with the click tree (86 new keys, each with 5 translations):
  - 23 command descriptions, all one line, from docstrings. The panel also lists the `profile` group, which the mechanism story owns.
  - 86 option and argument usages, 70 distinct strings. 7 are shared strings of the mechanism story. That leaves 63 new strings.
  - Options with help, per command: `tune` 12, `select-strategies` 8, `calibrate` 7, `stress-test` 7, `optimize` 6, `prune` 6, `record` 6, `compare-strategies` 6, `compare-draws` 5, `daemon` 4, `export` 4, `import-drawings` 3, `compare-bets` 3, `odds` 2, `swarm-health` 2, `history` 2, `audit-data` 1, `storage-consistency` 1, `data-status` 1.
  - Three commands have no options: `games`, `daemon-status` and `config-check`. `serve` has three options and no help text for them.
  - Three non-shared strings appear twice: `Training window size (draws before each target)` in `calibrate` and `tune`, `Minimum training draws required; skip earlier targets` in the same two, and `Validate and preview only — do not write to storage` in `record` and `import-drawings`.
- Notation that stays: command and option names, value lists (`lift | hits | profit | roi | precision`, `lift | hits | capture`, `json | csv`, `flat | report`, `statistical|fast|default`, `all`), `tuned/<lottery>.yaml`, `--strategies roster`, `.csv`, `.json`, `.txt`, `.dat`, `.md`, `YYYY-MM-DD`, `DuckDB`, `FastAPI`, `REST API`, `AutoML`, `YAML`, `JSON`, `CSV`, `ISO`, `ID`, `Jaccard` and the ranges `0.0–1.0` and `max 1000`.
- Finding: the `serve` options `--host`, `--port` and `--reload` have no help text. The guard skips an option without text. REQ-05 keeps them that way, and a separate change can add text.
- Finding: the `export --format` help reads `json | csv`, which is notation only. Each translation equals the English text, so the English-text allowlist lists it as a cognate. The string keeps a key, so the drift guard still covers it.
- Finding: nine descriptions start with an emoji plus a variation selector: `odds`, `optimize`, `prune`, `select-strategies`, `storage-consistency`, `compare-draws`, `compare-strategies`, `compare-bets` and `tune`. Three descriptions start with two symbols: `storage-consistency`, `data-status` and `tune`. REQ-10 compares the whole sequence.
- Finding: the shared strings `Group: default | fast | statistical | esoteric | comma-list` and `Lottery name [Required], e.g. br/mega-sena` belong to the mechanism story, and they appear here. The word `default` in the first one is a literal value, as in the Verification story.
- Finding: no existing test asserts the help text of these 23 commands. Tests such as `test_config_check.py` and `test_data_status.py` check the run output only.
- Pitfall: Rich wraps help text at the terminal width. Tests set `COLUMNS` wide enough, or compare text after the whitespace is collapsed.
- Pitfall: a screen test must not run the command. `--help` exits before the command body, and `serve`, `daemon` and `swarm-health` start servers or workers. The REQ-16 run stubs the adapter, because a real `export` can write to the tracked files `data/lottery.db` and `data/inspections/br_lotofacil/2026.json`.
- Decision: 2026-12-07, user. One story covers the whole panel. It holds 86 keys.
- Decision: 2026-12-07, user. The story follows the Monitoring story, because all panel stories add keys to the same six catalogs and the same covered list.
- Decision: 2026-12-07, user. The pure-notation string `json | csv` keeps a key and a cognate entry, so the drift guard stays complete.
- Decision: 2026-12-07, user. Risk is `low`. The story adds text and no mechanism. Only `risk: high` starts the thorough review.
