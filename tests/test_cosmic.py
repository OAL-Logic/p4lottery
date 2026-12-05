from __future__ import annotations

import random
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from engine.adapters import DrawRules
from engine.modules.cosmic import (
    get_solar_kp,
    simulate_muon_strike,
    simulate_muon_strike_detailed,
)
from engine.strategies import BaseStrategy


def _make_rules(lo: int, hi: int, pick: int) -> DrawRules:
    return DrawRules(
        name=f"test-{pick}-{lo}-{hi}",
        pick_count=pick,
        number_range=(lo, hi),
        prize_tiers=(pick,),
    )


class _DummyUniformStrategy(BaseStrategy):
    name = "_test_dummy_muon"
    description = "Deterministic test strategy for muon strike integration"
    requires_history = 0

    def score(self, df: pd.DataFrame, rules: DrawRules, **kwargs) -> dict[int, float]:
        lo, hi = rules.number_range
        return {n: float(n) for n in range(lo, hi + 1)}


def test_muon_strike_no_mutation_deterministic():
    rules = _make_rules(1, 60, 6)
    local_rng = MagicMock()
    local_rng.random.return_value = 0.5  # > 0.005 baseline

    ticket = [1, 2, 3, 4, 5, 6]
    mutated, struck = simulate_muon_strike(ticket, rules, local_rng, kp=3.0)

    assert struck is False
    assert mutated == ticket


def test_muon_strike_force_mutation_detailed():
    rules = _make_rules(1, 60, 6)
    local_rng = MagicMock()
    local_rng.random.return_value = 0.001
    local_rng.randint.side_effect = [0, 2]  # index 0 (10), bit_mask 4 -> 14

    ticket = [10, 20, 30, 40, 50, 60]
    mutated, details = simulate_muon_strike_detailed(ticket, rules, local_rng, kp=3.0)

    assert details is not None
    assert mutated == [14, 20, 30, 40, 50, 60]
    assert details["original_ticket"] == ticket
    assert details["mutated_ticket"] == mutated
    assert details["original_value"] == 10
    assert details["mutated_value"] == 14
    assert details["mutated_index"] == 0
    assert details["bit_flip_value"] == 4


def test_muon_strike_lower_and_upper_clamping():
    rules = _make_rules(1, 60, 6)

    # Lower clamp: 1 ^ 1 = 0 < lo(1) -> clamps to 1 (collides with existing 1 -> resolves to 2)
    rng_low = MagicMock()
    rng_low.random.return_value = 0.001
    rng_low.randint.side_effect = [0, 0]  # index 0 (1), bit_mask 1
    mut_low, det_low = simulate_muon_strike_detailed(
        [1, 10, 20, 30, 40, 50], rules, rng_low, kp=3.0
    )
    assert det_low is not None
    assert det_low["mutated_value"] == 2
    assert len(set(mut_low)) == 6
    assert all(1 <= n <= 60 for n in mut_low)

    # Upper clamp: 30 ^ 32 = 62 > hi(60) -> clamps to 60
    rng_high = MagicMock()
    rng_high.random.return_value = 0.001
    rng_high.randint.side_effect = [2, 5]  # index 2 (30), bit_mask 32
    mut_high, det_high = simulate_muon_strike_detailed(
        [10, 20, 30, 40, 50, 59], rules, rng_high, kp=3.0
    )
    assert det_high is not None
    assert det_high["mutated_value"] == 60
    assert 60 in mut_high
    assert len(set(mut_high)) == 6


def test_muon_strike_dense_game_no_duplicates_lotofacil():
    """Lotofácil 15/25 with 15 consecutive numbers previously duplicated ball 11."""
    rules = _make_rules(1, 25, 15)
    ticket = list(range(1, 16))
    local_rng = MagicMock()
    local_rng.random.return_value = 0.001
    local_rng.randint.side_effect = [0, 0]  # 1 ^ 1 = 0 -> clamp 1 -> collision across 1..15 -> 16

    mutated, details = simulate_muon_strike_detailed(ticket, rules, local_rng, kp=3.0)

    assert details is not None
    assert len(mutated) == 15
    assert len(set(mutated)) == 15
    assert all(1 <= n <= 25 for n in mutated)
    assert details["mutated_value"] == 16
    assert mutated[details["mutated_index"]] == 16


