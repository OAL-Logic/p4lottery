---
id: 2
type: story
title: "Wave 1: 3-Altitude Progressive Disclosure & Bookmarked Game Collections"
parent: epic-exploratory-global-lottery-observatory
covers: [R1]
okrs: []
invariants: []
context:
  - DESIGN.md
  - EXPERIENCE.md
  - docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
  - docs/adr/0005-fringe-crazy-theories-and-popperian-falsification.md
  - _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md
  - _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/observatory-concepts.md
after: []
refined: true
hitl: false
risk: low
---

# Wave 1: 3-Altitude Progressive Disclosure & Bookmarked Game Collections

## Description

As an Observatory player switching between quick draw-night play and deep analysis, I want non-destructive `Ritual / Explorer / Lab` mode switching and bookmarked game collections grouped by Individual, Country, or Vendor. This story covers the CLI/TUI and the shared engine contract only.

## Requirements

- **R1 — Altitude switch:** WHEN the user selects Ritual, Explorer or Lab, the CLI shall show only that altitude's controls.
- **R1 — State kept:** WHEN the altitude changes, the CLI shall keep the active game, lens blend and fun budget unchanged.
- **R1 — Ritual in one step:** WHEN the user runs Ritual on a game, the CLI shall print rule-valid tickets with no statistical panel.
- **R1 — Bookmarks:** WHEN the user stars a game, the CLI shall keep it in the bookmark list across sessions.
- **R1 — Grouping:** WHEN the user picks a grouping, the CLI shall list bookmarks by Individual, Country or Vendor.
- **R1 — Group launch:** WHEN the user selects a group, the CLI shall start the wizard for every game in the group.
- **R1 — Empty first run:** IF no game is bookmarked, THEN the CLI shall show one prompt that names Mega-Sena, Lotofácil and Powerball.
- **R1 — Unknown game:** IF a bookmarked game is no longer registered, THEN the CLI shall skip it and name it in a notice.
- **R1 — No stored PII:** The CLI shall store no personal input in the bookmark file.

## Invariants & Boundaries

- Binding invariants: none beyond the epic.
- Must not change: the current `./p4lottery observatory` options and `--plain` / `NO_COLOR` output.
- Out of scope: Desktop, Web and Mobile parity (parked in the epic Notes).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| Altitude switch | Switch Ritual → Explorer → Lab on `br/mega-sena` | Ritual shows no Lab control. Game, blend and budget are equal after each switch | Automated CLI test |
| Ritual in one step | Ritual run on each of `br/mega-sena`, `br/lotofacil`, `us/powerball` | Rule-valid tickets, no statistical panel | Parametrized test |
| Bookmarks | Star two games, restart | Both games are listed, grouped each of 3 ways | Automated test |
| Empty first run | Fresh bookmark file | One prompt names the 3 games | Automated test |
| Unknown game | Bookmark an unregistered slug | Notice names it, others still load | Negative test |
| PII | Run `python3 scripts/check_no_pii.py` | Exit 0 | Script |

Verify: Run `./p4lottery observatory` in each altitude on the three reference games, then star a game, restart, and see it grouped by Country.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/epic-exploratory-global-lottery-observatory.md, section Requirements
- design — DESIGN.md, section Components
- design — EXPERIENCE.md, section Component Patterns
- design — EXPERIENCE.md, section State Patterns
- architecture — _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md (AD-1, AD-5)

## Notes

- Assumption: The bookmark file lives in a git-ignored local path under `data/`. Confirm the path at pickup.
- Assumption: Wave 1 persists the altitude, game and budget between runs. The pilot keeps them only in flags.
