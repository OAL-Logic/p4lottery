"""Comprehensive unit tests for engine.modules.bolao (Universal Bolão Opportunity Engine)."""

from __future__ import annotations

import json
from math import comb
from pathlib import Path

import duckdb
import pytest

from engine._paths import get_data_dir
from engine.adapters.br.lotofacil import LotofacilAdapter
from engine.adapters.br.mega_sena import MegaSenaAdapter
from engine.modules import bolao
from engine.modules import unfolded_bets as ub
from engine.services.games import UnknownGameError


# ---------------------------------------------------------------------------
# Fixtures & Helpers
# ---------------------------------------------------------------------------


MEGA_PROFILE_NO_DILUTION = bolao.DrawPrizeProfile(
    game_id="br/mega-sena",
    label="Mega-Sena (synthetic fixed-pool test)",
    sample_size=10,
    is_special=False,
    tier_prizes={6: 50_000_000.0, 5: 50_000.0, 4: 1_000.0},
    jackpot_pool_estimate=50_000_000.0,
    estimated_total_bets=0.0,
)

VIRADA_PROFILE = bolao.DrawPrizeProfile(
    game_id="br/mega-sena",
    label="Mega da Virada (synthetic special test)",
    sample_size=5,
    is_special=True,
    tier_prizes={6: 600_000_000.0, 5: 55_000.0, 4: 1_000.0},
    jackpot_pool_estimate=600_000_000.0,
    estimated_total_bets=400_000_000.0,
)

LOTOFACIL_PROFILE_NO_DILUTION = bolao.DrawPrizeProfile(
    game_id="br/lotofacil",
    label="Lotofácil (synthetic fixed-pool test)",
    sample_size=10,
    is_special=False,
    tier_prizes={15: 2_000_000.0, 14: 1_800.0, 13: 30.0, 12: 12.0, 11: 6.0},
    jackpot_pool_estimate=2_000_000.0,
    estimated_total_bets=0.0,
)


def _make_quota(
    game_id: str,
    n_bets: int = 1,
    n_numbers: int = 0,
    n_bonus: int = 0,
    total_quotas: int = 10,
    available_quotas: int = 5,
    fee_rate: float = 0.20,
    consecutive_draws: int = 1,
    loteca_doubles: int = 0,
    loteca_triples: int = 0,
    bolao_id: str = "B-001",
    **extra,
) -> bolao.BolaoQuota:
    spec = bolao.resolve_game_spec(game_id)
    if spec["is_categorical"]:
        combos = (2**loteca_doubles) * (3**loteca_triples)
        n_eff = spec["pick_count"]
    else:
        n_eff = n_numbers or spec["pick_count"]
        combos = comb(n_eff, spec["pick_count"])
        if spec["bonus_pool"] > 0 and spec["bonus_required_for_jackpot"]:
            b_eff = n_bonus or spec["bonus_pick"]
            combos *= comb(b_eff, spec["bonus_pick"])
    face_total = combos * n_bets * spec["ticket_price"] * consecutive_draws
    face_q = face_total / total_quotas
    fee_q = face_q * fee_rate
    return bolao.BolaoQuota(
        bolao_id=bolao_id,
        game_id=game_id,
        n_bets=n_bets,
        n_numbers=n_eff,
        n_bonus=n_bonus or spec["bonus_pick"],
        loteca_doubles=loteca_doubles,
        loteca_triples=loteca_triples,
        consecutive_draws=consecutive_draws,
        total_quotas=total_quotas,
        available_quotas=available_quotas,
        quota_face_price=face_q,
        quota_service_fee=fee_q,
        quota_total_price=face_q + fee_q,
        retailer_name="LOTERICA EXEMPLO A",
        retailer_code="0001",
        city="SAO PAULO",
        state="SP",
        **extra,
    )


# ---------------------------------------------------------------------------
# 1. Multi-Archetype Resolution & Combinatorics
# ---------------------------------------------------------------------------


