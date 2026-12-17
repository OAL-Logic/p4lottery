"""
Universal Bolão / Syndicate Opportunity Engine
============================================
Game-agnostic evaluator, fee-efficiency auditor, multi-tier EV calculator, and
ranker for lottery syndicate shares (bolões) across global lottery archetypes.

Mathematical principles (scientifically honest, zero hype):
- A bolão quota buys ``1 / total_quotas`` of every prize the syndicate wins.
- Buying through a bolão NEVER increases draw probability per currency unit
  spent; service fees and duplicate combinations strictly reduce efficiency
  (``efficiency <= 1.0`` when face value matches and fee >= 0).
- Unfolding a ticket (``n_numbers > pick_count``) increases ``P(any prize)``
  and variance proportionally to cost, while expected ROI% remains invariant
  to ``n_numbers`` at 0% fee (linearity of expectation).
- Anti-crowding selection (e.g. avoiding birthday clustering <= 31 or long
  consecutive runs) does NOT alter draw probability; it improves expected
  jackpot share ``E[1 / (1 + K)]`` by reducing co-winner collisions.
"""

from __future__ import annotations

import json
import math
import re
import statistics
import unicodedata
from dataclasses import dataclass, field
from datetime import date
from itertools import combinations
from math import comb
from pathlib import Path
from typing import Any, Mapping, Optional, Sequence

from engine._paths import get_data_dir
from engine.adapters import DrawRules
from engine.adapters.registry import registry
from engine.modules.kelly_bankroll import (
    compute_expected_prize_share,
    compute_solo_equity_factor,
)
from engine.modules.pricing import calculate_bet_cost, get_lottery_pricing
from engine.modules.unfolded_bets import hit_probability, multiplier_matrix
from engine.services.games import UnknownGameError, get_game_adapter

try:
    import duckdb

    _HAS_DUCKDB = True
except ImportError:  # pragma: no cover - optional runtime guard
    _HAS_DUCKDB = False


VALID_SORT_KEYS: tuple[str, ...] = (
    "opportunity",
    "efficiency",
    "fee",
    "ev",
    "chance",
    "price",
)

VALID_VERDICTS: tuple[str, ...] = (
    "LOW_FEE_ELITE",
    "GOOD_OPPORTUNITY",
    "FAIR_STANDARD",
    "HIGH_FEE_DRAG",
    "DUPLICATE_WASTE",
    "FACE_MISMATCH",
    "SOLD_OUT",
)

# Max total base combinations to enumerate explicitly when detecting duplicates.
_MAX_UNIQUE_COMBO_ENUM = 200_000

# Canonical aliases for jurisdiction/portal strings (e.g., Caixa Loterias JSON).
_GAME_ID_ALIASES: dict[str, str] = {
    "MEGA": "br/mega-sena",
    "MEGASENA": "br/mega-sena",
    "MEGA_SENA": "br/mega-sena",
    "BR/MEGA-SENA": "br/mega-sena",
    "LOTOFACIL": "br/lotofacil",
    "BR/LOTOFACIL": "br/lotofacil",
    "QUINA": "br/quina",
    "BR/QUINA": "br/quina",
    "DUPLA": "br/dupla-sena",
    "DUPLASENA": "br/dupla-sena",
    "DUPLA_SENA": "br/dupla-sena",
    "BR/DUPLA-SENA": "br/dupla-sena",
    "DIADESORTE": "br/dia-de-sorte",
    "DIA_DE_SORTE": "br/dia-de-sorte",
    "BR/DIA-DE-SORTE": "br/dia-de-sorte",
    "LOTOMANIA": "br/lotomania",
    "BR/LOTOMANIA": "br/lotomania",
    "MAISMILIONARIA": "br/mais-milionaria",
    "MAIS_MILIONARIA": "br/mais-milionaria",
    "+MILIONARIA": "br/mais-milionaria",
    "BR/MAIS-MILIONARIA": "br/mais-milionaria",
    "TIMEMANIA": "br/timemania",
    "BR/TIMEMANIA": "br/timemania",
    "LOTECA": "br/loteca",
    "BR/LOTECA": "br/loteca",
    "POWERBALL": "us/powerball",
    "US/POWERBALL": "us/powerball",
    "MEGAMILLIONS": "us/mega-millions",
    "MEGA_MILLIONS": "us/mega-millions",
    "US/MEGA-MILLIONS": "us/mega-millions",
    "EUROMILLIONS": "eu/euro-millions",
    "EURO_MILLIONS": "eu/euro-millions",
    "EU/EURO-MILLIONS": "eu/euro-millions",
}

# Supplementary specifications for Caixa games not yet registered in registry.yaml.
_EXTENSION_GAME_SPECS: dict[str, dict[str, Any]] = {
    "br/timemania": {
        "game_id": "br/timemania",
        "name": "Timemania",
        "pool": 80,
        "number_range": (1, 80),
        "pick_count": 10,
        "drawn_count": 7,
        "max_picks": 10,
        "ticket_price": 3.50,
        "currency": "BRL",
        "prize_tiers": [3, 4, 5, 6, 7],
        "draws_per_event": 1,
        "draw_payout_weights": None,
        "bonus_pool": 0,
        "bonus_pick": 0,
        "bonus_required_for_jackpot": False,
        "is_categorical": False,
    },
    "br/loteca": {
        "game_id": "br/loteca",
        "name": "Loteca",
        "pool": 3,
        "number_range": (1, 3),
        "pick_count": 14,
        "drawn_count": 14,
        "max_picks": 14,
        "ticket_price": 2.00,
        "currency": "BRL",
        "prize_tiers": [13, 14],
        "draws_per_event": 1,
        "draw_payout_weights": None,
        "bonus_pool": 0,
        "bonus_pick": 0,
        "bonus_required_for_jackpot": False,
        "is_categorical": True,
    },
}

# Canonical prize-tier overrides when an adapter uses DrawRules' default [4, 5, 6]
# despite having a different drawn_count or paying lower tiers.
_PRIZE_TIER_OVERRIDES: dict[str, list[int]] = {
    "br/dupla-sena": [3, 4, 5, 6],
    "br/dia-de-sorte": [4, 5, 6, 7],
    "br/lotomania": [0, 15, 16, 17, 18, 19, 20],
    "br/mais-milionaria": [2, 3, 4, 5, 6],
}

# Default max_picks when an adapter omits max_picks on DrawRules.
_MAX_PICKS_OVERRIDES: dict[str, int] = {
    "br/dupla-sena": 15,
    "br/dia-de-sorte": 15,
    "br/mais-milionaria": 12,
    "br/lotomania": 50,
}

# Analytical statutory reference profiles used ONLY as a clearly labelled fallback
# in compare_across_games / benchmark_structures when local DuckDB lacks raw_json
# prize breakdowns for a given game.
_STATUTORY_REFERENCE_PROFILES: dict[str, dict[str, Any]] = {
    "br/mega-sena": {
        "label": "Mega-Sena (statutory reference)",
        "tier_prizes": {6: 45_000_000.0, 5: 45_000.0, 4: 950.0},
        "jackpot_pool_estimate": 45_000_000.0,
        "estimated_total_bets": 12_000_000.0,
    },
    "br/mega-sena:special": {
        "label": "Mega da Virada (statutory reference)",
        "tier_prizes": {6: 600_000_000.0, 5: 55_000.0, 4: 1_000.0},
        "jackpot_pool_estimate": 600_000_000.0,
        "estimated_total_bets": 400_000_000.0,
    },
    "br/lotofacil": {
        "label": "Lotofácil (statutory reference)",
        "tier_prizes": {15: 3_400_000.0, 14: 1_600.0, 13: 35.0, 12: 14.0, 11: 7.0},
        "jackpot_pool_estimate": 3_400_000.0,
        "estimated_total_bets": 7_500_000.0,
    },
    "br/quina": {
        "label": "Quina (statutory reference)",
        "tier_prizes": {5: 6_000_000.0, 4: 7_500.0, 3: 110.0, 2: 4.0},
        "jackpot_pool_estimate": 6_000_000.0,
        "estimated_total_bets": 4_500_000.0,
    },
    "br/dupla-sena": {
        "label": "Dupla Sena (statutory reference)",
        "tier_prizes": {6: 2_500_000.0, 5: 4_500.0, 4: 95.0, 3: 2.5},
        "jackpot_pool_estimate": 2_500_000.0,
        "estimated_total_bets": 1_200_000.0,
    },
    "br/dia-de-sorte": {
        "label": "Dia de Sorte (statutory reference)",
        "tier_prizes": {7: 1_000_000.0, 6: 2_200.0, 5: 25.0, 4: 5.0},
        "jackpot_pool_estimate": 1_000_000.0,
        "estimated_total_bets": 900_000.0,
    },
    "br/lotomania": {
        "label": "Lotomania (statutory reference)",
        "tier_prizes": {
            20: 4_000_000.0,
            19: 45_000.0,
            18: 2_500.0,
            17: 250.0,
            16: 45.0,
            15: 12.0,
            0: 150_000.0,
        },
        "jackpot_pool_estimate": 4_000_000.0,
        "estimated_total_bets": 2_000_000.0,
    },
    "br/mais-milionaria": {
        "label": "+Milionária (statutory reference)",
        "tier_prizes": {6: 50_000_000.0, 5: 30_000.0, 4: 220.0, 3: 27.0, 2: 7.0},
        "jackpot_pool_estimate": 50_000_000.0,
        "estimated_total_bets": 2_000_000.0,
    },
    "us/powerball": {
        "label": "Powerball (statutory reference)",
        "tier_prizes": {5: 150_000_000.0, 4: 100.0, 3: 7.0},
        "jackpot_pool_estimate": 150_000_000.0,
        "estimated_total_bets": 30_000_000.0,
    },
}


