"""
Fractional Kelly Bankroll Allocation & Special Jackpot Arbitrage Module (Track R)
==================================================================================
Implements classical Kelly Criterion expected utility theory adapted to fat-tailed
lottery payout distributions and special non-accumulating jackpots.
Tier: scientific (ADR-0005).
"""

from __future__ import annotations

import math
import unicodedata
from dataclasses import dataclass
from typing import Any, Dict, Optional

from engine.adapters.registry import registry
from engine.modules.pricing import get_lottery_pricing
from engine.services.games import UnknownGameError, get_game_adapter

CURRENCY_SYMBOLS: Dict[str, str] = {
    "BRL": "R$",
    "USD": "$",
    "EUR": "€",
}

VALID_SUBSPACES: tuple[str, ...] = ("anti-popular", "uniform", "popular")
SUBSPACE_LABELS: Dict[str, str] = {
    "anti-popular": "Anti-Popular",
    "uniform": "Uniform",
    "popular": "Popular",
}


def _is_real_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _validate_subspace(subspace: str) -> str:
    if not isinstance(subspace, str):
        raise ValueError(f"subspace must be one of: {', '.join(VALID_SUBSPACES)}.")
    normalized = subspace.strip().lower()
    if normalized not in VALID_SUBSPACES:
        raise ValueError(
            f"Invalid subspace '{subspace}'. Must be one of: {', '.join(VALID_SUBSPACES)}."
        )
    return normalized


def _display_width(text: str) -> int:
    """Compute visible terminal cell width (accounting for wide glyphs and VS16 emoji)."""
    width = 0
    prev_width = 0
    for ch in text:
        if ch == "\ufe0f":
            # Variation Selector-16 promotes a 1-cell glyph (e.g. 🏛️) to a 2-cell emoji
            if prev_width == 1:
                width += 1
                prev_width = 2
            continue
        if unicodedata.combining(ch) or unicodedata.category(ch) in ("Mn", "Me", "Cf"):
            continue
        ch_width = 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
        width += ch_width
        prev_width = ch_width
    return width


@dataclass
class KellyResult:
    lottery: str
    jackpot: float
    bankroll: float
    ticket_cost: float
    probability: float
    net_odds: float
    expected_value: float
    full_kelly_f: float
    fractional_multiplier: float
    safe_fraction: float
    recommended_capital: float
    recommended_tickets: int
    solo_equity_multiplier: float
    verdict: str
    currency: str = "BRL"
    draws_per_event: int = 1
    subspace: str = "anti-popular"
    estimated_bets: float = 30_000_000.0
    secondary_jackpot: Optional[float] = None
    weighted_multi_draw: bool = False
    expected_prize_share: float = 1.0


def _resolve_ticket_cost(
    canonical_id: str,
    rules: Any,
    custom_ticket_cost: Optional[float],
) -> float:
    """Resolve single-ticket cost: explicit override -> pricing YAML -> DrawRules.ticket_price."""
    if custom_ticket_cost is not None:
        return float(custom_ticket_cost)

    pricing = get_lottery_pricing(canonical_id)
    if isinstance(pricing, dict):
        single_bet = pricing.get("single_bet")
        if isinstance(single_bet, dict):
            price = single_bet.get("price")
            if _is_real_number(price) and price > 0:
                return float(price)

    if rules is not None:
        rule_price = getattr(rules, "ticket_price", 0.0)
        if _is_real_number(rule_price) and rule_price > 0:
            return float(rule_price)

    raise ValueError(f"Could not resolve a positive ticket cost for '{canonical_id}'.")


def _subspace_collision_scale(subspace_norm: str) -> float:
    if subspace_norm == "anti-popular":
        # Anti-popular tickets exhibit 60-80% lower collision rate
        return 0.35
    if subspace_norm == "popular":
        # Birthday/arithmetic sequences exhibit heavy clustering
        return 2.5
    return 1.0


