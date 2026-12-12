---
title: 'Harden Fractional Kelly Odds, Multi-Draw Payouts, Validation, and Report Formatting'
type: bugfix
ticket: ''
created: '2026-12-12'
status: built
baseline_revision: '119aabfec797ad878b422d4826d5db94d8dde130'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - AGENTS.md
  - docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Commit `119aabf` inflates jackpot odds for non-jackpot bonus balls (`br/dia-de-sorte` and 60 supplementary-ball games in `data/registry.yaml`), assumes equal headline jackpots on both draws of `br/dupla-sena`, omits input validation and `--estimated-bets`, and renders misaligned or misleading labels in `format_kelly_report`.

**Approach:** Add declarative `bonus_required_for_jackpot` and `draw_payout_weights` to `DrawRules` (`bonus_required_for_jackpot` on `GameDefinition`/`data/registry.yaml`), default `br/dupla-sena` to conservative Draw-1-only weighting `(1.0, 0.0)` with optional `--secondary-jackpot`, validate inputs while exposing `--estimated-bets`, and fix alignment and Portuguese labels in `format_kelly_report`.

**Success signal:** Every registered game resolves exact jackpot odds and truthful EV/Kelly metrics with aligned terminal boxes, and invalid inputs fail explicitly with `ValueError` / exit code 2.

## Boundaries & Constraints

**Always:**
- Keep bonus-requirement and multi-draw weighting declarative on `DrawRules`, `GameDefinition`, and adapters (zero game-name conditionals in core Kelly/CLI).
- Gate bonus multiplication on `bonus_required_for_jackpot` in both `DrawRules.jackpot_odds` and `DrawRules.top_prize_probability()`.
- Default `br/dupla-sena` to `draw_payout_weights=(1.0, 0.0)`, reporting `p_single` (`1 / 15,890,700`) for weighted multi-draw games and adding exact linear EV `p_single * eff_secondary_jackpot` when `secondary_jackpot > 0`.
- Reject `secondary_jackpot` with `ValueError` (CLI exit 2) on single-draw games (`draws_per_event <= 1`) or `custom_p` overrides.
- Clamp valid `fraction` in `(0, 1]` into `[0.001, 0.10]`; reject `<= 0`, `> 1`, or non-finite values. Keep `estimated_bets=30_000_000.0` default (`0` disables co-winner dilution).
- Keep Portuguese labels in `format_kelly_report` while fixing alignment, `Multiplier` spelling, dynamic subspace, closing `)` on `f_safe`, adaptive precision for tiny positive `f*`, and cap wording (`Teto Fracionário : 5.0% da banca (máx)`).
- Preserve single-draw campaign-Kelly allocation (`br/mega-sena` at R$ 600M / R$ 2000 -> 16 tickets, R$ 96.00), No-PII, and Single CLI policies.