def test_resolve_game_spec_global_archetypes():
    mega = bolao.resolve_game_spec("br/mega-sena")
    assert (mega["pool"], mega["pick_count"], mega["drawn_count"]) == (60, 6, 6)
    assert mega["ticket_price"] == pytest.approx(6.0)
    assert mega["prize_tiers"] == [4, 5, 6]

    lf = bolao.resolve_game_spec("LOTOFACIL")
    assert lf["game_id"] == "br/lotofacil"
    assert (lf["pool"], lf["pick_count"], lf["drawn_count"]) == (25, 15, 15)
    assert lf["ticket_price"] == pytest.approx(3.5)

    mm = bolao.resolve_game_spec("MAIS_MILIONARIA")
    assert mm["game_id"] == "br/mais-milionaria"
    assert (mm["pool"], mm["pick_count"], mm["bonus_pool"], mm["bonus_pick"]) == (50, 6, 6, 2)
    assert mm["bonus_required_for_jackpot"] is True

    pb = bolao.resolve_game_spec("us/powerball")
    assert (pb["pool"], pb["pick_count"], pb["bonus_pool"], pb["bonus_pick"]) == (69, 5, 26, 1)
    assert pb["currency"] == "USD"
    assert pb["ticket_price"] == pytest.approx(2.0)

    ds = bolao.resolve_game_spec("br/dupla-sena")
    assert ds["draws_per_event"] == 2
    assert (ds["pool"], ds["pick_count"]) == (50, 6)

    lm = bolao.resolve_game_spec("br/lotomania")
    assert lm["number_range"] == (0, 99)
    assert (lm["pool"], lm["pick_count"], lm["drawn_count"]) == (100, 50, 20)

    tm = bolao.resolve_game_spec("br/timemania")
    assert (tm["pool"], tm["pick_count"], tm["drawn_count"]) == (80, 10, 7)

    lc = bolao.resolve_game_spec("br/loteca")
    assert lc["is_categorical"] is True
    assert (lc["pool"], lc["pick_count"]) == (3, 14)

    with pytest.raises(UnknownGameError):
        bolao.resolve_game_spec("xx/nonexistent-lottery")


def test_archetypes_exact_probabilities_and_combos():
    # 1. Sparse single-pool: Mega-Sena 10 numbers, 2 bets
    ev_mega = bolao.evaluate_bolao(_make_quota("br/mega-sena", n_bets=2, n_numbers=10, total_quotas=20, fee_rate=0.25))
    assert ev_mega.combos_per_bet == comb(10, 6) == 210
    assert ev_mega.total_combos == 420
    assert ev_mega.p_jackpot_bolao == pytest.approx(420 / comb(60, 6))
    assert ev_mega.p_jackpot_quota == pytest.approx(ev_mega.p_jackpot_bolao / 20)
    assert ev_mega.efficiency == pytest.approx(1.0 / 1.25)

    # 2. High-density single-pool: Lotofácil 18 numbers
    ev_lf = bolao.evaluate_bolao(_make_quota("br/lotofacil", n_bets=1, n_numbers=18, total_quotas=12, fee_rate=0.15))
    assert ev_lf.combos_per_bet == comb(18, 15) == 816
    assert ev_lf.p_jackpot_bolao == pytest.approx(816 / comb(25, 15))
    assert ev_lf.p_any_prize_bolao == pytest.approx(0.6014, abs=1e-3)
    assert ev_lf.efficiency == pytest.approx(1.0 / 1.15)

    # 3. Bonus-pool BR: +Milionária 7 numbers + 3 trevos
    ev_mm = bolao.evaluate_bolao(_make_quota("br/mais-milionaria", n_bets=1, n_numbers=7, n_bonus=3, total_quotas=10, fee_rate=0.0))
    assert ev_mm.combos_per_bet == comb(7, 6) * comb(3, 2) == 21
    assert ev_mm.p_jackpot_bolao == pytest.approx(21 / (comb(50, 6) * comb(6, 2)))
    assert ev_mm.efficiency == pytest.approx(1.0)
    assert ev_mm.p_any_prize_bolao is not None and 0.0 < ev_mm.p_any_prize_bolao < 1.0

    # 4. Bonus-pool US: Powerball 6 white balls + 2 Powerballs
    ev_pb = bolao.evaluate_bolao(_make_quota("us/powerball", n_bets=1, n_numbers=6, n_bonus=2, total_quotas=5, fee_rate=0.10))
    assert ev_pb.combos_per_bet == comb(6, 5) * comb(2, 1) == 12
    assert ev_pb.p_jackpot_bolao == pytest.approx(12 / (comb(69, 5) * 26))
    assert ev_pb.efficiency == pytest.approx(1.0 / 1.10)

    # 5. Multi-draw: Dupla Sena (2 independent draws per event)
    ev_ds = bolao.evaluate_bolao(_make_quota("br/dupla-sena", n_bets=1, n_numbers=6, total_quotas=2, fee_rate=0.0))
    p_single = 1.0 / comb(50, 6)
    expected_2draws = 1.0 - (1.0 - p_single) ** 2
    assert ev_ds.p_jackpot_bolao == pytest.approx(expected_2draws, rel=1e-9)

    # 6. Zero-indexed asymmetric pool: Lotomania 50/100 draw 20
    ev_lm = bolao.evaluate_bolao(_make_quota("br/lotomania", n_bets=1, n_numbers=50, total_quotas=5, fee_rate=0.20))
    assert ev_lm.combos_per_bet == 1
    assert ev_lm.p_jackpot_bolao == pytest.approx(comb(50, 20) / comb(100, 20), rel=1e-9)
    assert ev_lm.p_any_prize_bolao is not None and ev_lm.p_any_prize_bolao > 0.0

    # 7. Categorical: Loteca 3 doubles + 2 triples -> 2^3 * 3^2 = 72 combos
    ev_lc = bolao.evaluate_bolao(
        _make_quota("br/loteca", n_bets=1, loteca_doubles=3, loteca_triples=2, total_quotas=6, fee_rate=0.25)
    )
    assert ev_lc.combos_per_bet == 72
    assert ev_lc.face_value == pytest.approx(144.0)
    assert ev_lc.p_jackpot_bolao == pytest.approx(72 / (3**14), rel=1e-9)
    assert ev_lc.p_any_prize_bolao is not None and ev_lc.p_any_prize_bolao > ev_lc.p_jackpot_bolao


