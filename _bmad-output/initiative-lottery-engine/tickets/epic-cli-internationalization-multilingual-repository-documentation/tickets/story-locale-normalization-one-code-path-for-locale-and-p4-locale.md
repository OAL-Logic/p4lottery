---
id: 5
type: story
title: "Locale normalization: one code path for `--locale` and `P4_LOCALE`, Traditional Chinese documented"
parent: epic-cli-internationalization-multilingual-repository-documentation
covers: [R1]
okrs: []
invariants: []
context: ["engine/i18n/__init__.py", "tests/test_i18n.py"]
after: []
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: follow-up to stories 10.1 and 10.2. Requirement IDs cite epic R1. -->

# Locale normalization: one code path for `--locale` and `P4_LOCALE`, Traditional Chinese documented

## Description

The `P4_LOCALE` branch of locale resolution repeats the prefix loop of `normalize_locale`. It also ignores an unsupported value without a trace. This story gives both inputs one code path and documents the Traditional Chinese behavior and the order of precedence.

## Requirements

- **R1-a — Single path:** WHEN `P4_LOCALE` is set, `resolve_locale` shall normalize it with `normalize_locale`.
- **R1-b — Same result:** WHEN `--locale` and `P4_LOCALE` carry the same tag, `resolve_locale` shall return the same locale for both.
- **R1-c — Traditional Chinese:** WHEN the tag is `zh-TW`, `zh-HK` or `zh_Hant`, `normalize_locale` shall return `zh_cn`.
- **R1-d — Documented:** The `normalize_locale` docstring and the i18n guide shall state that Traditional Chinese tags use the Simplified catalog.
- **R1-e — Order:** WHEN several inputs are set, `resolve_locale` shall prefer `--locale`, then config, then `P4_LOCALE`, then the game default.
- **R1-f — Unsupported value:** IF `P4_LOCALE` holds an unsupported tag such as `ja`, THEN `resolve_locale` shall skip it and use the next input.
- **R1-g — Game default kept:** WHERE `P4_LOCALE` is unset and the game is `br/*`, `resolve_locale` shall return `pt_br`.

## Invariants & Boundaries

- Must not change: the locale that each of the 42 tests in `tests/test_i18n.py` expects.
- Must not change: JSON output, which stays identical in every locale (epic "Done when").
- Must not assume a lottery game. The `br/*` default stays the only game-based rule.
- Must not add a Traditional Chinese catalog. A new catalog is a separate story.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R1-a, R1-b | `P4_LOCALE=pt-BR` and `--locale pt-BR` | both return `pt_br` | Automated test |
| R1-c | `zh-TW`, `zh-HK`, `zh_Hant` | each returns `zh_cn` | Automated test |
| R1-e | `--locale de`, config `es`, `P4_LOCALE=fr`, game `br/mega-sena` | `de`; then `es`; then `fr`; then `pt_br` as each is removed | Automated test |
| R1-f | `P4_LOCALE=ja`, game `us/powerball` | falls through to `en` | Automated test |
| R1-g | `P4_LOCALE` unset, game `br/lotofacil` | `pt_br` | Automated test |
| R1-b on 3 games | `br/mega-sena`, `br/lotofacil`, `us/powerball` | same order result for each | Automated test |

Verify: Run `pytest tests/test_i18n.py`. The old tests and the new tests all pass.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-cli-internationalization-multilingual-repository-documentation/epic-cli-internationalization-multilingual-repository-documentation.md, section Requirements
- evidence — merged stories 10.1 (`d8b8bd2`) and 10.2 (`c24418f`)

## Notes

- Decision: 2026-12-06, user. Traditional Chinese tags keep mapping to `zh_cn`. The story documents it. It adds no fallback to `en`.
- Decision: 2026-12-06, user. Order is `--locale`, config, `P4_LOCALE`, game default. `P4_LOCALE` beats the `br/*` default. This keeps today's behavior.
- Decision: 2026-12-06, user. Review depth: this story has `risk: medium` so the loop runs its thorough review. The reason: the change touches every CLI start.
- Assumption: Config stays above `P4_LOCALE`, as `resolve_locale` has it today. The user named only `--locale`, `P4_LOCALE` and the game default. Confirm at pickup.
- Assumption: The `P4_LOCALE` help text in the root CLI callback says "falls back to P4_LOCALE". The builder may reword it for the order above.
