"""
Unit Tests for Fractional Kelly Allocator & Watcher Daemon (Track R & Issue 19)
================================================================================
"""

from __future__ import annotations

import math

import pytest
from typer.testing import CliRunner

from engine.adapters import DrawRules
from engine.adapters.br.dupla_sena import DuplaSenaAdapter
from engine.adapters.br.lotomania import LotomaniaAdapter
from engine.cli.main import app
from engine.modules.kelly_bankroll import (
    KellyResult,
    compute_fractional_kelly,
    compute_solo_equity_factor,
    format_kelly_report,
)
from engine.services.games import UnknownGameError

runner = CliRunner()


def test_solo_equity_factor():
    """Verify anti-popular subspace yields higher solo equity than popular."""
    anti_factor = compute_solo_equity_factor(subspace="anti-popular")
    pop_factor = compute_solo_equity_factor(subspace="popular")
    assert anti_factor > pop_factor
    assert anti_factor >= 1.0


def test_positive_ev_kelly_allocation():
    """K-01: Mega-Sena canonical slug and alias resolve to exact odds and R$ 6.00 pricing."""
    for slug in ("br/mega-sena", "mega-sena"):
        res = compute_fractional_kelly(
            lottery=slug,
            jackpot=600_000_000.0,
            bankroll=2000.0,
            fraction=0.05,
        )
        assert res.lottery == "br/mega-sena"
        assert res.probability == pytest.approx(1.0 / 50_063_860, rel=1e-12)
        assert res.ticket_cost == 6.0
        assert res.currency == "BRL"
        assert res.draws_per_event == 1
        assert res.expected_value > 0
        assert "FAVORABLE" in res.verdict
        assert res.recommended_tickets == 16     # floor(100 / 6.0)
        assert res.recommended_capital == 96.0   # 16 * 6.0
        report = format_kelly_report(res)
        assert "1 in 50,063,860" in report
        assert "R$ 6.00" in report


def test_negative_ev_kelly_allocation():
    """Verify Kelly strictly allocates 0 tickets when Expected Value <= 0."""
    res = compute_fractional_kelly(
        lottery="br/mega-sena",
        jackpot=30_000_000.0,
        bankroll=2000.0,
        fraction=0.05,
    )
    assert res.expected_value < 0
    assert "UNFAVORABLE" in res.verdict
    assert res.recommended_capital == 0.0
    assert res.recommended_tickets == 0


def test_lotofacil_high_density_resolution():
    """K-02: High-density single-pool game (br/lotofacil) uses exact odds and R$ 3.50 pricing."""
    res = compute_fractional_kelly(
        lottery="br/lotofacil",
        jackpot=10_000_000.0,
        bankroll=1000.0,
    )
    assert res.lottery == "br/lotofacil"
    assert res.probability == pytest.approx(1.0 / 3_268_760, rel=1e-12)
    assert res.ticket_cost == 3.5
    assert res.currency == "BRL"
    report = format_kelly_report(res)
    assert "1 in 3,268,760" in report
    assert "R$ 3.50" in report


@pytest.mark.parametrize(
    "slug,expected_odds,expected_cost,expected_currency,expected_symbol",
    [
        ("us/powerball", math.comb(69, 5) * math.comb(26, 1), 2.0, "USD", "$"),
        ("br/mais-milionaria", math.comb(50, 6) * math.comb(6, 2), 6.0, "BRL", "R$"),
        ("eu/euro-millions", math.comb(50, 5) * math.comb(12, 2), 2.5, "EUR", "€"),
    ],
)
def test_multi_pool_bonus_games(slug, expected_odds, expected_cost, expected_currency, expected_symbol):
    """K-03: Multi-pool bonus games resolve exact combined odds, price, and native currency."""
    res = compute_fractional_kelly(
        lottery=slug,
        jackpot=500_000_000.0,
        bankroll=1000.0,
    )
    assert res.lottery == slug
    assert res.probability == pytest.approx(1.0 / expected_odds, rel=1e-12)
    assert res.ticket_cost == expected_cost
    assert res.currency == expected_currency
    report = format_kelly_report(res)
    assert f"1 in {expected_odds:,}" in report
    assert f"{expected_symbol} {expected_cost:,.2f}" in report


