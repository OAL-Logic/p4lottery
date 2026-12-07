---
type: story
title: "Analytics help panel, part one: scans, trends and diagnostics print their help in the language"
context: ["engine/cli/main.py", "engine/i18n/locales/en.yaml", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-betting-help-panel-part-two-forecasts-advice-and-dispatch-print-their-help-in-the-language.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Analytics help panel, part one: scans, trends and diagnostics print their help in the language

## Description

Twenty commands of the `🔬 Analytics & Diagnostics` panel print their description and option help in the selected language. They cover scans, trends, dashboards, clustering and the strategy leaderboard. The mechanism story prints the screen chrome and the shared strings, and the five other panel stories add 83 commands. This story adds these 20 commands to the same catalogs and the same coverage guard. Parts two and three add the other 40.

## Requirements

- **REQ-01 — Descriptions:** WHEN a help screen of a part-one command renders, the CLI shall print the catalog description of that command.
- **REQ-02 — Option help:** WHEN a help screen lists an option or argument, the CLI shall print its catalog help text.
- **REQ-03 — Shared strings reused:** IF an option uses a string of the mechanism story, THEN the screen shall print that catalog text.
- **REQ-04 — Earlier strings reused:** IF an option uses a string of an earlier panel story, THEN the screen shall print that catalog text.
- **REQ-05 — One key per string:** IF two part-one commands use the same help string, THEN both shall read one catalog key.
- **REQ-06 — Notation kept:** Each translated text shall keep command names, option names, `GO`, `NO-GO`, `OSINT`, `JSONL`, `PDF`, `DBSCAN`, `k-means`, `Cohen's d`, `YYYY-MM-DD`, `HH:MM`, `ID` and `.md`.
- **REQ-07 — Choice values:** WHEN a help text lists values, it shall keep the literals of the view, method, overlay, metric and strategy-group lists.
- **REQ-08 — Literal text:** WHEN a help text holds a path or a default, it shall keep `data/solar_k_index.json`, `(default 200)` and `(default: latest)` as written.
- **REQ-09 — No edge claim:** WHEN a description speaks of prediction, patterns, bias or winning algorithms, the translation shall claim no certainty and no statistical edge.
- **REQ-10 — Marker brackets:** IF a translated text holds bracketed words, THEN each bracket shall render on screen and not vanish as Rich markup.
- **REQ-11 — Leading symbols:** WHERE a description starts with an emoji, each translation shall start with the same symbols, including selectors and joiners.
- **REQ-12 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, every help screen of this story shall use that language.
- **REQ-13 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, a part-one help screen shall print none of the inventory strings in English.
- **REQ-14 — English text kept:** WHERE the active language is `en`, each part-one help screen shall print the text that the decorators and docstrings hold today.
- **REQ-15 — Covered list:** The coverage guard shall list the 20 part-one commands.
- **REQ-16 — Guard failure:** IF a part-one command lacks a catalog text in a language, THEN the guard test shall fail and name the command and option.
- **REQ-17 — Behavior kept:** The CLI shall keep option names, short flags, defaults, types and exit codes of the 20 commands unchanged in every language.
- **REQ-18 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-19 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-20 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` and the guard test shall pass.

## Invariants & Boundaries

- Must not change: command names, option names, defaults, choice values, exit codes and command output. This story changes help screens only.
- Must not change: the English decorator text and docstrings. They stay the source of the `en` screen and of the drift guard.
- Must not change: the key scheme, the lookup and the guard of the mechanism story. This story only adds keys and covered commands.
- Must not add: a new key for a string that the mechanism story or an earlier panel story already translates.
- Must not change: the hedged meaning of the texts. The project forbids a claim of a statistical edge, and the descriptions of `scan`, `detect-patterns`, `variance-report`, `calendar-effect` and `leaderboard` stay descriptive.
- Out of scope: the `--locale` help of `detect-patterns`. The mechanism story owns it.
- Out of scope: the other 40 Analytics commands. The part-two and part-three stories own them.
- Out of scope: the prose that these commands print when they run. The output stories own it, including those of `detect-patterns`, `scan`, `trend` and `leaderboard`.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02 | `--locale pt_br <command> --help` for each of the 20 commands, with `COLUMNS` wide | Description and option help hold the `pt_br` catalog text | Automated CliRunner test |
| REQ-03, REQ-04 | Read the new keys; render `board --help`, `discrete-math --help` and `leaderboard --help` | No new key for a shared or earlier string; the screens print the catalog text | Manual read, automated test |
| REQ-05 | Read the keys for `signal` and `detect-patterns` | The window, step and pattern-log lines read one key each | Manual read, automated test |
| REQ-06, REQ-07 | Same runs in `pt_br` and `zh_cn` | Names, formats and the values of the view, method, overlay, metric and group lists unchanged | Automated test |
| REQ-08 | `--locale zh_cn space-weather --help`, `discrete-math --help` and `draw-summary --help` | The path and the two default texts appear as written | Automated test |
| REQ-09 | Read the five translations of the `scan`, `detect-patterns`, `variance-report`, `calendar-effect` and `leaderboard` descriptions | None claims certainty or an edge | Manual read |
| REQ-10 | Render each translation that holds brackets through Rich | The plain text of the screen holds each bracket | Automated test |
| REQ-11 | Compare the leading symbols of each description in `en` and `pt_br` | Same sequence, including the selector of three descriptions | Automated test |
| REQ-12 | `P4_LOCALE=zh_cn`, no flag | The `trend --help` screen is in Chinese | Automated test |
| REQ-13 | Same runs in `pt_br` and `zh_cn` | No inventory string in English, except listed cognates | Automated test |
| REQ-14 | Same runs in `en` | Text equals decorators and docstrings | Automated test |
| REQ-15, REQ-16 | Guard test with one text removed from `es` | The test fails and names the command and option | Negative test |
| REQ-17 | List name, flags, default and type of every option of the 20 commands from the click tree before and after the change; run `scan --limit abc` and `trend --days abc` in `en` and `pt_br` | The two lists are equal; both runs exit with the same code in both languages | Automated test |
| REQ-18 to REQ-20 | `pytest tests/test_i18n.py` and the guard test | Parity, placeholder, English-text and guard tests pass | Automated test |

Verify: `./p4lottery --locale zh_cn scan --help` and `./p4lottery --locale pt_br detect-patterns --help` print Chinese and Portuguese descriptions and option help, and `pytest tests/test_i18n.py` passes.

## References

- predecessor — _bmad-output/backlog/story-betting-help-panel-part-two-forecasts-advice-and-dispatch-print-their-help-in-the-language.md, Invariants & Boundaries (out of scope list)
- predecessor — _bmad-output/backlog/story-help-screens-print-in-the-language-through-one-render-time-mechanism.md, Notes (panel stories to follow)
- guide — docs/user_guides/i18n.md
- source — engine/cli/main.py, the commands with `rich_help_panel=PANEL_ANALYTICS`

## Notes

- Inventory, counted on 2026-12-07 with the click tree (84 new keys, each with 5 translations):
  - 20 command descriptions, all one line, from docstrings.
  - 92 option and argument usages, 77 distinct strings. 10 are shared strings of the mechanism story and 3 come from earlier panel stories: the `discrete-math` lottery argument, and `--step` and `--trials` in `leaderboard`. That leaves 64 new strings.
  - Options with help, per command: `detect-patterns` 10, `leaderboard` 8, `cluster` 7, `trend` 6, `board` 6, `scan` 6, `discrete-math` 6, `entropy-scan` 5, `signal` 5, `variance-report` 4, `calendar-effect` 4, `history-scan` 4, `draw-summary` 4, `pool-stats` 4, `streak-report` 4, `dashboard` 3, `popper-check` 2, `report-elite` 2, `space-weather` 1, `sync-check` 1.
  - Four strings repeat: `Lottery name (e.g. br/lotofacil) [Required]` in `scan` and `cluster`, `Rolling window size in draws` and `Step between windows` in `signal` and `detect-patterns`, and `Export pattern log to this .md file` in the same two.
- The split of the panel (2026-12-07), 60 commands in three parts of 20, with 84, 85 and 67 new keys:
  - Part one: this story.
  - Part two, numbers and tickets: `ticket-dna`, `draw-fingerprint`, `markov-table`, `outlier-draws`, `bonus-ball`, `frequency-band`, `combo-rank`, `draw-clock`, `cycle`, `number-heat`, `number-timeline`, `momentum-check`, `gap-forecast`, `pattern-search`, `random-baseline`, `twin-draws`, `combo-diff`, `draw-anniversary`, `number-lifecycle` and `rank-numbers`.
  - Part three, graphs, fringe theories and labs: `synergy-map`, `pair-analysis`, `pair-trend`, `pair-graph-export`, `number-clique`, `fractal-scan`, `spectral-3d`, `hyper-explorer`, `synergy-graph`, `global-bench`, `entropy-map`, `fringe-inspect`, `synthetic-bench`, `entropy-bench`, `global-fringe-bench`, `lab`, `fringe-swarm`, `cluster-walk`, `pool-evolution` and `collision-sim`.
  - Part three reuses three strings from the earlier parts. No other non-shared string repeats across parts.
- Notation that stays: command and option names, value lists (`confidence|entropy|chi2_p|moon_ratio|solar_kp`, `alerts | odd_even | primes | fibonacci | frame | multiples_3 | magic | repeated | complete`, `heatmap | balance`, `kmeans | dbscan`, `cyclical | lunar | solar | all`, `default | statistical | esoteric | deep`), `GO`, `NO-GO`, `OSINT`, `JSONL`, `PDF`, `DBSCAN`, `k-means`, `Cohen's d`, `YYYY-MM-DD`, `HH:MM`, `ID`, `.md`, `data/solar_k_index.json`, `(default 200)` and `(default: latest)`.
- Finding: `trend` uses `-l` for `--log`, and `detect-patterns` uses `-l` for `--locale`. The pre-scan of the mechanism story must read it as the language only in the second command. The mechanism story covers it in REQ-05.
- Finding: one new string ends in `[Required]`: `Lottery name (e.g. br/lotofacil) [Required]`. A lowercase translation of the bracket would vanish, as the Primary panel story records.
- Finding: three descriptions start with an emoji plus a variation selector: `dashboard`, `space-weather` and `popper-check`.
- Finding: `popper-check` keeps the word `Popperian` in its description. It names the project's falsification gate and the test files use the same word.
- Finding: no existing test asserts the help text of these 20 commands.
- Pitfall: Rich wraps help text at the terminal width. Tests set `COLUMNS` wide enough, or compare text after the whitespace is collapsed.
- Pitfall: a screen test must not run the command. `--help` exits before the command body. A real `scan`, `trend`, `leaderboard`, `detect-patterns` or `history-scan` run can write to the tracked files `data/lottery.db` and `data/inspections/br_lotofacil/2026.json`, and `space-weather` updates the cache `data/solar_k_index.json` by default. The REQ-17 runs fail at option parsing, before any command body.
- Decision: 2026-12-07, user. The panel splits into three stories of 20 commands, because it holds 236 keys. This story is part one.
- Decision: 2026-12-07, user. The story follows the Betting part-two story, because all panel stories add keys to the same six catalogs and the same covered list.
- Decision: 2026-12-07, user. Risk is `low`. The story adds text and no mechanism. Only `risk: high` starts the thorough review.
