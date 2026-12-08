---
type: story
title: "News prints the next draw, the estimated jackpot and the lunar illumination from live data"
context: ["engine/cli/commands/news.py", "engine/adapters/__init__.py", "engine/adapters/br/caixa_base.py", "engine/cli/commands/calendar_export.py", "engine/i18n/locales/en.yaml", "tests/test_omni_generator.py", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-news-prints-its-panel-ingestion-guide-and-results-table-in-the-language.md"]
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# News prints the next draw, the estimated jackpot and the lunar illumination from live data

## Description

`./p4lottery news` stops printing fixed example values. Today it shows a target draw of 2026-10-29, a jackpot dictionary that nobody updates, a lunar illumination of 84.3% and the text `Quiet / Low Jitter` for every Kp value. This story reads the next draw date and the estimated prize from the Caixa data, computes the illumination from the printed phase, and picks the Kp text from the reading. A missing value prints as not available, and never as an invented number.

## Requirements

- **REQ-01 — Target draw:** WHEN `news` prints the bulletin, the command shall use the earliest next draw date of the listed games as the target date.
- **REQ-02 — Caixa date:** WHEN the Caixa data of a game gives a next draw date, the command shall read that date.
- **REQ-03 — Registry date:** IF the Caixa data gives no next draw date, THEN the command shall use the next weekday in the registry `draw_days`.
- **REQ-04 — No date:** IF neither source gives a date, THEN the command shall print the catalog warning with the catalog cause and no bulletin.
- **REQ-05 — Target line:** WHEN the bulletin prints, the target line shall show the chosen date, the draw time and `BRT`.
- **REQ-06 — Context date:** The environmental context and the ephemeris shall use the chosen date and draw time.
- **REQ-07 — Illumination:** WHEN the bulletin prints the lunar phase, the command shall compute the illumination from the printed phase fraction.
- **REQ-08 — Kp band:** WHEN the bulletin prints the Kp value, the command shall print the overlay text of its Kp band.
- **REQ-09 — Estimate:** WHEN the Caixa data gives an estimate for a listed game, the table shall print it in the form `R$ 1.234.567,89`.
- **REQ-10 — Estimate fallback:** IF the Caixa data gives no estimate, THEN the table shall print the catalog text to check the Caixa portal.
- **REQ-11 — No invented values:** IF an ephemeris or environment value is missing, THEN the bulletin shall print the catalog not-available text and no number.
- **REQ-12 — No fixed values:** The module shall hold no fixed jackpot estimate, target date or illumination value.
- **REQ-13 — Adapter default:** The adapter base shall return no next-draw data unless an adapter overrides the method.
- **REQ-14 — Caixa adapter:** WHEN a Caixa adapter reads the latest draw, it shall return the next draw date and the estimate.
- **REQ-15 — Request failure:** IF the Caixa request fails or times out, THEN `news` shall use the fallbacks of REQ-03 and REQ-10 and exit with code 0.
- **REQ-16 — Draws kept:** The adapters shall return the same draws and store the same rows as before this story.
- **REQ-17 — Data kept:** The command shall print the same dates, times, numbers and amounts in every language.
- **REQ-18 — English text kept:** WHERE the active language is `en`, each line shall read as the earlier news stories print it, except the known display changes.
- **REQ-19 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-20 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-21 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` and the new tests shall pass.

## Invariants & Boundaries

- Must not change: the draws, the draw numbers, the `--locale` routing, the draw fetch and the 4-hour fetch cooldown. The new read adds no write.
- Must not change: the bulletin and table labels. The earlier news stories own them. This story changes values only.
- Known display change: the target line shows the next draw date and `20:00` in place of `2026-10-29 20:30:00 BRT`.
- Known display change: the `Estimated Jackpot` column shows the live estimate in place of `R$ 105.000.000,00`, `R$ 1.700.000,00` and `R$ 4.200.000,00`.
- Known display change: `Illumination` shows the computed value in place of `84.3%`.
- Known display change: the fixed text `(Quiet / Low Jitter)` becomes the overlay text of the Kp band. The key of the fixed text goes away in all six catalogs.
- Must keep: the jurisdiction isolation of the project. The Caixa field names stay in `engine/adapters/br/`, and `news` never names them.
- Out of scope: the `omni` and `dispatch` defaults `2026-10-29` and `20:30`, and their help text. They are option defaults, and the Primary help story pins them as literals.
- Out of scope: the Kp reading itself and its fallback `3.0`. See the Findings.
- Out of scope: the moon phase name, the bulletin labels and the table labels.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02, REQ-05, REQ-06 | `news --locale pt_br` with no game, three stubbed adapters with next draws 2026-12-10, 2026-12-09 and 2026-12-11, and the environment builder capturing its arguments | The builder receives 2026-12-09 and `20:00`; the target line reads `2026-12-09 20:00:00 BRT` | Automated CliRunner test |
| REQ-03 | Stub the next-draw data as none, `draw_days` of Tuesday and Thursday, and the clock at Wednesday 2026-12-09 | The target is Thursday 2026-12-10 | Automated test |
| REQ-04 | Stub both sources as none | The catalog warning with the cause, no bulletin panel, exit code 0 | Negative test |
| REQ-07 | Stub the phase fraction to 0.0, 0.25 and 0.5 | The illumination reads 0.0%, 50.0% and 100.0% | Automated test |
| REQ-08 | Stub Kp to 2.0, 4.0 and 6.0 | The Kp text is the overlay text of the quiet, unsettled and storm bands | Automated test |
| REQ-09, REQ-10 | Stub an estimate of 3500000.0, then none | `R$ 3.500.000,00`, then the portal hint text | Automated test |
| REQ-11 | Remove `vortex_regime` and `solar_kp` from the stubbed data | The catalog not-available text and no number | Negative test |
| REQ-12 | Search `news.py` for `2026-10-29`, `84.3`, `105.000.000`, `1.700.000` and `4.200.000` | No hit | Manual read |
| REQ-13, REQ-14 | Parse a fixture with the fields that the parser reads for Mega-Sena and for Lotofácil; call the method on a Powerball adapter | The date and the estimate of the fixture; no value for Powerball; no value for a bad date | Automated test |
| REQ-15 | Force the Caixa request to raise a timeout | The registry date, the portal hint and exit code 0 | Negative test |
| REQ-16 | Run `fetch` with the HTTP layer stubbed, before and after the change | Same draws and same stored rows | Automated test |
| REQ-17 | Same stub in `en`, `pt_br` and `zh_cn` | Same dates, times, numbers and amounts | Automated test |
| REQ-18 | Same stub in `en` | Lines read as the earlier stories print them, except the four known changes | Automated test |
| REQ-19 to REQ-21 | `pytest tests/test_i18n.py tests/test_omni_generator.py` and the new tests | Parity, placeholder, English-text and new tests pass | Automated test |

Verify: the stubbed `news --locale zh_cn` test prints the stubbed next draw date and estimate, and `pytest tests/test_i18n.py tests/test_omni_generator.py` passes.

## References

- predecessor — _bmad-output/backlog/story-news-prints-its-panel-ingestion-guide-and-results-table-in-the-language.md, Notes (the static jackpot values)
- predecessor — _bmad-output/backlog/story-seed-panels-and-astronomical-bulletin-print-ephemeris-text-in-the-language.md, Notes (fixed demo values)
- decision — docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
- source — engine/cli/commands/calendar_export.py, `next_draw_dates`
- source — engine/modules/dual_core.py and engine/cli/commands/materialize.py, the illumination formula

## Notes

- Evidence, read on 2026-12-08 with one read-only request per game to the public Caixa API that the adapter already uses:
  - The latest-draw payload holds `dataProximoConcurso` (a `dd/mm/yyyy` date), `valorEstimadoProximoConcurso` (a number) and `numeroConcursoProximo`.
  - Mega-Sena gave 08/12/2026 and 3.500.000,00. Lotofácil gave 08/12/2026 and 2.000.000,00. Quina gave 08/12/2026 and 6.300.000,00.
  - The fixed dictionary says 105.000.000,00, 1.700.000,00 and 4.200.000,00. The Mega-Sena value is 30 times the live one.
- Inventory (about 1 new key, with 5 translations): the cause text `no upcoming draw date` for the existing bulletin-unavailable warning.
- Reused keys, no new text: the not-available text and the portal hint of the news output story; the Kp band text of the overlay story; the bulletin-unavailable warning of the ephemeris story.
- Notation that stays: `R$`, `BRT`, `φ`, `Kp`, `draw_days` and the amount format `R$ 1.234.567,89`, which is the Brazilian currency form in every language.
- Design constraint: a method on the adapter base returns the next draw data and defaults to none. `CaixaBaseAdapter` implements it from the latest-draw payload. `news` calls the method and reads no Caixa field. `next_draw_dates` in `calendar_export.py` already computes the weekday fallback.
- Finding: the fixed target date is 40 days in the past on 2026-12-08.
- Finding: the fixed illumination `84.3%` does not match the project formula `(1 − cos 2πφ) / 2`, which `dual_core.py` and `materialize.py` use. For the fixed date the printed phase fraction is 0.6222 and the formula gives 86.0%. On 2026-12-08 the fraction is 0.9768 and the formula gives 0.5%.
- Finding: the `lunar_phase_name`, the phase fraction and the illumination come from one fraction on both dates tested, so the printed lines agree.
- Finding: the `.get(key, default)` fallbacks `Last Quarter`, 0.63, 215.9, 35.9, 29.8, 0.993, `Laminar Flow`, 0.12 and 2.0 never fire today. The ephemeris returns all seven keys, and the context always holds `lunar_phase` and `solar_kp`. If a key ever went missing, the bulletin would print an invented number.
- Finding: the Kp value is the latest NOAA reading, cached for the calendar day. It is the reading of today, not of the target date. When the request fails it returns `3.0`, which the code calls the quiet baseline. Under the overlay bands, 3.0 is unsettled. This story leaves both as they are.
- Finding: no source holds the draw time. The registry holds `draw_days` and no time, and the Caixa payload holds dates only. `dispatch` defaults to `20:00`, while `news`, `omni` and `dual_core.py` use `20:30`.
- Finding: the registry gives `draw_days` for the Caixa games and for Powerball: Mega-Sena Tuesday, Thursday and Saturday; Lotofácil and Quina Monday to Saturday; Powerball Monday, Wednesday and Saturday. A weekday rule cannot know special draws or holidays, so the Caixa date comes first.
- Finding: the adapter stores only the draw id, the date, the numbers and the bonus. The estimate and the next date need a new read of the latest-draw payload.
- Finding: with no game argument, `news` lists Mega-Sena, Lotofácil and Quina. The bulletin has one target, so REQ-01 picks the earliest next draw.
- Finding: the existing test `test_p4lottery_news_cli` runs the real launcher and asserts only the two panel headings. It does not assert any value that this story changes.
- Pitfall: tests stub `get_adapter`, the next-draw method, `build_environmental_seed` and the clock. A real `news` run fetches draws and can write to the tracked files `data/lottery.db` and `data/inspections/br_lotofacil/2026.json`.
- Pitfall: the payload date is `dd/mm/yyyy`. Parse it with an explicit format, and print the amount with explicit code, because the `locale` module of the system would change the separators.
- Pitfall: the test fixture holds only the fields that the parser reads, as a few lines of JSON. It is not a copy of a full payload.
- Decision: 2026-12-08, user. The scope is the values that `news` prints: the target date, the estimate, the illumination, the Kp text and the invented fallbacks. The `omni` and `dispatch` defaults stay out.
- Decision: 2026-12-08, user. The next draw date comes from the Caixa data first and from the registry `draw_days` second. With neither, the command prints the warning and no bulletin. With several games, it uses the earliest date.
- Decision: 2026-12-08, user. The bulletin assumes the draw time `20:00`, held in one named constant, as the `dispatch` default does. It does not use `20:30`.
- Decision: 2026-12-08, user. The Kp text reuses the overlay story's text for the quiet, unsettled and storm bands, and replaces the fixed `Quiet / Low Jitter`.
- Decision: 2026-12-08, user. The story follows the news output story, because both edit `news.py`.
- Decision: 2026-12-08, user. Risk is `medium`. The story adds an adapter method and a new network read. Only `risk: high` starts the thorough review.
