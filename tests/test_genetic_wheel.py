"""
Genetic Wheel CLI Tests 🎡
==========================
The genetic-wheel command previously used the bare, unseeded `random` module
throughout (population init, crossover, mutation) — every run was
non-reproducible. These tests verify the command is now registered, still
works unseeded (back-compat), and is fully reproducible when a seed is given.
"""

from __future__ import annotations

import itertools
import math
import random
import re

import pytest
from typer.testing import CliRunner
from engine.cli.main import app
from engine.cli.commands.genetic_wheel import WheelGenome

runner = CliRunner()
# Mega-Sena (pick 6) rather than Lotofácil (pick 15): --pool must be >= the
# game's pick_count, and a smaller pick makes the Monte Carlo fitness loop
# fast enough for a test.
GAME = "br/mega-sena"


def _ok(result):
    assert result.exit_code == 0, f"Exit {result.exit_code}:\n{result.output}"
    assert result.output.strip(), "Command produced no output"


def test_genetic_wheel_registered_and_runs_unseeded():
    """Command must be reachable from the top-level CLI (it previously was not wired up)."""
    result = runner.invoke(app, ["genetic-wheel", GAME, "--pool", "8", "--target", "3", "--tickets", "3", "--gens", "3"])
    _ok(result)
    assert "GENETIC WHEEL EVOLVED" in result.output


def test_genetic_wheel_seed_is_reproducible():
    """Same --seed -> byte-identical evolved wheel across independent runs."""
    args = ["genetic-wheel", GAME, "--pool", "8", "--target", "3", "--tickets", "3", "--gens", "5", "--seed", "42"]
    r1 = runner.invoke(app, args)
    r2 = runner.invoke(app, args)
    _ok(r1)
    _ok(r2)
    assert r1.output == r2.output


def test_genetic_wheel_different_seeds_can_differ():
    """Sanity check that --seed actually drives the RNG (not silently ignored)."""
    base = ["genetic-wheel", GAME, "--pool", "8", "--target", "3", "--tickets", "3", "--gens", "5"]
    r1 = runner.invoke(app, base + ["--seed", "1"])
    r2 = runner.invoke(app, base + ["--seed", "2"])
    _ok(r1)
    _ok(r2)
    # Not a strict guarantee for every possible pair, but overwhelmingly likely
    # for two different seeds over a stochastic multi-generation search.
    assert r1.output != r2.output


def test_genetic_wheel_weather_seed_smoke():
    """--weather-seed must not crash and must print the environmental seed panel."""
    result = runner.invoke(app, ["genetic-wheel", GAME, "--pool", "8", "--target", "3", "--tickets", "3", "--gens", "3", "--weather-seed"])
    _ok(result)
    assert "Environmental Seed" in result.output


def test_wheel_genome_estimate_coverage_vs_fitness():
    """estimate_coverage returns pure [0, 1] coverage; fitness divides by sqrt(len(tickets))."""
    full_7_6 = [list(c) for c in itertools.combinations(range(1, 8), 6)]  # 7 tickets -> 100% 6-if-6 on v=7
    wg = WheelGenome(full_7_6, v=7, k=6, t=6, rng=random.Random(123))
    cov = wg.estimate_coverage(trials=200)
    assert cov == pytest.approx(1.0)
    fit = wg.calculate_fitness(trials=200)
    assert fit == pytest.approx(1.0 / math.sqrt(len(full_7_6)))
    assert fit < 0.5  # strictly smaller than pure coverage when > 1 ticket


def test_genetic_wheel_prints_pure_coverage_and_guards_small_pool():
    """CLI reports pure coverage percentage (e.g. 100.0% for C(7,6) with 7 tickets) and rejects pool < pick."""
    res = runner.invoke(app, ["genetic-wheel", GAME, "--pool", "7", "--target", "4", "--tickets", "4", "--gens", "4", "--seed", "7"])
    _ok(res)
    m = re.search(r"Estimated Coverage:\s*([0-9]+(?:\.[0-9]+)?)%", res.output)
    assert m is not None, res.output
    pct = float(m.group(1))
    assert 0.0 <= pct <= 100.0
    # For v=7, k=6, t=4, any 4 tickets cover almost 100% (>50%); raw fitness would be <= 50.0% (100 / sqrt(4) = 50)
    assert pct > 50.0

    # Guard pool_size < pick_count (br/lotofacil pick_count=15 vs default --pool 10)
    bad = runner.invoke(app, ["genetic-wheel", "br/lotofacil", "--pool", "10"])
    assert bad.exit_code == 1
    assert "must be >=" in bad.output
