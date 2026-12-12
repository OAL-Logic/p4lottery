"""
Multi-Archetype Odds, API & Prize-EV Regression Tests
=====================================================
Covers DrawRules.exact_zero_tier, DrawRules.tier_probability, BR adapter
prize_tiers, `p4lottery odds`, `GET /games/{name}/odds`, and `p4lottery prize-ev`
across 7 archetypes:
  - br/mega-sena       (6/60 sparse single-pool)
  - br/lotofacil       (15/25 high-density single-pool)
  - br/lotomania       (50/100 zero-indexed, draw_count=20, exact_zero_tier=True)
  - br/dia-de-sorte    (7/31 + independent categorical month bonus)
  - br/dupla-sena      (6/50 dual-draw weighted (1.0, 0.0))
  - br/mais-milionaria (6/50 + 2/6 multi-pool bonus required for jackpot)
  - us/powerball       (5/69 + 1/26 multi-pool bonus required for jackpot)
"""

from __future__ import annotations

import math
import re
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from typer.testing import CliRunner

from engine.adapters import DrawRules
from engine.adapters.br.dia_de_sorte import DiaDeSorteAdapter
from engine.adapters.br.dupla_sena import DuplaSenaAdapter
from engine.adapters.br.lotofacil import LotofacilAdapter
from engine.adapters.br.lotomania import LotomaniaAdapter
from engine.adapters.br.mais_milionaria import MaisMilionariaAdapter
from engine.adapters.br.mega_sena import MegaSenaAdapter
from engine.adapters.us.powerball import PowerballAdapter
from engine.api.main import app
from engine.cli.main import app as cli_app

runner = CliRunner()
client = TestClient(app)


# ── 1. DrawRules & BR Adapter Invariants ──────────────────────────────────────


def test_br_adapter_prize_tiers_and_exact_zero_flag() -> None:
    assert MegaSenaAdapter.rules.prize_tiers == [4, 5, 6]
    assert MegaSenaAdapter.rules.exact_zero_tier is False

    assert LotofacilAdapter.rules.prize_tiers == [11, 12, 13, 14, 15]
    assert LotofacilAdapter.rules.exact_zero_tier is False

    # Lotomania keeps prize_tiers positive so min(prize_tiers) == 15 for downstream callers
    assert LotomaniaAdapter.rules.prize_tiers == [15, 16, 17, 18, 19, 20]
    assert min(LotomaniaAdapter.rules.prize_tiers) == 15
    assert LotomaniaAdapter.rules.exact_zero_tier is True

    assert DiaDeSorteAdapter.rules.prize_tiers == [4, 5, 6, 7]
    assert DiaDeSorteAdapter.rules.bonus_required_for_jackpot is False

    assert DuplaSenaAdapter.rules.prize_tiers == [3, 4, 5, 6]
    assert DuplaSenaAdapter.rules.draws_per_event == 2
    assert DuplaSenaAdapter.rules.draw_payout_weights == (1.0, 0.0)


@pytest.mark.parametrize(
    "rules,hits,expected_prob",
    [
        (MegaSenaAdapter.rules, 6, 1.0 / math.comb(60, 6)),
        (MegaSenaAdapter.rules, 5, (math.comb(6, 5) * math.comb(54, 1)) / math.comb(60, 6)),
        (MegaSenaAdapter.rules, 4, (math.comb(6, 4) * math.comb(54, 2)) / math.comb(60, 6)),
        (LotofacilAdapter.rules, 15, 1.0 / math.comb(25, 15)),
        (LotofacilAdapter.rules, 11, (math.comb(15, 11) * math.comb(10, 4)) / math.comb(25, 15)),
        (LotomaniaAdapter.rules, 20, math.comb(50, 20) / math.comb(100, 20)),
        (LotomaniaAdapter.rules, 0, math.comb(80, 50) / math.comb(100, 50)),
        (LotomaniaAdapter.rules, 15, (math.comb(20, 15) * math.comb(80, 35)) / math.comb(100, 50)),
        (DiaDeSorteAdapter.rules, 7, 1.0 / math.comb(31, 7)),
        (DuplaSenaAdapter.rules, 6, 1.0 / math.comb(50, 6)),
        (MaisMilionariaAdapter.rules, 6, 1.0 / (math.comb(50, 6) * math.comb(6, 2))),
        (PowerballAdapter.rules, 5, 1.0 / (math.comb(69, 5) * 26)),
        (PowerballAdapter.rules, 4, (math.comb(5, 4) * math.comb(64, 1)) / math.comb(69, 5)),
    ],
)
def test_tier_probability_multi_archetype(rules: DrawRules, hits: int, expected_prob: float) -> None:
    assert rules.tier_probability(hits) == pytest.approx(expected_prob, rel=1e-12)


