---
title: 'Fix Fractional Kelly Hardcoded Pricing and Odds Resolution'
type: bugfix
ticket: ''
created: '2026-12-12'
status: built
baseline_revision: '5b761bc0507cbc45764dbed64bd798bec28de611'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context:
  - AGENTS.md
  - docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
warnings: [oversized]
deferred: []
---

<intent-contract>

## Intent

**Problem:** `engine/modules/kelly_bankroll.py` hardcodes a 4-game odds table and stale ticket prices (`br/mega-sena: 5.0`, `br/lotofacil: 3.0`, `br/quina: 2.5`) and silently falls back to Mega-Sena odds (`1 / 50,063,860`) and `5.0` cost for every other game, violating ADR-0004 global game compatibility and producing wrong Kelly allocations for games such as `+Milionária`, `Dupla Sena`, `Lotomania`, and international lotteries.

**Approach:** Resolve game rules and canonical pricing dynamically through `engine/services/games.py`, `DrawRules`, and `engine/modules/pricing.py`, extending `DrawRules` with `draw_count` and `draws_per_event` so top-prize probability is computed combinatorially across all game archetypes while raising `UnknownGameError` for unknown slugs and preserving explicit cost/probability overrides.

## Boundaries & Constraints

**Always:**
- Derive pool size, pick/draw counts, bonus pool, multi-draw count, ticket cost, and currency from `DrawRules`, `engine/services/games.py`, and `engine/modules/pricing.py` with zero game-name conditionals in core modules.
- Preserve existing `compute_fractional_kelly` and `compute_solo_equity_factor` signatures and backward-compatible defaults on `KellyResult`.
- Reject unknown game slugs explicitly with `UnknownGameError` (CLI exits with code 1 via `report_unknown_game`) when resolution is required, never falling back to Mega-Sena defaults.
- Comply with No-PII (`scripts/check_no_pii.py`) and Single CLI (`./p4lottery kelly`) policies.

**Never:**
- Hardcode per-game odds or ticket prices in `engine/modules/kelly_bankroll.py` or `engine/cli/commands/kelly.py`.
- Alter `DrawRules.jackpot_odds` for existing single-draw tabulated games (`br/mega-sena`, `br/lotofacil`, `br/quina`, `br/dupla-sena`, `br/dia-de-sorte`, `br/mais-milionaria`, `us/powerball`, `us/mega-millions`, `eu/euro-millions`) or break `web/scripts/export-draw-rules.py` output.
- Modify `engine/modules/risk.py` or `engine/swarm/kelly.py` (separate models outside this bugfix).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| K-01 | Sparse single-pool (`br/mega-sena` and alias `mega-sena`) | `jackpot=600e6, bankroll=2000, fraction=0.05` | `p == 1/50_063_860`, `ticket_cost == 6.0`, `currency == "BRL"`, `recommended_tickets == 16`, `recommended_capital == 96.0` | No error expected |
| K-02 | High-density single-pool (`br/lotofacil`) | `jackpot=10e6, bankroll=1000` | `p == 1/3_268_760`, `ticket_cost == 3.5`, `currency == "BRL"` | No error expected |
| K-03 | Multi-pool bonus games (`us/powerball`, `br/mais-milionaria`, `eu/euro-millions`) | Standard single-bet call | Exact `1/(C(N,k)*C(Nb,kb))` (`292,201,338`, `238,360,500`, `139,838,160`); costs `2.0 USD`, `6.0 BRL`, `2.5 EUR`; report uses native currency label | No error expected |
| K-04 | Multi-draw game (`br/dupla-sena`) | `draws_per_event == 2`, `6/50` | `p == -expm1(2 * log1p(-1/15_890_700))` (~`1 in 7,945,350`), `ticket_cost == 3.0`, `draws_per_event == 2`; `DuplaSenaAdapter.rules.jackpot_odds` remains `15_890_700` | No error expected |
| K-05 | Zero-indexed `draw_count < pick_count` (`br/lotomania`) | `00-99`, `pick_count=50`, `draw_count=20` | `p == comb(50, 20) / comb(100, 20)` (~`1 in 11,372,635`), `ticket_cost == 3.0`, `LotomaniaAdapter.rules.jackpot_odds == 11_372_635` | No error expected |
| K-06 | Generic registry game (`at/lotto` 6/45) | No custom adapter | `p == 1/comb(45, 6)`, `ticket_cost == 2.0`, `currency == "EUR"` | No error expected |
| K-07 | Overrides (`custom_ticket_cost`, `custom_p`, CLI `--ticket-cost`) | Explicit positive override values | Overrides replace canonical cost/odds; unknown slug works only when both `custom_p` and `custom_ticket_cost` are supplied | `custom_ticket_cost <= 0` or `custom_p` outside `(0, 1]` raises `ValueError` (CLI exits non-zero) |
| K-08 | Unknown game slug (`xx/nonexistent`) | No full overrides | Python raises `UnknownGameError`; `./p4lottery kelly xx/nonexistent` prints unavailable message and exits with code 1 | `UnknownGameError` / exit code 1 |