# ---------------------------------------------------------------------------
# Public Dataclasses
# ---------------------------------------------------------------------------


@dataclass
class BolaoQuota:
    """Single syndicate quota record across any global lottery game."""

    bolao_id: str
    game_id: str
    contest: Optional[int] = None
    is_special_draw: bool = False
    n_bets: int = 1
    n_numbers: int = 0
    n_bonus: int = 0
    loteca_doubles: int = 0
    loteca_triples: int = 0
    consecutive_draws: int = 1
    total_quotas: int = 1
    available_quotas: int = 1
    digital_quotas: Optional[int] = None
    quota_face_price: float = 0.0
    quota_service_fee: Optional[float] = None
    quota_total_price: float = 0.0
    last_quota_face_price: Optional[float] = None
    last_quota_total_price: Optional[float] = None
    estimated_jackpot: Optional[float] = None
    retailer_name: str = ""
    retailer_code: Optional[str] = None
    city: str = ""
    state: str = ""
    bets: Optional[list[list[int]]] = None
    bonus_bets: Optional[list[list[int]]] = None
    source_file: Optional[str] = None


@dataclass
class DrawPrizeProfile:
    """Empirical or reference prize payout profile for a lottery draw regime."""

    game_id: str
    label: str
    sample_size: int
    is_special: bool
    tier_prizes: dict[int, float]
    jackpot_pool_estimate: float
    estimated_total_bets: float
    notes: str = ""


@dataclass
class BolaoEvaluation:
    """Full combinatorial, fee, probability, EV, and quality audit of a bolão quota."""

    # Identifiers & structure
    bolao_id: str
    game_id: str
    game_name: str
    contest: Optional[int]
    is_special_draw: bool
    n_bets: int
    n_numbers: int
    n_bonus: int
    consecutive_draws: int
    total_quotas: int
    available_quotas: int
    quota_total_price: float
    quota_face_price: float
    quota_service_fee: float
    retailer_name: str
    retailer_code: Optional[str]
    city: str
    state: str

    # Exact combinatorial & fee math
    combos_per_bet: int
    total_combos: int
    unique_combos: Optional[int]
    duplicate_combos: int
    face_value: float
    total_paid_all_quotas: float
    face_matches: bool
    fee_pct: Optional[float]
    efficiency: Optional[float]
    fee_drag_brl: float
    p_jackpot_bolao: float
    p_jackpot_quota: float
    p_any_prize_bolao: Optional[float]
    cascade_multipliers: dict[int, dict[int, int]] = field(default_factory=dict)

    # Multi-tier EV & opportunity metrics
    expected_payout_per_quota: Optional[float] = None
    net_ev_per_quota: Optional[float] = None
    ev_roi_pct: Optional[float] = None
    direct_bet_roi_pct: Optional[float] = None
    breakeven_jackpot: Optional[float] = None
    cost_per_millionth_jackpot: Optional[float] = None

    # Anti-crowding & ticket quality
    frac_above_31: Optional[float] = None
    max_consecutive_run: Optional[int] = None
    target_number_matches: int = 0
    anti_crowding_subspace: str = "uniform"
    expected_prize_share: float = 1.0

    # Transparent composite ranking & verdict
    opportunity_score: float = 0.0
    verdict: str = "FAIR_STANDARD"
    reasons: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Game Specification Resolution
# ---------------------------------------------------------------------------


def _normalize_game_key(raw: str) -> str:
    txt = unicodedata.normalize("NFKD", str(raw or "").strip())
    txt = "".join(ch for ch in txt if not unicodedata.combining(ch))
    upper = txt.upper().replace(" ", "_").replace("-", "_")
    if upper in _GAME_ID_ALIASES:
        return _GAME_ID_ALIASES[upper]
    compact = upper.replace("_", "")
    if compact in _GAME_ID_ALIASES:
        return _GAME_ID_ALIASES[compact]
    return txt.strip()


def resolve_game_spec(game_id: str) -> dict[str, Any]:
    """Resolve universal draw & pricing rules for any global lottery game ID."""
    if not game_id or not str(game_id).strip():
        raise ValueError("game_id must be a non-empty string.")

    normalized = _normalize_game_key(game_id)
    lower_norm = normalized.lower()

    if lower_norm in _EXTENSION_GAME_SPECS:
        spec = dict(_EXTENSION_GAME_SPECS[lower_norm])
        spec["prize_tiers"] = list(spec["prize_tiers"])
        spec["rules"] = DrawRules(
            name=spec["name"],
            pick_count=spec["pick_count"],
            number_range=spec["number_range"],
            prize_tiers=spec["prize_tiers"],
            ticket_price=spec["ticket_price"],
            currency=spec["currency"],
            max_picks=spec["max_picks"],
            draw_count=spec["drawn_count"],
            draws_per_event=spec["draws_per_event"],
            bonus_required_for_jackpot=spec["bonus_required_for_jackpot"],
        )
        return spec

    game_def = registry.get_game(normalized) or registry.get_game(game_id)
    rules: Optional[DrawRules] = None
    canonical_id = lower_norm

    if game_def is not None:
        canonical_id = game_def.id
        try:
            adapter = get_game_adapter(game_def.id)
            rules = adapter.rules
        except UnknownGameError:
            rules = game_def.to_rules()
    else:
        # Let UnknownGameError surface consistently if completely unknown.
        adapter = get_game_adapter(normalized)
        rules = adapter.rules
        canonical_id = normalized

    assert rules is not None
    lo, hi = rules.number_range
    pool = hi - lo + 1
    pick_count = int(rules.pick_count)
    drawn_count = int(rules.draw_count) if rules.draw_count is not None else pick_count

    # Resolve ticket price: pricing YAML takes precedence when positive.
    ticket_price = float(rules.ticket_price or 0.0)
    pricing_info = get_lottery_pricing(canonical_id)
    if isinstance(pricing_info, dict):
        single = pricing_info.get("single_bet")
        if isinstance(single, dict) and single.get("price"):
            ticket_price = float(single["price"])
    if ticket_price <= 0.0:
        fallback_cost = calculate_bet_cost(canonical_id, pick_count)
        if fallback_cost > 0.0:
            ticket_price = float(fallback_cost)

    bonus_pick = int(rules.bonus_count or 0)
    bonus_pool = 0
    if bonus_pick > 0 and rules.bonus_range is not None:
        blo, bhi = rules.bonus_range
        bonus_pool = bhi - blo + 1

    if canonical_id in _PRIZE_TIER_OVERRIDES:
        prize_tiers = list(_PRIZE_TIER_OVERRIDES[canonical_id])
    elif rules.prize_tiers:
        prize_tiers = sorted(set(int(t) for t in rules.prize_tiers))
        if max(prize_tiers) < drawn_count:
            prize_tiers = sorted(set(prize_tiers + [drawn_count]))
    else:
        prize_tiers = [drawn_count]

    max_picks = rules.max_picks
    if max_picks is None:
        if canonical_id in _MAX_PICKS_OVERRIDES:
            max_picks = _MAX_PICKS_OVERRIDES[canonical_id]
        elif isinstance(pricing_info, dict) and pricing_info.get("multiple_bets"):
            max_picks = max(
                int(row.get("numbers", pick_count))
                for row in pricing_info["multiple_bets"]
            )
        else:
            max_picks = pick_count

    # Ensure rules used by unfolded_bets has accurate prize_tiers.
    effective_rules = DrawRules(
        name=rules.name,
        pick_count=pick_count,
        number_range=rules.number_range,
        bonus_count=bonus_pick,
        bonus_range=rules.bonus_range,
        prize_tiers=prize_tiers,
        board_cols=rules.board_cols,
        ticket_price=ticket_price,
        currency=rules.currency,
        odds=dict(rules.odds),
        max_picks=max_picks,
        draw_count=drawn_count,
        draws_per_event=int(rules.draws_per_event or 1),
        bonus_required_for_jackpot=bool(rules.bonus_required_for_jackpot),
        draw_payout_weights=rules.draw_payout_weights,
    )

    return {
        "game_id": canonical_id,
        "name": rules.name,
        "pool": pool,
        "number_range": (lo, hi),
        "pick_count": pick_count,
        "drawn_count": drawn_count,
        "max_picks": int(max_picks),
        "ticket_price": ticket_price,
        "currency": rules.currency,
        "prize_tiers": prize_tiers,
        "draws_per_event": int(rules.draws_per_event or 1),
        "draw_payout_weights": rules.draw_payout_weights,
        "bonus_pool": bonus_pool,
        "bonus_pick": bonus_pick,
        "bonus_required_for_jackpot": bool(rules.bonus_required_for_jackpot),
        "is_categorical": False,
        "rules": effective_rules,
    }


