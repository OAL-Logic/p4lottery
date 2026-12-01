"""
Cycle Module 🚲
===============
Game-agnostic cycle bookkeeping for any single-pool lottery.

Definitions
-----------
A *cycle* is the shortest run of consecutive draws in which every number of the
pool appears at least once. When the last missing number appears, the cycle
closes and a new cycle starts with an empty ``seen`` set.

Mathematical properties (exact)
-------------------------------
Each draw is a uniform random ``k``-subset of a pool of ``P`` numbers, and draws
are independent. Therefore:

* The chance that one given number appears in the next draw is ``k / P``,
  whatever its cycle state.
* The chance that ``m`` missing numbers are all covered within ``W`` draws is

      sum_{j=0..m} (-1)^j * C(m, j) * (C(P - j, k) / C(P, k)) ** W

  (inclusion-exclusion over the numbers that stay absent). This module
  evaluates the sum with exact rational arithmetic.

Empirical results (heuristic layer)
-----------------------------------
``missing_hit_evidence`` runs a walk-forward null check. For each draw it uses
only earlier draws to find the missing numbers, and it measures the share of
them that appear. The expected share under independence is ``k / P``. A
cycle-based pick shows an edge only if the observed share differs from
``k / P`` with a large ``|z|`` on out-of-sample data.

The module never reads ``rules.bonus_*``. Bonus balls do not take part in the
cycle. Pools may start at any integer, including 0.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from fractions import Fraction
from typing import Callable, Iterable, Sequence

import numpy as np


@dataclass(frozen=True)
class CycleState:
    """Snapshot of the cycle bookkeeping after the last draw."""

    completed_lengths: list[int]
    current_length: int
    missing: list[int]
    draws_since: dict[int, int]


@dataclass(frozen=True)
class MissingHitEvidence:
    """Result of the walk-forward null check on missing numbers."""

    n_draws: int
    mean_missing: float
    observed: float
    expected: float
    z: float


@dataclass(frozen=True)
class CycleTicket:
    """One ticket built from the cycle state."""

    numbers: list[int]
    overdue_sum: int      # sum of draws-since-last-hit over the ticket numbers
    total: int            # sum of the ticket numbers
    odd_count: int


def _pool_set(pool: Iterable[int]) -> set[int]:
    return set(pool)


def missing_before_each_draw(draws: Sequence[Sequence[int]], pool: Iterable[int]) -> list[list[int]]:
    """Return, for each draw ``t``, the numbers missing from the cycle before ``t``.

    Only draws ``0..t-1`` influence entry ``t``. Entry 0 holds the whole pool.
    """
    pool_set = _pool_set(pool)
    seen: set[int] = set()
    out: list[list[int]] = []
    for draw in draws:
        out.append(sorted(pool_set - seen))
        seen.update(n for n in draw if n in pool_set)
        if seen >= pool_set:
            seen = set()
    return out


def cycle_state(draws: Sequence[Sequence[int]], pool: Iterable[int]) -> CycleState:
    """Compute completed cycle lengths, the current cycle and per-number gaps."""
    pool_list = sorted(_pool_set(pool))
    pool_set = set(pool_list)
    n_draws = len(draws)

    completed: list[int] = []
    start = 0
    seen: set[int] = set()
    last_hit: dict[int, int] = {n: -1 for n in pool_list}

    for i, draw in enumerate(draws):
        for n in draw:
            if n in pool_set:
                last_hit[n] = i
                seen.add(n)
        if seen >= pool_set:
            completed.append(i - start + 1)
            start = i + 1
            seen = set()

    draws_since = {
        n: (n_draws - 1 - last_hit[n]) if last_hit[n] >= 0 else n_draws
        for n in pool_list
    }
    return CycleState(
        completed_lengths=completed,
        current_length=n_draws - start,
        missing=sorted(pool_set - seen),
        draws_since=draws_since,
    )


def cycle_close_probability(missing_count: int, pick_count: int, pool_size: int, draws_ahead: int) -> float:
    """Exact probability that ``missing_count`` numbers are all drawn within ``draws_ahead`` draws.

    Assumes independent uniform draws of ``pick_count`` numbers from ``pool_size``.
    Returns a float rounded from an exact rational value.
    """
    if not 1 <= pick_count <= pool_size:
        raise ValueError(f"pick_count must be in [1, {pool_size}], got {pick_count}")
    if not 0 <= missing_count <= pool_size:
        raise ValueError(f"missing_count must be in [0, {pool_size}], got {missing_count}")
    if draws_ahead < 0:
        raise ValueError("draws_ahead must be >= 0")
    if missing_count == 0:
        return 1.0
    if draws_ahead == 0:
        return 0.0

    total = math.comb(pool_size, pick_count)
    acc = Fraction(0)
    for j in range(missing_count + 1):
        avoid = math.comb(pool_size - j, pick_count) if pool_size - j >= pick_count else 0
        term = math.comb(missing_count, j) * Fraction(avoid, total) ** draws_ahead
        acc += -term if j % 2 else term
    return float(acc)


def missing_hit_evidence(
    draws: Sequence[Sequence[int]],
    pool: Iterable[int],
    pick_count: int,
    warmup: int = 200,
) -> MissingHitEvidence:
    """Walk-forward check: do cycle-missing numbers appear more often than ``k / P``?

    ``z`` standardises the mean share of hit missing numbers against ``k / P``,
    using the per-draw standard error. The value is a null check. It does not
    estimate a tradable edge.
    """
    pool_list = sorted(_pool_set(pool))
    pool_size = len(pool_list)
    expected = pick_count / pool_size

    before = missing_before_each_draw(draws, pool_list)
    shares: list[float] = []
    sizes: list[int] = []
    for t in range(max(0, warmup), len(draws)):
        missing = before[t]
        if not missing:
            continue
        drawn = set(draws[t])
        shares.append(sum(1 for n in missing if n in drawn) / len(missing))
        sizes.append(len(missing))

    if len(shares) < 2:
        raise ValueError("Not enough draws after warm-up to run the evidence check")

    n = len(shares)
    mean = sum(shares) / n
    var = sum((s - mean) ** 2 for s in shares) / (n - 1)
    se = math.sqrt(var / n)
    z = (mean - expected) / se if se > 0 else 0.0
    return MissingHitEvidence(
        n_draws=n,
        mean_missing=sum(sizes) / n,
        observed=mean,
        expected=expected,
        z=z,
    )


def rank_cycle_tickets(
    state: CycleState,
    pool: Iterable[int],
    pick_count: int,
    draws: Sequence[Sequence[int]],
    validate: Callable[[list[int]], bool],
    top: int = 3,
    max_candidates: int = 2_000_000,
    scan_limit: int = 300_000,
) -> list[CycleTicket]:
    """Return up to ``top`` filter-passing tickets that follow the cycle.

    Construction rule (deterministic):

    * If at most ``pick_count`` numbers are missing, all of them are forced into
      the ticket and the rest come from the other numbers.
    * Otherwise the ticket uses only missing numbers.

    Candidates are ranked by (1) the largest sum of draws since last hit,
    (2) the sum closest to the historical mean draw sum, and (3) the odd count
    closest to the historical mean. The first ``top`` candidates that pass
    ``validate`` are returned. Candidates come from the most overdue numbers.
    Their count stays below ``max_candidates``. Ranking is a convention for
    picking among equal-probability tickets. It does not raise any win chance.
    """
    pool_list = sorted(_pool_set(pool))
    since = state.draws_since
    missing = list(state.missing)

    if len(missing) <= pick_count:
        forced = missing
        others = [n for n in pool_list if n not in set(missing)]
    else:
        forced, others = [], missing
    need = pick_count - len(forced)
    others.sort(key=lambda n: (-since[n], n))

    keep = len(others)
    while keep > need and math.comb(keep, need) > max_candidates:
        keep -= 1
    others = others[:keep]
    if need > len(others):
        return []

    count = math.comb(len(others), need)
    if need == 0:
        combos = np.zeros((1, 0), dtype=np.int16)
    else:
        flat = np.fromiter(
            itertools.chain.from_iterable(itertools.combinations(range(len(others)), need)),
            dtype=np.int16,
            count=count * need,
        )
        combos = flat.reshape(count, need)

    since_arr = np.minimum(np.array([since[n] for n in others], dtype=np.int64), 30_000).astype(np.int16)
    value_arr = np.array(others, dtype=np.int16)
    overdue = since_arr[combos].sum(axis=1, dtype=np.int64) if need else np.zeros(1, dtype=np.int64)
    values = value_arr[combos]
    totals = values.sum(axis=1, dtype=np.int64) + sum(forced)
    odds = (values % 2).sum(axis=1, dtype=np.int64) + sum(n % 2 for n in forced)

    if draws:
        mean_sum = float(np.mean([sum(d) for d in draws]))
        mean_odd = float(np.mean([sum(n % 2 for n in d) for d in draws]))
    else:
        mean_sum = mean_odd = 0.0
    order = np.lexsort((np.abs(odds - mean_odd), np.abs(totals - mean_sum), -overdue))

    forced_overdue = sum(since[n] for n in forced)
    found: list[CycleTicket] = []
    for idx in order[:scan_limit]:
        ticket = sorted(forced + values[idx].tolist())
        if validate(ticket):
            found.append(CycleTicket(
                numbers=ticket,
                overdue_sum=int(overdue[idx]) + forced_overdue,
                total=int(totals[idx]),
                odd_count=int(odds[idx]),
            ))
            if len(found) >= top:
                break
    return found
