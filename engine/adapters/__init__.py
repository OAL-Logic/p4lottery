"""
Adapter interface — every lottery implements this contract.

A LotteryAdapter knows:
  - the rules of its lottery (ball count, ranges, bonus balls)
  - how to fetch historical draw data from its source
  - how to validate a candidate ticket

All adapters return a canonical DataFrame with columns:
    draw_id   int       sequential draw number
    date      datetime  draw date (UTC)
    numbers   list[int] main numbers drawn (sorted)
    bonus     list[int] bonus/powerball numbers (may be empty)
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, TYPE_CHECKING

if TYPE_CHECKING:
    import pandas as pd


@dataclass(frozen=True)
class DrawRules:
    """Immutable lottery rule definition."""

    name: str
    pick_count: int          # standard pick count (base bet)
    number_range: tuple[int, int]   # (min, max) inclusive
    bonus_count: int = 0
    bonus_range: tuple[int, int] | None = None
    prize_tiers: list[int] = field(default_factory=lambda: [4, 5, 6]) # Default for most games
    board_cols: int = 10     # standard visual board width (for patterns/mapping)
    
    # Financials & Odds (New in Sprint 1.1)
    ticket_price: float = 0.0
    currency: str = "USD"
    odds: dict[int, int] = field(default_factory=dict) # tier -> 1 in X odds (for base bet)
    
    # Multiple Bet support
    max_picks: int | None = None  # max numbers allowed in a single ticket
    draw_count: int | None = None  # winning numbers drawn when != pick_count (e.g. Lotomania: draw 20, pick 50)
    draws_per_event: int = 1       # independent winning draws evaluated per ticket (e.g. Dupla Sena: 2)
    bonus_required_for_jackpot: bool = True
    draw_payout_weights: tuple[float, ...] | None = None
    exact_zero_tier: bool = False  # True when 0-hit exact match is an official prize tier (e.g. Lotomania)

    @property
    def allowed_picks(self) -> list[int]:
        """Return list of allowed number of picks for a single ticket."""
        if self.max_picks:
            return list(range(self.pick_count, self.max_picks + 1))
        return [self.pick_count]

    def calculate_bet_cost(self, n_picked: int) -> float:
        """Calculate the price of a multiple bet with n numbers."""
        from math import comb
        if n_picked not in self.allowed_picks:
            raise ValueError(f"{n_picked} is not an allowed pick count for {self.name}")
        # A multiple bet of size N is equivalent to C(N, pick_count) base bets
        n_combinations = comb(n_picked, self.pick_count)
        return n_combinations * self.ticket_price

    @property
    def jackpot_odds(self) -> int:
        """Return the '1 in X' odds for the highest prize tier."""
        if self.odds:
            return self.odds[max(self.odds.keys())]
        from math import comb
        lo, hi = self.number_range
        n = hi - lo + 1
        k = self.pick_count
        m = self.draw_count if self.draw_count is not None else k
        bonus_factor = 1
        if self.bonus_required_for_jackpot and self.bonus_count > 0 and self.bonus_range:
            blo, bhi = self.bonus_range
            b_pool = bhi - blo + 1
            if b_pool >= self.bonus_count:
                bonus_factor = comb(b_pool, self.bonus_count)
        if m != k and 0 < m <= k <= n:
            return max(1, round((comb(n, m) * bonus_factor) / comb(k, m)))
        if m != k and 0 < k < m <= n:
            return max(1, round((comb(n, k) * bonus_factor) / comb(m, k)))
        base = comb(n, k) if n >= k else 1
        return base * bonus_factor

    def single_draw_top_prize_probability(self) -> float:
        """Return exact single-draw top-prize probability per ticket."""
        from math import comb

        lo, hi = self.number_range
        n = hi - lo + 1
        k = self.pick_count
        m = self.draw_count if self.draw_count is not None else k

        bonus_factor = 1
        if self.bonus_required_for_jackpot and self.bonus_count > 0 and self.bonus_range:
            blo, bhi = self.bonus_range
            b_pool = bhi - blo + 1
            if b_pool >= self.bonus_count:
                bonus_factor = comb(b_pool, self.bonus_count)

        if m != k and 0 < m <= k <= n:
            return (comb(k, m) / comb(n, m)) / bonus_factor
        if m != k and 0 < k < m <= n:
            return (comb(m, k) / comb(n, k)) / bonus_factor
        if self.odds:
            return 1.0 / self.odds[max(self.odds)]
        denom = comb(n, k) if n >= k else 1
        return 1.0 / (denom * bonus_factor)

    def top_prize_probability(self) -> float:
        """Return exact top-prize probability per ticket across all draws in one event."""
        from math import expm1, log1p

        p_single = self.single_draw_top_prize_probability()
        if self.draws_per_event > 1:
            if p_single >= 1.0:
                return 1.0
            return -expm1(self.draws_per_event * log1p(-p_single))
        return p_single

    def tier_probability(self, hits: int, is_top_tier: bool | None = None) -> float:
        """Return exact single-draw hypergeometric probability for `hits` main matches.

        Applies the bonus-ball multiplier on the top tier only when
        `bonus_required_for_jackpot` is True and a valid bonus pool exists.
        """
        from math import comb

        lo, hi = self.number_range
        pool_size = hi - lo + 1
        pick = self.pick_count
        drawn = self.draw_count if self.draw_count is not None else pick

        if (
            pool_size <= 0
            or pick <= 0
            or drawn <= 0
            or pick > pool_size
            or drawn > pool_size
            or hits < 0
            or hits > drawn
            or hits > pick
            or (pick - hits) > (pool_size - drawn)
        ):
            return 0.0

        denom = comb(pool_size, pick)
        if denom == 0:
            return 0.0

        prob = (comb(drawn, hits) * comb(pool_size - drawn, pick - hits)) / denom

        if is_top_tier is None:
            top_tier = max(self.prize_tiers) if self.prize_tiers else min(drawn, pick)
            is_top_tier = hits == top_tier

        if (
            is_top_tier
            and self.bonus_required_for_jackpot
            and self.bonus_count > 0
            and self.bonus_range
        ):
            blo, bhi = self.bonus_range
            b_size = bhi - blo + 1
            if b_size >= self.bonus_count:
                prob /= comb(b_size, self.bonus_count)

        return prob

    @staticmethod
    def calculate_combination_odds(n: int, k: int) -> int:
        """Helper to calculate C(n, k) — the '1 in X' odds for pick-k-from-n."""
        from math import comb
        return comb(n, k)

    def validate(self, numbers: list[int], bonus: list[int] | None = None) -> bool:
        """Return True if the ticket is valid under these rules."""
        lo, hi = self.number_range
        n_picked = len(numbers)
        
        if n_picked not in self.allowed_picks:
            return False
        if len(set(numbers)) != n_picked:
            return False  # duplicates
        if not all(lo <= n <= hi for n in numbers):
            return False
        if self.bonus_count > 0 and bonus is not None and len(bonus) > 0:
            if len(bonus) != self.bonus_count:
                return False
            blo, bhi = self.bonus_range  # type: ignore[misc]
            if not all(blo <= b <= bhi for b in bonus):
                return False
        return True


@dataclass
class Draw:
    """A single historical draw result."""

    draw_id: int
    date: str                   # ISO-8601 date string
    numbers: List[int]
    bonus: List[int] = field(default_factory=list)


class LotteryAdapter(ABC):
    """Base class for all lottery data adapters."""

    rules: DrawRules

    # ------------------------------------------------------------------
    # Required overrides
    # ------------------------------------------------------------------

    @abstractmethod
    def fetch(self, limit: int | None = None) -> pd.DataFrame:
        """
        Fetch historical draws from the lottery's data source.

        Parameters
        ----------
        limit : int | None
            If set, return only the *limit* most recent draws.

        Returns
        -------
        pd.DataFrame with columns:
            draw_id (int), date (datetime64[ns, UTC]), numbers (object/list[int]),
            bonus (object/list[int])
        """
        ...

    # ------------------------------------------------------------------
    # Helpers available to all adapters
    # ------------------------------------------------------------------

    def validate(self, numbers: list[int], bonus: list[int] | None = None) -> bool:
        return self.rules.validate(numbers, bonus)

    def to_dataframe(self, draws: list[Draw]) -> pd.DataFrame:
        """Convert a list of Draw objects into the canonical DataFrame."""
        import pandas as pd
        rows = [
            {
                "draw_id": d.draw_id,
                "date": pd.to_datetime(d.date, utc=True),
                "numbers": sorted(d.numbers),
                "bonus": d.bonus,
            }
            for d in draws
        ]
        df = pd.DataFrame(rows)
        if not df.empty:
            df = df.sort_values("draw_id").reset_index(drop=True)
        return df


class GenericLotteryAdapter(LotteryAdapter):
    """Generic adapter for lotteries defined in registry.yaml that use local storage or flat files."""

    def __init__(self, game_def):
        self.game_def = game_def
        self.rules = game_def.to_rules()

    def fetch(self, limit: int | None = None) -> pd.DataFrame:
        from engine._paths import PROJECT_ROOT
        from engine.modules.storage import storage
        from pathlib import Path
        import pandas as pd
        
        df = storage.load_draws(self.game_def.id, limit=limit)
        if df.empty and getattr(self.game_def, "draw_file", None):
            draw_path = Path(self.game_def.draw_file)
            if not draw_path.is_absolute() and not draw_path.exists():
                draw_path = PROJECT_ROOT / draw_path
            if draw_path.exists():
                from engine.cli.commands.import_drawings import parse_studio_file
                draws = parse_studio_file(draw_path, self.game_def.pick_count, self.game_def.bonus_count)
                df = self.to_dataframe(draws)
                if limit and not df.empty:
                    df = df.tail(limit)
        return df