# ---------------------------------------------------------------------------
# Combinatorial, Probability & Quality Helpers
# ---------------------------------------------------------------------------


def _combos_per_bet(
    spec: Mapping[str, Any],
    n_numbers: int,
    n_bonus: int,
    loteca_doubles: int,
    loteca_triples: int,
) -> int:
    if spec["is_categorical"]:
        d2 = max(0, int(loteca_doubles))
        d3 = max(0, int(loteca_triples))
        if d2 + d3 > spec["pick_count"]:
            raise ValueError(
                f"loteca_doubles ({d2}) + loteca_triples ({d3}) cannot exceed {spec['pick_count']}."
            )
        return (2**d2) * (3**d3)

    pick = spec["pick_count"]
    pool = spec["pool"]
    n = n_numbers if n_numbers > 0 else pick
    if n < pick or n > pool:
        raise ValueError(
            f"n_numbers ({n}) must be between pick_count ({pick}) and pool ({pool}) for {spec['game_id']}."
        )
    c = comb(n, pick)
    if spec["bonus_pool"] > 0 and spec["bonus_required_for_jackpot"]:
        b_pick = spec["bonus_pick"]
        b_pool = spec["bonus_pool"]
        b_n = n_bonus if n_bonus > 0 else b_pick
        if b_n < b_pick or b_n > b_pool:
            raise ValueError(
                f"n_bonus ({b_n}) must be between bonus_pick ({b_pick}) and bonus_pool ({b_pool}) for {spec['game_id']}."
            )
        c *= comb(b_n, b_pick)
    return c


def _count_unique_combos(
    spec: Mapping[str, Any],
    bets: Optional[Sequence[Sequence[int]]],
    bonus_bets: Optional[Sequence[Sequence[int]]],
    n_bets: int,
    total_combos: int,
) -> Optional[int]:
    """Exact count of unique base combinations when `bets` is complete and tractable.

    Returns `None` if `bets` is partial (e.g., an incomplete DOM modal snapshot whose
    bet count or nominal combination sum does not match `n_bets` / `total_combos`) so
    incomplete captures are never misclassified as duplicate waste or >100% efficiency.
    """
    if not bets or spec["is_categorical"]:
        return None
    if spec["pick_count"] != spec["drawn_count"]:
        return None
    if len(bets) != n_bets:
        return None
    if total_combos > _MAX_UNIQUE_COMBO_ENUM:
        return None

    pick = spec["pick_count"]
    has_required_bonus = spec["bonus_pool"] > 0 and spec["bonus_required_for_jackpot"]

    if not has_required_bonus:
        nominal_sum = 0
        cleaned: list[list[int]] = []
        for bet in bets:
            uniq_nums = sorted(set(int(x) for x in bet))
            if len(uniq_nums) < pick:
                return None
            nominal_sum += comb(len(uniq_nums), pick)
            cleaned.append(uniq_nums)
        if nominal_sum != total_combos:
            return None
        seen: set[tuple[int, ...]] = set()
        for uniq_nums in cleaned:
            seen.update(combinations(uniq_nums, pick))
        return len(seen)

    if bonus_bets is None or len(bonus_bets) != len(bets):
        return None

    b_pick = spec["bonus_pick"]
    nominal_sum = 0
    cleaned_pairs: list[tuple[list[int], list[int]]] = []
    for bet, b_bet in zip(bets, bonus_bets):
        uniq_main = sorted(set(int(x) for x in bet))
        uniq_bonus = sorted(set(int(x) for x in b_bet))
        if len(uniq_main) < pick or len(uniq_bonus) < b_pick:
            return None
        nominal_sum += comb(len(uniq_main), pick) * comb(len(uniq_bonus), b_pick)
        cleaned_pairs.append((uniq_main, uniq_bonus))
    if nominal_sum != total_combos:
        return None

    seen_pairs: set[tuple[tuple[int, ...], tuple[int, ...]]] = set()
    for uniq_main, uniq_bonus in cleaned_pairs:
        for mc in combinations(uniq_main, pick):
            for bc in combinations(uniq_bonus, b_pick):
                seen_pairs.add((mc, bc))
    return len(seen_pairs)


def _hypergeom_pmf(pool: int, drawn: int, picked: int, hits: int) -> float:
    if hits < 0 or hits > drawn or hits > picked:
        return 0.0
    if picked - hits > pool - drawn:
        return 0.0
    denom = comb(pool, picked)
    if denom == 0:
        return 0.0
    return (comb(drawn, hits) * comb(pool - drawn, picked - hits)) / denom


def _single_draw_top_prob_one_bet(
    spec: Mapping[str, Any],
    n_numbers: int,
    n_bonus: int,
    combos_one_bet: int,
) -> float:
    if spec["is_categorical"]:
        return min(1.0, combos_one_bet / (spec["pool"] ** spec["pick_count"]))

    pool = spec["pool"]
    drawn = spec["drawn_count"]
    k = n_numbers if n_numbers > 0 else spec["pick_count"]
    if k >= drawn:
        p_main = comb(k, drawn) / comb(pool, drawn)
    else:
        p_main = comb(drawn, k) / comb(pool, k)

    if spec["bonus_pool"] > 0 and spec["bonus_required_for_jackpot"]:
        b_pick = spec["bonus_pick"]
        b_pool = spec["bonus_pool"]
        b_n = n_bonus if n_bonus > 0 else b_pick
        p_bonus = comb(b_n, b_pick) / comb(b_pool, b_pick)
        return p_main * p_bonus
    return p_main


def _single_draw_base_top_prob(spec: Mapping[str, Any]) -> float:
    return _single_draw_top_prob_one_bet(
        spec,
        spec["pick_count"],
        spec["bonus_pick"],
        1,
    )


def _combine_independent_trials(p_single: float, n_trials: int) -> float:
    if n_trials <= 0 or p_single <= 0.0:
        return 0.0
    if p_single >= 1.0:
        return 1.0
    if n_trials == 1:
        return p_single
    return min(1.0, -math.expm1(n_trials * math.log1p(-p_single)))


def _loteca_tier_probabilities(
    n_matches: int,
    doubles: int,
    triples: int,
) -> dict[int, float]:
    """Exact hit distribution for Loteca under uniform 1/3 reference model."""
    d2 = max(0, min(n_matches, doubles))
    d3 = max(0, min(n_matches - d2, triples))
    singles = n_matches - d2 - d3
    probs = [1.0 / 3.0] * singles + [2.0 / 3.0] * d2 + [1.0] * d3

    dp = [0.0] * (n_matches + 1)
    dp[0] = 1.0
    for p_hit in probs:
        nxt = [0.0] * (n_matches + 1)
        for h in range(n_matches + 1):
            if dp[h] == 0.0:
                continue
            nxt[h] += dp[h] * (1.0 - p_hit)
            if h + 1 <= n_matches:
                nxt[h + 1] += dp[h] * p_hit
        dp = nxt
    return {h: dp[h] for h in range(n_matches + 1)}