# ---------------------------------------------------------------------------
# 2. Efficiency, Fees, Residue Last Quota & Duplicate Waste
# ---------------------------------------------------------------------------


def test_efficiency_never_exceeds_one_when_face_matches():
    for fee in (0.0, 0.05, 0.15, 0.25, 0.35):
        ev = bolao.evaluate_bolao(_make_quota("br/mega-sena", n_numbers=8, total_quotas=10, fee_rate=fee))
        assert ev.face_matches is True
        assert ev.efficiency is not None
        assert ev.efficiency <= 1.0 + 1e-12
        assert ev.efficiency == pytest.approx(1.0 / (1.0 + fee), rel=1e-6)


def test_residue_last_quota_exact_accounting():
    # 10 bets x 6 numbers Mega-Sena = R$ 60.00 face, split across 7 quotas:
    # 6 quotas of R$ 8.57 face + 1 last quota of R$ 8.58 face = R$ 60.00 exact.
    # Fee 20%: 6 quotas of R$ 10.28 + 1 last quota of R$ 10.32 = R$ 72.00 total.
    q = bolao.BolaoQuota(
        bolao_id="RESIDUE-1",
        game_id="br/mega-sena",
        n_bets=10,
        n_numbers=6,
        total_quotas=7,
        available_quotas=4,
        quota_face_price=8.57,
        quota_service_fee=1.71,
        quota_total_price=10.28,
        last_quota_face_price=8.58,
        last_quota_total_price=10.32,
        retailer_name="TEST SHOP",
    )
    ev = bolao.evaluate_bolao(q)
    assert ev.face_value == pytest.approx(60.00)
    assert ev.total_paid_all_quotas == pytest.approx(72.00)
    assert ev.face_matches is True
    assert ev.efficiency == pytest.approx(60.00 / 72.00, rel=1e-6)


def test_face_mismatch_and_sold_out_verdicts():
    bad_face = bolao.BolaoQuota(
        bolao_id="BAD-FACE",
        game_id="br/mega-sena",
        n_bets=1,
        n_numbers=7,  # 7 combos * R$6 = R$42 face
        total_quotas=7,
        available_quotas=3,
        quota_face_price=10.00,  # implies R$70 face != R$42
        quota_service_fee=2.00,
        quota_total_price=12.00,
        retailer_name="TEST SHOP",
    )
    ev_bad = bolao.evaluate_bolao(bad_face)
    assert ev_bad.face_matches is False
    assert ev_bad.verdict == "FACE_MISMATCH"

    sold_out = _make_quota("br/mega-sena", n_numbers=7, total_quotas=7, available_quotas=0, fee_rate=0.0, bolao_id="SOLD-0")
    ev_sold = bolao.evaluate_bolao(sold_out)
    assert ev_sold.verdict == "SOLD_OUT"


