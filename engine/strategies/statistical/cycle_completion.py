"""
Cycle Completion Strategy 🚲
============================
Ranks the numbers that are still missing from the current cycle first.

A cycle closes when every number of the pool has appeared at least once.
This strategy answers one question: "which numbers would a cycle-based player
pick right now?" Missing numbers always outrank numbers already seen in the
current cycle. Inside each group, the number with more draws since its last hit
ranks higher.

Scientific limits
-----------------
Draws are independent. Each number keeps the chance ``k / P`` per draw whatever
its cycle state. Walk-forward tests on real histories found no significant lift:

* Mega-Sena 6/60,  N = 2892 draws: missing numbers hit 9.46 % vs 10.00 %
  expected (z = -1.71).
* Lotofacil 15/25, N = 3642 draws: missing numbers hit 60.39 % vs 60.00 %
  expected (z = +0.80).

Use this strategy to build tickets that match a cycle rule. Do not read the
score as a win probability. Run ``p4lottery cycle <game> --evidence`` to repeat
the null check on current data.

Game-agnostic: the pool comes from ``rules.number_range`` (any start, including
0). Bonus balls are ignored.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from engine.adapters import DrawRules
from engine.modules.cycle import cycle_state
from engine.strategies import BaseStrategy, register

_MISSING_FLOOR = 0.5     # every missing number scores at least this
_SEEN_CEILING = 0.49     # every seen number scores at most this


@register
class CycleCompletionStrategy(BaseStrategy):
    name = "cycle_completion"
    description = "🚲 Cycle Completion — numbers missing from the current cycle rank first"
    tier = "statistical"
    requires_history = 30

    def score(self, df: pd.DataFrame, rules: DrawRules, **kwargs: Any) -> dict[int, float]:
        lo, hi = rules.number_range
        pool = list(range(lo, hi + 1))
        state = cycle_state(df["numbers"].tolist(), pool)

        missing = set(state.missing)
        since = state.draws_since
        max_missing = max((since[n] for n in missing), default=0) or 1
        seen = [n for n in pool if n not in missing]
        max_seen = max((since[n] for n in seen), default=0) or 1

        scores: dict[int, float] = {}
        for n in pool:
            if n in missing:
                scores[n] = _MISSING_FLOOR + (1.0 - _MISSING_FLOOR) * since[n] / max_missing
            else:
                scores[n] = _SEEN_CEILING * since[n] / max_seen

        top = max(scores.values())
        if top > 0:
            scores = {n: s / top for n, s in scores.items()}
        return scores
