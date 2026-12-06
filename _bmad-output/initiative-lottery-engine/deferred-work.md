### DW-1: Ray round collection and sidecar sampling have no per-agent timeout, so one hung actor or sidecar call can stall a round.
origin: spec-deferred 4266af213158
location: engine/swarm/cluster.py:_ray_collect
source_spec: `spec-3-1-distributed-marl-swarm-orchestrator.md`
severity: medium
reason: _ray_collect uses serial ray.get without timeout; agent.sample awaits distill_entropy unbounded. Real only with a hung QPU/actor; unverifiable here (Ray not installed). (declared severity: medium (unverified))
status: open

### DW-2: health() worker_memory_mb is the driver process RSS; on the Ray backend it understates worker memory.
origin: spec-deferred 0bce85c63c88
location: engine/swarm/cluster.py:health
source_spec: `spec-3-1-distributed-marl-swarm-orchestrator.md`
severity: medium
reason: psutil.Process() covers only the current process. Accurate for the local backend; Ray workers are separate processes.
status: open

### DW-3: No producer calls setConsensusTickets, so consensusTickets is empty in the running app.
origin: spec-deferred 011bdb1689e3
location: app/stores/useResonanceStore.ts setConsensusTickets
source_spec: `spec-3-3-the-swarm-equalizer-weighting-ui.md`
severity: medium
reason: The gateway suggest response carries number arrays without per-component scores; the swarm-to-ticket pipeline does not exist yet (same gap as 3.2 RewardSignals). Rescoring is implemented and tested on synthetic tickets only.
status: open

### DW-4: SwarmEqualizer slider may read locationY relative to the wrong target during off-track drags (unverified).
origin: spec-deferred 746dbfac38f5
location: app/components/SwarmEqualizer.tsx PanResponder handlers
source_spec: `spec-3-3-the-swarm-equalizer-weighting-ui.md`
severity: medium
reason: Needs a drag on react-native-web and on a device to see whether value jumps; gestureState.dy from the grant position would be the alternative. (declared severity: medium (unverified))
status: open

### DW-5: zustand is imported by the store but not declared in app/package.json, and its node_modules copy has no package.json, so the store test falls back to a mock create.
origin: spec-deferred c34456ee18c8
location: app/package.json
source_spec: `spec-3-3-the-swarm-equalizer-weighting-ui.md`
severity: low
reason: Pre-existing: the store imported zustand before this story. Declaring/installing it is a dependency change outside this spec.
status: open

### DW-6: No producer calls SwarmCluster.record_lifts, so no agent accumulates a 50-draw window in the running engine.
origin: spec-deferred 3dd9189826ca
location: engine/swarm/cluster.py record_lifts
source_spec: `spec-3-4-automated-agent-hibernation.md`
severity: medium
reason: Nothing in engine/ builds per-agent RewardSignals from out-of-sample draws; same gap as the 3.2 reward producer and DW-3. Hibernation is implemented and tested with synthetic signals only.
status: open

### DW-7: The default hibernation ledger is a plain JSONL file (data/forensic_ledger.jsonl); Story 4.1's Forensic Ledger does not exist yet.
origin: spec-deferred c5c7df675b04
location: engine/swarm/hibernation.py JsonlLedger
source_spec: `spec-3-4-automated-agent-hibernation.md`
severity: low
reason: Story 4.1 should adopt or wrap JsonlLedger and its agent_hibernated event shape so hibernation events land in the real immutable ledger.
status: open

### DW-8: The default teacher path (teacher=None -> QuantumSidecar) and the real Amazon Braket QPU are never exercised.
origin: spec-deferred 6bba4110f2a3
location: engine/swarm/distillation.py _get_teacher
source_spec: `spec-3-5-algorithm-distillation-pipeline.md`
severity: medium
reason: Every test injects a fake teacher. Here pennylane is not installed, so QuantumSidecar.distill_entropy raises and the pipeline would report DistillationError. A contract test with a stub mirroring the real return shape, and a run against a real Braket teacher, would settle it. (declared severity: medium (unverified))
status: open