def test_duplicate_combination_detection_and_penalty():
    # Two identical 6-number Mega-Sena bets -> 2 total combos, only 1 unique combo (50% waste).
    dup_q = _make_quota(
        "br/mega-sena",
        n_bets=2,
        n_numbers=6,
        total_quotas=2,
        fee_rate=0.0,
        bolao_id="DUP-1",
        bets=[[5, 12, 23, 34, 45, 56], [5, 12, 23, 34, 45, 56]],
    )
    clean_q = _make_quota(
        "br/mega-sena",
        n_bets=2,
        n_numbers=6,
        total_quotas=2,
        fee_rate=0.0,
        bolao_id="CLEAN-1",
        bets=[[5, 12, 23, 34, 45, 56], [3, 17, 29, 38, 49, 60]],
    )
    ev_dup = bolao.evaluate_bolao(dup_q, prize_profile=MEGA_PROFILE_NO_DILUTION)
    ev_clean = bolao.evaluate_bolao(clean_q, prize_profile=MEGA_PROFILE_NO_DILUTION)

    assert ev_dup.unique_combos == 1
    assert ev_dup.duplicate_combos == 1
    assert ev_dup.efficiency == pytest.approx(0.5)
    assert ev_dup.fee_drag_brl == pytest.approx(3.0)  # 1 wasted R$6 bet / 2 quotas
    assert ev_dup.verdict == "DUPLICATE_WASTE"
    assert ev_dup.p_jackpot_bolao == pytest.approx(1.0 / comb(60, 6))

    assert ev_clean.unique_combos == 2
    assert ev_clean.duplicate_combos == 0
    assert ev_clean.efficiency == pytest.approx(1.0)
    assert ev_clean.verdict == "LOW_FEE_ELITE"
    assert ev_clean.opportunity_score > ev_dup.opportunity_score

    # Overlapping 7-number bets sharing 6 numbers -> 14 total combos, 13 unique (1 overlap).
    overlap_q = _make_quota(
        "br/mega-sena",
        n_bets=2,
        n_numbers=7,
        total_quotas=7,
        fee_rate=0.10,
        bolao_id="OVERLAP-1",
        bets=[
            [1, 2, 3, 4, 5, 6, 7],
            [1, 2, 3, 4, 5, 6, 8],
        ],
    )
    ev_ov = bolao.evaluate_bolao(overlap_q)
    assert ev_ov.total_combos == 14
    assert ev_ov.unique_combos == 13
    assert ev_ov.duplicate_combos == 1
    assert ev_ov.verdict == "DUPLICATE_WASTE"

    # Bonus-pool duplicate detection (+Milionária)
    mm_dup = _make_quota(
        "br/mais-milionaria",
        n_bets=2,
        n_numbers=6,
        n_bonus=2,
        total_quotas=2,
        fee_rate=0.0,
        bolao_id="MM-DUP",
        bets=[[1, 10, 20, 30, 40, 50], [1, 10, 20, 30, 40, 50]],
        bonus_bets=[[1, 2], [1, 2]],
    )
    ev_mm_dup = bolao.evaluate_bolao(mm_dup)
    assert ev_mm_dup.unique_combos == 1
    assert ev_mm_dup.duplicate_combos == 1


# ---------------------------------------------------------------------------
# 3. Cascade Multiplier Matrix Accuracy
# ---------------------------------------------------------------------------


def test_cascade_multiplier_matrix_mega_sena_and_lotofacil():
    # Mega-Sena 15 numbers:
    #   4 hits -> 55 Quadras
    #   5 hits -> 10 Quinas + 225 Quadras
    #   6 hits -> 1 Sena + 54 Quinas + 540 Quadras
    ev_ms15 = bolao.evaluate_bolao(_make_quota("br/mega-sena", n_numbers=15, total_quotas=50, fee_rate=0.25))
    cm = ev_ms15.cascade_multipliers
    assert cm[4] == {4: 55, 5: 0, 6: 0}
    assert cm[5] == {4: 225, 5: 10, 6: 0}
    assert cm[6] == {4: 540, 5: 54, 6: 1}
    assert cm == ub.multiplier_matrix(MegaSenaAdapter.rules, 15)

    # Lotofácil 18 numbers
    ev_lf18 = bolao.evaluate_bolao(_make_quota("br/lotofacil", n_numbers=18, total_quotas=20, fee_rate=0.20))
    assert ev_lf18.cascade_multipliers[11] == {11: 35, 12: 0, 13: 0, 14: 0, 15: 0}
    assert ev_lf18.cascade_multipliers[15] == {11: 0, 12: 455, 13: 315, 14: 45, 15: 1}
    assert ev_lf18.cascade_multipliers == ub.multiplier_matrix(LotofacilAdapter.rules, 18)


