---
id: 7
type: story
title: "Wave 1: Friendly Science-Fair Syndicate PII-Free Export Cards"
parent: epic-exploratory-global-lottery-observatory
covers: [R5]
okrs: []
invariants: []
context:
  - engine/modules/observatory.py
  - engine/cli/commands/observatory.py
  - scripts/check_no_pii.py
  - tests/test_observatory.py
  - DESIGN.md
  - docs/agents/reports.md
  - _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md
after: [6]
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the observatory SPEC, capabilities CAP-8 and CAP-5 (stories.yaml entry 7; architecture AD-8). Requirement IDs cite epic R5. -->

# Wave 1: Friendly Science-Fair Syndicate PII-Free Export Cards

## Description

Syndicate members want to share what they explored. This story exports an Experiment Card as Markdown, PNG and terminal ANSI text. Every export passes a redaction gate, so no personal input reaches a file.

## Requirements

- **R5-a — Markdown card:** WHEN the user exports a card as Markdown, the command shall write a file with the X-Ray, lens blend, hygiene status and exact odds.
- **R5-b — PNG card:** WHEN the user exports a card as PNG, the command shall write an image with the same fields.
- **R5-c — ANSI card:** WHEN the user exports a card as ANSI, the command shall write a terminal text file with the same fields.
- **R5-d — Plain fallback:** WHEN `NO_COLOR` or `--plain` is set, the ANSI export shall use ASCII only.
- **R5-e — Redaction:** WHEN any export holds a runtime personal input, the command shall replace it with `[REDACTED PII]` before the write.
- **R5-f — Path:** WHEN the command saves a report, it shall write under `reports/<country_code>/<game_slug>/` with the name `YYYY-MM-DD_<subtype>.md`.
- **R5-g — Gate fails closed:** IF the redaction gate cannot run, THEN the command shall write no file.
- **R5-h — Guardrail:** WHEN `python3 scripts/check_no_pii.py` scans the exports of the test run, it shall report no hit.
- **R5-i — Shortcut:** WHEN the user presses `e` in the TUI, the TUI shall open the export choice.

## Invariants & Boundaries

- Must not change: the X-Ray content of story 14.6.
- Must not write a file outside `reports/` unless the user gives a path.
- Must not use real PII in a test. Use `JANE DOE` and `1990-01-01`.
- Must not assume a game. Test `br/mega-sena`, `br/lotofacil` and `us/powerball`.
- Must follow the reports taxonomy of `AGENTS.md`. Never write a loose file in `reports/`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R5-a, R5-b, R5-c | one card for each reference game | three valid files for each game | Automated test |
| R5-d | `NO_COLOR=1` | no escape code in the ANSI file | Automated test |
| R5-e | session with `JANE DOE` and `1990-01-01` | both replaced by `[REDACTED PII]` | Negative test |
| R5-f | export for `br/lotofacil` | path `reports/br/lotofacil/<date>_<subtype>.md` | Automated test |
| R5-g | gate raises an error | no file written | Negative test |
| R5-h | run the scanner on the test output | exit 0 | Command check |

Verify: Export a card for each reference game in each format. Open the Markdown and check the path. Run `python3 scripts/check_no_pii.py`. It exits 0.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/epic-exploratory-global-lottery-observatory.md, section Requirements
- architecture — _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md (AD-8)
- policy — AGENTS.md, sections Privacy & No-PII Policy and Reports Organization

## Notes

- Risk: `medium`. An export is a file that people share. A redaction gap leaks personal data. The router tier rises. The thorough review does not start. Check beyond the criteria: open each file type and search it for the test name and date.
- Decision: The story has a done checkpoint (`done_checkpoint = true` in `tickets.toml`). A person confirms the result before the loop goes on.
- Assumption: The PNG renderer is `matplotlib`, which `pyproject.toml` lists in the `ml` and docs extras, or Pillow if present. The builder keeps the engine importable without it and fails with a clear message when the export needs it. A new dependency needs a license check and a `THIRD_PARTY_NOTICES.md` line.
- Assumption: `docs/agents/reports.md` is the reports guide named in `AGENTS.md`.