**Never:**
- Alter `web/public/data/rules/*.json`, `web/scripts/export-draw-rules.py`, `engine/modules/risk.py`, or `engine/swarm/kelly.py`.
- Mark `us/texas-two-step` as `bonus_required_for_jackpot: false` (its separate 1–35 Bonus Ball is required for the jackpot).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| KF-01 | Independent categorical bonus (`br/dia-de-sorte`) | `bonus_required_for_jackpot=False` | `jackpot_odds == 2_629_575`, `probability == 1 / comb(31, 7)`, `ticket_cost == 2.5` | None |
| KF-02 | Supplementary bonus (`ca/lotto-6-49`, `au/tattslotto`, `uk/lotto`, `be/lotto`) | `bonus_required_for_jackpot=False` in `registry.yaml` | `jackpot_odds == comb(N, k)` (`13,983,816`, `8,145,060`, `45,057,474`, `8,145,060`); `us/texas-two-step` stays `comb(35, 4) * 35` | None |
| KF-03 | Required separate bonus (`us/powerball`, `br/mais-milionaria`, `eu/euro-millions`) | Default `bonus_required_for_jackpot=True` | Unchanged `1 / (comb(N, k) * comb(Nb, kb))` | None |
| KF-04 | Weighted multi-draw (`br/dupla-sena`) | Default vs `--secondary-jackpot 3000000` | Default: `p == 1/15_890_700`, Draw-1-only EV, `1 in 15,890,700 (1º sorteio)`. With secondary: `p == 1/15_890_700`, `ev == p * solo_mult * (J1 + J2) - cost`, `Prêmio 2º Sorteio` + `1 in 15,890,700 (por sorteio, 2x)` | `< 0`, non-finite, single-draw, or `custom_p` -> `ValueError` (exit 2) |
| KF-05 | Equal-payout multi-draw (`draws_per_event=2`, `draw_payout_weights=None`) | No `secondary_jackpot`, no `custom_p` | Uses `top_prize_probability()` and renders `1 in X (2x)` | None |
| KF-06 | Report alignment & Portuguese labels | Positive/negative EV, `uniform`/`popular`/`anti-popular`, ISO currency | Identical visible width on every box row (`│` aligned); dynamic subspace, `Multiplier`, `f_safe)`, scientific `f*` when `0 < pct < 0.0001`, `da banca (máx)` | None |
| KF-07 | Input validation & `--estimated-bets` | Bad `jackpot`/`bankroll`/`fraction`/`subspace`/`estimated_bets`; `fraction=0.25`; `estimated_bets=0`; `bankroll=0` | `fraction=0.25` -> `0.10`; `estimated_bets=0` -> `solo_mult == 1.0`; `bankroll=0` -> 0 tickets | Invalid -> `ValueError` / CLI exit 2 |

</frozen-after-approval>

## Code Map

- `engine/adapters/__init__.py` -- `DrawRules` (L27-125): add `bonus_required_for_jackpot`, `draw_payout_weights`, and `single_draw_top_prize_probability()`.
- `engine/adapters/registry.py` -- `GameDefinition` (L20-51): add `bonus_required_for_jackpot: bool = True` and pass through `to_rules()`.
- `data/registry.yaml` -- Set `bonus_required_for_jackpot: false` on `br/dia-de-sorte` + 60 supplementary-ball games (55 `bonus_pool == pool_size` excluding `us/texas-two-step`, plus `be/lotto`, `ca/canadian-lotto-max`, `ca/quebec-49`, `ca/western-max`, `cl/loto`).
- `engine/adapters/br/dia_de_sorte.py` -- `DiaDeSorteAdapter.rules` (L15-25): set `bonus_required_for_jackpot=False` and `odds={7: 2_629_575}`.
- `engine/adapters/br/dupla_sena.py` -- `DuplaSenaAdapter.rules` (L15-24): set `draw_payout_weights=(1.0, 0.0)`.
- `engine/modules/kelly_bankroll.py` -- `KellyResult`, `compute_fractional_kelly`, `format_kelly_report`: validation, `estimated_bets`, `secondary_jackpot`, weighted multi-draw EV, and dynamic box rendering.
- `engine/cli/commands/kelly.py` & `engine/cli/main.py` (L1304-1317) -- Add `--estimated-bets` and `--secondary-jackpot` options.
- `tests/test_kelly_and_watch.py` -- Update Dupla Sena assertions and cover KF-01 through KF-07.

## Tasks & Acceptance

