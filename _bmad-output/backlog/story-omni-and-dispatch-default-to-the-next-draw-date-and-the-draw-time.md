---
type: story
title: "omni and dispatch default to the next draw date and the draw time"
context: ["engine/cli/main.py", "engine/cli/commands/omni.py", "engine/modules/dispatch/base.py", "engine/modules/dispatch/caixa.py", "engine/cli/commands/news.py", "tests/test_omni_generator.py", "tests/test_caixa_dispatch.py"]
after: ["story-news-prints-the-next-draw-estimated-jackpot-and-lunar-illumination-from-live-data.md"]
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# omni and dispatch default to the next draw date and the draw time

## Description

`./p4lottery omni` and `./p4lottery dispatch` start from a fixed target date, `2026-10-29`. The date is past. The two commands use it for the lunar, solar and orbital context and for the seed of the bets, so a run with no `--target-date` computes for a draw that already happened. `omni` also defaults to the draw time `20:30`, while `dispatch` and the Caixa draw use `20:00`. This story makes the date default to the next draw of the game and the time default to `20:00`. An explicit `--target-date` or `--time` keeps working as before.

## Requirements

- **REQ-01 — Omni date:** WHEN `omni` runs with no `--target-date`, the command shall use the next draw date of its lottery argument.
- **REQ-02 — Dispatch date:** WHEN `dispatch` builds a package with no `--target-date`, the command shall use the earliest next draw date of the package games.
- **REQ-03 — Date sources:** WHEN a command needs the next draw date, it shall read the adapter next-draw data first and the registry `draw_days` second.
- **REQ-04 — No date:** IF neither source gives a date, THEN the command shall use today's date and print the catalog note.
- **REQ-05 — Given date:** WHEN `--target-date` is given, the command shall use it as written on every code path.
- **REQ-06 — Draw time:** WHEN `omni` or `dispatch` runs with no `--time`, the command shall use the draw time `20:00`.
- **REQ-07 — Chosen values shown:** The context panel of `omni` shall show the date and time that the command uses.
- **REQ-08 — Chosen values passed:** WHERE `--export`, `--materialize` or `--playwright` runs, the command shall pass on the chosen date and time, never an unset value.
- **REQ-09 — No fixed values:** The omni and dispatch modules shall hold no fixed target date and no `20:30` default.
- **REQ-10 — Help text:** WHEN a help screen shows the date or time option of `omni` or `dispatch`, the text shall state the real default.
- **REQ-11 — Help catalogs:** IF the six catalogs already hold help text for these options, THEN they shall hold the new text in every language.
- **REQ-12 — Archetypes:** The date rule shall give the expected date for Mega-Sena 6/60, Lotofácil 15/25, Powerball 5/69+1/26 and a game with no draw days.
- **REQ-13 — Options kept:** The CLI shall keep the names, short flags and formats of the date and time options of both commands.
- **REQ-14 — Output kept:** WHEN an explicit date and time are given, the CLI shall print and write the same output as before this story.
- **REQ-15 — Catalog parity:** The six catalogs shall hold the same new key with the same placeholders.
- **REQ-16 — Tests pass:** The parity, placeholder, English-text and drift tests in `tests/test_i18n.py` and the new tests shall pass.

## Invariants & Boundaries

- Must not change: an explicit `--target-date` or `--time`, the draws, the tickets for a given date and time, and the option names.
- Must not change: the assisted design of `dispatch`. It opens a visible browser, and the user logs in and pays. This story changes a default only.
- Must not add: a request of its own. `omni` and `dispatch` call the next-draw method of the news story and no other source.
- Must not add: Caixa field names to `omni` or `dispatch`. They stay in `engine/adapters/br/`.
- Known display change: with no `--time`, `omni` shows `20:00` in place of `20:30`.
- Known display change: with no `--target-date`, both commands show the next draw date in place of `2026-10-29`. The tickets for that date differ.
- Out of scope: `materialize`, which already defaults to today with `20:00`, and the `detect-patterns` default `20:00`.
- Out of scope: the default of `ContextEngine` and the dual-core strategy, and the date-only time `20:30`. See the Findings.
- Out of scope: the `news` command. The news static values story owns it.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-03 | `omni br/mega-sena` with no date, adapter stubbed with next draw 2026-12-10 and a fixed clock | The context panel shows 2026-12-10 | Automated CliRunner test |
| REQ-02 | Dispatch package with `br/mega-sena` next 2026-12-10 and `br/lotofacil` next 2026-12-09 | The package uses 2026-12-09 | Automated test |
| REQ-03 | Adapter gives no date; `br/mega-sena` with the clock on a Wednesday | The date is the Thursday of the registry rule | Automated test |
| REQ-04 | `omni <game>` with a game that has no draw days and no adapter date | The panel shows today's date and the note is printed | Automated test |
| REQ-05 | `omni br/mega-sena --target-date 2027-01-05` and the same on the `dispatch --materialize` path | The date is 2027-01-05 in the panel, the export and the materialize call | Automated test |
| REQ-06 | `omni` and `dispatch` with no `--time` | The time is `20:00` in the panel, the request and the argv | Automated test |
| REQ-07, REQ-08 | `omni` with `--export`, then with `--playwright` and `--materialize` stubbed | The panel, the export name and the calls hold the chosen date and time | Automated test |
| REQ-09 | Search `main.py`, `omni.py`, `base.py` and `caixa.py` for `2026-10-29` and `20:30` | No hit | Manual read |
| REQ-10 | `./p4lottery omni --help` and `./p4lottery dispatch --help` | The date text says next draw; the omni time text says `20:00` | Automated test |
| REQ-11 | Compare the `en` catalog text of the options with the decorators, if the keys exist | The drift test passes, and the five other catalogs hold the new text | Automated test |
| REQ-12 | Run the date rule for Mega-Sena, Lotofácil, Powerball and a game with no draw days | Dates from the adapter, the adapter, the registry and today | Automated test |
| REQ-13 | List name, flags, default and type of both options of both commands from the click tree before and after the change | Names, short flags and types are equal; only the two defaults change | Automated test |
| REQ-14 | `omni br/mega-sena --budget 40 --target-date 2026-10-29 --time 20:30 --export <file>` before and after | Same tickets and same audit | Automated test |
| REQ-15, REQ-16 | `pytest tests/test_i18n.py tests/test_omni_generator.py tests/test_caixa_dispatch.py` | All tests pass | Automated test |

