---
title: 'Multi-Archetype Suggest API Contract (Lotomania 500, Bonus Tickets, Slug & Full-Pool Guard)'
type: bugfix
ticket: '4'
created: '2026-12-06'
status: done
baseline_revision: '2fd2095eeb4ad850dfe468c491f0666b1b755717'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context: ["engine/api/main.py", "engine/api/models.py", "app/utils/muon-strike.ts", "app/utils/__tests__/muon-strike.test.ts", "tests/test_api_suggest_gap.py"]
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Traces:** S4-a, S4-b, S4-c, S4-d, S4-e, S4-f, S4-g (story-local IDs; the story traces to no epic requirement)

**Problem:** `POST /games/br/lotomania/suggest` returns HTTP 500 (`index 20 is out of bounds for axis 1 with size 20`): `WeightedStrategy.score` loops slots over `rules.pick_count` (50) but each Lotomania draw holds 20 numbers. `SuggestionResponse` drops `bonus_tickets`, so Powerball bonus balls never reach a client. The muon utility keys EuroMillions as `eu/euromillions` (registry slug is `eu/euro-millions`) and emits a no-op "strike" on a full pool.

**Approach:** Bound the slot loop by the draw width from the data, expose `bonus_tickets` on the response, fix the slug, add an optional rules override and a full-pool early return to the muon utility, and prove all four with API contract tests and `bun test` cases across Mega-Sena, Lotofácil, Powerball and Lotomania.

## Boundaries & Constraints

**Always:** Keep every existing request and response field and its meaning; `bonus_tickets` is additive with default `[]`. Take pool range, pick count and bonus rules from `DrawRules` (or `GameTicketRules` in `app/`); no game-slug conditionals in engine code. Keep existing outputs for games whose draw width is at least `pick_count` (loop bound is `min(pick, width)`).

**Never:** Wire the dynamic `/games` selector or a `DrawRules` fetch into `app/` (deferred by the retrospective). Fix the `app/` jest/blakejs harness. Isolate tests from `data/` or the network — story 11.5 owns that. Keep `eu/euromillions` as an alias. Commit changes under `data/`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| S4-a | Lotomania suggest | `POST /games/br/lotomania/suggest` `{"strategy":"weighted","count":2,"seed":7}`, real history (draws of 20 numbers) | 200; 2 tickets, 50 unique numbers each, all in 0..99 | No error expected |
| S4-b | Zero-indexed pool edges | Same request plus `"key":[0,99]` | 200; every ticket holds 0 and 99; all values in `rules.number_range` | No error expected |
| S4-c | Bonus pool | `us/powerball` `{"count":3,"seed":7}` | `bonus_tickets` has 3 lists, each 1 number in 1..26 | No error expected |
| S4-d | No bonus pool | `br/mega-sena` and `br/lotofacil` requests | `bonus_tickets == []` | No error expected |
| S4-e | Slug | `getGameTicketRules('eu/euro-millions')` | `{pickCount:5, lo:1, hi:50}`, not the default rules | — |
| S4-f | Full pool | rules `{pickCount:15, lo:1, hi:15}`, base ticket 1..15 | `mutatedTicket` equals the ticket; `bitFlipValue === 0`; `mutatedValue === originalValue` | No strike reported |
| S4-g | Unknown game | `POST /games/xx/none/suggest` | 404; `detail` contains `xx/none` | HTTPException 404 |

</intent-contract>

## Code Map

- `engine/strategies/statistical/weighted.py:59-100` -- `score()`; line 88 `for slot in range(pick)` indexes `draws_matrix[:, slot]` past the draw width. Draw widths today: lotomania 20, powerball 5, mega-sena 6, lotofacil 15 (all uniform).
- `engine/strategies/__init__.py:169-177,567-608` -- `SuggestionResult.bonus_tickets` already exists and is filled from `rules.bonus_range`; key handling at 421-431 accepts `lo <= k <= hi` (lo may be 0). Read-only.
- `engine/api/models.py:47-51` -- `SuggestionResponse`; add `bonus_tickets`.
- `engine/api/main.py:136-187` -- `suggest_tickets`; pass `bonus_tickets`. Lines 179-182 repeat `except HTTPException: raise` twice; drop the duplicate. `_adapter_or_404` (42-52) already gives 404 with the slug.
- `app/utils/muon-strike.ts:15-31,50-110` -- `GAME_RULES_MAP`, `getGameTicketRules`, `buildSimulatedMuonStrike`. Only caller: `app/components/TelemetryWaterfall.tsx:187` (passes a slug; must keep compiling unchanged).
- `app/stores/useResonanceStore.ts:45-53` -- `MuonStrikeDetails` shape. Do not change.
- `tests/test_api_suggest_gap.py` -- existing suggest tests with `TestClient(app, raise_server_exceptions=False)` and real adapters; extend here.
- `app/utils/__tests__/muon-strike.test.ts` -- `bun:test` suite (9 passing at baseline).