# ---------------------------------------------------------------------------
# 4. EV Invariance at 0% Fee & Fee Drag Monotonicity
# ---------------------------------------------------------------------------


def test_ev_roi_invariance_at_zero_fee_matches_unfolded_bets():
    # Mega-Sena across n_numbers = 6..15 at 0% fee
    ref_ub = ub.evaluate(MegaSenaAdapter.rules, 6, MEGA_PROFILE_NO_DILUTION.tier_prizes, ticket_price=6.0)
    rois_ms = []
    for n in (6, 7, 8, 10, 15):
        ev = bolao.evaluate_bolao(
            _make_quota("br/mega-sena", n_bets=2, n_numbers=n, total_quotas=10, fee_rate=0.0, consecutive_draws=3),
            prize_profile=MEGA_PROFILE_NO_DILUTION,
        )
        assert ev.ev_roi_pct == pytest.approx(ref_ub.roi_pct, abs=1e-6)
        assert ev.direct_bet_roi_pct == pytest.approx(ref_ub.roi_pct, abs=1e-6)
        rois_ms.append(ev.ev_roi_pct)
    for r in rois_ms[1:]:
        assert r == pytest.approx(rois_ms[0], abs=1e-6)

    # Lotofácil across n_numbers = 15..19 at 0% fee
    ref_lf = ub.evaluate(LotofacilAdapter.rules, 15, LOTOFACIL_PROFILE_NO_DILUTION.tier_prizes, ticket_price=3.5)
    for n in (15, 16, 17, 18, 19):
        ev = bolao.evaluate_bolao(
            _make_quota("br/lotofacil", n_bets=1, n_numbers=n, total_quotas=8, fee_rate=0.0),
            prize_profile=LOTOFACIL_PROFILE_NO_DILUTION,
        )
        assert ev.ev_roi_pct == pytest.approx(ref_lf.roi_pct, abs=1e-6)


def test_fee_drag_strict_monotonicity():
    fees = (0.0, 0.10, 0.20, 0.30, 0.35)
    evals = [
        bolao.evaluate_bolao(
            _make_quota("br/mega-sena", n_numbers=10, total_quotas=20, fee_rate=f, is_special_draw=True),
            prize_profile=VIRADA_PROFILE,
        )
        for f in fees
    ]

    for a, b in zip(evals, evals[1:]):
        assert a.efficiency > b.efficiency
        assert a.ev_roi_pct > b.ev_roi_pct
        assert a.fee_drag_brl < b.fee_drag_brl
        assert a.breakeven_jackpot < b.breakeven_jackpot
        assert a.cost_per_millionth_jackpot < b.cost_per_millionth_jackpot
        assert a.opportunity_score > b.opportunity_score

    # Direct bet baseline ROI must remain identical across all fee levels.
    for ev in evals[1:]:
        assert ev.direct_bet_roi_pct == pytest.approx(evals[0].direct_bet_roi_pct, abs=1e-9)


# ---------------------------------------------------------------------------
# 5. Anti-Crowding Subspace & Expected Prize Share
# ---------------------------------------------------------------------------


