"""
Odds Command ⚖️
==============
Displays mathematical odds for a specific lottery or compares every registered game.
"""

from __future__ import annotations

from typing import Annotated, Optional

import typer
from rich.console import Console
from rich.table import Table

from engine.cli.utils import get_adapter
from engine.adapters.registry import registry
from engine.i18n import t
from engine.odds.comparator import compare_lotteries

console = Console()

def odds(
    lottery: Annotated[Optional[str], typer.Argument(help="Lottery name (e.g. br/lotofacil)")] = None,
    compare: Annotated[bool, typer.Option("--compare", "-c", help="Compare all registered lotteries")] = False,
) -> None:
    """⚖️ View jackpot odds and compare game efficiency."""
    
    if compare:
        _run_comparison()
        return

    if not lottery:
        console.print(f"[red]{t('odds.err_lottery_required')}[/red]")
        raise typer.Exit(1)

    adapter = get_adapter(lottery)
    rules = adapter.rules
    
    console.rule(f"[bold cyan]{t('odds.rule_title', name=rules.name)}[/bold cyan]")
    
    table = Table(box=None)
    table.add_column(t("odds.col_tier"), style="bold yellow")
    table.add_column(t("odds.col_exact_prob"), justify="right")
    table.add_column(t("odds.col_one_in_x"), justify="right", style="bold green")
    
    display_tiers = sorted(rules.prize_tiers, reverse=True) if rules.prize_tiers else [
        min(rules.draw_count if rules.draw_count is not None else rules.pick_count, rules.pick_count)
    ]
    top_tier = max(display_tiers)
    if getattr(rules, "exact_zero_tier", False) and 0 not in display_tiers:
        display_tiers.append(0)

    for tier_val in display_tiers:
        p = rules.tier_probability(tier_val, is_top_tier=(tier_val == top_tier))
        odds_val = 1.0 / p if p > 0 else 0
        table.add_row(
            str(tier_val),
            f"{p:.8f}",
            f"{odds_val:,.0f}" if odds_val > 0 else "—"
        )
        
    console.print(table)
    console.print(f"\n  [dim]{t('odds.ticket_price', currency=rules.currency, price=rules.ticket_price)}[/dim]")


def _run_comparison() -> None:
    """Compare every registered game that has a working adapter.

    Deliberately uses get_adapter(g.id).rules, not GameDefinition.to_rules():
    the registry doesn't carry a game's odds table (to_rules() never sets
    DrawRules.odds), and compare_lotteries() skips anything with
    jackpot_odds == 0 — so building the comparison from to_rules() alone
    always produced an empty table. Adapter rules also model bonus-ball
    jackpot odds correctly (e.g. Powerball's 5-white + 1-red), which a
    generic comb(pool_size, pick_count) fallback could not.
    """
    all_games = registry.list_games(only_available=True)
    all_rules = []
    for g in all_games:
        try:
            all_rules.append(get_adapter(g.id).rules)
        except Exception:
            continue

    results = compare_lotteries(all_rules)
    
    table = Table(title=t("odds.compare_title"), box=None)
    table.add_column(t("odds.col_rank"), justify="right", style="dim")
    table.add_column(t("odds.col_lottery"), style="bold cyan")
    table.add_column(t("odds.col_jackpot_odds"), justify="right", style="bold green")
    table.add_column(t("odds.col_price"), justify="right")
    table.add_column(t("odds.col_efficiency"), justify="right", style="dim")
    
    for i, res in enumerate(results):
        table.add_row(
            str(i + 1),
            res.name,
            t("odds.one_in", odds=f"{res.jackpot_odds:,}"),
            f"{res.currency} {res.ticket_price:.2f}",
            f"{res.efficiency_score:.2f}"
        )

    console.print(table)

    # Jackpot-odds ranking is currency-independent (pure probability), but
    # Efficiency = log10(odds) / ticket_price divides by a raw currency amount —
    # comparable only *within* the same currency, not converted across them. No FX
    # rate is applied (this engine avoids fabricating precision it can't back —
    # see README "Honest defaults"), so make that explicit whenever the compared
    # set spans more than one currency instead of implying a single global scale.
    currencies = sorted({res.currency for res in results})
    note = f"\n[dim]{t('odds.efficiency_note')}[/dim]"
    if len(currencies) > 1:
        note += f"\n[dim]{t('odds.currency_note', currencies=', '.join(currencies))}[/dim]"
    console.print(note)
