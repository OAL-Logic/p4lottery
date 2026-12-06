---
title: 'Interactive Hypergeometric Multi-Pick Odds/Cost Table, Formula Explainer & Jackpot Tax Calculator'
type: feature
ticket: '1'
created: '2026-12-06'
status: done
baseline_revision: 'e59c3825d59e4c816bd3181293bf39b7ee630bc9'
route: full
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context: []
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Traces:** R1

**Problem:** `web/src/ui/views/Odds.tsx` already renders the odds table, but the tier table silently caps at 14 rows, the "How it's calculated" explainer is one generic line with no worked numbers, the tax maths lives untested inside the view (unclamped inputs, rates above 100% give negative payouts), and no test pins the odds table to log-gamma/golden values or to the localized currency output.

**Approach:** Keep the exact BigInt engine (`engine/odds.ts`). Move the tax maths to a pure, clamped `engine/tax.ts`, show every tier, make the explainer a worked breakdown of the selected pick size, and add engine and SSR view tests across Mega-Sena, Lotofacil, Powerball and Lotomania.

## Boundaries & Constraints

**Always:** Odds stay `BigInt`-exact; floats (`p`, `log10P`) derive from them. Money shows through `fmt.cur` (`Intl.NumberFormat`) and numbers in tabular type. All copy exists in the five locales (en-US, pt-BR, es, fr, de) and passes the hype/odds-improvement ban in `tests/site.test.tsx`. Core logic stays game-agnostic (`DrawRulesV1`). Keep CRLF/LF of each edited file as it is.

**Never:** Change the worker RPC, `tierOdds`/`oddsTable` signatures or the Python parity fixtures. No payment, operator links or accounts. Do not build the paper-trade ledger, Vault, print slips or offline work (stories 9.2-9.4). No new dependencies.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R1-1 | Odds vs golden | Mega-Sena, Lotofacil, Powerball (main+bonus), Lotomania fixtures | Each tier `ways`/`total` equals the fixture; `p` equals the log-gamma value within 1e-9 relative; tier `p` sum is 1 within 1e-12 | No error expected |
| R1-2 | All tiers shown | Lotomania 50 picks, Powerball 5 picks | The tier table has one row per tier in `row.tiers`, no cap | No error expected |
| R1-3 | Localized cost | pt-BR Mega-Sena, en-US Powerball | Cost cells hold `fmt.cur` text (`R$`/`$`), rows use tabular numerals | `fmt` falls back to plain text if `Intl` throws |
| R1-4 | Explainer | Selected pick size n | Open "How it's calculated" lists N, d, n for the main and each bonus pool plus `ways` of `total` for the jackpot | No error expected |
| R1-5 | Tax happy path | jackpot 100,000,000, cash 50%, federal 24%, state 0, 30 years, growth 5% | `cashNet` 38,000,000; `annuityNet` 76,000,000; first payment equals net jackpot x (1 / sum of 1.05^i, i<30) | No error expected |
| R1-6 | Tax edge input | rates sum above 100, negative, NaN, years 0 or fractional | Rates clamp to 0-100 and combined rate to 100, so no negative net; NaN and negatives become 0; years round to an integer of at least 1 | Returns finite numbers only |

</intent-contract>

## Code Map

- `web/src/engine/odds.ts` -- `tierOdds`, `oddsTable`, `poolSizes`; exact BigInt. Reuse, do not change.
- `web/src/engine/math.ts` -- `lnChoose` (log-gamma) for the test cross-check.
- `web/src/ui/views/Odds.tsx` -- view; `taxEstimate` and a `slice(0, 14)` tier cap live here; uses `useOdds` (`./hooks`), `useGame`, `tierKeyLabel`.
- `web/src/i18n/locales/{en-US,pt-BR,es,fr,de}.json` -- `odds.*` block (`formula`, `how`, tax labels).
- `web/src/engine/index.ts` -- barrel; add `export * from './tax';`.
- `web/tests/engine.test.ts`, `tests/ever-won.test.tsx` -- patterns: `loadFixture`/`fixtureDataset`/`publicJson` (`tests/helpers.ts`), `vi.mock('../src/ui/GameContext')` + `renderToString` + `createI18n`/`makeFormatter`.
- `web/tests/parity-core.ts` -- already compares `ways`/`total` to Python goldens; leave as is.

## Tasks & Acceptance

**Execution:**
- [x] `web/src/engine/tax.ts` -- add pure `taxEstimate({jackpot, cashShare, federal, state, years, growth})` returning `{cashNet, annuityNet, firstPaymentNet}`, same maths as today, with the R1-6 clamps -- testable, single source
- [x] `web/src/engine/index.ts` -- export `./tax`
- [x] `web/src/ui/views/Odds.tsx` -- import `taxEstimate` from the engine; remove the 14-row cap; replace the one-line explainer with a worked breakdown (per-pool N, d, n from `poolSizes`/`rules`, jackpot `ways` of `total` and `oneIn` from the selected row); add `data-testid` on the odds table, tier table, explainer and tax result; clamp numeric inputs to `>= 0`
- [x] `web/src/i18n/locales/*.json` -- update `odds.formula`; add `odds.formulaPool` and `odds.formulaJackpot` in all five locales (keep key parity)
- [x] `web/tests/odds-tax.test.tsx` -- cover R1-1 to R1-6 (engine and SSR view with mocked `useGame`/`useOdds`, en-US and pt-BR)