</intent-contract>

## Code Map

- `engine/adapters/__init__.py` -- `DrawRules` dataclass (L27-102) and `jackpot_odds` property (L62-76); extend with `draw_count`, `draws_per_event`, and `top_prize_probability()`.
- `engine/adapters/br/dupla_sena.py` -- `DuplaSenaAdapter.rules` (L15-23); set `draws_per_event=2`, keep `odds={6: 15_890_700}`.
- `engine/adapters/br/lotomania.py` -- `LotomaniaAdapter.rules` (L15-22); set `draw_count=20` and `odds={20: 11_372_635}`.
- `engine/services/games.py` -- Reuse `get_game_adapter` and `UnknownGameError` for canonical game resolution.
- `engine/modules/pricing.py` -- Reuse `get_lottery_pricing(canonical_id)` for canonical Caixa `single_bet.price`.
- `engine/modules/kelly_bankroll.py` -- Remove `DEFAULT_ODDS` and `DEFAULT_TICKET_COSTS`; resolve odds, ticket cost, currency, and `draws_per_event` dynamically; fix `format_kelly_report` rounding and currency formatting.
- `engine/cli/commands/kelly.py` -- Add `--ticket-cost` / `-c` option; catch `UnknownGameError` via `engine.cli.utils.report_unknown_game` and `ValueError` with clean non-zero exit.
- `engine/cli/main.py` -- Add `--ticket-cost` / `-c` to `kelly_cmd` wrapper (L1304-1315) and forward to `engine.cli.commands.kelly.kelly_cmd`.
- `tests/test_kelly_and_watch.py` -- Update stale R$ 5.00 assertion (L39-40) to R$ 6.00 (`16` tickets, `96.0`) and add tests covering K-01 through K-08.

## Tasks & Acceptance

**Execution:**
- [x] `engine/adapters/__init__.py` -- Add `draw_count: int | None = None` and `draws_per_event: int = 1` to `DrawRules`, support `draw_count` in `jackpot_odds`, and add `top_prize_probability() -> float` -- Enables game-agnostic exact top-prize probability across single-pool, bonus-pool, pick-vs-draw, and multi-draw games.
- [x] `engine/adapters/br/dupla_sena.py` -- Set `draws_per_event=2` on `DuplaSenaAdapter.rules` -- Declares Dupla Sena's dual-draw structure via adapter rules rather than core conditionals.
- [x] `engine/adapters/br/lotomania.py` -- Set `draw_count=20` and `odds={20: 11_372_635}` on `LotomaniaAdapter.rules` -- Fixes Lotomania's `C(100, 50)` bug and aligns with official 20-drawn-of-50-picked mechanics.
- [x] `engine/modules/kelly_bankroll.py` -- Remove `DEFAULT_ODDS`/`DEFAULT_TICKET_COSTS`, resolve rules via `get_game_adapter` + `registry.get_game`, resolve ticket cost from `get_lottery_pricing` then `rules.ticket_price`, validate overrides, add `currency`/`draws_per_event` fields to `KellyResult`, and update `format_kelly_report` to use `round(1.0 / res.probability)` and game currency -- Fixes stale pricing and silent Mega-Sena fallback.
- [x] `engine/cli/commands/kelly.py` -- Add `--ticket-cost` / `-c` option, map `UnknownGameError` to `report_unknown_game`, and exit 2 on invalid overrides -- Exposes CLI cost override and clear error reporting for unknown slugs.
- [x] `engine/cli/main.py` -- Add `--ticket-cost` / `-c` option to `kelly_cmd` and pass it to `engine.cli.commands.kelly.kelly_cmd` -- Keeps the canonical `./p4lottery kelly` entrypoint in sync.
- [x] `tests/test_kelly_and_watch.py` -- Update Mega-Sena R$ 6.00 expectations and add unit + CLI tests covering all I/O matrix scenarios (K-01 through K-08) -- Verifies all archetypes, overrides, and error paths.

