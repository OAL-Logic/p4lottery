---
ticket: 4
status: done
title: 'Story 7.4: Interactive 3-state bet-slip X-Ray, histogram-overlaid filter sliders and 4-pillar adherence scorer'
type: 'feature'
created: '2026-12-05'
baseline_revision: 'e3c0fb5eb5618dfdaa34449c907bceafe8a945e5'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/_bmad-output/initiative-lottery-engine/archive-v6/epic-7-context.md'
  - '{project-root}/DESIGN.md'
warnings: [oversized]
deferred:
  - summary: >-
      Thumb travel of the native range inputs is not pixel-aligned with the histogram bar centres.
    evidence: |-
      A native thumb travels width minus thumb size, while the svg plot is inset by the BarChart margin. Thumb at value v can sit a few px off bar v, worst at both ends. Needs a Light/Dark browser check, which this run has no harness for.
    location: >-
      web/src/ui/components.tsx (RangeSlider), web/src/ui/ui.module.css (.rangeStack)
    severity: low (unverified)
  - summary: >-
      The window keydown wiring for the `r` shortcut is not exercised by any test, only the isRecommendKey predicate and the SSR attribute.
    evidence: |-
      The project has no jsdom or mounted-component harness. Removing the listener or the ready guard would keep every test green. Close it together with the first mounted-component test the web client gets.
    location: >-
      web/src/ui/views/XRay.tsx (useEffect keydown listener)
    severity: medium (unverified)
---

<intent-contract>

## Intent

**Problem:** `web/src/ui/views/XRay.tsx` already has the 3-state `PickGrid`, p10–p90 `Recommended`, `GENERATE`, per-ticket `RANK` and the honesty notices. Four parts of Story 7.4 are missing:
- `RANK` only scores tickets one by one. It does not deduplicate or prune overlapping tickets, so it returns no diverse Top-N.
- Each filter uses two separate range inputs under a histogram, not one dual-thumb control laid over it.
- `Recommended` has no `r` shortcut.
- Nothing proves that the X-Ray surface works on three archetypes.

**Approach:** Add a pure, cooperative `diversifyRanked` step to `engine/rank.ts` behind an optional `diversity` param on `RANK`. The default `RANK` output stays unchanged. Add a `RangeSlider` primitive (histogram + two overlaid thumbs), the `r` shortcut, an oversampled candidate batch and a max-shared control to `XRay.tsx`.

## Boundaries & Constraints

**Always:**
- `RANK` without `diversity` returns exactly the `rankTicket` array, aligned by input index, with no extra field. Parity and `rpc.test.ts` stay green.
- With `diversity`, tickets are scored, deduplicated (same pools and attributes), then chosen greedily by score descending (ties by input index). A ticket is dropped when its main-pool overlap with a kept ticket is `>= maxShared` (same rule as Python `same_number_reduction`) or its Jaccard index is `>= maxJaccard`. Stop at `topN`. Each result carries `index` (source position).
- The engine takes `pools[0]` only for overlap. Dedup uses every pool. No `60`, `6` or 1-based assumption.
- `maxShared` is clamped in the UI to `fixedCount + 1`, so fixed anchors never collapse the set to one ticket. A hint shows when the clamp applies.
- The `r` key calls `Recommended` only when the key target is not an editable element, no modifier is held, `canRecommend` is true and an analysis exists.
- The honesty notice stays inside the generator and filter surface. Strings go in all 5 locales. Styles use tokens and logical properties only.
- `src/ui` imports no engine value (types only).

**Never:**
- No edit to `sprint-status.yaml`, no `git push`, no new CLI, no charting dependency.
- No prediction language. The score never claims a better draw chance.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Duplicates | same ticket twice (pools equal) | one kept | none |
| Max shared | `maxShared 4`, k=6, overlap 4 | later ticket dropped; overlap 3 kept | none |
| Python parity | equal scores, input order | kept list equals Python `same_number_reduction` output for the same list | none |
| Jaccard | `maxJaccard 0.5` | pair with index `>= 0.5` pruned | none |
| Top-N | `topN 3`, 10 diverse tickets | 3 best by score | none |
| Wrong size | pickCount ≠ drawCount | `applicable false`; still deduplicated, input order | warning text |
| Fixed clamp | fixed 14, k=15 (Lotofácil), user `maxShared 5` | effective `15`, hint shown | none |
| All pruned | strict filters, no candidate | calm empty state with `Reset filters` | none |
| `r` key | target is `<input>`, or `ctrl` held | ignored | none |
| `r` key | target is the grid, `canRecommend` | bounds set to p10–p90 | none |