Verify: `./p4lottery omni br/mega-sena` shows the next draw date and `20:00` in its context panel, and `pytest tests/test_i18n.py tests/test_omni_generator.py tests/test_caixa_dispatch.py` passes.

## References

- predecessor — _bmad-output/backlog/story-news-prints-the-next-draw-estimated-jackpot-and-lunar-illumination-from-live-data.md, Notes (the next-draw method and the draw time constant)
- related — _bmad-output/backlog/story-primary-help-panel-commands-print-their-help-in-the-language.md, REQ-08 (pins the old `omni` values)
- source — engine/cli/main.py, the `omni` and `dispatch` decorators
- source — engine/modules/dispatch/base.py and caixa.py, the request and the package builder

## Notes

- Evidence, read on 2026-12-08:
  - Six places hold the fixed date: the `omni` and `dispatch` decorators in `main.py`, the `omni` function in `omni.py`, `DispatchRequest` in `base.py`, and `construir_pacote_dinamico` and the argparse default in `caixa.py`.
  - Two places hold `20:30` as a default: `main.py` and `omni.py`. Four places hold `20:00` for `dispatch`: `main.py`, `base.py` and two in `caixa.py`.
  - Four help texts name the old default: the `omni` date and time in `main.py` and `omni.py`, the `dispatch` date in `caixa.py` (Portuguese), and the Primary story pins the `omni` pair.
  - The registry gives `draw_days` for 10 of 224 games. 214 games have no weekday rule.
- Finding: `materialize` already defaults to an empty date, which means today, and `caixa.py` already treats an empty date as today. The new default is therefore a second rule beside today, and the no-date case falls back to it.
- Finding: the package of `dispatch` holds bets for two games, Mega-Sena and Lotofácil, under one date. The two games draw on different days, so one date cannot be the next draw of both. The story picks the earliest.
- Finding: `omni` keeps the date in a file name, `.scratch/omni_<game>_<date>.json`, for `--playwright`. An unset date would give a bad name, so REQ-08 covers it.
- Finding: the dual-core code has its own defaults. `DEFAULT_TARGET_ISO` is `2026-01-01T20:00:00-03:00`, a date-only string gets `T20:30`, and a parse failure falls back to `2026-10-29 20:30`. They apply when a caller passes no date, such as `suggest --strategy dual_core`. Read from the code, not run. A later story can fix them.
- Finding: the fetch cooldown of the Caixa adapter is 4 hours and skips the request. The next-draw data may then be missing, and the registry rule gives the date. Special draws and holidays can differ from the weekday rule.
- Finding: `test_dispatch_disarms_alarm` builds `DispatchRequest(dry_run=True)` and stubs `main`, so the default request never reaches the package builder in that test. The two omni CLI tests pass `--target-date` and stay valid.
- Pitfall: the click default moves from a string to `None`. Tests that read the default from the click tree before and after must expect the change.
- Pitfall: a real `omni` or `dispatch` run fetches draws and can write to the tracked files `data/lottery.db` and `data/inspections/br_lotofacil/2026.json`. Tests stub `get_adapter`, the next-draw method and the clock.
- Pitfall: if the help stories are built first, their catalogs hold the old text of these options. REQ-11 makes this story update them, and the drift test fails otherwise.
- Decision: 2026-12-08, user. Scope is `omni` and `dispatch`, with the request, the package builder and the argparse entry of the Caixa dispatcher. `materialize`, `detect-patterns` and the dual-core defaults stay out.
- Decision: 2026-12-08, user. The default date is the next draw date of the game. `dispatch` takes the earliest date of its package games. The source order is the adapter data first and the registry `draw_days` second, as in the news story.
- Decision: 2026-12-08, user. When neither source gives a date, the command uses today and prints one catalog note. It does not stop, because 214 of 224 games have no weekday rule.
- Decision: 2026-12-08, user. The default draw time is `20:00`, from the constant of the news story. `dispatch` keeps `20:00`. `omni` moves from `20:30`.
- Decision: 2026-12-08, user. The unset value is `None` in the CLI and in `DispatchRequest`, and the help text states the real default. The help text is `Target draw date YYYY-MM-DD (default: next draw)` for both commands, and `omni --time` says `(default: 20:00)`.
- Decision: 2026-12-08, user. The Primary story keeps its `omni` help requirement but stops pinning `2026-10-29` and `20:30`. REQ-08 changes in the same commit as this story, and this story owns the three help texts.
- Decision: 2026-12-08, user. The story follows the news static values story, because it reuses the next-draw method and the draw time constant that story adds. Risk is `medium`, because `dispatch` is the path that stages bets, and a shared date rule is new.