def test_dupla_sena_multi_draw_probability():
    """K-04: Multi-draw game compounds event probability while preserving single-draw jackpot_odds."""
    assert DuplaSenaAdapter.rules.jackpot_odds == 15_890_700
    assert DuplaSenaAdapter.rules.draws_per_event == 2

    expected_p = -math.expm1(2 * math.log1p(-1.0 / 15_890_700))
    res = compute_fractional_kelly(
        lottery="br/dupla-sena",
        jackpot=40_000_000.0,
        bankroll=1000.0,
    )
    assert res.lottery == "br/dupla-sena"
    assert res.probability == pytest.approx(expected_p, rel=1e-12)
    assert res.ticket_cost == 3.0
    assert res.currency == "BRL"
    assert res.draws_per_event == 2
    report = format_kelly_report(res)
    assert "1 in 7,945,350 (2x)" in report
    assert "R$ 3.00" in report


def test_lotomania_zero_indexed_draw_count_vs_pick_count():
    """K-05: Zero-indexed game with draw_count < pick_count computes C(50, 20) / C(100, 20)."""
    expected_p = math.comb(50, 20) / math.comb(100, 20)
    assert LotomaniaAdapter.rules.draw_count == 20
    assert LotomaniaAdapter.rules.jackpot_odds == 11_372_635

    # Untabulated DrawRules with draw_count derives nearest integer odds combinatorially
    synthetic_rules = DrawRules(
        name="Synthetic Lotomania",
        pick_count=50,
        draw_count=20,
        number_range=(0, 99),
        ticket_price=3.0,
        currency="BRL",
    )
    assert synthetic_rules.jackpot_odds == round(math.comb(100, 20) / math.comb(50, 20))
    assert synthetic_rules.top_prize_probability() == pytest.approx(expected_p, rel=1e-12)

    res = compute_fractional_kelly(
        lottery="br/lotomania",
        jackpot=20_000_000.0,
        bankroll=1000.0,
    )
    assert res.lottery == "br/lotomania"
    assert res.probability == pytest.approx(expected_p, rel=1e-12)
    assert res.ticket_cost == 3.0
    assert res.currency == "BRL"
    assert f"1 in {round(1.0 / expected_p):,}" in format_kelly_report(res)


def test_draw_count_greater_than_pick_count_keno_style():
    """Verify DrawRules handles 0 < pick_count < draw_count <= n (e.g. Keno 10/80 with 20 drawn)."""
    keno = DrawRules(
        name="Keno 10/80",
        pick_count=10,
        draw_count=20,
        number_range=(1, 80),
        ticket_price=1.0,
        currency="USD",
    )
    expected_p = math.comb(20, 10) / math.comb(80, 10)
    assert keno.top_prize_probability() == pytest.approx(expected_p, rel=1e-12)
    assert keno.jackpot_odds == round(math.comb(80, 10) / math.comb(20, 10))

    keno_bonus = DrawRules(
        name="Keno Bonus",
        pick_count=10,
        draw_count=20,
        number_range=(1, 80),
        bonus_count=1,
        bonus_range=(1, 10),
        ticket_price=2.0,
        currency="USD",
    )
    assert keno_bonus.top_prize_probability() == pytest.approx(expected_p / 10.0, rel=1e-12)
    assert keno_bonus.jackpot_odds == round((math.comb(80, 10) * 10) / math.comb(20, 10))


def test_custom_p_override_on_multi_draw_game_clears_draws_per_event():
    """Passing custom_p for a multi-draw game sets draws_per_event=1 and omits (2x) in report."""
    res = compute_fractional_kelly(
        lottery="br/dupla-sena",
        jackpot=40_000_000.0,
        bankroll=1000.0,
        custom_p=1.0 / 10_000_000,
    )
    assert res.probability == pytest.approx(1.0 / 10_000_000, rel=1e-12)
    assert res.draws_per_event == 1
    report = format_kelly_report(res)
    assert "1 in 10,000,000" in report
    assert "(2x)" not in report


