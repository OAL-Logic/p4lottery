"""
Tests for the Exploratory Global Lottery Observatory Thin-Slice Prototype 🔭
===========================================================================
Verifies all Observatory capabilities across 3+ distinct global game archetypes:
  - br/mega-sena  (6/60 sparse single-pool)
  - br/lotofacil  (15/25 high-density single-pool)
  - us/powerball  (5/69 + 1/26 multi-pool bonus ball)
  - synthetic 0-indexed pool (0..99) for universal DrawRules agnosticism

Also verifies 3-Altitude progressive disclosure, Modular Lens Patchbay blending,
non-mutating Orthodox Combinatorial Hygiene, 3-Second Ticket X-Ray + DESIGN.md
ANSI / NO_COLOR / --plain parity, and Spaghetti Comparison via canonical CLI.
"""

from __future__ import annotations

import re

import pytest
from rich.console import Console
from typer.testing import CliRunner

from engine.adapters import DrawRules
from engine.cli.commands.observatory import PALETTE, render_observatory_result
from engine.cli.main import app
from engine.modules.observatory import (
    Altitude,
    HygieneLevel,
    compute_hygiene_thresholds,
    compute_max_ac,
    evaluate_ticket_xray,
    parse_lens_spec,
    run_observatory,
    sample_pure_random_ticket,
)

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
runner = CliRunner()

ARCHETYPES = [
    ("br/mega-sena", 6, (1, 60), 0, "50,063,860"),
    ("br/lotofacil", 15, (1, 25), 0, "3,268,760"),
    ("us/powerball", 5, (1, 69), 1, "292,201,338"),
]


# ---------------------------------------------------------------------------
# 1. Modular Lens Patchbay Parsing & Normalization
# ---------------------------------------------------------------------------

def test_parse_lens_spec_normalizes_weights_and_random_aliases():
    lenses = parse_lens_spec("markov:50,weighted:30,hardware_rng:20")
    assert len(lenses) == 3
    assert [l.name for l in lenses] == ["markov", "weighted", "random"]
    assert lenses[2].is_random is True
    assert lenses[2].category == "hardware-rng"
    assert pytest.approx(sum(l.weight for l in lenses), abs=1e-9) == 1.0
    assert pytest.approx(lenses[0].weight, abs=1e-9) == 0.5


def test_parse_lens_spec_equal_weights_and_unknown_rejection():
    lenses = parse_lens_spec("markov,random")
    assert len(lenses) == 2
    assert pytest.approx(lenses[0].weight, abs=1e-9) == 0.5
    assert pytest.approx(lenses[1].weight, abs=1e-9) == 0.5

    with pytest.raises(ValueError, match="Unknown lens"):
        parse_lens_spec("nonexistent_lens_xyz:50,random:50")

    with pytest.raises(ValueError, match="must be > 0"):
        parse_lens_spec("markov:0,random:100")


# ---------------------------------------------------------------------------
# 2. Universal Game Agnosticism & Analytical Hygiene Thresholds
# ---------------------------------------------------------------------------

def test_compute_max_ac_across_archetypes():
    mega = DrawRules(name="Mega-Sena", pick_count=6, number_range=(1, 60))
    loto = DrawRules(name="Lotofácil", pick_count=15, number_range=(1, 25))
    pb = DrawRules(name="Powerball", pick_count=5, number_range=(1, 69), bonus_count=1, bonus_range=(1, 26))
    zero_idx = DrawRules(name="ZeroPool", pick_count=6, number_range=(0, 99))

    assert compute_max_ac(mega) == 10
    assert compute_max_ac(loto) == 10
    assert compute_max_ac(pb) == 6
    assert compute_max_ac(zero_idx) == 10


def test_hygiene_prunes_extreme_ticket_and_passes_under_off():
    mega = DrawRules(name="Mega-Sena", pick_count=6, number_range=(1, 60))
    extreme_ticket = [1, 2, 3, 4, 5, 6]

    th_off = compute_hygiene_thresholds(mega, HygieneLevel.OFF)
    th_bal = compute_hygiene_thresholds(mega, HygieneLevel.BALANCED)
    th_str = compute_hygiene_thresholds(mega, HygieneLevel.STRICT)

    x_off = evaluate_ticket_xray(extreme_ticket, mega, th_off)
    x_bal = evaluate_ticket_xray(extreme_ticket, mega, th_bal)
    x_str = evaluate_ticket_xray(extreme_ticket, mega, th_str)

    assert x_off.hygiene_passed is True
    assert x_bal.hygiene_passed is False
    assert "sum_range" in x_bal.failed_reasons
    assert "ac_value" in x_bal.failed_reasons
    assert "consecutive_run" in x_bal.failed_reasons
    assert x_str.hygiene_passed is False
    assert th_str.sum_min >= th_bal.sum_min
    assert th_str.sum_max <= th_bal.sum_max
    assert th_str.ac_min >= th_bal.ac_min


