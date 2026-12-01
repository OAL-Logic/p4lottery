"""Cycle module, cycle_completion strategy and `cycle` CLI tests.

Validation bar (AGENTS.md): every feature runs on at least three game archetypes.
This file covers four:

* Mega-Sena 6/60        (sparse single pool)
* Lotofacil 15/25       (high-density single pool)
* Powerball 5/69 + 1/26 (main pool plus bonus pool, bonus ignored by the cycle)
* Lotomania 20/00-99    (zero-indexed pool)
"""

from __future__ import annotations

import math
import random
from fractions import Fraction

import numpy as np
import pandas as pd
import pytest
from typer.testing import CliRunner

from engine.adapters import DrawRules
from engine.cli.main import app
from engine.modules.cycle import (
    cycle_close_probability,
    cycle_state,
    missing_before_each_draw,
    missing_hit_evidence,
    rank_cycle_tickets,
)
from engine.strategies import get_strategy

runner = CliRunner()

ARCHETYPES = {
    "mega_6_60": DrawRules(name="mega", pick_count=6, number_range=(1, 60)),
    "lotofacil_15_25": DrawRules(name="lf", pick_count=15, number_range=(1, 25)),
    "powerball_5_69_plus_1": DrawRules(
        name="pb", pick_count=5, number_range=(1, 69), bonus_count=1, bonus_range=(1, 26)
    ),
    "lotomania_zero_indexed": DrawRules(name="lm", pick_count=20, number_range=(0, 99)),
}


def _random_df(rules: DrawRules, n_draws: int, seed: int = 7) -> pd.DataFrame:
    rng = random.Random(seed)
    lo, hi = rules.number_range
    pool = list(range(lo, hi + 1))
    rows = [sorted(rng.sample(pool, rules.pick_count)) for _ in range(n_draws)]
    return pd.DataFrame({"draw_id": range(1, n_draws + 1), "numbers": rows})


# --------------------------------------------------------------------------- #
# cycle_state / missing_before_each_draw
# --------------------------------------------------------------------------- #

def test_cycle_state_hand_example():
    draws = [[1, 2], [3], [4, 1], [2], [3]]
    state = cycle_state(draws, [1, 2, 3, 4])
    assert state.completed_lengths == [3]       # {1,2},{3},{4,1} closes the cycle
    assert state.current_length == 2            # [2], [3] since the reset
    assert state.missing == [1, 4]
    assert state.draws_since == {1: 2, 2: 1, 3: 0, 4: 2}


def test_cycle_state_without_closed_cycle():
    state = cycle_state([[1, 2], [2, 3]], [1, 2, 3, 4])
    assert state.completed_lengths == []
    assert state.current_length == 2
    assert state.missing == [4]


def test_cycle_state_never_seen_number_counts_full_history():
    state = cycle_state([[1], [1], [1]], [1, 2])
    assert state.draws_since[2] == 3
    assert state.draws_since[1] == 0


def test_missing_before_each_draw_aligns_with_draw_index():
    draws = [[1, 2], [3], [4, 1], [2]]
    before = missing_before_each_draw(draws, [1, 2, 3, 4])
    assert before[0] == [1, 2, 3, 4]
    assert before[1] == [3, 4]
    assert before[2] == [4]
    assert before[3] == [1, 2, 3, 4]            # fresh cycle after the reset


@pytest.mark.parametrize("name", ARCHETYPES)
def test_cycle_state_invariants_on_every_archetype(name):
    rules = ARCHETYPES[name]
    lo, hi = rules.number_range
    pool = list(range(lo, hi + 1))
    df = _random_df(rules, 400)
    state = cycle_state(df["numbers"].tolist(), pool)
    assert set(state.missing) <= set(pool)
    assert sum(state.completed_lengths) + state.current_length == 400
    assert all(length >= math.ceil(len(pool) / rules.pick_count) for length in state.completed_lengths)
    assert set(state.draws_since) == set(pool)


# --------------------------------------------------------------------------- #
# cycle_close_probability (exact inclusion-exclusion)
# --------------------------------------------------------------------------- #

def test_close_probability_edge_cases():
    assert cycle_close_probability(0, 6, 60, 12) == 1.0
    assert cycle_close_probability(5, 6, 60, 0) == 0.0


def test_close_probability_single_missing_number_is_geometric():
    # One missing number must appear in at least one of W draws: 1 - (1 - k/P)^W
    assert cycle_close_probability(1, 15, 25, 1) == pytest.approx(0.6)
    assert cycle_close_probability(1, 15, 25, 3) == pytest.approx(1 - 0.4**3)
    assert cycle_close_probability(1, 6, 60, 12) == pytest.approx(1 - 0.9**12)


def test_close_probability_is_monotonic_in_window():
    values = [cycle_close_probability(21, 6, 60, w) for w in range(1, 25)]
    assert values == sorted(values)
    assert all(0.0 <= v <= 1.0 for v in values)


