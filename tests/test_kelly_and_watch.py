"""
Unit Tests for Fractional Kelly Allocator & Watcher Daemon (Track R & Issue 19)
================================================================================
"""

from __future__ import annotations

import math

import pytest
from typer.testing import CliRunner

from engine.adapters import DrawRules
from engine.adapters.br.dia_de_sorte import DiaDeSorteAdapter
from engine.adapters.br.dupla_sena import DuplaSenaAdapter
from engine.adapters.br.lotomania import LotomaniaAdapter
from engine.adapters.registry import registry
from engine.cli.main import app
from engine.modules.kelly_bankroll import (
    KellyResult,
    _display_width,
    compute_expected_prize_share,
    compute_fractional_kelly,
    compute_solo_equity_factor,
    format_kelly_report,
)
from engine.services.games import UnknownGameError

runner = CliRunner()


def _assert_aligned_box(report: str) -> None:
    """Assert every line in the ASCII box has identical visible width and aligned borders."""
    lines = [line for line in report.splitlines() if line.strip()]
    assert len(lines) >= 10
    assert lines[0].startswith("┌") and lines[0].endswith("┐")
    assert lines[-1].startswith("└") and lines[-1].endswith("┘")
    widths = [_display_width(line) for line in lines]
    assert len(set(widths)) == 1, f"Misaligned box widths {widths}:\n{report}"
    for line in lines[1:-1]:
        assert (line.startswith("│") and line.endswith("│")) or (
            line.startswith("├") and line.endswith("┤")
        ), f"Malformed box line: {line!r}"


def test_solo_equity_factor():
    """Verify anti-popular subspace yields higher solo equity than popular."""
    anti_factor = compute_solo_equity_factor(subspace="anti-popular")
    pop_factor = compute_solo_equity_factor(subspace="popular")
    assert anti_factor > pop_factor
    assert anti_factor >= 1.0


@pytest.mark.parametrize(
    "estimated_bets,p_win",
    [
        (1_000_000.0, 1.0 / 50_063_860.0),   # Mega-Sena low volume (lam ~= 0.02)
        (10_000_000.0, 1.0 / 292_201_338.0), # Powerball low volume (lam ~= 0.034)
        (1_000.0, 1.0 / 50_063_860.0),       # Very low lam (~2e-5)
    ],
)
def test_solo_equity_factor_low_lambda_monotonicity(estimated_bets, p_win):
    """Low-volume draws must preserve anti-popular >= uniform (1.0) >= popular."""
    anti = compute_solo_equity_factor(subspace="anti-popular", estimated_bets=estimated_bets, p_win=p_win)
    unif = compute_solo_equity_factor(subspace="uniform", estimated_bets=estimated_bets, p_win=p_win)
    pop = compute_solo_equity_factor(subspace="popular", estimated_bets=estimated_bets, p_win=p_win)
    assert unif == pytest.approx(1.0)
    assert anti >= unif >= pop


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
        assert 0.0 < res.expected_prize_share <= 1.0
        assert "FAVORABLE" in res.verdict
        assert res.recommended_tickets == 13     # floor(2000 * 0.05 * (ev/6) / 6)
        assert res.recommended_capital == 78.0   # 13 * 6.0
        report = format_kelly_report(res)
        assert "1 in 50,063,860" in report
        assert "R$ 6.00" in report
        assert "Fração Esperada Prêmio" in report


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


