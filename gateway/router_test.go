package main

import (
	"context"
	"encoding/json"
	"io"
	"net"
	"net/http"
	"net/http/httptest"
	"net/url"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"nhooyr.io/websocket"
)

const routerTestAPIKey = "router-test-key"

// fakeUpstream stands in for the Python sidecar behind the proxy route.
type fakeUpstream struct {
	srv  *httptest.Server
	url  *url.URL
	hits atomic.Int64

	mu        sync.Mutex
	deadlines []string
}

func newFakeUpstream(t *testing.T) *fakeUpstream {
	t.Helper()
	u := &fakeUpstream{}
	u.srv = httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		u.hits.Add(1)
		u.mu.Lock()
		u.deadlines = append(u.deadlines, r.Header.Get("X-Request-Deadline"))
		u.mu.Unlock()
		w.Header().Set("Content-Type", "text/plain")
		w.WriteHeader(http.StatusOK)
		io.WriteString(w, "upstream:"+r.URL.Path)
	}))
	t.Cleanup(u.srv.Close)
	parsed, err := url.Parse(u.srv.URL)
	if err != nil {
		t.Fatalf("parse upstream URL: %v", err)
	}
	u.url = parsed
	return u
}

func (u *fakeUpstream) recordedDeadlines() []string {
	u.mu.Lock()
	defer u.mu.Unlock()
	return append([]string(nil), u.deadlines...)
}

// newRouterTestServer serves the production router constructor with its own hub.
func newRouterTestServer(t *testing.T, upstream *url.URL, timeout time.Duration) (*httptest.Server, *TelemetryHub) {
	t.Helper()
	hub := NewTelemetryHub()
	srv := httptest.NewServer(newRouter(hub, upstream, routerTestAPIKey, timeout))
	t.Cleanup(srv.Close)
	return srv, hub
}

// forgetCacheKeys removes the package-global cache entries of the given paths
// when the test ends, so tests do not see each other's entries.
func forgetCacheKeys(t *testing.T, paths ...string) {
	t.Helper()
	t.Cleanup(func() {
		cacheMu.Lock()
		defer cacheMu.Unlock()
		for k := range cache {
			for _, p := range paths {
				if strings.HasPrefix(k, p) {
					delete(cache, k)
				}
			}
		}
	})
}

func subscriberCount(hub *TelemetryHub) int {
	hub.mu.Lock()
	defer hub.mu.Unlock()
	return len(hub.subscribers)
}

func waitForSubscribers(t *testing.T, hub *TelemetryHub, want int) {
	t.Helper()
	deadline := time.Now().Add(5 * time.Second)
	for time.Now().Before(deadline) {
		if subscriberCount(hub) == want {
			return
		}
		time.Sleep(10 * time.Millisecond)
	}
	t.Fatalf("hub has %d subscribers, want %d", subscriberCount(hub), want)
}

// dialTelemetry opens /telemetry and asserts a real 101 that the cache did not serve.
func dialTelemetry(t *testing.T, ctx context.Context, srv *httptest.Server) *websocket.Conn {
	t.Helper()
	wsURL := "ws" + strings.TrimPrefix(srv.URL, "http") + "/telemetry"
	c, resp, err := websocket.Dial(ctx, wsURL, nil)
	if err != nil {
		status := 0
		if resp != nil {
			status = resp.StatusCode
		}
		t.Fatalf("dial /telemetry: status %d: %v", status, err)
	}
	t.Cleanup(func() { c.CloseNow() })
	if resp.StatusCode != http.StatusSwitchingProtocols {
		t.Fatalf("dial /telemetry: status %d, want 101", resp.StatusCode)
	}
	if got := resp.Header.Get("X-Cache"); got != "" {
		t.Fatalf("dial /telemetry: X-Cache %q, want none", got)
	}
	return c
}

func readMessage(t *testing.T, ctx context.Context, c *websocket.Conn, want string) {
	t.Helper()
	_, got, err := c.Read(ctx)
	if err != nil {
		t.Fatalf("read broadcast: %v", err)
	}
	if string(got) != want {
		t.Fatalf("read broadcast %q, want %q", got, want)
	}
}

func proxiedGet(t *testing.T, srv *httptest.Server, path string, extra http.Header) *http.Response {
	t.Helper()
	req, err := http.NewRequest(http.MethodGet, srv.URL+path, nil)
	if err != nil {
		t.Fatalf("build request: %v", err)
	}
	req.Header.Set("X-API-KEY", routerTestAPIKey)
	for k, v := range extra {
		req.Header[k] = v
	}
	resp, err := http.DefaultClient.Do(req)
	if err != nil {
		t.Fatalf("GET %s: %v", path, err)
	}
	io.Copy(io.Discard, resp.Body)
	resp.Body.Close()
	return resp
}

