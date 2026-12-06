---
id: 2
type: story
title: "Gateway WebSocket `/telemetry` Through the Real Router Stack"
parent: epic-shared-core-remediation-from-the-epic
covers: [R4, R6]
okrs: []
invariants: []
context: ["gateway/main.go", "gateway/telemetry_hub.go", "gateway/telemetry_hub_test.go", ".github/workflows/ci.yml"]
after: []
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the Epic 2 retrospective, finding F-01. Requirement IDs cite epic R4 and R6. -->

# Gateway WebSocket `/telemetry` Through the Real Router Stack

## Description

The production gateway answers `GET /telemetry` with HTTP 501. The cache middleware wraps the response writer, and the wrapper cannot hijack the connection. The 60 s timeout also cancels long WebSocket sessions. A test that mounts the hub without the router hid this.

## Requirements

- **R4-a — Upgrade:** WHEN a client sends a WebSocket upgrade request to `/telemetry` on the real router, the gateway shall answer HTTP 101.
- **R4-b — Messages:** WHILE a client holds the `/telemetry` connection, the gateway shall deliver each message the hub broadcasts.
- **R4-c — No cache:** WHEN a request carries `Upgrade: websocket`, the gateway shall skip `CacheMiddleware`.
- **R4-d — No timeout:** WHEN a `/telemetry` connection lasts longer than 60 s, the gateway shall keep it open.
- **R6-a — Cache race:** WHEN requests reach the cache from several goroutines, the gateway shall guard the cache map with a lock.
- **R6-b — Router test:** The gateway test suite shall mount the real router and middleware stack for the `/telemetry` test.
- **R6-c — CI:** WHEN the CI workflow runs, it shall run `go test -race ./...` in `gateway/`.
- **R4-e — Other routes:** WHEN a request has no upgrade header, the gateway shall still cache and time out as before.

## Invariants & Boundaries

- Must not change: the cache behavior and the 60 s timeout of every non-upgrade route.
- Must not change: the PQC TLS middleware and the key rotation code.
- Must not add a second WebSocket library. The fix uses `Hijack()` and `Unwrap()` or a bypass, not both.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R4-a, R4-b | WebSocket client to the real router `/telemetry` | HTTP 101, one broadcast message received | Go test with `-race` |
| R4-c | upgrade request after a cached `GET` | cache not read or written | Go test |
| R4-d | connection held 61 s (or a test timeout of 2 s) | connection still open | Go test with a short timeout |
| R6-a | 50 concurrent cached `GET` requests | no data race | `go test -race` |
| R4-e | `GET /health` twice | second answer comes from cache | Go test |

Verify: Build the gateway, start it and connect a WebSocket client to `ws://localhost:8080/telemetry`. The client gets HTTP 101 and one message.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-shared-core-remediation-from-the-epic/epic-shared-core-remediation-from-the-epic.md, section Requirements
- evidence — _bmad-output/initiative-lottery-engine/tickets/epic-the-oracles-retina/epic-the-oracles-retina-retrospective.md, finding F-01

## Notes

- Risk: `medium`. The gateway is the public entry point, but the change is local to one route. The router tier rises. The thorough review does not start (only `risk: high` starts it).
- Assumption: The gateway has no `gateway` job in CI today (`.github/workflows/ci.yml` shows only the Python and web jobs). The builder adds one job. A Go toolchain version comes from `gateway/go.mod`.
- Assumption: Either fix of F-01 is valid: the bypass for upgrade requests, or `Hijack()` and `Unwrap()` on the recorder. The builder picks the smaller change.
