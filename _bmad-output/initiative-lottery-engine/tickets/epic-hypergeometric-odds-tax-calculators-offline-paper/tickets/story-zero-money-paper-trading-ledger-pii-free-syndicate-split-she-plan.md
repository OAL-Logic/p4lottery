---
title: 'Zero-Money Paper-Trading Ledger & PII-Free Syndicate Split Sheet'
type: feature
ticket: '2'
created: '2026-12-06'
status: done
baseline_revision: '76b4de2655cb667d3873f7678e6fffd85216b707'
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

**Traces:** R2

**Problem:** The Vault view already saves paper-trade packs and a syndicate sheet, but the seat split is inline and untested: it prices every ticket at the base price (a 7-number Mega-Sena ticket is C(7,6) bets), shows one ticket's cost when there are none, accepts fractional shares and duplicate aliases, and leaves rounding remainders so seat amounts do not add up. Settings never sync across tabs, a Vault `replace` import does not notify other tabs, a paper trade saved with no loaded game scores against all history, and nothing tests `persist()`, `BroadcastChannel`, the backend fallback or the ledger scoring.

**Approach:** Keep the Dexie facade and schema. Move the split into a pure `storage/syndicate.ts` (largest-remainder, minor units), fix the ledger edges, add the two missing sync notifications, and pin storage, sync, ledger and split behaviour with tests across Mega-Sena, Lotofacil, Powerball and Lotomania.

## Boundaries & Constraints

**Always:** Seat aliases pass `isSafeAlias`; saved data passes `sanitizePresetData`. Money shows through `fmt.cur`. All copy exists in en-US, pt-BR, es, fr, de with key parity and passes the hype ban in `tests/site.test.tsx`. Core logic stays game-agnostic (`DrawRulesV1`). Keep the LF endings of each edited file.

**Never:** Bump the Dexie schema or change the `presets` key (`k`, indexes `gameSlug`, `kind`). Widen the "engine for types only" guard in `tests/site.test.tsx`. Touch Vault export/import (`download`, `onImport`), URL-hash `share`, `PrintSlips`, PWA or offline work (stories 9.3, 9.4). No payment, accounts, operator links or new dependencies. Do not build a filter-preset UI.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R2-1 | Split adds up | Mega-Sena, 3 seats with shares 1/1/1, 2 tickets of 6 picks, prize 100.01 | Seat costs sum exactly to total cost, seat prizes sum exactly to the prize (largest remainder, minor units) | No error expected |
| R2-2 | Multi-pick pricing | Mega-Sena ticket of 7 picks; Lotomania 50 picks; Powerball 5+1 | Price is `C(picks, minPick) x ticketCost`, same as the odds table row | No error expected |
| R2-3 | No tickets | 0 tickets | Total cost 0, seat amounts 0, save of the sheet still allowed | No error expected |
| R2-4 | Bad shares | 0, negative, NaN, 1.5 | Shares become integers >= 1 (`Math.max(1, Math.round(x))`, NaN -> 1) | No error expected |
| R2-5 | Bad alias | email, 9-digit id, empty, over 16 chars, duplicate (case-insensitive) | Sheet is not saved; the alert `vault.aliasInvalid` shows | `SchemaError` never reaches the user |
| R2-6 | Ledger forward-only | Paper trade saved at `startContestId` mid-history | `EVER_WON` counts only draws with `contestId > startContestId`, on four archetypes | No error expected |
| R2-7 | No game loaded | `g.game` is null | Save of paper-trade tickets is disabled | No error expected |
| R2-8 | Best tier | `combined` holds `5+0`, `5+1`, `0+0` | Best is the highest `main` then `bonus` with count > 0; zero-match tiers are not "best" | Shows `-` when nothing matches |
| R2-9 | Persist + fallback | `navigator.storage.persist` resolves true / throws / is missing; `indexedDB` undefined | `persisted` true / false / false; backend `memory`, all five preset kinds still round-trip | No throw |
| R2-10 | Cross-tab sync | Two `P4Storage` on one channel; `BroadcastChannel` missing or `postMessage` throws | Peer gets `presets`/`settings` messages (also after `deletePreset` and `importVault` replace); otherwise silent no-op | No throw |

</intent-contract>

## Code Map