// R4-a, R4-b, R6-b: the WebSocket route answers 101 through the real router.
func TestRouterTelemetryWebSocket(t *testing.T) {
	up := newFakeUpstream(t)
	srv, hub := newRouterTestServer(t, up.url, 60*time.Second)
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()

	c := dialTelemetry(t, ctx, srv)
	waitForSubscribers(t, hub, 1)

	hub.Broadcast([]byte(`{"message":"one"}`))
	readMessage(t, ctx, c, `{"message":"one"}`)
	hub.Broadcast([]byte(`{"message":"two"}`))
	readMessage(t, ctx, c, `{"message":"two"}`)
}

// freeUDPPort returns a loopback UDP port that was free a moment ago.
func freeUDPPort(t *testing.T) int {
	t.Helper()
	conn, err := net.ListenUDP("udp", &net.UDPAddr{IP: net.ParseIP("127.0.0.1"), Port: 0})
	if err != nil {
		t.Fatalf("find a free UDP port: %v", err)
	}
	port := conn.LocalAddr().(*net.UDPAddr).Port
	conn.Close()
	return port
}

// R4-b, R6-b: each UDP datagram reaches a /telemetry client byte-exact and in
// order. The listener reuses its read buffer, so a broadcast without a copy
// can deliver bytes that the next datagram overwrote. The test detects those
// overwritten bytes. The check depends on timing, but it failed 5 of 5 runs
// without the copy.
func TestRouterTelemetryUDPDatagrams(t *testing.T) {
	up := newFakeUpstream(t)
	srv, hub := newRouterTestServer(t, up.url, 60*time.Second)
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()

	port := freeUDPPort(t)
	go hub.StartUDPListener(port)

	c := dialTelemetry(t, ctx, srv)
	waitForSubscribers(t, hub, 1)

	// One reader goroutine owns c.Read; a cancelled read would close c.
	type frame struct {
		data []byte
		err  error
	}
	frames := make(chan frame, 64)
	go func() {
		for {
			_, data, err := c.Read(ctx)
			frames <- frame{data, err}
			if err != nil {
				return
			}
		}
	}()

	marshal := func(m TelemetryMessage) []byte {
		data, err := json.Marshal(m)
		if err != nil {
			t.Fatalf("marshal telemetry message: %v", err)
		}
		return data
	}
	warmup := marshal(TelemetryMessage{Source: "test", Level: "DEBUG", Message: "warmup"})
	payloads := [][]byte{
		marshal(TelemetryMessage{Source: "test", Level: "INFO", Message: "first datagram", Timestamp: time.Unix(1, 0).UTC()}),
		marshal(TelemetryMessage{Source: "test", Level: "WARN", Message: "second datagram, longer text", Timestamp: time.Unix(2, 0).UTC()}),
	}

	// An unconnected socket: an ICMP error from a warmup sent before the bind
	// cannot surface on a later write.
	conn, err := net.ListenUDP("udp", &net.UDPAddr{IP: net.ParseIP("127.0.0.1"), Port: 0})
	if err != nil {
		t.Fatalf("open UDP sender: %v", err)
	}
	defer conn.Close()
	dst := &net.UDPAddr{IP: net.ParseIP("127.0.0.1"), Port: port}

	// The listener starts in its own goroutine. Send warmup datagrams until one
	// arrives, so the test never binds the port itself.
	tick := time.NewTicker(20 * time.Millisecond)
	defer tick.Stop()
warm:
	for {
		conn.WriteToUDP(warmup, dst) // A write before the bind can fail; the next tick retries.
		select {
		case f := <-frames:
			if f.err != nil {
				t.Fatalf("read warmup: %v", f.err)
			}
			if string(f.data) != string(warmup) {
				t.Fatalf("read %q, want the warmup datagram", f.data)
			}
			break warm
		case <-tick.C:
		case <-ctx.Done():
			t.Fatal("no warmup datagram reached the client")
		}
	}

	for _, p := range payloads {
		if _, err := conn.WriteToUDP(p, dst); err != nil {
			t.Fatalf("send UDP datagram: %v", err)
		}
	}

	// Warmups still in flight can arrive first; after them, the payloads must
	// arrive exactly and in order.
	got := 0
	for got < len(payloads) {
		select {
		case f := <-frames:
			if f.err != nil {
				t.Fatalf("read datagram %d: %v", got+1, f.err)
			}
			if got == 0 && string(f.data) == string(warmup) {
				continue
			}
			if string(f.data) != string(payloads[got]) {
				t.Fatalf("datagram %d: read %q, want %q", got+1, f.data, payloads[got])
			}
			got++
		case <-ctx.Done():
			t.Fatalf("read %d of %d datagrams before the deadline", got, len(payloads))
		}
	}
}