def test_anti_crowding_subspace_and_expected_prize_share():
    popular_q = _make_quota(
        "br/mega-sena",
        n_numbers=6,
        total_quotas=2,
        fee_rate=0.10,
        bolao_id="POP",
        bets=[[1, 2, 3, 4, 5, 6]],  # consecutive & all <= 31
    )
    uniform_q = _make_quota(
        "br/mega-sena",
        n_numbers=6,
        total_quotas=2,
        fee_rate=0.10,
        bolao_id="UNI",
        bets=[[7, 15, 24, 35, 44, 53]],
    )
    anti_q = _make_quota(
        "br/mega-sena",
        n_numbers=6,
        total_quotas=2,
        fee_rate=0.10,
        bolao_id="ANTI",
        bets=[[33, 38, 43, 49, 54, 59]],  # all > 31, non-consecutive
    )

    ev_pop = bolao.evaluate_bolao(popular_q, prize_profile=VIRADA_PROFILE, target_numbers=[33, 49, 59])
    ev_uni = bolao.evaluate_bolao(uniform_q, prize_profile=VIRADA_PROFILE, target_numbers=[33, 49, 59])
    ev_anti = bolao.evaluate_bolao(anti_q, prize_profile=VIRADA_PROFILE, target_numbers=[33, 49, 59])

    assert ev_pop.anti_crowding_subspace == "popular"
    assert ev_pop.frac_above_31 == pytest.approx(0.0)
    assert ev_pop.max_consecutive_run == 6
    assert ev_pop.target_number_matches == 0

    assert ev_uni.anti_crowding_subspace == "uniform"
    assert ev_uni.frac_above_31 == pytest.approx(0.5)

    assert ev_anti.anti_crowding_subspace == "anti-popular"
    assert ev_anti.frac_above_31 == pytest.approx(1.0)
    assert ev_anti.max_consecutive_run == 1
    assert ev_anti.target_number_matches == 3

    # Draw probability is strictly identical across subspaces!
    assert ev_pop.p_jackpot_bolao == pytest.approx(ev_uni.p_jackpot_bolao)
    assert ev_uni.p_jackpot_bolao == pytest.approx(ev_anti.p_jackpot_bolao)

    # Expected jackpot share improves strictly: anti-popular > uniform > popular.
    assert ev_anti.expected_prize_share > ev_uni.expected_prize_share > ev_pop.expected_prize_share
    assert ev_anti.opportunity_score > ev_uni.opportunity_score > ev_pop.opportunity_score


# ---------------------------------------------------------------------------
# 6. Ranking, Deduplication & Filtering
# ---------------------------------------------------------------------------


def test_rank_boloes_dedup_filters_and_sort_keys():
    q1_old = _make_quota("br/mega-sena", n_numbers=8, total_quotas=10, available_quotas=5, fee_rate=0.35, bolao_id="B-1")
    q1_new = _make_quota("br/mega-sena", n_numbers=8, total_quotas=10, available_quotas=3, fee_rate=0.05, bolao_id="B-1")
    q2 = _make_quota("br/mega-sena", n_numbers=10, total_quotas=25, available_quotas=10, fee_rate=0.25, bolao_id="B-2")
    q3_sold = _make_quota("br/mega-sena", n_numbers=12, total_quotas=50, available_quotas=0, fee_rate=0.0, bolao_id="B-3")
    q4_cheap = _make_quota("br/mega-sena", n_numbers=6, total_quotas=2, available_quotas=2, fee_rate=0.20, bolao_id="B-4")

    profiles = {"br/mega-sena": MEGA_PROFILE_NO_DILUTION}

    # Dedup keeps q1_new (5% fee, 3 available) and excludes q3_sold by default.
    ranked = bolao.rank_boloes([q1_old, q2, q3_sold, q4_cheap, q1_new], prize_profiles=profiles, sort_by="opportunity")
    ids = [r.bolao_id for r in ranked]
    assert ids == ["B-1", "B-4", "B-2"]
    assert ranked[0].available_quotas == 3
    assert ranked[0].fee_pct == pytest.approx(0.05)

    # include_sold_out=True restores B-3
    with_sold = bolao.rank_boloes([q1_new, q2, q3_sold], prize_profiles=profiles, include_sold_out=True)
    assert "B-3" in {r.bolao_id for r in with_sold}

    # Filters: min_numbers, max_fee_pct, max_price
    filtered_n = bolao.rank_boloes([q1_new, q2, q4_cheap], min_numbers=9)
    assert [r.bolao_id for r in filtered_n] == ["B-2"]

    filtered_fee = bolao.rank_boloes([q1_new, q2, q4_cheap], max_fee_pct=0.20)
    assert set(r.bolao_id for r in filtered_fee) == {"B-1", "B-4"}

    filtered_price = bolao.rank_boloes([q1_new, q2, q4_cheap], max_price=10.0)
    assert [r.bolao_id for r in filtered_price] == ["B-4"]

    # All sort keys work cleanly
    for key in ("opportunity", "efficiency", "fee", "ev", "chance", "price"):
        res = bolao.rank_boloes([q1_new, q2, q4_cheap], prize_profiles=profiles, sort_by=key)
        assert len(res) == 3

    by_price = bolao.rank_boloes([q1_new, q2, q4_cheap], sort_by="price")
    assert by_price[0].quota_total_price <= by_price[1].quota_total_price <= by_price[2].quota_total_price

    by_chance = bolao.rank_boloes([q1_new, q2, q4_cheap], sort_by="chance")
    assert by_chance[0].p_jackpot_quota >= by_chance[1].p_jackpot_quota >= by_chance[2].p_jackpot_quota

    with pytest.raises(ValueError):
        bolao.rank_boloes([q1_new], sort_by="invalid_key")


