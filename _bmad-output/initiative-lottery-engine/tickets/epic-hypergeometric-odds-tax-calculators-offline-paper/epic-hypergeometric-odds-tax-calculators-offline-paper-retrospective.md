---
epic: epic-hypergeometric-odds-tax-calculators-offline-paper
date: 2026-12-06
verdict: accepted-with-open-items
criteria: declared
headless: true
---

# Retrospective — Epic 9: Hypergeometric Odds/Tax Calculators, Offline Paper-Trade Vault & A4 Printable Slips

## Epic summary

- **Epic:** `epic-hypergeometric-odds-tax-calculators-offline-paper` ([epic-hypergeometric-odds-tax-calculators-offline-paper.md](epic-hypergeometric-odds-tax-calculators-offline-paper.md))
- **Tickets:** 4 total, 4 `done`, 0 `built`, 0 unfinished (`pending_tickets` is empty).

| Ref | Title | Status / State | Covers | Plan | Diff range |
|-----|-------|----------------|--------|------|------------|
| 9.1 | Interactive Hypergeometric Multi-Pick Odds/Cost Table, Formula Explainer & Jackpot Tax Calculator | `done` / `done` | R1 | [story-9.1-plan](tickets/story-interactive-hypergeometric-multi-pick-odds-cost-table-formul-plan.md) | `e59c3825d59e..76b4de2655cb` (commit `9d504c6`, merge `76b4de2`) |
| 9.2 | Zero-Money Paper-Trading Ledger & PII-Free Syndicate Split Sheet | `done` / `done` | R2 | [story-9.2-plan](tickets/story-zero-money-paper-trading-ledger-pii-free-syndicate-split-she-plan.md) | `76b4de2655cb..10546fb74e73` (commit `0a7876a`, merge `10546fb`) |
| 9.3 | Offline PWA Resilience, Safari 7-Day ITP Vault Portability & Plain-Paper A4 Cut-Out Printable Slips | `done` / `done` | R3, R4 | [story-9.3-plan](tickets/story-offline-pwa-resilience-safari-7-day-itp-vault-portability-pl-plan.md) | `10546fb74e73..ce963bbe726e` (commit `018ca5d`, merge `ce963bb`) |
| 9.4 | Cross-Archetype E2E Validation (Elena's Flow 3), WCAG 2.2 AA+ & Regulatory Compliance Gate | `done` / `done` | *(closing check)* | [story-9.4-plan](tickets/story-cross-archetype-e2e-validation-elena-s-flow-3-wcag-2-2-aa-re-plan.md) | `ce963bbe726e..e2f2faf17298` (commit `e2f2faf`, merged into `main` at `3b76615`; cut at `e2f2faf` to exclude interleaved Epic 10 and router commits `2aa5398..eca219b`) |

- **Whole-epic commits:** 4 implementation commits (`9d504c6`, `0a7876a`, `018ca5d`, `e2f2faf`) and 4 merge commits (`76b4de2`, `10546fb`, `ce963bb`, `3b76615`); `binary_revisions = 0`.
- **`tickets.py trace` summary:** `clean: true`. Declared IDs `R1`, `R2`, `R3`, `R4` are all covered (`uncovered_ids: []`, `dangling_covers: []`, `covers_drift: []`). All 4 plans are linked with `missing_ids: []` and `missing_context: []`. No `OKR` or `INV` declarations in this epic (legacy/clean).
- **Evidence inventory:**
  - **Available:** Epic file, `tickets.toml` entries (`tickets.py status` / `find` / `trace`), all 4 story plans with Review Triage Logs and Auto Run Results, full git history and `git_evidence.py` metrics for all 4 ranges, previous retrospective ([epic-verified-covering-wheel-lab-full-history-retrospective.md](../epic-verified-covering-wheel-lab-full-history/epic-verified-covering-wheel-lab-full-history-retrospective.md)), and live `vitest`, `parity`, `build`, and `check_no_pii.py` runs against `HEAD`.
  - **Missing / narrowed:**
    - No separate story files (`story_file: null` for all 4 tickets; requirements live in `tickets.toml` and the epic file).
    - No run folders (`<type>-*/`) or companions listed in the epic file.
    - No session logs available; process-lesson analysis from session transcripts is skipped.
    - `bmad-review` was not invoked as a separate sub-agent pass; diff-scope review lenses (adversarial, edge-case, verification-gap) were run inline over the 4 epic commits and consolidated with the per-story Review Triage Logs.
    - `npm run typecheck` and `npm run e2e` could not be re-executed in the main checkout because `web/node_modules` has not had `npm ci` run since `@playwright/test` and `axe-core` were added in 9.4 (zero type errors in `web/src/` or `web/tests/`; 9.4's Auto Run Result recorded `typecheck` exit 0 and `e2e` 60 passed / 2 skipped on `e2f2faf`).

## Findings

### Aggregate views

1. **Architecture delta — Python engine untouched; two narrow boundary exceptions introduced**
   - **Source:** `git show --stat 9d504c6 0a7876a 018ca5d e2f2faf -- engine/` (empty); `web/tests/site.test.tsx` (commit `9d504c6`); `web/src/storage/pii.ts` (commit `e2f2faf`); `web/src/storage/syndicate.ts` (commit `0a7876a`).
   - **Observation:** The Python engine (`engine/`) was untouched. Two narrow boundary exceptions were introduced in `web/`: (a) Story 9.1 widened `web/tests/site.test.tsx`'s "engine for types only" guard to allow two O(1) value imports (`taxEstimate`, `poolSizes`) in `Odds.tsx` (Story 9.2 avoided widening it further by keeping a 5-line `choose` in `storage/syndicate.ts`); (b) Story 9.4 exempted exact UUID-formatted `.id` fields from `scanPii` in `storage/pii.ts` after measuring a 17.1% false-positive rate on `crypto.randomUUID()` that caused ~43% of 3-preset Vault round-trips to fail.
   - **Disposition:** Accept as-is (propose ADRs for both exceptions so future agents understand the boundary). **Upstream lesson:** Record architectural guard exceptions as ADRs when they are introduced.

2. **Size growth — `web/src/ui/components.tsx` and `web/src/ui/ui.module.css` crossed 900 lines**
   - **Source:** `git_evidence.py` + `wc -l`:
     - `web/src/ui/components.tsx`: **917 lines** (+81 net in `018ca5d`, +2 net in `e2f2faf`; up from 834 lines in Epic 8).
     - `web/src/ui/ui.module.css`: **906 lines** (+43 net in `018ca5d`, +15 net in `e2f2faf`).
   - **Observation:** `components.tsx` has grown across consecutive epics (834 → 917 lines) and now holds `PrintSlips`, `GameSlips`, `PickGrid`, `Ball`, `RangeSlider`, and shared UI primitives. Neither file is a broken god-class yet, but both are approaching 1,000 lines.
   - **Disposition:** Defer (split `PrintSlips`/`GameSlips` out of `components.tsx` into a dedicated `print.tsx` module in a future refactor). **Upstream lesson:** Extract cohesive feature components into their own files rather than appending to `components.tsx`.

3. **Duplication map & pattern divergence — minor `choose` duplication and mixed i18n lookup in E2E**
   - **Source:** `web/src/storage/syndicate.ts` (5-line `choose`, commit `0a7876a`); `web/e2e/{flow3,print-offline-vault}.spec.ts` vs `web/e2e/{a11y,compliance}.spec.ts` (commit `e2f2faf`).
   - **Observation:** `syndicate.ts` intentionally duplicates a 5-line `choose` to respect the `site.test.tsx` engine-import boundary. In `web/e2e/`, `a11y.spec.ts` and `compliance.spec.ts` look up UI copy via `tr()`, whereas `flow3.spec.ts` and `print-offline-vault.spec.ts` hard-code ~20 English UI strings (pinned to `en-US`).
   - **Disposition:** Accept as-is for `syndicate.ts`; Defer for E2E `tr()` consistency (if copy changes break `flow3.spec.ts` or `print-offline-vault.spec.ts`, migrate them to `tr()`). **Upstream lesson:** None.

4. **Spec-to-implementation reconciliation — `R1`–`R4` and `Done when` met; two plan-scope deviations documented**
   - **Source:** `tickets.py trace` (`clean: true`); [story-9.1-plan](tickets/story-interactive-hypergeometric-multi-pick-odds-cost-table-formul-plan.md#L78); [story-9.4-plan](tickets/story-cross-archetype-e2e-validation-elena-s-flow-3-wcag-2-2-aa-re-plan.md#L96).
   - **Observation:** All four requirements (`R1`–`R4`) and all five `Done when` criteria are satisfied. The two deviations from plan Code Maps (`site.test.tsx` in 9.1 and `storage/pii.ts` in 9.4) were explicitly documented in Implementation Notes and Review Triage Logs.
   - **Disposition:** Accept as-is. **Upstream lesson:** None.

### Diff-scope review lenses (inline) & carried-forward review items

5. **Verification gap — real Safari/WebKit behaviors unverified (Chromium iPhone emulation only)**
   - **Source:** `web/playwright.config.ts` (commit `e2f2faf`); [story-9.3-plan](tickets/story-offline-pwa-resilience-safari-7-day-itp-vault-portability-pl-plan.md#L142); [story-9.4-plan](tickets/story-cross-archetype-e2e-validation-elena-s-flow-3-wcag-2-2-aa-re-plan.md#L93).
   - **Observation:** Mobile E2E runs on Chromium with iPhone 13 emulation. Real Safari/WebKit Blob download timing (40 s `revokeObjectURL` delay), 7-day ITP eviction, and Add-to-Home-Screen behavior remain unverified in a real WebKit engine.
   - **Disposition:** Defer (accepted residual risk; verify manually on iOS Safari before public launch). **Upstream lesson:** None.

6. **Verification gap — Lotomania ticket flows not exercised in E2E (no bundled draws)**
   - **Source:** `web/e2e/a11y.spec.ts`, `web/e2e/flow3.spec.ts` (commit `e2f2faf`); [story-9.4-plan](tickets/story-cross-archetype-e2e-validation-elena-s-flow-3-wcag-2-2-aa-re-plan.md#L109).
   - **Observation:** Populated X-Ray, Ever Won, Wheel, and Vault E2E flows run on Mega-Sena, Powerball, and Lotofácil; Lotomania is scanned only in its no-bundled-draws import state.
   - **Disposition:** Defer. **Upstream lesson:** None.

7. **Minor i18n label mismatch — `xray.print` still says "Print A4 slips" in `en-US`**
   - **Source:** [story-9.3-plan](tickets/story-offline-pwa-resilience-safari-7-day-itp-vault-portability-pl-plan.md#L97).
   - **Observation:** `en-US` now defaults to Letter paper size, while `xray.print` still labels the button "Print A4 slips".
   - **Disposition:** Defer (cosmetic copy polish). **Upstream lesson:** None.

## Behavior verification

Verification executed against `HEAD` (`3b76615`):

- `cd web && npx vitest run`: **27 test files passed, 774 tests passed** (including `odds-tax.test.tsx`, `ledger-syndicate.test.tsx`, `print-offline.test.tsx`, `storage.test.ts`, `pwa.test.ts`, `a11y.test.ts`, `site.test.tsx`, `parity.test.ts`).
- `cd web && npm run parity`: **63 pipelines match Python within tolerance (`<= 1e-9`)**.
- `cd web && npm run build`: **exit 0** — PWA v2.0.0 precache 24 entries (781.26 KiB), 56 routes prerendered (2.07 MB), `verify-dist` clean (including `checkServiceWorker` gate).
- `python3 scripts/check_no_pii.py`: **PASSED**.
- `cd web && npm run typecheck` & `npm run e2e`: Not re-run in this checkout because `web/node_modules` predates the `@playwright/test` and `axe-core` dev-dependency additions in 9.4 (`tsc` reported `TS2307` only for `@playwright/test` in `e2e/` and `playwright.config.ts`, with 0 errors in `src/` and `tests/`). Story 9.4's Auto Run Result recorded `npm run typecheck` exit 0 and `npm run e2e` **60 passed, 2 skipped** on `e2f2faf`.

## Previous-retro follow-through

From [epic-verified-covering-wheel-lab-full-history-retrospective.md](../epic-verified-covering-wheel-lab-full-history/epic-verified-covering-wheel-lab-full-history-retrospective.md):

1. **Add DOM or Playwright E2E smoke coverage for interactive web views** (Owner: QA / Dev (`web/`)) — **Landed.** Story 9.4 (`e2f2faf`, merged `3b76615`) added `web/playwright.config.ts` and `web/e2e/{flow3,a11y,compliance,print-offline-vault}.spec.ts` and wired `npm run e2e` into `.github/workflows/ci.yml` and `.github/workflows/web-pages.yml`.
2. **Track existing deferred-work entries** (Owner: Dev (`web/`): duplicate-tuple ingest guard in `build-covering-designs.mjs`, pluralized `everWon.datesToggle` and missing non-English wheel-lab keys, optional list windowing in `EverWon.tsx`) — **No evidence found of completion in Epic 9** (remains tracked in `_bmad-output/initiative-lottery-engine/deferred-work.md`; outside Epic 9 scope).

## Action items

No blocking `fix now` items were found. Proposed deferred / follow-up items (awaiting human prioritization):

1. **Extract `PrintSlips` / `GameSlips` out of `web/src/ui/components.tsx`** — Owner: Dev (`web/`). `components.tsx` reached 917 lines across Epics 8–9; splitting print components keeps shared primitives manageable (Finding #2).
2. **Manual iOS Safari verification before public launch** — Owner: QA / Maintainer. Verify Blob download, 7-day ITP notice, and Add-to-Home-Screen on real WebKit, and update `en-US` `xray.print` copy from "Print A4 slips" to reflect Letter default (Findings #5, #7).

## Decision records

- **Proposed (not written — headless run):**
  1. **Allow narrow O(1) engine value imports (`taxEstimate`, `poolSizes`) in UI views** — Source: [story-9.1-plan](tickets/story-interactive-hypergeometric-multi-pick-odds-cost-table-formul-plan.md#L78), commit `9d504c6`, governs `R1`. Documents why `web/tests/site.test.tsx` permits those two exact O(1) imports while keeping heavy engine math off the main thread. Proposed for human approval; no ADR file was written.
  2. **Exempt exact UUID-formatted `.id` fields from `scanPii` phone/CPF heuristics** — Source: [story-9.4-plan](tickets/story-cross-archetype-e2e-validation-elena-s-flow-3-wcag-2-2-aa-re-plan.md#L92), commit `e2f2faf`, governs `R2`/`R4`. Documents the measured 17.1% false-positive rate on `crypto.randomUUID()` and the narrow `.id` UUID exemption in `web/src/storage/pii.ts`. Proposed for human approval; no ADR file was written.

## Acceptance verdict

- **Verdict:** `accepted-with-open-items`
- **Criteria:** `declared` (from [epic-hypergeometric-odds-tax-calculators-offline-paper.md](epic-hypergeometric-odds-tax-calculators-offline-paper.md))
- **Evidence:**
  - Every story of this epic is `done` (4/4; `pending_tickets` empty).
  - Odds match the Python golden master within `1e-9` (`npm run parity`: 63/63 pipelines pass; `tests/odds-tax.test.tsx` pins log-gamma within `1e-9`).
  - A Vault export and import round-trip carries no PII (`tests/print-offline.test.tsx`, `tests/storage.test.ts`, `e2e/print-offline-vault.spec.ts`).
  - The cached app works offline (`npm run build` + `verify-dist` clean with 24 precache entries, `clientsClaim: true`, `warmPageCache`, and `e2e/print-offline-vault.spec.ts`).
  - `python3 scripts/check_no_pii.py` exits 0.
  - Boundaries honored: no money handling, accounts, ads, or operator links; Python `engine/` untouched.
  - Open items are low-severity deferred items and acknowledged residual risks (real Safari/WebKit testing, `components.tsx` size growth, two proposed ADRs).

## Open questions

1. Should the two proposed ADRs (`site.test.tsx` O(1) engine-import exception and `storage/pii.ts` UUID `.id` exemption) be written to `docs/adr/`?
2. Should `web/e2e/{flow3,print-offline-vault}.spec.ts` be migrated from hard-coded English strings to `tr()` for parity with `a11y.spec.ts` and `compliance.spec.ts`?

## Assumptions

- **Headless mode (`-H`):** Ran without interactive confirmations or team discussion.
- **Epic resolution:** Resolved `epic-hypergeometric-odds-tax-calculators-offline-paper` directly from the invocation argument to `_bmad-output/initiative-lottery-engine/tickets/epic-hypergeometric-odds-tax-calculators-offline-paper/`.
- **Story 9.4 range cut:** Cut 9.4's diff range at `e2f2faf` (`ce963bbe726e..e2f2faf17298`) rather than `HEAD` (`3b76615`) because unrelated Epic 10 and router commits (`2aa5398..eca219b`) landed on `main` before 9.4 merged.
- **Machine verdict:** Rendered `accepted-with-open-items` on the evidence alone with no human override.
- **Proposed items and ADRs:** All action items and candidate ADRs are proposed only; no code, ticket, status, or ADR file was written.