**Execution:**
- [x] `engine/adapters/__init__.py` -- Add `bonus_required_for_jackpot: bool = True`, `draw_payout_weights: tuple[float, ...] | None = None`, and `single_draw_top_prize_probability()`; gate bonus multiplication in `jackpot_odds` and `single_draw_top_prize_probability()` -- Fixes supplementary/independent bonus odds across the engine and exposes per-draw probability.
- [x] `engine/adapters/registry.py` -- Add `bonus_required_for_jackpot: bool = True` on `GameDefinition` and forward in `to_rules()` -- Propagates registry metadata into generic adapters.
- [x] `data/registry.yaml` -- Add `bonus_required_for_jackpot: false` to the 61 non-jackpot-bonus games listed in Code Map -- Fixes odds across all global supplementary-ball games.
- [x] `engine/adapters/br/dia_de_sorte.py` -- Set `bonus_required_for_jackpot=False` and `odds={7: 2_629_575}` -- Matches Caixa's official 7-hit odds.
- [x] `engine/adapters/br/dupla_sena.py` -- Set `draw_payout_weights=(1.0, 0.0)` -- Defaults Dupla Sena to conservative Draw-1-only EV.
- [x] `engine/modules/kelly_bankroll.py` -- Add full input validation, `estimated_bets`, `secondary_jackpot`, weighted multi-draw EV, backward-compatible `KellyResult` metadata (`subspace`, `estimated_bets`, `secondary_jackpot`, `weighted_multi_draw`), and dynamically aligned `format_kelly_report` -- Delivers accurate multi-draw EV, validation, and clean report formatting.
- [x] `engine/cli/commands/kelly.py` -- Expose `--estimated-bets` and `--secondary-jackpot` -- Adds CLI controls for volume and secondary draw prize.
- [x] `engine/cli/main.py` -- Mirror `--estimated-bets` and `--secondary-jackpot` on `kelly_cmd` -- Keeps `./p4lottery kelly` in sync.
- [x] `tests/test_kelly_and_watch.py` -- Update Dupla Sena tests and add unit + CLI tests for KF-01 through KF-07 (including exact per-line box width checks) -- Verifies all fixes and prevents regressions.

**Acceptance Criteria:**
- KF-AC1: WHEN `./p4lottery kelly` runs on `br/dia-de-sorte` or any supplementary-ball registry game (`ca/lotto-6-49`, `au/tattslotto`, `uk/lotto`), the CLI displays `1 in C(N, k)` without multiplying by the non-jackpot bonus pool.
- KF-AC2: WHEN `./p4lottery kelly` runs with any valid `--subspace`, EV sign, or `--secondary-jackpot`, every ASCII box line has equal visible width with aligned `│` borders and reflects the requested subspace.
- KF-AC3: WHEN `./p4lottery kelly` receives invalid `--jackpot`, `--bankroll`, `--fraction`, `--subspace`, `--estimated-bets`, or `--secondary-jackpot` (including on single-draw games), the CLI prints a clear error and exits with code 2.

## Implementation Notes

- Implemented all 9 tasks across `engine/adapters/__init__.py`, `engine/adapters/registry.py`, `data/registry.yaml`, `engine/adapters/br/dia_de_sorte.py`, `engine/adapters/br/dupla_sena.py`, `engine/modules/kelly_bankroll.py`, `engine/cli/commands/kelly.py`, `engine/cli/main.py`, and `tests/test_kelly_and_watch.py`.
- Added `_display_width` in `engine/modules/kelly_bankroll.py` (handling VS16 emoji `🏛️` and combining marks) and passed `soft_wrap=True` to Rich's `console.print` in `engine/cli/commands/kelly.py` so wide boxes never wrap or break borders.
- Verification passed: 329 tests (`pytest` across all 5 verification suites), `python3 scripts/check_no_pii.py`, all 5 CLI spot-checks, and Matrix Test Audit (KF-01 through KF-07 all covered and passing).
- Post-review patches applied (low-lambda solo-equity monotonicity and `markup=False` CLI error escaping); final verification passed with 332 tests and 0 PII violations.

## Plan Change Log

## Review Triage Log

