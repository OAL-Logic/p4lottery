---
type: story
title: "Primary help panel commands print their help in the language"
context: ["engine/cli/main.py", "engine/i18n/locales/en.yaml", "tests/test_i18n.py", "tests/test_cli_menu_auto_hedge.py", "docs/user_guides/i18n.md"]
after: ["story-help-screens-print-in-the-language-through-one-render-time-mechanism.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Primary help panel commands print their help in the language

## Description

The 19 commands of the `⭐ Primary Golden Path` panel print their description and option help in the selected language. The mechanism story already prints the screen chrome and the shared strings in that language. This story adds the text of these commands and puts them under the coverage guard.

## Requirements

- **REQ-01 — Descriptions:** WHEN a help screen of a Primary command renders, the CLI shall print the catalog description of that command.
- **REQ-02 — Option help:** WHEN a help screen lists an option or argument, the CLI shall print its catalog help text.
- **REQ-03 — Shared strings reused:** IF an option uses a string of the mechanism story, THEN the screen shall print that catalog text.
- **REQ-04 — One key per string:** IF two Primary commands use the same help string, THEN both shall read one catalog key.
- **REQ-05 — Strategy list:** WHEN `suggest --help` renders in any language, the strategy list shall keep its line breaks, column alignment and strategy names.
- **REQ-06 — Singularity text:** WHEN `singularity --help` renders, the description shall keep its two paragraphs and the literal command `lottery daily --matrix --narrative`.
- **REQ-07 — Notation kept:** Each translated text shall keep command names, option names, strategy names, choice values and formats such as `YYYY-MM-DD` and `HH:MM`.
- **REQ-08 — Default values kept:** The `omni` help text shall show `50.00`, `80.00` and the date and time defaults, as the decorators state them, in every language.
- **REQ-09 — Variation names kept:** The `--variations` help text shall list the five names `Celeste`, `Magnética`, `Quântica`, `Atrasão` and `Síntese` in every language.
- **REQ-10 — Marker brackets:** IF a translated text holds bracketed words, THEN each bracket shall render on screen and not vanish as Rich markup.
- **REQ-11 — Leading symbol:** WHERE a description starts with an emoji, each translation shall start with the same emoji.
- **REQ-12 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, every help screen of this story shall use that language.
- **REQ-13 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, a Primary help screen shall print none of the inventory strings in English.
- **REQ-14 — English text kept:** WHERE the active language is `en`, each Primary help screen shall print the text that the decorators and docstrings hold today.
- **REQ-15 — Covered list:** The coverage guard shall list the 19 Primary commands.
- **REQ-16 — Guard failure:** IF a Primary command lacks a catalog text in a language, THEN the guard test shall fail and name the command and option.
- **REQ-17 — Behavior kept:** The CLI shall parse the same options, defaults and exit codes, and print the same command output, in every language.
- **REQ-18 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-19 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-20 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` and the existing help tests shall pass.
- **REQ-21 — Existing help test:** The test `test_cli_menu_help` shall pass with the language pinned to `en`.

## Invariants & Boundaries

- Must not change: command names, option names, defaults, choice values, exit codes and command output. This story changes help screens only.
- Must not change: the English decorator text and docstrings. They stay the source of the `en` screen and of the drift guard.
- Must not change: the key scheme, the lookup and the guard of the mechanism story. This story only adds keys and covered commands.
- Must not add: a new key for a string that the mechanism story already translates.
- Must not change: the default values in the `omni` help text. The date and time defaults are stale today, and the omni and dispatch defaults story changes them. See the Findings.
- Out of scope: the `--locale` help of `suggest`, `omni` and `news`. The mechanism story owns it.
- Out of scope: the other five panels and the two nested groups. Later panel stories own them.
- Out of scope: the prose that the commands print when they run. The earlier output stories own it.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02 | `--locale pt_br <command> --help` for each of the 19 commands, with `COLUMNS` wide | Description and option help hold the `pt_br` catalog text | Automated CliRunner test |
| REQ-03, REQ-04 | Read the new keys; render `cockpit --help` and `desktop --help` | No new key for a shared string; both screens read one key for equal strings | Manual read, automated test |
| REQ-05 | `--locale zh_cn suggest --help` | Strategy list lines, column alignment and strategy names match `en` | Automated test |
| REQ-06 | `--locale pt_br singularity --help` | Two paragraphs and the literal command line | Automated test |
| REQ-07, REQ-08, REQ-09 | Same runs in `pt_br` and `zh_cn` | Command names, option names, choice values, formats, default values and variation names unchanged | Automated test |
| REQ-10 | Render each translation that holds brackets through Rich | The plain text of the screen holds each bracket | Automated test |
| REQ-11 | Compare the first character of each description in `en` and `pt_br` | Same emoji | Automated test |
| REQ-12 | `P4_LOCALE=zh_cn`, no flag | The `fetch --help` screen is in Chinese | Automated test |
| REQ-13 | Same runs in `pt_br` and `zh_cn` | No inventory string in English, except listed cognates | Automated test |
| REQ-14 | Same runs in `en` | Text equals decorators and docstrings | Automated test |
| REQ-15, REQ-16 | Guard test with one text removed from `es` | The test fails and names the command and option | Negative test |
| REQ-17 | List name, flags, default and type of every option of the 19 commands from the click tree before and after the change; run `backtest`, `fetch` and `strategies` in `en` and `pt_br` with the adapter stubbed | The two lists are equal; options, defaults, exit codes and output match | Automated test |
| REQ-18 to REQ-21 | `pytest tests/test_i18n.py tests/test_cli_menu_auto_hedge.py` | Parity, placeholder, English-text and help tests pass | Automated test |

Verify: `./p4lottery --locale zh_cn suggest --help` and `./p4lottery --locale pt_br omni --help` print Chinese and Portuguese descriptions and option help, and `pytest tests/test_i18n.py tests/test_cli_menu_auto_hedge.py` passes.

## References

- predecessor — _bmad-output/backlog/story-help-screens-print-in-the-language-through-one-render-time-mechanism.md, Notes (panel stories to follow)
- guide — docs/user_guides/i18n.md
- source — engine/cli/main.py, the commands with `rich_help_panel=PANEL_PRIMARY`

## Notes

- Inventory, counted on 2026-12-07 with the click tree (about 120 new keys, each with 5 translations):
  - 19 command descriptions. They come from docstrings, not from `help=`. Four commands have no options or arguments: `menu`, `wizard`, `wizard-pro` and `strategies`.
  - 116 option and argument usages, 107 distinct strings. 5 are shared strings of the mechanism story and 1 is the `suggest --locale` help. That leaves 101 new strings.
  - Options per command: `suggest` 33, `omni` 13, `backtest` 12, `observatory` 10, `teimosinha` 7, `tui` 7, `expert-suggest` 6, `analyze` 5, `docs` 5, `cockpit` 4, `desktop` 4, `backtest-viz` 4, `fetch` 2, `singularity` 2, `news` 2.
  - `cockpit` and `desktop` share four strings. `--lottery` in both reads `Initial game slug (e.g. br/lotofacil, br/mega-sena)`.
- Notation that stays: command and option names, strategy names, choice values (`ritual | explorer | lab`, `express | studio | esoteric | printer`, `dark | light`, `frequency | deviation | …`), `YYYY-MM-DD`, `HH:MM`, `BRL`, `Kp`, `p4lottery cockpit`, `lottery strategies` and `lottery daily --matrix --narrative`.
- Finding: Rich reads `[word]` as a style tag when the word starts with a lowercase letter, and drops the text. `Text.from_markup('Nombre [obligatorio]')` gives `Nombre `. A capital letter, a CJK character or an accented capital keeps the bracket. Today seven strings carry `[Required]`, which survives only because of the capital. A translation such as `[obligatorio]` would vanish.
- Finding: the `[Required]` text repeats Typer's own `[required]` marker, so `fetch --help` shows `Lottery name [Required] [required]`. The story keeps the pair, because the English text stays as it is. A later cleanup can drop the literal.
- Finding: `omni --target-date` shows `(default: 2026-10-29)` and `--time` shows `(default: 20:30)`. The first date is past. The same defect is in the `news` bulletin. The omni and dispatch defaults story replaces both defaults and their help text. This story translates whatever text the decorators hold when it is built.
- Finding: the `--variations` help lists the Portuguese variation names. The `omni` output prints them in the active language, through the `variations` catalog, so English help and English output differ. REQ-09 keeps the names, and a later story can align them.
- Finding: `test_cli_menu_help` asserts `Interactive CLI Command Center` in `menu --help`. It passes today only because the English text prints in every language. After the mechanism story it follows the language, so the test pins `--locale en`.
- Finding: `p4lottery` imports `omni` and `news` as functions and shows the decorators in `main.py`. The decorators in `engine/cli/commands/omni.py` and `news.py` never reach a help screen.
- Pitfall: Rich wraps help text at the terminal width. Tests set `COLUMNS` wide enough, or compare text after the whitespace is collapsed.
- Pitfall: a screen test must not run the command. `--help` exits before the command body, so no draw fetch runs. The REQ-17 runs stub the adapter, because a real `fetch` writes to the tracked files `data/lottery.db` and `data/inspections/br_lotofacil/2026.json`.
- Decision: 2026-12-07, user. One story covers the whole panel, because the key scheme and the guard come from the mechanism story and the work is the same for each command.
- Decision: 2026-12-07, user. The five variation names stay unchanged in every language, as notation.
- Decision: 2026-12-07, user. The story follows the mechanism story only. The other panel stories follow this one, because all of them add keys to the same six catalogs and the same covered list.
- Decision: 2026-12-07, user. Risk is `low`. The story adds text and no mechanism. Only `risk: high` starts the thorough review.
