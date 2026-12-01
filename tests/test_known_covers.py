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
    """Sizes proven optimal by exact MILP (HiGHS, 2026-12-01)."""
    assert len(KNOWN_MINIMAL_COVERS[(8, 6, 4)]) == 7
    assert len(KNOWN_MINIMAL_COVERS[(9, 6, 4)]) == 12