### 2026-12-12 — Review pass
- verdicts: 3 findings — high 0, medium 2, low 1, false 0, maybe-false 0
- findings:
  - `[medium]` `[patch]` `engine/modules/kelly_bankroll.py:137-150` (`compute_solo_equity_factor`) clamped `adj_lam = max(0.05, lam * 0.35)`, breaking `anti-popular >= uniform >= popular` on low-volume draws reachable via `--estimated-bets` — Verified live (Mega-Sena at 1M bets gave `anti=0.985186 < popular=0.985217 < uniform=1.0`; Powerball at 10M bets gave `anti=0.992197 < uniform=1.0`); patching to `adj_lam = lam * 0.35` with unit test coverage.
  - `[medium]` `[patch]` `engine/cli/commands/kelly.py:50-52` (`kelly_cmd`) printed unescaped `ValueError` text inside Rich `[red]...[/red]` markup — Verified live (`--subspace "[/red]"` raised unhandled `rich.errors.MarkupError` with exit code 1 instead of exit code 2, violating `KF-AC3`); patching to `console.print(f"Invalid parameter: {exc}", style="red", markup=False)` with CLI test coverage.
  - `[low]` `[reject]` `engine/modules/kelly_bankroll.py:310-317, 337-338` (`format_kelly_report`) assumes `(1º sorteio)` / `"Prêmio 2º Sorteio"` when `secondary_jackpot` is omitted or `draws_per_event > 2` — Verified by inspection for synthetic multi-draw games with non-zero secondary `draw_payout_weights` or `draws_per_event > 2`, but rejected under low-impact rule because `br/dupla-sena` (`draws_per_event=2`, `(1.0, 0.0)`) is the only multi-draw game in the 224-game registry and fixing arbitrary weight display cleanly would add new fields to `KellyResult`.

## Design Notes

- **Single-draw helper:** `DrawRules.single_draw_top_prize_probability()` consolidates `draw_count`, `odds`, and `bonus_required_for_jackpot` logic; `top_prize_probability()` wraps it with `-expm1(draws_per_event * log1p(-p_single))` when `draws_per_event > 1`.
- **Weighted multi-draw Kelly:** Active when `custom_p is None` and `rules.draws_per_event > 1` and (`secondary_jackpot is not None` or `rules.draw_payout_weights is not None`). Let `p = rules.single_draw_top_prize_probability()`, `draw_prizes = [jackpot] + [secondary_jackpot] * (draws_per_event - 1)` (or `[jackpot * w for w in rules.draw_payout_weights]`), `combined_eff = sum(prize * solo_mult for prize in draw_prizes)`, `ev = p * combined_eff - ticket_cost`, and `b = max(0.0, (combined_eff - ticket_cost) / ticket_cost)`.
- **Box width:** Compute `inner_width = max(56, max(display_width(row) for row in rows) + 2)` and pad every row using visible display width (accounting for `🏛️` in the header) so `│` borders always align. Format positive `full_kelly_f`: `{pct:.2e}%` when `0 < pct < 0.0001`, else `{pct:.4f}%`.

## Verification

**Commands:**
- `pytest -q tests/test_kelly_and_watch.py tests/test_adapters_registry_consistency.py tests/test_api_and_integration.py tests/test_web_export_draw_rules.py tests/test_observatory.py` -- expected: 0 failures
- `python3 scripts/check_no_pii.py` -- expected: exits 0
- `./p4lottery kelly br/dia-de-sorte --jackpot 2000000 --bankroll 500` -- expected: `1 in 2,629,575`, R$ 2.50, aligned box
- `./p4lottery kelly ca/lotto-6-49 --jackpot 20000000 --bankroll 500` -- expected: `1 in 13,983,816`, CAD 2.00, aligned box
- `./p4lottery kelly br/mega-sena --jackpot 600000000 --bankroll 2000 --subspace uniform` -- expected: `(Subespaço Uniform)`, non-zero `f*`, aligned box
- `./p4lottery kelly br/dupla-sena --jackpot 40000000 --bankroll 1000` -- expected: `1 in 15,890,700 (1º sorteio)`, aligned box
- `./p4lottery kelly br/dupla-sena --jackpot 40000000 --secondary-jackpot 3000000 --bankroll 1000` -- expected: `Prêmio 2º Sorteio`, `1 in 15,890,700 (por sorteio, 2x)`, aligned box