def _p_any_prize_single_bet_event(
    spec: Mapping[str, Any],
    n_numbers: int,
    n_bonus: int,
    loteca_doubles: int,
    loteca_triples: int,
) -> Optional[float]:
    """Exact probability that one marked bet wins >= 1 paying tier in one draw event."""
    prize_tiers = spec["prize_tiers"]
    if not prize_tiers:
        return None

    draws_per_event = spec["draws_per_event"]

    if spec["is_categorical"]:
        dist = _loteca_tier_probabilities(spec["pick_count"], loteca_doubles, loteca_triples)
        p_draw = sum(dist.get(t, 0.0) for t in prize_tiers)
        return _combine_independent_trials(min(1.0, p_draw), draws_per_event)

    pool = spec["pool"]
    drawn = spec["drawn_count"]
    pick = spec["pick_count"]
    n = n_numbers if n_numbers > 0 else pick
    has_required_bonus = spec["bonus_pool"] > 0 and spec["bonus_required_for_jackpot"]

    if has_required_bonus:
        b_pool = spec["bonus_pool"]
        b_pick = spec["bonus_pick"]
        b_n = n_bonus if n_bonus > 0 else b_pick
        p_main_dist = {h: _hypergeom_pmf(pool, drawn, n, h) for h in range(0, min(drawn, n) + 1)}
        p_bonus_dist = {hb: _hypergeom_pmf(b_pool, b_pick, b_n, hb) for hb in range(0, min(b_pick, b_n) + 1)}

        p_draw = 0.0
        if spec["game_id"] == "br/mais-milionaria":
            # Official +Milionária paying matrix: 4+ main (any trevos) OR 2-3 main with >=1 trevo.
            for hm, pm in p_main_dist.items():
                for hb, pb in p_bonus_dist.items():
                    if hm >= 4 or (hm >= 2 and hb >= 1):
                        p_draw += pm * pb
        else:
            # Generic bonus-pool game (e.g., Powerball, Mega Millions, EuroMillions):
            # Pays on main >= min(prize_tiers) OR matching all bonus balls.
            lo_main = min(t for t in prize_tiers if t > 0)
            for hm, pm in p_main_dist.items():
                for hb, pb in p_bonus_dist.items():
                    if hm >= lo_main or hb >= b_pick:
                        p_draw += pm * pb
        return _combine_independent_trials(min(1.0, p_draw), draws_per_event)

    if pick == drawn:
        rules: DrawRules = spec["rules"]
        lo_tier = min(prize_tiers)
        p_draw = sum(hit_probability(rules, n, h) for h in range(lo_tier, drawn + 1))
        return _combine_independent_trials(min(1.0, p_draw), draws_per_event)

    # Asymmetric pick_count != drawn_count (e.g., Lotomania 50/20, Timemania 10/7).
    p_draw = sum(_hypergeom_pmf(pool, drawn, n, t) for t in prize_tiers)
    return _combine_independent_trials(min(1.0, p_draw), draws_per_event)


def _max_consecutive_run(bets: Sequence[Sequence[int]]) -> int:
    best = 0
    for bet in bets:
        nums = sorted(set(int(x) for x in bet))
        if not nums:
            continue
        run = 1
        best = max(best, 1)
        for prev, curr in zip(nums, nums[1:]):
            if curr == prev + 1:
                run += 1
                if run > best:
                    best = run
            else:
                run = 1
    return best


def _analyze_anti_crowding(
    spec: Mapping[str, Any],
    bets: Optional[Sequence[Sequence[int]]],
    target_numbers: Optional[Sequence[int]],
) -> tuple[Optional[float], Optional[int], int, str]:
    """Compute birthday bias (>31), consecutive run, target hits, and crowding subspace."""
    if not bets:
        return None, None, 0, "uniform"

    non_empty = [b for b in bets if b]
    if not non_empty:
        return None, None, 0, "uniform"

    all_nums = [int(x) for b in non_empty for x in b]
    union_nums = set(all_nums)
    target_matches = len(union_nums & set(int(t) for t in target_numbers)) if target_numbers else 0

    if spec["is_categorical"]:
        return None, None, target_matches, "uniform"

    max_run = _max_consecutive_run(non_empty)
    lo, hi = spec["number_range"]
    pool = spec["pool"]
    pick = spec["pick_count"]

    if hi > 31:
        frac_above_31: Optional[float] = sum(1 for x in all_nums if x > 31) / len(all_nums)
        expected_above_31 = max(0.0, (hi - 31) / pool)
        if frac_above_31 <= expected_above_31 * 0.65 or (pick <= 10 and max_run >= 4):
            subspace = "popular"
        elif frac_above_31 >= min(0.85, expected_above_31 + 0.12) and not (
            pick <= 10 and max_run >= 3
        ):
            subspace = "anti-popular"
        else:
            subspace = "uniform"
        return round(frac_above_31, 4), max_run, target_matches, subspace

    # Pools <= 31 (e.g., Lotofácil 1–25, Dia de Sorte 1–31): no >31 birthday split.
    if pick <= 10:
        if max_run >= 4:
            subspace = "popular"
        elif max_run <= 2:
            subspace = "anti-popular"
        else:
            subspace = "uniform"
    else:
        subspace = "popular" if max_run >= max(10, int(pick * 0.7)) else "uniform"

    return None, max_run, target_matches, subspace


def _base_combo_tier_probability(spec: Mapping[str, Any], tier: int, top_tier: int) -> float:
    """Exact single-draw win probability of one base combination at a given tier."""
    if spec["is_categorical"]:
        k = spec["pick_count"]
        if tier < 0 or tier > k:
            return 0.0
        return comb(k, tier) * ((1.0 / 3.0) ** tier) * ((2.0 / 3.0) ** (k - tier))

    pool = spec["pool"]
    drawn = spec["drawn_count"]
    pick = spec["pick_count"]
    has_required_bonus = spec["bonus_pool"] > 0 and spec["bonus_required_for_jackpot"]

    if tier == top_tier and has_required_bonus:
        return _single_draw_base_top_prob(spec)

    if spec["game_id"] == "br/mais-milionaria" and tier in (2, 3):
        # +Milionária tiers 2 and 3 require matching at least 1 trevo out of 2 drawn from 6.
        p_main = hit_probability(spec["rules"], pick, tier)
        p_bonus_ge_1 = 1.0 - _hypergeom_pmf(spec["bonus_pool"], spec["bonus_pick"], spec["bonus_pick"], 0)
        return p_main * p_bonus_ge_1

    if pick == drawn:
        return hit_probability(spec["rules"], pick, tier)
    return _hypergeom_pmf(pool, drawn, pick, tier)


# ---------------------------------------------------------------------------
# Core Evaluator
# ---------------------------------------------------------------------------