## Tasks & Acceptance

**Execution:**
- [x] `engine/strategies/statistical/weighted.py` -- bound the position loop by `min(pick, draws_matrix.shape[1])` -- removes the Lotomania IndexError without changing other games.
- [x] `engine/api/models.py` -- add `bonus_tickets: List[List[int]] = Field(default_factory=list)` to `SuggestionResponse` -- additive contract field.
- [x] `engine/api/main.py` -- set `bonus_tickets=list(getattr(result, "bonus_tickets", None) or [])`; remove the duplicate `except HTTPException` clause -- exposes bonus balls; ensemble results still return `[]`.
- [x] `app/utils/muon-strike.ts` -- rename key to `'eu/euro-millions'`; let `buildSimulatedMuonStrike` accept `string | GameTicketRules` as first argument; after sorting the base ticket, when its distinct count is at least the pool span, return the unchanged ticket with `bitFlipValue: 0`, `mutatedValue === originalValue`, `mutatedIndex === originalIndex` -- slug fix and full-pool guard.
- [x] `tests/test_api_suggest_gap.py` -- add contract tests for every I/O matrix row S4-a..S4-d and S4-g (Lotomania 50-of-0..99, key `[0, 99]`, Powerball bonus shape against `rules.bonus_range`, empty bonus for Mega-Sena and Lotofácil, `xx/none` 404 with slug in detail); derive bounds from `get_adapter(game).rules`.
- [x] `app/utils/__tests__/muon-strike.test.ts` -- add S4-e (exact rules for `eu/euro-millions`, and `eu/euromillions` falls back to default) and S4-f (15-of-15 full pool, no strike) cases.

**Acceptance Criteria:**
- WHEN a client posts the default suggest request for `br/lotomania`, the API shall answer 200 and never 500.
- WHEN a client posts a suggest request for any game, the response shall still carry `tickets`, `confidence`, `metadata` and `strategy_used` with unchanged meaning.
- WHEN the TelemetryWaterfall caller passes only a slug, `buildSimulatedMuonStrike` shall behave as before for non-full pools (existing 9 `bun test` cases pass).

## Implementation Notes

- Reading of "20 draws of history" in the story table: the 20 is the Lotomania draw width from the retrospective error, not the history depth. `weighted` requires 30 draws, so a 20-draw history would yield a `ValueError` mapped to 404. Tests use the default history.
- Tests use real adapters like the existing file, so each run fetches over the network and rewrites tracked `data/lottery.db` and `data/inspections/*`. Restore with `git checkout -- data/` after each run; story 11.5 owns isolation.

- Implementation (full route, one coding subagent): files touched are `engine/strategies/statistical/weighted.py`, `engine/api/models.py`, `engine/api/main.py`, `app/utils/muon-strike.ts`, the two test files, and after review `CHANGELOG.md` and `docs/wiki/01-product-and-architecture/api-contracts-engine.md`.
- `tsc --noEmit` could not run: TypeScript is not installed in `app/node_modules` (plan skip clause). The only caller passes `activeGame: string`, which fits `string | GameTicketRules`.
- Test runs also rewrite tracked `engine/wheels/__pycache__/*.pyc`; restored with `git checkout` before commit.

## Plan Change Log

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 5 findings — high 0, medium 0, low 4, false 1, maybe-false 0
- findings:
  - `[low]` `[patch]` Full-pool guard in `app/utils/muon-strike.ts` counted out-of-range base-ticket values, so `[0..14]` on rules {15,1,15} reported no strike while 15 was free — guard now counts only distinct values in [lo, hi]; bun test added (strike lands on 15).
  - `[low]` `[patch]` `ndim == 2` fallback in `weighted.py` was dead code (numpy 2 raises on ragged rows earlier; `requires_history` blocks an empty frame) and implied mixed-width support — fallback deleted; line is `n_slots = min(pick, draws_matrix.shape[1])`.
  - `[false]` `[reject]` Plan says ensemble results return `[]` for `bonus_tickets`, but `VotingEnsemble`/`StackingEnsemble` call `BaseStrategy.suggest`, which fills bonus balls — names a plan sentence, not a code defect; the endpoint forwards whatever the result holds, which is correct behavior.
  - `[low]` `[patch]` Public `SuggestionResponse` gained `bonus_tickets` with no CHANGELOG entry and a stale schema line in `api-contracts-engine.md` — added a `### Fixed` Story 11.4 entry under `[Unreleased]` and updated the schema line to `{tickets, confidence, metadata, strategy_used, bonus_tickets}`.
  - `[low]` `[patch]` AC "existing fields keep their meaning" was checked only by key presence on two games — S4-a, S4-c, S4-d tests now assert `strategy_used == "weighted"` and `confidence` is a float.

