---
type: story
title: "Detect-patterns stability and overlay section prints all labels from the language catalog"
context: ["engine/cli/commands/detect_patterns.py", "engine/i18n/locales/en.yaml", "tests/test_i18n.py", "tests/test_cli_commands_smoke.py", "docs/user_guides/i18n.md"]
after: ["story-detect-patterns-deep-views-print-all-labels-from-the-locale-catalog.md", "story-detect-patterns-and-leaderboard-export-md-write-the-report-without-crashing.md"]
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Detect-patterns stability and overlay section prints all labels from the language catalog

## Description

The first half of `./p4lottery detect-patterns` (header panel, status lines, input errors, overlay tables, node lines and convergence summary) prints in the selected language. A `pt_br` or `zh_cn` run then shows no English prose before the deep views.

## Requirements

- **REQ-01 — Early language:** WHEN `detect-patterns` starts, the command shall resolve the active language before it prints the header panel.
- **REQ-02 — Header panel:** WHEN the header panel renders, the command shall print the catalog text for its title and its parameter labels, with the parameter values unchanged.
- **REQ-03 — Status lines:** WHILE the command loads data or computes snapshots, the command shall print the catalog text of the status line with its game and snapshot count.
- **REQ-04 — Input errors:** IF the data is too short, no snapshot results, or `--esoteric` is unknown, THEN the command shall print the catalog error.
- **REQ-05 — Baseline line:** WHEN the snapshots finish, the command shall print the catalog baseline line with window count, stable count and percentage.
- **REQ-06 — Overlay names:** WHEN an overlay renders, the command shall print the catalog name in its rule, table header, skip warning and summary line.
- **REQ-07 — Skipped overlay:** IF an overlay has fewer than five dated draws, THEN the command shall print the catalog skip warning with the catalog reason text.
- **REQ-08 — Chi-squared line:** WHEN the chi-squared test runs, the command shall print the catalog line with the catalog words for significant and not significant.
- **REQ-09 — Table headers:** WHEN an overlay table renders, the command shall print the catalog text for the `Stable%`, `Δ vs baseline` and `Signal` headers.
- **REQ-10 — Signal cells:** WHEN a row is a node, the command shall print the catalog text for the high-probability or the low-probability signal.
- **REQ-11 — Node line:** WHEN an overlay has a node, the command shall print the catalog node line with the catalog word for above or below baseline.
- **REQ-12 — No-node hint:** IF an overlay has no node, THEN the command shall print the catalog hint with the threshold value.
- **REQ-13 — Convergence summary:** WHEN any node exists, the command shall print the catalog summary rule, one catalog line for each node, and the catalog advice text.
- **REQ-14 — Empty summary:** IF no overlay has a node, THEN the command shall print the catalog text for no nodes found.
- **REQ-15 — Solar buckets:** WHEN the solar overlay renders a row, the command shall print the catalog words for quiet, unsettled and storm.
- **REQ-16 — No English literals:** WHERE the active language is `pt_br` or `zh_cn`, this section shall print none of the inventory literals in English.
- **REQ-17 — English text kept:** WHERE the active language is `en`, each catalog text shall equal the literal that the command prints today.
- **REQ-18 — Catalog parity:** The six catalogs shall hold the same new keys with the same placeholders.
- **REQ-19 — Cognates listed:** IF a translated string equals its English text, THEN the English-text allowlist shall list it with a reason.
- **REQ-20 — Tests pass:** The parity, placeholder and English-text tests in `tests/test_i18n.py` shall pass.
- **REQ-21 — Internal values kept:** The command shall keep the bucket order, the node data, the `--export-md` file and the input-error exit code 1 identical in every language.
- **REQ-22 — Notation kept:** The command shall keep the symbols and option values of the inventory notes unchanged in every language.

## Invariants & Boundaries

