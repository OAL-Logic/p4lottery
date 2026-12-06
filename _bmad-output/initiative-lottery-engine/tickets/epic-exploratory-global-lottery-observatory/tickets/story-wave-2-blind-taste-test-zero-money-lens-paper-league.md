---
id: 9
type: story
title: "Wave 2: Blind Taste Test & Zero-Money Lens Paper League"
parent: epic-exploratory-global-lottery-observatory
covers: [R3]
okrs: []
invariants: []
context:
  - engine/modules/observatory.py
  - engine/cli/commands/observatory.py
  - engine/modules/edge_pwa.py
  - engine/modules/hardware_entropy.py
  - tests/test_observatory.py
  - DESIGN.md
  - EXPERIENCE.md
  - _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md
after: [4, 6]
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the observatory SPEC, capability CAP-6 (stories.yaml entry 9; architecture AD-3, which closes the storage spike). Requirement IDs cite epic R3. -->

# Wave 2: Blind Taste Test & Zero-Money Lens Paper League

## Description

Players judge a lens better when they do not know its name. This story hides lens origins behind two labels until the draw, and adds a virtual league that scores lenses over many draws. It uses no real money. State lives in a local SQLite database (AD-3).

## Requirements

- **R3-a — Masked tickets:** WHEN the user starts a Blind Taste Test, the command shall create two unlabeled ticket sets, `SPECIMEN ALPHA` and `SPECIMEN BETA`.
- **R3-b — Hygiene match:** WHEN the command creates the two sets, both shall pass the same hygiene level.
- **R3-c — Seal:** WHEN the test starts, the command shall seal the lens origin of each set in the arena database.
- **R3-d — Lock kept:** WHILE the test is sealed, every output, including the handoff envelope, shall hide the lens names.
- **R3-e — Reveal:** WHEN the official draw is in the archive or the user asks, the command shall reveal the lens of each set once.
- **R3-f — No second reveal change:** IF a set is already revealed, THEN the command shall keep the first reveal unchanged.
- **R3-g — League entries:** WHEN a draw result arrives, the Paper League shall score each virtual entry of at least two lenses and of Pure Random.
- **R3-h — Standings:** WHEN the user opens the league, it shall list standings over all scored draws, paged when the list is long.
- **R3-i — Storage:** The command shall store sealed envelopes and standings in a SQLite database in WAL mode at `data/observatory_arena.sqlite`.
- **R3-j — Snapshot:** WHEN the user exports the arena state, the command shall write a deterministic JSON snapshot.
- **R3-k — No money:** The league shall hold no payment feature and no real-money entry.
- **R3-l — Shortcut:** WHEN the user presses `b` in the TUI, the TUI shall open the Blind Taste Test.

## Invariants & Boundaries

- Must not change: the DuckDB draw archive (`data/lottery.db`) and the forensic ledger. The arena has its own database.
- Must not add a dependency. Use the standard `sqlite3` module.
- Must not store a name or a birth date in the arena database.
- Must not assume a game. Test `br/mega-sena`, `br/lotofacil` and `us/powerball`, and the zero-indexed `br/lotomania`.
- Out of scope: the mobile app and Desktop views.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R3-a, R3-b | start a test on each reference game | two sets, same hygiene audit | Automated test |
| R3-c, R3-d | sealed test, then a handoff envelope | lens names absent everywhere | Automated test |
| R3-e, R3-f | reveal twice | first reveal kept | Automated test |
| R3-g, R3-h | five scored draws, two lenses plus Pure Random | three rows in the standings | Automated test |
| R3-i | open the file | WAL mode on | Unit test |
| R3-j | export twice | identical JSON | Automated test |
| R3-k | search the CLI help | no payment option | Text test |

Verify: Start a test, hide the lens names, add a draw result and reveal. The reveal shows each lens once. Then print the league standings.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/epic-exploratory-global-lottery-observatory.md, section Notes (storage decision)
- architecture — _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md (AD-2, AD-3)
- design — DESIGN.md; EXPERIENCE.md, section on the pre-reveal and post-reveal states

## Notes

- Risk: `medium`. The story adds a new persistent store and a seal that other outputs must respect. The router tier rises. The thorough review does not start.
- Decision: The plan has a human checkpoint (`plan_checkpoint = true`). The loop stops after the plan.
- Decision: The storage spike is closed. AD-3 chose SQLite in WAL mode (epic Notes, 2026-12-06).
- Assumption: `data/observatory_arena.sqlite` is runtime state, so it is git-ignored. Story 11.5 also changes what `data/` tracks. The builder adds the ignore rule and checks story 11.5's list at pickup.
- Assumption: The reveal waits for the next draw of the game. "In the archive" means a draw with an id above the target in the local archive.
