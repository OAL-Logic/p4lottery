"""Regression: every precomputed cover must be a valid covering design."""
from __future__ import annotations

import importlib.util
from itertools import combinations
from math import ceil, comb
from pathlib import Path

import pytest

from engine.wheels.budget_wheel import KNOWN_MINIMAL_COVERS

_SCRIPT = (
    Path(__file__).resolve().parents[1]
    / ".agents/skills/lottery-combinatorics/scripts/verify_cover.py"
)


def _schoenheim(v: int, k: int, t: int) -> int:
    if t == 0:
        return 1
    if k == t:
        return comb(v, t)
    return ceil(v * _schoenheim(v - 1, k - 1, t - 1) / k)


@pytest.mark.parametrize("key", sorted(KNOWN_MINIMAL_COVERS))
def test_known_cover_is_valid(key):
    v, k, t = key
    blocks = KNOWN_MINIMAL_COVERS[key]
    assert all(len(set(b)) == k and all(0 <= x < v for x in b) for b in blocks)
    assert len(blocks) >= _schoenheim(v, k, t)
    sets = [frozenset(b) for b in blocks]
    missing = [s for s in combinations(range(v), t) if not any(set(s) <= b for b in sets)]
    assert not missing, f"{len(missing)} uncovered t-subsets, e.g. {missing[:3]}"


@pytest.mark.skipif(not _SCRIPT.exists(), reason="skill script absent")
def test_verify_script_rejects_bad_cover():
    spec = importlib.util.spec_from_file_location("verify_cover", _SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.check([[0, 1, 2, 3, 4, 5]], 8, 6, 4) is False


def test_exact_sizes_for_milp_covers():
    """Sizes proven optimal by exact MILP (HiGHS, 2026-12-01) and verified (10,6,4)."""
    assert len(KNOWN_MINIMAL_COVERS[(8, 6, 4)]) == 7
    assert len(KNOWN_MINIMAL_COVERS[(9, 6, 4)]) == 12
    assert len(KNOWN_MINIMAL_COVERS[(10, 6, 4)]) == 21


def test_greedy_set_cover_relaxes_symmetry_on_skewed_antipopular_pools():
    """Skewed high-number sub-pools (e.g. anti-popular >31) must still achieve 100% t-subset coverage."""
    from engine.adapters import DrawRules
    from engine.wheels.budget_wheel import WheelEngine

    # Archetype 1: Sparse single pool (Mega-Sena 6/60) with high anti-popular pool (sums exceed full-range CI)
    ms_rules = DrawRules(name="Mega-Sena", pick_count=6, number_range=(1, 60), ticket_price=6.0, currency="BRL")
    ms_pool = [34, 37, 39, 41, 43, 46, 47, 48, 49, 51, 52]
    ms_scores = {n: 1.0 for n in ms_pool}
    tkts, tot, cov = WheelEngine(ms_rules).greedy_set_cover(ms_pool, k=6, t=4, max_tickets=60, scores=ms_scores)
    assert cov == tot and tot == comb(len(ms_pool), 4)
    assert len({tuple(t) for t in tkts}) == len(tkts)

    # Archetype 2: High-density single pool (Lotofacil 15/25)
    lf_rules = DrawRules(name="Lotofacil", pick_count=15, number_range=(1, 25), ticket_price=3.5, currency="BRL")
    lf_pool = list(range(10, 26))  # 16 high numbers -> sums skewed high; C(16,15,14)=16
    lf_scores = {n: 1.0 for n in lf_pool}
    tkts_lf, tot_lf, cov_lf = WheelEngine(lf_rules).greedy_set_cover(lf_pool, k=15, t=14, max_tickets=20, scores=lf_scores)
    assert cov_lf == tot_lf

    # Archetype 3: Multi-pool bonus game (Powerball 5/69 + 1/26) with high anti-popular main pool
    pb_rules = DrawRules(
        name="Powerball", pick_count=5, number_range=(1, 69),
        bonus_count=1, bonus_range=(1, 26), ticket_price=2.0, currency="USD",
    )
    pb_pool = [50, 53, 56, 58, 61, 63, 66, 68]
    pb_scores = {n: 1.0 for n in pb_pool}
    tkts_pb, tot_pb, cov_pb = WheelEngine(pb_rules).greedy_set_cover(pb_pool, k=5, t=3, max_tickets=20, scores=pb_scores)
    assert cov_pb == tot_pb

    # Archetype 4: Zero-indexed pool (0..99)
    lm_rules = DrawRules(name="ZeroIdx", pick_count=5, number_range=(0, 99), ticket_price=3.0, currency="BRL")
    lm_pool = [0, 1, 2, 3, 4, 5, 6]
    lm_scores = {n: 1.0 for n in lm_pool}
    tkts_lm, tot_lm, cov_lm = WheelEngine(lm_rules).greedy_set_cover(lm_pool, k=5, t=3, max_tickets=15, scores=lm_scores)
    assert cov_lm == tot_lm