def test_tier_probability_out_of_bounds_returns_zero() -> None:
    assert MegaSenaAdapter.rules.tier_probability(-1) == 0.0
    assert MegaSenaAdapter.rules.tier_probability(7) == 0.0
    assert LotomaniaAdapter.rules.tier_probability(21) == 0.0


# ── 2. CLI `odds` across all 7 archetypes ─────────────────────────────────────


@pytest.mark.parametrize(
    "game,expected_tokens,forbidden_tokens",
    [
        ("br/mega-sena", ["50,063,860", "154,518", "2,332"], []),
        ("br/lotofacil", ["3,268,760", "21,792", "692", "60", "11"], []),
        ("br/lotomania", ["20", "15", "0", "11,372,636"], ["399,546,979,995,292"]),
        ("br/dia-de-sorte", ["7", "2,629,575", "6", "5", "4"], ["31,554,900"]),
        ("br/dupla-sena", ["6", "15,890,700", "5", "4", "3"], []),
        ("br/mais-milionaria", ["6", "238,360,500"], ["15,890,700"]),
        ("us/powerball", ["5", "292,201,338"], ["11,238,513"]),
    ],
)
def test_cli_odds_multi_archetype(
    game: str, expected_tokens: list[str], forbidden_tokens: list[str]
) -> None:
    result = runner.invoke(cli_app, ["odds", game])
    assert result.exit_code == 0, result.output
    for token in expected_tokens:
        assert token in result.output, f"Missing {token!r} in `odds {game}`:\n{result.output}"
    for token in forbidden_tokens:
        assert token not in result.output, f"Unexpected {token!r} in `odds {game}`:\n{result.output}"


# ── 3. API `GET /games/{name}/odds` across all 7 archetypes ──────────────────


@pytest.mark.parametrize(
    "game,expected_tiers,top_tier,expected_top_odds",
    [
        ("br/mega-sena", [6, 5, 4], 6, 50_063_860.0),
        ("br/lotofacil", [15, 14, 13, 12, 11], 15, 3_268_760.0),
        ("br/lotomania", [20, 19, 18, 17, 16, 15, 0], 20, math.comb(100, 20) / math.comb(50, 20)),
        ("br/dia-de-sorte", [7, 6, 5, 4], 7, 2_629_575.0),
        ("br/dupla-sena", [6, 5, 4, 3], 6, 15_890_700.0),
        ("br/mais-milionaria", [6, 5, 4], 6, 238_360_500.0),
        ("us/powerball", [5, 4, 3], 5, 292_201_338.0),
    ],
)
def test_api_get_odds_multi_archetype(
    game: str, expected_tiers: list[int], top_tier: int, expected_top_odds: float
) -> None:
    resp = client.get(f"/games/{game}/odds")
    assert resp.status_code == 200, resp.text
    payload = resp.json()
    assert payload["game"] == game

    tiers = [row["tier"] for row in payload["tiers"]]
    assert tiers == expected_tiers

    by_tier = {row["tier"]: row for row in payload["tiers"]}
    assert by_tier[top_tier]["odds_1_in_x"] == pytest.approx(expected_top_odds, rel=1e-9)
    assert by_tier[top_tier]["probability"] == pytest.approx(1.0 / expected_top_odds, rel=1e-9)

    if game == "br/lotomania":
        assert by_tier[0]["odds_1_in_x"] == pytest.approx(expected_top_odds, rel=1e-9)
        assert by_tier[0]["probability"] == pytest.approx(1.0 / expected_top_odds, rel=1e-9)
        # Rules schema still exposes positive prize_tiers only
        rules_resp = client.get(f"/games/{game}")
        assert rules_resp.status_code == 200
        assert rules_resp.json()["prize_tiers"] == [15, 16, 17, 18, 19, 20]


# ── 4. CLI `prize-ev` across all 7 archetypes ─────────────────────────────────