// R4-c: an upgrade request neither reads nor writes the response cache.
func TestRouterUpgradeSkipsCache(t *testing.T) {
	up := newFakeUpstream(t)
	srv, hub := newRouterTestServer(t, up.url, 60*time.Second)
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()

	// The server sees the upgrade request with this URL and these headers.
	probe := httptest.NewRequest(http.MethodGet, "/telemetry", nil)
	key := cacheKey(probe)
	cacheMu.Lock()
	cache[key] = cacheEntry{
		body:      []byte("cached body"),
		expiresAt: time.Now().Add(time.Minute),
		header:    http.Header{"Content-Type": {"text/plain"}},
	}
	before := len(cache)
	cacheMu.Unlock()
	t.Cleanup(func() {
		cacheMu.Lock()
		delete(cache, key)
		cacheMu.Unlock()
	})

	c := dialTelemetry(t, ctx, srv)
	waitForSubscribers(t, hub, 1)
	hub.Broadcast([]byte("live"))
	readMessage(t, ctx, c, "live")

	cacheMu.RLock()
	after := len(cache)
	entry, found := cache[key]
	cacheMu.RUnlock()
	if after != before {
		t.Fatalf("cache has %d entries after the upgrade, want %d", after, before)
	}
	if !found || string(entry.body) != "cached body" {
		t.Fatalf("seeded cache entry changed: found=%v body=%q", found, entry.body)
	}
}

// R4-d: a WebSocket session outlives the router's request timeout.
func TestRouterUpgradeSkipsTimeout(t *testing.T) {
	up := newFakeUpstream(t)
	srv, hub := newRouterTestServer(t, up.url, 1*time.Second)
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()

	c := dialTelemetry(t, ctx, srv)
	waitForSubscribers(t, hub, 1)

	time.Sleep(2 * time.Second)
	if n := subscriberCount(hub); n != 1 {
		t.Fatalf("%d subscribers after the timeout, want 1", n)
	}
	hub.Broadcast([]byte("after-timeout"))
	readMessage(t, ctx, c, "after-timeout")
}

// R4-b (cleanup): a disconnected client loses its subscriber without a broadcast.
func TestRouterTelemetryDisconnectRemovesSubscriber(t *testing.T) {
	up := newFakeUpstream(t)
	srv, hub := newRouterTestServer(t, up.url, 60*time.Second)
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()

	c := dialTelemetry(t, ctx, srv)
	waitForSubscribers(t, hub, 1)

	c.CloseNow()
	waitForSubscribers(t, hub, 0)
}

// R4-e (cache): a non-upgrade proxied GET is still cached.
func TestRouterNonUpgradeGetCached(t *testing.T) {
	const path = "/router-test/cached"
	forgetCacheKeys(t, path)
	up := newFakeUpstream(t)
	srv, _ := newRouterTestServer(t, up.url, 60*time.Second)

	first := proxiedGet(t, srv, path, nil)
	if first.StatusCode != http.StatusOK || first.Header.Get("X-Cache") != "" {
		t.Fatalf("first GET: status %d, X-Cache %q", first.StatusCode, first.Header.Get("X-Cache"))
	}
	second := proxiedGet(t, srv, path, nil)
	if second.StatusCode != http.StatusOK || second.Header.Get("X-Cache") != "HIT" {
		t.Fatalf("second GET: status %d, X-Cache %q, want 200 HIT", second.StatusCode, second.Header.Get("X-Cache"))
	}
	if n := up.hits.Load(); n != 1 {
		t.Fatalf("upstream hit %d times, want 1", n)
	}
}

// R4-e (timeout): a non-upgrade proxied GET still carries the request deadline.
func TestRouterNonUpgradeGetTimed(t *testing.T) {
	const path = "/router-test/timed"
	forgetCacheKeys(t, path)
	up := newFakeUpstream(t)
	srv, _ := newRouterTestServer(t, up.url, 60*time.Second)

	resp := proxiedGet(t, srv, path, nil)
	if resp.StatusCode != http.StatusOK {
		t.Fatalf("GET: status %d, want 200", resp.StatusCode)
	}
	got := up.recordedDeadlines()
	if len(got) != 1 || got[0] == "" {
		t.Fatalf("upstream X-Request-Deadline values %q, want one non-empty value", got)
	}
}

