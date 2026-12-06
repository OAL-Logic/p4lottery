---
id: 2
type: story
title: "Forensic Obsidian PII Guard, Deferred Ledger Restore & Epic 4 CI Parity"
parent: epic-epics-3-6-retrospective-remediation
covers: [R3, R4]
okrs: []
invariants: []
context: ["engine/modules/obsidian_export.py", "engine/modules/ledger.py", "engine/modules/replay.py", "_bmad-output/initiative-lottery-engine/deferred-work.md", "tests/test_obsidian_export.py", "tests/test_forensic_ledger.py", "tests/test_forensic_replay.py"]
after: []
refined: true
hitl: false
risk: high
---

<!-- Refined Story: source is the Epic 4 retrospective (the asset-class factory epic). Requirement IDs cite epic R3 and R4. -->

# Forensic Obsidian PII Guard, Deferred Ledger Restore & Epic 4 CI Parity

## Description

`export_to_obsidian()` writes the raw narrative to disk with no PII redaction. It also ignores the strategy name in the ledger entry. Two deferred items of Story 4.2 were deleted by mistake, and the Epic 4 tests do not run in CI. This story closes these three gaps.

## Requirements

- **R4-a — Redaction:** WHEN `export_to_obsidian()` writes a narrative, it shall replace PII values with `[REDACTED PII]` before the write.
- **R4-b — Frontmatter:** WHEN the exported frontmatter holds a PII field, the export shall redact it.
- **R4-c — Strategy source:** WHEN a ledger entry carries `source-strategy` in its metadata, the export shall write that value.
- **R4-d — No source:** IF the entry has no `source-strategy`, THEN the export shall write the documented default.
- **R4-e — Guardrail:** WHEN `python3 scripts/check_no_pii.py` scans an exported file, it shall report no hit.
- **R3-a — Ledger intact:** WHEN the export reads the ledger, it shall leave the hash chain unchanged.
- **R3-b — Deferred items:** WHEN the story is done, `deferred-work.md` shall hold Story 4.2's two deleted items under new ids.
- **R3-c — CI:** WHEN the CI workflow runs, it shall run the Epic 4 Python suites: ledger, replay, kelly and Obsidian export.

## Invariants & Boundaries

- Must not change: the append-only behavior and the `verify()` result of `ForensicLedger`.
- Must not write real PII in a test or a fixture. Use `JANE DOE` and `1990-01-01` (`AGENTS.md`, Privacy policy).
- Must not assume a game. Test the export for `br/mega-sena`, `br/lotofacil` and `us/powerball` entries.
- Must not reuse deferred ids that Story 4.3 already took (`DW-11`, `DW-12`).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R4-a, R4-b | narrative with `JANE DOE` and `1990-01-01` | file holds `[REDACTED PII]`, not the values | Automated test |
| R4-c, R4-d | entry with and without `source-strategy` | value written; default written | Automated test |
| R4-e | export of the test narrative | `check_no_pii.py` exits 0 | Command check |
| R3-a | `verify()` before and after an export | both true, same head hash | Automated test |
| R3-b | `deferred-work.md` | two new entries with the Story 4.2 text | File check |
| R3-c | CI file | the four suites are collected | CI run |

Verify: Export a narrative that holds the test name and birth date. Open the file. It shows `[REDACTED PII]` and neither value. Then run `python3 scripts/check_no_pii.py`.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/epic-epics-3-6-retrospective-remediation.md, section Requirements
- evidence — _bmad-output/initiative-lottery-engine/tickets/epic-the-asset-class-factory/epic-the-asset-class-factory-retrospective.md, findings on `export_to_obsidian` and on `DW-11`, `DW-12`
- policy — AGENTS.md, section Privacy & No-PII Policy

## Notes

- Risk: `high`. The export writes personal data to files that a user may sync or share. Check beyond the criteria: grep the exported vault folder for the test name and date after a full run.
- Assumption: The text of Story 4.2's deleted items comes from `git show 9aca7ac` (`DW-11`: replay payload delivery, `DW-12`: `SpatialRetina` render coverage). The builder restores them under the next free ids.
- Assumption: `export_to_obsidian()` has no production caller today (retrospective). Wiring it to a CLI command is out of scope.