def test_dupla_sena_weighted_multi_draw_default_and_secondary():
    """KF-04: Dupla Sena defaults to conservative Draw-1-only weighting and supports secondary_jackpot."""
    assert DuplaSenaAdapter.rules.jackpot_odds == 15_890_700
    assert DuplaSenaAdapter.rules.draws_per_event == 2
    assert DuplaSenaAdapter.rules.draw_payout_weights == (1.0, 0.0)
    assert DuplaSenaAdapter.rules.single_draw_top_prize_probability() == pytest.approx(
        1.0 / 15_890_700, rel=1e-12
    )

    p_single = 1.0 / 15_890_700
    exp_share = compute_expected_prize_share(subspace="anti-popular", p_win=p_single)

    # Default: conservative Draw-1-only EV
    res = compute_fractional_kelly(
        lottery="br/dupla-sena",
        jackpot=40_000_000.0,
        bankroll=1000.0,
    )
    assert res.lottery == "br/dupla-sena"
    assert res.probability == pytest.approx(p_single, rel=1e-12)
    assert res.ticket_cost == 3.0
    assert res.currency == "BRL"
    assert res.draws_per_event == 2
    assert res.weighted_multi_draw is True
    assert res.secondary_jackpot is None
    assert res.expected_value == pytest.approx(p_single * exp_share * 40_000_000.0 - 3.0, rel=1e-12)
    report = format_kelly_report(res)
    _assert_aligned_box(report)
    assert "1 in 15,890,700 (1º sorteio)" in report
    assert "Prêmio 2º Sorteio" not in report
    assert "R$ 3.00" in report

    # With explicit secondary_jackpot: adds exact linear EV p_single * exp_share * J2
    res_sec = compute_fractional_kelly(
        lottery="br/dupla-sena",
        jackpot=40_000_000.0,
        bankroll=1000.0,
        secondary_jackpot=3_000_000.0,
    )
    assert res_sec.probability == pytest.approx(p_single, rel=1e-12)
    assert res_sec.secondary_jackpot == 3_000_000.0
    assert res_sec.weighted_multi_draw is True
    assert res_sec.expected_value == pytest.approx(
        p_single * exp_share * (40_000_000.0 + 3_000_000.0) - 3.0, rel=1e-12
    )
    assert res_sec.expected_value - res.expected_value == pytest.approx(
        p_single * exp_share * 3_000_000.0, rel=1e-12
    )
    report_sec = format_kelly_report(res_sec)
    _assert_aligned_box(report_sec)
    assert "Prêmio 2º Sorteio" in report_sec
    assert "R$ 3,000,000.00" in report_sec
    assert "1 in 15,890,700 (por sorteio, 2x)" in report_sec

    # Explicit secondary_jackpot=0 matches Draw-1-only EV and omits secondary row
    res_zero = compute_fractional_kelly(
        lottery="br/dupla-sena",
        jackpot=40_000_000.0,
        bankroll=1000.0,
        secondary_jackpot=0.0,
    )
    assert res_zero.expected_value == pytest.approx(res.expected_value, rel=1e-12)
    report_zero = format_kelly_report(res_zero)
    _assert_aligned_box(report_zero)
    assert "1 in 15,890,700 (1º sorteio)" in report_zero
    assert "Prêmio 2º Sorteio" not in report_zero


def test_equal_payout_multi_draw_uses_compounded_top_prize_probability(monkeypatch):
    """KF-05: Equal-payout multi-draw (draws_per_event=2, draw_payout_weights=None) uses top_prize_probability()."""
    from types import SimpleNamespace
    import engine.modules.kelly_bankroll as kb

    equal_rules = DrawRules(
        name="Equal Dual Draw",
        pick_count=6,
        number_range=(1, 50),
        draws_per_event=2,
        draw_payout_weights=None,
        ticket_price=3.0,
        currency="BRL",
    )
    monkeypatch.setattr(kb.registry, "get_game", lambda _slug: None)
    monkeypatch.setattr(kb, "get_game_adapter", lambda _slug: SimpleNamespace(rules=equal_rules))

    expected_p = -math.expm1(2 * math.log1p(-1.0 / math.comb(50, 6)))
    assert equal_rules.top_prize_probability() == pytest.approx(expected_p, rel=1e-12)

    res = compute_fractional_kelly(
        lottery="xx/equal-dual",
        jackpot=40_000_000.0,
        bankroll=1000.0,
    )
    assert res.probability == pytest.approx(expected_p, rel=1e-12)
    assert res.draws_per_event == 2
    assert res.weighted_multi_draw is False
    report = format_kelly_report(res)
    _assert_aligned_box(report)
    assert "1 in 7,945,350 (2x)" in report


def test_dia_de_sorte_independent_categorical_bonus():
    """KF-01: br/dia-de-sorte ignores independent Mês da Sorte bonus in jackpot odds."""
    expected_odds = math.comb(31, 7)
    assert expected_odds == 2_629_575
    assert DiaDeSorteAdapter.rules.bonus_required_for_jackpot is False
    assert DiaDeSorteAdapter.rules.jackpot_odds == expected_odds
    assert DiaDeSorteAdapter.rules.top_prize_probability() == pytest.approx(1.0 / expected_odds, rel=1e-12)

    game_def = registry.get_game("br/dia-de-sorte")
    assert game_def is not None
    assert game_def.bonus_required_for_jackpot is False
    assert game_def.to_rules().jackpot_odds == expected_odds

    res = compute_fractional_kelly(
        lottery="br/dia-de-sorte",
        jackpot=2_000_000.0,
        bankroll=500.0,
    )
    assert res.lottery == "br/dia-de-sorte"
    assert res.probability == pytest.approx(1.0 / expected_odds, rel=1e-12)
    assert res.ticket_cost == 2.5
    assert res.currency == "BRL"
    report = format_kelly_report(res)
    _assert_aligned_box(report)
    assert "1 in 2,629,575" in report
    assert "R$ 2.50" in report