@pytest.mark.parametrize(
    "lo,hi,pick",
    [
        (1, 60, 6),   # Sparse single-pool (Mega-Sena)
        (1, 25, 15),  # High-density single-pool (Lotofácil)
        (1, 69, 5),   # Multi-pool main (Powerball)
        (0, 99, 50),  # Zero-indexed high-density (Lotomania)
    ],
)
def test_muon_strike_multi_archetype_invariants(lo: int, hi: int, pick: int):
    rules = _make_rules(lo, hi, pick)
    rng = random.Random(12345)
    ticket = sorted(rng.sample(range(lo, hi + 1), pick))

    forced_rng = MagicMock()
    forced_rng.random.return_value = 0.0001
    forced_rng.randint.side_effect = lambda a, b: rng.randint(a, b)

    mutated, details = simulate_muon_strike_detailed(ticket, rules, forced_rng, kp=3.0)

    assert details is not None
    assert len(mutated) == pick
    assert len(set(mutated)) == pick
    assert mutated == sorted(mutated)
    assert all(lo <= n <= hi for n in mutated)
    assert mutated != ticket
    assert mutated[details["mutated_index"]] == details["mutated_value"]


def test_muon_strike_empty_and_full_pool_safety():
    rules = _make_rules(1, 6, 6)
    forced_rng = MagicMock()
    forced_rng.random.return_value = 0.0001

    assert simulate_muon_strike([], rules, forced_rng, kp=3.0) == ([], False)
    assert simulate_muon_strike([1, 2, 3, 4, 5, 6], rules, forced_rng, kp=3.0) == (
        [1, 2, 3, 4, 5, 6],
        False,
    )


def test_muon_strike_kp_boost_and_client_cleanup():
    rules = _make_rules(1, 60, 6)
    mock_env = MagicMock()
    mock_env.get_jitter.return_value = {"kp": 8.0}  # base_p = 0.005 + 3 * 0.002 = 0.011

    with patch("engine.modules.environment.EnvironmentalService", return_value=mock_env):
        local_rng = MagicMock()
        local_rng.random.return_value = 0.009  # > 0.005, < 0.011
        local_rng.randint.side_effect = [0, 2]
        mutated, struck = simulate_muon_strike([10, 20, 30, 40, 50, 60], rules, local_rng)

    assert struck is True
    assert 14 in mutated
    mock_env.client.close.assert_called_once()


def test_get_solar_kp_error_fallback():
    with patch("engine.modules.environment.EnvironmentalService", side_effect=RuntimeError("offline")):
        assert get_solar_kp() == 3.0


def test_suggest_emits_structured_muon_metadata_and_respects_seed_determinism():
    rules = _make_rules(1, 60, 6)
    df = pd.DataFrame({"numbers": [[1, 2, 3, 4, 5, 6]]})
    strat = _DummyUniformStrategy()

    def _force_strike(ticket, r, local_rng, **kwargs):
        orig = list(ticket)
        mut = sorted([99 if i == 0 else v for i, v in enumerate(orig)])
        # keep valid inside 1..60
        new_val = 1 if orig[0] != 1 else 2
        while new_val in orig:
            new_val += 1
        mut = sorted([new_val] + orig[1:])
        return mut, {
            "original_ticket": orig,
            "mutated_ticket": mut,
            "original_index": 0,
            "mutated_index": mut.index(new_val),
            "original_value": orig[0],
            "mutated_value": new_val,
            "bit_flip_value": orig[0] ^ new_val,
        }

    with patch("engine.modules.environment.EnvironmentalService") as mock_env_cls, patch(
        "engine.modules.cosmic.simulate_muon_strike_detailed", side_effect=_force_strike
    ):
        res = strat.suggest(df, rules, count=1, temperature=1.0, seed=42)

    # Seeded suggest must never hit EnvironmentalService
    mock_env_cls.assert_not_called()
    assert res.metadata["muon_strike"] is True
    assert res.metadata["cosmic_ray_detected"] is True
    assert res.metadata["original_ticket"] == res.metadata["_last_muon_strike"]["original_ticket"]
    strike = res.metadata["_last_muon_strike"]
    assert strike["mutated_ticket"] == res.tickets[0]
    assert strike["mutated_ticket"][strike["mutated_index"]] == strike["mutated_value"]
    assert strike["ticket_index"] == 0