# ---------------------------------------------------------------------------
# 7. Historical DuckDB Prize Profile Loader
# ---------------------------------------------------------------------------


def _build_synthetic_db(db_path: Path) -> None:
    con = duckdb.connect(str(db_path))
    con.execute(
        """
        CREATE TABLE draws (
            lottery_id TEXT,
            draw_id INTEGER,
            draw_date DATE,
            numbers INTEGER[],
            bonus INTEGER[],
            raw_json JSON
        )
        """
    )

    # Nested raw_json format (as stored by CaixaBaseAdapter) — Mega da Virada special draws
    virada_2024 = {
        "draw_id": 2810,
        "raw_json": {
            "concursoEspecial": True,
            "valorArrecadado": 2_400_000_000.0,
            "acumulou": False,
            "premiacoes": [
                {"descricao": "6 acertos", "faixa": 1, "ganhadores": 8, "valorPremio": 80_000_000.0},
                {"descricao": "5 acertos", "faixa": 2, "ganhadores": 2200, "valorPremio": 65_000.0},
                {"descricao": "4 acertos", "faixa": 3, "ganhadores": 190000, "valorPremio": 1_050.0},
            ],
        },
    }
    # Older Mega da Virada detected via Dec 31 date even when concursoEspecial=False
    virada_2015 = {
        "draw_id": 1775,
        "raw_json": {
            "concursoEspecial": False,
            "valorArrecadado": 600_000_000.0,
            "acumulou": False,
            "premiacoes": [
                {"descricao": "6 acertos", "faixa": 1, "ganhadores": 6, "valorPremio": 40_000_000.0},
                {"descricao": "5 acertos", "faixa": 2, "ganhadores": 800, "valorPremio": 45_000.0},
                {"descricao": "4 acertos", "faixa": 3, "ganhadores": 60000, "valorPremio": 850.0},
            ],
        },
    }
    # Regular Mega-Sena draw using flat listaRateioPremio format
    regular_ms = {
        "concursoEspecial": False,
        "valorArrecadado": 60_000_000.0,
        "acumulou": False,
        "listaRateioPremio": [
            {"descricaoFaixa": "6 acertos", "faixa": 1, "numeroDeGanhadores": 1, "valorPremio": 35_000_000.0},
            {"descricaoFaixa": "5 acertos", "faixa": 2, "numeroDeGanhadores": 70, "valorPremio": 52_000.0},
            {"descricaoFaixa": "4 acertos", "faixa": 3, "numeroDeGanhadores": 5000, "valorPremio": 1_100.0},
        ],
    }
    # Lotofácil draw with premiacoes
    lf_draw = {
        "concursoEspecial": False,
        "valorArrecadado": 21_000_000.0,
        "acumulou": False,
        "premiacoes": [
            {"descricao": "15 acertos", "faixa": 1, "ganhadores": 2, "valorPremio": 900_000.0},
            {"descricao": "14 acertos", "faixa": 2, "ganhadores": 300, "valorPremio": 1_500.0},
            {"descricao": "13 acertos", "faixa": 3, "ganhadores": 9000, "valorPremio": 30.0},
            {"descricao": "12 acertos", "faixa": 4, "ganhadores": 110000, "valorPremio": 12.0},
            {"descricao": "11 acertos", "faixa": 5, "ganhadores": 600000, "valorPremio": 6.0},
        ],
    }

    rows = [
        ("br/mega-sena", 2810, "2024-12-31", [1, 17, 19, 29, 50, 57], [], json.dumps(virada_2024)),
        ("br/mega-sena", 1775, "2015-12-31", [2, 18, 31, 42, 51, 56], [], json.dumps(virada_2015)),
        ("br/mega-sena", 2809, "2024-12-14", [5, 11, 22, 33, 44, 55], [], json.dumps(regular_ms)),
        ("br/lotofacil", 3200, "2024-12-14", list(range(1, 16)), [], json.dumps(lf_draw)),
    ]
    con.executemany("INSERT INTO draws VALUES (?, ?, ?, ?, ?, ?)", rows)
    con.close()