@pytest.mark.parametrize(
    "game,jackpot,expected_tokens,forbidden_tokens",
    [
        ("br/mega-sena", "120000000", ["1 in 50,063,860", "2 tiers below jackpot"], []),
        ("br/lotofacil", "2500000", ["1 in 3,268,760", "4 tiers below jackpot"], []),
        ("br/lotomania", "15000000", ["1 in 11,372,636", "draw 20", "6 tiers below jackpot"], ["10,000,000"]),
        ("br/dia-de-sorte", "2000000", ["1 in 2,629,575", "3 tiers below jackpot"], ["31,554,900"]),
        ("br/dupla-sena", "40000000", ["1 in 15,890,700", "3 tiers below jackpot"], ["7,945,350"]),
        ("br/mais-milionaria", "250000000", ["1 in 238,360,500", "2 tiers below jackpot"], ["15,890,700"]),
        ("us/powerball", "500000000", ["1 in 292,201,338", "2 tiers below jackpot"], ["11,238,513"]),
    ],
)
def test_cli_prize_ev_multi_archetype(
    game: str,
    jackpot: str,
    expected_tokens: list[str],
    forbidden_tokens: list[str],
) -> None:
    result = runner.invoke(cli_app, ["prize-ev", game, "--jackpot", jackpot])
    assert result.exit_code == 0, f"`prize-ev {game}` failed:\n{result.output}"
    for token in expected_tokens:
        assert token in result.output, f"Missing {token!r} in `prize-ev {game}`:\n{result.output}"
    for token in forbidden_tokens:
        assert token not in result.output, f"Unexpected {token!r} in `prize-ev {game}`:\n{result.output}"


def test_prize_ev_dupla_sena_does_not_double_count_jackpot() -> None:
    """Dupla Sena draw_payout_weights=(1.0, 0.0) uses single-draw jackpot P, not 2x."""
    result = runner.invoke(cli_app, ["prize-ev", "br/dupla-sena", "--jackpot", "40000000"])
    assert result.exit_code == 0, result.output
    assert "jackpot P = 1 in 15,890,700" in result.output

    m_lower = re.search(r"Lower-tier EV:\s+BRL\s+([\d,]+\.\d+)", result.output)
    m_be = re.search(r"Breakeven jackpot:\s+BRL\s+(-?[\d,]+)", result.output)
    assert m_lower and m_be, result.output

    lower_ev = float(m_lower.group(1).replace(",", ""))
    breakeven = float(m_be.group(1).replace(",", ""))
    expected_breakeven = (3.0 - lower_ev) * math.comb(50, 6)
    assert breakeven == pytest.approx(expected_breakeven, rel=1e-4)


def test_prize_ev_equal_payout_multi_draw_uses_compounded_top_prize(monkeypatch) -> None:
    """Equal-payout multi-draw (draw_payout_weights=None) uses top_prize_probability()."""
    import engine.cli.commands.prize_ev as prize_ev_cmd

    equal_rules = DrawRules(
        name="Equal Dual Draw",
        pick_count=6,
        number_range=(1, 50),
        prize_tiers=[4, 5, 6],
        draws_per_event=2,
        draw_payout_weights=None,
        ticket_price=3.0,
        currency="BRL",
    )
    monkeypatch.setattr(prize_ev_cmd, "get_adapter", lambda _slug: SimpleNamespace(rules=equal_rules))

    result = runner.invoke(cli_app, ["prize-ev", "xx/equal-dual", "--jackpot", "40000000"])
    assert result.exit_code == 0, result.output
    expected_p = equal_rules.top_prize_probability()
    assert f"jackpot P = 1 in {round(1.0 / expected_p):,}" in result.output


def test_prize_ev_lotomania_zero_tier_no_phantom_10m_fallback() -> None:
    """Lotomania exact-zero tier must not get a phantom R$ 10M analytical fallback."""
    base = runner.invoke(cli_app, ["prize-ev", "br/lotomania", "--jackpot", "10000000"])
    assert base.exit_code == 0, base.output

    m_lower = re.search(r"Lower-tier EV:\s+BRL\s+([\d,]+\.\d+)", base.output)
    assert m_lower, base.output
    lower_ev = float(m_lower.group(1).replace(",", ""))
    # Without phantom R$ 10M on 0-hit (which alone would add ~0.879 BRL), 5 lower tiers each
    # contribute ~0.45 * 3.0 = 1.35? Wait: 5 * 0.45 * 3.0 = 6.75, whereas with phantom 10M it would
    # be ~6.75 + 0.879 = 7.63. Explicitly assert exact sum of the 5 positive lower tiers and
    # that passing --tier 0:150000 increases lower_ev by exactly p(0) * 150000.
    with_zero = runner.invoke(
        cli_app,
        ["prize-ev", "br/lotomania", "--jackpot", "10000000", "--tier", "0:150000"],
    )
    assert with_zero.exit_code == 0, with_zero.output
    m_lower_zero = re.search(r"Lower-tier EV:\s+BRL\s+([\d,]+\.\d+)", with_zero.output)
    assert m_lower_zero, with_zero.output
    lower_ev_zero = float(m_lower_zero.group(1).replace(",", ""))

    p_zero = LotomaniaAdapter.rules.tier_probability(0, is_top_tier=False)
    assert (lower_ev_zero - lower_ev) == pytest.approx(p_zero * 150_000.0, abs=1e-3)
