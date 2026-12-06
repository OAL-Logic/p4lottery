---
title: '3-step covering wheel lab: exact savings, step-3 honesty badge, recoverable errors'
type: feature
ticket: '2'
created: '2026-12-06'
status: done
baseline_revision: '7c2efa724534677c0b70c71e2800ea977b117879'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context: []
warnings: []
deferred:
  - summary: >-
      Several wheel-lab strings the view already used (unavailablePreset, keyGuarantee, recordSize, budgetNote) exist only in en-US, so de, es, fr and pt-BR fall back to English there.
    evidence: |-
      Reviewer grep of src/i18n/locales; those keys predate this change and the locales are partial by design with an en-US fallback.
    location: >-
      web/src/i18n/locales/{de,es,fr,pt-BR}.json
    severity: low
---

<intent-contract>

## Intent

**Traces:** R2

**Problem:** The Wheel Lab view (`web/src/ui/views/Wheels.tsx`) already walks Pick, Generate, Check with a "Draw another simulated result" button, but step 3 shows only a savings percentage (no exact amount), carries its honesty notice only in steps 1 and 2, lets a failing simulate call reject unhandled, and has no test for preset disabling, the recoverable `WHEEL_DESIGN_UNAVAILABLE` path or the displayed figures.

**Approach:** Extract the pure preset, design-lookup and savings logic into `wheelLab.ts`, show the exact saving in localized currency next to the percentage, render the non-dismissible honesty notice in step 3, handle build and simulate failures with localized messages, and cover it with tests on `br/mega-sena`, `br/lotofacil` and `us/powerball`.

</intent-contract>

## Implementation Notes

- Oneshot: the view, worker `WHEEL` op, loader and covering tables pre-existed (story 8.1 and earlier); this change closes the gaps against the ticket's verify line. Python engine untouched.
- Files: `web/src/ui/views/wheelLab.ts` (new: `wheelPresets`, `pickDesign`, `isDesignUnavailable`, `wheelComparison`), `web/src/ui/views/Wheels.tsx`, five `web/src/i18n/locales/*.json` (`wheels.savingsAmount`, `buildFailed`, `simulateFailed`), `web/tests/wheel-lab.test.tsx` (new, 23 tests). Step 3 figures live in the exported `WheelSummary` component so SSR tests can render them.
- Build errors other than `WHEEL_DESIGN_UNAVAILABLE` now show a localized message instead of `String(e)`.
- The view tests are SSR-only (no jsdom in the repo); click behavior is covered through the extracted pure functions and the existing RPC tests.

## Plan Change Log

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 7 findings — high 0, medium 0, low 7, false 0, maybe-false 0
- findings:
  - `[low]` `[patch]` build catch dropped the cause (e.g. "Budget buys no ticket.") — error text now appends the engine message to `wheels.buildFailed`.
  - `[low]` `[patch]` simulate failure rendered in the step 2 card and `error` survived selection changes — separate `simError` shown in step 3; both cleared in the reset effect.
  - `[low]` `[patch]` exact saving hidden for budget-reduced wheels — saving line now always shown, guarantee copy still only when it holds.
  - `[low]` `[patch]` cartesian attach compared unlike quantities (attached tickets vs a plain full wheel) — `wheelComparison` scales the full wheel by the attach factor; tested for cartesian, round-robin and plain.
  - `[low]` `[patch]` no test reached the step 3 UI — figures extracted into `WheelSummary`, rendered in SSR tests for the three archetypes, pt-BR, key numbers and budget-reduced.
  - `[low]` `[patch]` `simulate` body not re-indented — fixed.
  - `[low]` `[defer]` other-locale gaps for pre-existing wheel keys — see `deferred`.

## Auto Run Result

Status: built

- Summary: the Wheel Lab (Pick, Generate, Check, "Draw another simulated result") already existed. This change adds the exact saving in localized currency, a step-3 honesty badge, localized recoverable error handling for build and simulate, like-for-like savings for cartesian attachments, and tests for preset disabling, `WHEEL_DESIGN_UNAVAILABLE` and the step 3 figures on `br/mega-sena`, `br/lotofacil` and `us/powerball`.
- Files changed: `web/src/ui/views/Wheels.tsx`, `web/src/ui/views/wheelLab.ts` (new), `web/tests/wheel-lab.test.tsx` (new), five `web/src/i18n/locales/*.json`, this plan.
- Review: 6 patches applied (low), 1 deferred (low), 0 rejected.
- Follow-up review recommendation: false.
- Verification: `npx vitest run` 612 passed; `tsc --noEmit` clean; `scripts/check_no_pii.py` passed.
- Residual risks: the click path (Generate, simulate buttons) is not exercised in a DOM because the repo has no jsdom; it relies on the extracted pure functions and the existing RPC tests.

## Verification

**Commands:**
- `cd web && npx vitest run` -- expected: all pass
- `cd web && npx tsc --noEmit -p tsconfig.json` -- expected: no output
- `python3 scripts/check_no_pii.py` -- expected: passed
