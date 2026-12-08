---
type: story
title: "Betting help panel, part two: forecasts, advice and dispatch print their help in the language"
context: ["engine/cli/main.py", "engine/i18n/locales/en.yaml", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-betting-help-panel-part-one-wheels-portfolios-and-sizing-print-their-help-in-the-language.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Betting help panel, part two: forecasts, advice and dispatch print their help in the language

## Description

The last 14 commands of the `🎟️ Betting & Tactical Tools` panel print their description and option help in the selected language. They cover quick tickets, forecasts, advice, the esoteric and swarm tools, the materialization session and the dispatcher. Part one and four other panel stories add the other 83 commands. This story completes the panel in the same catalogs and the same coverage guard.

## Requirements

- **REQ-01 — Descriptions:** WHEN a help screen of a part-two command renders, the CLI shall print the catalog description of that command.
- **REQ-02 — Option help:** WHEN a help screen lists an option or argument, the CLI shall print its catalog help text.
- **REQ-03 — Shared strings reused:** IF an option uses a string of the mechanism story, THEN the screen shall print that catalog text.
- **REQ-04 — Earlier string reused:** IF an option uses the string of the Monitoring story, THEN the screen shall print that catalog text.
- **REQ-05 — No help text:** IF an option has no help text today, THEN its help line shall stay without text in every language.
- **REQ-06 — Notation kept:** Each translated text shall keep command names, option names, `YYYY-MM-DD`, `HH:MM`, `BRL`, `JSON`, `YAML`, `HTML5`, `WebAudio`, `Playwright`, `scikit-bio`, `GO`, `NO-GO` and `.md`.
- **REQ-07 — Choice values:** WHEN a help text lists values, it shall keep the literals of the persona, source, metric, strategy group and dispatch preset lists.
- **REQ-08 — Literal text:** WHEN a help text holds a command, a default or a code, it shall keep `lottery tune`, `omni --export`, `(default: 80.00)` and `br` as written.
- **REQ-09 — Feature names:** Each translated text shall keep `Party Mode`, `Story`, `Alpha Ticket` and `Consciousness Council` as written.
- **REQ-10 — No certainty claim:** WHEN a description speaks of a forecast, prediction, advice or resonance, the translation shall claim no certainty and no higher odds.
- **REQ-11 — Marker brackets:** IF a translated text holds bracketed words, THEN each bracket shall render on screen and not vanish as Rich markup.
- **REQ-12 — Leading symbols:** WHERE a description starts with emoji, each translation shall start with the same symbols, including selectors and joiners.
- **REQ-13 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, every help screen of this story shall use that language.
- **REQ-14 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, a part-two help screen shall print none of the inventory strings in English.
- **REQ-15 — English text kept:** WHERE the active language is `en`, each part-two help screen shall print the text that the decorators and docstrings hold today.
- **REQ-16 — Covered list:** The coverage guard shall list the 14 part-two commands, so that it covers all 29 Betting commands.
- **REQ-17 — Guard failure:** IF a part-two command lacks a catalog text in a language, THEN the guard test shall fail and name the command and option.
- **REQ-18 — Behavior kept:** The CLI shall parse the same options, defaults and exit codes, and print the same command output, in every language.
- **REQ-19 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-20 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-21 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` and the guard test shall pass.

## Invariants & Boundaries

- Must not change: command names, option names, defaults, choice values, exit codes and command output. This story changes help screens only.
- Must not change: the English decorator text and docstrings. They stay the source of the `en` screen and of the drift guard.
- Must not change: the key scheme, the lookup and the guard of the mechanism story. This story only adds keys and covered commands.
- Must not add: a new key for a string that the mechanism story or an earlier panel story already translates.
- Must not change: the dispatcher safeguards. The `dispatch` description says that the operator logs in and pays, and each translation shall keep that statement. The dispatcher stays assisted and never autonomous.
- Out of scope: the `--locale` help of `materialize` and `dispatch`. The mechanism story owns it.
- Out of scope: the Analytics panel and the nested groups. Later stories own them.
- Out of scope: the prose that the commands print when they run, such as the `dispatch --list` text. The output stories own it.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02 | `--locale pt_br <command> --help` for each of the 14 commands, with `COLUMNS` wide | Description and option help hold the `pt_br` catalog text | Automated CliRunner test |
| REQ-03, REQ-04 | Read the new keys; render `quick --help`, `next --help` and `oracle --help` | No new key for a shared or earlier string; the screens print the catalog text | Manual read, automated test |
| REQ-05 | `--locale pt_br forecast --help` | The `--quiet` line carries no help text | Automated test |
| REQ-06 to REQ-08 | Same runs in `pt_br` and `zh_cn` | Names, formats, the value lists, `lottery tune`, `omni --export`, `(default: 80.00)` and `br` unchanged | Automated test |
| REQ-09 | `--locale zh_cn party --help`, `story-teller --help`, `swarm --help` and `deliberate --help` | The feature names appear as written | Automated test |
| REQ-10 | Read the five translations of the `forecast`, `oracle`, `quick` and `resonance` descriptions | None claims certainty or higher odds | Manual read |
| REQ-11 | Render each translation that holds brackets through Rich | The plain text of the screen holds each bracket | Automated test |
| REQ-12 | Compare the leading symbols of each description in `en` and `pt_br` | Same sequence, including the selector of `deliberate` and the two symbols of `materialize` | Automated test |
| REQ-13 | `P4_LOCALE=zh_cn`, no flag | The `dispatch --help` screen is in Chinese | Automated test |
| REQ-14 | Same runs in `pt_br` and `zh_cn` | No inventory string in English, except listed cognates | Automated test |
| REQ-15 | Same runs in `en` | Text equals decorators and docstrings | Automated test |
| REQ-16, REQ-17 | Guard test with one text removed from `de`; the covered list read as a whole | The test fails and names the command and option; the list holds 29 Betting commands | Negative test |
| REQ-18 | List name, flags, default and type of every option of the 14 commands from the click tree before and after the change; run `dispatch --list` in `en` and `pt_br` | The two lists are equal; same output and exit code 0 | Automated test |
| REQ-18 | Read the `dispatch` description in the five translations | Each says that the operator logs in and pays | Manual read |
| REQ-19 to REQ-21 | `pytest tests/test_i18n.py` and the guard test | Parity, placeholder, English-text and guard tests pass | Automated test |

Verify: `./p4lottery --locale zh_cn forecast --help` and `./p4lottery --locale pt_br dispatch --help` print Chinese and Portuguese descriptions and option help, and `pytest tests/test_i18n.py` passes.

## References

- predecessor — _bmad-output/backlog/story-betting-help-panel-part-one-wheels-portfolios-and-sizing-print-their-help-in-the-language.md, Notes (split of the panel)
- predecessor — _bmad-output/backlog/story-help-screens-print-in-the-language-through-one-render-time-mechanism.md, Notes (panel stories to follow)
- guide — docs/user_guides/i18n.md
- source — engine/cli/main.py, the commands with `rich_help_panel=PANEL_BETTING`

## Notes

- Inventory, counted on 2026-12-07 with the click tree (67 new keys, each with 5 translations):
  - 14 command descriptions, all one line, from docstrings.
  - 70 option and argument usages, 60 distinct strings. 6 are shared strings of the mechanism story and 1 comes from the Monitoring story: `Strategy for scan layers`, used by `next`. That leaves 53 new strings.
  - Options with help, per command: `dispatch` 12, `forecast` 11, `quick` 6, `picks` 6, `materialize` 6, `suggest-swaps` 5, `next` 4, `deliberate` 4, `swarm` 4, `oracle` 3, `bio` 3, `resonance` 3, `story-teller` 2, `party` 1.
  - No non-shared string repeats inside the part, and none repeats from part one.
- Notation that stays: command and option names, value lists (`quant | mystic | degen`, `forecast | daily`, `jaccard`, `braycurtis`, `default | statistical | fast | esoteric`, `variacoes | enxuto4 | budget80 | omni | wheel`), `YYYY-MM-DD`, `HH:MM`, `BRL`, `JSON`, `YAML`, `HTML5`, `WebAudio`, `Playwright`, `scikit-bio`, `GO`, `NO-GO`, `.md`, `lottery tune`, `omni --export`, `(default: 80.00)` and `br`.
- Finding: the `picks --source` help reads `forecast | daily | (any)`. The code compares the option with the source that each log record holds, and an absent option keeps every record. `(any)` is a placeholder, not a value, so the translation may render it as a word. The two values stay.
- Finding: `forecast --quiet` has no help text, as `serve` in the System story. The guard skips it, and REQ-05 keeps it that way.
- Finding: `deliberate` starts with `⚖️`, a symbol plus a variation selector, and `materialize` starts with two symbols, `🥁✨`.
- Finding: the `materialize` description names a `Cardiac Coherence` step, and the catalog already translates that step in its run output. The story translates the description words and keeps the four feature names of REQ-09.
- Finding: `dispatch --list` prints the same text and exit code 0 in `en` and `pt_br`, checked on 2026-12-07 with no tracked file changed. It does not open a browser.
- Finding: `materialize` and `dispatch` define `-l` for `--locale`. The pre-scan of the mechanism story reads it as the language there, which is correct.
- Finding: no existing test asserts the help text of these 14 commands.
- Pitfall: Rich wraps help text at the terminal width. Tests set `COLUMNS` wide enough, or compare text after the whitespace is collapsed.
- Pitfall: a screen test must not run the command. `--help` exits before the command body. `dispatch` can open a browser unless `--list` or `--dry-run` is given, and `forecast`, `quick`, `picks` and `bio` load draws and can write to the tracked files `data/lottery.db` and `data/inspections/br_lotofacil/2026.json`.
- Decision: 2026-12-07, user. This story is part two of the Betting panel. It follows part one, because both add keys to the same six catalogs and the same covered list.
- Decision: 2026-12-07, user. The four feature names stay as written in every language, as in part one, because the commands print them in English.
- Decision: 2026-12-07, user. The `dispatch` safeguard statement is checked by manual read in this story.
- Decision: 2026-12-07, user. Risk is `low`. The story adds text and no mechanism. Only `risk: high` starts the thorough review.