def evaluate_bolao(
    quota: BolaoQuota,
    prize_profile: Optional[DrawPrizeProfile] = None,
    estimated_total_bets: Optional[float] = None,
    target_numbers: Optional[Sequence[int]] = None,
) -> BolaoEvaluation:
    """Evaluate a single syndicate quota with exact combinatorics, fees, and EV."""
    spec = resolve_game_spec(quota.game_id)
    canonical_id = spec["game_id"]
    pick_count = spec["pick_count"]
    drawn_count = spec["drawn_count"]
    base_price = spec["ticket_price"]
    draws_per_event = spec["draws_per_event"]

    n_bets = max(1, int(quota.n_bets))
    n_numbers = spec["pick_count"] if spec["is_categorical"] else (
        int(quota.n_numbers) if quota.n_numbers > 0 else pick_count
    )
    n_bonus = int(quota.n_bonus) if quota.n_bonus > 0 else spec["bonus_pick"]
    consecutive_draws = max(1, int(quota.consecutive_draws))
    total_quotas = max(1, int(quota.total_quotas))
    available_quotas = int(quota.available_quotas)

    combos_one_bet = _combos_per_bet(
        spec,
        n_numbers,
        n_bonus,
        quota.loteca_doubles,
        quota.loteca_triples,
    )
    total_combos = combos_one_bet * n_bets

    unique_combos = _count_unique_combos(spec, quota.bets, quota.bonus_bets, n_bets, total_combos)
    duplicate_combos = max(0, total_combos - unique_combos) if unique_combos is not None else 0
    effective_combos = unique_combos if unique_combos is not None else total_combos

    # Pricing, residue last quota, fee, and efficiency
    face_value = round(total_combos * base_price * consecutive_draws, 2)
    face_per_quota = float(quota.quota_face_price)
    total_per_quota = float(quota.quota_total_price)

    if face_per_quota <= 0.0 and total_per_quota <= 0.0:
        face_per_quota = face_value / total_quotas
        service_fee = max(0.0, float(quota.quota_service_fee)) if quota.quota_service_fee is not None else 0.0
        total_per_quota = face_per_quota + service_fee
    elif face_per_quota <= 0.0:
        if quota.quota_service_fee is not None:
            service_fee = float(quota.quota_service_fee)
            face_per_quota = max(0.0, total_per_quota - service_fee)
        else:
            expected_face_q = face_value / total_quotas
            if total_per_quota < expected_face_q - 0.05:
                # Below-face price cannot silently claim face_matches=True.
                face_per_quota = total_per_quota
                service_fee = 0.0
            else:
                face_per_quota = expected_face_q
                service_fee = max(0.0, total_per_quota - face_per_quota)
    else:
        if quota.quota_service_fee is not None:
            service_fee = float(quota.quota_service_fee)
            if total_per_quota <= 0.0:
                total_per_quota = face_per_quota + service_fee
        else:
            if total_per_quota <= 0.0:
                total_per_quota = face_per_quota
                service_fee = 0.0
            else:
                service_fee = max(0.0, total_per_quota - face_per_quota)

    if quota.last_quota_face_price is not None:
        total_face_paid = face_per_quota * (total_quotas - 1) + float(quota.last_quota_face_price)
    else:
        total_face_paid = face_per_quota * total_quotas

    if quota.last_quota_total_price is not None:
        total_paid_all_quotas = total_per_quota * (total_quotas - 1) + float(quota.last_quota_total_price)
    else:
        total_paid_all_quotas = total_per_quota * total_quotas

    face_matches = abs(face_value - total_face_paid) <= max(0.05, 0.01 * face_value)
    fee_pct: Optional[float] = (service_fee / face_per_quota) if face_per_quota > 0.0 else None

    effective_face_value = effective_combos * base_price * consecutive_draws
    efficiency: Optional[float] = None
    if total_paid_all_quotas > 0.0:
        raw_eff = effective_face_value / total_paid_all_quotas
        # Prevent tiny 1-cent rounding from pushing a valid zero-fee bolão above 1.0.
        if face_matches and service_fee >= 0.0 and raw_eff > 1.0 and abs(total_paid_all_quotas - effective_face_value) <= 0.05:
            raw_eff = 1.0
        efficiency = raw_eff

    dup_waste_per_quota = (duplicate_combos * base_price * consecutive_draws) / total_quotas
    fee_drag_brl = round(max(0.0, service_fee) + dup_waste_per_quota, 4)

    # Jackpot & any-prize probabilities
    p_base_top_single = _single_draw_base_top_prob(spec)
    if unique_combos is not None:
        p_bolao_single_draw = min(1.0, unique_combos * p_base_top_single)
    else:
        p_one_bet_single = _single_draw_top_prob_one_bet(spec, n_numbers, n_bonus, combos_one_bet)
        p_bolao_single_draw = min(1.0, p_one_bet_single * n_bets)

    p_bolao_event = _combine_independent_trials(p_bolao_single_draw, draws_per_event)
    p_jackpot_bolao = _combine_independent_trials(p_bolao_event, consecutive_draws)
    p_jackpot_quota = p_jackpot_bolao / total_quotas

    p_any_single = _p_any_prize_single_bet_event(
        spec,
        n_numbers,
        n_bonus,
        quota.loteca_doubles,
        quota.loteca_triples,
    )
    p_any_prize_bolao: Optional[float] = None
    if p_any_single is not None:
        effective_bet_trials = n_bets
        if quota.bets and len(quota.bets) == n_bets:
            if quota.bonus_bets and len(quota.bonus_bets) == n_bets:
                distinct_bets = len(
                    {
                        (tuple(sorted(set(int(x) for x in b))), tuple(sorted(set(int(y) for y in bb))))
                        for b, bb in zip(quota.bets, quota.bonus_bets)
                    }
                )
            else:
                distinct_bets = len({tuple(sorted(set(int(x) for x in b))) for b in quota.bets})
            if distinct_bets > 0:
                effective_bet_trials = distinct_bets
        p_any_prize_bolao = min(
            1.0,
            _combine_independent_trials(p_any_single, effective_bet_trials * consecutive_draws),
        )

    # Cascade multipliers via unfolded_bets.multiplier_matrix when applicable
    cascade_multipliers: dict[int, dict[int, int]] = {}
    if (
        not spec["is_categorical"]
        and pick_count == drawn_count
        and n_numbers >= pick_count
        and spec["prize_tiers"]
    ):
        cascade_multipliers = multiplier_matrix(spec["rules"], n_numbers)

    # Anti-crowding & co-winner sharing
    frac_above_31, max_run, target_matches, subspace = _analyze_anti_crowding(
        spec,
        quota.bets,
        target_numbers,
    )

    if estimated_total_bets is not None:
        est_bets_for_share = max(0.0, float(estimated_total_bets))
    elif prize_profile is not None:
        est_bets_for_share = max(0.0, float(prize_profile.estimated_total_bets))
    else:
        est_bets_for_share = 30_000_000.0

    expected_prize_share = compute_expected_prize_share(
        subspace=subspace,
        estimated_bets=est_bets_for_share,
        p_win=p_base_top_single,
    )

    # Multi-tier EV & breakeven math
    expected_payout_per_quota: Optional[float] = None
    net_ev_per_quota: Optional[float] = None
    ev_roi_pct: Optional[float] = None
    direct_bet_roi_pct: Optional[float] = None
    breakeven_jackpot: Optional[float] = None
    cost_per_millionth_jackpot: Optional[float] = None

    if p_jackpot_quota > 0.0 and total_per_quota > 0.0:
        cost_per_millionth_jackpot = total_per_quota / (p_jackpot_quota * 1e6)

    has_ev_input = (prize_profile is not None) or (
        quota.estimated_jackpot is not None and quota.estimated_jackpot > 0.0
    )
    if has_ev_input and spec["prize_tiers"]:
        top_tier = max(spec["prize_tiers"])
        if quota.estimated_jackpot is not None and quota.estimated_jackpot > 0.0:
            jackpot_pool = float(quota.estimated_jackpot)
        elif prize_profile is not None and prize_profile.jackpot_pool_estimate > 0.0:
            jackpot_pool = float(prize_profile.jackpot_pool_estimate)
        elif prize_profile is not None and top_tier in prize_profile.tier_prizes:
            jackpot_pool = float(prize_profile.tier_prizes[top_tier])
        else:
            jackpot_pool = 0.0

        draw_weights = spec.get("draw_payout_weights")
        top_draw_mult = (
            float(sum(draw_weights))
            if draw_weights is not None
            else float(draws_per_event)
        )

        lower_tier_ev_base_event = 0.0
        if prize_profile is not None:
            for tier, prize_val in prize_profile.tier_prizes.items():
                if tier == top_tier or prize_val <= 0.0:
                    continue
                p_t = _base_combo_tier_probability(spec, int(tier), top_tier)
                lower_tier_ev_base_event += p_t * float(prize_val) * draws_per_event

        top_tier_ev_base_event = (
            p_base_top_single * top_draw_mult * jackpot_pool * expected_prize_share
        )
        ev_base_event = top_tier_ev_base_event + lower_tier_ev_base_event

        bolao_expected_payout = effective_combos * consecutive_draws * ev_base_event
        expected_payout_per_quota = bolao_expected_payout / total_quotas

        if total_per_quota > 0.0:
            net_ev_per_quota = expected_payout_per_quota - total_per_quota
            ev_roi_pct = (net_ev_per_quota / total_per_quota) * 100.0

        if base_price > 0.0:
            direct_bet_roi_pct = ((ev_base_event - base_price) / base_price) * 100.0

        top_prob_weight = (
            effective_combos
            * consecutive_draws
            * p_base_top_single
            * top_draw_mult
            * expected_prize_share
        )
        if top_prob_weight > 0.0 and total_paid_all_quotas > 0.0:
            lower_ev_bolao = effective_combos * consecutive_draws * lower_tier_ev_base_event
            breakeven_jackpot = max(0.0, (total_paid_all_quotas - lower_ev_bolao) / top_prob_weight)

    # Verdict classification
    if available_quotas <= 0:
        verdict = "SOLD_OUT"
    elif not face_matches:
        verdict = "FACE_MISMATCH"
    elif duplicate_combos > 0:
        verdict = "DUPLICATE_WASTE"
    elif fee_pct is not None:
        if fee_pct <= 0.10 + 1e-9:
            verdict = "LOW_FEE_ELITE"
        elif fee_pct <= 0.20 + 1e-9:
            verdict = "GOOD_OPPORTUNITY"
        elif fee_pct <= 0.30 + 1e-9:
            verdict = "FAIR_STANDARD"
        else:
            verdict = "HIGH_FEE_DRAG"
    else:
        eff_val = efficiency or 0.0
        if eff_val >= 0.909:
            verdict = "LOW_FEE_ELITE"
        elif eff_val >= 0.833:
            verdict = "GOOD_OPPORTUNITY"
        elif eff_val >= 0.769:
            verdict = "FAIR_STANDARD"
        else:
            verdict = "HIGH_FEE_DRAG"

    # Transparent composite opportunity score (0–100)
    eff_pts = 0.0
    if efficiency is not None:
        eff_clamped = max(0.0, min(1.0, efficiency))
        eff_pts = 75.0 * max(0.0, (eff_clamped - 0.50) / 0.50)

    subspace_pts = {"anti-popular": 10.0, "uniform": 5.0, "popular": 0.0}.get(subspace, 5.0)

    if ev_roi_pct is not None:
        ev_pts = 15.0 * max(0.0, min(1.0, (ev_roi_pct + 100.0) / 150.0))
    else:
        ev_pts = 5.0

    raw_score = eff_pts + subspace_pts + ev_pts
    if duplicate_combos > 0 and total_combos > 0:
        raw_score -= 15.0 * (duplicate_combos / total_combos)
    if not face_matches:
        raw_score -= 20.0
    if available_quotas <= 0:
        raw_score -= 30.0

    opportunity_score = round(max(0.0, min(100.0, raw_score)), 2)

    # Scientifically honest reasons
    reasons: list[str] = []
    if available_quotas <= 0:
        reasons.append("No quotas currently available for purchase.")
    if not face_matches:
        reasons.append(
            f"Face value mismatch: combinatorial face is {face_value:,.2f} vs quota sum {total_face_paid:,.2f}."
        )
    if duplicate_combos > 0:
        dup_pct = (duplicate_combos / total_combos) * 100.0 if total_combos else 0.0
        reasons.append(
            f"Contains {duplicate_combos:,} duplicate base combinations ({dup_pct:.1f}% waste)."
        )
    if efficiency is not None:
        fee_desc = f"{fee_pct * 100:.1f}% service fee" if fee_pct is not None else "unknown fee%"
        reasons.append(
            f"Cost efficiency {efficiency * 100:.1f}% vs direct betting ({fee_desc}; "
            f"{spec['currency']} {fee_drag_brl:,.2f} drag/quota)."
        )
    if ev_roi_pct is not None and direct_bet_roi_pct is not None:
        reasons.append(
            f"Estimated EV ROI {ev_roi_pct:+.1f}% vs {direct_bet_roi_pct:+.1f}% for a zero-fee direct bet."
        )
    if quota.bets:
        solo_factor = compute_solo_equity_factor(
            subspace=subspace,
            estimated_bets=est_bets_for_share,
            p_win=p_base_top_single,
        )
        reasons.append(
            f"Ticket subspace '{subspace}' (expected jackpot share {expected_prize_share * 100:.1f}%, "
            f"solo-equity {solo_factor:.2f}x; affects co-winner splitting, not draw odds)."
        )
    if fee_pct is not None and fee_pct > 0.0:
        reasons.append(
            "Bolão splits a larger bet across participants; the service fee lowers expected return per unit spent."
        )

    return BolaoEvaluation(
        bolao_id=quota.bolao_id,
        game_id=canonical_id,
        game_name=spec["name"],
        contest=quota.contest,
        is_special_draw=bool(quota.is_special_draw),
        n_bets=n_bets,
        n_numbers=n_numbers,
        n_bonus=n_bonus,
        consecutive_draws=consecutive_draws,
        total_quotas=total_quotas,
        available_quotas=available_quotas,
        quota_total_price=round(total_per_quota, 2),
        quota_face_price=round(face_per_quota, 2),
        quota_service_fee=round(service_fee, 2),
        retailer_name=quota.retailer_name.strip(),
        retailer_code=quota.retailer_code,
        city=quota.city.strip(),
        state=quota.state.strip(),
        combos_per_bet=combos_one_bet,
        total_combos=total_combos,
        unique_combos=unique_combos,
        duplicate_combos=duplicate_combos,
        face_value=face_value,
        total_paid_all_quotas=round(total_paid_all_quotas, 2),
        face_matches=face_matches,
        fee_pct=fee_pct,
        efficiency=efficiency,
        fee_drag_brl=fee_drag_brl,
        p_jackpot_bolao=p_jackpot_bolao,
        p_jackpot_quota=p_jackpot_quota,
        p_any_prize_bolao=p_any_prize_bolao,
        cascade_multipliers=cascade_multipliers,
        expected_payout_per_quota=expected_payout_per_quota,
        net_ev_per_quota=net_ev_per_quota,
        ev_roi_pct=ev_roi_pct,
        direct_bet_roi_pct=direct_bet_roi_pct,
        breakeven_jackpot=breakeven_jackpot,
        cost_per_millionth_jackpot=cost_per_millionth_jackpot,
        frac_above_31=frac_above_31,
        max_consecutive_run=max_run,
        target_number_matches=target_matches,
        anti_crowding_subspace=subspace,
        expected_prize_share=expected_prize_share,
        opportunity_score=opportunity_score,
        verdict=verdict,
        reasons=reasons,
    )


