---
ticket: 3
status: done
title: 'Story 7.3: Observatory Dashboard with zero-dependency inline SVG charts and accessible data tables'
type: 'feature'
created: '2026-12-05'
baseline_revision: '44f828a0e76286eea81d85976c50f1fce8f60d9f'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/_bmad-output/initiative-lottery-engine/archive-v6/epic-7-context.md'
  - '{project-root}/DESIGN.md'
warnings: [oversized]
deferred:
  - summary: >-
      Verify heatmap/matrix text contrast and legibility in Light and Dark in a real browser
    evidence: |-
      Only SSR string tests exist (no jsdom or browser harness). Contrast of --ink-primary on --heatmap-low/mid/high and the new .chartScroll regions were never viewed.
    location: >-
      web/src/ui/components.tsx
    severity: medium (unverified)
  - summary: >-
      Add a client-render test for the Delay Z heat toggle and the dash.delayNote hint
    evidence: |-
      SSR cannot click the mode toggle; swapping delayZ for freq in HeatCard would pass the suite.
    location: >-
      web/src/ui/views/Dashboard.tsx
    severity: low
---

<intent-contract>

## Intent

**Problem:** `Dashboard.tsx` already shows uniformity, cycle, delay, structure and simulation cards, but it misses parts of Story 7.3:
- No per-number frequency chart. The board heatmap is an HTML `PickGrid`, not an inline `<svg>`.
- The co-occurrence card is plain text. No matrix exists.
- No weekday-split control. The `root` (digital-root) histogram from Story 7.2 is not shown.
- Chart primitives take pre-formatted `labels`, so tick text and the data table can use different formatting paths.

**Approach:** Add typed-series chart primitives (`BarChart` extension, `BoardHeatmap`, `MatrixChart`) that format every tick, band and table cell through one `formatUnit(fmt, unit, v)` path. Wire them into the Dashboard with a weekday control. Reuse existing analysis fields and add one: a packed pair-count matrix.

## Boundaries & Constraints

**Always:**
- Charts are inline `<svg>` with `role="img"`, `<title>`, `<desc>` and a keyboard-accessible `View Data Table` toggle. Fill and stroke use only `var(--token)` classes from `ui.module.css`. Numerals use `tabular-nums`.
- Heat cells pair colour (`--heatmap-low/mid/high`) with a text glyph (`▢ ▤ ▦`) plus the numeral. Never colour alone.
- Add only new analysis fields. Existing `analyze` outputs and Python parity stay unchanged. Bump `ANALYSIS_CACHE_SCHEMA` because the result shape grows.
- Every new string goes in all 5 locale files. Layout uses logical CSS properties. Game-agnostic: no `60`, `6` or 1-based assumption; `00–99` pools use `zeroPad`.
- `src/ui` imports no engine value (types only).

**Never:**
- No charting dependency, no external font or CDN, no edit to `sprint-status.yaml`, no `git push`, no new CLI.
- No prediction language. The honesty notices stay.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Shared formatting | `unit: 'percent'`, value `0.1234` | tick, band and table cell all read `fmt.pct(...)` text | none |
| Zero-pad pool | Lotomania `min 0`, `zeroPad 2` | heatmap and frequency labels `00`..`99` | none |
| Weekday split | weekday `Tue` chosen | frequency chart and heatmap use `weekdayFreq[2]`; window select disabled with a hint | `weekdayCounts[2] = 0` → empty-state text, no NaN |
| Rolling window | window `20` and weekday `All` | frequency uses `windowFreq` | none |
| Pair matrix | pool of size `N` | `pairMatrix.length = N(N-1)/2`; `pairIndex(a,b)` addresses `(a<b)` | `cooccurrence: false` → empty matrix, card hidden |
| Flat data | all values equal | heat level `0` for every cell, no divide-by-zero | none |
| No draws | `observations 0` | existing empty card | none |

</intent-contract>

## Code Map