</intent-contract>

## Code Map

- `web/src/engine/rank.ts` -- `rankTicket`, `rankTicketsSteps`, `RankResult`; add `diversifyRanked`, `DiversityParams`, `ticketKey`.
- `web/src/engine/index.ts` -- re-exports engine API for the host.
- `web/src/worker/protocol.ts` -- `ParamsMap.RANK`, `ResultMap.RANK`; add optional `diversity`.
- `web/src/worker/host.ts:~118` -- `RANK` case calls `coop(rankTicketsSteps(...))`; apply `diversifyRanked` after scoring when `diversity` is set.
- `web/src/ui/views/XRay.tsx` -- `generate`, filters card, `recommend`; own the batch flow, `r` key, max-shared control.
- `web/src/ui/components.tsx` -- `BarChart` (band in bar units), `PickGrid`, `HonestyNotice`; add `RangeSlider`, `isRecommendKey`.
- `web/src/ui/ui.module.css` -- add `.rangeStack`, `.rangeInput` (overlay thumbs).
- `web/src/i18n/locales/*.json` -- `xray.*` keys.
- `engine/modules/ticket_optimizer.py` -- read-only: `same_number_reduction` (`shared >= max_shared`, greedy, input order).
- `web/tests/rpc.test.ts`, `web/tests/helpers.ts` -- host harness and fixtures (`ARCHETYPES`).

## Tasks & Acceptance

**Execution:**
- `web/src/engine/rank.ts` -- add `diversifyRanked` (cooperative generator) with dedup, greedy overlap/Jaccard pruning and `topN` -- Top-N AC.
- `web/src/engine/index.ts` -- export the new symbols.
- `web/src/worker/protocol.ts`, `web/src/worker/host.ts` -- optional `diversity` on `RANK`; result entries gain `index` only in that mode -- RANK flow AC.
- `web/src/ui/components.tsx`, `web/src/ui/ui.module.css` -- `RangeSlider` (histogram under two overlaid thumbs, recommended band marks) and `isRecommendKey` -- slider and shortcut AC.
- `web/src/ui/views/XRay.tsx` -- use `RangeSlider`; window `keydown` for `r`; oversample candidates (`count * 5`, max 200), call `RANK` with `diversity`; max-shared input with clamp hint; show kept tickets in rank order -- UI AC.
- `web/src/i18n/locales/{en-US,pt-BR,es,fr,de}.json` -- new `xray.*` keys -- localisation.
- `web/tests/xray.test.tsx` -- new: engine diversity cases on 6/60, 15/25, 5/69+1/26; host `RANK` with and without `diversity`; Python cross-check list; `isRecommendKey`; SSR of `?view=xray` for honesty notice, `aria-keyshortcuts`, `RangeSlider` thumbs, 3-state grid labels and bonus pool -- I/O matrix.
- `CHANGELOG.md` -- `[Unreleased]` entry as a short vertical list.

**Acceptance Criteria:**
- Given a loaded game, when the user opens `?view=xray` and presses `Space` or `Enter` on a ball, then it cycles `VAR`, `FIX`, `EXC`, and bonus pools and `00–99` pools use the same control.
- Given the filter card, when the user presses `r` outside an input, or clicks `Recommended`, then each slider snaps to its p10–p90 band.
- Given `Generate`, when candidates exist, then the X-Ray shows a diverse Top-N with the 4-pillar score, `reasons[]`, `warnings[]` and the equal-probability notice.
- Given `tsc`, `vitest`, `npm run parity`, `npm run build`, `npm run build:project-site` and `python3 scripts/check_no_pii.py`, then all pass.

## Spec Change Log

## Review Triage Log