def test_load_historical_prize_profile_synthetic_db(tmp_path: Path):
    db_file = tmp_path / "synthetic_lottery.db"
    _build_synthetic_db(db_file)

    virada = bolao.load_historical_prize_profile("br/mega-sena", special_only=True, db_path=db_file)
    assert virada is not None
    assert virada.sample_size == 2
    assert virada.is_special is True
    assert "Virada" in virada.label
    # Top pools: 8*80M = 640M and 6*40M = 240M -> median = 440M
    assert virada.jackpot_pool_estimate == pytest.approx(440_000_000.0)
    assert virada.tier_prizes[5] == pytest.approx(55_000.0)
    assert virada.tier_prizes[4] == pytest.approx(950.0)
    # Era-adjusted bet volumes: 2024 (R$ 5.00) -> 2.4B/5 = 480M; 2015 (R$ 3.50) -> 600M/3.5 = 171.43M
    expected_virada_vol = round((480_000_000.0 + (600_000_000.0 / 3.5)) / 2.0, 2)
    assert virada.estimated_total_bets == pytest.approx(expected_virada_vol)

    regular = bolao.load_historical_prize_profile("br/mega-sena", special_only=False, db_path=db_file)
    assert regular is not None
    assert regular.sample_size == 1
    assert regular.jackpot_pool_estimate == pytest.approx(35_000_000.0)
    # 2024-12-14 Mega-Sena base price was R$ 5.00 -> 60M / 5 = 12M
    assert regular.estimated_total_bets == pytest.approx(12_000_000.0)

    lf = bolao.load_historical_prize_profile("br/lotofacil", special_only=False, db_path=db_file)
    assert lf is not None
    assert lf.sample_size == 1
    assert lf.jackpot_pool_estimate == pytest.approx(1_800_000.0)  # 2 * 900k
    assert lf.tier_prizes[11] == pytest.approx(6.0)
    assert lf.estimated_total_bets == pytest.approx(21_000_000.0 / 3.5)

    # Missing DB returns None cleanly
    assert bolao.load_historical_prize_profile("br/mega-sena", db_path=tmp_path / "missing.db") is None


def test_load_historical_prize_profile_real_db_if_present():
    real_db = get_data_dir() / "lottery.db"
    if not real_db.exists():
        pytest.skip("Local data/lottery.db not available")

    virada = bolao.load_historical_prize_profile("br/mega-sena", special_only=True, db_path=real_db)
    regular = bolao.load_historical_prize_profile("br/mega-sena", special_only=False, db_path=real_db)
    if virada is None or regular is None:
        pytest.skip("Local DB does not contain raw_json premiacoes")

    assert virada.sample_size >= 10
    assert regular.sample_size >= 50
    assert virada.jackpot_pool_estimate > regular.jackpot_pool_estimate
    assert virada.estimated_total_bets > regular.estimated_total_bets


# ---------------------------------------------------------------------------
# 8. Benchmarks & Cross-Game Comparison
# ---------------------------------------------------------------------------


def test_benchmark_structures_and_compare_across_games(tmp_path: Path):
    db_file = tmp_path / "synthetic_lottery.db"
    _build_synthetic_db(db_file)

    rows = bolao.benchmark_structures(
        "br/mega-sena",
        structures=[(1, 6, 1), (1, 10, 20)],
        fee_rates=(0.0, 0.25, 0.35),
        prize_profile=VIRADA_PROFILE,
        special_draw=True,
    )
    assert len(rows) == 6
    by_struct = {}
    for r in rows:
        by_struct.setdefault(r["n_numbers"], []).append(r)

    # Same ROI at 0% fee regardless of n_numbers; monotonically declining with fee.
    assert by_struct[6][0]["ev_roi_pct"] == pytest.approx(by_struct[10][0]["ev_roi_pct"], abs=1e-6)
    assert by_struct[10][0]["ev_roi_pct"] > by_struct[10][1]["ev_roi_pct"] > by_struct[10][2]["ev_roi_pct"]

    cmp = bolao.compare_across_games(
        game_ids=["br/mega-sena", "br/lotofacil", "br/quina", "br/dupla-sena", "br/mais-milionaria"],
        db_path=db_file,
    )
    keys = [e["entry_key"] for e in cmp["entries"]]
    assert "br/mega-sena:virada" in keys
    assert "br/mega-sena:regular" in keys
    assert "br/lotofacil" in keys
    assert "br/mais-milionaria" in keys
    assert "virada_vs_regular_mega_sena" in cmp["highlights"]
    assert cmp["highlights"]["virada_vs_regular_mega_sena"]["virada_pool_estimate"] > (
        cmp["highlights"]["virada_vs_regular_mega_sena"]["regular_pool_estimate"]
    )