def compute_expected_prize_share(
    subspace: str = "anti-popular",
    estimated_bets: float = 30_000_000.0,
    p_win: float = 1.0 / 50_063_860.0,
) -> float:
    """
    Computes exact expected jackpot fraction E[1 / (1 + K)] = (1 - e^-lambda_adj) / lambda_adj
    where K ~ Poisson(lambda_adj) is the number of co-winners on the same ticket.
    Always lies in (0, 1] and strictly decreases as estimated_bets increases.
    """
    subspace_norm = _validate_subspace(subspace)
    if not _is_real_number(estimated_bets) or estimated_bets < 0:
        raise ValueError("estimated_bets must be a non-negative finite number.")
    if not _is_real_number(p_win) or p_win < 0 or p_win > 1.0:
        raise ValueError("p_win must be a finite number in [0, 1].")

    lam = float(estimated_bets) * float(p_win)
    if lam <= 0:
        return 1.0

    adj_lam = lam * _subspace_collision_scale(subspace_norm)
    return min(1.0, -math.expm1(-adj_lam) / adj_lam)


def compute_solo_equity_factor(
    subspace: str = "anti-popular",
    estimated_bets: float = 30_000_000.0,
    p_win: float = 1.0 / 50_063_860.0,
) -> float:
    """
    Computes relative solo-equity advantage of a subspace vs. uniform selection:
    E[share | subspace] / E[share | uniform].
    Diagnostic multiplier (not applied directly to jackpot above 100%).
    """
    subspace_norm = _validate_subspace(subspace)
    avg_share = compute_expected_prize_share(
        subspace=subspace_norm,
        estimated_bets=estimated_bets,
        p_win=p_win,
    )
    base_share = compute_expected_prize_share(
        subspace="uniform",
        estimated_bets=estimated_bets,
        p_win=p_win,
    )
    return max(0.5, min(5.0, avg_share / max(1e-12, base_share)))