### 2026-12-05 — Review pass
- verdicts: 29 findings — high 0, medium 4, low 22, false 3, maybe-false 0
- findings:
  - `[low]` `reject` Blind: thumbs misalign when the chart scrolls (n > 30 bins) — scroll mode needs more than 30 bins; `intHist` has k+1 bins and `hist` a fixed small `nb`, so no supported archetype reaches it, and the fix adds layout complexity.
  - `[low]` `defer` Blind: thumb scale differs from bar scale — real but cosmetic, needs a browser to fix and verify; deferred as unverified.
  - `[low]` `patch` Blind: `BAR_CHART_BOTTOM` duplicates the BarChart `b` margin — fixed: one shared `BAR_CHART_MARGIN` constant.
  - `[low]` `patch` Blind: touch targets below 24px, WebKit and Firefox thumbs differ — fixed: both thumbs are 24px. The forced-colors and track-click remarks are rejected as out of proportion.
  - `[low]` `reject` Blind: no validation of `maxShared`/`maxJaccard`, no shortfall message — UI clamps `maxShared` to [1, k]; the "Showing X of Y after removing duplicates and heavy overlap" note already explains a short list.
  - `[false]` `reject` Blind: dedup and overlap use different identities — the spec fixes this: overlap uses `pools[0]` only (same as Python `same_number_reduction`), dedup uses every pool. The `ranks` length remark is a typed internal contract.
  - `[low]` `reject` Blind: RANK result union forces a cast — the fix changes the public message protocol; the cast is local and covered by a test.
  - `[low]` `patch` Blind: ref assigned in render, redundant `Math.max`, stale `maxSharedInput` — fixed the `Math.max` expression and the stale clamp; the ref pattern is rejected (standard latest-callback ref, no concurrent-render hazard here).
  - `[low]` `patch` Blind: `r` shortcut scope and hint — fixed: hint only shows when an analysis exists. `e.repeat`, `e.code` and band-vs-repeats remarks rejected as cosmetic.
  - `[medium]` `patch` Blind: tests only cover SSR and pure functions — fixed by adding `clampRange` and `runGenerate` with unit tests. Listener wiring stays deferred (no jsdom).
  - `[false]` `reject` Blind: locale terminology inconsistent — existing locale files already mix "Tipp"/"Schein" (de) and "billet"/"ticket" (fr).
  - `[low]` `reject` Blind: CHANGELOG category, EXPERIENCE.md/DESIGN.md, user guide not updated — nit; spec scope lists the CHANGELOG entry only.
  - `[low]` `patch` Edge: `isRecommendKey` throws when `e.key` is undefined (autofill) — fixed with a `typeof` guard and a test.
  - `[low]` `reject` Edge: RANK failure after GENERATE leaves no tickets — the error is shown through `msg`; a worker failure is rare and the old code lost ranks in the same way.
  - `[low]` `reject` Edge: cancelled RANK leaves stale tickets beside new survive note — cancel is a user choice and the next Generate replaces the view.
  - `[low]` `patch` Edge: `maxSharedInput` not re-clamped after pickCount change — fixed: `wantedShared` clamps to [1, pickCount].
  - `[low]` `reject` Edge: clearing the max-shared field snaps to 1 — same behaviour as the existing `count` input.
  - `[low]` `reject` Edge: NaN or non-positive diversity params — only the typed UI calls it, with clamped values.
  - `[low]` `reject` Edge: NaN score breaks sort order — `rankTicket` returns finite scores; the fix adds guards for an unreachable state.
  - `[low]` `reject` Edge: highlight maths for bin width below 1 — affects only bar highlight at the selection edge, cosmetic.
  - `[low]` `defer` Edge: thumb travel versus plot area — same root cause as the Blind scale finding.
  - `[low]` `patch` Edge: BAR_CHART_BOTTOM duplicate and scroll mode — shared margin constant added; scroll part rejected as unreachable.
  - `[false]` `reject` Edge: chart description now reports the recommended band — the spec requires the histogram to mark the recommended band; the selection shows in the readout and the bar highlight.
  - `[low]` `reject` Edge: raw px values in CSS — existing stylesheet already uses px for control geometry.
  - `[medium]` `patch` Verification gap: `generate` orchestration never runs in a test — fixed: extracted `runGenerate`, tested with a stub rpc (count cap, RANK params, index mapping with reordered stub, empty branch).
  - `[medium]` `patch` Verification gap: `RangeSlider` clamping untested — fixed: extracted `clampRange` with boundary and exhaustive tests.
  - `[medium]` `defer` Verification gap: `r` keydown wiring untested — no mounted-component harness in the project; deferred with the predicate and SSR tests kept.
  - `[low]` `reject` Other: `shown` not cleared when generate throws — error shown via `msg`; same rare path as the RANK failure.
  - `[low]` `reject` Other: Python cross-check list hard-coded — the lists came from running `same_number_reduction` on the same input; regeneration needs a Python runner inside vitest.