- Must not change: the deep views and their labels. The two earlier detect-patterns stories own them.
- Must not change: the stability analysis, the overlay maths and the `--export-md` content. Translate at print time only. Bucket labels also feed sorting and the export.
- Out of scope: moon phase names, which the `Moon Phase` overlay prints as bucket labels. The phase-name vocabulary is shared with the pipeline labels and goes with that later story. Only the overlay name `Moon Phase` is translated here.
- Out of scope: `print_command_summary` parameter labels, which every command shares.
- Out of scope: `--export-md` text, the `--help` text and the command docstring.
- Out of scope: native-speaker review of the new translations. Record it as accepted residual risk, as epic 10 did.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01 to REQ-15 | Stubbed snapshots that give an up node, a down node, no node and a skipped overlay, run with `--locale pt_br` | Output holds the `pt_br` text of every new key | Automated CliRunner test |
| REQ-16 | Same run with `pt_br` and `zh_cn` | Output holds no inventory literal in English, except listed cognates | Automated test |
| REQ-17 | Same run with `--locale en` | Output holds each inventory literal as printed today | Automated test |
| REQ-04 | Too few draws, no snapshots, `--esoteric bogus` | Translated error text and exit code 1 | Negative test |
| REQ-01 | `P4_LOCALE=zh_cn`, no flag | The header panel is in Chinese | Automated test |
| REQ-18 to REQ-20 | `pytest tests/test_i18n.py` | Parity, placeholder and English-text tests pass | Automated test |
| REQ-21 | `--export-md` run in `en` and `pt_br` | The two files are byte-identical | Automated test |
| REQ-22 | `git diff` of the command | Symbols and option values unchanged | Manual read |

Verify: `./p4lottery detect-patterns <game> --esoteric all --locale zh_cn` shows no English prose before the deep views, and `pytest tests/test_i18n.py tests/test_cli_commands_smoke.py` passes.

## References

- predecessor — _bmad-output/backlog/story-detect-patterns-deep-views-print-all-labels-from-the-locale-catalog.md, Invariants & Boundaries (out of scope list)
- deferred work — _bmad-output/initiative-lottery-engine/deferred-work.md, DW-32
- guide — docs/user_guides/i18n.md

## Notes

- Literal inventory (about 33 strings, each with 5 translations):
  - Header and flow: panel title `🔭 Esoteric Pattern Detector`; panel parameter line (`strategy=`, `esoteric=`, `window=`, `step=`, `threshold=`); status lines `Loading {game} data…` and `Computing {n} stability snapshots…`; errors `Need at least {n} draws. Got {m}.`, `No snapshots produced — strategy may need more history.` and `Unknown --esoteric '{value}'. Choose: cyclical | lunar | solar | all`.
  - Overlay: baseline line `Baseline stability: {w} windows → {s} stable ({pct})`; names `Lunar Cycle Quintile` and `Solar K-Index` (`Moon Phase` reuses `col_moon_phase`); skip warning and reason `insufficient dated draws`; chi-squared line with `SIGNIFICANT` and `not significant`; headers `Stable%`, `Δ vs baseline`, `Signal`; signals `HIGH-PROB NODE ↑` and `LOW-PROB ZONE ↓`; node line with `↑ above` and `↓ below`; no-node hint with `--threshold 0.10`.
  - Summary: rule `CONVERGENCE SUMMARY — High-Probability Nodes`; node line; advice paragraph `These windows show above-baseline predictive stability…`; empty text `No nodes found across all overlays…`.
  - Solar buckets: `quiet`, `unsettled`, `storm`.
- Inventory notes, notation that stays: `n`, `χ²`, `p`, `Δ`, `Kp`, `Q1` to `Q5` with their percent ranges, option names and values (`--esoteric`, `--threshold`, `cyclical`, `lunar`, `solar`, `all`).
- Finding: `detect-patterns --export-md` crashes today on an invalid f-string format spec, so REQ-21 cannot pass without the fix. The crash-fix story builds first, which is why `after` lists it.
- Decision: 2026-12-07, user. Scope is the half of the command before the deep views. The pipeline labels, moon phase names, `print_command_summary` labels and `--export-md` text become later stories.
- Decision: 2026-12-07, user. The notation in the inventory notes stays untranslated.
- Decision: 2026-12-07, user. One story holds all 33 strings, because they share one file, one run and one test set.