@pytest.mark.parametrize(
    "slug,expected_odds,expected_currency",
    [
        ("ca/lotto-6-49", 13_983_816, "CAD"),
        ("au/tattslotto", 8_145_060, "AUD"),
        ("uk/lotto", 45_057_474, "GBP"),
        ("be/lotto", 8_145_060, "EUR"),
        ("ca/canadian-lotto-max", math.comb(50, 7), "CAD"),
        ("ca/quebec-49", math.comb(50, 6), "CAD"),
        ("ca/western-max", math.comb(50, 7), "CAD"),
        ("cl/loto", math.comb(39, 6), "CLP"),
    ],
)
def test_supplementary_bonus_registry_games(slug, expected_odds, expected_currency):
    """KF-02: Supplementary-ball games do not multiply jackpot odds by bonus pool."""
    game = registry.get_game(slug)
    assert game is not None
    assert game.bonus_required_for_jackpot is False
    rules = game.to_rules()
    assert rules.bonus_required_for_jackpot is False
    assert rules.jackpot_odds == expected_odds
    assert rules.top_prize_probability() == pytest.approx(1.0 / expected_odds, rel=1e-12)

    res = compute_fractional_kelly(lottery=slug, jackpot=20_000_000.0, bankroll=500.0)
    assert res.probability == pytest.approx(1.0 / expected_odds, rel=1e-12)
    assert res.currency == expected_currency
    report = format_kelly_report(res)
    _assert_aligned_box(report)
    assert f"1 in {expected_odds:,}" in report


def test_texas_two_step_and_registry_bonus_flag_inventory():
    """KF-02 / KF-03: Texas Two Step keeps required bonus; exact 61 registry games have bonus_required_for_jackpot=False."""
    tx = registry.get_game("us/texas-two-step")
    assert tx is not None
    assert tx.bonus_required_for_jackpot is True
    assert tx.to_rules().jackpot_odds == math.comb(35, 4) * 35

    for req_slug in ("us/powerball", "br/mais-milionaria", "eu/euro-millions"):
        g = registry.get_game(req_slug)
        assert g is not None
        assert g.bonus_required_for_jackpot is True

    false_games = [g for g in registry.list_games() if not g.bonus_required_for_jackpot]
    assert len(false_games) == 61
    assert "us/texas-two-step" not in {g.id for g in false_games}
    assert "br/dia-de-sorte" in {g.id for g in false_games}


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

    keno_supp = DrawRules(
        name="Keno Supplementary",
        pick_count=10,
        draw_count=20,
        number_range=(1, 80),
        bonus_count=1,
        bonus_range=(1, 10),
        bonus_required_for_jackpot=False,
        ticket_price=2.0,
        currency="USD",
    )
    assert keno_supp.top_prize_probability() == pytest.approx(expected_p, rel=1e-12)
    assert keno_supp.jackpot_odds == round(math.comb(80, 10) / math.comb(20, 10))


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
    assert "13 apostas" in result.output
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
    """KF-AC1 / KF-AC2: CLI renders exact odds, price, native currency, and aligned boxes across archetypes."""
    cases = [
        (["kelly", "br/mais-milionaria", "--jackpot", "250000000", "--bankroll", "1000"], ["R$ 6.00", "1 in 238,360,500"]),
        (["kelly", "br/dia-de-sorte", "--jackpot", "2000000", "--bankroll", "500"], ["R$ 2.50", "1 in 2,629,575"]),
        (["kelly", "ca/lotto-6-49", "--jackpot", "20000000", "--bankroll", "500"], ["CAD 2.00", "1 in 13,983,816"]),
        (["kelly", "au/tattslotto", "--jackpot", "20000000", "--bankroll", "500"], ["AUD 2.00", "1 in 8,145,060"]),
        (["kelly", "uk/lotto", "--jackpot", "20000000", "--bankroll", "500"], ["GBP 2.00", "1 in 45,057,474"]),
        (["kelly", "br/dupla-sena", "--jackpot", "40000000", "--bankroll", "1000"], ["R$ 3.00", "1 in 15,890,700 (1º sorteio)"]),
        (
            ["kelly", "br/dupla-sena", "--jackpot", "40000000", "--secondary-jackpot", "3000000", "--bankroll", "1000"],
            ["R$ 3.00", "Prêmio 2º Sorteio", "R$ 3,000,000.00", "1 in 15,890,700 (por sorteio, 2x)"],
        ),
        (["kelly", "us/powerball", "--jackpot", "1200000000", "--bankroll", "1000"], ["$ 2.00", "1 in 292,201,338"]),
    ]
    for args, expected_snippets in cases:
        result = runner.invoke(app, args)
        assert result.exit_code == 0, result.output
        _assert_aligned_box(result.output)
        for snippet in expected_snippets:
            assert snippet in result.output, f"Missing {snippet!r} in output for {args}"