- `web/src/ui/views/Dashboard.tsx` -- main view; `HeatCard` (line ~203) uses `PickGrid`; `structure` key list omits `root`; no weekday control; co-occurrence card is text.
- `web/src/ui/components.tsx` -- `ChartFrame` (data-table toggle), `BarChart`, `LineChart`, `PickGrid`; `W = max(320, n*14)` width rule.
- `web/src/engine/analyze.ts` -- `cooccurrence()` already counts every pair in `maps[0]` keyed `a*size+b`; `weekdayFreq`, `windowFreq`, `weekdayCounts`, `hist.root` exist.
- `web/src/ui/GameContext.tsx:11,175` -- `ANALYSIS_CACHE_SCHEMA = 'a2'`, cache variant key.
- `web/src/i18n/index.ts` (`Formatter`: `n`, `pct`, `p`, `cur`), `web/src/i18n/locales/*.json` -- `chart.*`, `dash.*` keys.
- `web/src/ui/ui.module.css:581-640` -- `heat0/1/2`, `.chart`, `.axis`, `.barFill`, `.refLine`; `web/src/styles/tokens.css:73-78` token values (read-only).
- `web/tests/engine.test.ts`, `web/tests/site.test.tsx`, `web/tests/parity-core.ts` -- existing suites; parity must stay green.

## Tasks & Acceptance

**Execution:**
- `web/src/engine/analyze.ts` -- add `cooccurrence.pairMatrix` (packed upper triangle, row-major) and exported `pairIndex(a, b, size)`; empty when `cooccurrence: false` -- feeds the matrix chart.
- `web/src/ui/GameContext.tsx` -- bump `ANALYSIS_CACHE_SCHEMA` to `a3`.
- `web/src/ui/components.tsx` -- add `ChartUnit`, `formatUnit`, `heatLevels`; extend `BarChart` (typed `values`, optional `xs`/`xUnit`/`yUnit`/`pad`, `reference`, `tableOpen`); add `BoardHeatmap` (SVG cells, glyph + numeral, legend, table rows) and `MatrixChart` (SVG triangle, table of top cells) -- primitives of the AC.
- `web/src/ui/ui.module.css` -- classes for heat cells, matrix cells, glyph text -- token-only styling.
- `web/src/ui/views/Dashboard.tsx` -- add frequency card, SVG heatmap (replaces `PickGrid` there), weekday control, window disable rule, `root` histogram, co-occurrence matrix card -- Dashboard AC.
- `web/src/i18n/locales/{en-US,pt-BR,es,fr,de}.json` -- keys for new labels (`dash.freqTitle`, `dash.weekday`, `dash.weekdayAll`, `dash.root`, `dash.matrixTitle`, `dash.heatLegend`, `chart.level`, `chart.pair`, ...) -- localisation.
- `web/tests/charts.test.tsx` -- new: SSR render of each primitive (role, title, desc, table rows equal tick text), `formatUnit` per unit, `heatLevels` flat/edge cases, `pairIndex`/`pairMatrix` totals on three archetypes (6/60, 15/25, 5/69+bonus) plus zero-padded `00–99`, locale key parity -- I/O matrix.
- `CHANGELOG.md` -- `[Unreleased]` entry as a short vertical list.

**Acceptance Criteria:**
- Given completed `ANALYZE` output, when the Dashboard renders in Light or Dark mode, then it shows SVG charts for frequency, board heatmap, sum histogram, cycle stage and co-occurrence matrix, plus era, weekday and window controls.
- Given any chart, when `View Data Table` is toggled by keyboard, then a table shows the same formatted values as the SVG ticks, and the chart has `role="img"`, `<title>` and `<desc>`.
- Given `tsc`, `vitest`, `npm run parity`, `npm run build`, `npm run build:project-site` and `python3 scripts/check_no_pii.py`, then all pass.

## Spec Change Log

## Review Triage Log

