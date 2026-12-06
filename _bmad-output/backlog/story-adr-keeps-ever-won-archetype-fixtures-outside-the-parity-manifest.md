---
type: story
title: "ADR keeps Ever-Won archetype fixtures outside the parity manifest"
context: ["_bmad-output/initiative-lottery-engine/tickets/epic-verified-covering-wheel-lab-full-history/epic-verified-covering-wheel-lab-full-history-retrospective.md", "docs/adr/INDEX.md"]
after: []
refined: false
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# ADR keeps Ever-Won archetype fixtures outside the parity manifest

## Description

A written decision record explains why `ever-won-archetypes.v1.json` stays outside `PARITY_SLUGS` and `parity-fixture.v1.json`. Future contributors then do not fold the three archetype games into the four-game parity manifest by mistake.

## Requirements

- **REQ-01 — ADR file:** The ADR author shall add one file in `docs/adr/` that uses the next free number and the format of the existing ADRs.
- **REQ-02 — Decision:** The ADR shall state that `ever-won-archetypes.v1.json` stays outside `PARITY_SLUGS` and `parity-fixture.v1.json`.
- **REQ-03 — Reason:** The ADR shall state that every other parity pipeline then applies to exactly four games.
- **REQ-04 — Archetypes:** The ADR shall name `br/dupla-sena` (multi-draw), `br/dia-de-sorte` (categorical) and `eu/euro-millions` (bonus pool) as the covered archetypes.
- **REQ-05 — Alternative:** The ADR shall name the rejected alternative: adding the three games to the manifest.
- **REQ-06 — Index:** The ADR author shall add the new ADR to `docs/adr/INDEX.md`.
- **REQ-07 — Style:** IF the Vale check reports an `error` alert on the ADR, THEN the author shall fix the prose before commit.
- **REQ-08 — Facts match code:** WHEN the ADR cites a file or command, that file or command shall exist in the repo.

## Invariants & Boundaries

- Must not change: the manifest, `PARITY_SLUGS`, the fixtures and any code. This story writes documentation only.
- Write in ASD-STE100 English and keep the PII guardrail clean.
- Record the decision from the 8.3 plan and commit `772d032`. Do not invent new reasons.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-06 | List `docs/adr/` and read `INDEX.md` | New file has the next number and an index row | Manual read |
| REQ-02 to REQ-05 | Read the ADR | Decision, reason, three archetypes and rejected alternative are all present | Manual read |
| REQ-07 | Run Vale on the file | No `error` alerts | CLI check |
| REQ-08 | Open each cited path | Each exists | Manual read |

Verify: `python3 scripts/check_no_pii.py` passes and `git diff --stat` shows only `docs/adr/` files changed.

## References

- retrospective — _bmad-output/initiative-lottery-engine/tickets/epic-verified-covering-wheel-lab-full-history/epic-verified-covering-wheel-lab-full-history-retrospective.md, Decision records and open question 2
- source plan — _bmad-output/initiative-lottery-engine/tickets/epic-verified-covering-wheel-lab-full-history/tickets/story-1-click-have-my-numbers-ever-won-full-history-checker-plan.md, Design Notes
- format — docs/adr/0007-backtest-services-layer.md

## Notes

- Decision: 2026-12-06 The user approved writing this ADR, after the retrospective left it as an open question.