def test_kelly_report_alignment_labels_subspaces_and_scientific_f_star():
    """KF-06 / KF-AC2: Verify box alignment, Portuguese labels, dynamic subspace, and adaptive f* formatting."""
    for subspace, expected_label in (
        ("anti-popular", "(Subespaço Anti-Popular)"),
        ("uniform", "(Subespaço Uniform)"),
        ("popular", "(Subespaço Popular)"),
    ):
        res_pos = compute_fractional_kelly(
            lottery="br/mega-sena",
            jackpot=600_000_000.0,
            bankroll=2000.0,
            subspace=subspace,
        )
        report_pos = format_kelly_report(res_pos)
        _assert_aligned_box(report_pos)
        assert expected_label in report_pos
        assert "Solo Equity Multiplier" in report_pos
        assert "Multipler" not in report_pos
        assert "Fração Segura (f_safe)" in report_pos
        assert "Teto Fracionário" in report_pos
        assert "5.0% da banca (máx)" in report_pos
        assert "do Kelly Pleno" not in report_pos
        # Positive tiny f* (< 0.0001%) uses scientific notation rather than 0.0000%
        assert "e-" in report_pos
        assert "0.0000% da banca" not in report_pos

        res_neg = compute_fractional_kelly(
            lottery="br/mega-sena",
            jackpot=10_000_000.0,
            bankroll=2000.0,
            subspace=subspace,
        )
        report_neg = format_kelly_report(res_neg)
        _assert_aligned_box(report_neg)
        assert expected_label in report_neg
        assert "0.0000% da banca" in report_neg

    # Non-tiny f* (>= 0.0001%) uses fixed 4-decimal formatting
    res_big_f = compute_fractional_kelly(
        lottery="xx/high-prob",
        jackpot=10.0,
        bankroll=1000.0,
        custom_ticket_cost=2.0,
        custom_p=0.5,
        estimated_bets=0.0,
    )
    report_big_f = format_kelly_report(res_big_f)
    _assert_aligned_box(report_big_f)
    assert f"{res_big_f.full_kelly_f * 100:.4f}% da banca" in report_big_f


