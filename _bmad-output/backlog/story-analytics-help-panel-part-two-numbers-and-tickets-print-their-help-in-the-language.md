---
type: story
title: "Analytics help panel, part two: numbers and tickets print their help in the language"
context: ["engine/cli/main.py", "engine/i18n/locales/en.yaml", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-analytics-help-panel-part-one-scans-trends-and-diagnostics-print-their-help-in-the-language.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Analytics help panel, part two: numbers and tickets print their help in the language

## Description

Twenty commands of the `🔬 Analytics & Diagnostics` panel print their description and option help in the selected language. They cover ticket and draw fingerprints, frequency, gap and momentum tables, single-number profiles and ticket comparison. The mechanism story prints the screen chrome and the shared strings. This story adds these 20 commands to the same catalogs and the same coverage guard. Part one adds 20 other commands, and part three adds the last 20.

## Requirements

- **REQ-01 — Descriptions:** WHEN a help screen of a part-two command renders, the CLI shall print the catalog description of that command.
- **REQ-02 — Option help:** WHEN a help screen lists an option or argument, the CLI shall print its catalog help text.
- **REQ-03 — Shared strings reused:** IF an option uses a string of the mechanism story, THEN the screen shall print that catalog text.
- **REQ-04 — Earlier strings reused:** IF an option uses a string of an earlier panel story, THEN the screen shall print that catalog text.
- **REQ-05 — Input formats:** WHEN a help text names a separator or gives an example, the translation shall keep the kind of separator and the literal example.
- **REQ-06 — Notation kept:** Each translated text shall keep command names, option names, `Teimosinha`, `P(overdue)`, `SHORT`, `LONG`, `YYYY-MM-DD`, `.md` and the slugs of the examples.
- **REQ-07 — Choice values:** WHEN a help text lists values, it shall keep the literals `freq | streak | number` and `'balanced'`.
- **REQ-08 — Literal text:** WHEN a help text holds a number or a default, it shall keep `(default: today)`, `0 = all 27` and `3,7,12,24` as written.
- **REQ-09 — No edge claim:** WHEN a description or help text speaks of overdue numbers, momentum, forecasts or closing odds, the translation shall claim no certainty and no statistical edge.
- **REQ-10 — Marker brackets:** IF a translated text holds bracketed words, THEN each bracket shall render on screen and not vanish as Rich markup.
- **REQ-11 — Leading symbols:** WHERE a description starts with an emoji, each translation shall start with the same symbols, including selectors and joiners.
- **REQ-12 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, every help screen of this story shall use that language.
- **REQ-13 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, a part-two help screen shall print none of the inventory strings in English.
- **REQ-14 — English text kept:** WHERE the active language is `en`, each part-two help screen shall print the text that the decorators and docstrings hold today.
- **REQ-15 — Covered list:** The coverage guard shall list the 20 part-two commands.
- **REQ-16 — Guard failure:** IF a part-two command lacks a catalog text in a language, THEN the guard test shall fail and name the command and option.
- **REQ-17 — Behavior kept:** The CLI shall keep option names, short flags, defaults, types and exit codes of the 20 commands unchanged in every language.
- **REQ-18 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-19 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-20 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` and the guard test shall pass.

## Invariants & Boundaries

- Must not change: command names, option names, defaults, choice values, exit codes and command output. This story changes help screens only.
- Must not change: the English decorator text and docstrings. They stay the source of the `en` screen and of the drift guard.
- Must not change: the key scheme, the lookup and the guard of the mechanism story. This story only adds keys and covered commands.
- Must not add: a new key for a string that the mechanism story or an earlier panel story already translates.
- Must not change: the hedged meaning of the texts. The project forbids a claim of a statistical edge. The words `overdue` and `most-due` in `gap-forecast`, `draw-clock` and `rank-numbers` name a gap length, not an expected next hit. The translations keep that meaning.
- Out of scope: the other 40 Analytics commands. The part-one and part-three stories own them.
- Out of scope: the prose that these commands print when they run, including the 13 `--export-md` reports. The output stories own it.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02 | `--locale pt_br <command> --help` for each of the 20 commands, with `COLUMNS` wide | Description and option help hold the `pt_br` catalog text | Automated CliRunner test |
| REQ-03, REQ-04 | Read the new keys; render `frequency-band --help` and `rank-numbers --help` | No new key for a shared or earlier string; the screens print the catalog text, including `--temperature` of `rank-numbers` | Manual read, automated test |
| REQ-05 | `--locale zh_cn ticket-dna --help`, `combo-diff --help` and `pattern-search --help` | Space-separated stays space-separated, comma-separated stays comma-separated, and `3,7,12,24` appears as written | Automated test |
| REQ-06, REQ-07 | Same runs in `pt_br` and `zh_cn` | Names, formats, `SHORT`, `LONG`, `P(overdue)` and the value lists unchanged | Automated test |
| REQ-08 | `--locale zh_cn draw-anniversary --help`, `combo-rank --help` and `pattern-search --help` | The default text, the count `27` and the example appear as written | Automated test |
| REQ-09 | Read the five translations of the `gap-forecast`, `draw-clock`, `momentum-check`, `cycle` and `outlier-draws` descriptions | None claims certainty or an edge | Manual read |
| REQ-10 | Render each translation that holds brackets through Rich | The plain text of the screen holds each bracket | Automated test |
| REQ-11 | Compare the leading symbols of each description in `en` and `pt_br` | Same sequence, including the selector of two descriptions and the two emoji of `random-baseline` | Automated test |
| REQ-12 | `P4_LOCALE=zh_cn`, no flag | The `gap-forecast --help` screen is in Chinese | Automated test |
| REQ-13 | Same runs in `pt_br` and `zh_cn` | No inventory string in English, except listed cognates | Automated test |
| REQ-14 | Same runs in `en` | Text equals decorators and docstrings | Automated test |
| REQ-15, REQ-16 | Guard test with one text removed from `es` | The test fails and names the command and option | Negative test |
| REQ-17 | List name, flags, default and type of every option of the 20 commands from the click tree before and after the change; run `twin-draws br/lotofacil --top abc` and `momentum-check br/lotofacil --short abc` in `en` and `pt_br` | The two lists are equal; all four runs exit with code 2 | Automated test |
| REQ-18 to REQ-20 | `pytest tests/test_i18n.py` and the guard test | Parity, placeholder, English-text and guard tests pass | Automated test |

Verify: `./p4lottery --locale zh_cn gap-forecast --help` and `./p4lottery --locale pt_br rank-numbers --help` print Chinese and Portuguese descriptions and option help, and `pytest tests/test_i18n.py` passes.

## References

- predecessor — _bmad-output/backlog/story-analytics-help-panel-part-one-scans-trends-and-diagnostics-print-their-help-in-the-language.md, Notes (the split of the panel)
- predecessor — _bmad-output/backlog/story-help-screens-print-in-the-language-through-one-render-time-mechanism.md, Notes (panel stories to follow)
- guide — docs/user_guides/i18n.md
- source — engine/cli/main.py, the commands with `rich_help_panel=PANEL_ANALYTICS`

## Notes

- Inventory, counted on 2026-12-08 with the click tree (85 new keys, each with 5 translations):
  - 20 command descriptions, all one line, from docstrings.
  - 91 option and argument usages, 73 distinct strings. 7 are shared strings of the mechanism story and 1 comes from an earlier panel story: `Suggestion temperature`, used by `rank-numbers --temperature` and first by `suggest` in the Primary story. That leaves 65 new strings. No string repeats inside this part.
  - Options with help, per command: `markov-table` 7, `cycle` 7, `frequency-band` 6, `momentum-check` 6, `rank-numbers` 6, `ticket-dna` 5, `draw-fingerprint` 5, `outlier-draws` 5, `combo-rank` 5, `number-timeline` 5, `gap-forecast` 5, `bonus-ball` 4, `draw-clock` 4, `number-heat` 4, `pattern-search` 4, `random-baseline` 3, `twin-draws` 3, `combo-diff` 3, `draw-anniversary` 2 and `number-lifecycle` 2.
  - 13 commands take `--export-md`. Each has its own text, `Append <name> report to this .md file`, so they give 13 new keys.
- The split of the panel (2026-12-07), 60 commands in three parts of 20, with 84, 85 and 67 new keys:
  - Part one: scans, trends and diagnostics. Its story comes first.
  - Part two, numbers and tickets: this story.
  - Part three, graphs, fringe theories and labs. It reuses three strings from the earlier parts: `Read tickets from stdin` and `Space-separated ticket numbers (quoted)` from this story, and `Draws per rolling window` from part one.
- Notation that stays: command and option names, `Teimosinha` (an official game name), `P(overdue)`, `SHORT` and `LONG` in the `momentum-check --threshold` formula, `×`, `YYYY-MM-DD`, `.md`, the slugs `br/lotofacil`, `br/mega-sena` and `us/powerball`, the value list `freq | streak | number`, the filter name `'balanced'`, `(default: today)`, `0 = all 27` and the example `3,7,12,24`.
- Finding: `-l` means another option in three part-two commands: `--last-draw` in `markov-table`, and `--long` in `frequency-band` and `momentum-check`. These are three of the nine commands in the mechanism story. The pre-scan covers them in its REQ-05. None of the 20 commands defines `--locale`.
- Finding: uppercase `-L` means `--limit` in `markov-table`, `draw-clock` and `rank-numbers`. A lookup that ignores case would misread it. Click treats `-L` and `-l` as different flags.
- Finding: two descriptions start with an emoji plus a variation selector (U+FE0F): `outlier-draws` and `number-heat`. `random-baseline` starts with two emoji, `🎲📏`, with no joiner.
- Finding: no new string holds a bracket. Ten commands print the shared `Lottery name [Required]` text, and the mechanism story owns it. REQ-10 stays as a guard for the translations.
- Finding: the help texts of `ticket-dna`, `draw-fingerprint` and `combo-rank --check` ask for space-separated numbers. The help texts of `combo-diff` and `pattern-search` ask for comma-separated numbers. A translation that swaps the separator would mislead the user. REQ-05 covers it.
- Finding: the `momentum-check --threshold` help writes `SHORT must be > LONG × (1 + threshold)`. `SHORT` and `LONG` stand for the `--short` and `--long` windows. The story keeps both words in capitals.
- Finding: `combo-rank --top` says `0 = all 27`. The story keeps the number as written and does not check it.
- Finding: no test pairs `--help` with the name of a part-two command. The smoke tests and the per-command tests run the commands, and none asserts help text.
- Pitfall: Rich wraps help text at the terminal width. Tests set `COLUMNS` wide enough, or compare text after the whitespace is collapsed.
- Pitfall: a screen test must not run the command. `--help` exits before the command body. The 13 `--export-md` options append to a file, so no test passes them to a real command. The REQ-17 runs fail at option parsing, before any command body, and exit with code 2 today in `en` and in `pt_br`.
- Decision: 2026-12-08, user. This story is part two of three. It holds 20 commands, by theme, because the panel holds 236 keys.
- Decision: 2026-12-08, user. The story follows the part-one story, because all panel stories add keys to the same six catalogs and the same covered list.
- Decision: 2026-12-08, user. Risk is `low`. The story adds text and no mechanism. Only `risk: high` starts the thorough review.
- Decision: 2026-12-08, user. `(default: today)` in `draw-anniversary --date` stays as written in every language, as `(default: latest)` does in part one.
