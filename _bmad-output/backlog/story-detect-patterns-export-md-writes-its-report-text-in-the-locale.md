---
type: story
title: "Detect-patterns --export-md writes its report text in the language"
context: ["engine/cli/commands/detect_patterns.py", "engine/i18n/locales/en.yaml", "tests/test_i18n.py", "tests/test_cli_commands_smoke.py", "examples/obsidian_dataviewjs.md", "docs/user_guides/i18n.md"]
after: ["story-detect-patterns-prints-celestial-and-metric-names-in-the-locale.md", "story-detect-patterns-and-leaderboard-export-md-write-the-report-without-crashing.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Detect-patterns --export-md writes its report text in the language

## Description

The Markdown report of `./p4lottery detect-patterns --export-md` has its title, labels, table headers, overlay and bucket names, methodology and note in the selected language. The frontmatter stays the same, so Obsidian Dataview still reads the file.

## Requirements

- **REQ-01 — Report language:** WHEN `--export-md` writes the report, the command shall write the report text in the active language.
- **REQ-02 — Title and headings:** WHEN the report renders, the command shall write the catalog text for its title and its two section headings.
- **REQ-03 — Parameter lines:** WHEN the report renders, the command shall write the catalog text for its six parameter labels and the draws unit.
- **REQ-04 — Table headers:** WHEN a table renders, the command shall write the catalog text for the `Overlay`, `Bucket`, `Stable%` and `Δ baseline` headers.
- **REQ-05 — No nodes:** IF no node exists, THEN the command shall write the catalog text for no nodes found at the threshold.
- **REQ-06 — Chi-squared line:** WHEN an overlay section renders, the command shall write the catalog label of the chi-squared line.
- **REQ-07 — Missing value:** IF a statistic is missing, THEN the command shall write the catalog text for not available.
- **REQ-08 — Methodology:** WHEN the report renders, the command shall write the four catalog methodology steps with their window, step and threshold values.
- **REQ-09 — Hypothesis note:** WHEN the report renders, the command shall write the catalog hypothesis note.
- **REQ-10 — Display names:** WHEN the report names an overlay or a bucket, the command shall write the name that the console prints.
- **REQ-11 — Written line:** WHEN the report is written, the command shall print the catalog text of the written-path line.
- **REQ-12 — Frontmatter kept:** The frontmatter shall hold the same keys and values in every language.
- **REQ-13 — Data kept:** The report shall hold the same numbers, row order, node count and `★` markers in every language.
- **REQ-14 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, the report body shall hold none of the inventory strings in English.
- **REQ-15 — English text kept:** WHERE the active language is `en`, each catalog text shall equal the text that the template writes today.
- **REQ-16 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-17 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-18 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` shall pass.
- **REQ-19 — Predecessor tests:** The tests that compare `en` and `pt_br` exports in the overlay and celestial stories shall compare frontmatter and data, not whole files.

## Invariants & Boundaries

- Must not change: the frontmatter keys and values, including `type`, `game`, `strategy`, `esoteric`, `baseline_stability` and `tags`. Dataview filters on `type` and on the file name.
- Must not change: the number formats. A percent stays `50%`, a p-value stays `p=0.0400`, and no language adds a decimal comma.
- Must not change: the write mode and the file path. The command overwrites the file, so one run never mixes two languages.
- Must not change: the `--export-md` file of any other command.
- Known display change: Brazilian games default to `pt_br`. Their next report is Portuguese unless the run passes `--locale en`. Old English reports stay as written.
- Out of scope: the other `--export-md` writers. About 47 of them append to a file that may already hold another language. They need a rule first.
- Out of scope: the Typer `--help` text and the command docstring.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 to REQ-11 | `detect-patterns <game> --esoteric all --locale pt_br --export-md <file>`, with stubbed snapshots (up node, no node, skipped overlay) | File holds the `pt_br` text of every new key | Automated CliRunner test |
| REQ-01 | `P4_LOCALE=zh_cn`, no flag | The report body is in Chinese | Automated test |
| REQ-12 | Same run in `en`, `pt_br` and `zh_cn` | The three frontmatter blocks are equal | Automated test |
| REQ-13 | Same run in `en` and `pt_br` | Numbers, row order, node count and `★` markers match | Automated test |
| REQ-14 | Same run in `pt_br` and `zh_cn` | Body holds no inventory string in English, except listed cognates | Automated test |
| REQ-15 | Same run in `en` | Body reads as today's template writes it | Automated test |
| REQ-16 to REQ-18 | `pytest tests/test_i18n.py` | Parity, placeholder and English-text tests pass | Automated test |
| REQ-19 | `git diff` of the two predecessor tests | They compare frontmatter and data | Manual read |

Verify: a stubbed `detect-patterns --locale zh_cn --export-md <file>` writes a report with Chinese text outside the frontmatter and notation, and `pytest tests/test_i18n.py tests/test_cli_commands_smoke.py` passes.

## References

- predecessor — _bmad-output/backlog/story-detect-patterns-prints-celestial-and-metric-names-in-the-locale.md, REQ-16 (export kept)
- predecessor — _bmad-output/backlog/story-detect-patterns-stability-and-overlay-section-prints-all-labels-from-the-locale-catalog.md, REQ-21 (internal values kept)
- prerequisite — _bmad-output/backlog/story-detect-patterns-and-leaderboard-export-md-write-the-report-without-crashing.md
- consumer — examples/obsidian_dataviewjs.md, blocks 3 and 6
- guide — docs/user_guides/i18n.md

## Notes

- Literal inventory (about 20 new keys, each with 5 translations):
  - Headings: `Esoteric Pattern Detection: {game}`, `High-Probability Nodes`, `Methodology`.
  - Parameter lines: `Strategy:`, `Esoteric overlay:`, `Threshold:`, `Window:` with `{window} draws`, `Step:`, `Baseline stability:`.
  - Tables: headers `Overlay`, `Bucket`, `Δ baseline`; text `No nodes found at this threshold.`
  - Overlay section: `Chi-squared:` and `n/a`.
  - Methodology: four steps, with `STABLE`, `NOISE` and `High-Probability Node` inside them.
  - Note: three blockquote lines, one key each. They end with the `DataviewJS` hint.
  - Console: `Pattern log written to {path}`.
- Reused keys: the `Stable%` header, the overlay names, the phase names and the solar bucket words from the two predecessor stories. `Δ baseline` is a new key, because the console header reads `Δ vs baseline` and the report text must stay as today.
- Notation that stays: `χ²`, `p=`, `n`, `★`, `±`, `|Δ|`, `DataviewJS` and the frontmatter keys.
- Finding: the Dataview example reads only frontmatter keys. The body is free to change, so the translation is safe for it.
- Finding: three other writers already use catalog keys for report text: `backtest.md_*`, `scan.md_*` and `suggest_extra.md_*`. This story follows the `md_` key prefix.
- Finding: about 47 command files append to the report file. A run in another language then adds a section in a second language to the same file. This story avoids the case because `detect-patterns` overwrites. A later rule must decide it for the others.
- Finding: the overlay story (REQ-21) and the celestial story (REQ-16) both require identical exports in every language. REQ-19 replaces that check once the text follows the language.
- Decision: 2026-12-07, user. The report follows the active language, as the console does, with no separate export-language flag.
- Decision: 2026-12-07, user. The story keeps today's English text exactly. It needs one new `Δ baseline` key and does not reuse the console header.
- Decision: 2026-12-07, user. Scope is `detect-patterns` only. This story is the pilot for the other writers, and a later rule covers the appending ones.
