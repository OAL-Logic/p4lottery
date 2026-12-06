---
title: 'Gateway WebSocket /telemetry Through the Real Router Stack'
type: bugfix
ticket: '2'
created: '2026-12-06'
status: done
baseline_revision: 'b33244c02a5d8cf7042556bac62f52ddc9088c53'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 2
followup_review_recommended: false
context: ["gateway/main.go", "gateway/telemetry_hub.go", "gateway/telemetry_hub_test.go", ".github/workflows/ci.yml"]
warnings: [oversized]
deferred:
  - summary: >-
      CacheMiddleware serves cached proxied GET responses before AuthMiddleware runs, and its key ignores X-API-KEY, so an unauthenticated client can read an authenticated response for up to 10 s.
    evidence: |-
      Pre-existing: r.Use(CacheMiddleware(10s)) is mounted on the root router before the r.Group that applies AuthMiddleware, and cacheKey(r) is URL + X-Lottery-Version only. Story 11.2 forbids changing non-upgrade cache behavior, and no other story of epic 11 owns the epic's "cache-auth" defect.
    location: >-
      gateway/main.go CacheMiddleware / newRouter
    severity: high
---

<intent-contract>

## Intent

**Traces:** R4, R6 (story R4-a, R4-b, R4-c, R4-d, R4-e, R6-a, R6-b, R6-c)

**Problem:** The production gateway answers `GET /telemetry` with HTTP 501: `CacheMiddleware` wraps the writer in a `responseRecorder` that cannot `Hijack()`, and `middleware.Timeout(60s)` cancels long WebSocket sessions. The cache map has no lock, and the only telemetry test mounts the hub without the router, so CI never saw it.

**Approach:** Extract the router into a constructor that tests can mount. One `isWebSocketUpgrade(r)` predicate makes upgrade requests skip both the cache and the timeout (the bypass fix, not `Hijack()`/`Unwrap()`). Lock the cache, add real-router `-race` tests, and add a gateway CI job.

## Boundaries & Constraints

**Always:**
- Non-upgrade routes keep today's cache behavior (10 s TTL, `/health` exempt, only responses whose handler calls `WriteHeader(200)` are stored) and the 60 s timeout.
- `PQCMiddleware`, `CryptoRegistry`, key rotation, and middleware order stay unchanged.
- `main()` still builds the production router with a 60 s timeout and still starts the UDP listener on 9000 itself.

**Never:**
- Do not add `Hijack()`/`Unwrap()` to `responseRecorder` (story forbids both fixes) or a second WebSocket library.
- Do not rebuild or commit the tracked `gateway/gateway-bin`; build manual-check binaries into a temp dir.
- Do not make `/health` cacheable, and do not fix the implicit-200 status gap in the recorder (it would start caching `/gateway/crypto/status`).
- Do not reorder middleware to fix cache-before-auth (deferred, see Design Notes).
- Do not touch Python, web, or other epic-11 story scope (11.1 PII, 11.3 muon/Kp, 11.4 API, 11.5 `data/`, 11.6 sidecar).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R4-a, R4-b | WS on real router | `websocket.Dial` to `/telemetry` on `httptest.NewServer(newRouter(...))`, then `hub.Broadcast` | HTTP 101; client reads the broadcast payload | Test waits for the subscriber to register before broadcasting |
| R4-c | Upgrade skips cache | cache seeded with a live entry for the `/telemetry` key; upgrade request | HTTP 101 (not the cached body, no `X-Cache: HIT`); cache entry count unchanged | No error expected |
| R4-d | Upgrade skips timeout | router built with a 1 s timeout; WS held 2 s, then broadcast | Client still reads the message | No error expected |
| R4-e cache | Non-upgrade GET still cached | proxied `GET /some/path` with valid `X-API-KEY`, twice, to a fake upstream | 2nd response has `X-Cache: HIT`; upstream hit once | No error expected |
| R4-e timeout | Non-upgrade GET still timed | proxied `GET` to fake upstream | upstream receives `X-Request-Deadline` header | No error expected |
| R4-e health | `/health` unchanged | `GET /health` twice | 200 both times, no `X-Cache` header | No error expected |
| R6-a | Cache race | 50 concurrent proxied cached GETs | all 200; `go test -race` reports no race | No error expected |

