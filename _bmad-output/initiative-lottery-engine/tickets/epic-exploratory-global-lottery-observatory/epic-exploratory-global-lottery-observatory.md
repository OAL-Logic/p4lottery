---
tracker_id: ""
type: epic
title: "Exploratory Global Lottery Observatory (Waves 1–3)"
parent: initiative-lottery-engine
covers: ["R46", "R47", "R48", "R49", "R50"]
sources:
  - _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/SPEC.md
companions:
  - _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/.memlog.md
  - _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/observatory-concepts.md
  - _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/validation-protocol.md
after: []
status: in-progress
refined: true
risk: low
---

# Exploratory Global Lottery Observatory (Waves 1–3)

## Description

Evolve `p4lottery` into a transparent, 3-altitude (*Ritual / Explorer / Lab*) multi-disciplinary global lottery observatory uniting lens blending, orthodox combinatorial hygiene, 3-second Ticket X-Ray, Popperian falsification, responsible-play guardrails, and an extensible 30-line Hypothesis Plugin SDK.

## Outcome

Players blend scoring lenses, X-Ray every ticket and test strategies against a random baseline, with honest odds and no streak-chasing language.

## Requirements

- R1 (parent R46): The system shall let the user blend scoring lenses, compare them with Pure Random on the same draw, and apply one saved lens recipe to any supported game.
- R2 (parent R47): The system shall show a Ticket X-Ray on every generated ticket with its lens blend, hygiene status, crowding score and exact odds.
- R3 (parent R48): When the user asks, the system shall test a strategy against a Random Baseline and report the result against its null hypothesis, with no real-money wagering.
- R4 (parent R49): The system shall track a fun budget and show historical variance, and shall use no streak-chasing language and no win-percentage claim.
- R5 (parent R50): Where the user supplies a hypothesis plugin or a time-series file, the system shall test it against draw history and export a PII-free result card.

## Done when

- Every story of this epic is done.
- Each capability passes on `br/mega-sena`, `br/lotofacil` and `us/powerball`.
- A hygiene change leaves the scorer weights byte-identical.
- Esoteric lenses stay out of auto-ensembles (ADR-0005).
- `python3 scripts/check_no_pii.py` exits 0.

## Boundaries

- Real-money wagering is out of scope.
- The pilot targets (85% decode the X-Ray in 3 seconds, 80% rate the guardrails helpful) are not requirement clauses.

## References

- spec - _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/SPEC.md (contract and stories.yaml; migrated as written)
- parent - _bmad-output/initiative-lottery-engine/initiative-lottery-engine.md

## Notes

- Decision: Migrated from v6 `epics.md` Epic 14 on 2026-12-06.
- Source: `_bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/SPEC.md` (`CAP-1`–`CAP-8`), `stories.yaml` (1:1 story numbering `14.1`–`14.14`), `DESIGN.md`, `EXPERIENCE.md`, `ADR-0004`, and `ADR-0005`.
- Decision: 2026-12-06 Refined with the user (Sofia). Parent lines and existing specs settle the scope, so no epic PRD is needed.
- Decision: 2026-12-06 Stories 14.1-14.14 adopt `stories.yaml` as written. Dependencies and checkpoints added; `plan_checkpoint` follows `spec_checkpoint`.
- Decision: 2026-12-06 Stories 14.2, 14.6 and 14.10 cover the CLI/TUI and the shared engine contract only.
- Parked: Desktop, Web and Mobile parity for the altitude switch, the X-Ray and the budget guardrails. A later epic owns it.
- Decision: 2026-12-06 The CAP-6 storage spike is closed by `AD-3` (SQLite WAL). Story 14.9 builds on it.
- Source conflict: The plan for 14.1 says the pilot shipped Blind Taste Test, Streak Cool-Down and stubbed CSV correlation. Commit `126db41` holds only altitudes, lens parsing, hygiene, X-Ray and the Spaghetti comparison. Stories 14.8, 14.9, 14.10 and 14.13 own the missing parts.
- Note: `arch-lottery-observatory` plans separate modules (`patchbay.py`, `hygiene.py`, `xray.py`). The pilot keeps them in `engine/modules/observatory.py`. Stories 14.3, 14.4 and 14.6 may split them out.