def test_close_probability_mega_with_21_missing_in_12_draws_is_negligible():
    assert cycle_close_probability(21, 6, 60, 12) < 0.01


def test_close_probability_matches_monte_carlo():
    pool_size, k, missing, window = 10, 3, 4, 3
    exact = cycle_close_probability(missing, k, pool_size, window)
    rng = random.Random(11)
    trials, ok = 40_000, 0
    targets = set(range(missing))
    for _ in range(trials):
        covered: set[int] = set()
        for _ in range(window):
            covered.update(rng.sample(range(pool_size), k))
        ok += targets <= covered
    assert exact == pytest.approx(ok / trials, abs=0.01)


def test_close_probability_rejects_invalid_arguments():
    with pytest.raises(ValueError):
        cycle_close_probability(61, 6, 60, 3)
    with pytest.raises(ValueError):
        cycle_close_probability(3, 0, 60, 3)
    with pytest.raises(ValueError):
        cycle_close_probability(3, 61, 60, 3)


def test_close_probability_is_exact_rational_arithmetic():
    # P = 3 numbers, k = 2, missing = 3, W = 1: impossible (one draw covers 2 numbers)
    assert cycle_close_probability(3, 2, 3, 1) == 0.0
    # W = 2: draws must be two different pairs: 3 * 2 / 9 = 2/3
    assert cycle_close_probability(3, 2, 3, 2) == pytest.approx(float(Fraction(2, 3)))


# --------------------------------------------------------------------------- #
# missing_hit_evidence (walk-forward null check)
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("name", ARCHETYPES)
def test_evidence_on_random_draws_shows_no_edge(name):
    rules = ARCHETYPES[name]
    lo, hi = rules.number_range
    pool = list(range(lo, hi + 1))
    df = _random_df(rules, 1500, seed=3)
    ev = missing_hit_evidence(df["numbers"].tolist(), pool, rules.pick_count, warmup=100)
    assert ev.expected == pytest.approx(rules.pick_count / len(pool))
    assert ev.n_draws > 500
    assert abs(ev.z) < 4.0                      # true null: no structure to find
    assert abs(ev.observed - ev.expected) < 0.03


def test_evidence_needs_enough_draws():
    with pytest.raises(ValueError):
        missing_hit_evidence([[1, 2]], [1, 2, 3], 2, warmup=0)


# --------------------------------------------------------------------------- #
# rank_cycle_tickets (deterministic ticket builder)
# --------------------------------------------------------------------------- #

def _toy_state():
    # pool 1..8, pick 3. After these draws 6, 7, 8 are seen; 1..5 are missing.
    # 'since' for missing numbers: 1 -> 4 (never seen), ... all never seen = 4 draws.
    draws = [[6, 7, 8], [6, 7, 8], [6, 7, 8], [6, 7, 8]]
    return draws, cycle_state(draws, list(range(1, 9)))


def test_rank_tickets_use_only_missing_numbers_when_enough_are_missing():
    draws, state = _toy_state()
    out = rank_cycle_tickets(state, range(1, 9), 3, draws, validate=lambda t: True, top=3)
    assert len(out) == 3
    for t in out:
        assert set(t.numbers) <= set(state.missing)
        assert len(set(t.numbers)) == 3 and t.numbers == sorted(t.numbers)


def test_rank_tickets_force_missing_numbers_when_fewer_than_pick():
    # pool 1..10: every number but 9 has appeared, so 9 is the only missing number
    draws = [[1, 2, 3, 4, 5], [6, 7, 8, 10, 1]]
    state = cycle_state(draws, list(range(1, 11)))
    assert state.missing == [9]
    out = rank_cycle_tickets(state, range(1, 11), 4, draws, validate=lambda t: True, top=5)
    assert out and all(9 in t.numbers for t in out)


def test_rank_tickets_prefer_more_overdue_numbers():
    draws = [[1, 2], [3, 4], [3, 4], [3, 4]]                 # pool 1..6: 5,6 never; 1,2 older than 3,4
    state = cycle_state(draws, list(range(1, 7)))
    out = rank_cycle_tickets(state, range(1, 7), 2, draws, validate=lambda t: True, top=1)
    assert out[0].numbers == [5, 6]


def test_rank_tickets_respect_the_validate_predicate():
    draws, state = _toy_state()
    out = rank_cycle_tickets(state, range(1, 9), 3, draws, validate=lambda t: 1 not in t, top=5)
    assert out and all(1 not in t.numbers for t in out)
    assert rank_cycle_tickets(state, range(1, 9), 3, draws, validate=lambda t: False, top=5) == []


