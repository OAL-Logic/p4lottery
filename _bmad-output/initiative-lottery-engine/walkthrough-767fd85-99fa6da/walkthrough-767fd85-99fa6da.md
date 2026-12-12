# Walkthrough: `767fd85..99fa6da`

Target: git commit range `767fd85..99fa6da` (9 commits, 42 files changed)
Current block: **Block 1 — Intent**

## Checklist

- [ ] **Block 1 — Intent** *(in-progress · current · unchanged)*
- [ ] **Block 2 — Broad strokes** *(unvisited · unchanged)*
- [ ] **Block 3 — Framework-free game lookup & CLI/API boundaries** *(unvisited · unchanged)*
- [ ] **Block 4 — Calibration service extraction & equivalence safety net** *(unvisited · unchanged)*
- [ ] **Block 5 — Declarative DrawRules odds & registry bonus metadata** *(unvisited · unchanged)*
- [ ] **Block 6 — Fractional Kelly pricing, multi-draw EV, validation & report formatting** *(unvisited · unchanged)*
- [ ] **Block 7 — Periphery: Backlog stories, plans & changelog** *(unvisited · unchanged)*

---

## Block 1 — Intent

*(Status: in-progress · current · unchanged)*

This range merges three workstreams into `main`:

1. **Calibration and game lookup services (Story 16.1, `7e876f1`):**
   > Game lookup becomes framework-free and raises a typed error, and the calibrate command and endpoint both call one calibration service. The backtest service stops importing the CLI.
   >
   > *(Verbatim from [story-calibration-and-game-lookup-run-from-the-services-module.md](../tickets/epic-engine-services-interface/tickets/story-calibration-and-game-lookup-run-from-the-services-module.md#L27-L29).)*

2. **Fractional Kelly pricing, odds, multi-draw, validation & report hardening (`119aabf`, `99fa6da`):**
   - Replace `kelly_bankroll.py`'s hardcoded 4-game odds table and stale ticket prices (`R$ 5.00` Mega-Sena, silent Mega-Sena fallback for unknown/other games) with dynamic resolution via `DrawRules`, `engine/services/games.py`, and `engine/modules/pricing.py`.
   - Fix non-jackpot supplementary bonus-ball inflation (`br/dia-de-sorte` and 60 supplementary-ball games in `data/registry.yaml`), default `br/dupla-sena` to conservative Draw-1-only weighting with optional `--secondary-jackpot`, add strict input validation and `--estimated-bets`, and fix ASCII box alignment and labels in `format_kelly_report`.
   - *(Source: [plan-kelly-pricing-odds-fix.md](../plan-kelly-pricing-odds-fix.md#L25-L29) and [plan-kelly-pricing-odds-fix-2.md](../plan-kelly-pricing-odds-fix-2.md#L22-L28).)*

3. **Backlog planning updates (`9bfb30b..8f9181c`):**
   - Add four backlog stories (two Analytics help-panel i18n slices, `news` live data defaults, `omni`/`dispatch` default date/time) and append a click-tree check to six existing help-panel stories.
   - *(Source: commit messages `9bfb30b`, `82067f7`, `ec5d81a`, `5e63ec9`, `8f9181c`.)*

---

## Block 2 — Broad strokes

*(Status: unvisited · unchanged)*

The code changes establish a clean framework-free service seam (`engine/services/`) for game lookup and calibration, then build a game-agnostic Fractional Kelly pricing and probability engine directly on top of that seam and `DrawRules`. Open these five entry points in order to grasp the full mechanism:

1. [engine/services/games.py:40](../../../engine/services/games.py#L40) — Framework-free `get_game_adapter()` and `UnknownGameError` that remove Typer/Rich imports from services and the API.
2. [engine/services/calibration.py:177](../../../engine/services/calibration.py#L177) — Pure `run_calibration()` returning `CalibrationResult` with typed errors and a progress hook shared by CLI and API.
3. [engine/api/main.py:293](../../../engine/api/main.py#L293) — FastAPI background calibration job and HTTP 404 mapping for unknown games across lookup and backtest routes.
4. [engine/adapters/__init__.py:67](../../../engine/adapters/__init__.py#L67) — Extended `DrawRules` (`draw_count`, `draws_per_event`, `bonus_required_for_jackpot`, `draw_payout_weights`) and exact `single_draw_top_prize_probability()` / `top_prize_probability()`.
5. [engine/modules/kelly_bankroll.py:153](../../../engine/modules/kelly_bankroll.py#L153) — Dynamic Kelly allocator replacing hardcoded tables with `DrawRules` + pricing lookup, weighted multi-draw EV, strict validation, and dynamic-width ASCII reporting.

---

## Block 3 — Framework-free game lookup & CLI/API boundaries

*(Status: unvisited · unchanged)*

`ADAPTER_MAP` and adapter resolution moved out of `engine/cli/utils.py` into `engine/services/games.py` so service modules and FastAPI no longer pull in Typer or Rich. Callers translate `UnknownGameError` at their own boundary: the CLI prints the existing localized "not available" message and exits with code 1, while FastAPI maps it to HTTP 404 (fixing a previous HTTP 500 on `/backtest`). An AST import-guard test locks `engine/services/` against future CLI/UI/web imports.

- Service lookup and typed error: [engine/services/games.py:24-80](../../../engine/services/games.py#L24-L80)
- CLI wrapper, `report_unknown_game`, and `ADAPTER_MAP` re-export: [engine/cli/utils.py:27](../../../engine/cli/utils.py#L27), [engine/cli/utils.py:199-214](../../../engine/cli/utils.py#L199-L214)
- Backtest service switched off CLI helper: [engine/services/backtest.py:19](../../../engine/services/backtest.py#L19), [engine/services/backtest.py:219](../../../engine/services/backtest.py#L219)
- API lookup (`_adapter_or_404`, `list_games`) and `/backtest` 404 handler: [engine/api/main.py:44-49](../../../engine/api/main.py#L44-L49), [engine/api/main.py:88](../../../engine/api/main.py#L88), [engine/api/main.py:201-202](../../../engine/api/main.py#L201-L202)
- Lookup and AST import-guard tests: [tests/test_services_games.py](../../../tests/test_services_games.py), [tests/test_services_import_guard.py](../../../tests/test_services_import_guard.py)

---

## Block 4 — Calibration service extraction & equivalence safety net

*(Status: unvisited · unchanged)*

The out-of-sample walk-forward calibration loop, strategy preset expansion, simulated prize helpers, and ranking moved verbatim into `engine/services/calibration.py`. The service writes nothing to stdout, reports progress via `on_progress`, returns `CalibrationResult` (`CalibrationRow` list + metadata), and raises typed `CalibrationError` subclasses carrying skipped strategies. The CLI becomes a thin renderer/exporter (leaving `_save_cache` untouched per Story 16.1 constraints), the API runs the service in a background task without importing `engine.cli.commands.calibrate`, and synthetic frozen histories across three archetypes prove byte-for-byte numerical and CLI equivalence against pre-change goldens.

- Calibration service, dataclasses, and typed errors: [engine/services/calibration.py:82-155](../../../engine/services/calibration.py#L82-L155), [engine/services/calibration.py:160-330](../../../engine/services/calibration.py#L160-L330)
- Thin CLI command and deferred status spinner: [engine/cli/commands/calibrate.py:46-121](../../../engine/cli/commands/calibrate.py#L46-L121)
- API background job and endpoint: [engine/api/main.py:293-321](../../../engine/api/main.py#L293-L321)
- Unit, API, and golden equivalence test suite: [tests/test_services_calibration.py](../../../tests/test_services_calibration.py), [tests/test_calibration_equivalence.py](../../../tests/test_calibration_equivalence.py), [tests/test_api_calibrate.py](../../../tests/test_api_calibrate.py), [tests/calibration_frozen.py](../../../tests/calibration_frozen.py)
- Synthetic frozen fixtures and pre-change goldens: [tests/fixtures/calibration/generate_history.py](../../../tests/fixtures/calibration/generate_history.py), [tests/fixtures/calibration/golden_pre_change.json](../../../tests/fixtures/calibration/golden_pre_change.json), [tests/fixtures/calibration/history_lotofacil.json](../../../tests/fixtures/calibration/history_lotofacil.json), [tests/fixtures/calibration/history_mega_sena.json](../../../tests/fixtures/calibration/history_mega_sena.json), [tests/fixtures/calibration/history_powerball.json](../../../tests/fixtures/calibration/history_powerball.json)

---

## Block 5 — Declarative DrawRules odds & registry bonus metadata

*(Status: unvisited · unchanged)*

To eliminate hardcoded odds and per-game conditionals (ADR-0004), `DrawRules` now declares `draw_count`, `draws_per_event`, `bonus_required_for_jackpot`, and `draw_payout_weights`, and computes exact probabilities across pick-vs-draw games (`draw_count < pick_count` like Lotomania and `draw_count > pick_count` Keno-style), optional/supplementary bonus balls, and multi-draw events (via `-expm1(draws_per_event * log1p(-p_single))`). `GameDefinition` forwards `bonus_required_for_jackpot` from `data/registry.yaml`, where 61 non-jackpot bonus games are marked `false` while required-bonus games (including `us/texas-two-step`) remain `true`.

- `DrawRules` fields, `jackpot_odds`, `single_draw_top_prize_probability()`, and `top_prize_probability()`: [engine/adapters/__init__.py:45-123](../../../engine/adapters/__init__.py#L45-L123)
- `GameDefinition.bonus_required_for_jackpot` passthrough: [engine/adapters/registry.py:39](../../../engine/adapters/registry.py#L39), [engine/adapters/registry.py:52](../../../engine/adapters/registry.py#L52)
- Brazilian adapter declarations: [engine/adapters/br/dia_de_sorte.py:18-25](../../../engine/adapters/br/dia_de_sorte.py#L18-L25), [engine/adapters/br/dupla_sena.py:16-23](../../../engine/adapters/br/dupla_sena.py#L16-L23), [engine/adapters/br/lotomania.py:15-24](../../../engine/adapters/br/lotomania.py#L15-L24)
- Registry metadata (`bonus_required_for_jackpot: false` added to 61 games — e.g. `br/dia-de-sorte` at [data/registry.yaml:154](../../../data/registry.yaml#L154) and `au/monday-wednesday-lotto` at [data/registry.yaml:249](../../../data/registry.yaml#L249)): [data/registry.yaml](../../../data/registry.yaml)

---

## Block 6 — Fractional Kelly pricing, multi-draw EV, validation & report formatting

*(Status: unvisited · unchanged)*

`engine/modules/kelly_bankroll.py` drops `DEFAULT_ODDS` and `DEFAULT_TICKET_COSTS`, resolving canonical game IDs via `registry.get_game` + `get_game_adapter` (raising `UnknownGameError` unless both `custom_p` and `custom_ticket_cost` are provided) and ticket prices via override → `get_lottery_pricing` → `rules.ticket_price`. Weighted multi-draw games (like `br/dupla-sena` with `(1.0, 0.0)`) evaluate Draw-1-only EV by default and add linear secondary-draw EV when `secondary_jackpot` is supplied; `compute_solo_equity_factor` drops its `0.05` floor on `adj_lam` to keep `anti-popular >= uniform >= popular` monotonic at low volume. Inputs are validated strictly (`ValueError` → CLI exit 2 with `markup=False`), and `format_kelly_report` computes Unicode display widths (`_display_width`) so every box row aligns cleanly across currencies, subspaces, and tiny scientific-notation `f*` values.

- Ticket cost resolver and solo-equity monotonicity fix: [engine/modules/kelly_bankroll.py:92-150](../../../engine/modules/kelly_bankroll.py#L92-L150)
- `compute_fractional_kelly` validation, dynamic resolution, and weighted multi-draw EV: [engine/modules/kelly_bankroll.py:153-302](../../../engine/modules/kelly_bankroll.py#L153-L302)
- `_display_width` and dynamically aligned `format_kelly_report`: [engine/modules/kelly_bankroll.py:49-65](../../../engine/modules/kelly_bankroll.py#L49-L65), [engine/modules/kelly_bankroll.py:305-401](../../../engine/modules/kelly_bankroll.py#L305-L401)
- CLI options (`--ticket-cost`, `--estimated-bets`, `--secondary-jackpot`) and error handling: [engine/cli/commands/kelly.py:25-56](../../../engine/cli/commands/kelly.py#L25-L56), [engine/cli/main.py:1304-1328](../../../engine/cli/main.py#L1304-L1328)
- Unit and CLI test matrix (K-01–K-08, KF-01–KF-07): [tests/test_kelly_and_watch.py](../../../tests/test_kelly_and_watch.py)

---

## Block 7 — Periphery: Backlog stories, plans & changelog

*(Status: unvisited · unchanged)*

- [CHANGELOG.md:15-20](../../../CHANGELOG.md#L15-L20) — Records Story 16.1 under Unreleased.
- [plan-kelly-pricing-odds-fix.md](../plan-kelly-pricing-odds-fix.md) — First Kelly bugfix plan, triage log, and run summary (`119aabf`).
- [plan-kelly-pricing-odds-fix-2.md](../plan-kelly-pricing-odds-fix-2.md) — Second Kelly hardening plan, triage log, and run summary (`99fa6da`).
- [story-calibration-and-game-lookup-run-from-the-services-module-plan.md](../tickets/epic-engine-services-interface/tickets/story-calibration-and-game-lookup-run-from-the-services-module-plan.md) — Story 16.1 implementation plan and notes.
- [story-calibration-and-game-lookup-run-from-the-services-module-plan-quick.md](../tickets/epic-engine-services-interface/tickets/story-calibration-and-game-lookup-run-from-the-services-module-plan-quick.md) — Stand-alone quick-lens review prompt generated for Story 16.1.
- [story-analytics-help-panel-part-two-numbers-and-tickets-print-their-help-in-the-language.md](../../backlog/story-analytics-help-panel-part-two-numbers-and-tickets-print-their-help-in-the-language.md) — New backlog story for Analytics help panel i18n (part two).
- [story-analytics-help-panel-part-three-graphs-fringe-theories-and-labs-print-their-help-in-the-language.md](../../backlog/story-analytics-help-panel-part-three-graphs-fringe-theories-and-labs-print-their-help-in-the-language.md) — New backlog story for Analytics help panel i18n (part three).
- [story-news-prints-the-next-draw-estimated-jackpot-and-lunar-illumination-from-live-data.md](../../backlog/story-news-prints-the-next-draw-estimated-jackpot-and-lunar-illumination-from-live-data.md) — New backlog story to replace static values in `news`.
- [story-omni-and-dispatch-default-to-the-next-draw-date-and-the-draw-time.md](../../backlog/story-omni-and-dispatch-default-to-the-next-draw-date-and-the-draw-time.md) — New backlog story for `omni` and `dispatch` default date/time.
- Six existing help-panel backlog stories updated with a click-tree check (plus Primary unpinning stale `omni` defaults):
  - [story-betting-help-panel-part-one-wheels-portfolios-and-sizing-print-their-help-in-the-language.md](../../backlog/story-betting-help-panel-part-one-wheels-portfolios-and-sizing-print-their-help-in-the-language.md)
  - [story-betting-help-panel-part-two-forecasts-advice-and-dispatch-print-their-help-in-the-language.md](../../backlog/story-betting-help-panel-part-two-forecasts-advice-and-dispatch-print-their-help-in-the-language.md)
  - [story-monitoring-help-panel-commands-print-their-help-in-the-language.md](../../backlog/story-monitoring-help-panel-commands-print-their-help-in-the-language.md)
  - [story-primary-help-panel-commands-print-their-help-in-the-language.md](../../backlog/story-primary-help-panel-commands-print-their-help-in-the-language.md)
  - [story-system-help-panel-commands-print-their-help-in-the-language.md](../../backlog/story-system-help-panel-commands-print-their-help-in-the-language.md)
  - [story-verification-help-panel-commands-print-their-help-in-the-language.md](../../backlog/story-verification-help-panel-commands-print-their-help-in-the-language.md)