def test_hygiene_does_not_mutate_scorer_weights():
    """Toggling off/balanced/strict must leave the coalesced scorer weight vector identical."""
    res_off = run_observatory(
        "br/mega-sena",
        lenses_spec="markov:60,weighted:40",
        hygiene=HygieneLevel.OFF,
        limit=120,
        seed=123,
    )
    res_bal = run_observatory(
        "br/mega-sena",
        lenses_spec="markov:60,weighted:40",
        hygiene=HygieneLevel.BALANCED,
        limit=120,
        seed=123,
    )
    res_str = run_observatory(
        "br/mega-sena",
        lenses_spec="markov:60,weighted:40",
        hygiene=HygieneLevel.STRICT,
        limit=120,
        seed=123,
    )

    assert res_off.coalesced_scores == res_bal.coalesced_scores
    assert res_bal.coalesced_scores == res_str.coalesced_scores


def test_zero_indexed_pool_random_sampling_and_xray():
    rules = DrawRules(name="ZeroPool", pick_count=8, number_range=(0, 99))
    nums, bonus = sample_pure_random_ticket(rules)
    assert len(nums) == 8
    assert bonus == []
    assert rules.validate(nums, bonus)
    th = compute_hygiene_thresholds(rules, HygieneLevel.BALANCED)
    xray = evaluate_ticket_xray(nums, rules, th)
    assert xray.odd_count + xray.even_count == 8
    assert xray.jackpot_odds == rules.jackpot_odds


# ---------------------------------------------------------------------------
# 3. Cross-Archetype Observatory Engine Verification (3 Global Archetypes)
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("game_id,pick_count,num_range,bonus_count,expected_odds", ARCHETYPES)
def test_observatory_engine_across_three_archetypes(
    game_id: str,
    pick_count: int,
    num_range: tuple[int, int],
    bonus_count: int,
    expected_odds: str,
):
    res = run_observatory(
        game_id=game_id,
        lenses_spec="markov:50,weighted:30,random:20",
        altitude=Altitude.EXPLORER,
        hygiene=HygieneLevel.BALANCED,
        limit=120,
        seed=42,
    )

    assert res.game_id == game_id
    assert res.rules.pick_count == pick_count
    assert res.rules.number_range == num_range
    assert res.rules.bonus_count == bonus_count
    assert f"{res.primary_xray.jackpot_odds:,}" == expected_odds

    # Validate primary, baseline, and all Spaghetti Comparison tickets against DrawRules
    for row in res.spaghetti_rows:
        assert len(row.xray.numbers) == pick_count
        assert row.xray.numbers == sorted(row.xray.numbers)
        assert len(row.xray.bonus) == bonus_count
        assert res.rules.validate(row.xray.numbers, row.xray.bonus)

    # Spaghetti Comparison must include Coalesced Blend + Pure Random (OS Hardware)
    labels = [r.label for r in res.spaghetti_rows]
    assert "Coalesced Blend" in labels
    assert "Pure Random (OS Hardware)" in labels
    assert any(r.is_baseline for r in res.spaghetti_rows)
    assert any(r.is_coalesced for r in res.spaghetti_rows)


# ---------------------------------------------------------------------------
# 4. Canonical CLI Tests: 3-Altitude Disclosure, Plain/NO_COLOR & ANSI Palette
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("game_id,_pick,_range,bonus_count,expected_odds", ARCHETYPES)
def test_cli_observatory_three_archetypes_plain(
    game_id: str,
    _pick: int,
    _range: tuple[int, int],
    bonus_count: int,
    expected_odds: str,
):
    result = runner.invoke(
        app,
        [
            "observatory",
            game_id,
            "--altitude",
            "explorer",
            "--hygiene",
            "balanced",
            "--lenses",
            "markov:50,weighted:30,random:20",
            "--limit",
            "100",
            "--seed",
            "7",
            "--plain",
        ],
    )
    assert result.exit_code == 0, result.output
    out = result.output

    # Zero ANSI escape codes under --plain
    assert ANSI_RE.search(out) is None

    # 3-Second Ticket X-Ray required fields
    assert "TICKET X-RAY" in out
    assert game_id in out
    assert "Lens Blend" in out
    assert "ODD" in out or "EVN" in out
    assert "Contrarian:" in out
    assert f"1 in {expected_odds}" in out
    if bonus_count > 0:
        assert "BON:" in out

    # Explorer includes Spaghetti Comparison but hides Lab Telemetry
    assert "Spaghetti Comparison" in out
    assert "Pure Random" in out
    assert "Baseline" in out
    assert "LAB TELEMETRY" not in out