def test_suggest_does_not_flag_rejected_struck_candidate():
    rules = _make_rules(1, 60, 6)
    df = pd.DataFrame({"numbers": [[1, 2, 3, 4, 5, 6]]})
    strat = _DummyUniformStrategy()

    call_count = {"n": 0}

    def _strike_first_attempt_only(ticket, r, local_rng, **kwargs):
        call_count["n"] += 1
        if call_count["n"] == 1:
            return ticket, {
                "original_ticket": list(ticket),
                "mutated_ticket": list(ticket),
                "original_index": 0,
                "mutated_index": 0,
                "original_value": ticket[0],
                "mutated_value": ticket[0],
                "bit_flip_value": 4,
            }
        return ticket, None

    harmony_calls = {"n": 0}

    def _reject_first(self, ticket, r, **kwargs):
        harmony_calls["n"] += 1
        return harmony_calls["n"] > 1

    with patch(
        "engine.modules.cosmic.simulate_muon_strike_detailed",
        side_effect=_strike_first_attempt_only,
    ), patch.object(_DummyUniformStrategy, "is_harmonious", _reject_first):
        res = strat.suggest(df, rules, count=1, temperature=1.0, seed=7, filters=["sum_range"])

    assert len(res.tickets) == 1
    assert "muon_strike" not in res.metadata
    assert "_last_muon_strike" not in res.metadata


def test_suggest_preserves_key_and_pool_under_muon_strike():
    rules = _make_rules(1, 60, 6)
    pool = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]
    keys = [1, 2]
    forced_rng = MagicMock()
    forced_rng.random.return_value = 0.0001
    forced_rng.randint.side_effect = [0, 5]  # mutate first mutable index with bit_mask 32

    mutated, details = simulate_muon_strike_detailed(
        [1, 2, 3, 4, 5, 6],
        rules,
        forced_rng,
        kp=3.0,
        allowed_pool=pool,
        protected_keys=set(keys),
    )

    assert details is not None
    assert set(keys).issubset(mutated)
    assert set(mutated).issubset(pool)
    assert len(set(mutated)) == 6


def test_api_suggest_propagates_muon_strike_metadata():
    from fastapi.testclient import TestClient

    from engine.api.main import app

    client = TestClient(app)

    def _force_strike(ticket, r, local_rng, **kwargs):
        orig = list(ticket)
        new_val = 1
        while new_val in orig:
            new_val += 1
        mut = sorted([new_val] + orig[1:])
        return mut, {
            "original_ticket": orig,
            "mutated_ticket": mut,
            "original_index": 0,
            "mutated_index": mut.index(new_val),
            "original_value": orig[0],
            "mutated_value": new_val,
            "bit_flip_value": 4,
        }

    with patch("engine.modules.cosmic.simulate_muon_strike_detailed", side_effect=_force_strike):
        resp = client.post(
            "/games/br/mega-sena/suggest",
            json={"strategy": "weighted", "count": 1, "temperature": 1.0, "seed": 42},
        )

    assert resp.status_code == 200
    body = resp.json()
    meta = body["metadata"]
    assert meta["muon_strike"] is True
    assert meta["cosmic_ray_detected"] is True
    assert isinstance(meta["original_ticket"], list)
    assert isinstance(meta["_last_muon_strike"], dict)
    assert meta["_last_muon_strike"]["mutated_ticket"] == body["tickets"][0]
    assert meta["_last_muon_strike"]["bit_flip_value"] == 4
