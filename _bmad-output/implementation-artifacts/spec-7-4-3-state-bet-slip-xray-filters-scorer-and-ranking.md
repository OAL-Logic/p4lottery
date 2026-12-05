---
title: 'Story 7.4: Interactive 3-state bet-slip X-Ray, histogram-overlaid filter sliders and 4-pillar adherence scorer'
type: 'feature'
created: '2026-12-05'
status: 'ready-for-dev'
baseline_revision: '1eeb2df88cd1c7aaf833498dca445b25ffa7a8a2'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-7-context.md'
  - '{project-root}/DESIGN.md'
warnings: [oversized]
deferred: []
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
