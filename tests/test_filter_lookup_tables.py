"""
Filter Lookup Table Tests 🔎
============================
Four filters took more than 1 ms for 10,000 tickets (AC 2.1.4). They now use
lookup tables instead of integer division, modulo, and set membership on the
whole ticket array. These tests check that each filter returns the same result
as the direct NumPy expression that it replaced, on four game types, on sorted
and unsorted tickets, and on numbers with three digits.
"""

from __future__ import annotations

import numpy as np
import pytest

from engine.adapters.registry import registry as game_registry
from engine.modules.filters import registry as filter_registry

GAMES = [
    ("Mega-Sena 6/60", "br/mega-sena", 6),
    ("Lotofacil 15/25 (dense)", "br/lotofacil", 15),
    ("Lotomania 50 of 00-99 (zero-indexed)", "br/lotomania", 50),
    ("Powerball 5/69", "us/powerball", 5),
]


def _tickets(rules, count: int, k: int, sort: bool, seed: int = 11) -> np.ndarray:
    lo, hi = rules.number_range
    rng = np.random.default_rng(seed)
    pool = np.arange(lo, hi + 1)
    tickets = np.array([rng.choice(pool, size=k, replace=False) for _ in range(count)])
    return np.sort(tickets, axis=1) if sort else tickets


def _quadrants_reference(comb: np.ndarray, rules) -> np.ndarray:
    board_cols = getattr(rules, "board_cols", 10)
    lo, hi = rules.number_range
    n_rows = max(1, ((hi - lo + 1) + board_cols - 1) // board_cols)
    mid_row, mid_col = max(1, n_rows // 2), max(1, board_cols // 2)
    zb = np.maximum(0, comb - lo)
    r, c = zb // board_cols, zb % board_cols
    quads = [(r < mid_row) & (c < mid_col), (r < mid_row) & (c >= mid_col),
             (r >= mid_row) & (c < mid_col), (r >= mid_row) & (c >= mid_col)]
    return sum(q.any(axis=1).astype(int) for q in quads)


def _matrix_reference(comb: np.ndarray, rules) -> np.ndarray:
    board_cols = getattr(rules, "board_cols", 10)
    lo = rules.number_range[0]
    k = comb.shape[1]
    max_allowed = max(3, int(np.ceil(0.42 * k)))
    zb = np.maximum(0, comb - lo)
    rows, cols = zb // board_cols, zb % board_cols
    exceeds = np.zeros(len(comb), dtype=bool)
    for arr in (rows, cols):
        s = np.sort(arr, axis=1)
        for i in range(k - max_allowed):
            exceeds |= s[:, i + max_allowed] == s[:, i]
    return ~exceeds


def _digit_space_reference(comb: np.ndarray, rules) -> np.ndarray:
    is_123 = np.isin(comb // 10, [0, 1, 2, 3]) & np.isin(comb % 10, [0, 1, 2, 3])
    return np.sum(is_123, axis=1) < comb.shape[1]


def _mixed_parity_reference(comb: np.ndarray, rules) -> np.ndarray:
    k = comb.shape[1]
    min_required = 1 if k <= 6 else 3
    mixed = ((comb // 10) % 2) != ((comb % 10) % 2)
    return np.sum(mixed, axis=1) >= min_required


@pytest.mark.parametrize("sort", [True, False], ids=["sorted", "unsorted"])
@pytest.mark.parametrize("label, game_id, k", GAMES, ids=[g[0] for g in GAMES])
def test_filters_match_the_direct_expression(label: str, game_id: str, k: int, sort: bool) -> None:
    rules = game_registry.get_game(game_id).to_rules()
    tickets = _tickets(rules, 1500, k, sort)
    filter_registry._discover()

    cases = {
        "positional_matrix_spatial": _matrix_reference(tickets, rules),
        "algebraic_digit_space_123": _digit_space_reference(tickets, rules),
        "algebraic_mixed_parity_digits": _mixed_parity_reference(tickets, rules),
    }
    for uid, expected in cases.items():
        got = filter_registry.get(uid).apply(tickets, rules)
        assert np.array_equal(got, expected), (label, uid)

    k_ticket = tickets.shape[1]
    min_quads = 3 if k_ticket >= 4 else min(k_ticket, 2)
    got = filter_registry.get("positional_quadrant_balance").apply(tickets, rules)
    assert np.array_equal(got, _quadrants_reference(tickets, rules) >= min_quads), label


def test_numbers_with_three_digits_and_empty_input() -> None:
    rules = game_registry.get_game("br/mega-sena").to_rules()
    filter_registry._discover()
    rng = np.random.default_rng(5)
    wide = np.sort(rng.integers(1, 400, size=(800, 6)), axis=1)  # numbers up to 399
    assert np.array_equal(
        filter_registry.get("algebraic_digit_space_123").apply(wide, rules),
        _digit_space_reference(wide, rules),
    )
    assert np.array_equal(
        filter_registry.get("algebraic_mixed_parity_digits").apply(wide, rules),
        _mixed_parity_reference(wide, rules),
    )
    empty = np.empty((0, 6), dtype=int)
    for uid in ("positional_matrix_spatial", "positional_quadrant_balance",
                "algebraic_digit_space_123", "algebraic_mixed_parity_digits"):
        assert filter_registry.get(uid).apply(empty, rules).shape == (0,), uid
