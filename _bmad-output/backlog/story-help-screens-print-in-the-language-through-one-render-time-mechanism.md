---
type: story
title: "Help screens print in the language through one render-time mechanism"
context: ["engine/cli/main.py", "engine/i18n/__init__.py", "engine/i18n/locales/en.yaml", "tests/test_i18n.py", "tests/test_cli_menu_auto_hedge.py", "tests/test_cli_encoding.py", "docs/user_guides/i18n.md"]
after: []
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Help screens print in the language through one render-time mechanism

## Description

`./p4lottery --help` and every command help screen can print in the selected language. This story builds the mechanism, translates the root text, the help panels, the screen chrome and the 20 shared option strings, and proves it on the `watchlist` and `profile` commands. The panel stories then add the other commands.

## Requirements

- **REQ-01 — Render-time language:** WHEN a help screen renders, the CLI shall resolve the active language at that moment.
- **REQ-02 — Root flag:** WHERE `--locale` appears before the command name, the help screen of the root and of each command shall use it.
- **REQ-03 — Command flag:** WHERE a command defines `--locale` and the user passes it with `--help`, that help screen shall use it.
- **REQ-04 — Fallback order:** WHERE no flag is given, the help screen shall use config, `P4_LOCALE`, `LOTTERY_LOCALE` or `LANG`, then `en`.
- **REQ-05 — Short flag:** IF a command defines `-l` for another option, THEN the language lookup shall not read `-l` as the language.
- **REQ-06 — English fallback:** IF a help string has no catalog text in the active language, THEN the screen shall print the English decorator text.
- **REQ-07 — English text kept:** WHERE the active language is `en`, each help screen shall print the text that the decorators hold today, except the `--locale` help.
- **REQ-08 — No state leak:** Two help renders in different languages shall give the same result as two separate runs.
- **REQ-09 — Nested groups:** The `watchlist` and `profile` groups shall print translated help like the top-level commands.
- **REQ-10 — Panel names:** WHEN a help screen lists commands, the CLI shall print the catalog name of each help panel.
- **REQ-11 — Root text:** WHEN the root help renders, the CLI shall print the catalog text of the app help and the epilog.
- **REQ-12 — Typer chrome:** WHEN a help screen renders, the CLI shall print the catalog text for the `Arguments`, `Options` and `Commands` titles.
- **REQ-13 — Typer markers:** WHEN an option help shows a default or a required marker, the CLI shall print the catalog text of that marker.
- **REQ-14 — Command center:** WHEN `p4lottery help` renders, the CLI shall print the catalog text of its header, legend titles and tip line.
- **REQ-15 — Detailed manual:** WHEN `--detailed-help` renders, the CLI shall print the catalog text of its title, column headers and footer.
- **REQ-16 — Shared strings:** WHEN an option uses one of the 20 shared help strings, the screen shall print the catalog text of that string.
- **REQ-17 — Locale help:** The help text of every `--locale` option shall name the six languages and the precedence order.
- **REQ-18 — Pilot commands:** The ten `watchlist` and `profile` commands shall print their description and option help from the catalog.
- **REQ-19 — Coverage guard:** IF a covered command has a help string with no catalog text in a language, THEN the guard test shall fail and name both.
- **REQ-20 — Covered list:** The guard shall cover the root, the `help` command, the shared strings and the two pilot groups.
- **REQ-21 — Drift guard:** IF the `en` catalog text of a help string differs from its decorator text, THEN the guard test shall fail.
- **REQ-22 — Behavior kept:** The CLI shall parse the same options, defaults and exit codes, and print the same command output, in every language.
- **REQ-23 — Names kept:** The CLI shall keep command names, option names, choice values and metavars unchanged in every language.
- **REQ-24 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-25 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-26 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` and the existing help tests shall pass.

## Invariants & Boundaries

- Must not change: command names, option names, defaults, choice values, exit codes and command output. This story changes help screens only.
- Must not change: the English decorator text, except the `--locale` help. It stays the source of the `en` screen and the fallback. The documentation style policy for CLI help (ASD-STE100) applies to it.
- Known display change: the `--locale` help today reads `Language/locale (en, pt_br)` in six places and `Language/locale for outputs (e.g. 'en', 'pt_br')` in one. It now names `en`, `pt_br`, `zh_cn`, `es`, `fr` and `de` and the order `--locale`, config, `P4_LOCALE`, game default, `LOTTERY_LOCALE` or `LANG`.
- Known interim state: after this story, a help screen mixes languages. Strings in the catalog print in the active language. All other strings print in English, until the panel stories land.
- Out of scope: the description and option help of the other commands. The panel stories own them: 19 Primary, 60 Analytics, 29 Betting, 23 System, 14 Verification and 12 Monitoring commands.
- Out of scope: click's parse-error messages, such as `No such option`. They print before any command runs.
- Out of scope: strategy and tier names in the legend. They are identifiers.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02 | `--locale pt_br watchlist --help` and `--locale pt_br --help`, with a wide terminal | Both screens hold the `pt_br` text of the covered strings | Automated CliRunner test |
| REQ-03 | `news --help --locale pt_br` | The `news` help screen holds the `pt_br` text of the `--locale` help | Automated test |
| REQ-04 | `P4_LOCALE=zh_cn`, no flag | The root help is in Chinese | Automated test |
| REQ-05 | `observatory --help -l pt_br`, where `-l` means `--lenses` | The screen stays in the fallback language | Negative test |
| REQ-06 | Remove one catalog text in `pt_br` | The screen prints the English text for that string | Automated test |
| REQ-07 | Same screens with `--locale en` | Text equals the decorators, except the `--locale` help | Automated test |
| REQ-08 | Render `pt_br`, then `en`, in one process | The `en` screen equals a fresh `en` run | Automated test |
| REQ-09, REQ-18 | `--locale pt_br watchlist add --help` and `profile --help` | Translated description and option help | Automated test |
| REQ-10 to REQ-15 | `--locale pt_br --help`, `--locale pt_br help`, `--locale pt_br --detailed-help` | Panel names, root text, titles, markers, command-center and manual text in `pt_br` | Automated test |
| REQ-16 | `--help` of three commands that use shared strings | The shared strings are in `pt_br` | Automated test |
| REQ-17 | Read the `--locale` help in `en` | It names six languages and the order | Automated test |
| REQ-19 to REQ-21 | Guard test with a missing text, and with an edited decorator | The test fails and names the command and option | Negative test |
| REQ-22, REQ-23 | `git diff` of command signatures; a command run in `en` and `pt_br` | Names, defaults and output unchanged | Manual read, automated test |
| REQ-24 to REQ-26 | `pytest tests/test_i18n.py tests/test_cli_menu_auto_hedge.py tests/test_cli_encoding.py` | Parity, placeholder, English-text and help tests pass | Automated test |

Verify: `./p4lottery --locale zh_cn help` and `./p4lottery --locale zh_cn watchlist --help` print Chinese text for the covered strings, and `pytest tests/test_i18n.py tests/test_cli_menu_auto_hedge.py tests/test_cli_encoding.py` passes.

## References

- decision — docs/adr/0010-root-locale-flag-propagates-through-a-module-override.md
- guide — docs/user_guides/i18n.md
- source — engine/cli/main.py, `_get_help_panel`, `_print_detailed_help` and `main_callback`
- source — typer.rich_utils, the panel-title and marker constants

## Notes

- Finding: reproduced 2026-12-07 on typer 0.24.2 and click 8.3.3 with a small test app. `--locale X <command> --help` renders after the root callback, so the language is known. `--help` on the root and `<command> --locale X --help` render before any callback, so they need a pre-scan of the arguments.
- Finding: `-l` means another option in nine commands: `--lenses`, `--lottery` twice, `--log`, `--last-draw`, `--long` twice, `--lotteries` and `--limit`. A pre-scan that reads every `-l` as the language would misread them. Seven commands and the root define `--locale -l`.
- Finding: `main.py` holds 756 help strings, 575 of them distinct, and 169 command descriptions. Twenty strings occur three or more times and cover 166 usages. Four `Lottery name` variants cover 103 usages. The command modules repeat 682 more `help=` strings in their own standalone apps. `p4lottery` imports only their functions and never shows those strings.
- Finding: Typer keeps the panel titles, `[default: …]`, `[required]` and `[env var: …]` as module constants in `typer.rich_utils`. The `Usage:` label and the text `Show this message and exit.` come from Typer and click code. The builder replaces them only through a public hook. If no hook exists, the builder records them as an accepted limit.
- Finding: the command center and the manual build their text from the click objects, so they show translated text without extra work. Their own chrome is English: the header, the tagline, the legend titles, the tip line, the manual title and subtitle, `No description available.`, the column headers `Parameter`, `Type`, `Required` and `Description`, `Yes`, `No`, `Examples:` and the footer.
- Design constraint: the story keeps the English decorators as the source. The catalog holds keys derived from the command and option names, with one shared key for each of the 20 repeated strings. The `en` catalog holds a copy, and REQ-21 stops the copy from drifting. The builder may use a subclass of the Typer classes or a walk over the click tree. Either must satisfy REQ-08.
- Literal inventory (about 70 new keys, each with 5 translations): 6 panel names; 2 root texts; 6 Typer chrome and marker texts; 5 command-center texts; 11 manual texts; 20 shared option strings; 1 `--locale` help; 10 pilot descriptions; 10 pilot option strings.
- Panel stories to follow, in this order (commands, distinct option strings):
  - Primary (19, 107), Verification (14, 37) and Monitoring (12, 53).
  - System (23, 70) and Betting (29, 129), the latter in two parts.
  - Analytics (60, 204), in three parts.
- Pitfall: Rich wraps help text at the terminal width. Tests set `COLUMNS` wide enough, or they compare unwrapped text.
- Pitfall: Rich reads `[word]` as a style tag when the word starts with a lowercase letter, and drops the text. A translation such as `[obligatorio]` vanishes from the screen. The new tests render each translation through Rich and check the brackets.
- Pitfall: help text changes `--help` output for 169 commands. The covered list keeps the guard honest while the panel stories grow it.
- Decision: 2026-12-07, user. The English decorators stay the source, and the catalogs carry the translations by key.
- Decision: 2026-12-07, user. The guard fails only for covered commands. Uncovered commands fall back to English until their panel story lands.
- Decision: 2026-12-07, user. The work splits into this story and one story per panel batch. The mechanism story goes first.
- Decision: 2026-12-07, user. Risk is `medium`, because the mechanism touches every help screen. Only `risk: high` starts the thorough review.