def compute_fractional_kelly(
    lottery: str,
    jackpot: float,
    bankroll: float,
    fraction: float = 0.05,
    subspace: str = "anti-popular",
    custom_ticket_cost: Optional[float] = None,
    custom_p: Optional[float] = None,
    estimated_bets: float = 30_000_000.0,
    secondary_jackpot: Optional[float] = None,
) -> KellyResult:
    """
    Calculates constrained fractional Kelly bankroll allocation.
    Enforces safety ceiling fraction <= 0.10 to eliminate ruin risk in lottery tail regimes.
    """
    if not _is_real_number(jackpot) or jackpot <= 0:
        raise ValueError("jackpot must be a positive finite number.")
    if not _is_real_number(bankroll) or bankroll < 0:
        raise ValueError("bankroll must be a non-negative finite number.")
    if not _is_real_number(fraction) or fraction <= 0.0 or fraction > 1.0:
        raise ValueError("fraction must be a finite number in the interval (0, 1].")
    subspace_norm = _validate_subspace(subspace)
    if not _is_real_number(estimated_bets) or estimated_bets < 0:
        raise ValueError("estimated_bets must be a non-negative finite number.")
    if custom_ticket_cost is not None:
        if not _is_real_number(custom_ticket_cost) or custom_ticket_cost <= 0:
            raise ValueError("custom_ticket_cost must be a positive finite number.")
    if custom_p is not None:
        if not _is_real_number(custom_p) or custom_p <= 0.0 or custom_p > 1.0:
            raise ValueError("custom_p must be in the interval (0, 1].")
    if secondary_jackpot is not None:
        if not _is_real_number(secondary_jackpot) or secondary_jackpot < 0:
            raise ValueError("secondary_jackpot must be a non-negative finite number.")
        if custom_p is not None:
            raise ValueError("secondary_jackpot cannot be combined with custom_p.")

    game = registry.get_game(lottery)
    canonical_id = game.id if game is not None else lottery.lower().strip()
    rules = None

    if game is not None:
        try:
            adapter = get_game_adapter(game.id)
            rules = adapter.rules
        except UnknownGameError:
            if custom_p is None or custom_ticket_cost is None:
                raise
    elif custom_p is None or custom_ticket_cost is None:
        adapter = get_game_adapter(lottery)
        rules = adapter.rules

    if custom_p is None and rules is None:
        raise UnknownGameError(lottery, [g.id for g in registry.list_games(only_available=True)])

    if secondary_jackpot is not None:
        if rules is None or rules.draws_per_event <= 1:
            raise ValueError(
                "secondary_jackpot is only valid for multi-draw games (draws_per_event > 1)."
            )

    ticket_cost = _resolve_ticket_cost(canonical_id, rules, custom_ticket_cost)
    currency = rules.currency if rules is not None else "BRL"
    draws_per_event = 1 if custom_p is not None else (rules.draws_per_event if rules is not None else 1)

    rules_weights = getattr(rules, "draw_payout_weights", None) if rules is not None else None
    weighted_multi_draw = (
        custom_p is None
        and draws_per_event > 1
        and (secondary_jackpot is not None or rules_weights is not None)
    )

    if custom_p is not None:
        p = float(custom_p)
    elif weighted_multi_draw:
        p = rules.single_draw_top_prize_probability()
    else:
        p = rules.top_prize_probability()

    # Co-winner dilution: true expected jackpot fraction E[1/(1+K)] <= 1.0
    expected_share = compute_expected_prize_share(
        subspace=subspace_norm,
        estimated_bets=float(estimated_bets),
        p_win=p,
    )
    solo_mult = compute_solo_equity_factor(
        subspace=subspace_norm,
        estimated_bets=float(estimated_bets),
        p_win=p,
    )

    if weighted_multi_draw:
        if secondary_jackpot is not None:
            draw_prizes = [float(jackpot)] + [float(secondary_jackpot)] * (draws_per_event - 1)
        else:
            if len(rules_weights) != draws_per_event:
                raise ValueError(
                    f"draw_payout_weights length ({len(rules_weights)}) must match draws_per_event ({draws_per_event})."
                )
            if any(not _is_real_number(w) or w < 0 for w in rules_weights):
                raise ValueError("draw_payout_weights must contain non-negative finite numbers.")
            draw_prizes = [float(jackpot) * float(w) for w in rules_weights]
        combined_eff = sum(prize * expected_share for prize in draw_prizes)
    else:
        combined_eff = float(jackpot) * expected_share

    # Net odds b = (Effective Payout - Cost) / Cost
    b = max(0.0, (combined_eff - ticket_cost) / ticket_cost)
    q = 1.0 - p

    # Expected Value per ticket
    ev = (p * combined_eff) - ticket_cost
    safe_fraction_mult = max(0.001, min(0.10, float(fraction)))

    # Classical single-trial Kelly formula f* = (b*p - q) / b
    if b > 0 and (b * p - q) > 0:
        full_kelly = (b * p - q) / b
        verdict = "FAVORABLE (POSITIVE EV)"
        # Campaign / Portfolio Kelly for discrete tickets:
        # In a multi-ticket syndicate when EV > 0, bankroll fraction scales with relative edge
        # clamped to the user safety fraction limit (max 10% of bankroll)
        edge_ratio = max(0.0, ev / ticket_cost)
        safe_f = safe_fraction_mult * min(1.0, edge_ratio)
        recommended_capital = safe_f * float(bankroll)
        recommended_tickets = max(1, int(recommended_capital // ticket_cost)) if bankroll >= ticket_cost else 0
        actual_capital = recommended_tickets * ticket_cost
    else:
        full_kelly = 0.0
        verdict = "UNFAVORABLE (NEGATIVE EV — ZERO ALLOCATION)"
        safe_f = 0.0
        recommended_capital = 0.0
        recommended_tickets = 0
        actual_capital = 0.0

    return KellyResult(
        lottery=canonical_id,
        jackpot=float(jackpot),
        bankroll=float(bankroll),
        ticket_cost=ticket_cost,
        probability=p,
        net_odds=b,
        expected_value=ev,
        full_kelly_f=full_kelly,
        fractional_multiplier=safe_fraction_mult,
        safe_fraction=safe_f,
        recommended_capital=actual_capital,
        recommended_tickets=recommended_tickets,
        solo_equity_multiplier=round(solo_mult, 3),
        verdict=verdict,
        currency=currency,
        draws_per_event=draws_per_event,
        subspace=subspace_norm,
        estimated_bets=float(estimated_bets),
        secondary_jackpot=float(secondary_jackpot) if secondary_jackpot is not None else None,
        weighted_multi_draw=weighted_multi_draw,
        expected_prize_share=round(expected_share, 6),
    )


def format_kelly_report(res: KellyResult) -> str:
    """Renders a readable, dynamically aligned terminal ASCII box with Kelly analysis."""
    sym = CURRENCY_SYMBOLS.get(res.currency, res.currency)
    if res.probability > 0:
        p_str = f"1 in {round(1.0 / res.probability):,}"
        if res.draws_per_event > 1:
            if res.weighted_multi_draw:
                if res.secondary_jackpot is not None and res.secondary_jackpot > 0:
                    p_str = f"{p_str} (por sorteio, {res.draws_per_event}x)"
                else:
                    p_str = f"{p_str} (1º sorteio)"
            else:
                p_str = f"{p_str} ({res.draws_per_event}x)"
    else:
        p_str = "0"

    subspace_label = SUBSPACE_LABELS.get(res.subspace, res.subspace.title())
    full_kelly_pct = res.full_kelly_f * 100.0
    if 0.0 < full_kelly_pct < 0.0001:
        full_kelly_str = f"{full_kelly_pct:.2e}% da banca"
    else:
        full_kelly_str = f"{full_kelly_pct:.4f}% da banca"

    header_rows = [
        "🏛️  FRACTIONAL KELLY BANKROLL ALLOCATOR",
        "Track R · Scientific Decision Theory",
    ]

    section_1: list[tuple[str, str]] = [
        ("Jogo Analisado", res.lottery.upper()),
        ("Prêmio Estimado", f"{sym} {res.jackpot:,.2f}"),
    ]
    if res.secondary_jackpot is not None and res.secondary_jackpot > 0:
        section_1.append(("Prêmio 2º Sorteio", f"{sym} {res.secondary_jackpot:,.2f}"))
    section_1.extend([
        ("Banca Total", f"{sym} {res.bankroll:,.2f}"),
        ("Custo do Bilhete", f"{sym} {res.ticket_cost:,.2f}"),
        ("Probabilidade Topo", p_str),
        ("Fração Esperada Prêmio", f"{res.expected_prize_share * 100:.1f}% (rateio Poisson)"),
        ("Solo Equity Multiplier", f"{res.solo_equity_multiplier:.2f}x (Subespaço {subspace_label})"),
        ("Valor Esperado (EV)", f"{sym} {res.expected_value:+,.2f} por bilhete"),
    ])

    section_2: list[tuple[str, str]] = [
        ("Veredito EV", res.verdict),
        ("Kelly Pleno (f*)", full_kelly_str),
        ("Teto Fracionário", f"{res.fractional_multiplier * 100:.1f}% da banca (máx)"),
        ("Fração Segura (f_safe)", f"{res.safe_fraction * 100:.5f}% da banca"),
    ]

    section_3: list[tuple[str, str]] = [
        ("APORTE RECOMENDADO", f"{sym} {res.recommended_capital:,.2f}"),
        ("QUANTIDADE BILHETES", f"{res.recommended_tickets:,} apostas"),
    ]

    all_kv = section_1 + section_2 + section_3
    label_width = max(_display_width(label) for label, _ in all_kv)

    def _fmt_kv(items: list[tuple[str, str]]) -> list[str]:
        return [
            f"{label}{' ' * (label_width - _display_width(label))} : {value}"
            for label, value in items
        ]

    body_1 = _fmt_kv(section_1)
    body_2 = _fmt_kv(section_2)
    body_3 = _fmt_kv(section_3)

    all_rows = header_rows + body_1 + body_2 + body_3
    inner_width = max(56, max(_display_width(row) for row in all_rows) + 2)

    def _center(text: str) -> str:
        pad_total = max(0, inner_width - _display_width(text))
        left = pad_total // 2
        right = pad_total - left
        return f"│{' ' * left}{text}{' ' * right}│"

    def _left(text: str) -> str:
        content = f" {text}"
        pad = max(0, inner_width - _display_width(content))
        return f"│{content}{' ' * pad}│"

    top = f"┌{'─' * inner_width}┐"
    sep = f"├{'─' * inner_width}┤"
    bot = f"└{'─' * inner_width}┘"

    lines = [
        top,
        *(_center(r) for r in header_rows),
        sep,
        *(_left(r) for r in body_1),
        sep,
        *(_left(r) for r in body_2),
        sep,
        *(_left(r) for r in body_3),
        bot,
    ]
    return "\n".join(lines)