**Acceptance Criteria:**
- R1: WHEN the Odds view loads for a game, the system shall list one row per pick size from `minPick` to `maxPick` with exact combinations, cost and 1-in-N jackpot odds.
- R1: WHEN a pick size is selected, the system shall list every prize tier of that size with its 1-in-N odds and exact fraction.
- R1: WHEN costs render, the system shall format them with `Intl.NumberFormat` in the active locale and currency.
- R1: WHEN the explainer opens, the system shall show the hypergeometric formula with the real N, d and n of each pool and the jackpot count.
- R1: WHEN tax inputs change, the system shall show cash-net, annuity-net and first-payment-net, never negative and never `NaN`.

## Implementation Notes

- Added `web/src/engine/tax.ts` (pure, clamped `taxEstimate`; years capped at 1000), exported from `engine/index.ts`. Odds view imports it and `poolSizes` as value imports; `web/tests/site.test.tsx` "engine for types only" guard now allows exactly those two import lines (O(1) arithmetic). Outside the plan; flagged for the owner.
- Removed the 14-row tier cap; explainer lists main, bonus and categorical pools (categorical as N = values, d = 1, n = 1) plus the jackpot count; `odds.formula` rewritten and `odds.formulaPool`/`odds.formulaJackpot` added in five locales.
- Added `web/tests/odds-tax.test.tsx` (15 tests): golden `ways`/`total` for four archetypes, log-gamma `p` within 1e-9 relative, tier sum 1, tax cases, SSR view in en-US and pt-BR, Dia de Sorte explainer.

## Plan Change Log

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 5 findings — high 0, medium 1, low 4, false 0, maybe-false 0
- findings:
  - `[medium]` `[patch]` Explainer omits categorical pools, so `total` is not reproducible (Odds.tsx) — added one line per categorical pool reusing `odds.formulaPool`, plus a Dia de Sorte SSR test.
  - `[low]` `[reject]` site.test.tsx guard widened without the plan naming it — deliberate, two exact lines of O(1) arithmetic; the alternatives (duplicate `poolSizes`, change the RPC) are worse or out of scope. Recorded in Implementation Notes.
  - `[low]` `[reject]` R1-3 test checks `class="r"` only, not tabular numerals — `.table td.r` in `ui.module.css:450` sets `font-variant-numeric: tabular-nums`; test-only gap, fix adds a CSS-parsing test for negligible risk.
  - `[low]` `[reject]` Input clamp lets `Infinity` through (`1e999`) — `taxEstimate` maps it to 0 so output stays finite; needs a user to type an exponent over 308, and the fix adds a guard.
  - `[low]` `[reject]` Log-gamma test oracle supports one bonus pool only — the four tested games need no more; helper limit, not a product defect.

## Design Notes

Explainer example (Mega-Sena, 6 picks): `Main pool: N = 60, d = 6, n = 6` and `Jackpot: 1 of 50,063,860 combinations`. Pool N comes from `poolSizes(rules)` (latest matrix era), the same source `tierOdds` uses; do not recompute it from `mainPool.max` (the current inline `N` expression differs for eras). The tax maths stays arithmetic on user-entered rates; the copy keeps its "not tax advice" note. Keep the existing view structure rather than refactoring it.

## Verification

**Commands:**
- `cd web && npx vitest run tests/odds-tax.test.tsx tests/engine.test.ts tests/site.test.tsx tests/parity.test.ts` -- expected: all pass
- `cd web && npx tsc --noEmit -p tsconfig.json` -- expected: exit 0
- `cd web && npx vitest run` -- expected: full suite passes (report any pre-existing failure)
- `python3 scripts/check_no_pii.py` -- expected: exit 0

## Auto Run Result

Status: built

- Summary: The odds table, tier table and tax estimator already existed. This change moves the tax maths to a tested, clamped engine function, shows every prize tier, turns the explainer into a worked breakdown (main, bonus and categorical pools, jackpot count), and adds engine and SSR tests across Mega-Sena, Lotofacil, Powerball, Lotomania and Dia de Sorte.
- Files changed:
  - `web/src/engine/tax.ts` (new) -- pure clamped `taxEstimate`.
  - `web/src/engine/index.ts` -- exports `./tax`.
  - `web/src/ui/views/Odds.tsx` -- uses engine tax and `poolSizes`, no tier cap, worked explainer, test ids, non-negative inputs.
  - `web/src/i18n/locales/{en-US,pt-BR,es,fr,de}.json` -- `odds.formula`, `odds.formulaPool`, `odds.formulaJackpot`.
  - `web/tests/odds-tax.test.tsx` (new) -- 15 tests.
  - `web/tests/site.test.tsx` -- allow the two engine value imports.
- Review: 1 patch applied (medium: categorical pools in explainer), 0 deferred, 4 rejected as low (reasons in the triage log).
- Follow-up review recommended: false.
- Verification: `npx tsc --noEmit` exit 0; `npx vitest run` 25 files, 700 tests passed; `python3 scripts/check_no_pii.py` passed.
- Residual risks: Not exercised in a real browser (SSR tests only). The `site.test.tsx` guard exception needs owner confirmation.
