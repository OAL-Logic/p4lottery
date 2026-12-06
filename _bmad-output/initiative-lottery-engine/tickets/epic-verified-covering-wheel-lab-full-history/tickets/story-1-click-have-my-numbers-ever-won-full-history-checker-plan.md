---
title: 'Full-history checker: per-tier draw dates in the golden master, archetype goldens, 1-click scan'
type: feature
ticket: '3'
created: '2026-12-06'
status: done
baseline_revision: 'a471ac70aa26b8b1dc235de945641bbfda41f6be'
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
deferred:
  - summary: >-
      A tier with exactly one hit reads "Show 1 draws"; everWon.datesToggle has no singular form in any locale.
    evidence: |-
      Reviewer finding; the keys use plain {{n}} interpolation. Cosmetic, fixing needs i18next plural keys in five locales.
    location: >-
      web/src/i18n/locales/*.json (everWon.datesToggle)
    severity: low
  - summary: >-
      EverWonResults mounts every uncapped hit as a <li> inside <details>, which can reach about a thousand nodes for a frequent tier on a long history.
    evidence: |-
      Reviewer finding; engine lists are uncapped by design (exact dates per the verify line). Mega-Sena 0+0 on about 3000 draws gives about 1500 items, acceptable. Windowing the list would settle it if profiling shows a problem.
    location: >-
      web/src/ui/views/EverWon.tsx
    severity: low

---

<intent-contract>

## Intent

**Traces:** R3

**Problem:** The checker (`everWon` engine, `EVER_WON` RPC, `EverWon.tsx`) already scans every draw under its own `matrixEra` ruleset, but it returns only tier counts and the best 25 matches. No exact per-tier draw dates exist, and the Python golden (`golden_ever_won`) checks neither dates nor multi-draw, categorical or bonus-pool games. The view also lets a failed scan reject unhandled, and a saved ticket only fills the grid.

**Approach:** Return every hit per tier key with contest id, date and sub-draw index. Extend the Python golden generator to emit the same lists, including a separate ever-won-only golden for `br/dupla-sena`, `br/dia-de-sorte` and `eu/euro-millions`. Prove TS equals Python at 1e-9, then show per-tier dates, a localized error and a 1-click scan in the view.

</intent-contract>

## Boundaries & Constraints

**Always:** `engine/` (the Python engine) stays untouched; `scripts/export_web_data.py` is the web golden generator, not that engine. The core stays game-agnostic: no slug conditionals, behavior comes from `DrawRulesV1` (`supportsZeroMatchPrize`, `categoricalPools`, `drawsPerEvent`, `bonusPools`). Fixtures hold no PII. `combined`, `eligible`, `skippedByEra` and `notable` keep their shape. New i18n keys go into all five locales.

**Never:** Add `dupla-sena`, `dia-de-sorte` or `euro-millions` to `PARITY_SLUGS` or to the four-game manifest. Never hand-edit a fixture or let `--out` default into `web/public/data`. Never claim a betting edge. Wheel and Monte Carlo work belongs to stories 8.2 and 8.4+.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R3-01 | Main-pool game | Mega-Sena or Lotofácil ticket | `hitsByTier[key]` lists `{contestId,date,outcome}` chronologically; counts equal `combined` | No error |
| R3-02 | Bonus pool and era skip | Powerball ticket with a value above an early era's max; Euro Millions star 12 | Early draws are skipped (`skippedByEra`) and absent from every list | No error |
| R3-03 | Zero-match prize | Lotomania ticket with 0 main hits | Key `0+0` is listed with its dates and flagged a prize tier | No error |
| R3-04 | Multi-draw | Dupla Sena, 2 sub-draws per contest | Each sub-draw is counted and listed with its `outcome` index | No error |
| R3-05 | Categorical | Dia de Sorte month matches | Keys carry `main+bonus+cat`; lists split by cat hit | No error |
| R3-06 | Scan fails | RPC rejects | Localized message appears, button re-enables | No unhandled rejection |

</intent-contract>

## Code Map

- `web/src/engine/everWon.ts` -- scan; `notable` is built from one entry per draw, so adding `hitsByTier` costs no extra pass.
- `web/src/ui/views/EverWon.tsx` -- view; `run()` has no catch; `fromTicket` only fills the grid.
- `web/src/worker/protocol.ts`, `web/src/worker/host.ts` -- `EVER_WON` op; the result type is already `EverWonResult`, so no change is expected.
- `scripts/export_web_data.py` -- `golden_ever_won`, `build_golden`, `main`; reuse `era_info`, `era_of`, `pool_max`, `SplitMix64`, `sample_k`, `synthetic_wire`, `build_wire`.
- `web/tests/parity-core.ts` -- `runParity` `'ever-won'` pipeline, `runParityAll`; `tests/parity.test.ts` asserts the four-game manifest, so keep the new fixture out of it.
- `web/tests/fixtures/*.json` -- generated; compare with `git diff` after regeneration.
- `web/tests/engine.test.ts:296-335` -- existing Dupla Sena and Dia de Sorte synthetic tests; `web/tests/wheel-lab.test.tsx` -- model for SSR component tests.
- `web/src/ui/components.tsx` `tierKeyLabel`, `web/public/data/rules/*.json` -- rules for the extra archetypes.

## Tasks & Acceptance

**Execution:**
- [x] `web/src/engine/everWon.ts` -- add `hitsByTier: Record<string, DrawHit[]>` (chronological, uncapped) -- exact tier-by-tier dates
- [x] `scripts/export_web_data.py` -- `golden_ever_won` also emits `hitsByTier` as `[contestId,date,outcome]` rows, mirroring TS keys; add an ever-won-only golden for dupla-sena, dia-de-sorte, euro-millions, written to `web/tests/fixtures/ever-won-archetypes.v1.json` (DrawRecord-shaped draws; synthetic via `SplitMix64` except Euro Millions official) -- golden for the archetypes the four fixtures cannot express
- [ ] regenerate with `python3 scripts/export_web_data.py --out <scratchpad dir> --fixtures web/tests/fixtures`; check that non-`everWon` sections and the manifest games stay equal, only hashes change
- [x] `web/tests/parity-core.ts` (+ `parity.test.ts`) -- compare `hitsByTier` exactly on the four games; add an `ever-won-archetypes` pipeline over the new fixture, included in `runParityAll`
- [x] `web/src/ui/views/EverWon.tsx` -- extract exported `EverWonResults`; per-tier collapsed dates (`<details>`), prize flag from `supportsZeroMatchPrize`; catch and localize failure; saved-ticket button fills and runs the scan; allow also an exported pure helper for tier ordering
- [x] `web/src/i18n/locales/{en-US,de,es,fr,pt-BR}.json` -- keys `everWon.error`, `everWon.datesToggle`, `everWon.prizeTier`, `everWon.runSaved`
- [x] `web/tests/ever-won.test.tsx` (new) -- engine lists vs `combined`, era skip, zero-match, dupla, dia-de-sorte; SSR render of `EverWonResults` on Mega-Sena, Lotofácil and Powerball

**Acceptance Criteria:**
- R3: WHEN a ticket is scanned, the engine shall list every hit per tier with contest id, date and sub-draw index, and list length shall equal `combined[key]`.
- R3: WHEN the four fixtures and the archetype fixture are compared, the engine's `hitsByTier`, `combined`, `eligible` and `skippedByEra` shall equal the Python golden exactly, and numeric values within 1e-9.
- R3: WHEN `br/lotomania` has zero main hits, the view shall show the `0+0` tier flagged as a prize tier.
- R3: IF the scan fails, THEN the view shall show a localized error and shall not leave the button disabled.
- R3: WHEN the user presses the saved-ticket button, the view shall run the scan without a second click.

## Implementation Notes

- `scripts/export_web_data.py` is the web golden generator, not the Python engine (`engine/`), which stays untouched.
- Regenerated with `--out` in the scratchpad and `--fixtures web/tests/fixtures`. Non-`everWon` golden sections and the four manifest games are unchanged; only the four `sha256` values and the `everWon` sections moved. `ever-won-archetypes.v1.json` is new and outside the manifest.
- Engine: `hitsByTier` built in the same pass as `notable`. View: `EverWonResults`, `orderTierKeys`, `isPrizeTier`, `scanTicket`, `ticketFits` exported for SSR/unit tests; the repo has no DOM library, so click wiring is covered through these helpers.
- Review patch: the saved-ticket button shows only when the saved ticket fits the current game's rules (`GameContext` never clears tickets on game change); `runSaved` returns before touching the grid when `rpc` is null.
- `tierOdds` already emits `main+bonus+cat` keys, so the Expected column needed no change.

## Plan Change Log

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 5 findings — high 0, medium 0, low 5, false 0, maybe-false 0
- findings:
  - `[low]` `[patch]` saved-ticket button scanned a ticket from another game — button now renders only when `ticketFits(rules, ticket)`; unit-tested.
  - `[low]` `[patch]` `runSaved` wiped the grid when `rpc` was null — early return before touching the grid.
  - `[low]` `[reject]` no DOM test for the error and saved-ticket click path — the repo has no DOM library (same limit as story 8.2); the logic sits in `scanTicket` and `ticketFits`, which are tested, and fixing needs a new test dependency.
  - `[low]` `[defer]` "Show 1 draws" has no singular form — see `deferred`.
  - `[low]` `[defer]` uncapped `<li>` list per tier — see `deferred`.

## Design Notes

Golden row shape: `hitsByTier["6+0"] = [[1234,"2019-05-04",0], ...]`. `ever-won-archetypes.v1.json` is `{schema, games:[{slug, rules, source, draws, tickets:[{pools, attributes?}], golden:[{eligible, skippedByEra, combined, hitsByTier}]}]}`. Keep the manifest and `PARITY_SLUGS` as they are, so every pipeline still applies to exactly four games. `tierOdds` already emits `main+bonus+cat` keys, so the Expected column needs no change.

## Verification

**Commands:**
- `cd web && npx vitest run` -- expected: all pass
- `cd web && npx tsc --noEmit -p tsconfig.json` -- expected: no output
- `cd web && npm run parity` -- expected: exit 0
- `python3 scripts/check_no_pii.py` -- expected: passed

## Auto Run Result

Status: built

- Summary: the checker now returns every hit per tier with contest id, date and sub-draw index (`hitsByTier`). The Python golden generator emits the same lists, plus a separate ever-won golden for `br/dupla-sena`, `br/dia-de-sorte` and `eu/euro-millions`. TS equals Python exactly (counts, eligible, skipped, dates). The view shows collapsed per-tier dates, flags the Lotomania zero-match prize tier, shows a localized error on a failed scan, and runs a fitting saved ticket in one click.
- Files changed: `scripts/export_web_data.py`, `web/src/engine/everWon.ts`, `web/src/ui/views/EverWon.tsx`, five `web/src/i18n/locales/*.json`, `web/tests/{parity-core.ts,parity.test.ts,ever-won.test.tsx}`, regenerated `web/tests/fixtures/*` (new `ever-won-archetypes.v1.json`), this plan.
- Review: 2 patches applied (low), 2 deferred (low), 1 rejected (low: no DOM library, see triage log).
- Follow-up review recommendation: false.
- Verification: `npx vitest run` 645 passed; `tsc --noEmit` clean; `npm run parity` 63 pipelines match; `scripts/check_no_pii.py` passed.
- Residual risks: click wiring (`scan`, `runSaved`, busy reset) is not exercised in a DOM; correctness rests on the tested helpers.