- `web/src/storage/index.ts` -- `P4Storage`: `open` calls `navigator.storage?.persist?.()`; `BroadcastChannel('p4lottery-sync')` with `notify`/`onSync`; `putPreset`, `deletePreset`, `setSettings`, `importVault`. Add a `notify('presets')` after the `replace` wipe; keep the rest.
- `web/src/storage/backends.ts` -- Dexie v1 `presets: 'k,gameSlug,kind'`, `settings`, memory `Map` fallback. Read only.
- `web/src/storage/pii.ts` -- `isSafeAlias`, `DATA_KEYS` (`paper-trade`, `syndicate`), `sanitizePresetData`. Read only.
- `web/src/storage/syndicate.ts` -- NEW pure module: `ticketPrice(rules, ticket)`, `splitSheet(...)`.
- `web/src/ui/views/Vault.tsx` -- paper-trade list, `evaluate`, `saveTickets`, syndicate card (lines ~80-110, 160-200). Use `splitSheet`; fix R2-3/4/5/7/8; add `data-testid`s. Leave `download`, `onImport`, `share`, `PrintSlips` alone.
- `web/src/ui/GameContext.tsx` -- `setSettings` at ~214 and `storage` at 88: subscribe `storage.onSync` and re-read `getSettings()` on `settings`.
- `web/src/engine/everWon.ts:76` -- already honours `afterContestId`; `web/src/engine/odds.ts` `oddsTable` -- pricing reference (`choose(n, minPick) * ticketCost`). Do not change either.
- `web/src/i18n/locales/*.json` -- `vault.*` block (~line 311 in en-US).
- `web/tests/storage.test.ts`, `tests/ever-won.test.tsx`, `tests/odds-tax.test.tsx`, `tests/helpers.ts` -- patterns for `loadFixture`/`fixtureDataset`, `vi.mock('../src/ui/GameContext')` + `renderToString`.
- `web/tests/site.test.tsx:190` -- engine-import guard: `src/storage` may only import engine types, so `syndicate.ts` carries its own five-line `choose` and imports only contracts types.

## Tasks & Acceptance

**Execution:**
- [x] `web/src/storage/syndicate.ts` -- add `ticketPrice` (Number multiplicative `choose`, exact for pick counts in scope) and `splitSheet({unitCost, tickets, prize, members, fractionDigits})` -> per-seat `{alias, shares, cost, prize}` plus totals, allocating in integer minor units by largest remainder -- one tested source for the split
- [x] `web/src/storage/index.ts` -- `notify('presets')` after the replace wipe in `importVault`; export the syndicate module
- [x] `web/src/ui/GameContext.tsx` -- subscribe to `storage.onSync` and refresh `settings` on a `settings` message; unsubscribe on cleanup
- [x] `web/src/ui/views/Vault.tsx` -- use `splitSheet` with `Intl.NumberFormat(...).resolvedOptions().maximumFractionDigits`; zero-ticket state; integer shares; reject duplicate aliases; disable paper-trade save without a game; best-tier by main then bonus with count > 0; descriptive syndicate preset name; test ids on ledger rows, seat rows, totals and alert
- [x] `web/src/i18n/locales/*.json` -- add any new `vault.*` keys (for example `aliasDuplicate`, `noTicketsYet`) in all five locales
- [x] `web/tests/ledger-syndicate.test.ts(x)` -- cover R2-1 to R2-10: split and pricing (unit), all five preset kinds round-trip on dexie and memory, `persist()` three cases, memory fallback, `BroadcastChannel` sync and no-op (await a tick, `close()` both in `afterEach`), forward-only `EVER_WON` on four archetypes, SSR Vault view in en-US and pt-BR (seat sum equals total, alert on bad alias)

**Acceptance Criteria:**
- R2: WHEN the user saves tickets as a paper trade, the system shall store them in the `presets` store with the last loaded contest id and score them only against later draws.
- R2: WHEN the user edits seats, the system shall show per-seat cost and prize whose sum equals the total, in the active locale currency.
- R2: IF a seat alias is not a safe alias or repeats another alias, THEN the system shall refuse to save the sheet and show an alert.
- R2: WHEN `P4Storage` opens, the system shall request persistent storage and fall back to an in-memory store without error when IndexedDB or `persist` is unavailable.
- R2: WHEN presets or settings change in one tab, the system shall notify other open tabs over `BroadcastChannel`, and shall do nothing when the channel is unavailable.

## Implementation Notes

