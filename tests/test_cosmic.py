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


_GAME_SLUGS = ("br/mega-sena", "br/lotofacil", "us/powerball")

_FLAT_JITTER = {
    "kp": 3.0,
    "f107": 120.0,
    "seismic_mag": 0.0,
    "j_solar": 0.0,
    "j_seismic": 0.0,
    "total_boost": 0.0,
}


def _game_rules_and_df(slug: str):
    from engine.cli.utils import get_adapter

    rules = get_adapter(slug).rules
    lo, _hi = rules.number_range
    df = pd.DataFrame(
        {
            "draw_id": [1, 2, 3],
            "numbers": [
                list(range(lo + i, lo + i + rules.pick_count)) for i in range(3)
            ],
        }
    )
    return rules, df


def _chaos_env_patch():
    """Patch the jitter service so chaos=True never touches the network or CACHE_FILE."""
    mock_env = MagicMock()
    mock_env.get_jitter.return_value = dict(_FLAT_JITTER)
    return patch("engine.modules.environment.EnvironmentalService", return_value=mock_env)


def _assert_valid_ticket(ticket, rules, pool=None, keys=()):
    lo, hi = rules.number_range
    assert len(ticket) == rules.pick_count
    assert len(set(ticket)) == len(ticket)
    assert all(lo <= n <= hi for n in ticket)
    if pool is not None:
        assert set(ticket).issubset(pool)
    assert set(keys).issubset(ticket)


def _offline_kp():
    return patch(
        "engine.modules.cosmic.get_solar_kp",
        side_effect=AssertionError("live Solar Kp must not be fetched"),
    )


@pytest.mark.parametrize("slug", _GAME_SLUGS)
def test_suggest_default_has_no_muon_strike_and_no_kp_fetch(slug):
    rules, df = _game_rules_and_df(slug)
    strat = _DummyUniformStrategy()

    with _offline_kp() as kp_mock:
        for i in range(200):
            seed = i if i % 2 == 0 else None  # seeded and unseeded, chaos off
            res = strat.suggest(df, rules, count=1, temperature=1.0, seed=seed)
            for key in ("muon_strike", "cosmic_ray_detected", "original_ticket", "_last_muon_strike"):
                assert key not in res.metadata
            assert "solar_kp" not in res.metadata
            _assert_valid_ticket(res.tickets[0], rules)

    kp_mock.assert_not_called()


@pytest.mark.parametrize("slug", _GAME_SLUGS)
def test_suggest_seeded_chaos_off_is_deterministic(slug):
    rules, df = _game_rules_and_df(slug)
    strat = _DummyUniformStrategy()

    with _offline_kp():
        first = strat.suggest(df, rules, count=3, temperature=1.0, seed=42)
        second = strat.suggest(df, rules, count=3, temperature=1.0, seed=42)

    assert first.tickets == second.tickets


@pytest.mark.parametrize("slug", _GAME_SLUGS)
def test_suggest_chaos_reads_live_kp_once_even_with_seed(slug):
    rules, df = _game_rules_and_df(slug)
    strat = _DummyUniformStrategy()

    with _chaos_env_patch(), patch("engine.modules.cosmic.get_solar_kp", return_value=7.5) as kp_mock:
        unseeded = strat.suggest(df, rules, count=1, temperature=1.0, chaos=True)
        assert kp_mock.call_count == 1
        seeded = strat.suggest(df, rules, count=1, temperature=1.0, seed=42, chaos=True)
        assert kp_mock.call_count == 2

    assert unseeded.metadata["solar_kp"] == 7.5
    assert seeded.metadata["solar_kp"] == 7.5


@pytest.mark.parametrize("slug", _GAME_SLUGS)
def test_suggest_chaos_forced_strike_uses_real_simulation(slug):
    rules, df = _game_rules_and_df(slug)
    strat = _DummyUniformStrategy()

    # Kp 1000 lifts the real strike rate above 1.0, so every candidate is struck.
    with _chaos_env_patch(), patch("engine.modules.cosmic.get_solar_kp", return_value=1000.0):
        res = strat.suggest(df, rules, count=1, temperature=1.0, seed=42, chaos=True)

    assert res.metadata["muon_strike"] is True
    assert res.metadata["cosmic_ray_detected"] is True
    assert res.metadata["solar_kp"] == 1000.0
    assert res.metadata["original_ticket"] == res.metadata["_last_muon_strike"]["original_ticket"]
    strike = res.metadata["_last_muon_strike"]
    assert strike["mutated_ticket"] == res.tickets[0]
    assert strike["mutated_ticket"][strike["mutated_index"]] == strike["mutated_value"]
    assert strike["ticket_index"] == 0
    assert strike["original_ticket"] != strike["mutated_ticket"]
    _assert_valid_ticket(res.tickets[0], rules)
    _assert_valid_ticket(strike["original_ticket"], rules)


