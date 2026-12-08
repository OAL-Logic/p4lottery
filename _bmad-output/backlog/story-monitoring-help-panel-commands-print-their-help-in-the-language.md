---
type: story
title: "Monitoring help panel commands print their help in the language"
context: ["engine/cli/main.py", "engine/i18n/locales/en.yaml", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-verification-help-panel-commands-print-their-help-in-the-language.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Monitoring help panel commands print their help in the language

## Description

The 12 commands of the `📓 Monitoring & Logs` panel print their description and option help in the selected language. The mechanism story prints the screen chrome, the shared strings and the `watchlist` group. The Primary and Verification stories add 33 commands. This story adds these 12 commands to the same catalogs and the same coverage guard.

## Requirements

- **REQ-01 — Descriptions:** WHEN a help screen of a Monitoring command renders, the CLI shall print the catalog description of that command.
- **REQ-02 — Option help:** WHEN a help screen lists an option or argument, the CLI shall print its catalog help text.
- **REQ-03 — Shared strings reused:** IF an option uses a string of the mechanism story, THEN the screen shall print that catalog text.
- **REQ-04 — One key per string:** IF two Monitoring commands use the same help string, THEN both shall read one catalog key.
- **REQ-05 — Notation kept:** Each translated text shall keep command names, option names, `YYYY-MM-DD`, `JSONL`, `CSV`, `TSV`, `JSON`, `YAML`, `.ics`, `.md` and `ID`.
- **REQ-06 — Choice values:** WHEN a help text lists values, it shall keep the literals of the persona, condition, format and log-type lists.
- **REQ-07 — Threshold formula:** WHEN `cold-streak-alert --help` renders, the threshold text shall keep `cold_streak`, `expected_gap`, `≥` and `×`.
- **REQ-08 — Quoted names:** WHEN `daily --help` renders, the narrative text shall keep `Daily Intelligence Narrative` and `Synapse Architect` as written.
- **REQ-09 — Marker brackets:** IF a translated text holds bracketed words, THEN each bracket shall render on screen and not vanish as Rich markup.
- **REQ-10 — Leading symbol:** WHERE a description starts with an emoji, each translation shall start with the same emoji sequence.
- **REQ-11 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, every help screen of this story shall use that language.
- **REQ-12 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, a Monitoring help screen shall print none of the inventory strings in English.
- **REQ-13 — English text kept:** WHERE the active language is `en`, each Monitoring help screen shall print the text that the decorators and docstrings hold today.
- **REQ-14 — Covered list:** The coverage guard shall list the 12 Monitoring commands.
- **REQ-15 — Guard failure:** IF a Monitoring command lacks a catalog text in a language, THEN the guard test shall fail and name the command and option.
- **REQ-16 — Behavior kept:** The CLI shall parse the same options, defaults and exit codes, and print the same command output, in every language.
- **REQ-17 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-18 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-19 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` and the guard test shall pass.

## Invariants & Boundaries

- Must not change: command names, option names, defaults, choice values, exit codes and command output. This story changes help screens only.
- Must not change: the English decorator text and docstrings. They stay the source of the `en` screen and of the drift guard.
- Must not change: the key scheme, the lookup and the guard of the mechanism story. This story only adds keys and covered commands.
- Must not add: a new key for a string that an earlier help story already translates.
- Out of scope: the `watchlist` group and its five commands. The mechanism story owns them.
- Out of scope: the other three panels and the `profile` group. Later panel stories and the mechanism story own them.
- Out of scope: the prose that the commands print when they run, such as the `Daily Intelligence Narrative` heading. The output stories own it.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02 | `--locale pt_br <command> --help` for each of the 12 commands, with `COLUMNS` wide | Description and option help hold the `pt_br` catalog text | Automated CliRunner test |
| REQ-03, REQ-04 | Read the new keys; render `alert --help` and `cold-streak-alert --help` | No new key for a shared string; the two `--export-md` lines read one key | Manual read, automated test |
| REQ-05, REQ-06 | Same runs in `pt_br` and `zh_cn` | Names, formats and the values of the persona, condition, format and log-type lists unchanged | Automated test |
| REQ-07, REQ-08 | `--locale zh_cn cold-streak-alert --help` and `daily --help` | Formula identifiers and quoted names unchanged | Automated test |
| REQ-09 | Render each translation that holds brackets through Rich | The plain text of the screen holds each bracket | Automated test |
| REQ-10 | Compare the first emoji sequence of each description in `en` and `pt_br` | Same sequence, including the selector of `calendar-export` and `watch` | Automated test |
| REQ-11 | `P4_LOCALE=zh_cn`, no flag | The `log --help` screen is in Chinese | Automated test |
| REQ-12 | Same runs in `pt_br` and `zh_cn` | No inventory string in English, except listed cognates | Automated test |
| REQ-13 | Same runs in `en` | Text equals decorators and docstrings | Automated test |
| REQ-14, REQ-15 | Guard test with one text removed from `de` | The test fails and names the command and option | Negative test |
| REQ-16 | List name, flags, default and type of every option of the 12 commands from the click tree before and after the change; run `log-view` on a fixture log and `calendar-export` with the adapter stubbed, in `en` and `pt_br` | The two lists are equal; options, defaults, exit codes and output match | Automated test |
| REQ-17 to REQ-19 | `pytest tests/test_i18n.py` and the guard test | Parity, placeholder, English-text and guard tests pass | Automated test |

Verify: `./p4lottery --locale zh_cn daily --help` and `./p4lottery --locale pt_br hitcheck --help` print Chinese and Portuguese descriptions and option help, and `pytest tests/test_i18n.py` passes.

## References

- predecessor — _bmad-output/backlog/story-verification-help-panel-commands-print-their-help-in-the-language.md, Invariants & Boundaries (out of scope list)
- predecessor — _bmad-output/backlog/story-help-screens-print-in-the-language-through-one-render-time-mechanism.md, Notes (panel stories to follow)
- guide — docs/user_guides/i18n.md
- source — engine/cli/main.py, the commands with `rich_help_panel=PANEL_MONITOR`

## Notes

- Inventory, counted on 2026-12-07 with the click tree (63 new keys, each with 5 translations):
  - 12 command descriptions, all one line, from docstrings. The panel also lists the `watchlist` group, which the mechanism story owns.
  - 60 option and argument usages, 53 distinct strings. 2 are shared strings of the mechanism story. That leaves 51 new strings.
  - Options per command: `daily` 8, `alert` 6, `regime-history` 6, `log` 6, `hitcheck` 6, `report` 5, `log-export` 5, `watch` 5, `cold-streak-alert` 4, `weekly` 3, `log-view` 3, `calendar-export` 3.
  - `alert` and `cold-streak-alert` share the string `Append alert report to this .md file`.
- Notation that stays: command and option names, `--export-md`, value lists (`quant | mystic | degen`, `go-strong | go | regime-shift | chi2-alarm | trend-drop | all`, `jsonl | csv | md`, `csv | tsv | json`, `draw-log | ticket-log | all`), `YYYY-MM-DD`, `JSONL`, `CSV`, `TSV`, `JSON`, `YAML`, `.ics`, `.md`, `EV`, `ID`, `JS` and the formula in `cold-streak-alert`.
- Finding: the `daily` help names `'Daily Intelligence Narrative'` and the `Synapse Architect` persona. The command prints the heading `Daily Intelligence Narrative` in English in every language, and no catalog holds it. REQ-08 keeps the names. If an output story translates the heading, the help can follow.
- Finding: no new string holds a bracket. The shared `[Required]` text stays in the mechanism story. REQ-09 stops a later translation from adding a lowercase bracket that Rich would drop.
- Finding: `calendar-export` (`🗓️`) and `watch` (`🛰️`) start with an emoji plus a variation selector. REQ-10 compares the full sequence.
- Finding: no existing test asserts the help text of these 12 commands. The page `docs/reference/dynamic-portal.html` holds its own prose about them and not the `--help` output.
- Finding: `engine/cli/commands/watch.py` holds a shorter description of `watch`. It never reaches a help screen. `p4lottery` shows the decorator text in `main.py`.
- Pitfall: Rich wraps help text at the terminal width. Tests set `COLUMNS` wide enough, or compare text after the whitespace is collapsed.
- Pitfall: a screen test must not run the command. `--help` exits before the command body, and `watch` starts a daemon. The REQ-16 runs stub the adapter, because a real `daily`, `log` or `hitcheck` run can write to the tracked files `data/lottery.db` and `data/inspections/br_lotofacil/2026.json`.
- Decision: 2026-12-07, user. One story covers the whole panel. It holds 63 keys.
- Decision: 2026-12-07, user. The story follows the Verification story, because all panel stories add keys to the same six catalogs and the same covered list.
- Decision: 2026-12-07, user. The quoted names in the `daily` help stay as they are in every language, because the command prints them in English.
- Decision: 2026-12-07, user. Risk is `low`. The story adds text and no mechanism. Only `risk: high` starts the thorough review.
