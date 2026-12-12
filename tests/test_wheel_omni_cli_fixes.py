"""
Multi-archetype regression tests for M2 CLI, Wheel, Omni & Auto-Hedge fixes
==========================================================================
Covers BUG-2 (wheel key/abbreviated/pool dedup), BUG-6 (omni --playwright
modalidade slug & filename sanitization), and BUG-7 (0-indexed auto_hedge).
Validated across archetypes:
  - Sparse single-pool: br/mega-sena (6/60)
  - High-density single-pool: br/lotofacil (15/25)
  - Zero-indexed pool: br/lotomania (50/100, 0..99)
  - Multi-pool bonus ball: us/powerball (5/69 + 1/26)
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

import pandas as pd
import pytest
from typer.testing import CliRunner

from engine.adapters import DrawRules
from engine.cli.main import app

runner = CliRunner()


# ---------------------------------------------------------------------------
# BUG-2: `wheel --mode key`, `eff_guarantee` scaling/clamping, pool dedup
# ---------------------------------------------------------------------------


def test_wheel_key_mode_mega_sena_fixes_swapped_args():
    """Repro: ./p4lottery wheel br/mega-sena -p '1..8' -m key -k '1,2' must emit C(6,4)=15 tickets."""
    res = runner.invoke(
        app,
        ["wheel", "br/mega-sena", "-p", "1,2,3,4,5,6,7,8", "-m", "key", "-k", "1,2"],
    )
    assert res.exit_code == 0, res.output
    assert "15" in res.output
    parsed_tickets = []
    for line in res.output.splitlines():
        m = re.match(r"^\s*(?:Ticket|Bilhete)\s+\d+:\s*\[([0-9,\s]+)\]", line)
        if m:
            parsed_tickets.append([int(x.strip()) for x in m.group(1).split(",")])
    assert len(parsed_tickets) == 15
    assert all(len(t) == 6 and 1 in t and 2 in t for t in parsed_tickets)


@pytest.mark.parametrize(
    "game,pool_str,keys_str,expected_count,pick",
    [
        ("br/lotofacil", ",".join(str(i) for i in range(1, 18)), "1,2,3", 91, 15),
        ("us/powerball", "1,2,3,4,5,6,7", "1", 15, 5),
    ],
)
def test_wheel_key_mode_multi_archetype(game, pool_str, keys_str, expected_count, pick):
    res = runner.invoke(app, ["wheel", game, "-p", pool_str, "-m", "key", "-k", keys_str])
    assert res.exit_code == 0, res.output
    assert str(expected_count) in res.output


def test_wheel_abbreviated_guarantee_scales_and_deduplicates_pool(monkeypatch):
    """Default guarantee scales with pick_count (not hardcoded 4) and clamps > pick_count."""
    captured = {}

    def fake_abbreviated(pool, pick, guarantee, max_tickets=500):
        captured["pool"] = pool
        captured["pick"] = pick
        captured["guarantee"] = guarantee
        return [pool[:pick]]

    monkeypatch.setattr("engine.wheels.generate_abbreviated_wheel", fake_abbreviated)

    # 1. Pick-3 archetype: default guarantee must not exceed pick_count=3
    pick3_adapter = SimpleNamespace(
        rules=DrawRules(name="Pick-3", pick_count=3, number_range=(0, 9), ticket_price=1.0, currency="USD")
    )
    monkeypatch.setattr("engine.cli.commands.management.get_adapter", lambda _g: pick3_adapter)
    res = runner.invoke(app, ["wheel", "us/pick3", "-p", "0,1,2,3,3,4", "-m", "abbreviated"])
    assert res.exit_code == 0, res.output
    assert captured["pool"] == [0, 1, 2, 3, 4]
    assert captured["pick"] == 3
    assert captured["guarantee"] == 1  # min(3, max(1, 3 - 2))

    # 2. High-density Lotofácil (pick 15): default guarantee = 13, explicit >15 clamped to 15
    from engine.adapters.br.lotofacil import LotofacilAdapter

    monkeypatch.setattr("engine.cli.commands.management.get_adapter", lambda _g: LotofacilAdapter())
    res2 = runner.invoke(
        app,
        ["wheel", "br/lotofacil", "-p", ",".join(str(i) for i in range(1, 18)), "-m", "abbreviated"],
    )
    assert res2.exit_code == 0, res2.output
    assert captured["guarantee"] == 13

    res3 = runner.invoke(
        app,
        ["wheel", "br/lotofacil", "-p", ",".join(str(i) for i in range(1, 18)), "-m", "abbreviated", "-g", "99"],
    )
    assert res3.exit_code == 0, res3.output
    assert captured["guarantee"] == 15


# ---------------------------------------------------------------------------
# BUG-6: `omni --playwright` resolves Caixa slug & sanitizes tmp_json path
# ---------------------------------------------------------------------------


def _synthetic_df(rules: DrawRules, n_draws: int = 12) -> pd.DataFrame:
    lo, hi = rules.number_range
    draw_k = rules.draw_count or rules.pick_count
    rows = []
    pool = list(range(lo, hi + 1))
    for i in range(1, n_draws + 1):
        shifted = pool[i % len(pool):] + pool[:i % len(pool)]
        nums = sorted(shifted[:draw_k])
        rows.append({"draw_id": i, "date": f"2026-01-{i:02d}", "numbers": nums, "bonus": []})
    return pd.DataFrame(rows)


@pytest.mark.parametrize(
    "lottery,community_slug,rules,expected_modalidade,expected_file_slug",
    [
        (
            "br/quina",
            "quina",
            DrawRules(name="Quina", pick_count=5, number_range=(1, 80), ticket_price=3.0, currency="BRL"),
            "quina",
            "quina",
        ),
        (
            "br/diadesorte",
            "dia-de-sorte",
            DrawRules(
                name="Dia de Sorte",
                pick_count=7,
                number_range=(1, 31),
                bonus_count=1,
                bonus_range=(1, 12),
                bonus_required_for_jackpot=False,
                ticket_price=2.5,
                currency="BRL",
            ),
            "dia-de-sorte",
            "dia-de-sorte",
        ),
        (
            "br/dupla-sena",
            "dupla-sena",
            DrawRules(name="Dupla Sena", pick_count=6, number_range=(1, 50), draws_per_event=2, ticket_price=3.0, currency="BRL"),
            "dupla-sena",
            "dupla-sena",
        ),
        (
            "br/mais-milionaria",
            None,  # exercise registry lookup + unsafe rules.name ('+Milionária') sanitization
            DrawRules(
                name="+Milionária",
                pick_count=6,
                number_range=(1, 50),
                bonus_count=2,
                bonus_range=(1, 6),
                ticket_price=6.0,
                currency="BRL",
            ),
            "mais-milionaria",
            "mais-milionaria",
        ),
        (
            "br/lotomania",
            "lotomania",
            DrawRules(
                name="Lotomania",
                pick_count=50,
                draw_count=20,
                number_range=(0, 99),
                ticket_price=3.0,
                currency="BRL",
            ),
            "lotomania",
            "lotomania",
        ),
    ],
)
def test_omni_playwright_resolves_modalidade_and_safe_filename(
    monkeypatch, tmp_path, lottery, community_slug, rules, expected_modalidade, expected_file_slug
):
    monkeypatch.chdir(tmp_path)
    df = _synthetic_df(rules)
    fake_adapter = SimpleNamespace(rules=rules, fetch=lambda limit=None: df)
    if community_slug is not None:
        fake_adapter.community_slug = community_slug

    monkeypatch.setattr("engine.cli.commands.omni.get_adapter", lambda _g: fake_adapter)

    # Stub WheelEngine so high-pick Lotomania (50/100) runs instantaneously while exercising omni's full dispatch prep
    from engine.wheels.budget_wheel import CoverageAudit, WheelResult, WheelTicket

    lo, hi = rules.number_range
    sample_nums = list(range(lo, lo + rules.pick_count))
    stub_tkt = WheelTicket(
        ticket_id=1,
        numbers=sample_nums,
        even_count=sum(1 for n in sample_nums if n % 2 == 0),
        odd_count=sum(1 for n in sample_nums if n % 2 == 1),
        total_sum=sum(sample_nums),
        mean_score=0.5,
    )
    stub_audit = CoverageAudit(
        game=rules.name,
        reduction_strategy_used="reduce-coverage",
        total_pool_v=rules.pick_count + 2,
        ticket_size_k=rules.pick_count,
        guarantee_t=min(rules.pick_count, 4),
        drawn_m=rules.draw_count or rules.pick_count,
        total_subsets_to_cover=10,
        subsets_covered=5,
        coverage_percentage=50.0,
        theoretical_tickets_needed=10,
        is_100_percent_guarantee=False,
        tickets_generated=1,
        ticket_cost=rules.ticket_price,
        total_cost=rules.ticket_price,
        total_budget=50.0,
        currency=rules.currency,
        pool_numbers=sample_nums,
    )
    monkeypatch.setattr(
        "engine.cli.commands.omni.WheelEngine.generate_wheel",
        lambda self, **kwargs: WheelResult(game=rules.name, tickets=[stub_tkt], audit=stub_audit, candidate_scores={}),
    )

    dispatched = []

    def fake_dispatch(req, list_only=False):
        dispatched.append(req)

    monkeypatch.setattr("engine.cli.commands.dispatch.dispatch", fake_dispatch)

    res = runner.invoke(
        app,
        ["omni", lottery, "--budget", "50", "--target-date", "2026-10-29", "--playwright"],
    )
    assert res.exit_code == 0, res.output
    assert len(dispatched) == 1
    req = dispatched[0]
    expected_path = Path(".scratch") / f"omni_{expected_file_slug}_2026-10-29.json"
    assert Path(req.file) == expected_path
    assert expected_path.exists()

    payload = json.loads(expected_path.read_text(encoding="utf-8"))
    assert payload[0]["modalidade"] == expected_modalidade
    assert payload[0]["jogos"] == [sample_nums]


# ---------------------------------------------------------------------------
# BUG-7: `auto_hedge` 0-indexed pool mapping across archetypes
# ---------------------------------------------------------------------------


def test_auto_hedge_zero_indexed_pool_no_negative_rows(monkeypatch):
    """On 0-indexed Lotomania (0..99, 10x10 board), n=0 must hit row 0 col 0, never negative rows."""
    rules = DrawRules(
        name="Lotomania",
        pick_count=50,
        draw_count=20,
        number_range=(0, 99),
        board_cols=10,
        ticket_price=3.0,
        currency="BRL",
    )
    # Build synthetic history where numbers 0..19 appear cleanly
    rows = [
        {"draw_id": i, "date": f"2026-01-{i:02d}", "numbers": list(range(0, 20)), "bonus": []}
        for i in range(1, 11)
    ]
    df = pd.DataFrame(rows)
    monkeypatch.setattr("engine.cli.commands.auto_hedge.get_adapter", lambda _g: SimpleNamespace(rules=rules, fetch=lambda: df))

    # Capture sector_counts matrix passed to np.zeros by spying on numpy.zeros
    captured_matrices = []
    import numpy as np
    orig_zeros = np.zeros

    def spy_zeros(shape, *args, **kwargs):
        arr = orig_zeros(shape, *args, **kwargs)
        if shape == (10, 10):
            captured_matrices.append(arr)
        return arr

    monkeypatch.setattr("engine.cli.commands.auto_hedge.np.zeros", spy_zeros)

    res = runner.invoke(app, ["auto-hedge", "br/lotomania", "--budget", "6.0", "--zx", "10", "--zy", "10"])
    assert res.exit_code == 0, res.output
    assert len(captured_matrices) == 1
    mat = captured_matrices[0]
    # Numbers 0..19 are strictly rows 0 and 1; row 9 (last row) must have 0 hits!
    assert mat[0, 0] == 10.0  # number 0 mapped to (row=0, col=0)
    assert mat[1, 9] == 10.0  # number 19 mapped to (row=1, col=9)
    assert mat[9, :].sum() == 0.0  # negative index (0-1)//10 = -1 would have polluted mat[9, 9]


@pytest.mark.parametrize(
    "game,rules",
    [
        ("br/mega-sena", DrawRules(name="Mega-Sena", pick_count=6, number_range=(1, 60), board_cols=10, ticket_price=6.0, currency="BRL")),
        ("br/lotofacil", DrawRules(name="Lotofácil", pick_count=15, number_range=(1, 25), board_cols=5, ticket_price=3.5, currency="BRL")),
        ("us/powerball", DrawRules(name="Powerball", pick_count=5, number_range=(1, 69), bonus_count=1, bonus_range=(1, 26), board_cols=10, ticket_price=2.0, currency="USD")),
    ],
)
def test_auto_hedge_multi_archetype(monkeypatch, game, rules):
    df = _synthetic_df(rules, n_draws=20)
    monkeypatch.setattr("engine.cli.commands.auto_hedge.get_adapter", lambda _g: SimpleNamespace(rules=rules, fetch=lambda: df))
    res = runner.invoke(app, ["auto-hedge", game, "--budget", str(rules.ticket_price * 2), "--zx", "3", "--zy", "3"])
    assert res.exit_code == 0, res.output
    assert "Hedge Summary" in res.output