def test_suggest_chaos_low_kp_without_strike_has_no_muon_keys():
    rules = _make_rules(1, 60, 6)
    df = pd.DataFrame({"numbers": [[1, 2, 3, 4, 5, 6]]})
    strat = _DummyUniformStrategy()

    real_detailed = simulate_muon_strike_detailed
    never_strike = MagicMock()
    never_strike.random.return_value = 0.99  # above any strike rate at Kp 3.0 (0.005)

    def _real_call_without_strike(ticket, r, local_rng, **kwargs):
        return real_detailed(ticket, r, never_strike, **kwargs)

    with _chaos_env_patch(), patch("engine.modules.cosmic.get_solar_kp", return_value=3.0), patch(
        "engine.modules.cosmic.simulate_muon_strike_detailed", side_effect=_real_call_without_strike
    ) as sim_mock:
        res = strat.suggest(df, rules, count=1, temperature=1.0, chaos=True)

    assert sim_mock.called  # the real simulation ran, it just did not strike
    assert res.metadata["solar_kp"] == 3.0
    for key in ("muon_strike", "cosmic_ray_detected", "original_ticket", "_last_muon_strike"):
        assert key not in res.metadata


def test_suggest_does_not_flag_rejected_struck_candidate():
    rules = _make_rules(1, 60, 6)
    df = pd.DataFrame({"numbers": [[1, 2, 3, 4, 5, 6]]})
    strat = _DummyUniformStrategy()

    real_detailed = simulate_muon_strike_detailed
    never_strike = MagicMock()
    never_strike.random.return_value = 0.99
    call_count = {"n": 0}

    def _strike_first_attempt_only(ticket, r, local_rng, **kwargs):
        # Real simulation: the first attempt strikes (Kp 1000), later attempts never do.
        call_count["n"] += 1
        if call_count["n"] == 1:
            return real_detailed(ticket, r, local_rng, **kwargs)
        return real_detailed(ticket, r, never_strike, **{**kwargs, "kp": 3.0})

    harmony_calls = {"n": 0}

    def _reject_first(self, ticket, r, **kwargs):
        harmony_calls["n"] += 1
        return harmony_calls["n"] > 1

    with _chaos_env_patch(), patch(
        "engine.modules.cosmic.get_solar_kp", return_value=1000.0
    ), patch(
        "engine.modules.cosmic.simulate_muon_strike_detailed",
        side_effect=_strike_first_attempt_only,
    ), patch.object(_DummyUniformStrategy, "is_harmonious", _reject_first):
        res = strat.suggest(df, rules, count=1, temperature=1.0, seed=7, chaos=True, filters=["sum_range"])

    assert len(res.tickets) == 1
    assert "muon_strike" not in res.metadata
    assert "_last_muon_strike" not in res.metadata


@pytest.mark.parametrize("slug", _GAME_SLUGS)
def test_suggest_chaos_strike_preserves_key_and_pool(slug):
    rules, df = _game_rules_and_df(slug)
    lo, _hi = rules.number_range
    pool = list(range(lo, lo + rules.pick_count + 6))
    keys = [lo, lo + 1]
    strat = _DummyUniformStrategy()

    with _chaos_env_patch(), patch("engine.modules.cosmic.get_solar_kp", return_value=1000.0):
        for seed in range(25):
            res = strat.suggest(
                df, rules, count=1, temperature=1.0, seed=seed, chaos=True, pool=pool, key=keys
            )
            assert res.metadata["muon_strike"] is True
            _assert_valid_ticket(res.tickets[0], rules, pool=pool, keys=keys)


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


def test_api_suggest_default_has_no_muon_strike_metadata():
    from fastapi.testclient import TestClient

    from engine.api.main import app

    client = TestClient(app)

    # The API request model has no chaos field (story 11.4), so the default surface is chaos off.
    with _offline_kp() as kp_mock:
        resp = client.post(
            "/games/br/mega-sena/suggest",
            json={"strategy": "weighted", "count": 1, "temperature": 1.0, "seed": 42},
        )

    assert resp.status_code == 200
    meta = resp.json()["metadata"]
    for key in ("muon_strike", "cosmic_ray_detected", "original_ticket", "_last_muon_strike"):
        assert key not in meta
    kp_mock.assert_not_called()