## Design Notes

"Report no strike" keeps the `MuonStrikeDetails` return type (no `null`, so the single caller needs no change): XOR with `bitFlipValue: 0` is the identity, so the banner reads `[v ^ 0]` and the ticket is unchanged.

```ts
const rules = typeof game === 'string' ? getGameTicketRules(game) : game;
// ... after sorting originalTicket and choosing originalIndex:
if (new Set(originalTicket).size >= hi - lo + 1) {
  return { originalTicket, mutatedTicket: [...originalTicket], mutatedIndex: originalIndex,
           bitFlipValue: 0, originalValue, mutatedValue: originalValue, timestamp: nowIso };
}
```

## Verification

**Commands:**
- `PYTHONPATH=$PWD .venv/bin/python -m pytest tests/test_api_suggest_gap.py -q` -- expected: all pass (needs network for draw fetch)
- `PYTHONPATH=$PWD .venv/bin/python -m pytest tests -q -k "weighted or suggest or api"` -- expected: no new failures versus baseline
- `cd app && bun test utils/__tests__/muon-strike.test.ts` -- expected: all pass, at least 11 tests
- `cd app && npx tsc --noEmit -p .` -- expected: no new errors in `utils/muon-strike.ts` or `components/TelemetryWaterfall.tsx` (skip if the harness is broken; record it)
- `python3 scripts/check_no_pii.py` -- expected: no hits
- `git checkout -- data/ && git status --short` -- expected: only the planned files modified

## Auto Run Result

Status: built

**Summary:** `POST /games/br/lotomania/suggest` now answers 200 with 50-number tickets in 0..99: the `weighted` position score counts slots up to the draw width (`min(pick, width)`), so other games keep identical output. `SuggestionResponse` carries `bonus_tickets` (one list per ticket for bonus games, `[]` otherwise). The muon utility uses the registry slug `eu/euro-millions`, accepts explicit `GameTicketRules`, and reports no strike (`bitFlipValue: 0`, unchanged ticket) on a full pool. Unknown slugs already gave 404 naming the slug; a test now proves it.

**Files changed:**
- `engine/strategies/statistical/weighted.py` — bound the slot loop by draw width.
- `engine/api/models.py` — add `bonus_tickets` to `SuggestionResponse`.
- `engine/api/main.py` — forward `bonus_tickets`; drop the duplicate `except HTTPException`.
- `app/utils/muon-strike.ts` — slug fix, rules override, in-range full-pool guard.
- `tests/test_api_suggest_gap.py` — contract tests S4-a..S4-d, S4-g on Mega-Sena, Lotofácil, Powerball, Lotomania.
- `app/utils/__tests__/muon-strike.test.ts` — S4-e, S4-f, explicit-rules and out-of-range guard cases.
- `CHANGELOG.md` — Story 11.4 entry under `[Unreleased]` / `### Fixed`.
- `docs/wiki/01-product-and-architecture/api-contracts-engine.md` — current `SuggestionResponse` field list.

**Review findings:** 5 findings. Patches applied: 4 (all low). Deferred: 0. Rejected: 1 — the ensemble `bonus_tickets` remark targets a plan sentence, not code; ensembles inherit bonus sampling from `BaseStrategy.suggest`, and the endpoint forwards it correctly.

**Follow-up review recommendation:** false — patched counts: high 0, medium 0, low 4.

**Verification:**
- `PYTHONPATH=$PWD .venv/bin/python -m pytest tests/test_api_suggest_gap.py -q` — 12 passed (the Lotomania and Powerball bonus tests fail against the baseline code).
- `PYTHONPATH=$PWD .venv/bin/python -m pytest tests -q -k "weighted or suggest or api"` — 135 passed.
- `cd app && bun test utils/__tests__/muon-strike.test.ts` — 14 passed.
- `python3 scripts/check_no_pii.py` (with the main checkout blocklist) — passed.
- `vale --minAlertLevel=error` on the changed docs — 0 errors.
- `tsc --noEmit` — skipped: TypeScript not installed in `app/node_modules`.
- `git checkout -- data/ engine/wheels/__pycache__` restored test side effects; only planned files committed.

**Residual risks:**
- API tests use live adapters and the network, and they rewrite tracked `data/` and `.pyc` files; story 11.5 owns isolation.
- No test covers `bonus_tickets` through the comma-separated ensemble path.