// R4-e (health): /health stays outside the cache.
func TestRouterHealthUncached(t *testing.T) {
	up := newFakeUpstream(t)
	srv, _ := newRouterTestServer(t, up.url, 60*time.Second)

	for i := 0; i < 2; i++ {
		resp, err := http.Get(srv.URL + "/health")
		if err != nil {
			t.Fatalf("GET /health: %v", err)
		}
		io.Copy(io.Discard, resp.Body)
		resp.Body.Close()
		if resp.StatusCode != http.StatusOK {
			t.Fatalf("GET /health #%d: status %d, want 200", i+1, resp.StatusCode)
		}
		if got := resp.Header.Get("X-Cache"); got != "" {
			t.Fatalf("GET /health #%d: X-Cache %q, want none", i+1, got)
		}
	}
}

// A bare "Upgrade: websocket" header without "Connection: Upgrade" is not a
// handshake: the proxied GET keeps the timeout and still skips the cache.
func TestRouterBareUpgradeHeaderKeepsTimeout(t *testing.T) {
	const path = "/router-test/bare-upgrade"
	forgetCacheKeys(t, path)
	up := newFakeUpstream(t)
	srv, _ := newRouterTestServer(t, up.url, 60*time.Second)

	extra := http.Header{"Upgrade": {"websocket"}}
	for i := 0; i < 2; i++ {
		resp := proxiedGet(t, srv, path, extra)
		if resp.StatusCode != http.StatusOK {
			t.Fatalf("GET #%d: status %d, want 200", i+1, resp.StatusCode)
		}
		if got := resp.Header.Get("X-Cache"); got != "" {
			t.Fatalf("GET #%d: X-Cache %q, want none", i+1, got)
		}
	}
	if n := up.hits.Load(); n != 2 {
		t.Fatalf("upstream hit %d times, want 2", n)
	}
	for i, d := range up.recordedDeadlines() {
		if d == "" {
			t.Fatalf("upstream request #%d had no X-Request-Deadline", i+1)
		}
	}
}

// R6-a: concurrent cached GETs do not race on the cache map.
func TestRouterCacheConcurrentGets(t *testing.T) {
	const path = "/router-test/race"
	forgetCacheKeys(t, path)
	up := newFakeUpstream(t)
	srv, _ := newRouterTestServer(t, up.url, 60*time.Second)

	const n = 50
	var wg sync.WaitGroup
	statuses := make([]int, n)
	errs := make([]error, n)
	for i := 0; i < n; i++ {
		wg.Add(1)
		go func(i int) {
			defer wg.Done()
			req, _ := http.NewRequest(http.MethodGet, srv.URL+path, nil)
			req.Header.Set("X-API-KEY", routerTestAPIKey)
			resp, err := http.DefaultClient.Do(req)
			if err != nil {
				errs[i] = err
				return
			}
			io.Copy(io.Discard, resp.Body)
			resp.Body.Close()
			statuses[i] = resp.StatusCode
		}(i)
	}
	wg.Wait()
	for i := 0; i < n; i++ {
		if errs[i] != nil {
			t.Fatalf("GET #%d: %v", i+1, errs[i])
		}
		if statuses[i] != http.StatusOK {
			t.Fatalf("GET #%d: status %d, want 200", i+1, statuses[i])
		}
	}
}

func TestIsWebSocketUpgrade(t *testing.T) {
	cases := []struct {
		name string
		h    http.Header
		want bool
	}{
		{"exact", http.Header{"Connection": {"Upgrade"}, "Upgrade": {"websocket"}}, true},
		{"mixed case and token list", http.Header{"Connection": {"keep-alive, Upgrade"}, "Upgrade": {"WebSocket"}}, true},
		{"upgrade token list", http.Header{"Connection": {"Upgrade"}, "Upgrade": {"websocket, h2c"}}, true},
		{"second header line", http.Header{"Connection": {"keep-alive", "upgrade"}, "Upgrade": {"h2c", "websocket"}}, true},
		{"no connection header", http.Header{"Upgrade": {"websocket"}}, false},
		{"other protocol", http.Header{"Connection": {"Upgrade"}, "Upgrade": {"h2c"}}, false},
		{"no headers", http.Header{}, false},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			r := httptest.NewRequest(http.MethodGet, "/telemetry", nil)
			r.Header = tc.h
			if got := isWebSocketUpgrade(r); got != tc.want {
				t.Fatalf("isWebSocketUpgrade(%v) = %v, want %v", tc.h, got, tc.want)
			}
		})
	}
}