def test_kelly_input_validation_and_estimated_bets():
    """KF-07 / KF-AC3: Validate all numeric/categorical inputs, fraction clamping, bankroll=0, and estimated_bets=0."""
    # Valid edge cases: fraction clamping, estimated_bets=0, bankroll=0
    clamped_hi = compute_fractional_kelly(
        lottery="br/mega-sena",
        jackpot=600_000_000.0,
        bankroll=2000.0,
        fraction=0.25,
    )
    assert clamped_hi.fractional_multiplier == pytest.approx(0.10)

    clamped_lo = compute_fractional_kelly(
        lottery="br/mega-sena",
        jackpot=600_000_000.0,
        bankroll=2000.0,
        fraction=0.0001,
    )
    assert clamped_lo.fractional_multiplier == pytest.approx(0.001)

    no_dilution = compute_fractional_kelly(
        lottery="br/mega-sena",
        jackpot=600_000_000.0,
        bankroll=2000.0,
        estimated_bets=0.0,
    )
    assert no_dilution.estimated_bets == 0.0
    assert no_dilution.expected_prize_share == pytest.approx(1.0)
    assert no_dilution.solo_equity_multiplier == pytest.approx(1.0)

    zero_bankroll = compute_fractional_kelly(
        lottery="br/mega-sena",
        jackpot=600_000_000.0,
        bankroll=0.0,
    )
    assert zero_bankroll.expected_value > 0
    assert zero_bankroll.recommended_tickets == 0
    assert zero_bankroll.recommended_capital == 0.0

    # Invalid jackpot
    for bad_j in (0.0, -100.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            compute_fractional_kelly("br/mega-sena", jackpot=bad_j, bankroll=1000.0)

    # Invalid bankroll
    for bad_b in (-1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            compute_fractional_kelly("br/mega-sena", jackpot=600_000_000.0, bankroll=bad_b)

    # Invalid fraction
    for bad_f in (0.0, -0.05, 1.01, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            compute_fractional_kelly("br/mega-sena", jackpot=600_000_000.0, bankroll=1000.0, fraction=bad_f)

    # Invalid subspace
    for bad_s in ("", "invalid", "random"):
        with pytest.raises(ValueError):
            compute_fractional_kelly("br/mega-sena", jackpot=600_000_000.0, bankroll=1000.0, subspace=bad_s)

    # Invalid estimated_bets
    for bad_eb in (-1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            compute_fractional_kelly("br/mega-sena", jackpot=600_000_000.0, bankroll=1000.0, estimated_bets=bad_eb)

    # Invalid secondary_jackpot (bad numbers, single-draw game, custom_p override)
    for bad_sec in (-1.0, float("nan"), float("inf")):
        with pytest.raises(ValueError):
            compute_fractional_kelly("br/dupla-sena", jackpot=40_000_000.0, bankroll=1000.0, secondary_jackpot=bad_sec)
    with pytest.raises(ValueError):
        compute_fractional_kelly("br/mega-sena", jackpot=600_000_000.0, bankroll=1000.0, secondary_jackpot=3_000_000.0)
    with pytest.raises(ValueError):
        compute_fractional_kelly(
            "br/dupla-sena",
            jackpot=40_000_000.0,
            bankroll=1000.0,
            custom_p=1.0 / 10_000_000,
            secondary_jackpot=3_000_000.0,
        )


def test_kelly_cli_validation_and_estimated_bets():
    """KF-AC3: Invalid CLI flags exit with code 2; valid --estimated-bets and --subspace work cleanly."""
    ok = runner.invoke(
        app,
        [
            "kelly",
            "br/mega-sena",
            "--jackpot", "600000000",
            "--bankroll", "2000",
            "--subspace", "uniform",
            "--estimated-bets", "0",
        ],
    )
    assert ok.exit_code == 0, ok.output
    _assert_aligned_box(ok.output)
    assert "(Subespaço Uniform)" in ok.output
    assert "1.00x" in ok.output
    assert "e-" in ok.output

    invalid_invocations = [
        ["kelly", "br/mega-sena", "--jackpot", "0"],
        ["kelly", "br/mega-sena", "--jackpot", "-100"],
        ["kelly", "br/mega-sena", "--bankroll", "-50"],
        ["kelly", "br/mega-sena", "--fraction", "0"],
        ["kelly", "br/mega-sena", "--fraction", "1.5"],
        ["kelly", "br/mega-sena", "--subspace", "bogus"],
        ["kelly", "br/mega-sena", "--subspace", "[/red]"],
        ["kelly", "br/mega-sena", "--estimated-bets", "-10"],
        ["kelly", "br/mega-sena", "--secondary-jackpot", "3000000"],
        ["kelly", "br/dupla-sena", "--secondary-jackpot", "-100"],
    ]
    for args in invalid_invocations:
        res = runner.invoke(app, args)
        assert res.exit_code == 2, f"Expected exit 2 for {args}, got {res.exit_code}: {res.output}"
        assert "Invalid parameter" in res.output


def test_expected_prize_share_dilution_never_exceeds_jackpot():
    """Poisson co-winner share E[1/(1+K)] stays in (0, 1] and strictly decreases as volume grows."""
    for slug, jackpot in (
        ("br/mega-sena", 1_000_000_000.0),
        ("br/lotofacil", 200_000_000.0),
        ("us/powerball", 1_200_000_000.0),
    ):
        for subspace in ("anti-popular", "uniform", "popular"):
            low = compute_fractional_kelly(
                lottery=slug, jackpot=jackpot, bankroll=1000.0,
                subspace=subspace, estimated_bets=1_000_000.0,
            )
            high = compute_fractional_kelly(
                lottery=slug, jackpot=jackpot, bankroll=1000.0,
                subspace=subspace, estimated_bets=500_000_000.0,
            )
            assert 0.0 < high.expected_prize_share < low.expected_prize_share <= 1.0
            assert high.expected_value < low.expected_value
            assert high.expected_value <= high.probability * jackpot - high.ticket_cost + 1e-9

        anti = compute_fractional_kelly(
            lottery=slug, jackpot=jackpot, bankroll=1000.0,
            subspace="anti-popular", estimated_bets=500_000_000.0,
        )
        unif = compute_fractional_kelly(
            lottery=slug, jackpot=jackpot, bankroll=1000.0,
            subspace="uniform", estimated_bets=500_000_000.0,
        )
        pop = compute_fractional_kelly(
            lottery=slug, jackpot=jackpot, bankroll=1000.0,
            subspace="popular", estimated_bets=500_000_000.0,
        )
        assert anti.expected_prize_share > unif.expected_prize_share > pop.expected_prize_share
        assert anti.expected_value > unif.expected_value > pop.expected_value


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
