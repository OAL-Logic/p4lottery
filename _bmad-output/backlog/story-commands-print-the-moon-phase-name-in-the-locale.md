---
type: story
title: "Commands print the moon phase name in the language"
context: ["engine/cli/commands/log.py", "engine/cli/commands/trend.py", "engine/cli/commands/next_draw.py", "engine/cli/commands/scan.py", "engine/cli/commands/daily.py", "engine/cli/commands/suggest.py", "engine/cli/commands/seed_audit.py", "engine/cli/commands/news.py", "engine/cli/commands/materialize.py", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-detect-patterns-prints-celestial-and-metric-names-in-the-locale.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Commands print the moon phase name in the language

## Description

Nine commands print a moon phase name such as `Waxing Gibbous`. After this story, each of them prints the catalog name for the selected language. A `pt_br` or `zh_cn` run then shows no English moon name, and no stored data changes.

## Requirements

- **REQ-01 — Shared lookup:** The commands shall print each moon phase name from one shared lookup that maps the English name to its catalog text.
- **REQ-02 — Unknown name:** IF the lookup receives a name outside the eight known names, THEN it shall return that name unchanged.
- **REQ-03 — Log:** WHEN `log` prints its confirmation line or `log-view` prints its table, the command shall print the catalog moon name.
- **REQ-04 — Trend:** WHEN `trend` prints the Moon column, the command shall print the full catalog name.
- **REQ-05 — Condition scans:** WHEN `next-draw`, `scan` or `daily` prints the esoteric layer detail, the command shall print the catalog moon name.
- **REQ-06 — Suggest:** WHEN `suggest` prints a moon phase in its ephemeris line, bucket panel, metadata line or evidence panel, the command shall print the catalog name.
- **REQ-07 — Seed audit:** WHEN `seed-audit` prints its ephemeris line, the command shall print the catalog moon name.
- **REQ-08 — News:** WHEN `news` prints the astronomical bulletin, the command shall print the catalog moon name, also for the fallback name.
- **REQ-09 — Materialize:** WHEN `materialize` prints its ephemeris banner, the command shall print the catalog moon name.
- **REQ-10 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, each site of this story shall use that language.
- **REQ-11 — No English names:** WHERE the active language is `pt_br` or `zh_cn`, each site shall print none of the eight names in English.
- **REQ-12 — English text kept:** WHERE the active language is `en`, each site shall print the text that it prints today, except the known `trend` change.
- **REQ-13 — Stored data kept:** The log record, the strategy metadata, the `data-payload` value and the `celestial_ephemeris` data shall hold the English name in every language.
- **REQ-14 — Seed kept:** The environmental seed shall be identical in every language.
- **REQ-15 — Scores kept:** The layer scores and verdicts of `next-draw`, `scan`, `daily`, `alert` and `watchlist` shall be identical in every language.
- **REQ-16 — Files kept:** The `--export-md` files and log files of these commands shall be identical in every language.
- **REQ-17 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` shall pass.

## Invariants & Boundaries

- Must not change: any name that code compares or stores. `alert`, `next-draw`, `scan`, `daily` and `watchlist` score the esoteric layer with `moon_name in ("New Moon", "Full Moon")`. Translate at print time only.
- Must not change: the environmental seed. `derive_seed` hashes the whole context, which holds `celestial_ephemeris.lunar_phase_name`. A translated name at the source would change every seed.
- Must not change: the files that these commands write. The log JSONL record, the `moon_phase:` frontmatter of `scan`, the `data-payload` of `daily` and the Markdown table cells keep the English name. A rule for the language of appended reports comes later.
- Must not change: the `detect-patterns`, `omni` and `management` output. Other stories own it.
- Known display change: the `trend` Moon column cuts the name to 10 characters today, so `Waxing Gibbous` reads `Waxing Gib`. The column now shows the full name in every language, including `en`.
- Out of scope: the other English text around the name. This covers the labels of the `suggest` ephemeris line, the season, diurnal-period and vortex values, zodiac signs, the `news` bulletin labels and the dashboard script that `materialize` generates.
- Out of scope: the `cockpit` widget, which has its own four-name list and a separate UI.
- Out of scope: native-speaker review of the translations. This story adds none. The celestial story owns them.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02 | Call the lookup for the eight names in `en`, `pt_br` and `zh_cn`, and for `Foo` | The catalog text for each name, and `Foo` unchanged | Automated unit test |
| REQ-03, REQ-04 | `--locale pt_br trend` and `--locale pt_br log-view` on a temporary JSONL log with `moon_phase: "Full Moon"` | Both tables hold the `pt_br` name in full | Automated CliRunner test |
| REQ-03 | `--locale pt_br log`, adapter stubbed, `phase_name` patched to `Full Moon` | The confirmation line holds the `pt_br` name | Automated CliRunner test |
| REQ-05 | `--locale pt_br` on `next-draw`, `scan` and `daily`, adapter stubbed, `phase_name` patched | The esoteric layer detail holds the `pt_br` name | Automated CliRunner test |
| REQ-06 to REQ-09 | `--locale pt_br` on `suggest`, `seed-audit`, `news` and `materialize`, with a fixed target date and dispatch stubbed | Each site holds the `pt_br` name | Automated CliRunner test |
| REQ-10 | `P4_LOCALE=zh_cn`, no flag | The names are in Chinese | Automated test |
| REQ-11 | Same runs in `pt_br` and `zh_cn` | No site holds an English name, except listed cognates | Automated test |
| REQ-12 | Same runs in `en` | Text reads as today, except the `trend` column | Automated test |
| REQ-13, REQ-16 | `log`, `daily` and `scan --export-md` in `en` and `pt_br` | Log record, frontmatter, payload and files are byte-identical | Automated test |
| REQ-14 | `build_environmental_seed` in `en` and `pt_br` | Same seed and same `lunar_phase_name` | Automated test |
| REQ-15 | Same runs in `en` and `pt_br` | Scores and verdicts match, for a `Full Moon` and a `Waning Crescent` date | Automated test |
| REQ-17 | `pytest tests/test_i18n.py` | Parity, placeholder and English-text tests pass | Automated test |

Verify: `./p4lottery seed-audit <game> --time 20:00 --locale zh_cn` prints the moon name in Chinese in its ephemeris line, and `pytest tests/test_i18n.py tests/test_cli_commands_smoke.py` passes.

## References

- predecessor — _bmad-output/backlog/story-detect-patterns-prints-celestial-and-metric-names-in-the-locale.md, Invariants & Boundaries (out of scope list), REQ-14
- source — engine/strategies/fun/moon_phase.py, `phase_name`
- source — engine/modules/esoteric_pipeline.py, `derive_seed`
- guide — docs/user_guides/i18n.md

## Notes

- Sites (9 commands). Names print at:
  - `log.py:240` (`log`) and `:297` (`log-view`); `trend.py:213`.
  - `next_draw.py:100`; `scan.py:255`; `daily.py:166`.
  - `suggest.py:366`, `:396`, `:760` and `:869`; `seed_audit.py:76`; `news.py:101`; `materialize.py:363`.
- No new catalog keys. The celestial story adds the eight names. This story only wires its lookup into the nine commands. If that story keeps the lookup local to `detect-patterns`, this story moves it to a shared module first.
- Finding: `seed-audit` prints the ephemeris line only when `--time` is set. `news`, `suggest` and `seed-audit` have their own `--locale`. The other commands use the root `--locale` or `P4_LOCALE`.
- Finding: `alert` and `watchlist` call `phase_name` only to score the esoteric layer and never print it. They need a score test, not a display change.
- Finding: `daily` stores the name in three files. The JSONL log gets `moon_phase`, the report frontmatter gets `data-payload` with `moon`, and the report table gets the detail string. `scan` stores it in the `moon_phase:` frontmatter and the table. `log` writes it into its Markdown row. The builder prints the translated name to the console and keeps the English detail string for the files.
- Finding: `scan` builds `fairness_p` in its frontmatter by parsing the fairness detail string. A detail string is data as well as display, so a test must check the frontmatter after the change.
- Finding: `strategies/fun/moon_phase.py` and `strategies/statistical/primes.py` put the English name in strategy metadata. `suggest` prints it. Nothing else prints it. No code in `engine/` reads `HybridPredictionResult.moon_phase_name`.
- Finding: `news.py:101` prints `Illumination: 84.3%` as a fixed text for every date. This is a separate defect. It is out of scope here.
- Finding: the `management` helper and the `omni` context panel use a four-name moon list. The eight-name list here is a different vocabulary and stays apart.
- Pitfall: tests must stub the adapter and patch `phase_name` or the date. A real `scan`, `daily` or `log` run fetches new draws and writes to the tracked files `data/lottery.db` and `data/inspections/br_lotofacil/2026.json`. `log` and `daily` also append to a JSONL log, so tests must pass a temporary path.
- Decision: 2026-12-07, user. Scope is the moon phase name only. The season, diurnal-period, vortex and zodiac values and the other labels of the same lines become one later story.
- Decision: 2026-12-07, user. The files and logs keep the English name, as the `detect-patterns` export story rules for its own report.
- Decision: 2026-12-07, user. The `trend` column shows the full name. The 10-character cut would split a translated name mid-word.
- Decision: 2026-12-07, user. The story adds no keys and follows the celestial story.