def test_patched_get_game_adapter_when_registry_returns_none(monkeypatch):
    """When registry.get_game returns None, patched get_game_adapter still provides rules."""
    from types import SimpleNamespace
    import engine.modules.kelly_bankroll as kb

    custom_rules = DrawRules(
        name="Patched Keno",
        pick_count=10,
        draw_count=20,
        number_range=(1, 80),
        ticket_price=2.5,
        currency="EUR",
    )
    monkeypatch.setattr(kb.registry, "get_game", lambda _slug: None)
    monkeypatch.setattr(kb, "get_game_adapter", lambda _slug: SimpleNamespace(rules=custom_rules))

    res = compute_fractional_kelly(
        lottery="xx/patched-keno",
        jackpot=50_000_000.0,
        bankroll=1000.0,
    )
    assert res.lottery == "xx/patched-keno"
    assert res.probability == pytest.approx(math.comb(20, 10) / math.comb(80, 10), rel=1e-12)
    assert res.ticket_cost == 2.5
    assert res.currency == "EUR"
    assert res.draws_per_event == 1


def test_generic_registry_game_at_lotto():
    """K-06: Generic registry game without custom adapter resolves combinatorial odds and EUR cost."""
    res = compute_fractional_kelly(
        lottery="at/lotto",
        jackpot=30_000_000.0,
        bankroll=1000.0,
    )
    assert res.lottery == "at/lotto"
    assert res.probability == pytest.approx(1.0 / math.comb(45, 6), rel=1e-12)
    assert res.ticket_cost == 2.0
    assert res.currency == "EUR"
    report = format_kelly_report(res)
    assert f"1 in {math.comb(45, 6):,}" in report
    assert "€ 2.00" in report


def test_currency_code_fallback_in_report():
    """Currencies outside BRL/USD/EUR render their ISO code cleanly."""
    res = KellyResult(
        lottery="au/oz-lotto-tuesday",
        jackpot=50_000_000.0,
        bankroll=1000.0,
        ticket_cost=2.0,
        probability=1.0 / 62_891_499,
        net_odds=25_000_000.0,
        expected_value=-1.0,
        full_kelly_f=0.0,
        fractional_multiplier=0.05,
        safe_fraction=0.0,
        recommended_capital=0.0,
        recommended_tickets=0,
        solo_equity_multiplier=1.0,
        verdict="UNFAVORABLE (NEGATIVE EV — ZERO ALLOCATION)",
        currency="AUD",
    )
    report = format_kelly_report(res)
    assert "AUD 2.00" in report