### 2026-12-05 — Review pass
- verdicts: 33 findings — high 0, medium 3, low 24, false 5, maybe-false 1
- findings:
  - `[medium]` `[patch]` (edge) draws follow live `window` while series is from a stale analysis — `frequencySource` now derives draws from `sum(windowFreq)/drawCount`; test added.
  - `[low]` `[patch]` (edge) empty text says "this weekday" when weekday is All — `fresh.noDraws` used for All.
  - `[low]` `[patch]` (edge) fractional reference rounds to 0/1 in tick and table — one-decimal format for `count` references; test added.
  - `[low]` `[patch]` (edge, blind) Delay Z ignores the weekday silently — `dash.delayNote` in 5 locales.
  - `[medium]` `[patch]` (blind, edge) SVG text about 6px on phones for heatmap, matrix, long bar charts — `scroll` prop, `.chartScroll` focusable region, `min-inline-size`.
  - `[medium]` `[patch]` (verification-gap, blind) weekday/window-disable/empty states untested at Dashboard level — `initialWeekday` prop and 4 SSR tests.
  - `[low]` `[patch]` (blind, verification-gap) test name overpromises — renamed.
  - `[low]` `[patch]` (verification-gap) LineChart refactor untested — SSR case added.
  - `[low]` `[patch]` (blind) `heatLevels` comment says tercile — reworded.
  - `[low]` `[patch]` (blind, edge) heatmap scope change undocumented — CHANGELOG bullets added.
  - `[low]` `[reject]` (edge) flat expected line in eraScope `all` — approximation; a per-era expectation needs new engine output.
  - `[low]` `[reject]` (edge) top y tick `1` on all-zero data — cosmetic.
  - `[low]` `[reject]` (edge) all-zero matrix has no empty state — Dashboard shows the empty card when there are no draws.
  - `[low]` `[reject]` (edge, verification-gap) matrix table lists only the top 20 pairs — documented design; one shared `formatUnit` path; 4950 rows are unreadable.
  - `[low]` `[reject]` (edge, blind) matrix size grows with N squared — no supported game exceeds 100 numbers.
  - `[low]` `[reject]` (blind) `BarChart` default table header always "Count" — every caller with another unit passes `head`.
  - `[low]` `[reject]` (blind) several `desc` props repeat the title — pre-existing text; title, desc and role are present.
  - `[low]` `[reject]` (blind) `pairMatrix` cost in `postMessage` and cache — about 5k numbers.
  - `[low]` `[reject]` (blind) French apostrophe style, "Fifth" noun — cosmetic.
  - `[low]` `[reject]` (verification-gap) cache schema `a3` guard untested and `pairMatrix.length` unguarded — variant key includes the tag, so old rows are never returned.
  - `[low]` `[reject]` (verification-gap) weak Dashboard assertions — covered by new weekday tests.
  - `[low]` `[reject]` (intent) cycle-stage chart is only re-unit — the existing 5-bucket bar chart satisfies "cycle-stage progress".
  - `[low]` `[reject]` (intent) `labels` still accepted for weekday and cycle — categorical text labels are legitimate.
  - `[false]` `[reject]` (blind) `PickGrid` heat prop and `heat0/1/2` unused — `XRay.tsx:137` still uses them.
  - `[false]` `[reject]` (blind) "H₀" label unexplained — same wording as existing `dash.expectedHits`.
  - `[false]` `[reject]` (blind) spec says 56 routes but 50 expected — builds print 56 routes; spec text is correct.
  - `[false]` `[reject]` (blind) `frequencySource` wrong for Dupla Sena `combined` — each outcome is one observation with the same `drawCount`.
  - `[false]` `[reject]` (blind) bonus pools lack charts — heatmap was main-pool only before; intent names the board heatmap.
  - `[maybe-false]` `[defer]` (blind) ink/heat contrast in Light and Dark — needs a browser view; recorded in `deferred`.
  - `[low]` `[defer]` (verification-gap) Delay Z toggle untested — needs a client harness; recorded in `deferred`.
  - `[low]` `[reject]` (intent) no Light/Dark render test — same root as the contrast item.
  - `[low]` `[reject]` (intent) `role="img"` moved to `<svg>` — all tests and builds pass.
  - `[low]` `[reject]` (intent) spec ACs condensed from the epic — spec covers each epic clause.