# ---------------------------------------------------------------------------
# Ranking & Filtering
# ---------------------------------------------------------------------------


def rank_boloes(
    quotas: Sequence[BolaoQuota],
    prize_profiles: Optional[Mapping[str, DrawPrizeProfile]] = None,
    min_numbers: int = 0,
    max_price: Optional[float] = None,
    max_fee_pct: Optional[float] = None,
    include_sold_out: bool = False,
    target_numbers: Optional[Sequence[int]] = None,
    sort_by: str = "opportunity",
) -> list[BolaoEvaluation]:
    """Deduplicate, filter, evaluate, and rank a collection of bolão quotas."""
    if sort_by not in VALID_SORT_KEYS:
        raise ValueError(
            f"Invalid sort_by '{sort_by}'. Must be one of: {', '.join(VALID_SORT_KEYS)}."
        )

    # Deduplicate by bolao_id keeping the latest occurrence.
    deduped: dict[str, BolaoQuota] = {}
    for idx, q in enumerate(quotas):
        key = q.bolao_id if q.bolao_id else f"_anon_{idx}"
        deduped[key] = q

    profiles = prize_profiles or {}
    evaluated: list[BolaoEvaluation] = []

    for q in deduped.values():
        spec = resolve_game_spec(q.game_id)
        cid = spec["game_id"]
        profile = None
        if q.is_special_draw:
            profile = profiles.get(f"{cid}:special") or profiles.get(f"{q.game_id}:special")
        if profile is None:
            profile = profiles.get(cid) or profiles.get(q.game_id)

        ev = evaluate_bolao(q, prize_profile=profile, target_numbers=target_numbers)

        if not include_sold_out and ev.available_quotas <= 0:
            continue
        if min_numbers > 0 and ev.n_numbers < min_numbers:
            continue
        if max_price is not None and ev.quota_total_price > max_price + 1e-9:
            continue
        if max_fee_pct is not None and ev.fee_pct is not None and ev.fee_pct > max_fee_pct + 1e-9:
            continue

        evaluated.append(ev)

    if sort_by == "opportunity":
        evaluated.sort(
            key=lambda e: (-e.opportunity_score, -(e.efficiency or -1.0), -e.p_jackpot_quota)
        )
    elif sort_by == "efficiency":
        evaluated.sort(
            key=lambda e: (-(e.efficiency if e.efficiency is not None else -1.0), -e.opportunity_score, -e.p_jackpot_quota)
        )
    elif sort_by == "fee":
        evaluated.sort(
            key=lambda e: (e.fee_pct if e.fee_pct is not None else float("inf"), -e.opportunity_score, e.quota_total_price)
        )
    elif sort_by == "ev":
        evaluated.sort(
            key=lambda e: (-(e.ev_roi_pct if e.ev_roi_pct is not None else float("-inf")), -(e.efficiency or -1.0))
        )
    elif sort_by == "chance":
        evaluated.sort(
            key=lambda e: (-e.p_jackpot_quota, -(e.efficiency or -1.0), -e.opportunity_score)
        )
    elif sort_by == "price":
        evaluated.sort(key=lambda e: (e.quota_total_price, -e.opportunity_score))

    return evaluated


# ---------------------------------------------------------------------------
# Historical DuckDB Prize Profile Loader
# ---------------------------------------------------------------------------


_ACERTOS_RE = re.compile(r"(\d+)\s*acertos?", re.IGNORECASE)


def _extract_tier_match_count(
    item: Mapping[str, Any],
    tiers_desc: Sequence[int],
    game_id: str,
) -> tuple[Optional[int], bool]:
    """Return (match_count, is_secondary_draw) for a Caixa premiacoes entry."""
    faixa = item.get("faixa")
    faixa_int = int(faixa) if isinstance(faixa, (int, float)) or (isinstance(faixa, str) and faixa.isdigit()) else None

    is_secondary = game_id == "br/dupla-sena" and faixa_int is not None and faixa_int >= 5

    desc = str(item.get("descricao") or item.get("descricaoFaixa") or "")
    m = _ACERTOS_RE.search(desc)
    if m:
        return int(m.group(1)), is_secondary

    if faixa_int is not None and 1 <= faixa_int <= len(tiers_desc):
        return int(tiers_desc[faixa_int - 1]), is_secondary

    return None, is_secondary


def _is_special_draw_row(
    canonical_id: str,
    draw_date: Any,
    payload: Mapping[str, Any],
    top_pool: float,
) -> bool:
    if bool(payload.get("concursoEspecial")):
        return True
    if canonical_id == "br/mega-sena" and draw_date is not None:
        month = getattr(draw_date, "month", None)
        day = getattr(draw_date, "day", None)
        year = getattr(draw_date, "year", None)
        if month is None and isinstance(draw_date, str) and len(draw_date) >= 10:
            try:
                year = int(draw_date[0:4])
                month = int(draw_date[5:7])
                day = int(draw_date[8:10])
            except ValueError:
                return False
        # Mega da Virada began on 2009-12-31 (draw 1140); earlier Dec 31 draws were regular.
        if ((month == 12 and day == 31) or (month == 1 and day == 1)) and (
            (year is not None and year >= 2009) or (year is None and top_pool > 0.0)
        ):
            return True
    return False


