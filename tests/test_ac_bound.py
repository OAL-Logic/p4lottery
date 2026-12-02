"""
AC Value Bound Tests 🧮
=======================
The desktop AC view used C(k, 2) - (k - 1) as the largest AC value. In a dense
game such as Lotofácil (15 of 25) the pool limits the value to N - k = 10, so
the view marked almost every draw as "low complexity".

``get_max_ac_value`` returns min(C(k, 2) - (k - 1), N - k). These tests check it
on four game types, check by brute force that it is never exceeded, and check
that real tickets reach it.
"""

from __future__ import annotations

import itertools
import random

import pytest

from engine.modules.filters import get_ac_value, get_max_ac_value


@pytest.mark.parametrize(
    "game, pick, pool, expected",
    [
        ("Mega-Sena 6/60", 6, 60, 10),
        ("Lotofácil 15/25 (dense)", 15, 25, 10),
        ("Powerball 5/69", 5, 69, 6),
        ("Dia de Sorte 7/31", 7, 31, 15),
        ("Lotomania 50 of 00-99 (zero-indexed, large pick)", 50, 100, 50),
    ],
)
def test_bound_for_each_game_type(game: str, pick: int, pool: int, expected: int) -> None:
    assert get_max_ac_value(pick, pool) == expected, game


def test_old_formula_was_wrong_for_dense_games() -> None:
    old_formula = (15 * 14) // 2 - 14
    assert old_formula == 91
    assert get_max_ac_value(15, 25) == 10


@pytest.mark.parametrize("pick, pool", [(0, 10), (1, 10), (5, 3)])
def test_degenerate_inputs_return_zero(pick: int, pool: int) -> None:
    assert get_max_ac_value(pick, pool) == 0


def test_bound_is_never_exceeded_on_small_pools() -> None:
    """Exhaustive check: 51 (pool, pick) pairs with a pool up to 12 numbers."""
    exact = 0
    for pool in range(2, 13):
        for pick in range(2, min(pool, 7) + 1):
            best = max(get_ac_value(list(c)) for c in itertools.combinations(range(1, pool + 1), pick))
            bound = get_max_ac_value(pick, pool)
            assert best <= bound, (pool, pick, best, bound)
            exact += best == bound
    assert exact >= 45  # the bound is exact in almost every small case


@pytest.mark.parametrize(
    "ticket, pool",
    [
        ([1, 2, 5, 11, 13, 18], 60),                                 # Mega-Sena: a Golomb ruler of 6 marks
        ([1, 2, 5, 10, 12], 69),                                     # Powerball: a Golomb ruler of 5 marks
        ([1, 3, 4, 5, 8, 9, 12, 13, 16, 18, 19, 20, 22, 24, 25], 25),  # Lotofácil: 15 of 25
    ],
)
def test_real_tickets_reach_the_bound(ticket: list[int], pool: int) -> None:
    assert get_ac_value(ticket) == get_max_ac_value(len(ticket), pool)


def test_lotomania_ticket_reaches_the_bound() -> None:
    """Zero-indexed pool 00-99 with 50 picks: the digits 0-9, the multiples of 10, and 99 give every difference."""
    core = set(range(0, 10)) | set(range(10, 100, 10)) | {99}
    fill = [n for n in range(100) if n not in core][: 50 - len(core)]
    ticket = sorted(core | set(fill))
    assert len(ticket) == 50
    assert get_ac_value(ticket) == get_max_ac_value(50, 100) == 50


def test_random_tickets_stay_below_the_bound() -> None:
    rng = random.Random(7)
    for pick, pool in ((6, 60), (15, 25), (5, 69), (7, 31)):
        bound = get_max_ac_value(pick, pool)
        assert all(get_ac_value(rng.sample(range(1, pool + 1), pick)) <= bound for _ in range(3000))