### 2026-12-05 — Review pass
- verdicts: 41 findings — high 0, medium 17, low 16, false 8, maybe-false 0
- findings:
  - `[low]` `[patch]` (blind) `ChartFrame` unscoped `' r'` class on `<th>` (`web/src/ui/components.tsx:159`) — switched to scoped `${css.num} ${css.r}` with matching `textAlign: 'end'`; test added.
  - `[low]` `[patch]` (blind) duplicate `role="region"` landmarks with identical `aria-label` in `ChartFrame` (`web/src/ui/components.tsx:143,153`) — changed `.chartTable` container to `role="group"` so only `.chartScroll` is a `region` landmark; test added.
  - `[medium]` `[patch]` (blind) missing `max-inline-size` stretches compact SVGs on desktop (`web/src/ui/components.tsx:134`, `web/src/ui/ui.module.css:599`) — added internal `maxWidth` prop on `ChartFrame` passed as `maxInlineSize: W` by `BoardHeatmap` and `MatrixChart`; test added.
  - `[medium]` `[patch]` (blind) `MatrixChart` levels 0 and 1 differ by color alone on `N > 30`, mismatch glyph legend, and overflow `N = 25` cells (`web/src/ui/components.tsx:390-422`) — added token-styled SVG `<defs><pattern>` fills (horizontal lines for level 1 matching `▤`, grid cross-hatch for level 2 matching `▦`) and guarded `showNums` against formatted count width; tests added.
  - `[medium]` `[patch]` (blind) `BarChart` fractional `count` reference collides with top y-axis tick and false-positive test (`web/src/ui/components.tsx:223,233`, `web/tests/charts.test.tsx:139`) — ceiled `max` for `yUnit === 'count'` references and fixed `charts.test.tsx:139` to assert `Expected under H₀` and `'3.5'`.
  - `[low]` `[reject]` (blind) `BarChart` negative/`NaN` values, all-zero `percent` top tick, and wide scrollable labels (`web/src/ui/components.tsx:223-267`) — no caller passes negative or non-finite values, all-zero top tick is cosmetic, and `xLabel(0)` fits within `viewBox` on all supported games.
  - `[medium]` `[patch]` (blind) `LineChart` omits `formatUnit`, mixes 3 vs 4 decimals, omits `reference` row, and lacks `tableOpen` (`web/src/ui/components.tsx:427-469`) — routed ticks and table cells through `formatUnit(fmt, 'number', ...)`, added `reference` row and `tableOpen`, and added tick-equals-table test.
  - `[low]` `[patch]` (blind) `heatLevels` legends emit contradictory `▢ ≤ X · ▤ ≤ X · ▦ > X` on tied/sparse thresholds (`web/src/ui/components.tsx:334,421`) — collapsed the empty middle `▤` tier when `low === high` or formatted `loText === hiText`; tests added.
  - `[low]` `[patch]` (blind) `pairIndex` unguarded and `cooccurrence` corrupts `pairMatrix` on duplicate draw values (`web/src/engine/analyze.ts:91-93,392`) — guarded `if (a < b)` in `cooccurrence()` (reachable via `parseJson` `o.draws` import) and added regression test; `pairIndex` documents `0 <= a < b < size`.
  - `[medium]` `[patch]` (blind) zero-observation active scope (`a.observations === 0`) renders artificial Delay Z heatmap and all-zero `MatrixChart` (`web/src/ui/views/Dashboard.tsx:225,264`) — updated `HeatCard` `empty` to check `a.observations === 0` in delay mode and hid `MatrixChart` when `a.observations === 0`; test added.
  - `[low]` `[patch]` (blind) Delay Z ignores rolling window; `HeatCard` and structure histograms omit `head` (`web/src/ui/views/Dashboard.tsx:191,285,297`) — passed localized `head` props to `BoardHeatmap` and all 8 structure `BarChart`s; Delay Z ignoring rolling window is pre-existing.
  - `[low]` `[reject]` (blind) missing interactive DOM tests, cache-schema test, `initialWeekday`, and hardcoded `dash-window-hint` (`web/src/ui/views/Dashboard.tsx:11,91,101`) — carried: interactive Delay Z toggle is already in `deferred` and cache-schema `a3` was rejected in pass 1; `Dashboard` renders once per page so `dash-window-hint` is unique and `initialWeekday` is an optional default prop.
  - `[low]` `[reject]` (blind) `XRay.tsx` still passes pre-formatted `labels` to `BarChart` (`web/src/ui/views/XRay.tsx:186`) — pre-existing untouched view outside Dashboard; `fmt.n` on integer bin counts produces identical output to `formatUnit`.
  - `[low]` `[reject]` (edge) `pairIndex` called with `a >= b`, `a < 0`, or `b >= size` (`web/src/engine/analyze.ts:91-93`) — contract documents `0 <= a < b < size`, the engine caller is guarded (`a < b`), and no caller passes out-of-range arguments.
  - `[low]` `[patch]` (edge) duplicate numbers in draw decode to `a === b` in `cooccurrence` (`web/src/engine/analyze.ts:392`) — reachable via `parseJson` `o.draws` path; guarded with `if (a < b)` and tested.
  - `[low]` `[reject]` (edge) `BarChart` negative values or negative reference (`web/src/ui/components.tsx:223,248-252`) — no caller passes negative values or `yUnit="z"`; supporting negative bars requires axis/baseline redesign beyond a clamp.
  - `[false]` `[reject]` (edge) `BarChart` values or reference `NaN`/`Infinity` (`web/src/ui/components.tsx:223,249`) — all callers supply non-negative counts, `0..1` shares, or finite `expected = draws * drawCount / max(1, size)`.
  - `[false]` `[reject]` (edge) `BarChart` `height <= 30` (`web/src/ui/components.tsx:225-226,243,249`) — all callers pass `90`, `100`, `110`, `150`, or default `130`.
  - `[medium]` `[patch]` (edge) `BarChart` `yUnit="count"` fractional reference exceeding max of values (`web/src/ui/components.tsx:223,260-266`) — ceiled `max` for count references so top gridline matches integer tick; test added.
  - `[false]` `[reject]` (edge) `BoardHeatmap` `size <= 0` (`web/src/ui/components.tsx:300-305`) — every lottery pool rule has `size >= 2`.
  - `[false]` `[reject]` (edge) `BoardHeatmap` `values` contains `NaN`/`Infinity` (`web/src/ui/components.tsx:308`) — `freq / max(1, freqObs)` and `delayZ` (with `drawCount >= 1`, `size >= 2`) are always finite.
  - `[false]` `[reject]` (edge) `MatrixChart` negative `topRows` (`web/src/ui/components.tsx:381-388`) — only invoked with default `topRows = 20`.
  - `[false]` `[reject]` (edge) `MatrixChart` negative `size` or non-finite matrix entry (`web/src/ui/components.tsx:370-371,403`) — `size >= 2` and `pairMatrix` holds non-negative integer counts.
  - `[medium]` `[patch]` (edge) `HeatCard` in `delay` mode with `a.observations === 0` (`web/src/ui/views/Dashboard.tsx:264-265`) — `empty` now checks `a.observations === 0` in delay mode.
  - `[false]` `[reject]` (edge) `Dashboard` out-of-range `initialWeekday` outside `0..6` or `NaN` (`web/src/ui/views/Dashboard.tsx:15,80`) — `App.tsx` passes no props and `<select>` only emits `'all'` or `0..6`.
  - `[false]` `[reject]` (edge) `windowFreq` positive sum below `main.drawCount / 2` (`web/src/ui/views/dashboardData.ts:14`) — `analyze.ts:285-293` tallies `drawCount` validated in-range values per draw, so `sum(windowFreq)` is `0` or an integer multiple of `drawCount`.
  - `[medium]` `[patch]` (edge) `LineChart` SVG ticks (3 decimals) disagree with table cells (4 decimals) and omit `reference` (`web/src/ui/components.tsx:452,459,462`) — unified on `formatUnit(fmt, 'number', ...)` with `reference` row and `tableOpen` test.
  - `[medium]` `[patch]` (edge) `BarChart` `refText` bypasses `formatUnit` and Dashboard band captions call `fmt.n` directly (`web/src/ui/components.tsx:233`, `web/src/ui/views/Dashboard.tsx:193,201`) — routed Dashboard band labels through `formatUnit(fmt, 'number', ...)` and ceiled count-reference `max`; 1-decimal count reference preserved per pass 1.
  - `[medium]` `[patch]` (edge) `LineChart` test never opens table or compares ticks to rows; `MatrixChart` test never verifies pair rows (`web/tests/charts.test.tsx:182-212`) — added `tableOpen` tick-vs-table checks for `LineChart` and exact ordered `pairIndex` row assertions for `MatrixChart`.
  - `[low]` `[defer]` (verification-gap) `HeatCard` Delay Z mode and weekday-ignored notice untested (`web/src/ui/views/Dashboard.tsx:258-304`) — carried: needs a client harness; already recorded in `deferred`.
  - `[medium]` `[patch]` (verification-gap) `Dashboard` frequency chart and heatmap series wiring unobserved by weekday or rolling-window tests (`web/src/ui/views/Dashboard.tsx:50,166,179,265,292`) — strengthened weekday test in `web/tests/dashboard.test.tsx` to assert plotted `weekdayFreq[busy]` max tick and heatmap percentage differ from `main.freq`, and added a `window: 20` render test verifying `windowFreq`.
  - `[low]` `[reject]` (verification-gap) analysis cache schema bump (`a2` -> `a3`) unverified (`web/src/ui/GameContext.tsx:11,175`) — carried: variant key includes the tag, so old rows are never returned.
  - `[medium]` `[patch]` (verification-gap) `MatrixChart` top-pairs ranking and pair-index decoding unverified (`web/src/ui/components.tsx:374-390`) — added `pairIndex`-populated test in `web/tests/charts.test.tsx` asserting exact descending pair rows and zero-count exclusion.
  - `[low]` `[patch]` (verification-gap) cycle-stage chart percent scaling in `Dashboard` unverified at caller level (`web/src/ui/views/Dashboard.tsx:124-133`) — asserted formatted `fmt.pct(Math.max(...a.cycle.bucketFreshShare), 1)` tick in `web/tests/dashboard.test.tsx`.
  - `[medium]` `[patch]` (verification-gap) `charts.test.tsx:139` asserts `formatUnit(fmt, 'count', 3.5)` (`'4'`) instead of `'3.5'` and omits `t('chart.reference')` (`web/tests/charts.test.tsx:139`) — updated assertions to verify `Expected under H₀` and `'3.5'`.
  - `[medium]` `[patch]` (intent) single `formatUnit` path divergence across `LineChart`, Dashboard bands, `BarChart` `refText`, and `XRay.tsx` — unified `LineChart` and Dashboard band formatting through `formatUnit`, fixed `BarChart` count-reference ceiling; `XRay.tsx` untouched pre-existing.
  - `[medium]` `[patch]` (intent) `MatrixChart` heat cells lack non-color encoding between levels 0 and 1 and mismatch `▢ ▤ ▦` legend — added SVG `<pattern>` hatch fills for levels 1 and 2 using only token CSS classes and guarded `showNums` width.
  - `[medium]` `[patch]` (intent) `observations === 0` keeps full dashboard when `status === 'ready'` — fixed `HeatCard` delay-mode empty check and hid `MatrixChart` when `a.observations === 0`; top controls intentionally stay so users can switch `eraScope` back to `'all'`.
  - `[low]` `[patch]` (intent) `cooccurrence: false` card hiding untested at Dashboard level (`dash.coocTitle` remains) — added UI test in `web/tests/dashboard.test.tsx` verifying `Pair co-occurrence matrix` hides when `pairMatrix` is empty; `dash.coocTitle` is pre-existing.
  - `[medium]` `[patch]` (intent) interactive controls, rolling window `window: 20`, and cache schema vs static SSR test surface — added `window: 20` Dashboard render test in `web/tests/dashboard.test.tsx`; interactive Delay Z click test remains in existing `deferred` entry and cache schema `a3` carried from pass 1.
  - `[low]` `[patch]` (intent) `.chartScroll` uses physical `overflow-x: auto` instead of logical property (`web/src/ui/ui.module.css:639`) — changed to `overflow-inline: auto`.

