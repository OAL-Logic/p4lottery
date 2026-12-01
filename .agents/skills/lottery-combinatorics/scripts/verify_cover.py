#!/usr/bin/env python3
"""Verify a covering design C(v, k, t) and compare it with the Schoenheim bound.

This is a targeted check script, not a CLI. It imports only the standard library
and the engine tables, so it works for any (v, k, t) without game assumptions.

Usage:
    python3 verify_cover.py --known            # check engine KNOWN_MINIMAL_COVERS
    python3 verify_cover.py --v 9 --k 6 --t 4 --file blocks.json
"""
from __future__ import annotations

import argparse
import json
import sys
from itertools import combinations
from math import ceil, comb


def schoenheim_bound(v: int, k: int, t: int) -> int:
    """Lower bound L(v,k,t) = ceil(v/k * L(v-1,k-1,t-1)), with L(v,k,0) = 1."""
    if t == 0:
        return 1
    if k == t:
        return comb(v, t)
    return ceil(v * schoenheim_bound(v - 1, k - 1, t - 1) / k)


def uncovered(blocks: list[list[int]], v: int, k: int, t: int) -> list[tuple[int, ...]]:
    """Return every t-subset of range(v) that no block contains."""
    block_sets = [frozenset(b) for b in blocks]
    return [
        s for s in combinations(range(v), t)
        if not any(set(s) <= b for b in block_sets)
    ]


def check(blocks: list[list[int]], v: int, k: int, t: int, label: str = "") -> bool:
    problems = []
    for i, b in enumerate(blocks):
        if len(set(b)) != k:
            problems.append(f"block {i} has {len(set(b))} distinct values, expected {k}")
        if any(not 0 <= x < v for x in b):
            problems.append(f"block {i} has a value outside 0..{v - 1}")
    missing = uncovered(blocks, v, k, t)
    bound = schoenheim_bound(v, k, t)
    total = comb(v, t)
    ok = not problems and not missing
    print(
        f"{label}C({v},{k},{t}): blocks={len(blocks)} "
        f"schoenheim_lower_bound={bound} t_subsets={total} "
        f"uncovered={len(missing)} -> {'OK' if ok else 'FAIL'}"
    )
    for p in problems:
        print(f"  ! {p}")
    for s in missing[:5]:
        print(f"  ! uncovered t-subset {s}")
    if len(blocks) < bound:
        print("  ! fewer blocks than the proven lower bound: the design cannot be a valid cover")
        return False
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--known", action="store_true")
    ap.add_argument("--v", type=int)
    ap.add_argument("--k", type=int)
    ap.add_argument("--t", type=int)
    ap.add_argument("--file", help="JSON list of blocks, 0-indexed into the pool")
    a = ap.parse_args()

    if a.known:
        from engine.wheels.budget_wheel import KNOWN_MINIMAL_COVERS
        results = [check(b, *key, label="engine ") for key, b in KNOWN_MINIMAL_COVERS.items()]
        return 0 if all(results) else 1
    if None in (a.v, a.k, a.t) or not a.file:
        ap.error("give --known, or --v --k --t --file")
    with open(a.file, encoding="utf-8") as fh:
        blocks = json.load(fh)
    return 0 if check(blocks, a.v, a.k, a.t) else 1


if __name__ == "__main__":
    sys.exit(main())
