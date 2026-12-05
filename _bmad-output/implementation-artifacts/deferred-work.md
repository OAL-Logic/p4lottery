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
