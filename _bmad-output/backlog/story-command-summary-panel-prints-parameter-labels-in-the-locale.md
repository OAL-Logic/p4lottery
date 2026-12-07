---
type: story
title: "Command summary panel prints parameter labels in the language"
context: ["engine/cli/utils.py", "engine/cli/commands/detect_patterns.py", "engine/i18n/locales/en.yaml", "tests/test_i18n.py", "docs/user_guides/i18n.md"]
after: ["story-detect-patterns-stability-and-overlay-section-prints-all-labels-from-the-locale-catalog.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Command summary panel prints parameter labels in the language

## Description

The panel that 19 commands print at start shows its parameter labels in the selected language. A `pt_br` run then reads `Estratégia:` instead of `Strategy:`, and `detect-patterns --locale` sets the whole panel.

## Requirements

- **REQ-01 — Parameter labels:** WHEN the summary prints a parameter, the helper shall print the catalog label for that parameter name.
- **REQ-02 — Colon in text:** Each catalog label shall hold the colon that its language uses, such as `：` in `zh_cn` and ` :` in `fr`.
- **REQ-03 — Unknown name:** IF a parameter name has no catalog label, THEN the helper shall print the title-cased name as it does today.
- **REQ-04 — Language argument:** WHERE a caller passes a language, the helper shall print every line of the panel in that language.
- **REQ-05 — Default language:** WHEN a caller passes no language, the helper shall use the active language as it does today.
- **REQ-06 — Detect-patterns flag:** WHERE `detect-patterns --locale` selects a language, the summary panel shall use that language.
- **REQ-07 — No English labels:** WHERE the active language is `pt_br` or `zh_cn`, the panel shall print none of the inventory labels in English.
- **REQ-08 — English text kept:** WHERE the active language is `en`, each label shall equal the text that the helper prints today.
- **REQ-09 — Catalog parity:** The six catalogs shall hold the same new keys.
- **REQ-10 — Notation listed:** IF a translated label equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-11 — Tests pass:** The parity and English-text tests in `tests/test_i18n.py` shall pass.
- **REQ-12 — Values kept:** The panel shall print the same values, line order, skipped empty values and upper-case command name in each language.
- **REQ-13 — Call sites kept:** No call site except the `detect-patterns` one shall change its arguments.
- **REQ-14 — Coverage guard:** IF a call site passes a parameter name with no catalog label, THEN the guard test shall fail and name both.

## Invariants & Boundaries

- Must not change: the heading line and the lottery line. They already use the catalog.
- Must not change: parameter values, including the literal `all` that `compare-draws` passes. A value is data, not a label.
- Out of scope: the English status lines that follow the panel in each command, such as `Loading {game} data…` and `Checking for new … draws…`. They need their own story.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02, REQ-07 | Call the helper once per inventory name in `pt_br`, `zh_cn` and `fr` | Each line holds the catalog label with its colon | Automated unit test |
| REQ-03 | Call the helper with `foo_bar=1` | The line reads `Foo Bar:` | Automated unit test |
| REQ-04, REQ-05 | Call with and without a language argument | The first uses the argument, the second uses the active language | Automated unit test |
| REQ-06 | `detect-patterns <game> --locale pt_br`, with the adapter stubbed | The panel reads `Iniciando` and `Estratégia:` | Automated CliRunner test |
| REQ-08 | Call the helper in `en` | Each line reads as today | Automated unit test |
| REQ-09 to REQ-11 | `pytest tests/test_i18n.py` | Parity and English-text tests pass | Automated test |
| REQ-12 | Same calls in `en` and `pt_br` | Values, order and command name match | Automated unit test |
| REQ-13, REQ-14 | Scan `engine/cli/commands/` for the helper's calls | Every passed name has a label; only `detect_patterns.py` changed | Automated scan test, manual read of `git diff` |

Verify: `./p4lottery --locale zh_cn signal <game>` prints the summary panel with Chinese labels, and `pytest tests/test_i18n.py` passes.

## References

- predecessor — _bmad-output/backlog/story-detect-patterns-stability-and-overlay-section-prints-all-labels-from-the-locale-catalog.md, REQ-01 (early language)
- guide — docs/user_guides/i18n.md

## Notes

- Inventory, 28 parameter names with 5 translations each: `strategy`, `strategies`, `count`, `temp`, `temps`, `limit`, `limits`, `window`, `step`, `min_lift`, `esoteric`, `threshold`, `draws`, `metric`, `persona`, `fmt`, `output`, `recent`, `baseline`, `prev`, `inject_ratio`, `trials`, `pool`, `guarantee`, `method`, `k`, `module`, `top`. Today the helper builds each label from the Python name with `title()`, so `fmt` prints `Fmt:` and `min_lift` prints `Min Lift:`.
- Notation that stays: `K:` for the cluster count.
- Finding: the 19 commands call the helper 20 times. Only `detect-patterns` has its own `--locale`. The helper ignores it today. `detect-patterns --locale pt_br` prints `Launching` and `Lottery:` in English, while `--locale pt_br detect-patterns` prints `Iniciando` and `Loteria:`. The early-locale requirement of the predecessor makes REQ-06 possible.
- Pitfall: tests must stub the adapter. A real `detect-patterns` run fetches new draws and rewrites the tracked files `data/lottery.db` and `data/inspections/br_lotofacil/2026.json`. This session hit it while checking REQ-06 and restored both files.
- Decision: 2026-12-07, user. Scope is the panel's parameter labels. The status lines and the `compare-draws` value `all` stay out.
- Decision: 2026-12-07, user. The English labels keep today's text, including `Fmt:`, `Temp:` and `K:`.
- Decision: 2026-12-07, user. The story comes after the overlay-section story, because both edit `detect_patterns.py`.