def load_historical_prize_profile(
    game_id: str,
    special_only: bool = False,
    db_path: Optional[Path] = None,
    limit: int = 300,
) -> Optional[DrawPrizeProfile]:
    """Load real historical prize tiers and bet volumes from DuckDB raw_json."""
    if not _HAS_DUCKDB:
        return None

    spec = resolve_game_spec(game_id)
    canonical_id = spec["game_id"]
    path = Path(db_path) if db_path is not None else (get_data_dir() / "lottery.db")
    if not path.exists():
        return None

    tiers_desc = sorted(spec["prize_tiers"], reverse=True)
    top_tier = tiers_desc[0]
    ticket_price = spec["ticket_price"] if spec["ticket_price"] > 0 else 1.0

    try:
        con = duckdb.connect(str(path), read_only=True)
        try:
            rows = con.execute(
                """
                SELECT draw_id, draw_date, raw_json
                FROM draws
                WHERE lottery_id = ? AND raw_json IS NOT NULL
                ORDER BY draw_id DESC
                """,
                [canonical_id],
            ).fetchall()
        finally:
            con.close()
    except Exception:
        return None

    tier_samples: dict[int, list[float]] = {}
    top_pools: list[float] = []
    bet_volumes: list[float] = []
    matched_draws = 0

    for _draw_id, draw_date, raw in rows:
        if matched_draws >= limit:
            break
        try:
            parsed = json.loads(raw) if isinstance(raw, str) else raw
        except (TypeError, ValueError):
            continue
        if not isinstance(parsed, dict):
            continue
        payload = parsed.get("raw_json") if isinstance(parsed.get("raw_json"), dict) else parsed
        premiacoes = payload.get("premiacoes") or payload.get("listaRateioPremio")
        if not isinstance(premiacoes, list) or not premiacoes:
            continue

        # Pre-compute top-tier pool for this draw.
        draw_top_pool = 0.0
        for item in premiacoes:
            if not isinstance(item, dict):
                continue
            tier_num, is_sec = _extract_tier_match_count(item, tiers_desc, canonical_id)
            if tier_num == top_tier and not is_sec:
                winners = int(item.get("ganhadores") or item.get("numeroDeGanhadores") or 0)
                val = float(item.get("valorPremio") or 0.0)
                if winners > 0 and val > 0.0:
                    draw_top_pool = winners * val
                break

        is_spec = _is_special_draw_row(canonical_id, draw_date, payload, draw_top_pool)
        if special_only and not is_spec:
            continue
        if not special_only and is_spec:
            continue

        matched_draws += 1

        # Top prize pool (non-accumulating special draws vs regular draws)
        if draw_top_pool > 0.0:
            top_pools.append(draw_top_pool)
        else:
            est = float(
                payload.get("valorEstimadoProximoConcurso")
                or payload.get("valorAcumuladoProximoConcurso")
                or 0.0
            )
            if est > 0.0:
                top_pools.append(est)

        # Tier per-winner payouts
        seen_tiers_in_draw: dict[int, list[float]] = {}
        for item in premiacoes:
            if not isinstance(item, dict):
                continue
            tier_num, is_sec = _extract_tier_match_count(item, tiers_desc, canonical_id)
            if tier_num is None:
                continue
            if tier_num == top_tier and is_sec:
                continue
            val = float(item.get("valorPremio") or 0.0)
            if val > 0.0:
                seen_tiers_in_draw.setdefault(tier_num, []).append(val)

        for t_num, vals in seen_tiers_in_draw.items():
            # For +Milionária where multiple trevo sub-tiers share a main hit count,
            # take the median/representative value for that main match count.
            tier_samples.setdefault(t_num, []).append(statistics.median(vals))

        arrec = float(payload.get("valorArrecadado") or 0.0)
        if arrec > 0.0:
            era_price = _historical_ticket_price(canonical_id, draw_date, ticket_price)
            bet_volumes.append(arrec / era_price)

    if matched_draws == 0:
        return None

    tier_prizes: dict[int, float] = {}
    for t_num, vals in sorted(tier_samples.items()):
        if vals:
            tier_prizes[t_num] = round(float(statistics.median(vals)), 2)

    jackpot_pool_estimate = (
        round(float(statistics.median(top_pools)), 2)
        if top_pools
        else float(tier_prizes.get(top_tier, 0.0))
    )
    if top_tier not in tier_prizes and jackpot_pool_estimate > 0.0:
        tier_prizes[top_tier] = jackpot_pool_estimate

    est_total_bets = round(float(statistics.median(bet_volumes)), 2) if bet_volumes else 0.0

    if canonical_id == "br/mega-sena" and special_only:
        label = "Mega da Virada (historical special draws)"
    elif special_only:
        label = f"{spec['name']} (historical special draws)"
    else:
        label = f"{spec['name']} (regular draws)"

    notes = (
        f"Derived from {matched_draws} historical draws in {path.name} "
        f"(median tier payouts; top pool = ganhadores * valorPremio when won)."
    )

    return DrawPrizeProfile(
        game_id=canonical_id,
        label=label,
        sample_size=matched_draws,
        is_special=special_only,
        tier_prizes=tier_prizes,
        jackpot_pool_estimate=jackpot_pool_estimate,
        estimated_total_bets=est_total_bets,
        notes=notes,
    )


def _historical_ticket_price(game_id: str, draw_date: Any, current_price: float) -> float:
    """Return historical base ticket price for era-accurate bet volume estimation."""
    if game_id != "br/mega-sena" or draw_date is None:
        return current_price
    if isinstance(draw_date, str):
        try:
            d = date.fromisoformat(draw_date[:10])
        except ValueError:
            return current_price
    elif hasattr(draw_date, "year") and hasattr(draw_date, "month") and hasattr(draw_date, "day"):
        d = date(draw_date.year, draw_date.month, draw_date.day)
    else:
        return current_price
    # Official Caixa Mega-Sena base bet price history (BRL)
    if d < date(2014, 5, 11):
        return 2.00
    if d < date(2015, 5, 24):
        return 2.50
    if d < date(2019, 11, 10):
        return 3.50
    if d < date(2023, 5, 3):
        return 4.50
    if d < date(2025, 7, 9):
        return 5.00
    return current_price


def get_reference_prize_profile(game_id: str, special_only: bool = False) -> Optional[DrawPrizeProfile]:
    """Return the statutory reference profile for a game (or synthesize a minimal profile)."""
    ref = _fallback_reference_profile(game_id, special_only=special_only)
    if ref is not None:
        return ref
    spec = resolve_game_spec(game_id)
    tiers = sorted(spec["prize_tiers"], reverse=True)
    return DrawPrizeProfile(
        game_id=spec["game_id"],
        label=f"{spec['name']} ({'special' if special_only else 'reference'})",
        sample_size=0,
        is_special=special_only,
        tier_prizes={tiers[0]: 0.0} if tiers else {},
        jackpot_pool_estimate=0.0,
        estimated_total_bets=30_000_000.0,
        notes="Minimal fallback profile constructed from DrawRules.",
    )


def _fallback_reference_profile(game_id: str, special_only: bool = False) -> Optional[DrawPrizeProfile]:
    spec = resolve_game_spec(game_id)
    cid = spec["game_id"]
    key = f"{cid}:special" if special_only and f"{cid}:special" in _STATUTORY_REFERENCE_PROFILES else cid
    ref = _STATUTORY_REFERENCE_PROFILES.get(key)
    if ref is None:
        return None
    return DrawPrizeProfile(
        game_id=cid,
        label=ref["label"],
        sample_size=0,
        is_special=special_only,
        tier_prizes=dict(ref["tier_prizes"]),
        jackpot_pool_estimate=float(ref["jackpot_pool_estimate"]),
        estimated_total_bets=float(ref["estimated_total_bets"]),
        notes="Analytical statutory reference profile (local DB lacked raw_json prize breakdown).",
    )


# ---------------------------------------------------------------------------
# Benchmarking & Cross-Game Comparison
# ---------------------------------------------------------------------------


def _default_structures_for_spec(spec: Mapping[str, Any]) -> list[tuple[int, int, int]]:
    pick = spec["pick_count"]
    max_p = spec["max_picks"]
    if spec["is_categorical"] or max_p <= pick:
        return [(1, pick, 1), (5, pick, 5), (10, pick, 10)]

    candidates = [
        (1, pick, 1),
        (1, min(max_p, pick + 2), 10),
        (1, min(max_p, pick + 4), 25),
        (1, min(max_p, pick + min(9, max_p - pick)), 50),
    ]
    seen: set[tuple[int, int, int]] = set()
    out: list[tuple[int, int, int]] = []
    for item in candidates:
        if item not in seen:
            seen.add(item)
            out.append(item)
    return out