## Design Notes

Packed index for `a < b` in a pool of `N`: `a*N - a*(a+1)/2 + (b-a-1)`. The matrix draws one `<rect>` per pair (`4950` for `N = 100`); the toggle table lists only the top 20 so it stays readable.

## Verification

**Commands:**
- `cd web && npm run typecheck && npx vitest run && npm run parity` -- expected: all pass
- `cd web && npm run build && npm run build:project-site` -- expected: success, 56 routes
- `python3 scripts/check_no_pii.py` -- expected: no hits

## Auto Run Result

- **Summary of implemented change (follow-up review pass):** Hardened Story 7.3's SVG chart primitives, Dashboard wiring, co-occurrence packing, CSS logical properties, and SSR test coverage in a follow-up review pass with zero `high` findings.
- **Files changed in this follow-up pass:**
  - `web/src/engine/analyze.ts` -- guarded `a < b` when populating `pairMatrix` from pair counts so duplicate draw entries cannot corrupt indices.
  - `web/src/ui/ui.module.css` -- switched `.chartScroll` to logical `overflow-inline: auto` and added token-only `.matrixPat1` / `.matrixPat2` stroke classes for SVG matrix hatch patterns.
  - `web/src/ui/components.tsx` -- capped compact SVG width (`maxWidth` on `ChartFrame`), deduplicated `role="region"` landmarks (`.chartTable` uses `role="group"`), aligned numeric `<th>` with scoped `css.r`, added SVG `<pattern>` fills + cell-width guard on `MatrixChart`, ceiled `BarChart` `max` for fractional `count` references, collapsed duplicate heat-legend thresholds, and unified `LineChart` ticks/table/reference on `formatUnit` with `tableOpen`.
  - `web/src/ui/views/Dashboard.tsx` -- routed structure band labels through `formatUnit`, passed localized `head` props to `BoardHeatmap` and structure `BarChart`s, and handled `a.observations === 0` cleanly in `HeatCard` delay mode and `MatrixChart` card visibility.
  - `web/tests/charts.test.tsx` -- fixed false-positive fractional reference assertion and added tests for duplicate-number safety, `MatrixChart` `<pattern>` fills, `pairIndex` decoding and descending ordering, cell-width guard, `LineChart` `formatUnit` tick-vs-table parity, `max-inline-size`, single `region` landmark, and collapsed heat-legend thresholds.
  - `web/tests/dashboard.test.tsx` -- strengthened weekday frequency/heatmap wiring assertions, added `window: 20` rolling-window render test, cycle-stage percent scaling assertion, and empty `pairMatrix` / `observations === 0` matrix-hiding tests.
