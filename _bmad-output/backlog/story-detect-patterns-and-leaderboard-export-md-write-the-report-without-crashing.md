---
type: story
title: "Detect-patterns and leaderboard --export-md write the report without crashing"
context: ["engine/cli/commands/detect_patterns.py", "engine/cli/commands/leaderboard.py", "tests/test_cli_commands_smoke.py", "examples/obsidian_dataviewjs.md"]
after: []
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Detect-patterns and leaderboard --export-md write the report without crashing

## Description

`detect-patterns --export-md` and `leaderboard --export-md` write their pattern-log file and exit with code 0. Today both commands raise an error while they build the file, so the Obsidian Dataview example finds no `detect` or `leaderboard` log.

## Requirements

- **REQ-01 — Detect-patterns export:** WHEN `detect-patterns --export-md` runs and an overlay has results, the command shall write the report file.
- **REQ-02 — Chi-squared value:** WHEN an overlay has a chi-squared value, the report shall show that value with two decimals.
- **REQ-03 — Missing chi-squared:** IF an overlay has no chi-squared value, THEN the report shall show `n/a` in its place.
- **REQ-04 — Zero chi-squared:** WHEN the chi-squared value is `0.0`, the report shall show `0.00` and not `n/a`.
- **REQ-05 — Leaderboard export:** WHEN `leaderboard --export-md` runs and at least one strategy is ranked, the command shall write the report file.
- **REQ-06 — Top composite:** WHEN the report names a top strategy, the `top_composite` frontmatter value shall hold its composite score with three decimals.
- **REQ-07 — Empty ranking:** IF no strategy is ranked, THEN the `top_composite` frontmatter value shall be `0`.
- **REQ-08 — Exit code:** WHEN either report is written, the command shall exit with code 0.
- **REQ-09 — Rest kept:** Both reports shall keep every other line, frontmatter key, table and number format that the templates write today.
- **REQ-10 — Regression tests:** The test suite shall render both writers from stub data.
- **REQ-11 — Failing writer:** IF a writer raises an error, THEN the test suite shall fail.

## Invariants & Boundaries

- Must not change: the console output, the analysis maths and the frontmatter keys of both reports. The Dataview example reads `type`, `date`, `game`, `strategy`, `esoteric`, `high_probability_nodes` and `baseline_stability`.
- Must not change: the report text. The language story for `detect-patterns --export-md` changes it later.
- Out of scope: the other `--export-md` writers. Search found only these two format-spec defects. `cluster`, `forecast`, `signal` and `stress-test` have no export test and need their own check.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02, REQ-09 | Call `_export_md` of `detect-patterns` with one overlay, `chi2=3.2` and one node | File holds `χ²=3.20` and every other line of today's template | Automated unit test |
| REQ-03 | Same call with `chi2=None` | File holds `χ²=n/a` | Automated unit test |
| REQ-04 | Same call with `chi2=0.0` | File holds `χ²=0.00` | Automated unit test |
| REQ-05, REQ-06, REQ-09 | Call `_export_md` of `leaderboard` with one record of composite `0.5` | Frontmatter holds `top_composite: 0.500` | Automated unit test |
| REQ-07 | Same call with no records | Frontmatter holds `top_composite: 0` | Automated unit test |
| REQ-08 | `detect-patterns` and `leaderboard` with `--export-md`, adapter and analysis stubbed | Exit code 0 and the file exists | Automated CliRunner test |
| REQ-10, REQ-11 | Revert one fix | The matching test fails with the writer's error | Manual mutation check |

Verify: `pytest tests/test_cli_commands_smoke.py` passes, and a rendered `detect-patterns` report holds a line that reads `Chi-squared: χ²=3.20`.

## References

- source — engine/cli/commands/detect_patterns.py, `_export_md` (the `Chi-squared:` line)
- source — engine/cli/commands/leaderboard.py, `_export_md` (the `top_composite` line)
- consumer — examples/obsidian_dataviewjs.md, blocks 2, 3 and 6

## Notes

- Finding: both writers use a conditional inside an f-string format spec, which Python rejects. `detect-patterns` writes `{res['chi2']:.2f if res['chi2'] else 'n/a'}`. `leaderboard` writes `{records[0]['composite']:.3f if records else 0}`. A direct call with stub data raised `ValueError: Invalid format specifier` in both. With `chi2=None`, `detect-patterns` raised `TypeError` instead. Reproduced 2026-12-07.
- Finding: with the format spec corrected in a scratch copy, both templates rendered with stub data. The spec is the only defect in each writer.
- Finding: no test covers either export. 42 tests named `*_export_md` cover other commands. `cluster`, `forecast`, `signal` and `stress-test` have none either.
- Finding: this story blocks the stability-and-overlay story and the celestial story. Their export checks (REQ-21 and REQ-16) run `--export-md` with a computed overlay and would hit this crash.
- Pitfall: tests must stub the adapter. A real `detect-patterns` run fetches new draws and rewrites the tracked files `data/lottery.db` and `data/inspections/br_lotofacil/2026.json`.
- Decision: 2026-12-07, user. Both defects go in one story, because they share one cause, one fix style and one test file.
- Decision: 2026-12-07, user. A missing chi-squared value is `None`, as the console line tests it. A value of `0.0` therefore prints `0.00`.
- Decision: 2026-12-07, user. The stability-and-overlay story takes this story as a prerequisite, so the build order is safe.