def benchmark_structures(
    game_id: str,
    structures: Optional[Sequence[tuple[int, int, int]]] = None,
    fee_rates: Sequence[float] = (0.0, 0.15, 0.25, 0.35),
    prize_profile: Optional[DrawPrizeProfile] = None,
    special_draw: bool = False,
    db_path: Optional[Path] = None,
) -> list[dict[str, Any]]:
    """Benchmark representative bolão structures across service-fee tiers."""
    spec = resolve_game_spec(game_id)
    cid = spec["game_id"]

    profile = prize_profile
    if profile is None:
        profile = load_historical_prize_profile(cid, special_only=special_draw, db_path=db_path)
    if profile is None:
        profile = _fallback_reference_profile(cid, special_only=special_draw)

    chosen = list(structures) if structures is not None else _default_structures_for_spec(spec)
    rows: list[dict[str, Any]] = []

    for n_bets, n_numbers, total_quotas in chosen:
        combos_one = _combos_per_bet(spec, n_numbers, spec["bonus_pick"], 0, 0)
        face_total = combos_one * n_bets * spec["ticket_price"]
        face_per_quota = face_total / max(1, total_quotas)

        for fee_rate in fee_rates:
            service_fee = face_per_quota * float(fee_rate)
            quota = BolaoQuota(
                bolao_id=f"bench-{cid}-{n_bets}x{n_numbers}-q{total_quotas}-f{int(round(fee_rate * 100))}",
                game_id=cid,
                is_special_draw=special_draw,
                n_bets=n_bets,
                n_numbers=n_numbers,
                n_bonus=spec["bonus_pick"],
                total_quotas=total_quotas,
                available_quotas=total_quotas,
                quota_face_price=face_per_quota,
                quota_service_fee=service_fee,
                quota_total_price=face_per_quota + service_fee,
            )
            ev = evaluate_bolao(quota, prize_profile=profile)
            rows.append(
                {
                    "game_id": cid,
                    "game_name": spec["name"],
                    "is_special_draw": special_draw,
                    "structure": f"{n_bets}x{n_numbers} ({total_quotas} quotas)",
                    "n_bets": n_bets,
                    "n_numbers": n_numbers,
                    "total_quotas": total_quotas,
                    "fee_rate": float(fee_rate),
                    "total_combos": ev.total_combos,
                    "face_value": ev.face_value,
                    "quota_face_price": ev.quota_face_price,
                    "quota_total_price": ev.quota_total_price,
                    "efficiency": ev.efficiency,
                    "fee_drag_brl": ev.fee_drag_brl,
                    "p_jackpot_bolao": ev.p_jackpot_bolao,
                    "p_jackpot_quota": ev.p_jackpot_quota,
                    "p_any_prize_bolao": ev.p_any_prize_bolao,
                    "expected_payout_per_quota": ev.expected_payout_per_quota,
                    "net_ev_per_quota": ev.net_ev_per_quota,
                    "ev_roi_pct": ev.ev_roi_pct,
                    "direct_bet_roi_pct": ev.direct_bet_roi_pct,
                    "breakeven_jackpot": ev.breakeven_jackpot,
                    "opportunity_score": ev.opportunity_score,
                    "verdict": ev.verdict,
                    "cascade_multipliers": ev.cascade_multipliers,
                }
            )
    return rows


def compare_across_games(
    game_ids: Optional[Sequence[str]] = None,
    db_path: Optional[Path] = None,
) -> dict[str, Any]:
    """Compare Mega da Virada, regular Mega-Sena, and other games on EV, fee drag, and cascades."""
    targets = list(game_ids) if game_ids is not None else [
        "br/mega-sena",
        "br/lotofacil",
        "br/quina",
        "br/dupla-sena",
        "br/mais-milionaria",
    ]

    entries: list[dict[str, Any]] = []

    def _build_entry(gid: str, special_only: bool, entry_key: str) -> dict[str, Any]:
        spec = resolve_game_spec(gid)
        cid = spec["game_id"]
        hist = load_historical_prize_profile(cid, special_only=special_only, db_path=db_path)
        if hist is not None:
            profile = hist
            source = "historical_db"
        else:
            profile = _fallback_reference_profile(cid, special_only=special_only)
            source = "statutory_reference" if profile is not None else "none"

        pick = spec["pick_count"]
        unfold_n = min(spec["max_picks"], pick + 3) if spec["max_picks"] > pick else pick

        direct_q = BolaoQuota(
            bolao_id=f"cmp-direct-{entry_key}",
            game_id=cid,
            is_special_draw=special_only,
            n_bets=1,
            n_numbers=pick,
            n_bonus=spec["bonus_pick"],
            total_quotas=1,
            available_quotas=1,
            quota_face_price=spec["ticket_price"],
            quota_service_fee=0.0,
            quota_total_price=spec["ticket_price"],
        )
        direct_ev = evaluate_bolao(direct_q, prize_profile=profile)

        unfold_combos = _combos_per_bet(spec, unfold_n, spec["bonus_pick"], 0, 0)
        unfold_face = unfold_combos * spec["ticket_price"]
        quotas_n = 10
        face_q = unfold_face / quotas_n

        bolao_25 = evaluate_bolao(
            BolaoQuota(
                bolao_id=f"cmp-b25-{entry_key}",
                game_id=cid,
                is_special_draw=special_only,
                n_bets=1,
                n_numbers=unfold_n,
                n_bonus=spec["bonus_pick"],
                total_quotas=quotas_n,
                available_quotas=quotas_n,
                quota_face_price=face_q,
                quota_service_fee=face_q * 0.25,
                quota_total_price=face_q * 1.25,
            ),
            prize_profile=profile,
        )
        bolao_35 = evaluate_bolao(
            BolaoQuota(
                bolao_id=f"cmp-b35-{entry_key}",
                game_id=cid,
                is_special_draw=special_only,
                n_bets=1,
                n_numbers=unfold_n,
                n_bonus=spec["bonus_pick"],
                total_quotas=quotas_n,
                available_quotas=quotas_n,
                quota_face_price=face_q,
                quota_service_fee=face_q * 0.35,
                quota_total_price=face_q * 1.35,
            ),
            prize_profile=profile,
        )

        p_event_top = direct_ev.p_jackpot_bolao
        jackpot_odds = round(1.0 / p_event_top) if p_event_top > 0 else 0

        return {
            "entry_key": entry_key,
            "game_id": cid,
            "game_name": profile.label if profile else spec["name"],
            "is_special": special_only,
            "profile_source": source,
            "sample_size": profile.sample_size if profile else 0,
            "currency": spec["currency"],
            "ticket_price": spec["ticket_price"],
            "jackpot_odds": jackpot_odds,
            "jackpot_pool_estimate": profile.jackpot_pool_estimate if profile else 0.0,
            "estimated_total_bets": profile.estimated_total_bets if profile else 0.0,
            "direct_ev_roi_pct": direct_ev.ev_roi_pct,
            "bolao_25pct_fee_roi_pct": bolao_25.ev_roi_pct,
            "bolao_35pct_fee_roi_pct": bolao_35.ev_roi_pct,
            "fee_drag_35pct_brl": bolao_35.fee_drag_brl,
            "efficiency_25pct_fee": bolao_25.efficiency,
            "efficiency_35pct_fee": bolao_35.efficiency,
            "p_any_prize_single_bet": direct_ev.p_any_prize_bolao,
            "unfolded_example_n": unfold_n,
            "p_any_prize_unfolded_example": bolao_25.p_any_prize_bolao,
            "cascade_example": bolao_25.cascade_multipliers,
        }

    for gid in targets:
        cid = resolve_game_spec(gid)["game_id"]
        if cid == "br/mega-sena":
            entries.append(_build_entry(cid, special_only=True, entry_key="br/mega-sena:virada"))
            entries.append(_build_entry(cid, special_only=False, entry_key="br/mega-sena:regular"))
        else:
            entries.append(_build_entry(cid, special_only=False, entry_key=cid))

    with_roi = [e for e in entries if e["direct_ev_roi_pct"] is not None]
    with_any = [e for e in entries if e["p_any_prize_single_bet"] is not None]

    highlights: dict[str, Any] = {}
    if with_roi:
        best_ev = max(with_roi, key=lambda e: e["direct_ev_roi_pct"])
        highlights["highest_direct_ev_roi"] = {
            "entry_key": best_ev["entry_key"],
            "game_name": best_ev["game_name"],
            "direct_ev_roi_pct": best_ev["direct_ev_roi_pct"],
        }
    if with_any:
        best_any = max(with_any, key=lambda e: e["p_any_prize_single_bet"])
        highlights["highest_p_any_prize_single_bet"] = {
            "entry_key": best_any["entry_key"],
            "game_name": best_any["game_name"],
            "p_any_prize_single_bet": best_any["p_any_prize_single_bet"],
        }

    virada = next((e for e in entries if e["entry_key"] == "br/mega-sena:virada"), None)
    regular = next((e for e in entries if e["entry_key"] == "br/mega-sena:regular"), None)
    if virada and regular and virada["direct_ev_roi_pct"] is not None and regular["direct_ev_roi_pct"] is not None:
        highlights["virada_vs_regular_mega_sena"] = {
            "virada_direct_roi_pct": virada["direct_ev_roi_pct"],
            "regular_direct_roi_pct": regular["direct_ev_roi_pct"],
            "roi_delta_pct_pts": round(virada["direct_ev_roi_pct"] - regular["direct_ev_roi_pct"], 2),
            "virada_pool_estimate": virada["jackpot_pool_estimate"],
            "regular_pool_estimate": regular["jackpot_pool_estimate"],
        }

    return {"entries": entries, "highlights": highlights}