### 2026-12-05 — Review pass
- verdicts: 33 findings — high 0, medium 18, low 14, false 1, maybe-false 0
- findings:
  - `[medium]` `[patch]` Blind: Scrolled `RangeSlider` detaches thumbs from histogram on Lotofácil (92 bins) and Lotomania (172 bins) `AC` filters — prior pass erroneously claimed no archetype exceeds 30 bins; fixed by applying `minInlineSize: vbWidth` to `.chartOverlay` in `ChartFrame`'s `scroll` branch (`web/src/ui/components.tsx`).
  - `[low]` `[patch]` Blind: `RangeSlider` thumbs run opposite to the histogram in RTL layouts — `BarChart` plots `lo..hi` left-to-right while native range inputs flip under `dir="rtl"`; fixed by adding `dir="ltr"` to `.rangeStack` (`web/src/ui/components.tsx`).
  - `[medium]` `[patch]` Blind: 24px `RangeSlider` thumbs overlap and occlude `BarChart` x-axis tick labels — at `height=90` and `b=22`, 24px thumbs spanned `y=56..80` over labels at `y=73..82`; fixed with `BAR_CHART_OVERLAY_B = 34` and default `height = 102` (`web/src/ui/components.tsx`).
  - `[low]` `[patch]` Blind: Off-by-one bar highlighting and clipped upper recommended band on continuous histograms — `h.lo + i*w + w - 1 >= bnd[0]` omitted top integers on fractional bin widths and `band` omitted `+ 1` on continuous histograms; fixed with `h.lo + (i + 1) * w > bnd[0]` and `(rec[1] + 1 - h.lo) / w` (`web/src/ui/views/XRay.tsx`).
  - `[medium]` `[patch]` Blind: Recommended p10–p90 band rendered when history is too short (`observations === 0` or `repeats` with `< 2` draws) — `percentile([], p)` returns `NaN`, producing `NaN` SVG band coordinates and `<desc>`; fixed by omitting `band` and falling back to neutral `desc` when `p10`/`p90` is non-finite (`web/src/ui/views/XRay.tsx`). When `!canRecommend` with valid history, the empirical p10–p90 band still belongs to the plotted historical draw histogram.
  - `[low]` `[patch]` Blind: `effectiveMaxShared` can exceed `pickCount` when user fixes more than `pickCount` numbers — fixed by passing `Math.min(fixedCount, pickCount)` to `effectiveMaxShared` (`web/src/ui/views/XRay.tsx`); `pools[0]`-only overlap on multi-pool games matches `<intent-contract>`.
  - `[medium]` `[patch]` Blind: Out-of-order race when a second empty `GENERATE` skips `RANK` while an earlier `RANK` is in flight, plus missing `'SUPERSEDED'` error ignore — fixed with a monotonic `genSeqRef` guard and ignoring `'SUPERSEDED'` alongside `'CANCELLED'` (`web/src/ui/views/XRay.tsx`); button stays enabled so `LATEST_WINS` re-triggering works.
  - `[low]` `[patch]` Blind: Global `r` keydown handler lacked `defaultPrevented`, `isComposing`, and open `<dialog>` guards — fixed in `XRay.tsx`'s `onKey` listener (`web/src/ui/views/XRay.tsx`); uppercase `"Press R"` keycap typography and rejecting `shiftKey` remain intentional per `<intent-contract>`.
  - `[medium]` `[patch]` Blind: `clampRange` did not guard non-finite values and `RangeSlider` / `XRay` did not clamp stale `bounds` to `[lo, hi]` on domain changes — fixed by guarding `Number.isFinite(v)` in `clampRange`, clamping `value` and emitted input values to `[lo, hi]` in `RangeSlider`, and clamping `bnd` to `[lo, hi]` in `XRay.tsx` (`web/src/ui/components.tsx`, `web/src/ui/views/XRay.tsx`).
  - `[low]` `[patch]` Blind: `ticketKey` joined attributes with `;` and `=` without escaping delimiters — fixed by serializing sorted `[key, value]` entries with `JSON.stringify` (`web/src/engine/rank.ts`); `ranks.length` is carried from the prior pass and dedup-before-sort holds under the documented contract (`ranks[i]` describes `tickets[i]`).
  - `[low]` `[reject]` Blind: `RangeSlider` omits `Shift + Arrow` coarse stepping from `EXPERIENCE.md` — native `<input type="range">` already provides `PageUp`/`PageDown`/`Home`/`End` coarse stepping, and adding a custom keydown handler adds branching complexity beyond `<intent-contract>`.
  - `[medium]` `[patch]` Blind: `Mirror` updated `g.tickets` without updating local `shown`, desynchronizing displayed X-Ray cards from saved/shared/printed tickets and `#v1=` URL imports — fixed by removing duplicated `shown.tickets`, rendering `g.tickets` directly, and updating `ranks`/`candidates` in `Mirror` (`web/src/ui/views/XRay.tsx`).
  - `[medium]` `[patch]` Blind: Missing test coverage for `br-lotomania` `diversifyRanked`, empty `RANK` with `diversity`, `maxShared` SSR, and direct `RangeSlider` SSR — fixed by adding those tests in `web/tests/xray.test.tsx`.
  - `[medium]` `[patch]` Edge: `XRay.tsx:233-250` emits `NaN` SVG band coordinates and `<desc>` when analysis has 0 observations or 1 observation (`repeats`) — fixed by checking `Number.isFinite(p10) && Number.isFinite(p90)` before emitting `band` and `chart.band` `<desc>` (`web/src/ui/views/XRay.tsx`) and tested in `web/tests/xray.test.tsx`.
  - `[medium]` `[patch]` Edge: `XRay.tsx:108-115` enables `r` shortcut and `Recommended` when `a.observations === 0`, setting `[NaN, NaN]` bounds — fixed by requiring `a.observations > 0` in `recommend`, `recommendRef.current.ready`, and the `Recommended` button `disabled` prop (`web/src/ui/views/XRay.tsx`).
  - `[low]` `[patch]` Edge: `XRay.tsx:234` omits matching bar highlight on fractional bin width `w` when `bnd[0]` equals a bin's top integer — fixed with `h.lo + (i + 1) * w > bnd[0] && h.lo + i * w <= bnd[1]` (`web/src/ui/views/XRay.tsx`).
  - `[medium]` `[patch]` Edge: `components.tsx:155-158` leaves `.chartOverlay` viewport-wide when `BarChart` scrolls (`n > 30` on Lotofácil/Lotomania `AC`) — fixed by setting `minInlineSize: vbWidth` on `.chartOverlay` (`web/src/ui/components.tsx`).
  - `[medium]` `[patch]` Edge: `XRay.tsx:50-54` allows an earlier in-flight `RANK` to overwrite a subsequent empty `GENERATE` — fixed with `genSeqRef` sequence check in `generate` (`web/src/ui/views/XRay.tsx`).
  - `[medium]` `[patch]` Edge: `XRay.tsx:21-24` high-density multi-pick (Lotofácil 20/25) or exclusions make `2 * pickCount - availablePool >= sharedLimit`, collapsing default output to 1 ticket — fixed by raising default `maxShared` above the pigeonhole floor `2 * pickCount - avail + 1` clamped to `[1, pickCount]` (`web/src/ui/views/XRay.tsx`).
  - `[low]` `[patch]` Edge: `XRay.tsx:90-93` displays an impossible clamp limit exceeding `pickCount` when user fixes more than `pickCount` numbers — fixed by passing `Math.min(fixedCount, pickCount)` to `effectiveMaxShared` (`web/src/ui/views/XRay.tsx`).
  - `[low]` `[patch]` Edge: `XRay.tsx:77-84` leaves `maxSharedInput`, `result`, `ranks`, `candidates`, `bounds`, and `enabled` unreset if `rules.slug` changes while mounted — fixed by resetting them in the existing `rules.slug` `useEffect` (`web/src/ui/views/XRay.tsx`).
  - `[medium]` `[patch]` Edge: `components.tsx:300-375` leaves `RangeSlider` `aria-valuetext` and emitted `onChange` unclamped when `value` starts outside `[lo, hi]` or `clampRange` gets `NaN` — fixed in `clampRange` and `RangeSlider` (`web/src/ui/components.tsx`) and tested in `web/tests/xray.test.tsx`.
  - `[false]` `[reject]` Edge: `rank.ts:165-190` `ranks.length < tickets.length` — carried: `ranks[i]` matching `tickets[i]` is a documented typed internal contract and `host.ts` always produces equal-length arrays.
  - `[low]` `[reject]` Edge: `rank.ts:165-170` `NaN` score breaks sort order — carried: `rankTicket` returns finite scores; guarding adds complexity for an unreachable state.
  - `[low]` `[reject]` Edge: `rank.ts:183` `NaN` `maxShared` or `maxJaccard` — carried: only the typed UI calls it with clamped values.
  - `[low]` `[patch]` Edge: `rank.ts:135-141` `ticketKey` delimiter collision when string attributes contain `=` or `;` — fixed with `JSON.stringify` on sorted `[key, value]` entries (`web/src/engine/rank.ts`) and tested in `web/tests/xray.test.tsx`.
  - `[low]` `[patch]` Edge: `XRay.tsx:275` stores fractional `maxShared` when user types e.g. `3.5` — fixed with `Math.trunc(Number(e.target.value)) || 1` (`web/src/ui/views/XRay.tsx`).
  - `[medium]` `[patch]` Verification gap: Shaded p10–p90 band and `<desc>` on `XRay` filter histograms unverified — fixed by adding SSR assertions for `class="band"`, `class="bandEdge"`, and formatted `p10–p90 band` `<desc>` across all 4 archetypes in `web/tests/xray.test.tsx`.
  - `[medium]` `[patch]` Verification gap: `RangeSlider` thumb bounds, `aria-valuetext`, and right-half stacking (`minOnTop`/`rangeTop`) had no test — fixed by adding `describe('RangeSlider SSR', ...)` covering left-half, right-half `rangeTop`, `aria-valuetext`, `dir="ltr"`, `highlight`, out-of-range clamping, and scrolled `.chartOverlay` width in `web/tests/xray.test.tsx`.
  - `[medium]` `[patch]` Verification gap: `XRay` max-shared input, default value, and `#xray-maxshared-help` unverified in SSR — fixed by adding SSR assertions for the max-shared input attributes and `#xray-maxshared-help` across all 4 archetypes in `web/tests/xray.test.tsx`.
  - `[medium]` `[patch]` Verification gap: Non-English locale bundles (`pt-BR`, `es`, `fr`, `de`) for the 7 new `xray.*` keys unverified against missing translations — fixed by adding `describe('X-Ray i18n keys across all 5 locales', ...)` inspecting `RESOURCES[loc].translation.xray` directly in `web/tests/xray.test.tsx`.
  - `[medium]` `[patch]` Other: `ChartFrame` scroll mode + `.chartOverlay` detaches thumbs from wide scrolled SVG (Lotofácil/Lotomania `AC`) — fixed by setting `minInlineSize: vbWidth` on `.chartOverlay` (`web/src/ui/components.tsx`).
  - `[low]` `[patch]` Other: `XRay.tsx:234` selected-bin highlighting off-by-one for fractional bin width `w` — fixed with `h.lo + (i + 1) * w > bnd[0] && h.lo + i * w <= bnd[1]` (`web/src/ui/views/XRay.tsx`).