- **Review findings breakdown (41 findings across 4 layers):**
  - **Patched (grouped entries: high 0, medium 7, low 8):** compact SVG `max-inline-size`; `MatrixChart` non-color SVG `<pattern>` fills and cell-width guard; `BarChart` fractional count reference ceiling + false-positive test + Dashboard band `formatUnit`; `LineChart` `formatUnit` tick/table unification + `reference` row + `tableOpen`; `a.observations === 0` handling in `HeatCard` delay mode and `MatrixChart`; `Dashboard` weekday and `window: 20` series wiring tests; `MatrixChart` `pairIndex` decoding and top-pairs ordering test; `ChartFrame` scoped `css.r` header alignment; `ChartFrame` `.chartTable` `role="group"`; collapsed tied heat-legend thresholds; `cooccurrence()` `a < b` guard; localized `head` props on `HeatCard` and structure charts; `Dashboard` cycle-stage percent test; `Dashboard` empty-`pairMatrix` test; `.chartScroll` `overflow-inline: auto`.
  - **Deferred (0 new; 1 carried):** `HeatCard` Delay Z interactive toggle & `dash.delayNote` coverage carried from Pass 1 (already recorded in frontmatter `deferred`, untouched).
  - **Rejected (14 findings — 6 low, 8 false):**
    - `BarChart` negative/`NaN` values, all-zero `percent` top tick, and scrollable label fit (`low`) — no caller passes negative/non-finite values; all-zero top tick is cosmetic; labels fit `viewBox`.
    - Missing interactive DOM tests, cache-schema `a3`, `initialWeekday`, and `dash-window-hint` (`low`) — carried from Pass 1 (`deferred` / rejected); `Dashboard` mounts once per page.
    - `XRay.tsx` pre-formatted `labels` (`low`) — untouched pre-existing view; `fmt.n` matches `formatUnit` on integers.
    - `pairIndex` parameter guard (`low`) — documented contract `0 <= a < b < size`; engine caller guarded.
    - `BarChart` negative values / negative reference (`low`) — no caller passes negative values; axis redesign out of scope.
    - Analysis cache schema `a3` verification (`low`, carried) — variant key includes the schema tag.
    - `BarChart` `NaN`/`Infinity`, `BarChart` `height <= 30`, `BoardHeatmap` `size <= 0`, `BoardHeatmap` `NaN`/`Infinity`, `MatrixChart` negative `topRows`, `MatrixChart` negative `size`/non-finite entry, `Dashboard` out-of-range `initialWeekday`, `dashboardData.ts` `windowFreq` sum `< drawCount / 2` (all `false`) — unreachable given pool rules, validated datasets, and caller invariants.
