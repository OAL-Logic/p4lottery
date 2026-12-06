---
id: 6
type: story
title: "As-Built Spec & Architecture Reconciliation (Epics 1–6)"
parent: epic-epics-3-6-retrospective-remediation
covers: []
okrs: []
invariants: []
context: ["_bmad-output/initiative-lottery-engine/web-pwa-architecture/web-pwa-architecture.md", "_bmad-output/initiative-lottery-engine/web-pwa-contracts/web-pwa-contracts.md", "_bmad-output/initiative-lottery-engine/archive-v6/epics.md"]
after: []
refined: false
hitl: false
risk: low
---

<!-- Refined Story: source is the Epic 5 and Epic 6 remediation specs (capability CAP-6 and CAP-5). The story traces to no epic requirement. Requirement IDs are local (S6-). Refinement stays open until the Open question below has an answer. -->

# As-Built Spec & Architecture Reconciliation (Epics 1–6)

## Description

Planning documents say things that the code no longer does: the Web PWA architecture and contracts, and the acceptance criteria of the early stories. This story updates the documents so that the text equals the as-built behavior and records the scope decisions.

## Requirements

- **S6-a — Reconciliation header:** WHEN the story is done, the architecture and contracts documents shall start with a reconciliation header that lists the as-built facts.
- **S6-b — As-built facts:** The header shall state five facts: 56 routes with `?view=`, `web/scripts/`, 6 Dexie stores, `draws[].pools[][]`, and `latestContestId >= 0` for an empty snapshot.
- **S6-c — Conflicts fixed:** WHEN a section conflicts with a fact in the header, the section shall change in place.
- **S6-d — Scope decisions:** The documents shall record that Epic 3 and Epic 4 are library primitives and that desktop is local-only.
- **S6-g — Legacy clients:** The documents shall record that Expo and TUI are legacy next to the Web PWA.
- **S6-e — Unmeasured claims:** The story shall remove accuracy and tuning claims that no benchmark in the repository measures.
- **S6-f — Guardrail:** WHEN `python3 scripts/check_no_pii.py` runs, it shall report no hit.

## Invariants & Boundaries

- Must not change: code, tests and configuration.
- Must not edit done tickets or their plans. They stay as written.
- Must not delete a file without a recorded reason in the story Notes.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| S6-a, S6-b | architecture and contracts files | header present with five facts | File check |
| S6-c | grep the old values (`50 routes`, `5 stores`) | no stale value outside the header history | Command check |
| S6-d | both documents | the three scope decisions appear | File check |
| S6-f | repository scan | exit 0 | Command check |

Verify: Read the first screen of each document. The header lists the as-built facts, and `grep` finds no stale value.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/epic-epics-3-6-retrospective-remediation.md, section Boundaries
- evidence — _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/spec-epic-6-remediation/remediation-scope.md, row CAP-5
- evidence — _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/spec-epic-5-remediation/remediation-map.md, row CAP-6

## Notes

- Open question: Where do the Epic 1 to Epic 5 acceptance criteria live now? The source specs name `archive-v6/epics.md` and files in `_bmad-output/implementation-artifacts/`. The folder `implementation-artifacts/` no longer exists after the v6 to v7 migration. `archive-v6/epics.md` is an archive. Edit the archive, or write the reconciliation into the v7 epic files, or only into the two Web PWA documents? Scope decision for the user.
- Assumption: The files `6-1-disassembly-indexing-constant-extraction.md`, `6-2-opentui-filter-palette.md`, `6-3-wheel-matrix-visualizer.md`, `6-4-tui-retina-spatial-rendering.md` and `5-1-modular-test-factory-kgv-baselines.md` are gone with the migration. The builder confirms and removes the item from scope.
- Assumption: Wording in the "as-built" header follows ASD-STE100 because the documents are under `_bmad-output` (exempt from Vale). Keep sentences short anyway.
