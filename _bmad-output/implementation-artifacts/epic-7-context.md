# Epic 7 Context: Off-Main-Thread Statistical Diagnostics, Bet-Slip X-Ray & Smart Filter Studio

<!-- Generated from planning artifacts. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Epic 7 delivers the analytical core of the v1.0.0 `p4lottery` Web Edition on top of the Epic 6 shell. Users run exact statistical diagnostics (uniformity tests, delay Z-scores, cycle stages, co-occurrence tables, 2D spatial heatmaps and regional slices) without UI freezes. All heavy work runs in a fenced Web Worker RPC. Users then shape tickets on `?view=xray` with a 3-state pick grid, histogram-overlaid filter sliders and a transparent 4-pillar ticket X-Ray. Every interactive control states that all combinations have identical draw probability. Results must match the Python `./p4lottery` engine numerically.

## Stories

- Story 7.1: Typed Worker RPC, `MainThreadChunkedExecutor` & Universal Bitmask Engine
- Story 7.2: Exact Statistical Diagnostics, Regional Slices & Python-vs-TS Golden-Master Parity CI
- Story 7.3: Observatory Dashboard with Inline SVG Charts & Accessible Data Tables
- Story 7.4: Interactive 3-State Bet-Slip X-Ray, Histogram Filter Sliders & 4-Pillar Adherence Scorer

## Requirements & Constraints

- **No UI freezes:** All heavy compute (`ANALYZE`, `GENERATE`, `RANK`, and the later `EVER_WON`, `BACKTEST`, `MONTE_CARLO`, `WHEEL`) runs off the main thread, with live progress and cancel (`Esc` or Cancel button on the worker progress bar). Stale results must never overwrite the active view.
- **Diagnostics scope:**
  - Exact upper-tail $\chi^2$ p-values (Lanczos `lnGamma` plus regularized incomplete gamma).
  - Per-number delay/gap Z-scores and p10–p90 bands.
  - 5-bucket cycle-stage fresh-share.
  - Depth-capped co-occurrence tables (pairs/triples/quads), capped on high-density games.
  - 2D spatial board heatmap.
- **Regional slices:** US matrix-era cutoff, EU day-of-week splits (for example Tue vs Fri) and `20/50/100/All` rolling windows, and Asia-style AC value, span and digit-root sums. Analytics, filters and heatmaps default to `eraScope: 'active'`.
- **Parity:** Deterministic pipelines (`ANALYZE`, `RANK`, `EVER_WON`, deterministic `BACKTEST`, `BigInt`/log-gamma odds) match Python golden-master fixtures within `<= 1e-9` on `br/mega-sena`, `br/lotofacil`, `us/powerball` and `br/lotomania`. Stochastic pipelines (`GENERATE`, `MONTE_CARLO`) use a shared `SplitMix64` PRNG or bounded statistical convergence tolerances.
- **X-Ray behavior:**
  - Each pick cell cycles `Variable → Fixed → Excluded` across main and bonus pools. It supports `00–99` Lotomania (with a mirror-ticket hook) and Dia de Sorte categorical chips.
  - Filter sliders cover Sum, Odd/Even, AC Value, Consecutives and Prior-Draw Repeats. A `Recommended` action (`r` shortcut) snaps to the p10–p90 band.
  - The 4-pillar adherence score weights `cycle 30%`, `repetition 25%`, `delay 20%` and `structure 25%`, with per-ticket `reasons[]` and `warnings[]`.
  - `RANK` deduplicates candidates and applies Jaccard/max-overlap diversity pruning, aligned with `p4lottery`'s `same_number_reduction`, to return a diverse Top-N.
  - If strict filters prune all candidates, show a calm empty state with a recovery action.
- **Honesty and compliance:** A non-dismissible inline equal-probability notice lives inside the interactive control surface (generator/filter). The tone is calm Observatory voice, with no casino hype. There are no ads, operator links, telemetry or accounts, and no PII. `python3 scripts/check_no_pii.py` must pass.
- **Universality:** Validate every feature across at least 3 archetypes. Cover $N = 25, 60, 69, 80, 100$ in bitset tests. Hardcode no $N$, $k$, 1-based indexing, single-draw or no-bonus assumptions.
- **Accessibility:** WCAG 2.2 AA+ in both themes. Roving-`tabindex` pick grid with arrow keys and `Space`/`Enter`. Color is always paired with text/icon, and `prefers-reduced-motion` is respected.

## Technical Decisions