## Design Notes

Python `same_number_reduction` is greedy in input order over the flattened ticket. The web version first sorts by score, so the best tickets win the overlap contest, and compares the main pool only because bonus pools are small and independent. With equal scores and one pool the two outputs are identical; the Python cross-check test fixes that.

The client has no jsdom. A real click and key test stays out of scope; the key rule lives in the pure helper `isRecommendKey`, and the SSR tests check markup.

## Verification

**Commands:**
- `cd web && npm run typecheck && npx vitest run && npm run parity` -- expected: all pass
- `cd web && npm run build && npm run build:project-site` -- expected: success, 56 routes
- `python3 scripts/check_no_pii.py` -- expected: no hits

**Manual checks (if no CLI):**
- Light and Dark view of `?view=xray` was not done: no browser harness. Recorded as an unverified risk.

## Auto Run Result

Status: done

### Summary of Implemented Change
Follow-up review pass on Story 7.4 (`diversifyRanked`, optional `diversity` on `RANK`, dual-thumb `RangeSlider` overlaid on empirical histograms, `r` shortcut for `Recommended`, oversampled candidate generation with `maxShared` control and fixed-anchor clamp). Patched all verified visual, state-sync, short-history `NaN`, async race, high-density default, and verification-gap findings while keeping the public worker protocol and engine contracts intact.

