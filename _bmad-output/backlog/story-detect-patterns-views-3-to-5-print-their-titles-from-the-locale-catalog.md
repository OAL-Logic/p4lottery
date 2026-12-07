---
type: story
title: "Detect-patterns views 3 to 5 print their titles from the language catalog"
context: ["engine/cli/commands/detect_patterns.py", "engine/i18n/locales/en.yaml", "tests/test_i18n.py", "tests/test_cli_commands_smoke.py"]
after: []
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Detect-patterns views 3 to 5 print their titles from the language catalog

## Description

`./p4lottery detect-patterns` prints the titles of views 3, 4 and 5 in the selected language, as it already does for views 1, 2, 6 and 7. The six catalogs already hold the three titles; only the command ignores them.

## Requirements

- **REQ-01 — View 3 title:** WHEN `detect-patterns` renders view 3, the command shall print the catalog text of `detect_patterns.view3_title` in the active language.
- **REQ-02 — View 4 title:** WHEN `detect-patterns` renders the composite ranking panel, the command shall use the catalog text of `detect_patterns.view4_title` as the panel title.
- **REQ-03 — View 5 title:** WHEN `detect-patterns` renders the twin-moments view, the command shall print `detect_patterns.view5_title` with `count` set to the twin-moment count.
- **REQ-04 — No English literals:** The command shall not print the English strings `VIEW 3: TARGET-MOMENT`, `VIEW 4: TWIN ASTRONOMICAL` or `Multi-Correlation Convergence Ranking`.
- **REQ-05 — Language choice:** WHERE `--locale` or `P4_LOCALE` selects a language, the three titles shall use that language.
- **REQ-06 — Key usage guard:** IF a key `detect_patterns.view<N>_title` has no `t()` call in `detect_patterns.py`, THEN the guard test shall fail and name the key.
- **REQ-07 — Catalogs stay equal:** The change shall leave the six catalogs byte-identical.

## Invariants & Boundaries

- Must not change: the six YAML catalogs, the table columns and row text, the JSON and `--export-md` output.
- Must not change: titles of views 1, 2, 6 and 7, and the numbers and rankings of every view.
- Out of scope: the other English literals in views 2 to 4 (column headers, `Most Frequent Numbers…`, `Top Co-Occurring Pairs…`, `Twin Structural Sweet-Spot`, `Top 12 Composite…`, `(TARGET)`). Each needs a new key in six catalogs, so it is its own story.
- Known display change: the new titles drop the target date that the old English view 3 and panel titles carried. View 6 and view 7 titles still show it.
- Known display change: the twin-moments view is now labeled `VIEW 5`, as the catalog says. It was `VIEW 4`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 to REQ-03, REQ-05 | `detect-patterns <game> --target-date <date> --locale pt_br` | Output holds the `pt_br` text of the three titles | Automated CliRunner test |
| REQ-01 to REQ-03 | Same run with `--locale en` | Output holds the `en` text, including the count in view 5 | Automated CliRunner test |
| REQ-04 | Same runs | Output holds none of the three English literals under `pt_br` | Automated test |
| REQ-05 | `P4_LOCALE=zh_cn`, no flag | Output holds the `zh_cn` titles | Automated test |
| REQ-06 | Remove one `t("detect_patterns.view4_title"…)` call | Guard test fails and names `detect_patterns.view4_title` | Negative test |
| REQ-07 | `git diff --stat` | No file in `engine/i18n/locales/` changed | Manual read |

Verify: `./p4lottery detect-patterns <game> --target-date <date> --locale de` prints no `VIEW 3: TARGET-MOMENT` text, and `pytest tests/test_i18n.py tests/test_cli_commands_smoke.py` passes.

## References

- deferred work — _bmad-output/initiative-lottery-engine/deferred-work.md, DW-32
- retrospective — _bmad-output/initiative-lottery-engine/tickets/epic-cli-internationalization-multilingual-repository-documentation/epic-cli-internationalization-multilingual-repository-documentation-retrospective.md, Finding 4 and Action item 1
- parent — _bmad-output/initiative-lottery-engine/tickets/epic-cli-internationalization-multilingual-repository-documentation/epic-cli-internationalization-multilingual-repository-documentation.md, R1 (epic is done; this story stands alone)

## Notes

- Decision: 2026-12-07, user. Scope is the three titles only. The remaining English literals become a later story.
- Decision: 2026-12-07, user. Accept the catalog text, which has no target date in the view 3 and panel titles, and the `VIEW 5` label for the twin-moments view.
- Source: DW-32 says views 3 and 4. The code has three hardcoded titles, because the catalog `view4` is the code's panel and `view5` is the code's `VIEW 4`.