- Added `web/src/storage/syndicate.ts` (pure, largest-remainder split in minor units, `ticketPrice`, `normalizeShares`, `checkAliases`, `currencyFractionDigits`; own `choose`, types-only imports so the site.test guard is unchanged). `splitSheet` takes bet counts per ticket (`ticketBets`) and a per-bet `unitCost`; a ticket below `minPick` counts as one bet.
- `importVault` replace now notifies `presets`; `GameContext` subscribes to `onSync` and re-reads settings, and closes the storage channel on cleanup.
- `Vault.tsx`: exported `bestTier`, `PaperLedger`, `SyndicateSheet`; paper-trade save disabled without a game; zero-ticket state; integer shares; duplicate-alias check; syndicate preset named `<game> · Split sheet`. `isIosSafari` now returns early on non-iOS and guards `window`, because it crashed in SSR tests (behaviour in the browser is unchanged).
- Tests: `web/tests/ledger-syndicate.test.tsx` (28 tests, R2-1 to R2-10). Dexie schema and the `presets` key are unchanged.

## Plan Change Log

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 7 findings — high 0, medium 0, low 7, false 0, maybe-false 0
- findings:
  - `[low]` `[reject]` `isIosSafari` rewrite is outside scope — the SSR Vault tests crashed on `window`/`navigator` without it; the change is behaviour-preserving in a browser and is recorded in Implementation Notes.
  - `[low]` `[patch]` `GameContext` leaks the `BroadcastChannel` when `open()` resolves after cleanup — real; fixed with `s.close()` in the `!alive` branch.
  - `[low]` `[reject]` Shares input renormalizes per keystroke ("13" after backspace) — the old code had the same `Math.max(1, ...)` clamp; pre-existing, and a blur-based fix adds state.
  - `[low]` `[reject]` R2-5 "sheet not saved" has no test — the guard is a one-line early return; a click test needs a DOM harness this suite does not have. Alert rendering is tested.
  - `[low]` `[reject]` Saved paper trade carrying `startContestId` is not tested end to end — forward-only scoring and the disabled save are tested; a click test needs a DOM harness.
  - `[low]` `[reject]` `GameContext` `onSync` subscription is untested — the sync messages are tested at `P4Storage`; the wiring is six lines and needs a DOM harness.
  - `[low]` `[reject]` Plan bookkeeping not updated — not a code defect; done at finalize.

## Design Notes

The Dexie `presets` store already keys by `k` with a `kind` index, so "keyed by record type" holds without a schema bump (a bump would need a migration and break Vault UUID upserts). `storage/syndicate.ts` duplicates a small `choose` rather than import `engine/odds` as a value, so the 9.1 guard in `site.test.tsx` stays as it is. Example: Mega-Sena 6 picks, price 5.00, 2 tickets, seats 1/1/1 -> total 1000 minor units -> 334 + 333 + 333.

## Verification

**Commands:**
- `cd web && npx vitest run tests/ledger-syndicate.test.tsx tests/storage.test.ts tests/site.test.tsx` -- expected: all pass
- `cd web && npx tsc --noEmit -p tsconfig.json` -- expected: exit 0
- `cd web && npx vitest run` -- expected: full suite passes (report any pre-existing failure)
- `python3 scripts/check_no_pii.py` -- expected: exit 0

## Auto Run Result

Status: built

- Summary: The ledger and split sheet already existed in the Vault view. This change moves the split into a tested pure module (largest remainder, per-bet pricing, integer shares, unique safe aliases), fixes the ledger edges (save needs a loaded game, best tier ignores zero matches), adds the missing replace-import and settings cross-tab sync, and pins persist, backend fallback, BroadcastChannel sync, forward-only scoring and the Vault view with tests on four archetypes.
- Files changed:
  - `web/src/storage/syndicate.ts` (new) -- pure split, pricing and alias checks.
  - `web/src/storage/index.ts` -- exports it; replace import notifies `presets`.
  - `web/src/ui/GameContext.tsx` -- settings re-read on `settings` sync; channel closed on cleanup.
  - `web/src/ui/views/Vault.tsx` -- `SyndicateSheet`, `PaperLedger`, `bestTier`, save guard, SSR-safe `isIosSafari`.
  - `web/src/i18n/locales/{en-US,pt-BR,es,fr,de}.json` -- new `vault.*` keys, `aliasInvalid` reworded.
  - `web/tests/ledger-syndicate.test.tsx` (new) -- 28 tests.
- Review: 1 patch applied (low: channel leak on late open), 0 deferred, 6 rejected as low (reasons in the triage log).
- Follow-up review recommended: false.
- Verification: `npx tsc --noEmit` exit 0; `npx vitest run` 26 files, 728 tests passed; `python3 scripts/check_no_pii.py` passed (no local blocklist in this worktree).
- Residual risks: SSR tests only, no real browser. Click paths (`saveTickets`, `saveSheet`, the `GameContext` sync wiring) have no DOM test.