### Files Changed (since `e3c0fb5eb5618dfdaa34449c907bceafe8a945e5`)
- `web/src/engine/rank.ts` — Added `diversifyRanked`, `DiversityParams`, `DiverseRank`, and collision-safe `ticketKey` (`JSON.stringify` for sorted attributes).
- `web/src/worker/protocol.ts` — Added optional `diversity` on `ParamsMap['RANK']` and `DiverseRank[]` union on `ResultMap['RANK']`.
- `web/src/worker/host.ts` — Wired optional cooperative `diversifyRanked` after `rankTicketsSteps` in `RANK`.
- `web/src/ui/components.tsx` — Added `RangeSlider`, `clampRange` (with finite guard and `[lo, hi]` clamping), `isRecommendKey`, `ChartFrame` `overlay` slot (preserving `minInlineSize: vbWidth` in scroll mode), `BAR_CHART_OVERLAY_B` clearance for 24px thumbs, and `dir="ltr"` on `.rangeStack`.
- `web/src/ui/ui.module.css` — Added `.chartOverlay`, `.rangeStack`, `.rangeInput`, and `.rangeTop` styles using design tokens and CSS Logical Properties.
- `web/src/ui/views/XRay.tsx` — Replaced separate sliders with `RangeSlider`, added `r` shortcut with IME/modal guards and `observations > 0` check, added oversampled `runGenerate` with monotonic sequence guard and `'SUPERSEDED'` handling, added `maxShared` input with integer truncation, pigeonhole-safe default, and fixed-anchor clamp, fixed continuous-histogram highlight/band edge math and short-history `NaN` guards, and unified ticket card rendering on `g.tickets` so `Mirror` and URL-pack imports stay in sync.
- `web/src/i18n/locales/{de,en-US,es,fr,pt-BR}.json` — Added the 7 `xray.*` keys across all 5 launch locales.
- `web/tests/xray.test.tsx` — Added unit, parity cross-check, 4-archetype engine/SSR, host `RANK`, `RangeSlider` SSR, short-history SSR, and 5-locale bundle tests.
- `CHANGELOG.md` — Recorded Story 7.4 under `[Unreleased]`.