### DW-9: The cached .npz carries no teacher provenance (source, fidelity, threshold, seed), and a fallback-sourced teacher is cached like a quantum one.
origin: spec-deferred cbb3c12cddf3
location: engine/swarm/distillation.py NumpyLSTMPolicy.save
source_spec: `spec-3-5-algorithm-distillation-pipeline.md`
severity: low
reason: save() writes only shape and weights under a fixed default file name; a VAE-fallback (uniform) teacher can pass the gate and overwrite a quantum-distilled policy. Matters once a consumer loads the cache.
status: open

### DW-10: Tail truncation or a fully re-sealed chain is not detectable by verify() alone, and nothing is wired to call capture() yet.
origin: spec-deferred ef0bf9da4a1e
location: engine/modules/ledger.py ForensicLedger.verify
source_spec: `spec-4-1-immutable-forensic-audit-ledger.md`
severity: medium
reason: The hash chain is unkeyed SHA-256 on a local DuckDB file; deleting the last rows leaves a valid chain. Documented in the module docstring and pinned by a test. Needs an external anchor of latest().entry_hash (or an HMAC key), and a Capture call site in ticket generation. (declared severity: medium (design limit))
status: open

### DW-11: The Python sizer in engine/swarm/kelly.py is not consumed by any engine or API path; the dashboard uses the TS mirror.
origin: spec-deferred b5a852da6724
location: engine/swarm/kelly.py:1
source_spec: `spec-4-3-swarm-based-kelly-optimizer.md`
severity: medium
reason: Exposing it to the app needs an API/gateway response change, excluded by the intent's Never section. TS and Python parity is pinned only by duplicated literals in two suites.
status: open

### DW-12: Confidence Leverage panel branches (UNAVAILABLE, active, BELOW BASELINE) have no render test.
origin: spec-deferred 5e7b07afafe9
location: app/App.tsx:358
source_spec: `spec-4-3-swarm-based-kelly-optimizer.md`
severity: low
reason: No component test harness exists in the repo; the sizing logic is unit tested.
status: open