- **Worker RPC (zero-dependency, no `comlink`):** Typed `postMessage` with discriminated envelopes `PROGRESS`, `RESULT`, `ERROR` (structured `RpcError`: `code`, `message`, `recoverable`) and `CANCELLED`. Request types are `INIT`, `ANALYZE`, `GENERATE`, `RANK`, `EVER_WON`, `BACKTEST`, `MONTE_CARLO`, `WHEEL` and `CANCEL`. Every message carries `(jobId, gameSlug, datasetRevision)`. The client discards any response whose `gameSlug` or `datasetRevision` mismatches the active dataset and rejects its pending job as `SUPERSEDED`.
- **Data flow:** `storage/` is the sole draw loader. It transfers draws to the Worker once per `(gameSlug, datasetRevision)` via `INIT` (compact typed arrays/Transferables) and never re-sends them. `trimAnalysis()` strips raw draw arrays before results cross `postMessage`.
- **Cooperative execution:** Long loops yield to the macrotask queue about every `40 ms` (`setTimeout(0)` or `MessageChannel`) so `CANCEL` is serviced. `RANK` and `GENERATE` use latest-wins superseding per operation type. Long jobs cancel by `jobId` or `gameSlug` change.
- **Fallback:** If `Worker` construction fails, or the Worker crashes at any time (the client replays the last `INIT` and re-sends in-flight jobs), `MainThreadChunkedExecutor` lazy-loads `engine/` with dynamic `import()`. The initial UI chunk must not contain heavy math. UI components never import `engine/` directly.
- **Contracts:**
  - `<cc>/<game>` is the only canonical `gameSlug`.
  - Contest records have one monotonic `contestId`, `draws: DrawOutcome[]`, ordered `pools: number[][]` and optional `attributes`.
  - Hot-path `BigInt` or multi-word `Uint32Array` bitsets index by 0-based offset (`value - pool.min`; the epics write `pool.minNumber`, a documented naming drift).
  - All rules come from `DrawRulesV1`, exported from the Python adapters.
- **Caching:** `ANALYZE` results are cached in the Dexie `analyses` store (via `storage/`) keyed by `(gameSlug, datasetRevision)`. The cache is invalidated on revision bumps.
- **Charts (zero-dependency inline SVG):** No Chart.js, Recharts, D3 or ECharts. Styling uses `DESIGN.md` CSS custom properties and `tabular-nums` only. Chart primitives accept raw typed series plus locale/unit metadata. SVG ticks and the keyboard-accessible `View Data Table` toggle share one `Intl` formatting path. Each chart has `role="img"`, `<title>` and `<desc>`, and uses colorblind-safe text/icon pairings.
- **Pure TypeScript default bundle:** No Pyodide, `SharedArrayBuffer` or `coi-serviceworker`. Style with CSS Modules and logical properties.
- **Routing:** The X-Ray lives at `?view=xray`, and the Dashboard is the default `?view=dashboard`. Hash is reserved for `#v1=`.

## UX & Interaction Patterns

- Dashboard controls: Matrix-Era date cutoff (`eraScope: 'active'` default), weekday split and rolling window (`20/50/100/All`). Charts are frequency, spatial heatmap (`heatmap-low/mid/high` tokens), sum histogram, cycle-stage progress and co-occurrence matrix.
- Worker progress bar shows live progress with a Cancel button.
- The pick grid uses cell states `VAR`/`FIX`/`EXC`, with a distinct bonus-pool cell style.
- Filter sliders are dual-thumb, overlaid on empirical histograms. The p10–p90 band uses the `chart-band-p10-p90` color token.
- Ticket X-Ray cards show specimen balls (`ODD`/`EVN` labeled), the 4-pillar score, reasons/warnings and the inline honesty badge.

## Cross-Story Dependencies

- 7.1 comes first. The RPC, fencing, `INIT` flow, fallback and bitset engine underpin 7.2, 7.3 and 7.4. `web/` already contains a Worker, engine and storage layer, so review the current state before you add or change code.
- 7.2 supplies the `ANALYZE` output that 7.3 renders. 7.2 also supplies the p10–p90 bands and histograms that 7.4's sliders and scorer use.
- 7.3's SVG chart primitives and data-table toggle are reused by 7.4 (filter histograms) and by Epic 8 (EV convergence charts).
- 7.4's `RANK`/`GENERATE` feed Epic 8 hand-offs ("Wheel These Numbers", "Check History").
- Epic 8 reuses the 7.1 RPC types (`EVER_WON`, `BACKTEST`, `MONTE_CARLO`, `WHEEL`) and the 7.2 parity harness. Epic 9 reuses the odds math.
- Depends on Epic 6: `?view=` routing, `storage/` facade, `contracts/` types and `DrawRulesV1`.