### Review Findings Breakdown (Follow-up Pass)
- **Total reported:** 33 findings across Blind Hunter (13), Edge Case Hunter (14), and Verification Gap Reviewer (4 gaps + 2 other), plus descriptive Intent Alignment Audit.
- **Patches applied (29 findings / 18 distinct root-cause entries — high 0, medium 11, low 7):**
  - `medium` (11 entries): scrolled `.chartOverlay` width on >30-bin histograms (Lotofácil/Lotomania `AC`); 24px thumb overlap over x-axis tick labels (`BAR_CHART_OVERLAY_B = 34`, `height = 102`); `NaN` p10–p90 bands & `r` shortcut on 0/1-observation history; out-of-order `generate` race + `'SUPERSEDED'` handling; `RangeSlider` / `XRay` `[lo, hi]` clamping & `NaN` guard; `Mirror` & URL-pack ticket card desync (`g.tickets` single source of truth); high-density multi-pick pigeonhole collapse on default `maxShared` (Lotofácil 20/25); plus all 4 Verification Gaps (p10–p90 band & `<desc>` SSR, direct `RangeSlider` SSR, `maxShared` input & help SSR, and 5-locale bundle presence/placeholder tests).
  - `low` (7 entries): RTL `dir="ltr"` on `.rangeStack`; continuous histogram `selected` and upper `band` edge math; `fixedCount > pickCount` clamp cap; `defaultPrevented`/`isComposing`/open `<dialog>` guards on `r` keydown; `ticketKey` attribute delimiter escaping; `rules.slug` reset for new state; and fractional `maxShared` truncation.