</intent-contract>

## Code Map

- `gateway/main.go:21-145` -- `main()` builds the chi router inline; move router construction (middlewares, `/health`, `/telemetry`, auth group with rotate/status/proxy) into `newRouter(hub *TelemetryHub, target *url.URL, apiKey string, timeout time.Duration) http.Handler`. `/telemetry` handler uses the `hub` parameter, not the package global. `main()` keeps env parsing, `NewTelemetryHub()`, `go hub.StartUDPListener(9000)`, and `ListenAndServe(newRouter(hub, target, apiKey, 60*time.Second))`. Keep the package-level `telemetryHub` var only if something else references it (grep).
- `gateway/main.go:53` -- `r.Use(middleware.Timeout(60 * time.Second))`; replace with a skip-on-upgrade wrapper around `middleware.Timeout(timeout)`.
- `gateway/main.go:162-216` -- `cache` map, `CacheMiddleware`, `responseRecorder`. Add an upgrade early-return beside the `/health` check, guard the map with `sync.RWMutex`, store `rec.Header().Clone()`. Extract the key expression `r.URL.String() + ":" + r.Header.Get("X-Lottery-Version")` into `cacheKey(r *http.Request) string` so tests compute keys the same way.
- `gateway/telemetry_hub.go:39-64` -- `Subscribe` calls `websocket.Accept`, then loops on `ctx` writing broadcasts but never reads. After the hijack `r.Context()` is not cancelled on client disconnect, so add one line after `Accept`: `ctx = c.CloseRead(ctx)` (nhooyr's write-only pattern: it answers ping/close frames and cancels `ctx` when the peer goes away). Also in `StartUDPListener` (`telemetry_hub.go:104-119`): `buf` is one reused 4096-byte array and `h.Broadcast(buf[:n])` queues a slice of it on every subscriber channel, so the next `ReadFromUDP` overwrites bytes a `Subscribe` goroutine may still be writing; broadcast a copy (`msg := append([]byte(nil), buf[:n]...)`). Change nothing else in the hub. Subscriber count is `len(h.subscribers)` under `h.mu`.
- `nhooyr.io/websocket@v1.8.17` `accept.go` `verifyClientRequest` -- the library accepts a handshake when `Connection` contains token `upgrade` and `Upgrade` contains token `websocket` (case-insensitive, comma-separated, across all header lines). `isWebSocketUpgrade` must use the same two token checks. It does not check the method, `Sec-WebSocket-Version`, or `Sec-WebSocket-Key`; its doc comment must say exactly that (the two header tokens of an HTTP/1.1 upgrade request), never that it matches everything `websocket.Accept` accepts.
- `gateway/telemetry_hub_test.go` -- existing bare-hub UDP test on port 9123; keep it.
- `gateway/pqc_rotation_test.go` -- builds its own chi routers with `PQCMiddleware`/`AuthMiddleware`; must stay green, do not convert.
- chi `middleware.Logger` (`WrapResponseWriter`) keeps `http.Hijacker`; `httprate`, `RequestID`, `RealIP`, `Recoverer`, `PQCMiddleware` pass `w` through. Only `responseRecorder` breaks the hijack.
- `.github/workflows/ci.yml` -- `changes` job emits `python`/`web` outputs via an `all()` helper and regexes; no Go job exists. No `setup-go` pin in the repo; latest release is `actions/setup-go@v7`. The gateway job needs no `changes` output: it runs on every workflow run (R6-c).
- `CHANGELOG.md` `## [Unreleased]` -- sibling stories add a bold-titled entry with sub-bullets under `### Fixed`/`### Added`/`### Changed`; ASD-STE100 prose.

## Tasks & Acceptance

**Execution:**
- [x] `gateway/main.go` -- add `isWebSocketUpgrade(r *http.Request) bool`: true only when the `Connection` header values contain token `upgrade` AND the `Upgrade` header values contain token `websocket` (case-insensitive, comma-separated tokens, all header lines; a small `headerHasToken(h http.Header, name, token string) bool` helper); extract `newRouter(...)`; wrap the timeout so only requests where `isWebSocketUpgrade` is true skip it; make `CacheMiddleware` skip every request whose `Upgrade` header carries token `websocket` (`headerHasToken(r.Header, "Upgrade", "websocket")`, the literal R4-c trigger; this also covers every full handshake); extract `cacheKey(r)`; add `cacheMu sync.RWMutex` around every `cache` read/write and clone stored headers -- fixes R4-a..R4-d and R6-a while keeping R4-e.
- [x] `gateway/telemetry_hub.go` -- add `ctx = c.CloseRead(ctx)` right after a successful `websocket.Accept` in `Subscribe` -- a disconnected client now ends its goroutine and subscriber at once, which the removed timeout no longer bounds. In `StartUDPListener`, broadcast a copy of `buf[:n]` instead of the reused buffer -- R4-b: each subscriber gets the exact bytes of each datagram.
- [x] `gateway/router_test.go` (new) -- real-router tests for every I/O Matrix row, each test with its own `newRouter` and an `httptest` fake upstream; poll the hub subscriber count (under `hub.mu`, with a deadline) before `Broadcast`; R4-c seeds the entry at `cacheKey(<the upgrade request>)` under `cacheMu`, inspects it, and removes it in `t.Cleanup`; use distinct paths per test because `cache` is package-global. Also: a table test of `isWebSocketUpgrade` (`websocket`/`Upgrade` exact; `WebSocket`/`keep-alive, Upgrade`; `websocket, h2c`; `Upgrade: websocket` with no `Connection` → false; `Connection: Upgrade` with `Upgrade: h2c` → false; no headers → false); a router test that a proxied GET carrying only `Upgrade: websocket` (no `Connection: Upgrade`) still reaches the upstream with `X-Request-Deadline` and is not cached (two such GETs hit the upstream twice, no `X-Cache: HIT`); a test that after the client closes (`CloseNow()`), the hub subscriber count drops to 0 within a deadline with no broadcast sent; and a UDP test: start `hub.StartUDPListener` on a free port (find one by `net.ListenUDP` on port 0, read its port, close it), subscribe a WebSocket client through `newRouter`, send two different JSON `TelemetryMessage` datagrams back to back, and assert the client reads both payloads byte-exact and in order (under `-race`, the reused buffer is a reported race) -- R6-b.
- [x] `.github/workflows/ci.yml` -- add a `gateway` job with no `needs`/`if` (it runs on every workflow run): `actions/checkout@v7`, `actions/setup-go@v7` with `go-version-file: gateway/go.mod` and `cache-dependency-path: gateway/go.sum`, `working-directory: gateway`, `go vet ./...` then `go test -race ./...`, `timeout-minutes: 10`. Leave the `changes` job unchanged -- R6-c.
- [x] `CHANGELOG.md` -- add a `### Fixed` entry under `## [Unreleased]` for Story 11.2 (`/telemetry` 501 → 101 through the real router, upgrade bypass of cache and timeout, cache lock, dead-subscriber cleanup, UDP payload copy, new gateway CI job) -- repo convention.

**Acceptance Criteria:**
- R4-a: WHEN a client sends a WebSocket upgrade request to `/telemetry` on the router `main()` serves, the gateway shall answer HTTP 101.
- R4-b: WHILE a client holds the `/telemetry` connection, the gateway shall deliver each message the hub broadcasts.
- R4-c: WHEN a request carries `Upgrade: websocket`, the gateway shall neither read nor write the response cache.
- R4-d: WHEN a `/telemetry` connection outlives the router's request timeout, the gateway shall keep it open.
- R4-e: WHEN a GET request has no upgrade header, the gateway shall cache it and apply the request timeout exactly as before.
- R6-a: WHEN cached GET requests arrive from several goroutines, `go test -race` shall report no data race.
- R6-b: The `/telemetry` test shall mount the same router constructor that `main()` uses.
- R6-c: WHEN the CI workflow runs, it shall run `go test -race ./...` in `gateway/`.
- R4-b (cleanup): WHEN a `/telemetry` client disconnects, the gateway shall remove its subscriber without waiting for a broadcast.

## Implementation Notes

- The package-level `telemetryHub` stays: `CryptoRegistry.Rotate` (`pqc_middleware.go`) broadcasts rotation events to it. `main()` assigns it and passes the same hub to `newRouter`; only `/telemetry` uses the parameter.
- `skipOnUpgrade(mw)` wraps `middleware.Timeout(timeout)` and builds `mw(next)` once. `CacheMiddleware` skips upgrades beside the `/health` check. Cache reads take `cacheMu.RLock`, writes take `cacheMu.Lock`; stored headers are cloned, and a HIT copies each header slice.
- Red-before-green evidence: against the refactor-only code (constructor, no bypass, no lock), the WebSocket test got HTTP 501, R4-c got HTTP 200 (cached body), and R6-a reported `DATA RACE`. With only the timeout bypass reverted, R4-d failed (`0 subscribers after the timeout`). The three R4-e tests pass on both versions, as the invariant requires.
- Tests close clients with `CloseNow()`: the server side never reads, so a graceful close waits about 5 s for a close frame.
- Manual check passed: a temp binary on a free port answered `HTTP/1.1 101` on `/telemetry` and delivered one UDP `TelemetryMessage` from 127.0.0.1:9000.
- Residual risk (not fixed, `telemetry_hub.go` is out of scope): after the hijack, `r.Context()` is not cancelled when the client goes away, and `Subscribe` never reads. A dead subscriber goroutine now lives until the next broadcast write fails. The 60 s timeout no longer bounds it. A follow-up can add `c.CloseRead(ctx)` in `Subscribe`.
- Review pass 1 (bad_plan loopback): the pass-1 code was reverted; the notes above describe that reverted attempt. The amended plan now covers the `CloseRead` fix, the token-based predicate, `cacheKey`, the unfiltered CI job, and the CHANGELOG entry.
- Pass 3 (final code): the pass-2 patch was re-applied, plus the UDP payload copy in `StartUDPListener` and the corrected `isWebSocketUpgrade` comment. The pass-1 "Residual risk" note above is resolved: `Subscribe` now calls `CloseRead`. Red-before-green: without the copy, `TestRouterTelemetryUDPDatagrams` failed 5 of 5 runs (first frame overwritten by the second datagram). `-race` does not see that overwrite (`recvfrom` has no race annotation), so the test relies on the overwritten bytes, not on the detector.
- Known test limits (accepted): `TestTelemetryHub` keeps fixed UDP port 9123 and fails with `-count` above 1 (as on the baseline); `freeUDPPort` has a short close-then-bind window in which `StartUDPListener` would `log.Fatalf`.

## Plan Change Log

### 2026-12-06 — Review pass 1 loopback
- **Triggering findings:** (a) dead `/telemetry` subscribers leak once the timeout is bypassed, and the plan had marked `telemetry_hub.go` read-only; (b) the plan's R6-c AC added a path filter the story does not have; plus, folded into the amendment because the code is re-derived: the upgrade predicate did not mirror the library (`Connection` ignored, token lists missed), the R4-c test hard-coded the private key format, and no CHANGELOG entry.
- **Amended:** Code Map (`telemetry_hub.go` `CloseRead` line, library handshake check, `cacheKey`, CHANGELOG convention, CI note); Execution tasks (token predicate + helper, hub task, extra tests, unfiltered CI job, CHANGELOG task); AC R6-c restored to the story text and an R4-b cleanup clause added; Never (hub limited to the one line); Design Notes (predicate, R4-c seeding); Verification `-run` filter. The strict handshake check gates only the timeout skip; the cache skip keeps the literal R4-c trigger (`Upgrade` token `websocket`).
- **Known-bad state avoided:** a gateway whose open WebSocket route leaks goroutines and sockets per disconnected client; a header-only `Upgrade: websocket` that lets any proxied GET skip the 60 s timeout; a valid `websocket, h2c` handshake still getting 501; a gateway job that skips CI runs.
- **KEEP:** `newRouter(hub, target, apiKey, timeout)` with `main()` keeping the package-level `telemetryHub` (Rotate broadcasts to it) and the UDP listener; `skipOnUpgrade(middleware.Timeout(timeout))` building `mw(next)` once; `CacheMiddleware` upgrade early-return beside `/health`; `cacheMu` RLock on read / Lock on write, `rec.Header().Clone()` on store and per-slice copy on HIT; the router test harness (`newRouterTestServer`, `newFakeUpstream` counting hits and recording `X-Request-Deadline`, `forgetCacheKeys` cleanup, `waitForSubscribers` polling, `dialTelemetry` asserting 101 and no `X-Cache`, `CloseNow()` cleanup) and the seven matrix tests; red-before-green check against refactor-only code; CI job steps (`setup-go@v7`, `go-version-file`, `go vet` then `go test -race`, 10 min); manual temp-binary check, never touching `gateway/gateway-bin`.

### 2026-12-06 — Review pass 2 loopback
- **Triggering findings:** (a) `StartUDPListener` broadcasts a slice of one reused buffer, so live subscribers (reachable for the first time after this story) can get overwritten frames, and the plan's Never forbade any further hub edit; (b) the `isWebSocketUpgrade` doc comment claims it matches everything `websocket.Accept` accepts, but it checks only the two header tokens.
- **Amended:** Code Map (UDP buffer reuse, predicate comment scope); `telemetry_hub.go` task (payload copy); router test task (two-datagram UDP test); CHANGELOG task; Design Notes (predicate wording, any-method upgrade is intent-mandated).
- **Correction:** the pass-1 loopback had added a hub bullet to the Never list inside `<intent-contract>`, which loopbacks must not edit. That bullet is removed, so the intent contract again matches the planning text; the hub limit now lives only in the Code Map ("Change nothing else in the hub").
- **Known-bad state avoided:** corrupted or mixed telemetry frames under bursty UDP with a `-race`-reportable data race; a doc comment that overstates the timeout guard.
- **KEEP:** the whole pass-2 implementation, saved as a patch at `/tmp/claude-1000/s/181689076252/scratchpad/diff-11.2-pass2-keep.patch` (applies cleanly to the baseline with `git apply`). Re-apply it as the base, then add only the two amendments above. It holds: `newRouter`, `headerHasToken`, `isWebSocketUpgrade` (two-token check), `skipOnUpgrade`, `cacheKey`, `cacheMu` locking with cloned headers, the cache skip on the `Upgrade` token, `ctx = c.CloseRead(ctx)`, all ten router tests plus `TestIsWebSocketUpgrade`, the unfiltered `gateway` CI job, and the Story 11.2 CHANGELOG entry under `[Unreleased]` / `### Fixed`. If the patch is gone, re-derive the same shape from the pass-1 KEEP list above.

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 6 findings — high 0, medium 2, low 4, false 0, maybe-false 0
- findings:
  - `[medium]` `[bad_plan]` Upgrade bypass keys only on the `Upgrade` header, so any proxied GET with a bare `Upgrade: websocket` skips the 60 s timeout and cache — verified: `ReverseProxy` strips the hop-by-hop `Upgrade` without `Connection: Upgrade`, so the sidecar gets a deadline-free plain request. Genuine upgrades to any route skipping both is intent-mandated (ticket verify: "all upgrade requests bypass"). Amendment: predicate requires `Connection` token `upgrade` + `Upgrade` token `websocket`, with a router test for the bare-header case.
  - `[low]` `[bad_plan]` Predicate misses token lists (`Upgrade: websocket, h2c`) the library accepts, so those handshakes still get 501 — verified against `accept.go` `headerContainsTokenIgnoreCase`; same root cause as the previous row. Amendment: token-based `headerHasToken` helper and a predicate table test.
  - `[medium]` `[bad_plan]` Disconnected subscribers leak with no bound once the timeout is bypassed — verified: `Subscribe` never reads and the hijacked request context is not cancelled on disconnect; the plan marked `telemetry_hub.go` read-only, so the plan caused it. Amendment: `ctx = c.CloseRead(ctx)` task, cleanup AC, and a disconnect test.
  - `[low]` `[bad_plan]` R6-c narrowed by a CI path filter the story does not state — verified: story R6-c says "WHEN the CI workflow runs"; the plan AC added the filter. Amendment: gateway job runs on every workflow run, `changes` job untouched.
  - `[low]` `[bad_plan]` R4-c test hard-codes the private cache key `"/telemetry:"`, so a key-format change (such as the deferred auth-key fix) makes it pass vacuously — verified: a cache miss also yields 101. Amendment: extract `cacheKey(r)` and seed through it. (Priming via a real `GET /telemetry` is impossible: it answers 426.)
  - `[low]` `[bad_plan]` No CHANGELOG entry — verified: Stories 10.4, 10.5, 7.4 each add an `[Unreleased]` entry. Amendment: CHANGELOG task.

### 2026-12-06 — Review pass
- verdicts: 2 findings — high 0, medium 1, low 1, false 0, maybe-false 0
- findings:
  - `[low]` `[bad_plan]` `isWebSocketUpgrade` doc comment claims it matches what `websocket.Accept` accepts, but it checks only the `Connection`/`Upgrade` tokens, so a two-header POST to a proxied path skips the timeout — verified: comment overclaims. The bypass itself is intent-mandated (ticket verify: "all upgrade requests bypass … the 60 s timeout"; a request with both tokens is an HTTP/1.1 upgrade request on any method). Amendment: comment must state the two-token scope; Design Note reworded.
  - `[medium]` `[bad_plan]` `StartUDPListener` broadcasts `buf[:n]` of one reused buffer, so a queued message can be overwritten by the next datagram before `Subscribe` writes it — verified at `telemetry_hub.go:104-119`; pre-existing but exposed by this change (the route now has live subscribers) and it breaks R4-b; the plan's Never forbade the fix. Amendment: payload-copy task and a two-datagram UDP test.

### 2026-12-06 — Review pass
- verdicts: 2 findings — high 0, medium 0, low 2, false 0, maybe-false 0
- findings:
  - `[low]` `[patch]` `TestRouterTelemetryUDPDatagrams` comment claims a copy-less broadcast "is a data race under -race", but `ReadFromUDP` writes through `recvfrom`, which has no race annotation, so the guard is timing-based — verified; action: comment reworded to describe the overwritten-bytes check (no code change).
  - `[low]` `[reject]` `freeUDPPort` close-then-bind window can let another process take the port, and `StartUDPListener`'s `log.Fatalf` then kills the test binary — real but rare on a CI runner; the fix needs a new listener signature or error return (added surface), so not worth it.

## Design Notes

- **Bypass over hijack.** One predicate covers cache and timeout; adding `Hijack()` would still leave the timeout killing sessions. Skipping the timeout also avoids chi's deferred `WriteHeader(504)` on a hijacked connection.
- **Story table deviation (R4-e).** The story's check row says "`GET /health` twice → second answer from cache", but `/health` is exempt from the cache today, and the invariant plus R4-e ("as before") forbid changing that. R4-e is proved on a proxied GET (cached) and `/health` is asserted unchanged (uncached).
- **Timeout observable.** The proxy handler already forwards `X-Request-Deadline` when the context has a deadline; the fake upstream asserting it proves non-upgrade requests still carry the timeout.
- **Predicate mirrors the library's header checks.** A request counts as an upgrade only when it carries the two upgrade header tokens `websocket.Accept` checks (`Connection` token `upgrade` + `Upgrade` token `websocket`); method and `Sec-WebSocket-*` are left to `Accept` or the upstream. A request with both tokens is an HTTP/1.1 upgrade request on any method, and the ticket says all upgrade requests bypass the timeout. Only that full check lifts the timeout, so a bare `Upgrade: websocket` on a proxied GET (the proxy strips it as hop-by-hop) keeps the 60 s timeout. The cache skip keys on the `Upgrade` token alone, as R4-c states it; skipping the cache is the safe direction. A genuine upgrade to any route skips both, as the ticket's verify text requires ("all upgrade requests bypass").
- **R4-c check.** A plain `GET /telemetry` answers 426, never 200, so the cache cannot be primed over HTTP for that path; the test seeds the entry at `cacheKey(req)` instead, so a later key-format change keeps the test meaningful.
- **Deferred, not fixed here:** `CacheMiddleware` runs before the auth group and its key ignores `X-API-KEY`, so a cached proxied GET can be served to an unauthenticated client within 10 s. Changing that changes non-upgrade cache behavior, which this story forbids.

## Verification

**Commands:**
- `cd gateway && go vet ./... && go test -race -count=1 ./...` -- expected: `ok`, no `DATA RACE`.
- `cd gateway && go test -race -count=1 -run 'Router|Telemetry|Upgrade' -v ./...` -- expected: every new test passes, none skipped.
- `python3 -c "import yaml,sys; yaml.safe_load(open('.github/workflows/ci.yml'))"` -- expected: no error.

**Manual checks (if no CLI):**
- Build into a temp dir (`go build -o "$TMP/gw" .`), run it with `PORT` set to a free port (UDP 9000 must be free), dial `ws://localhost:$PORT/telemetry`, send one JSON `TelemetryMessage` to UDP 127.0.0.1:9000: client gets HTTP 101 and one message.

## Auto Run Result

Status: built

**Summary:** `GET /telemetry` on the production gateway router now answers HTTP 101 and streams hub broadcasts, where it answered 501. Router construction moved into `newRouter`, which `main()` and the tests share. Real WebSocket handshakes (`Connection` token `upgrade` + `Upgrade` token `websocket`) skip the request timeout; any request with the `Upgrade` token `websocket` skips the response cache. The cache map has an `RWMutex` and stores cloned headers. `Subscribe` calls `CloseRead`, so disconnected clients leave at once, and the UDP listener broadcasts a copy of each datagram. A new CI job runs `go vet` and `go test -race` in `gateway/` on every workflow run.

**Files changed:**
- `gateway/main.go` -- `newRouter`, `headerHasToken`, `isWebSocketUpgrade`, `skipOnUpgrade`, `cacheKey`, cache lock and header clone, upgrade cache skip.
- `gateway/telemetry_hub.go` -- `ctx = c.CloseRead(ctx)` in `Subscribe`; UDP payload copy before `Broadcast`.
- `gateway/router_test.go` -- new real-router tests (11 router tests + `TestIsWebSocketUpgrade`) covering every I/O matrix row, the bare-header case, disconnect cleanup, and byte-exact UDP delivery.
- `.github/workflows/ci.yml` -- new unfiltered `gateway` job (`setup-go@v7`, `go-version-file: gateway/go.mod`, vet + race tests).
- `CHANGELOG.md` -- Story 11.2 entry under `[Unreleased]` / `### Fixed`.

**Review findings:** 3 quick-review passes, 10 findings. Pass 1: 6 findings (2 medium, 4 low) routed `bad_plan` -- token-based upgrade predicate, dead-subscriber leak (`CloseRead`), unfiltered CI job (R6-c), `cacheKey` for the R4-c test, CHANGELOG entry. Pass 2: 2 findings (1 medium, 1 low) routed `bad_plan` -- UDP buffer reuse (payload copy), predicate comment scope. Pass 3: 1 low patched (UDP test comment), 1 low rejected (`freeUDPPort` bind window: rare, and the fix needs new listener surface). Nothing deferred to frontmatter; the cache-before-auth issue stays recorded in Design Notes as out of scope.

**Follow-up review recommendation:** false -- the final pass patched one `low` (0 high, 0 medium).

**Verification:**
- `cd gateway && go vet ./... && go test -race -count=1 ./...` -- `ok`, no `DATA RACE`.
- `go test -race -count=1 -run 'Router|Telemetry|Upgrade' -v ./...` -- 13 PASS, none skipped.
- `ci.yml` parses as YAML; `scripts/check_no_pii.py` passes with the main checkout's local blocklist.
- Matrix audit: R4-a/b, R4-c, R4-d, R4-e (cache, timeout, health), R6-a each have a passing test.
- Manual check by the implementer: a temporary binary built in the scratchpad answered `HTTP/1.1 101` on `/telemetry` and delivered one UDP `TelemetryMessage`; the tracked `gateway/gateway-bin` was not touched.

**Residual risks:**
- `CacheMiddleware` runs before auth and its key ignores `X-API-KEY`, so a cached proxied GET can reach an unauthenticated client for up to 10 s (pre-existing; out of scope by the story invariant).
- Genuine upgrade requests to proxied routes skip the 60 s timeout, as the ticket requires ("all upgrade requests bypass").
- Story check-table deviation: R4-e is proved on a proxied GET, and `/health` stays uncached (the story invariant forbids caching it).
- Test limits: fixed port 9123 in `TestTelemetryHub` (fails with `-count` > 1, as on baseline); the `freeUDPPort` bind window.
