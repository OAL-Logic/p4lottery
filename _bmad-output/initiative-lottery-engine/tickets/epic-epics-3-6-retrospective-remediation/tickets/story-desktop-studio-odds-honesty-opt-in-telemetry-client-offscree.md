---
id: 4
type: story
title: "Desktop Studio Odds Honesty, Opt-In Telemetry Client & Offscreen Test Stability"
parent: epic-epics-3-6-retrospective-remediation
covers: [R7]
okrs: []
invariants: []
context: ["desktop/src/tabs/ev.py", "desktop/src/telemetry/client.py", "desktop/src/telemetry/manager.py", "desktop/src/tabs/telemetry.py", "desktop/src/main.py", "gateway/telemetry_hub.go", "gateway/telemetry_hub_test.go", "tests/test_desktop_gateway.py", "tests/test_desktop_telemetry.py", "tests/test_desktop_logic.py"]
after: []
refined: true
hitl: false
risk: high
---

<!-- Refined Story: source is the Epic 5 remediation spec, capabilities CAP-3, CAP-4 and CAP-5 (companion `remediation-map.md`). Requirement IDs cite epic R7. -->

# Desktop Studio Odds Honesty, Opt-In Telemetry Client & Offscreen Test Stability

## Description

The desktop Expected Value tab multiplies the jackpot by a hardcoded `1,000,000` and divides by a hardcoded `10,000,000`, so it shows odds that no game rule gives. The telemetry client starts without consent and shares an `asyncio` primitive across threads. Desktop tests crash with exit code 139. This story makes the numbers true, the client opt-in and the tests stable.

## Requirements

- **R7-a — Rule odds:** WHEN the Expected Value tab shows odds, it shall take them from `rules.jackpot_odds` or from `discrete_math`.
- **R7-b — No fixed constants:** The tab shall contain no hardcoded jackpot multiplier or odds divisor.
- **R7-c — Honest label:** WHEN the tab shows a co-occurrence view, it shall label the view as co-occurrence and show no `+EV` claim.
- **R7-d — Strategy value:** WHERE the tab shows an expected value, it shall compute it with `ExpectedValueStrategy`.
- **R7-e — Telemetry opt-in:** WHEN the desktop app starts, it shall not open a telemetry connection until the user enables it.
- **R7-f — Thread safety:** WHEN the telemetry client stops from another thread, it shall use a `threading.Event`.
- **R7-g — Escaped log:** WHEN the telemetry tab appends a log line, it shall escape HTML.
- **R7-h — Event styles:** WHEN a `DECOHERENCE` or `SUCCESS` event arrives, the tab shall show it with its own style.
- **R7-i — Hub buffer:** WHEN the hub broadcasts a message, it shall send a copy of the read buffer.
- **R7-j — Offscreen tests:** WHEN `QT_QPA_PLATFORM=offscreen` runs the desktop suites, they shall finish with exit code 0.
- **R7-k — Real contract test:** The gateway test in `tests/test_desktop_gateway.py` shall assert a client and contract behavior, not a dict literal.

## Invariants & Boundaries

- Must not change: the gateway protocol and the message schema.
- Must not claim a positive expected value without a computed value that supports it.
- Must not assume a game. Use each game's `DrawRules` (`br/mega-sena`, `br/lotofacil`, `us/powerball`).
- Out of scope: the `/telemetry` route in the gateway router. Story 11.2 fixes it.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R7-a, R7-b | `br/mega-sena` and `us/powerball` rules | displayed odds equal the rule odds | Offscreen numeric test |
| R7-c | co-occurrence view | label says co-occurrence, no `+EV` text | Offscreen test |
| R7-e | app start with the default config | no connection attempt | Automated test |
| R7-g, R7-h | log line with `<b>x</b>` and a `DECOHERENCE` event | tag text shown as text; style applied | Offscreen test |
| R7-i | burst of messages with a reused buffer | each subscriber gets its own message | `go test -race` |
| R7-j | three desktop suites, offscreen | exit code 0, no segfault | Command check |

Verify: Run `QT_QPA_PLATFORM=offscreen pytest tests/test_desktop_gateway.py tests/test_desktop_logic.py tests/test_desktop_telemetry.py` and `cd gateway && go test -race -run TestTelemetry ./...`. Both pass.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/epic-epics-3-6-retrospective-remediation.md, section Requirements
- evidence — _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/spec-epic-5-remediation/remediation-map.md, rows CAP-3, CAP-4 and CAP-5

## Notes

- Risk: `high`. The tab states odds and expected value to a user who may spend money on them. A wrong number misleads. Check beyond the criteria: compare the shown odds for three games with the published rule odds by hand.
- Assumption: The telemetry opt-in is a setting in the desktop app, off by default. Its label and place are a UX choice for the builder. If the user wants a specific design, offer the UX designer in a fresh chat.
- Assumption: `desktop/src/telemetry/manager.py` holds the QThread teardown that crashes. The builder reproduces the segfault before the fix.