**Acceptance Criteria:**
- K-AC1: WHEN `./p4lottery kelly <game>` runs for any registered game in `data/registry.yaml`, the CLI displays exact game-derived top-prize odds (`1 in X`), current ticket price, and native currency without falling back to Mega-Sena defaults.
- K-AC2: WHEN `./p4lottery kelly <unknown>` runs with an unregistered slug, the CLI exits with status 1 and prints an unavailable-game error message.
- K-AC3: WHEN `./p4lottery kelly <game> --ticket-cost <amount>` runs with a positive cost, the calculation and report use `<amount>` instead of the registry/YAML price.

## Implementation Notes

- Implemented full-route plan across `engine/adapters/__init__.py`, `engine/adapters/br/dupla_sena.py`, `engine/adapters/br/lotomania.py`, `engine/modules/kelly_bankroll.py`, `engine/cli/commands/kelly.py`, `engine/cli/main.py`, and `tests/test_kelly_and_watch.py`.
- Confirmed all 224 games in `data/registry.yaml` resolve cleanly with positive ticket cost, valid top-prize probability in `(0, 1]`, and native currency.
- Note on Lotomania rounding: exact `comb(100, 20) / comb(50, 20)` is `11,372,635.885...`. `LotomaniaAdapter.rules.odds` stores `{20: 11_372_635}` (official Caixa integer), while `top_prize_probability()` returns exact `comb(50, 20) / comb(100, 20)` and `format_kelly_report` rounds `1 / p` to `1 in 11,372,636`.

## Plan Change Log

## Review Triage Log

### 2026-12-12 — Review pass
- verdicts: 3 findings — high 0, medium 1, low 2, false 0, maybe-false 0
- findings:
  - `[medium]` `[patch]` `engine/adapters/__init__.py` (`DrawRules.jackpot_odds`, `DrawRules.top_prize_probability`) ignored `draw_count` when `0 < pick_count < draw_count <= n` — Verified on L80-83 and L93-109; patched both methods to compute `comb(m, k) / comb(n, k)` (and `max(1, round((comb(n, k) * bonus_factor) / comb(m, k)))`) for `draw_count > pick_count` games and added unit test coverage.
  - `[low]` `[patch]` `engine/modules/kelly_bankroll.py` kept `draws_per_event` from `rules` when `custom_p` overrode probability on multi-draw games — Verified on L131-134 and L194-195; patched `compute_fractional_kelly` to set `draws_per_event = 1` when `custom_p is not None` and added unit test coverage.
  - `[low]` `[patch]` `engine/modules/kelly_bankroll.py` discarded `get_game_adapter(lottery)` return value when `registry.get_game(lottery)` returned `None` — Verified on L128-131; patched to assign `adapter = get_game_adapter(lottery); rules = adapter.rules` with an explicit `UnknownGameError` guard and added unit test coverage.

## Design Notes

- **Probability formula on `DrawRules.top_prize_probability()`:**
  - Single-draw main probability: `m = self.draw_count if self.draw_count is not None else self.pick_count`; if `m != self.pick_count` and `0 < m <= self.pick_count <= n`: `p_main = comb(self.pick_count, m) / comb(n, m)`; else if `self.odds`: `p_single = 1.0 / self.odds[max(self.odds)]`; else `p_main = 1.0 / comb(n, self.pick_count)`.
  - Bonus pool multiplier (when `m == self.pick_count` without `self.odds`, or whenever `m != self.pick_count` and bonus exists): `p_bonus = 1.0 / comb(b_pool, self.bonus_count)` if `self.bonus_count > 0 and self.bonus_range`.
  - Multi-draw compounding when `self.draws_per_event > 1`: `p_event = -math.expm1(self.draws_per_event * math.log1p(-p_single))` to avoid float64 cancellation for small `p_single`.
- **Pricing precedence in `kelly_bankroll.py`:** `custom_ticket_cost` -> `get_lottery_pricing(canonical_id)["single_bet"]["price"]` (when positive) -> `rules.ticket_price` (when positive) -> raise `ValueError`.
- **Canonical game resolution:** Look up `game = registry.get_game(lottery)` and `adapter = get_game_adapter(game.id)` (raising `UnknownGameError` when missing and either `custom_p` or `custom_ticket_cost` is `None`). Store canonical `game.id` on `KellyResult.lottery`.
- **Currency display in `format_kelly_report`:** Map `{"BRL": "R$", "USD": "$", "EUR": "€"}` with fallback to `res.currency` code, keeping existing `R$` formatting intact for Brazilian games.

## Verification

