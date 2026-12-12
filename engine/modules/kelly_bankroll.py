"""
Fractional Kelly Bankroll Allocation & Special Jackpot Arbitrage Module (Track R)
==================================================================================
Implements classical Kelly Criterion expected utility theory adapted to fat-tailed
lottery payout distributions and special non-accumulating jackpots.
Tier: scientific (ADR-0005).
"""

from __future__ import annotations

import math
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
            if isinstance(price, (int, float)) and math.isfinite(price) and price > 0:
                return float(price)

    if rules is not None:
        rule_price = getattr(rules, "ticket_price", 0.0)
        if isinstance(rule_price, (int, float)) and math.isfinite(rule_price) and rule_price > 0:
            return float(rule_price)

    raise ValueError(f"Could not resolve a positive ticket cost for '{canonical_id}'.")


def compute_solo_equity_factor(subspace: str = "anti-popular", estimated_bets: float = 30000000.0, p_win: float = 1.0 / 50063860.0) -> float:
    """
    Computes expected solo prize share factor based on Poisson co-winner modeling.
    For anti-popular subspace, human calendar clustering is minimized,
    yielding significantly higher solo equity than birthday-clustered tickets.
    """
    lam = estimated_bets * p_win
    if lam <= 0:
        return 1.0

    if subspace == "anti-popular":
        # Anti-popular tickets exhibit 60-80% lower collision rate
        adj_lam = max(0.05, lam * 0.35)
    elif subspace == "popular":
        # Birthday/arithmetic sequences exhibit heavy clustering
        adj_lam = lam * 2.5
    else:
        adj_lam = lam

    # E[1 / (1 + K)] where K ~ Poisson(lambda) is (1 - e^-lambda) / lambda
    # Prize multiplier relative to average co-winners
    avg_share = (1.0 - math.exp(-adj_lam)) / adj_lam
    base_share = (1.0 - math.exp(-lam)) / lam if lam > 0 else 1.0
    return max(0.5, min(5.0, avg_share / max(1e-6, base_share)))


def compute_fractional_kelly(
    lottery: str,
    jackpot: float,
    bankroll: float,
    fraction: float = 0.05,
    subspace: str = "anti-popular",
    custom_ticket_cost: Optional[float] = None,
    custom_p: Optional[float] = None,
) -> KellyResult:
    """
    Calculates constrained fractional Kelly bankroll allocation.
    Enforces safety ceiling fraction <= 0.10 to eliminate ruin risk in lottery tail regimes.
    """
    if custom_ticket_cost is not None:
        if not math.isfinite(custom_ticket_cost) or custom_ticket_cost <= 0:
            raise ValueError("custom_ticket_cost must be a positive finite number.")
    if custom_p is not None:
        if not math.isfinite(custom_p) or custom_p <= 0.0 or custom_p > 1.0:
            raise ValueError("custom_p must be in the interval (0, 1].")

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

    p = float(custom_p) if custom_p is not None else rules.top_prize_probability()
    ticket_cost = _resolve_ticket_cost(canonical_id, rules, custom_ticket_cost)
    currency = rules.currency if rules is not None else "BRL"
    draws_per_event = 1 if custom_p is not None else (rules.draws_per_event if rules is not None else 1)

    # Solo equity adjustment
    solo_mult = compute_solo_equity_factor(subspace=subspace, p_win=p)
    effective_jackpot = jackpot * solo_mult

    # Net odds b = (Effective Payout - Cost) / Cost
    b = max(0.0, (effective_jackpot - ticket_cost) / ticket_cost)
    q = 1.0 - p

    # Expected Value per ticket
    ev = (p * effective_jackpot) - ticket_cost

    # Classical single-trial Kelly formula f* = (b*p - q) / b
    if b > 0 and (b * p - q) > 0:
        full_kelly = (b * p - q) / b
        verdict = "FAVORABLE (POSITIVE EV)"
        # Campaign / Portfolio Kelly for discrete tickets:
        # In a multi-ticket syndicate when EV > 0, bankroll fraction scales with relative edge
        # clamped to the user safety fraction limit (max 10% of bankroll)
        edge_ratio = max(0.0, ev / ticket_cost)
        safe_fraction_mult = max(0.001, min(0.10, fraction))
        safe_f = safe_fraction_mult * min(1.0, edge_ratio)
        recommended_capital = safe_f * bankroll
        recommended_tickets = max(1, int(recommended_capital // ticket_cost)) if bankroll >= ticket_cost else 0
        actual_capital = recommended_tickets * ticket_cost
    else:
        full_kelly = 0.0
        verdict = "UNFAVORABLE (NEGATIVE EV — ZERO ALLOCATION)"
        safe_fraction_mult = max(0.001, min(0.10, fraction))
        safe_f = 0.0
        recommended_capital = 0.0
        recommended_tickets = 0
        actual_capital = 0.0

    return KellyResult(
        lottery=canonical_id,
        jackpot=jackpot,
        bankroll=bankroll,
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
    )


def format_kelly_report(res: KellyResult) -> str:
    """Renders a readable terminal ASCII box with Kelly analysis."""
    sym = CURRENCY_SYMBOLS.get(res.currency, res.currency)
    if res.probability > 0:
        p_str = f"1 in {round(1.0 / res.probability):,}"
        if res.draws_per_event > 1:
            p_str = f"{p_str} ({res.draws_per_event}x)"
    else:
        p_str = "0"
    lines = [
        "┌────────────────────────────────────────────────────────┐",
        "│       🏛️  FRACTIONAL KELLY BANKROLL ALLOCATOR          │",
        "│       Track R · Scientific Decision Theory             │",
        "├────────────────────────────────────────────────────────┤",
        f"│ Jogo Analisado       : {res.lottery.upper():<32}│",
        f"│ Prêmio Estimado      : {sym} {res.jackpot:,.2f}".ljust(57) + "│",
        f"│ Banca Total          : {sym} {res.bankroll:,.2f}".ljust(57) + "│",
        f"│ Custo do Bilhete     : {sym} {res.ticket_cost:,.2f}".ljust(57) + "│",
        f"│ Probabilidade Topo   : {p_str:<32}│",
        f"│ Solo Equity Multipler: {res.solo_equity_multiplier:.2f}x (Subespaço Anti-Popular)   │",
        f"│ Valor Esperado (EV)  : {sym} {res.expected_value:+,.2f} por bilhete".ljust(57) + "│",
        "├────────────────────────────────────────────────────────┤",
        f"│ Veredito EV          : {res.verdict:<32}│",
        f"│ Kelly Pleno (f*)     : {res.full_kelly_f * 100:.4f}% da banca".ljust(57) + "│",
        f"│ Trava Fracionária    : {res.fractional_multiplier * 100:.1f}% do Kelly Pleno           │",
        f"│ Fração Segura (f_safe: {res.safe_fraction * 100:.5f}% da banca".ljust(57) + "│",
        "├────────────────────────────────────────────────────────┤",
        f"│ APORTE RECOMENDADO   : {sym} {res.recommended_capital:,.2f}".ljust(57) + "│",
        f"│ QUANTIDADE BILHETES  : {res.recommended_tickets:,} apostas".ljust(57) + "│",
        "└────────────────────────────────────────────────────────┘",
    ]
    return "\n".join(lines)
