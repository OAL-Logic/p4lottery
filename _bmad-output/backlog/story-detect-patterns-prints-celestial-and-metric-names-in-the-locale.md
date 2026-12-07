---
type: story
title: "Detect-patterns prints celestial and metric names in the language"
context: ["engine/modules/esoteric_pipeline.py", "engine/strategies/fun/moon_phase.py", "engine/cli/commands/detect_patterns.py", "engine/i18n/locales/en.yaml", "tests/test_esoteric_pipeline.py", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-detect-patterns-stability-and-overlay-section-prints-all-labels-from-the-locale-catalog.md"]
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Detect-patterns prints celestial and metric names in the language

## Description

`./p4lottery detect-patterns` prints moon phase, season, weekday, regime and metric names in the selected language. After this story and its three predecessors, a `pt_br` or `zh_cn` run shows no English prose in the command.

## Requirements

- **REQ-01 — Phase names:** WHEN view 1 or the twin-moments table prints a moon phase, the command shall print the catalog name of that phase.
- **REQ-02 — Overlay phase rows:** WHEN the `Moon Phase` overlay prints a bucket row, the command shall print the catalog name of that phase.
- **REQ-03 — Season names:** WHEN view 3 prints its season regime, the command shall print the catalog name of the season.
- **REQ-04 — Weekday names:** WHEN view 3 prints its weekday regime, the command shall print the catalog weekday name, not the system-locale name.
- **REQ-05 — Regime labels:** WHEN view 3 prints a regime row, the command shall print the catalog label of that regime with its values.
- **REQ-06 — Metric names:** WHEN view 2 prints a metric row, the command shall print the catalog name of that metric.
- **REQ-07 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, the command shall print none of the inventory names in English.
- **REQ-08 — English text kept:** WHERE the active language is `en`, each catalog text shall equal the text that the command prints today.
- **REQ-09 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-10 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-11 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` shall pass.
- **REQ-12 — Result kept:** The correlation analysis shall return every existing key and value unchanged in every language.
- **REQ-13 — Numbers kept:** The number rankings and surgical variations shall equal today's output for Mega-Sena 6/60, Lotofácil 15/25 and Powerball 5/69+1/26.
- **REQ-14 — Other callers kept:** Every other caller of `phase_name` shall print the same English text as today.
- **REQ-15 — Order kept:** The command shall print overlay rows and view rows in the same order in every language.
- **REQ-16 — Export kept:** The `--export-md` file shall be identical in every language.

## Invariants & Boundaries

- Must not change: any number, ranking, seed or ticket that the pipeline produces. This story changes display text only. `generate_surgical_variations` also feeds `omni` and the Caixa dispatcher.
- Must not change: dictionary keys that code reads, such as the phase and structural-metric labels. Translate at print time. Add fields to the result only if the print step needs them.
- Out of scope: the 8-phase table in `omni`, which has English headers of its own. It gets its own story.
- Out of scope: other commands that call `phase_name` (`log`, `next-draw`, `alert`, `scan`, `news`, seed audit), zodiac sign names and the ephemeris banner values. They need a later story on celestial names in other commands. This story creates the shared catalog names that story reuses.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 to REQ-06 | `detect-patterns <game> --esoteric all --target-date <date> --locale pt_br` | Output holds the `pt_br` text of phases, season, weekday, regimes and metrics | Automated CliRunner test |
| REQ-07 | Same run with `pt_br` and `zh_cn` | Output holds none of the inventory names in English, except listed cognates | Automated test |
| REQ-08 | Same run with `--locale en` | Output holds each name as printed today | Automated test |
| REQ-04 | A target date on each weekday, run under a non-English system language | The weekday follows `--locale`, not the system | Automated test |
| REQ-09 to REQ-11 | `pytest tests/test_i18n.py` | Parity, placeholder and English-text tests pass | Automated test |
| REQ-12, REQ-13 | Run `analyze_historical_correlations` and `generate_surgical_variations` on three archetypes before and after | Same data and numbers | Automated test against saved output |
| REQ-14 | `phase_name(<date>)` and each caller's output | Same English text as today | Automated test |
| REQ-15, REQ-16 | `--export-md` and row order in `en` and `pt_br` | Files and order identical | Automated test |

Verify: `./p4lottery detect-patterns <game> --esoteric all --target-date <date> --locale zh_cn` prints no English prose, and `pytest tests/test_i18n.py tests/test_esoteric_pipeline.py tests/test_cli_commands_smoke.py` passes.

## References

- predecessor — _bmad-output/backlog/story-detect-patterns-stability-and-overlay-section-prints-all-labels-from-the-locale-catalog.md, Invariants & Boundaries (out of scope list)
- deferred work — _bmad-output/initiative-lottery-engine/deferred-work.md, DW-32
- guide — docs/user_guides/i18n.md

## Notes

- Literal inventory (29 names, each with 5 translations):
  - Moon phases (8): New Moon, Waxing Crescent, First Quarter, Waxing Gibbous, Full Moon, Waning Gibbous, Last Quarter, Waning Crescent.
  - Seasons (4): Spring, Summer, Autumn, Winter.
  - Weekdays (7): Monday to Sunday.
  - Regime labels (5): `Lunar Window (…)`, `Tidal Regime (…)`, `Earth/Sun Orbit (…)`, `Season (…)`, `Weekday (…)`, each a template with values.
  - Metric names (5): Lunar Illumination, Lunar Perigee Proximity, Gravitational Tidal Intensity, Solar/Earth Orbital Cosine, Earth Orbital Velocity, each with its range or unit note.
- Notation that stays: `φ`, `λ☉`, `λ⊕`, `km/s` and the range text `0=New..1=Full` and `0=Apogee..1=Perigee`.
- Decision: 2026-12-07, user. Risk is `medium`. The story changes display text only, and REQ-13 pins the numbers. Only `risk: high` starts the thorough review.
- Decision: 2026-12-07, user. Scope is the labels that `detect-patterns` prints from the pipeline and from `phase_name`. The `omni` phase table and the other callers become later stories.
- Decision: 2026-12-07, user. One story holds all 29 names, because they share one result structure and one print path.
- Decision: 2026-12-07, user. This story comes last in the detect-patterns chain, because it edits rows that the three earlier stories also touch.