### DW-13: The exported deep-link has no runtime consumer: nothing in the app handles an incoming lottery:// URL, calls parseEvidenceLink, or starts Forensic Replay.
origin: spec-deferred e740bf1fb769
location: app/utils/evidence-link.ts:1
source_spec: `spec-4-4-intelligence-narrative-obsidian-export.md`
severity: medium
reason: The app has no engine-to-app replay transport (Story 4.2 added only the store's loadReplay/startReplay, which nothing feeds), so a link cannot resolve to a payload without a new API/gateway path. Obsidian opening a custom scheme also depends on the OS routing it to the installed app. Intent says the link must be "functional"; this delivers the format, parser, matcher and scheme registration only.
status: open

### DW-14: No user-facing "Export to Obsidian" trigger exists: export_to_obsidian is a Python function with no CLI command, API endpoint or UI control.
origin: spec-deferred cc16f1605ee4
location: engine/modules/obsidian_export.py:25
source_spec: `spec-4-4-intelligence-narrative-obsidian-export.md`
severity: medium
reason: The spec's Never section excluded CLI/API/gateway edits, and no vault output path is configured, so out_dir is caller-supplied. Callers must also supply the v11 narrative text (NarrativeGenerator.generate_story_v11).
status: open

### DW-15: Exporter override tables (MAX_PICK, ERAS, BONUS_IDS, Lotomania drawCount 20 / pick 50) are not cross-checked against the engine's own DrawRules/GameDefinition behavior.
origin: spec-deferred 1616243634ae
location: web/scripts/export-draw-rules.py
source_spec: `spec-6-1-monorepo-web-starter-drawrulesv1-and-tokens.md`
severity: low
reason: The tables moved unchanged from scripts/export_web_data.py. Tests pin the output to the committed JSON and check a few archetype fields only. A divergence from engine/ rules would go unnoticed.
status: open

### DW-16: Per-row import errors are English strings shown inside localized Settings UI.
origin: spec-deferred 63c8f3b52383
location: web/src/storage/importers.ts
source_spec: `spec-6-3-live-feed-probe-draw-archive-and-csv-json-import.md`
severity: low
reason: importers.ts builds row errors as English text ("line 4: invalid date") since before Story 6.3; ImportOutcome.errors passes them through. Localizing needs error codes with parameters.
status: open

### DW-17: settings.importOk, importHelp and importOverride exist only in en-US; the other 4 locales fall back to English.
origin: spec-deferred 910cf5d9faf9
location: web/src/i18n/locales/pt-BR.json
source_spec: `spec-6-3-live-feed-probe-draw-archive-and-csv-json-import.md`
severity: low
reason: Baseline pt-BR settings section held only importFile and importTitle; the gap predates Story 6.3.
status: open

### DW-18: Imported files with duplicate contest ids keep both records; checkDuplicates only warns.
origin: spec-deferred 5f23a919eefa
location: web/src/storage/importers.ts
source_spec: `spec-6-3-live-feed-probe-draw-archive-and-csv-json-import.md`
severity: low
reason: checkDuplicates in importers.ts pushes an error but leaves the record in parsed.records; behavior predates Story 6.3.
status: open

### DW-19: loadGame swallows acceptSnapshot errors (pack or backend failure) as if the feed were offline.
origin: spec-deferred 2b11a0d10526
location: web/src/storage/index.ts (loadGame)
source_spec: `spec-6-3-live-feed-probe-draw-archive-and-csv-json-import.md`
severity: low
reason: The try block wraps fetchDraws and acceptSnapshot together; the same structure existed inline in GameContext before Story 6.3.
status: open

### DW-20: ANALYZE stays synchronous in the host (no cooperative generator), so a CANCEL cannot interrupt it.
origin: spec-deferred 5d7f90e4f400
location: web/src/worker/host.ts ANALYZE case
source_spec: `spec-7-1-typed-worker-rpc-fallback-and-universal-bitmasks.md`
severity: low
reason: Measured on 2026-12-05 (node, cold first call and best of 5, analyze + trimAnalysis, default params): bundled test fixtures br-mega-sena 500 draws 15 ms, br-lotofacil 500 draws 6 ms, us-powerball 1200 draws 9 ms, br-lotomania 400 draws 10 ms. Full bundled feeds br-mega-sena 3003 draws 59 ms, br-lotofacil 3674 draws 37 ms, us-powerball 2052 draws 7 ms. All are under the 200 ms threshold, so the sync path is kept. Revisit if a feed grows about 3x or co-occurrence depth defaults change in Story 7.2.
status: open

### DW-21: Calls made after RpcClient.dispose() are queued and never settle.
origin: spec-deferred 955ef2ae4fd2
location: web/src/worker/client.ts enqueue()/dispose()
source_spec: `spec-7-1-typed-worker-rpc-fallback-and-universal-bitmasks.md`
severity: low
reason: dispose() terminates the Worker and clears pending, but enqueue() still adds later jobs and flushes them to a terminated Worker or disposed executor. The old rpcClient.ts behaved the same, so this predates Story 7.1. GameContext disposes only on unmount.
status: open

### DW-22: Nothing automated checks that the entry chunk holds no engine code or that src/ui has no static edge to engine/.
origin: spec-deferred 5fe671b18648
location: web/scripts/verify-dist.mjs
source_spec: `spec-7-1-typed-worker-rpc-fallback-and-universal-bitmasks.md`
severity: low
reason: The only guard is a manual grep in the spec Verification section. Changing the lazy import('./executor') to a static import would pass vitest and the build. A build-output or import-graph check fits verify-dist (Epic 6 pipeline), not this story.
status: open

### DW-23: Fix inflated chi-square degrees of freedom in eraScope 'all' when an older wider era has zero draws
origin: spec-deferred 4bc5b72660ce
location: web/src/engine/analyze.ts:190
source_spec: `spec-7-2-exact-statistical-diagnostics-and-python-parity-ci.md`
severity: medium
reason: In web/src/engine/analyze.ts:190 (pre-existing before Story 7.2) and mirrored in scripts/export_web_data.py:632, df is hardcoded to size - 1 instead of (count of cells with expArr[k] > 0) - 1. On us-powerball.json, era-2002 (bonusMax 42) has 0 draws so cells 40..42 have zero expected count, inflating df from 38 to 41 and shifting all-scope bonus pValue from 0.6591 to 0.7758. Story 7.2's intent contract forbids changing existing analyze outputs.
status: open

### DW-24: Verify heatmap/matrix text contrast and legibility in Light and Dark in a real browser
origin: spec-deferred 09fe091324dd
location: web/src/ui/components.tsx
source_spec: `spec-7-3-observatory-dashboard-svg-charts-and-data-tables.md`
severity: medium
reason: Only SSR string tests exist (no jsdom or browser harness). Contrast of --ink-primary on --heatmap-low/mid/high and the new .chartScroll regions were never viewed. (declared severity: medium (unverified))
status: open

### DW-25: Add a client-render test for the Delay Z heat toggle and the dash.delayNote hint
origin: spec-deferred 92efaf90a785
location: web/src/ui/views/Dashboard.tsx
source_spec: `spec-7-3-observatory-dashboard-svg-charts-and-data-tables.md`
severity: low
reason: SSR cannot click the mode toggle; swapping delayZ for freq in HeatCard would pass the suite.
status: open


## Deferred from: code review of 2-4-muon-strike-simulation-cosmic-ray.md (2026-12-05)

- (`high`) `QuantumSidecar.distill_entropy` (`engine/modules/cosmic.py:15-87`, `tests/test_cosmic_quantum.py:1-25`): calls `_lazy_load()` before `force_fallback` and outside `try/except`, failing 2/3 tests in `tests/test_cosmic_quantum.py` with `ModuleNotFoundError` when `pennylane` is absent; hardcodes `wires=4`; `test_quantum_distillation_success` accepts `vae_fallback` and is not run in CI (pre-existing Story 1.3).
- (`high`) `SpatialRetina` keyboard listener (`app/components/SpatialRetina.tsx:328-344`): unconditionally calls `window.addEventListener('keydown', ...)` (throws on native React Native) and rotates the 3D manifold when typing `h`/`j`/`k`/`l` inside `TextInput` fields on web (pre-existing Story 2.1).
- (`high`) `App.tsx` PII transmission (`app/App.tsx:97-114`): sends raw `full_name` and `birth_date` in the POST request body despite the Story 1.4 Sovereign Local Hashing comment claiming only the local hash fingerprint is sent (pre-existing Story 1.4).
- (`medium`) `SpatialRetina` WebGL resource lifecycle (`app/components/SpatialRetina.tsx:10-28, 165, 204-248, 299-325, 498`): `baseGeom`, `geometry`, `ringGeometries`, and `lineMaterial` are never `.dispose()`d on unmount or `particleCount` changes; `ManifoldShader.uniforms` is a shared module-level object; `arcanos`, `uActiveArcano`, `phis`, and `thetas` are unused (pre-existing Story 2.1).
- (`medium`) `TelemetryWaterfall` WebSocket payload validation (`app/components/TelemetryWaterfall.tsx:104-106, 226, 253`): pushes any JSON object with `.message` into `telemetryLogs` without validating `level`, crashing `renderItem` on `item.level.toUpperCase()` / `.padEnd(11)` if `level` is missing or non-string (pre-existing Story 2.3).
- (`medium`) `TelemetryWaterfall` pause disconnects WebSocket (`app/components/TelemetryWaterfall.tsx:66, 137-148`): including `isTelemetryPaused` in the WebSocket effect dependency array closes the socket on pause (dropping `MANIFOLD_STATE` updates) and fails to reset `isConnecting` to `false` in cleanup (pre-existing Story 2.3/3.2).
- (`medium`) Selectorless `useResonanceStore()` subscriptions (`app/App.tsx:33-50`, `app/components/TelemetryWaterfall.tsx:19-28`): subscribing to the entire store re-renders `App` (including `<Canvas>`) on every telemetry log and re-renders `TelemetryWaterfall` on every equalizer weight change (pre-existing Story 2.1/2.3).
- (`medium`) Hardcoded gateway configuration (`app/App.tsx:23-24`): `GATEWAY_URL` (`http://localhost:8080`) and `API_KEY` (`lottery-secret-key`) are hardcoded constants instead of environment-driven config (pre-existing MVP scaffold).
- (`medium`) `BaseStrategy.suggest` `filters_were_relaxed` flag (`engine/strategies/__init__.py:513-521`): sets `filters_were_relaxed = True` before `if passes:`, falsely reporting relaxed filters even when no relaxed candidate was accepted (pre-existing core strategy).
- (`medium`) `BaseStrategy.suggest` `filters_k_of_n` upper bound (`engine/strategies/__init__.py:460`): does not clamp `filters_k_of_n` to `total_active_filters`, causing impossible filter targets to exhaust `max_attempts` and return zero tickets (pre-existing core strategy).
- (`medium`) `BaseStrategy.suggest` `--pool` size validation (`engine/strategies/__init__.py:391-395, 466-477`): does not verify `len(remaining_normed) >= n_to_sample` before sampling, returning undersized tickets at `temp=0` or raising a raw NumPy `ValueError` at `temp>0` (pre-existing core strategy).
- (`medium`) `BaseStrategy.suggest` `adaptive_window` sweep (`engine/strategies/__init__.py:322-357`): calls `self.score(slice_df, rules)` without `**score_kwargs`, skips `self.requires_history` checks on `test_limit=20`, and overrides an explicit `history_limit` (pre-existing core strategy).
- (`medium`) `_weighted_sample` softmax underflow (`engine/strategies/__init__.py:682-695`): small `eff_tau` can underflow `np.exp(scaled)` so fewer than `k` entries are non-zero, causing `choice(replace=False, p=probs)` to raise `ValueError` (pre-existing core strategy).
- (`low`) Telemetry level mismatch (`engine/modules/cosmic.py:45, 76`, `app/components/TelemetryWaterfall.tsx:225-237`): `QuantumSidecar` emits `WARN`/`ERROR` levels absent from `TelemetryMessage['level']` and `TelemetryWaterfall.getLevelColor` (pre-existing Story 1.3/2.3).
- (`low`) `TelemetryWaterfall.formatTimestamp` (`app/components/TelemetryWaterfall.tsx:239-246`): `new Date(bad)` returns `Invalid Date` without throwing, rendering `"Invalid"` instead of `"--:--:--"` (pre-existing Story 2.3).
- (`low`) `TelemetryWaterfall` timer cleanup & list keys (`app/components/TelemetryWaterfall.tsx:209-216, 329`): auto-scroll `setTimeout` is not cancelled on cleanup and `FlatList` `keyExtractor` includes array index, shifting all keys past 500 logs (pre-existing Story 2.3).
- (`low`) `App.tsx` `fetchGames()` (`app/App.tsx:52, 79-89, 263`): omits `response.ok` / `Array.isArray` check and UI hardcodes 3 games instead of using fetched `games` state (pre-existing Story 2.1).
- (`low`) `setEqualizerWeight` / `rebalanceWeights` (`app/stores/useResonanceStore.ts:161`, `app/utils/equalizer.ts:38`): checks `Number.isNaN(value)` instead of `!Number.isFinite(value)`, contradicting its JSDoc by clamping `Infinity` to `1` instead of ignoring it (pre-existing Story 3.3).

### DW-26: Thumb travel of the native range inputs is not pixel-aligned with the histogram bar centres.
origin: spec-deferred 6f726afe5dc3
location: web/src/ui/components.tsx (RangeSlider), web/src/ui/ui.module.css (.rangeStack)
source_spec: `spec-7-4-3-state-bet-slip-xray-filters-scorer-and-ranking.md`
severity: low
reason: A native thumb travels width minus thumb size, while the svg plot is inset by the BarChart margin. Thumb at value v can sit a few px off bar v, worst at both ends. Needs a Light/Dark browser check, which this run has no harness for. (declared severity: low (unverified))
status: open

### DW-27: The window keydown wiring for the `r` shortcut is not exercised by any test, only the isRecommendKey predicate and the SSR attribute.
origin: spec-deferred 6bfc1ccb5a31
location: web/src/ui/views/XRay.tsx (useEffect keydown listener)
source_spec: `spec-7-4-3-state-bet-slip-xray-filters-scorer-and-ranking.md`
severity: medium
reason: The project has no jsdom or mounted-component harness. Removing the listener or the ready guard would keep every test green. Close it together with the first mounted-component test the web client gets. (declared severity: medium (unverified))
status: open

### DW-28: Two component files for the same (v,k,t,m) with different b would both be emitted, giving duplicate tuples in index.json.
origin: spec-deferred d313ea659a0e
location: web/scripts/build-covering-designs.mjs:ingestComponents
source_spec: `tickets/epic-verified-covering-wheel-lab-full-history/tickets/story-verified-covering-design-build-time-compiler-c-v-k-t-m-wheel-plan.md`
severity: low
reason: ingestComponents pushes every valid file while `seen` is keyed on the tuple only. Pre-existing; no real records dir is available to show it occurs.
status: open

### DW-29: Several wheel-lab strings the view already used (unavailablePreset, keyGuarantee, recordSize, budgetNote) exist only in en-US, so de, es, fr and pt-BR fall back to English there.
origin: spec-deferred c28d9ecaba99
location: web/src/i18n/locales/{de,es,fr,pt-BR}.json
source_spec: `tickets/epic-verified-covering-wheel-lab-full-history/tickets/story-3-step-interactive-covering-wheel-lab-live-conditional-guara-plan.md`
severity: low
reason: Reviewer grep of src/i18n/locales; those keys predate this change and the locales are partial by design with an en-US fallback.
status: open

### DW-30: A tier with exactly one hit reads "Show 1 draws"; everWon.datesToggle has no singular form in any locale.
origin: spec-deferred cdedbebd8f9c
location: web/src/i18n/locales/*.json (everWon.datesToggle)
source_spec: `tickets/epic-verified-covering-wheel-lab-full-history/tickets/story-1-click-have-my-numbers-ever-won-full-history-checker-plan.md`
severity: low
reason: Reviewer finding; the keys use plain {{n}} interpolation. Cosmetic, fixing needs i18next plural keys in five locales.
status: open

### DW-31: EverWonResults mounts every uncapped hit as a <li> inside <details>, which can reach about a thousand nodes for a frequent tier on a long history.
origin: spec-deferred 577c6eaf3e97
location: web/src/ui/views/EverWon.tsx
source_spec: `tickets/epic-verified-covering-wheel-lab-full-history/tickets/story-1-click-have-my-numbers-ever-won-full-history-checker-plan.md`
severity: low
reason: Reviewer finding; engine lists are uncapped by design (exact dates per the verify line). Mega-Sena 0+0 on about 3000 draws gives about 1500 items, acceptable. Windowing the list would settle it if profiling shows a problem.
status: open

### DW-32: detect_patterns.py prints hardcoded English for views 3 and 4 and never uses the catalog titles view3 to view5.
origin: spec-deferred c4566969c9e5
location: engine/cli/commands/detect_patterns.py:434
source_spec: `tickets/epic-cli-internationalization-multilingual-repository-documentation/tickets/story-translate-untranslated-pt-br-strings-and-add-a-parity-check-plan.md`
severity: medium
reason: engine/cli/commands/detect_patterns.py:434 and :465 use f-strings with English text. Only view1, view2, view6 and view7 call t(). The hardcoded text also differs from the catalog text. This predates the change. Fixing it is code wiring, outside this catalog-only story.
status: open

### DW-33: CacheMiddleware serves cached proxied GET responses before AuthMiddleware runs, and its key ignores X-API-KEY, so an unauthenticated client can read an authenticated response for up to 10 s.
origin: spec-deferred 94d486003be9
location: gateway/main.go CacheMiddleware / newRouter
source_spec: `tickets/epic-shared-core-remediation-from-the-epic/tickets/story-gateway-websocket-telemetry-through-the-real-router-stack-plan.md`
severity: high
reason: Pre-existing: r.Use(CacheMiddleware(10s)) is mounted on the root router before the r.Group that applies AuthMiddleware, and cacheKey(r) is URL + X-Lottery-Version only. Story 11.2 forbids changing non-upgrade cache behavior, and no other story of epic 11 owns the epic's "cache-auth" defect.
status: open