def test_cli_three_altitudes_progressive_disclosure():
    # Altitude 1: Ritual — Ticket X-Ray only, zero Spaghetti/Lab clutter
    r_ritual = runner.invoke(
        app,
        ["observatory", "br/mega-sena", "--altitude", "ritual", "--limit", "80", "--seed", "9", "--plain"],
    )
    assert r_ritual.exit_code == 0, r_ritual.output
    assert "TICKET X-RAY" in r_ritual.output
    assert "Spaghetti Comparison" not in r_ritual.output
    assert "LAB TELEMETRY" not in r_ritual.output

    # Altitude 2: Explorer — Ticket X-Ray + Spaghetti Comparison, no Lab Telemetry
    r_explorer = runner.invoke(
        app,
        ["observatory", "br/mega-sena", "--altitude", "explorer", "--limit", "80", "--seed", "9", "--plain"],
    )
    assert r_explorer.exit_code == 0, r_explorer.output
    assert "TICKET X-RAY" in r_explorer.output
    assert "Spaghetti Comparison" in r_explorer.output
    assert "LAB TELEMETRY" not in r_explorer.output

    # Altitude 3: Lab — Ticket X-Ray + Spaghetti Comparison + Lab Telemetry
    r_lab = runner.invoke(
        app,
        ["observatory", "br/mega-sena", "--altitude", "lab", "--limit", "80", "--seed", "9", "--plain"],
    )
    assert r_lab.exit_code == 0, r_lab.output
    assert "TICKET X-RAY" in r_lab.output
    assert "Spaghetti Comparison" in r_lab.output
    assert "LAB TELEMETRY" in r_lab.output
    assert "Null Hypothesis (H0)" in r_lab.output
    assert "Top-10 Coalesced Weights" in r_lab.output


def test_cli_no_color_env_fallback(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("NO_COLOR", "1")
    result = runner.invoke(
        app,
        ["observatory", "us/powerball", "--altitude", "explorer", "--limit", "80", "--seed", "11"],
    )
    assert result.exit_code == 0, result.output
    assert ANSI_RE.search(result.output) is None
    assert "TICKET X-RAY" in result.output
    assert "BON:" in result.output


def test_design_md_warm_observatory_ansi_palette_emission():
    """Verify non-plain rendering emits DESIGN.md Warm Observatory 24-bit ANSI sequences."""
    res = run_observatory(
        "us/powerball",
        altitude=Altitude.EXPLORER,
        hygiene=HygieneLevel.BALANCED,
        limit=80,
        seed=5,
    )
    console = Console(force_terminal=True, color_system="truecolor", record=True, width=100)
    render_observatory_result(res, console, plain=False)
    ansi_out = console.export_text(styles=True)

    # Confirm ANSI sequences are present and match DESIGN.md primary (#93A5FD -> 147;165;253)
    # and accent (#FF8254 -> 255;130;84)
    assert ANSI_RE.search(ansi_out) is not None
    assert PALETTE["primary"] == "#93A5FD"
    assert PALETTE["accent"] == "#FF8254"
    assert PALETTE["pass"] == "#4AD6C5"
    assert "147;165;253" in ansi_out
    assert "255;130;84" in ansi_out


def test_cli_invalid_altitude_hygiene_or_game_exits_nonzero():
    r_alt = runner.invoke(app, ["observatory", "br/mega-sena", "--altitude", "invalid"])
    assert r_alt.exit_code != 0

    r_hyg = runner.invoke(app, ["observatory", "br/mega-sena", "--hygiene", "extreme"])
    assert r_hyg.exit_code != 0

    r_game = runner.invoke(app, ["observatory", "xx/not-a-real-game", "--plain"])
    assert r_game.exit_code != 0