@pytest.mark.parametrize("name", ARCHETYPES)
def test_rank_tickets_on_every_archetype(name):
    rules = ARCHETYPES[name]
    lo, hi = rules.number_range
    pool = list(range(lo, hi + 1))
    df = _random_df(rules, 37)
    draws = df["numbers"].tolist()
    state = cycle_state(draws, pool)
    out = rank_cycle_tickets(state, pool, rules.pick_count, draws,
                             validate=lambda t: True, top=2, max_candidates=20_000)
    assert out
    for t in out:
        assert len(t.numbers) == rules.pick_count == len(set(t.numbers))
        assert set(t.numbers) <= set(pool)
        if len(state.missing) <= rules.pick_count:
            assert set(state.missing) <= set(t.numbers)
        else:
            assert set(t.numbers) <= set(state.missing)


# --------------------------------------------------------------------------- #
# cycle_completion strategy
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("name", ARCHETYPES)
def test_strategy_contract_on_every_archetype(name):
    rules = ARCHETYPES[name]
    lo, hi = rules.number_range
    df = _random_df(rules, 250)
    scores = get_strategy("cycle_completion").score(df, rules)
    assert set(scores) == set(range(lo, hi + 1))
    assert all(0.0 <= v <= 1.0 for v in scores.values())
    assert max(scores.values()) == pytest.approx(1.0)


@pytest.mark.parametrize("name", ARCHETYPES)
def test_strategy_ranks_every_missing_number_above_every_seen_number(name):
    rules = ARCHETYPES[name]
    lo, hi = rules.number_range
    pool = list(range(lo, hi + 1))
    df = _random_df(rules, 37)                   # stop mid-cycle for every archetype
    state = cycle_state(df["numbers"].tolist(), pool)
    scores = get_strategy("cycle_completion").score(df, rules)
    seen = [n for n in pool if n not in state.missing]
    if state.missing and seen:
        assert min(scores[n] for n in state.missing) > max(scores[n] for n in seen)


def test_strategy_orders_missing_numbers_by_draws_since_last_hit():
    rules = DrawRules(name="toy", pick_count=2, number_range=(1, 6))
    # 1,2 hit long ago; 3 hit recently; 5,6 never hit; 4 hit recently
    df = pd.DataFrame({"draw_id": [1, 2, 3, 4], "numbers": [[1, 2], [3, 4], [3, 4], [3, 4]]})
    scores = get_strategy("cycle_completion").score(df, rules)
    assert scores[5] == scores[6] == pytest.approx(1.0)     # never hit: most overdue
    assert scores[1] == scores[2]
    assert scores[1] < scores[5]
    assert scores[3] < scores[1]                            # hit last draw: lowest


def test_strategy_handles_fresh_cycle_where_all_numbers_are_missing():
    rules = DrawRules(name="toy", pick_count=2, number_range=(1, 4))
    df = pd.DataFrame({"draw_id": [1, 2], "numbers": [[1, 2], [3, 4]]})   # closes a cycle
    scores = get_strategy("cycle_completion").score(df, rules)
    assert set(scores) == {1, 2, 3, 4}
    assert max(scores.values()) == pytest.approx(1.0)
    assert scores[1] > scores[3]                # 1 is older than 3


def test_strategy_is_registered_and_listed():
    result = runner.invoke(app, ["strategies"])
    assert result.exit_code == 0, result.output
    assert "cycle_completion" in result.output


# --------------------------------------------------------------------------- #
# `cycle` CLI command
# --------------------------------------------------------------------------- #

@pytest.mark.parametrize("game", ["br/mega-sena", "br/lotofacil"])
def test_cycle_command_runs_on_real_games(game):
    result = runner.invoke(app, ["cycle", game, "--draws", "12"])
    assert result.exit_code == 0, result.output
    assert "CYCLE" in result.output
    assert "Missing" in result.output
    assert "12 draws" in result.output


def test_cycle_command_evidence_prints_verdict_and_disclaimer():
    result = runner.invoke(app, ["cycle", "br/lotofacil", "--draws", "24", "--evidence"])
    assert result.exit_code == 0, result.output
    assert "z =" in result.output
    assert "does not change" in result.output


def test_cycle_command_rejects_non_positive_window():
    result = runner.invoke(app, ["cycle", "br/mega-sena", "--draws", "0"])
    assert result.exit_code != 0


def test_cycle_command_ticket_builds_filtered_cycle_tickets():
    result = runner.invoke(app, ["cycle", "br/mega-sena", "--draws", "12", "--ticket", "--top", "2"])
    assert result.exit_code == 0, result.output
    assert "Cycle tickets" in result.output
    assert "filters" in result.output


def test_cycle_command_ticket_works_on_lotofacil_with_balanced_preset():
    # Regression: the balanced preset rejected every Lotofacil ticket (breadth needed 4 decades).
    result = runner.invoke(app, ["cycle", "br/lotofacil", "--draws", "24", "--ticket", "--top", "1"])
    assert result.exit_code == 0, result.output
    assert "Cycle tickets" in result.output
    assert "No ticket passed" not in result.output