- **Items deferred (0 new):** Existing 2 deferred items in frontmatter preserved unchanged (pixel-level thumb-to-bar-centre alignment and mounted `window` `keydown` listener wiring).
- **Rejected findings (4):**
  - `[low]` Blind: `RangeSlider` `Shift + Arrow` coarse stepping — native `<input type="range">` already provides `PageUp`/`PageDown`/`Home`/`End`, and a custom key handler adds branching complexity beyond `<intent-contract>`.
  - `[false]` Edge: `ranks.length < tickets.length` — carried from prior pass (`ranks[i]` matching `tickets[i]` is a typed internal contract satisfied by `host.ts`).
  - `[low]` Edge: `NaN` score sort order — carried from prior pass (`rankTicket` returns finite scores).
  - `[low]` Edge: `NaN` `maxShared`/`maxJaccard` — carried from prior pass (clamped typed UI callers only).

### Follow-up Review Recommendation
- `followup_review_recommended: false` (follow-up pass patched 0 `high`, 11 `medium`, 7 `low` entries; converged).

### Verification Performed
- `cd web && npm run typecheck && npx vitest run && npm run parity` — PASSED (`tsc --noEmit` 0 errors; 20 test files, 583 tests passed; 59 parity pipelines match Python within tolerance).
- `cd web && npm run build && npm run build:project-site` — PASSED (`verify-dist`: 56 routes, 2.05 MB at `/` and 56 routes, 2.06 MB at `/p4lottery/`).
- `python3 scripts/check_no_pii.py` — PASSED (0 PII hits).

### Residual Risks
- Light/Dark visual alignment of native range thumb centres against histogram bar centres and live mounted `window` `keydown` listener behavior remain unverified in a real browser (no browser or jsdom harness in this workspace; tracked in existing deferred entries).

## Criteria from epics.md

As a player shaping a ticket set transparently,
I want a 3-state pick grid (`Variable / Fixed / Excluded`), empirical histogram filter sliders with a 1-click Recommended band, and a 4-pillar ticket X-Ray with inline equal-probability honesty,
So that I can explore play styles and inspect per-ticket rationales without ever being misled about winning odds.

**Acceptance Criteria:**
- **Given** a user navigates to `/<locale>/<game>/?view=xray` (`AD-5`)
- **When** they tap or press `Space`/`Enter` on balls in the roving-`tabindex` pick grid (with arrow-key navigation)
- **Then** each ball cycles `{components.pick-cell-variable}` (`VAR`) → `{components.pick-cell-fixed}` (`FIX`) → `{components.pick-cell-excluded}` (`EXC`) across main and bonus pools (`{components.pick-cell-bonus}`), supporting `00–99` Lotomania (+ mirror-ticket hook) and Dia de Sorte categorical chips
- **And** dual-thumb `{components.filter-histogram-slider}` controls overlay empirical `AD-11` SVG histograms (Sum, Odd/Even, AC Value, Consecutives, Prior-Draw Repeats) with a 1-click **`Recommended`** (`r` shortcut) button snapping to `{colors.chart-band-p10-p90}`
- **And** generating/scoring (`GENERATE`/`RANK` with latest-wins superseding per `AD-2`) outputs `{components.ticket-xray-card}` with `{components.specimen-ball}` (`ODD`/`EVN`), 4-pillar adherence score (`cycle 30%`, `repetition 25%`, `delay 20%`, `structure 25%`), per-ticket `reasons[]`/`warnings[]`, a calm empty-state recovery action if strict filters prune all candidates, and a non-dismissible inline `{components.honesty-badge}` inside the interactive control surface stating that every combination has identical draw probability (`AD-8`)
- **And** the `RANK` flow scores a candidate batch, deduplicates identical combinations, and applies Jaccard diversity / maximum-overlap pruning (aligned with `p4lottery`'s `same_number_reduction`) to return a diverse Top-N ticket set.
