---
type: story
title: "Analytics help panel, part three: graphs, fringe theories and labs print their help in the language"
context: ["engine/cli/main.py", "engine/i18n/locales/en.yaml", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-analytics-help-panel-part-two-numbers-and-tickets-print-their-help-in-the-language.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Analytics help panel, part three: graphs, fringe theories and labs print their help in the language

## Description

The last 20 commands of the `🔬 Analytics & Diagnostics` panel print their description and option help in the selected language. They cover pair and clique graphs, HTML visual maps, global and synthetic benchmarks, the fringe theories tools and the offline lab. The mechanism story prints the screen chrome and the shared strings. This story adds these 20 commands to the same catalogs and the same coverage guard. With it, the panel stories cover all 60 Analytics commands.

## Requirements

- **REQ-01 — Descriptions:** WHEN a help screen of a part-three command renders, the CLI shall print the catalog description of that command.
- **REQ-02 — Option help:** WHEN a help screen lists an option or argument, the CLI shall print its catalog help text.
- **REQ-03 — Shared strings reused:** IF an option uses a string of the mechanism story, THEN the screen shall print that catalog text.
- **REQ-04 — Earlier strings reused:** IF an option uses a string of an earlier panel or Analytics story, THEN the screen shall print that catalog text.
- **REQ-05 — One key per string:** IF two part-three commands use the same help string, THEN both shall read one catalog key.
- **REQ-06 — Notation kept:** Each translated text shall keep command names, option names, `GraphML`, `DOT`, `HTML`, `TUI`, `NIST`, `SHA-256`, `UDP`, `PWA`, `Monte Carlo` and `.md`.
- **REQ-07 — Choice values:** WHEN a help text lists values, it shall keep the literals of the `--format` and `--tab` lists.
- **REQ-08 — Literal text:** WHEN a help text holds a default, it shall keep `(default: all)` and `(default: br/mega-sena)` as written.
- **REQ-09 — No edge claim:** WHEN a description speaks of benchmarks, backtests, hedging or simulation, the translation shall claim no certainty and no statistical edge.
- **REQ-10 — Speculative marking:** WHEN a description names fringe, speculative or synthetic material, the translation shall keep the word that marks it as such.
- **REQ-11 — Offline receipt:** WHEN the `--receipt` help of `lab` renders, the translation shall say that the receipt is generated offline.
- **REQ-12 — Marker brackets:** IF a translated text holds bracketed words, THEN each bracket shall render on screen and not vanish as Rich markup.
- **REQ-13 — Leading symbols:** WHERE a description starts with an emoji, each translation shall start with the same symbols, including selectors and joiners.
- **REQ-14 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, every help screen of this story shall use that language.
- **REQ-15 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, a part-three help screen shall print none of the inventory strings in English.
- **REQ-16 — English text kept:** WHERE the active language is `en`, each part-three help screen shall print the text that the decorators and docstrings hold today.
- **REQ-17 — Covered list:** The coverage guard shall list the 20 part-three commands, and with parts one and two, all 60 Analytics commands.
- **REQ-18 — Guard failure:** IF a part-three command lacks a catalog text in a language, THEN the guard test shall fail and name the command and option.
- **REQ-19 — Behavior kept:** The CLI shall keep option names, short flags, defaults, types and exit codes of the 20 commands unchanged in every language.
- **REQ-20 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-21 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-22 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` and the guard test shall pass.

## Invariants & Boundaries

- Must not change: command names, option names, defaults, choice values, exit codes and command output. This story changes help screens only.
- Must not change: the English decorator text and docstrings. They stay the source of the `en` screen and of the drift guard.
- Must not change: the key scheme, the lookup and the guard of the mechanism story. This story only adds keys and covered commands.
- Must not add: a new key for a string that the mechanism story, an earlier panel story or Analytics part one or two already translates.
- Must not change: the hedged and speculative meaning of the texts. The project forbids a claim of a statistical edge, and the fringe theories stay labeled as speculative. The word `Autonomous` in the `fringe-swarm` description names candidate polling. The translation shall not say that the command buys, submits or places a bet. The project dispatcher stays assisted and never autonomous.
- Out of scope: the 40 other Analytics commands, which parts one and two own, and the other five panels.
- Out of scope: the prose that these commands print when they run, including the table titles of `fringe-swarm` and the reports of the three benchmark commands. The output stories own it.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02 | `--locale pt_br <command> --help` for each of the 20 commands, with `COLUMNS` wide | Description and option help hold the `pt_br` catalog text | Automated CliRunner test |
| REQ-03, REQ-04 | Read the new keys; render `synergy-map --help`, `pair-trend --help` and `fringe-inspect --help` | No new key for a shared or earlier string; the screens print the catalog text, including the three strings of parts one and two | Manual read, automated test |
| REQ-05 | Read the key for `--draws` in `pair-graph-export` and `number-clique` | Both options read one key | Manual read, automated test |
| REQ-06, REQ-07 | Same runs in `pt_br` and `zh_cn` | Names, technical terms and the values of the format and tab lists unchanged | Automated test |
| REQ-08 | `--locale zh_cn pair-graph-export --help`, `number-clique --help` and `lab --help` | The two default texts appear as written | Automated test |
| REQ-09 | Read the five translations of the `global-bench`, `synthetic-bench`, `global-fringe-bench`, `fringe-swarm` and `collision-sim` descriptions | None claims certainty or an edge | Manual read |
| REQ-10 | Read the five translations of the `fringe-inspect`, `synthetic-bench`, `global-fringe-bench`, `fringe-swarm` and `lab` descriptions | Each keeps the word for fringe, speculative or synthetic | Manual read |
| REQ-11 | Read the five translations of the `lab --receipt` help | Each says offline | Manual read |
| REQ-12 | Render each translation that holds brackets through Rich | The plain text of the screen holds each bracket | Automated test |
| REQ-13 | Compare the leading symbols of each description in `en` and `pt_br` | Same sequence, including the selector of five descriptions and the joiner of `cluster-walk` | Automated test |
| REQ-14 | `P4_LOCALE=zh_cn`, no flag | The `pair-analysis --help` screen is in Chinese | Automated test |
| REQ-15 | Same runs in `pt_br` and `zh_cn` | No inventory string in English, except listed cognates | Automated test |
| REQ-16 | Same runs in `en` | Text equals decorators and docstrings | Automated test |
| REQ-17, REQ-18 | Guard test with one text removed from `es`; the covered list read as a whole | The test fails and names the command and option; the list holds all 60 Analytics commands | Negative test |
| REQ-19 | List name, flags, default and type of every option of the 20 commands from the click tree before and after the change; run `pair-analysis br/lotofacil --top abc` and `collision-sim br/mega-sena --trials abc` in `en` and `pt_br` | The two lists are equal; all four runs exit with code 2 | Automated test |
| REQ-20 to REQ-22 | `pytest tests/test_i18n.py` and the guard test | Parity, placeholder, English-text and guard tests pass | Automated test |

Verify: `./p4lottery --locale zh_cn pair-analysis --help` and `./p4lottery --locale pt_br fringe-swarm --help` print Chinese and Portuguese descriptions and option help, and `pytest tests/test_i18n.py` passes.

## References

- predecessor — _bmad-output/backlog/story-analytics-help-panel-part-two-numbers-and-tickets-print-their-help-in-the-language.md, Notes (the split of the panel)
- predecessor — _bmad-output/backlog/story-help-screens-print-in-the-language-through-one-render-time-mechanism.md, Notes (panel stories to follow)
- guide — docs/user_guides/i18n.md
- source — engine/cli/main.py, the commands with `rich_help_panel=PANEL_ANALYTICS`

## Notes

- Inventory, counted on 2026-12-08 with the click tree (67 new keys, each with 5 translations):
  - 20 command descriptions, all one line, from docstrings.
  - 94 option and argument usages, 68 distinct strings. 11 are shared strings of the mechanism story. 7 come from earlier panel stories: 6 in `fringe-inspect` and 1 in `global-bench`. 3 come from Analytics parts one and two. That leaves 47 new strings.
  - Options with help, per command: `fringe-swarm` 8, `fringe-inspect` 7, `lab` 7, `pair-analysis` 6, `collision-sim` 6, `synergy-map` 5, `pair-trend` 5, `pair-graph-export` 5, `number-clique` 5, `synthetic-bench` 5, `global-fringe-bench` 5, `hyper-explorer` 4, `synergy-graph` 4, `entropy-bench` 4, `cluster-walk` 4, `pool-evolution` 4, `spectral-3d` 3, `entropy-map` 3, `fractal-scan` 2 and `global-bench` 2.
  - One new string repeats: `Use only the N most recent draws (default: all)` in `pair-graph-export` and `number-clique`.
  - The 3 strings of parts one and two: `Read tickets from stdin` and `Space-separated ticket numbers (quoted)` from part two, and `Draws per rolling window` from part one.
  - 3 commands take no `lottery` argument: `global-bench`, `global-fringe-bench` and `lab`.
- The split of the panel (2026-12-07), 60 commands in three parts of 20, with 84, 85 and 67 new keys:
  - Part one: scans, trends and diagnostics.
  - Part two: numbers and tickets.
  - Part three: this story. It is the last panel story. After it, the panel stories cover all 157 panel commands, and the mechanism story covers `help` and the ten `watchlist` and `profile` commands.
- Notation that stays: command and option names, including the option `--g` of `collision-sim`; `GraphML`, `DOT`, `HTML`, `TUI`, `NIST`, `SHA-256`, `UDP`, `PWA`, `Monte Carlo`, `3D`, `.md`; the value lists `graphml | dot`, `fringe | orbital | wheels | followers | kuramoto | poincare | rmt` and `'all', 'lorenz', 'ising', 'tda', 'noosphere', 'quantum'`; the slugs `br/mega-sena`, `br/quina` and `br/lotofacil`; `(default: all)` and `(default: br/mega-sena)`.
- Finding: `-l` means `--lotteries` in `global-fringe-bench`. This is one of the nine commands in the mechanism story. `global-bench` uses uppercase `-L` for `--limit`. None of the 20 commands defines `--locale`.
- Finding: six descriptions start with symbols that hold invisible characters. Four start with `🕸️`, which holds a selector: `synergy-map`, `pair-graph-export`, `synergy-graph` and `number-clique`, the last as `🔗🕸️`. `entropy-bench` starts with `⚛️`. `cluster-walk` starts with `🚶‍♂️`, which holds a joiner (U+200D) and a selector, and it is the only joiner in the panel.
- Finding: no new string holds a bracket. Three commands print the shared `[Required]` text: `pair-trend`, `pair-graph-export` and `number-clique`. REQ-12 stays as a guard for the translations.
- Finding: the `--format` help of `pair-graph-export` reads `graphml | dot` and holds no word to translate. Its translation equals the English text, so it goes on the English-text allowlist with a reason.
- Finding: the phrases `'Fly'`, `'Clique Structure'` and `'Information Density'` in three descriptions occur only in docstrings. No command prints them. The translations render them in the language and keep the quote marks.
- Finding: the `fringe-swarm` help of `--tickets` reads `(Core + Hedged)`. The command prints the table title `Dynamically Hedged Tickets` in English. The output stories own that title, so the help and the output differ in language until they land.
- Finding: `engine/cli/commands/fringe_swarm.py` mentions none of `dispatch`, `playwright`, `webbrowser`, `socket`, `requests` and `urlopen`.
- Finding: the `lab --receipt` help says `offline cryptographic SHA-256 bet receipt`. A translation of `bet receipt` could read as an official receipt of a placed bet. REQ-11 asks for the word offline.
- Finding: no test pairs `--help` with the name of a part-three command.
- Pitfall: Rich wraps help text at the terminal width. Tests set `COLUMNS` wide enough, or compare text after the whitespace is collapsed.
- Pitfall: a screen test must not run the command. `--help` exits before the command body. The `--export-md` options of the benchmark and swarm commands default to a path under `reports/`, so no test runs them. The REQ-19 runs fail at option parsing, before any command body, and exit with code 2 today in `en` and in `pt_br`.
- Decision: 2026-12-08, user. This story is part three of three. It holds the last 20 commands, by theme, because the panel holds 236 keys.
- Decision: 2026-12-08, user. The story follows the part-two story, because all panel stories add keys to the same six catalogs and the same covered list.
- Decision: 2026-12-08, user. Risk is `low`. The story adds text and no mechanism. Only `risk: high` starts the thorough review.
- Decision: 2026-12-08, user. `(default: all)` and `(default: br/mega-sena)` stay as written in every language, as part two decides for `(default: today)`.
- Decision: 2026-12-08, user. The quoted phrases `'Fly'`, `'Clique Structure'` and `'Information Density'` are translated, because no command prints them.
