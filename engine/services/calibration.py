"""
Calibration Service 🎯
======================
Empirical strategy calibration — ranks strategies by real hit rates against
historical draws rather than statistical proxies.

Framework-agnostic: no Typer, Rich or FastAPI, and no terminal output. The CLI
renders the result (engine/cli/commands/calibrate.py). The API runs the same
function in a background task (engine/api/main.py).

Algorithm (strict out-of-sample)
---------------------------------
For each target draw d in the last N draws:
  1. Training data = all draws BEFORE d (no lookahead)
  2. Run strategy.suggest() on training data → top pick_count numbers
  3. Count hits = |predicted ∩ actual|

Aggregate across all target draws:
  • mean_hits  — average match count
  • hit_rate   — mean_hits / pick_count  (fraction of picks that matched)
  • baseline   — expected random hit rate = pick_count / pool_size
  • lift       — hit_rate / baseline  (> 1 = above random)
  • lift_pct   — (lift − 1) × 100

Comparison
----------
  Leaderboard:  statistical proxies (stability × discrimination)
  Calibrate:    real outcomes (did the strategy's picks appear?)

These are complementary — a strategy can score well on one but not the other.
High lift with low leaderboard score = overfitted. High leaderboard score with
lift ≈ 1 = statistically clean but not predictive.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np
import pandas as pd

from engine.services.games import get_game_adapter
from engine.strategies import STRATEGY_PRESETS, get_strategy, list_strategies

# --- Typical Prizes and Payout Helpers ---
_TYPICAL_LOWER: dict[str, dict[int, float]] = {
    "br/mega-sena":  {4: 1_400.0,  5: 36_000.0, 6: 10_000_000.0},
    "br/lotofacil":  {11: 6.0, 12: 25.0, 13: 120.0, 14: 1_200.0, 15: 1_500_000.0},
    "us/powerball":  {3: 7.0,    4: 100.0, 5: 1_000_000.0, 6: 40_000_000.0},
    "us/megamillions": {3: 10.0, 4: 150.0, 5: 1_000_000.0, 6: 40_000_000.0},
}


def _hyp_prob(pool: int, pick: int, match: int) -> float:
    from math import comb
    denom = comb(pool, pick)
    if denom == 0:
        return 0.0
    numer = comb(pick, match) * comb(pool - pick, pick - match)
    return numer / denom


def calculate_simulated_prize(game_id: str, hits: int, rules: Any) -> float:
    prizes = _TYPICAL_LOWER.get(game_id, {})
    if hits in prizes:
        return prizes[hits]
    if hits in rules.prize_tiers:
        lo, hi = rules.number_range
        pool = hi - lo + 1
        pick = rules.pick_count
        prob = _hyp_prob(pool, pick, hits)
        if prob > 0:
            return min(10_000_000.0, rules.ticket_price * 0.5 / prob)
    return 0.0


# --- Results and errors ---


@dataclass
class CalibrationRow:
    """The figures of one strategy over all target draws."""

    name: str
    mean_hits: float
    std: float
    hit_rate: float
    lift: float
    lift_pct: float
    best: int
    profit: float
    roi: float
    precision: float
    n: int


@dataclass
class CalibrationResult:
    """The ranked rows of one calibration run, with the game facts a caller needs to show them.

    `strategies` lists every strategy that was tested, in first-seen order.
    `skipped` lists the names that were not available. `rows` holds one row for
    each strategy that produced a result, best first.
    """

    game_name: str
    strategies: list[str]
    n_targets: int
    baseline: float
    pick_count: int
    pool_size: int
    currency: str
    skipped: list[str] = field(default_factory=list)
    rows: list[CalibrationRow] = field(default_factory=list)


class CalibrationError(Exception):
    """Base class of the calibration errors. `skipped` lists the names that were not available."""

    def __init__(self, message: str, skipped: list[str] | None = None) -> None:
        super().__init__(message)
        self.skipped = list(skipped or [])


class NoValidStrategiesError(CalibrationError):
    """Raised when no strategy in the selection is available."""

    def __init__(self, skipped: list[str] | None = None) -> None:
        super().__init__("No valid strategies.", skipped)


class NotEnoughHistoryError(CalibrationError):
    """Raised when no target draw has the minimum number of earlier draws."""

    def __init__(self, needed: int, available: int, skipped: list[str] | None = None) -> None:
        self.needed = needed
        self.available = available
        super().__init__(f"Not enough draws. Need ≥{needed}, have {available}.", skipped)


class NoResultsError(CalibrationError):
    """Raised when no strategy produced a result on any target draw.

    `strategies` and `n_targets` hold what the run tested.
    """

    def __init__(
        self, strategies: list[str], n_targets: int, skipped: list[str] | None = None
    ) -> None:
        self.strategies = list(strategies)
        self.n_targets = n_targets
        super().__init__("No results produced.", skipped)


# --- Service ---


def expand_strategies(selection: str) -> list[str]:
    """Expand a comma-separated selection into strategy names.

    `all` gives every registered strategy and a preset name gives its members.
    Each name appears once, in first-seen order.
    """
    names: list[str] = []
    for name in (s.strip() for s in selection.split(",") if s.strip()):
        if name == "all":
            names.extend([s["name"] for s in list_strategies()])
        elif name in STRATEGY_PRESETS:
            names.extend(STRATEGY_PRESETS[name])
        else:
            names.append(name)
    return list(dict.fromkeys(names))


def run_calibration(
    lottery: str,
    *,
    draws: int = 15,
    strategies: str = "default",
    window: int = 50,
    min_training: int = 30,
    metric: str = "lift",
    history: pd.DataFrame | None = None,
    on_progress: Callable[[int, int, str], None] | None = None,
) -> CalibrationResult:
    """Test each strategy on the last `draws` draws of `lottery`, one draw at a time.

    "Blind" testing: a strategy sees only the draws before the target draw,
    at most `window` of them. A target draw with fewer than `min_training`
    earlier draws is not tested. A strategy that raises an error on a target
    draw leaves that draw out of its figures.

    `history` is the draw frame. When it is `None`, the function reads it with
    `adapter.fetch()`. `on_progress(position, total, strategy)` runs before
    each strategy on each target draw; `position` counts from 1.

    Raise `UnknownGameError`, `NoValidStrategiesError`, `NotEnoughHistoryError`
    or `NoResultsError`. Rank rows by `metric`: lift, hits, profit, roi or
    precision. Any other value ranks by lift.
    """
    adapter = get_game_adapter(lottery)
    df = history if history is not None else adapter.fetch()
    rules = adapter.rules
    lo, hi = rules.number_range
    pool_size = hi - lo + 1
    pick_count = rules.pick_count

    # Resolve strategy list (Smart Expansion)
    strat_names = expand_strategies(strategies)

    # Validate strategies up front
    valid: list[str] = []
    skipped: list[str] = []
    for name in strat_names:
        try:
            get_strategy(name)
            valid.append(name)
        except Exception:
            skipped.append(name)
    strat_names = valid

    if not strat_names:
        raise NoValidStrategiesError(skipped)

    # Select target draws (last N, with enough training history before each)
    all_rows = df.reset_index(drop=True)
    n_total  = len(all_rows)
    target_indices: list[int] = []
    for i in range(n_total - draws, n_total):
        if i < min_training:
            continue
        target_indices.append(i)

    if not target_indices:
        raise NotEnoughHistoryError(draws + min_training, n_total, skipped)

    n_targets = len(target_indices)

    # Random baseline: expected hits when randomly picking pick_count from pool
    baseline = pick_count * pick_count / pool_size  # E[hits] if strategy == random

    # ── Main calibration loop ─────────────────────────────────────────────────
    results: dict[str, list[int]] = defaultdict(list)

    for t_idx, target_pos in enumerate(target_indices):
        target_row   = all_rows.iloc[target_pos]
        actual_nums  = set(target_row["numbers"])
        # Training: draws strictly before target_pos, capped at window
        train_start  = max(0, target_pos - window)
        train_df     = all_rows.iloc[train_start:target_pos]

        if len(train_df) < min_training:
            continue

        for name in strat_names:
            if on_progress is not None:
                on_progress(t_idx + 1, n_targets, name)
            try:
                strat  = get_strategy(name)
                res    = strat.suggest(train_df, rules, count=1, temperature=0.0)
                ticket = sorted(res.tickets[0]) if res.tickets else []
                hits   = len(set(ticket) & actual_nums)
                results[name].append(hits)
            except Exception:
                pass

    if not results:
        raise NoResultsError(strat_names, n_targets, skipped)

    # ── Build ranked table ────────────────────────────────────────────────────
    rows: list[CalibrationRow] = []
    for name, hit_list in results.items():
        if not hit_list:
            continue
        mean_h  = float(np.mean(hit_list))
        std_h   = float(np.std(hit_list))
        hr      = mean_h / pick_count
        lift    = hr / (baseline / pick_count) if baseline > 0 else 1.0
        lift_pct = (lift - 1.0) * 100.0
        best    = max(hit_list)
        n       = len(hit_list)

        # Simulated financials
        ticket_cost = rules.ticket_price if rules.ticket_price > 0 else 1.0
        total_payout = sum(calculate_simulated_prize(lottery, h, rules) for h in hit_list)
        total_cost = len(hit_list) * ticket_cost
        profit = total_payout - total_cost
        roi = (total_payout / total_cost * 100.0) if total_cost > 0 else 0.0

        # Precision metric (hypergeometric/exponential weighting of hits)
        min_win_tier = min(rules.prize_tiers) if rules.prize_tiers else 3
        precision = float(np.mean([2**(h - min_win_tier + 1) if h >= min_win_tier else 0.0 for h in hit_list]))

        rows.append(CalibrationRow(
            name=name,
            mean_hits=mean_h,
            std=std_h,
            hit_rate=hr,
            lift=lift,
            lift_pct=lift_pct,
            best=best,
            profit=profit,
            roi=roi,
            precision=precision,
            n=n,
        ))

    # Sort by chosen metric
    sort_key = (
        "profit" if metric == "profit"
        else "roi" if metric == "roi"
        else "precision" if metric == "precision"
        else "mean_hits" if metric == "hits"
        else "lift"
    )
    rows.sort(key=lambda r: getattr(r, sort_key), reverse=True)

    return CalibrationResult(
        game_name=rules.name,
        strategies=strat_names,
        n_targets=n_targets,
        baseline=baseline,
        pick_count=pick_count,
        pool_size=pool_size,
        currency=rules.currency,
        skipped=skipped,
        rows=rows,
    )
