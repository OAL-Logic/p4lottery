---
id: 6
type: story
title: "Wave 1: 3-Second Ticket X-Ray & Mobile Draw-Day Handoff Relay"
parent: epic-exploratory-global-lottery-observatory
covers: [R2]
okrs: []
invariants: []
context:
  - engine/modules/observatory.py
  - engine/cli/commands/observatory.py
  - engine/modules/edge_pwa.py
  - tests/test_observatory.py
  - DESIGN.md
  - EXPERIENCE.md
  - docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
  - _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md
after: [3, 4]
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the observatory SPEC, capability CAP-5 (stories.yaml entry 6; architecture AD-2 and AD-5). Requirement IDs cite epic R2. Scope follows the epic Decision of 2026-12-06: CLI/TUI and shared engine only. -->

# Wave 1: 3-Second Ticket X-Ray & Mobile Draw-Day Handoff Relay

## Description

The pilot prints an X-Ray box. This story makes it the full nutrition label on every generated ticket in the CLI and TUI: game, specimen balls, lens blend, hygiene strip, contrarian score and exact odds. It also adds a payload that carries the tickets to a phone with no personal data.

## Requirements

- **R2-a — Every ticket:** WHEN the CLI or TUI prints a generated ticket, it shall print its X-Ray card.
- **R2-b — Card content:** The X-Ray card shall show the game and vendor, the specimen balls, the lens blend, the hygiene strip, the contrarian score and the exact odds.
- **R2-c — Ball labels:** The card shall label each ball `ODD` or `EVN` and style a bonus ball in a distinct way.
- **R2-d — Exact odds:** The card shall print the jackpot odds as the exact rational value from `DrawRules`.
- **R2-e — Plain mode:** WHEN `NO_COLOR` is set or `--plain` is given, the card shall print in ASCII with the same fields.
- **R2-f — Handoff payload:** WHEN the user asks to send tickets to mobile, the command shall build a JSON envelope with schema `p4.handoff.v1`.
- **R2-g — Payload size:** The compressed envelope shall be 2 KB or smaller.
- **R2-h — Receipt:** The envelope shall carry a SHA-256 receipt digest.
- **R2-i — Blind state:** WHEN a Blind Taste Test is active, the envelope shall keep its lock state and hide the lens origins.
- **R2-j — No PII:** The envelope shall hold no name, no birth date and no numerology input.
- **R2-k — Redaction gate:** IF the envelope holds a PII field, THEN the command shall refuse to emit it.
- **R2-l — Zero-indexed pool:** WHEN the pool starts at 0, the card shall show 0 as a valid ball.

## Invariants & Boundaries

- Must not change: the pilot's X-Ray fields that stories 14.3 and 14.4 use, and the hygiene rules of story 14.4.
- Must not send data over a network. The command prints a QR code or writes a local file.
- Must not claim a win chance. The card shows exact odds with the label "Entertainment".
- Must not assume a game. Odds, ball count and bonus styling come from `DrawRules`.
- Out of scope: the mobile app that reads the envelope, and Desktop and Web X-Ray views (parked in the epic Notes).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R2-a, R2-b | tickets for `br/mega-sena`, `br/lotofacil`, `us/powerball` | each ticket has a card with all six fields | CLI test |
| R2-c | `us/powerball` ticket | bonus ball styled apart | CLI test |
| R2-d | `br/mega-sena` | `1 in 50,063,860` | Unit test |
| R2-e | `NO_COLOR=1` | no escape codes; same fields | CLI test |
| R2-f, R2-g, R2-h | envelope for 5 tickets | schema value, size at most 2 KB, digest verifies | Unit test |
| R2-i | active blind test | lock state kept; lens names absent | Unit test |
| R2-j, R2-k | runtime name `JANE DOE` and date `1990-01-01` in the session | not in the envelope; a planted field blocks emission | Negative test |

Verify: Generate tickets for the three reference games with `./p4lottery`. Each ticket shows the card. Send them to mobile and inspect the envelope. It holds no personal field. Then run `python3 scripts/check_no_pii.py`.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/epic-exploratory-global-lottery-observatory.md, section Requirements
- spec — _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/observatory-concepts.md, section Ticket X-Ray Reference Diagram
- architecture — _bmad-output/initiative-lottery-engine/arch-lottery-observatory-2026-11-27/arch-lottery-observatory-2026-11-27.md (AD-2, AD-5)
- design — DESIGN.md, EXPERIENCE.md

## Notes

- Risk: `medium`. The handoff envelope leaves the machine and must hold no personal data. The router tier rises. The thorough review does not start. Check beyond the criteria: decode a real envelope and read every field by hand.
- Decision: The plan of this story has a human checkpoint (`plan_checkpoint = true` in `tickets.toml`). The loop stops after the plan for a person to review it.
- Source: `TicketXRay` and the hygiene audit already exist in `engine/modules/observatory.py` (the pilot). This story extends them and adds the handoff.
- Assumption: AD-2 names `engine/modules/edge_pwa.py` as the envelope sealer. The builder reads it first and reuses it if it fits.
- Assumption: The QR code is printed in the terminal. The builder picks a pure-Python QR approach or a text fallback. A new dependency needs a license check and a line in `THIRD_PARTY_NOTICES.md` (`AGENTS.md`, Third-Party Content policy).
