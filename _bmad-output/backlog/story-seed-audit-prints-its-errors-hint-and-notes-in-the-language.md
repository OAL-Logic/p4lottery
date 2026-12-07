---
type: story
title: "Seed-audit prints its errors, hint and notes in the language"
context: ["engine/cli/commands/seed_audit.py", "engine/i18n/locales/en.yaml", "tests/test_seed_audit.py", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-seed-panels-and-astronomical-bulletin-print-ephemeris-text-in-the-language.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Seed-audit prints its errors, hint and notes in the language

## Description

`./p4lottery seed-audit` prints its two error lines, its homologous-count words, its reproduce hint and its closing note in the selected language. With the ephemeris story, a `pt_br` or `zh_cn` run then shows no English prose, and a Brazilian game stops mixing Portuguese and English.

## Requirements

- **REQ-01 — Date error:** IF `--date` is not a valid date, THEN the command shall print the catalog error with the given value.
- **REQ-02 — Seed error:** IF the environmental seed fails, THEN the command shall print the catalog error with the cause.
- **REQ-03 — Homologous counts:** WHEN the homologous line prints, the command shall print the catalog words for the orbital, lunar and weekday counts.
- **REQ-04 — Reproduce hint:** WHEN the panel is printed, the command shall print the catalog reproduce hint with the game and the seed.
- **REQ-05 — Hint commands:** The reproduce hint shall name only commands that accept `--seed`.
- **REQ-06 — Closing note:** WHEN the hint prints, the command shall print the catalog note that the seed cannot change win probability.
- **REQ-07 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, every line of this story shall use that language.
- **REQ-08 — No English prose:** WHERE the active language is `pt_br` or `zh_cn`, the command shall print no English prose outside the listed notation.
- **REQ-09 — English text kept:** WHERE the active language is `en`, each catalog text shall equal today's text, except the known hint change.
- **REQ-10 — Exit codes kept:** The command shall exit with the same code as today in every language, including 1 for both errors.
- **REQ-11 — Data kept:** The command shall print the same seed, numbers, units and line order in every language.
- **REQ-12 — Literals kept:** The command shall print flag names, command names, `YYYY-MM-DD` and the units unchanged in every language.
- **REQ-13 — Existing tests:** The four tests in `tests/test_seed_audit.py` shall pass with the language pinned to `en`.
- **REQ-14 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-15 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-16 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` shall pass.

## Invariants & Boundaries

- Must not change: the seed, the environmental readings and the ephemeris block. The seed is a hash of English context values and stays identical in every language.
- Must not change: the panel text that the earlier stories translate: the labels, the title, and the period, season and regime names.
- Known display change: the hint today reads `lottery genetic-wheel <game> --seed N  or  lottery suggest <game> --seed N`. `suggest` has no `--seed` option, so the hint names `genetic-wheel` only.
- Out of scope: the Typer `--help` text, the `--locale` help text and the module docstring.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-10 | `seed-audit <game> --date not-a-date --locale pt_br` | Translated error with `not-a-date`, exit code 1 | Negative test |
| REQ-02, REQ-10 | Force `build_environmental_seed` to raise, with `--locale pt_br` | Translated error with the cause, exit code 1 | Negative test |
| REQ-03 | `--time 20:00 --locale pt_br`, adapter and strategy stubbed with a homologous result | The counts line holds the `pt_br` words and the stub numbers | Automated CliRunner test |
| REQ-04 to REQ-06 | `seed-audit <game> --date 2026-06-15 --locale pt_br` | Hint and closing note in `pt_br`, with the game and the seed | Automated CliRunner test |
| REQ-05 | Read the hint in `en` | It names `genetic-wheel` and no `suggest` | Automated test |
| REQ-07 | `P4_LOCALE=zh_cn`, no flag | The hint and the note are in Chinese | Automated test |
| REQ-08 | Same runs in `pt_br` and `zh_cn` | No English prose outside the listed notation, except listed cognates | Automated test |
| REQ-09 | Same runs in `en` | Text reads as today, except the hint | Automated test |
| REQ-11, REQ-12 | Runs in `en` and `pt_br` | Seed, numbers, units, order, flags and commands match | Automated test |
| REQ-13 | `pytest tests/test_seed_audit.py` | Four tests pass | Automated test |
| REQ-14 to REQ-16 | `pytest tests/test_i18n.py` | Parity, placeholder and English-text tests pass | Automated test |

Verify: `./p4lottery seed-audit <game> --date 2026-06-15 --locale zh_cn` prints no English prose, and `pytest tests/test_seed_audit.py tests/test_i18n.py` passes.

## References

- predecessor — _bmad-output/backlog/story-seed-panels-and-astronomical-bulletin-print-ephemeris-text-in-the-language.md, Invariants & Boundaries (out of scope list)
- guide — docs/user_guides/i18n.md

## Notes

- Literal inventory (5 new keys, each with 5 translations):
  - Errors: `Invalid --date '{date}'. Expected YYYY-MM-DD.` and `Environmental seed unavailable: {cause}`.
  - Counts: the words `Orbital`, `Lunar` and `Weekday` in the line `Orbital=N · Lunar=N · Weekday=N`, as one template.
  - Hint: `Reproduce with: lottery genetic-wheel {game} --seed {seed}`.
  - Note: `The seed changes WHICH valid combination a run lands on — it cannot change win probability.`
- Notation that stays: `--date`, `--seed`, `YYYY-MM-DD`, `lottery genetic-wheel`, `°C`, `mm`, `Kp` and the `=` signs.
- Finding: reproduced 2026-12-07. `seed-audit br/mega-sena` prints the panel in `pt_br`, because a Brazilian game defaults to `pt_br`. The hint and the closing note below the panel stay in English.
- Finding: `tests/test_seed_audit.py` has two failing tests today. `test_seed_audit_registered_and_runs` and `test_seed_audit_matches_build_environmental_seed_directly` assert English text, but the run defaults to `pt_br`. The catalog text also reads `Deterministic Seed:` with a capital S, and the test looks for `Deterministic seed:`. The story repairs both: it passes `--locale en` and matches the catalog text.
- Finding: the hint names `lottery suggest <game> --seed N`. `suggest --help` lists `--weather-seed` and no `--seed`, so the command would fail. `genetic-wheel` accepts `--seed`.
- Finding: `seed_audit.tide_label` and `seed_audit.ephem_title` are in all six catalogs, and this command never calls them. The ephemeris story reuses `tide_label` for `suggest`. The story leaves both keys as they are.
- Finding: the homologous block prints only when `--time` is set and the strategy returns a homologous result.
- Pitfall: the ephemeris block calls `adapter.fetch()`. Tests that set `--time` must stub the adapter and the strategy. A real run can write to the tracked files `data/lottery.db` and `data/inspections/br_lotofacil/2026.json`.
- Decision: 2026-12-07, user. Scope is every English line that `seed-audit` prints after the ephemeris story, except the help text and the docstring.
- Decision: 2026-12-07, user. The hint names `genetic-wheel` only. A separate fix would otherwise carry a wrong command into five translations.
- Decision: 2026-12-07, user. This story repairs the two failing tests, because they cover the same command and the same output.
- Decision: 2026-12-07, user. The story follows the ephemeris story, because both edit `seed_audit.py`.