- **Follow-up review recommendation:** `false` (follow-up pass patched 0 `high` entries; patched grouped counts by verdict: `high: 0, medium: 7, low: 8`; work has converged).
- **Verification performed:**
  - `cd web && npm run typecheck && npx vitest run && npm run parity` — PASSED (`tsc --noEmit` clean, 19 test files / 526 tests passed, 59 parity pipelines match Python within tolerance).
  - `cd web && npm run build && npm run build:project-site` — PASSED (56 routes prerendered and verified for both `/` and `/p4lottery/`).
  - `python3 scripts/check_no_pii.py` — PASSED (no PII hits).
- **Residual risks:** The two existing `deferred` items remain (real-browser Light/Dark visual contrast check for heatmap/matrix cells and interactive client-DOM click test for the Delay Z toggle).

## Criteria from epics.md

As a player exploring a lottery's historical behavior,
I want crisp, theme-aware visual charts and a 2D spatial heatmap with keyboard-accessible data tables,
So that I can inspect distributions at a glance on desktop or mobile without heavy charting bundles or accessibility barriers.

**Acceptance Criteria:**
- **Given** completed `ANALYZE` output on `/<locale>/<game>/` (default `?view=dashboard`)
- **When** the Dashboard renders in Light or Dark mode (`AD-11`)
- **Then** it displays zero-dependency inline `<svg>` charts styled exclusively with `DESIGN.md` CSS custom properties and `tabular-nums` for frequency, 2D spatial board heatmap (`heatmap-low/mid/high`), sum histogram, cycle-stage progress, and co-occurrence matrix, plus interactive controls for Matrix-Era date cutoff (`eraScope: 'active'` default), weekday split, and rolling window (`20/50/100/All`)
- **And** chart primitives accept raw typed data series plus locale/unit metadata so `<svg>` ticks and the keyboard-accessible **`View Data Table`** toggle share a single `Intl` formatting path, with `role="img"`, `<title>`, `<desc>`, and colorblind-safe text/icon pairings.
