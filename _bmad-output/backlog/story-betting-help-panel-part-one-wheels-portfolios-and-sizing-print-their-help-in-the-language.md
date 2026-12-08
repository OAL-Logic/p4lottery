---
type: story
title: "Betting help panel, part one: wheels, portfolios and sizing print their help in the language"
context: ["engine/cli/main.py", "engine/i18n/locales/en.yaml", "tests/test_i18n.py", "tests/test_cli_menu_auto_hedge.py", "docs/user_guides/i18n.md"]
after: ["story-system-help-panel-commands-print-their-help-in-the-language.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Betting help panel, part one: wheels, portfolios and sizing print their help in the language

## Description

Fifteen commands of the `🎟️ Betting & Tactical Tools` panel print their description and option help in the selected language. They cover wheels, portfolios, hedges, bet sizing and ticket reduction. The mechanism story prints the screen chrome and the shared strings, and four panel stories add 68 commands. This story adds these 15 commands to the same catalogs and the same coverage guard. Part two adds the other 14 commands.

## Requirements

- **REQ-01 — Descriptions:** WHEN a help screen of a part-one command renders, the CLI shall print the catalog description of that command.
- **REQ-02 — Option help:** WHEN a help screen lists an option or argument, the CLI shall print its catalog help text.
- **REQ-03 — Shared strings reused:** IF an option uses a string of the mechanism story, THEN the screen shall print that catalog text.
- **REQ-04 — Earlier strings reused:** IF an option uses a string of an earlier panel story, THEN the screen shall print that catalog text.
- **REQ-05 — Notation kept:** Each translated text shall keep command names, option names, `YYYY-MM-DD`, `ISO`, `JSON`, `BRL`, `RNG`, `.md` and the `>=` sign.
- **REQ-06 — Choice values:** WHEN a help text lists values, it shall keep the literals of the wheel, risk, subspace, strategy and preset lists.
- **REQ-07 — Feature names:** Each translated text shall keep `Hedge Portfolio`, `Lottery Studio`, `TopForm`, `C3`, `E1..E4` and `Track R` as written.
- **REQ-08 — No edge claim:** WHEN a description or option text speaks of return, odds or ruin, the translation shall claim no guaranteed gain or higher odds.
- **REQ-09 — Marker brackets:** IF a translated text holds bracketed words, THEN each bracket shall render on screen and not vanish as Rich markup.
- **REQ-10 — Leading symbols:** WHERE a description starts with an emoji, each translation shall start with the same symbols, including selectors and joiners.
- **REQ-11 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, every help screen of this story shall use that language.
- **REQ-12 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, a part-one help screen shall print none of the inventory strings in English.
- **REQ-13 — English text kept:** WHERE the active language is `en`, each part-one help screen shall print the text that the decorators and docstrings hold today.
- **REQ-14 — Covered list:** The coverage guard shall list the 15 part-one commands.
- **REQ-15 — Guard failure:** IF a part-one command lacks a catalog text in a language, THEN the guard test shall fail and name the command and option.
- **REQ-16 — Behavior kept:** The CLI shall parse the same options, defaults and exit codes, and print the same command output, in every language.
- **REQ-17 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-18 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-19 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` and the guard test shall pass.
- **REQ-20 — Existing help test:** The test `test_cli_auto_hedge_help` shall pass with the language pinned to `en`.

## Invariants & Boundaries

- Must not change: command names, option names, defaults, choice values, exit codes and command output. This story changes help screens only.
- Must not change: the English decorator text and docstrings. They stay the source of the `en` screen and of the drift guard.
- Must not change: the key scheme, the lookup and the guard of the mechanism story. This story only adds keys and covered commands.
- Must not add: a new key for a string that the mechanism story or an earlier panel story already translates.
- Must not change: the meaning of the hedged wording. The `genetic-wheel --weather-seed` text says that the seed does not change the coverage odds, and the `prize-ev` description puts `playable` in quotes. The project forbids a claim of a statistical edge.
- Out of scope: the other 14 Betting commands. The part-two story owns them.
- Out of scope: the Analytics panel and the nested groups. Later stories own them.
- Out of scope: the prose that the commands print when they run. The output stories own it.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02 | `--locale pt_br <command> --help` for each of the 15 commands, with `COLUMNS` wide | Description and option help hold the `pt_br` catalog text | Automated CliRunner test |
| REQ-03, REQ-04 | Read the new keys; render `wheel --help`, `portfolio --help`, `simulate --help` and `risk --help` | No new key for a shared or earlier string; the screens print the catalog text | Manual read, automated test |
| REQ-05, REQ-06 | Same runs in `pt_br` and `zh_cn` | Names, formats and the values of the wheel, risk, subspace, strategy and preset lists unchanged | Automated test |
| REQ-07 | `--locale zh_cn hedge --help`, `ticket-optimize --help`, `position-generate --help`, `predict-pool --help` and `kelly --help` | The feature names appear as written | Automated test |
| REQ-08 | Read the five translations of the `kelly`, `prize-ev`, `hedge` and `genetic-wheel --weather-seed` texts | None claims a gain or higher odds; the seed text keeps the no-change statement | Manual read |
| REQ-09 | Render each translation that holds brackets through Rich | The plain text of the screen holds each bracket | Automated test |
| REQ-10 | Compare the leading symbols of each description in `en` and `pt_br` | Same sequence, including the selector of seven descriptions | Automated test |
| REQ-11 | `P4_LOCALE=zh_cn`, no flag | The `wheel --help` screen is in Chinese | Automated test |
| REQ-12 | Same runs in `pt_br` and `zh_cn` | No inventory string in English, except listed cognates | Automated test |
| REQ-13 | Same runs in `en` | Text equals decorators and docstrings | Automated test |
| REQ-14, REQ-15 | Guard test with one text removed from `fr` | The test fails and names the command and option | Negative test |
| REQ-16 | List name, flags, default and type of every option of the 15 commands from the click tree before and after the change; run `wheel <game> --pool "1 2 3 4 5 6 7" --mode full --export <file>` in `en` and `pt_br`, with the adapter stubbed | The two lists are equal; same exported JSON except `generated_at`, and same exit code | Automated test |
| REQ-17 to REQ-19 | `pytest tests/test_i18n.py` and the guard test | Parity, placeholder, English-text and guard tests pass | Automated test |
| REQ-20 | `pytest tests/test_cli_menu_auto_hedge.py` | The `auto-hedge --help` test passes | Automated test |

Verify: `./p4lottery --locale zh_cn wheel --help` and `./p4lottery --locale pt_br kelly --help` print Chinese and Portuguese descriptions and option help, and `pytest tests/test_i18n.py tests/test_cli_menu_auto_hedge.py` passes.

## References

- predecessor — _bmad-output/backlog/story-system-help-panel-commands-print-their-help-in-the-language.md, Invariants & Boundaries (out of scope list)
- predecessor — _bmad-output/backlog/story-help-screens-print-in-the-language-through-one-render-time-mechanism.md, Notes (panel stories to follow)
- guide — docs/user_guides/i18n.md
- source — engine/cli/main.py, the commands with `rich_help_panel=PANEL_BETTING`

## Notes

- Inventory, counted on 2026-12-07 with the click tree (76 new keys, each with 5 translations):
  - 15 command descriptions, all one line, from docstrings.
  - 79 option and argument usages, 72 distinct strings. 6 are shared strings of the mechanism story and 5 come from earlier panel stories. That leaves 61 new strings.
  - Options with help, per command: `wheel` 13, `multi-ticket` 8, `ticket-optimize` 8, `genetic-wheel` 7, `kelly` 6, `predict-pool` 6, `prize-ev` 5, `position-generate` 5, `auto-hedge` 4, `risk` 4, `portfolio` 3, `hedge` 3, `simulate` 3, `global-portfolio` 2, `savings` 2.
  - Earlier strings reused: the reduction-mode text of `omni` in `wheel`, `Birthday (YYYY-MM-DD)` in `portfolio`, `Space or comma-separated numbers` in `simulate`, `Lottery game identifier (e.g. br/mega-sena, br/lotofacil)` in `kelly`, and `Append report to this .md file` in `risk`.
- The split of the panel (2026-12-07): part one holds these 15 commands, part two holds `quick`, `next`, `forecast`, `picks`, `suggest-swaps`, `party`, `oracle`, `story-teller`, `deliberate`, `bio`, `resonance`, `swarm`, `materialize` and `dispatch`. No non-shared string appears in both parts.
- Notation that stays: command and option names, value lists (`full | key | abbreviated | budget`, `conservative | balanced | aggressive`, `anti-popular | uniform | popular`, `same-number`, `reserve-per-block`, the presets `hot-10`, `overdue-12` and `dual-core`), `match:amount` with the example `--tier 14:1200`, `YYYY-MM-DD`, `ISO`, `JSON`, `BRL`, `RNG`, `.md`, `>=`, `Kelly`, `Hamming`, `Dual-Core` and the formula range `0.01 to 0.10`.
- Finding: `ticket-optimize`, `position-generate` and `predict-pool` name Lottery Studio and its rule labels `TopForm`, `C3` and `E1..E4`. They are product and feature names. REQ-07 keeps them.
- Finding: the `hedge` description puts `Hedge Portfolio` in quotes. No catalog holds the name and the command output does not translate it. REQ-07 keeps it as written.
- Finding: the `kelly` description says `optimal, ruin-free bet allocation`, and the `prize-ev` description asks whether a jackpot is mathematically `playable`. These wordings sit close to a claim of edge. The story keeps the English text, and REQ-08 stops a translation from going further.
- Finding: `position-generate` uses `-l` for `--limit`. The pre-scan of the mechanism story must not read it as the language. The mechanism story covers it in REQ-05.
- Finding: seven descriptions start with an emoji plus a variation selector: `hedge`, `auto-hedge`, `kelly`, `multi-ticket`, `prize-ev`, `risk` and `ticket-optimize`. REQ-10 compares the whole sequence.
- Finding: `wheel`, `portfolio`, `position-generate` and `predict-pool` use shared strings that end in `[Required]`, and `ticket-optimize` has its own `Lottery name [Required], e.g. br/lotofacil`. A lowercase translation of the bracket would vanish, as the Primary panel story records.
- Finding: the `wheel` export holds a `generated_at` timestamp, so two runs never match byte for byte. REQ-16 compares the JSON without that key.
- Finding: only `test_cli_auto_hedge_help` asserts help text of these 15 commands. It checks `Optimize betting surface area`, `--budget`, `--zx` and `--zy`. After the mechanism story the text follows the language, so the test pins `--locale en`.
- Pitfall: Rich wraps help text at the terminal width. Tests set `COLUMNS` wide enough, or compare text after the whitespace is collapsed.
- Pitfall: a screen test must not run the command. `--help` exits before the command body. The REQ-16 run stubs the adapter. A real `wheel br/mega-sena` run, checked on 2026-12-07, exits 0 and rewrites the tracked file `data/inspections/br_mega-sena/2026.json`. Restore it with `git checkout --`.
- Decision: 2026-12-07, user. The panel splits into two stories, because it holds 143 keys and the earlier panel stories held at most 86. This story is part one, with 76 keys.
- Decision: 2026-12-07, user. The story follows the System story, because all panel stories add keys to the same six catalogs and the same covered list.
- Decision: 2026-12-07, user. Quoted feature names stay as written in every language, because the commands print them in English.
- Decision: 2026-12-07, user. Risk is `low`. The story adds text and no mechanism. Only `risk: high` starts the thorough review.
