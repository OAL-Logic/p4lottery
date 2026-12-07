---
type: story
title: "Seed panels and the astronomical bulletin print ephemeris text in the language"
context: ["engine/cli/commands/suggest.py", "engine/cli/commands/seed_audit.py", "engine/cli/commands/news.py", "engine/cli/commands/materialize.py", "engine/modules/esoteric_pipeline.py", "engine/i18n/locales/en.yaml", "tests/test_cli_suggest_weather_seed.py", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-commands-print-the-moon-phase-name-in-the-locale.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Seed panels and the astronomical bulletin print ephemeris text in the language

## Description

The environmental seed panel of `suggest`, the ephemeris line of `seed-audit`, the bulletin of `news` and the banner of the `materialize` dashboard print their ephemeris text in the selected language. A `pt_br` or `zh_cn` run then shows period, season and vortex names and every label in that language.

## Requirements

- **REQ-01 — Diurnal period:** WHEN an ephemeris line prints the time of day, the command shall print the catalog name of the diurnal period.
- **REQ-02 — Season:** WHEN an ephemeris line prints the season, the command shall print the catalog season name of the celestial story.
- **REQ-03 — Vortex regime:** WHEN an ephemeris line or the bulletin prints the vortex regime, the command shall print the catalog regime text.
- **REQ-04 — Unknown value:** IF a lookup receives a value outside its known set, THEN it shall return that value unchanged.
- **REQ-05 — Seed panel text:** WHEN `suggest --weather-seed` prints the seed panel, the command shall print the catalog text for its title and its labels.
- **REQ-06 — Ephemeris line:** WHEN the seed panel holds an ephemeris line, the command shall print the catalog text for its eight labels.
- **REQ-07 — Seed note:** WHEN the seed panel prints, the command shall print the catalog seed note with the game name.
- **REQ-08 — Seed failure:** IF the environmental seed fails, THEN `suggest` shall print the catalog warning with the cause.
- **REQ-09 — Bulletin labels:** WHEN `news` prints the astronomical bulletin, the command shall print the catalog text for each of its labels.
- **REQ-10 — Bulletin failure:** IF the bulletin fails, THEN `news` shall print the catalog warning with the cause.
- **REQ-11 — Dashboard banner:** WHEN `materialize` writes the dashboard, the page shall show the catalog banner text with the catalog moon name.
- **REQ-12 — Dashboard data:** The dashboard shall keep the `EPH` data with the English values that it holds today.
- **REQ-13 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, each site of this story shall use that language.
- **REQ-14 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, each site shall print none of the inventory literals in English.
- **REQ-15 — English text kept:** WHERE the active language is `en`, each catalog text shall equal today's text, except the three known display changes.
- **REQ-16 — Data kept:** The ephemeris data and the environmental seed shall be identical in every language.
- **REQ-17 — Numbers kept:** Each site shall print the same numbers, units and line order in every language.
- **REQ-18 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-19 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-20 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` shall pass.
- **REQ-21 — Existing tests:** The tests in `tests/test_cli_suggest_weather_seed.py` shall pass with the language pinned to `en`.

## Invariants & Boundaries

- Must not change: the ephemeris data and the seed. `derive_seed` hashes the whole context, which holds `season`, `diurnal_period` and `vortex_regime`. A translated value at the source would change every seed. Translate at print time through a lookup on the English value.
- Must not change: the `seed-audit` labels. They already use the catalog. Only its three values change.
- Must not change: the `suggest` moon name, which the moon-name story owns, and the `esoteric_significance` panel, which this story leaves unchanged.
- Known display change: the `suggest` label `Lunar phase:` becomes the shared `Lunar Phase:`.
- Known display change: the `suggest` label `→ Deterministic seed:` becomes the shared `Deterministic Seed:`.
- Known display change: the dashboard banner `Seed SHA-256:` becomes the catalog text `Seed:`.
- Out of scope: the rest of the `seed-audit` English text. This covers the invalid-date and unavailable-seed errors, the `Reproduce with:` hint, the closing note and the `Orbital=`, `Lunar=` and `Weekday=` words.
- Out of scope: the rest of the `news` command: the bulletin panel text, the ingestion guide, the results table headers and the fixed demo values. They need their own story.
- Out of scope: the `suggest` esoteric-significance panel (`--esoteric-mode`) and the Typer `--help` text.
- Out of scope: zodiac sign names. `materialize` already translates them in all six catalogs.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 to REQ-04 | Call each lookup for every known value in `en`, `pt_br` and `zh_cn`, and for `Foo` | The catalog text, and `Foo` unchanged | Automated unit test |
| REQ-05 to REQ-08 | `suggest <game> --weather-seed --locale pt_br`, with adapter, strategy and environment stubbed, then with the seed build forced to fail | Panel holds the `pt_br` title, labels, note and warning | Automated CliRunner test |
| REQ-01 to REQ-03 | `seed-audit <game> --date <date> --time 20:00 --locale pt_br`, with adapter stubbed | The ephemeris line holds the `pt_br` period, season and regime | Automated CliRunner test |
| REQ-09, REQ-10 | `news --locale pt_br`, with adapter stubbed, then with the seed build forced to fail | Bulletin holds the `pt_br` labels and warning | Automated CliRunner test |
| REQ-11, REQ-12 | `generate_html_materialization_chamber` with `pt_br` and a fixed ephemeris | Page holds the `pt_br` banner and the English `EPH` data | Automated test |
| REQ-13 | `P4_LOCALE=zh_cn`, no flag | The sites are in Chinese | Automated test |
| REQ-14 | Same runs in `pt_br` and `zh_cn` | No inventory literal in English, except listed cognates | Automated test |
| REQ-15 | Same runs in `en` | Text reads as today, except the three known changes | Automated test |
| REQ-16, REQ-17 | `build_environmental_seed` and the panels in `en` and `pt_br` | Same data, seed, numbers, units and order | Automated test |
| REQ-18 to REQ-20 | `pytest tests/test_i18n.py` | Parity, placeholder and English-text tests pass | Automated test |
| REQ-21 | `pytest tests/test_cli_suggest_weather_seed.py` | Five tests pass | Automated test |

Verify: `./p4lottery seed-audit <game> --time 20:00 --locale zh_cn` shows the period, season and regime in Chinese, and `pytest tests/test_i18n.py tests/test_cli_commands_smoke.py` passes.

## References

- predecessor — _bmad-output/backlog/story-commands-print-the-moon-phase-name-in-the-locale.md, Invariants & Boundaries (out of scope list)
- predecessor — _bmad-output/backlog/story-detect-patterns-prints-celestial-and-metric-names-in-the-locale.md, REQ-03 (season names)
- source — engine/modules/esoteric_pipeline.py, `calculate_celestial_ephemeris` and `derive_seed`
- guide — docs/user_guides/i18n.md

## Notes

- Literal inventory (about 21 new keys, each with 5 translations):
  - Diurnal periods (4): `Morning`, `Afternoon`, `Evening/Nocturnal`, `Late Night`.
  - Vortex regimes (3): `Severe Convective / Tornado-Vortex Alert`, `Moderate Baroclinic / Storm Instability`, `Stable / Laminar Atmospheric Flow`.
  - `suggest` seed panel (3): title `🌍 Environmental Seed (--weather-seed)`, the seed note, and the unavailable warning.
  - `news` bulletin (11): `Target Draw Date:`, `Illumination:`, `Solar Ecliptic Lon:`, `Earth Heliocentric:`, `Earth Orbital Speed:`, `Earth-Sun Distance:`, `Atmospheric Vortex:`, `Index:`, `Geomagnetic Solar Kp:`, `Quiet / Low Jitter`, and the unavailable warning.
- Reused keys, no new text: the `seed_audit` labels for time, season, moon, sun, earth, earth-sun, sidereal, vortex, date, coordinates, temperature, precipitation, solar and tide; `seed_audit.lunar_label` for the `news` label `Lunar Phase:`; the four season names of the celestial story; the moon names of the moon-name story; and `materialize.banner`, which exists in all six catalogs and has no caller today.
- Notation that stays: `φ`, `°`, `%`, `km/h`, `hPa`, `AU`, `km/s`, `Kp`, `SHA-256` and the flag name `--weather-seed`.
- Finding: the eight `suggest` ephemeris labels equal the `seed_audit` catalog text exactly. Reuse needs no display change there.
- Finding: the `news` bulletin shows fixed demo values: the target `2026-10-29 20:30 BRT`, `Illumination: 84.3%` and `(Quiet / Low Jitter)`. The date is past. Translating the labels leaves this defect as it is. A separate story or fix handles it.
- Finding: the dashboard builds its banner in a script from `EPH`, so it shows English names whatever the language. The story builds the banner text in Python from `materialize.banner` and keeps `EPH` as data. The `pt_br` banner text holds a fixed `BRT` label.
- Finding: `seed-audit`, `suggest` and `news` take `--locale`. `materialize` resolves its language inside the HTML builder, with the `br/mega-sena` default, which gives `pt_br` unless a flag or `P4_LOCALE` says otherwise.
- Finding: `tests/test_cli_suggest_weather_seed.py` asserts the panel text `Environmental Seed` and `Deterministic seed`. Its five tests pass today only because `suggest` prints the panel in English in every language, and a Brazilian game defaults to `pt_br`. Once the panel is translated, the tests fail unless they pass `--locale en` and match the catalog text `Deterministic Seed:`.
- Pitfall: tests must stub the adapter and the environmental inputs. A real `seed-audit`, `suggest` or `news` run fetches draws and can write to the tracked files `data/lottery.db` and `data/inspections/br_lotofacil/2026.json`.
- Decision: 2026-12-07, user. The story covers the ephemeris displays: values at three sites, the `suggest` seed panel, the `news` bulletin labels and the dashboard banner. The rest of `news` and `seed-audit` become later stories.
- Decision: 2026-12-07, user. Values are looked up on the English string, as in the moon-name story. Data and seed stay English.
- Decision: 2026-12-07, user. The `suggest` panel reuses the shared `seed_audit` labels and accepts two display changes.
- Decision: 2026-12-07, user. The story comes after the moon-name story, because both edit the same ephemeris lines in `suggest`, `seed_audit`, `news` and `materialize`.