**Commands:**
- `pytest -q tests/test_kelly_and_watch.py tests/test_adapters_registry_consistency.py tests/test_api_and_integration.py tests/test_web_export_draw_rules.py` -- expected: all tests pass with 0 failures
- `python3 scripts/check_no_pii.py` -- expected: exits 0 with no PII violations
- `./p4lottery kelly br/mega-sena --jackpot 600000000 --bankroll 2000` -- expected: R$ 6.00 ticket cost, `1 in 50,063,860`, 16 tickets
- `./p4lottery kelly br/mais-milionaria --jackpot 250000000 --bankroll 1000` -- expected: R$ 6.00 ticket cost, `1 in 238,360,500`
- `./p4lottery kelly br/dupla-sena --jackpot 40000000 --bankroll 1000` -- expected: R$ 3.00 ticket cost, `1 in 7,945,350` (2x)
- `./p4lottery kelly us/powerball --jackpot 1200000000 --bankroll 1000` -- expected: `$ 2.00` ticket cost, `1 in 292,201,338`

## Auto Run Result

Status: built

**Summary:** Removed hardcoded 4-game odds and stale ticket prices from Fractional Kelly (`engine/modules/kelly_bankroll.py`). Top-prize probabilities and current ticket prices now resolve dynamically from `DrawRules`, `engine/services/games.py`, and `engine/modules/pricing.py` across all 224 registered games (single-pool, high-density, multi-pool bonus, pick-vs-draw, and multi-draw), with explicit `UnknownGameError` handling and `--ticket-cost` CLI override support.

**Files Changed:**
- `engine/adapters/__init__.py` -- Added `draw_count` and `draws_per_event` to `DrawRules`, supported `draw_count != pick_count` (both `<` and `>`) in `jackpot_odds`, and added `top_prize_probability()`.
- `engine/adapters/br/dupla_sena.py` -- Set `draws_per_event=2` on `DuplaSenaAdapter.rules` while keeping single-draw `odds={6: 15_890_700}`.
- `engine/adapters/br/lotomania.py` -- Set `draw_count=20` and `odds={20: 11_372_635}` on `LotomaniaAdapter.rules`.
- `engine/modules/kelly_bankroll.py` -- Removed `DEFAULT_ODDS`/`DEFAULT_TICKET_COSTS`, resolved rules/pricing/currency dynamically, validated overrides, and updated `format_kelly_report`.
- `engine/cli/commands/kelly.py` -- Added `--ticket-cost`/`-c`, mapped `UnknownGameError` to `report_unknown_game` (exit 1), and mapped `ValueError` to exit 2.
- `engine/cli/main.py` -- Exposed `--ticket-cost`/`-c` on the canonical `kelly` command and forwarded it to `engine.cli.commands.kelly.kelly_cmd`.
- `tests/test_kelly_and_watch.py` -- Updated Mega-Sena canonical pricing expectations (R$ 6.00) and added tests for all I/O matrix rows (K-01–K-08), CLI acceptance criteria (K-AC1–K-AC3), and review-patch edge cases.

**Review Findings Breakdown:**
- Patches applied: 3 (high 0, medium 1, low 2) — Keno-style `draw_count > pick_count` combinatorics in `DrawRules`, clearing `draws_per_event` to `1` on `custom_p` overrides, and assigning `rules` from `get_game_adapter(lottery)` when `registry.get_game` returns `None`.
- Deferred: 0.
- Rejected: 0.

**Follow-up Review Recommendation:** `false` (patched counts by verdict: high 0, medium 1, low 2).

**Verification Performed:**
- `pytest -q tests/test_kelly_and_watch.py tests/test_adapters_registry_consistency.py tests/test_api_and_integration.py tests/test_web_export_draw_rules.py` -- 299 passed, 0 failed.
- `python3 scripts/check_no_pii.py` -- exited 0 (PASSED).
- CLI spot checks (`br/mega-sena`, `br/mais-milionaria`, `br/dupla-sena`, `us/powerball`) -- all exited 0 with exact odds, current prices, and native currency symbols.
- Matrix Test Audit -- all rows K-01 through K-08 verified covered and passing.

**Residual Risks:**
- Lotomania exact `comb(100, 20) / comb(50, 20) = 11,372,635.885...` rounds to `1 in 11,372,636` in `format_kelly_report`, whereas `LotomaniaAdapter.rules.odds` records Caixa's truncated integer `11_372_635` (relative difference `< 10^-7`, negligible for Kelly allocation).
- `compute_solo_equity_factor` keeps its existing `estimated_bets=30_000_000.0` default heuristic across games; game-specific sales-volume modeling was outside the scope of this bugfix.