def test_overrides_and_validation():
    """K-07: Explicit overrides replace canonical values; invalid overrides raise ValueError."""
    res = compute_fractional_kelly(
        lottery="br/mega-sena",
        jackpot=600_000_000.0,
        bankroll=2000.0,
        custom_ticket_cost=10.0,
        custom_p=1.0 / 10_000_000,
    )
    assert res.ticket_cost == 10.0
    assert res.probability == pytest.approx(1.0 / 10_000_000, rel=1e-12)

    # Unknown slug succeeds when BOTH custom_p and custom_ticket_cost are supplied
    custom = compute_fractional_kelly(
        lottery="xx/custom-game",
        jackpot=5_000_000.0,
        bankroll=1000.0,
        custom_ticket_cost=4.0,
        custom_p=1.0 / 1_000_000,
    )
    assert custom.lottery == "xx/custom-game"
    assert custom.ticket_cost == 4.0
    assert custom.probability == pytest.approx(1.0 / 1_000_000, rel=1e-12)

    # Unknown slug with only one override still raises UnknownGameError
    with pytest.raises(UnknownGameError):
        compute_fractional_kelly("xx/custom-game", jackpot=5_000_000.0, bankroll=1000.0, custom_ticket_cost=4.0)
    with pytest.raises(UnknownGameError):
        compute_fractional_kelly("xx/custom-game", jackpot=5_000_000.0, bankroll=1000.0, custom_p=1e-6)

    # Invalid custom_ticket_cost
    for bad_cost in (0.0, -5.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            compute_fractional_kelly("br/mega-sena", jackpot=600_000_000.0, bankroll=1000.0, custom_ticket_cost=bad_cost)

    # Invalid custom_p
    for bad_p in (0.0, -0.01, 1.01, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            compute_fractional_kelly("br/mega-sena", jackpot=600_000_000.0, bankroll=1000.0, custom_p=bad_p)


def test_unknown_game_raises_and_cli_exits_1():
    """K-08 / K-AC2: Unknown game raises UnknownGameError in Python and exits 1 in CLI."""
    with pytest.raises(UnknownGameError):
        compute_fractional_kelly("xx/nonexistent", jackpot=100_000_000.0, bankroll=1000.0)

    result = runner.invoke(app, ["kelly", "xx/nonexistent"])
    assert result.exit_code == 1
    assert "xx/nonexistent" in result.output


def test_kelly_cli_command(tmp_path):
    """Test CLI `./p4lottery kelly` execution, pricing, and markdown report export."""
    export_file = tmp_path / "kelly_report.md"
    result = runner.invoke(app, [
        "kelly",
        "br/mega-sena",
        "--jackpot", "600000000",
        "--bankroll", "2000",
        "--fraction", "0.05",
        "--export-md", str(export_file),
    ])
    assert result.exit_code == 0
    assert "FRACTIONAL KELLY BANKROLL ALLOCATOR" in result.output
    assert "BR/MEGA-SENA" in result.output
    assert "R$ 6.00" in result.output
    assert "1 in 50,063,860" in result.output
    assert "16 apostas" in result.output
    assert export_file.is_file()
    assert "FRACTIONAL KELLY" in export_file.read_text(encoding="utf-8")


def test_kelly_cli_ticket_cost_override_and_validation():
    """K-07 / K-AC3: CLI `--ticket-cost` overrides price and rejects non-positive values."""
    expected = compute_fractional_kelly(
        lottery="br/mega-sena",
        jackpot=600_000_000.0,
        bankroll=2000.0,
        custom_ticket_cost=10.0,
    )
    ok = runner.invoke(app, [
        "kelly",
        "br/mega-sena",
        "--jackpot", "600000000",
        "--bankroll", "2000",
        "--ticket-cost", "10.0",
    ])
    assert ok.exit_code == 0
    assert "R$ 10.00" in ok.output
    assert f"{expected.recommended_tickets:,} apostas" in ok.output

    bad = runner.invoke(app, [
        "kelly",
        "br/mega-sena",
        "--ticket-cost", "0",
    ])
    assert bad.exit_code == 2


def test_kelly_cli_multi_archetype_outputs():
    """K-AC1: CLI renders exact odds, price, and native currency across archetypes."""
    cases = [
        (["kelly", "br/mais-milionaria", "--jackpot", "250000000", "--bankroll", "1000"], ["R$ 6.00", "1 in 238,360,500"]),
        (["kelly", "br/dupla-sena", "--jackpot", "40000000", "--bankroll", "1000"], ["R$ 3.00", "1 in 7,945,350 (2x)"]),
        (["kelly", "us/powerball", "--jackpot", "1200000000", "--bankroll", "1000"], ["$ 2.00", "1 in 292,201,338"]),
    ]
    for args, expected_snippets in cases:
        result = runner.invoke(app, args)
        assert result.exit_code == 0, result.output
        for snippet in expected_snippets:
            assert snippet in result.output, f"Missing {snippet!r} in output for {args}"


def test_watch_cli_command_once():
    """Test CLI `./p4lottery watch --once` execution."""
    result = runner.invoke(app, [
        "watch",
        "br/mega-sena",
        "--once",
        "--no-notify",
    ])
    assert result.exit_code == 0
    assert "P4LOTTERY LIVE WATCHER DAEMON" in result.output
    assert "Concurso #" in result.output
    assert "Ciclo de verificação #1 concluído" in result.output
