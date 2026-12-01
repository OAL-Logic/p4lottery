"""
Cycle Command 🚲
================
Show the current number cycle of a lottery and what it means for a Teimosinha.

A cycle closes when every number of the pool has appeared at least once. The
command reports:

  • Cycle history   completed cycles, mean / median / min / max length
  • Current cycle   length so far, progress, missing numbers
  • Teimosinha      exact chance that the cycle closes within W draws
  • Evidence        optional walk-forward null check (--evidence)

The command is descriptive. Draws are independent, so the cycle does not change
the chance of any number in the next draw.

Example
-------
  lottery cycle br/mega-sena --draws 12
  lottery cycle br/lotofacil --draws 24 --evidence
"""

from __future__ import annotations

import statistics
from typing import Annotated

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from engine.cli.utils import get_adapter
from engine.modules import harmony
from engine.modules.cycle import (
    cycle_close_probability,
    cycle_state,
    missing_hit_evidence,
    rank_cycle_tickets,
)

console = Console()

_Z_CRITICAL = 1.96   # two-sided 95 % threshold for a single test


def _fmt_pct(prob: float) -> str:
    """Format a probability as a percentage without rounding up to a false 100 %."""
    pct = prob * 100
    if pct > 99.99:
        return ">99.99%"
    if 0 < pct < 0.01:
        return "<0.01%"
    return f"{pct:.2f}%"


def _fmt_numbers(numbers: list[int], width: int) -> str:
    return " ".join(f"{n:0{width}d}" for n in numbers) if numbers else "none"


def cycle(
    lottery: Annotated[str, typer.Argument(help="Lottery slug (e.g. br/mega-sena, br/lotofacil)")],
    draws: Annotated[int, typer.Option("--draws", "-T", help="Teimosinha window in draws (e.g. 12 or 24)", min=1)] = 12,
    evidence: Annotated[bool, typer.Option("--evidence", help="Run the walk-forward null check on missing numbers")] = False,
    warmup: Annotated[int, typer.Option("--warmup", help="Draws skipped before the evidence check", min=0)] = 200,
    ticket: Annotated[bool, typer.Option("--ticket", help="Build cycle tickets that pass the structural filters")] = False,
    filters: Annotated[str, typer.Option("--filters", help="Comma-separated harmony filters, or 'balanced'")] = "balanced,birthday_bias,quadrant_balance",
    top: Annotated[int, typer.Option("--top", "-N", help="Tickets to show with --ticket", min=1)] = 3,
) -> None:
    """🚲 Current number cycle, missing numbers and Teimosinha closing odds."""
    adapter = get_adapter(lottery)
    rules = adapter.rules
    df = adapter.fetch()
    lo, hi = rules.number_range
    pool = list(range(lo, hi + 1))
    pool_size = len(pool)
    k = rules.pick_count
    width = len(str(hi))

    draw_lists = [list(row) for row in df["numbers"]]
    state = cycle_state(draw_lists, pool)
    lengths = state.completed_lengths
    n_missing = len(state.missing)
    progress = (pool_size - n_missing) / pool_size

    if lengths:
        history = (
            f"Completed cycles: {len(lengths)}   "
            f"mean {statistics.mean(lengths):.2f}   median {statistics.median(lengths):g}   "
            f"min {min(lengths)}   max {max(lengths)}   sd {statistics.pstdev(lengths):.2f}"
        )
    else:
        history = "Completed cycles: 0"

    console.print(Panel(
        f"[bold]{rules.name}[/bold]  pool {lo}-{hi} ({pool_size})  pick {k}  N = {len(draw_lists)} draws\n"
        f"{history}\n"
        f"Current cycle: {state.current_length} draws, {progress * 100:.1f}% complete "
        f"({pool_size - n_missing}/{pool_size} numbers seen)\n"
        f"[bold]Missing numbers ({n_missing}):[/bold] [cyan]{_fmt_numbers(state.missing, width)}[/cyan]",
        title="🚲 CYCLE", border_style="cyan",
    ))

    if state.missing:
        table = Table(title="Missing numbers, most overdue first", header_style="bold cyan")
        table.add_column("Number", justify="right")
        table.add_column("Draws since last hit", justify="right")
        for n in sorted(state.missing, key=lambda x: (-state.draws_since[x], x)):
            table.add_row(f"{n:0{width}d}", str(state.draws_since[n]))
        console.print(table)

    p_close = cycle_close_probability(n_missing, k, pool_size, draws)
    p_each = 1 - (1 - k / pool_size) ** draws
    closures = f"{draws / statistics.mean(lengths):.1f}" if lengths else "n/a"
    console.print(Panel(
        f"Window: {draws} draws\n"
        f"Chance that the cycle closes inside the window (exact): [bold]{_fmt_pct(p_close)}[/bold]\n"
        f"Expected cycle closures inside the window (window / mean length): {closures}\n"
        f"Chance that one given missing number appears at least once: {_fmt_pct(p_each)}\n"
        f"Chance per draw for any single number: {k / pool_size * 100:.2f}% "
        f"(k/P, the same for every number)",
        title=f"🍀🔁 Teimosinha window ({draws} draws)", border_style="green",
    ))

    if evidence:
        try:
            ev = missing_hit_evidence(draw_lists, pool, k, warmup=warmup)
        except ValueError as exc:
            console.print(f"[yellow]Evidence check skipped: {exc}[/yellow]")
        else:
            verdict = (
                f"|z| >= {_Z_CRITICAL}: investigate (one test; correct for multiple comparisons)"
                if abs(ev.z) >= _Z_CRITICAL
                else f"|z| < {_Z_CRITICAL}: NO EDGE detected"
            )
            console.print(Panel(
                f"Draws tested (N): {ev.n_draws}   mean missing per draw: {ev.mean_missing:.1f}\n"
                f"Share of missing numbers drawn next: observed {ev.observed * 100:.2f}%   "
                f"expected k/P {ev.expected * 100:.2f}%\n"
                f"z = {ev.z:+.2f}   {verdict}",
                title="🔬 Walk-forward evidence", border_style="magenta",
            ))

    if ticket:
        active = [f.strip() for f in filters.split(",") if f.strip()]
        expanded: list[str] = []
        for name in active:
            expanded += ["sum_range", "parity", "breadth"] if name == "balanced" else [name]
        found = rank_cycle_tickets(
            state, pool, k, draw_lists,
            validate=lambda t: harmony.registry.validate(t, rules, expanded, None),
            top=top,
        )
        if not found:
            console.print("[yellow]No ticket passed the filters. Relax --filters.[/yellow]")
        else:
            tbl = Table(
                title=f"Cycle tickets (filters: {', '.join(expanded)})", header_style="bold green",
            )
            tbl.add_column("#", justify="right")
            tbl.add_column("Numbers", style="bold green")
            tbl.add_column("Sum", justify="right")
            tbl.add_column("Odd/Even", justify="right")
            tbl.add_column("Overdue sum", justify="right")
            for i, t in enumerate(found, 1):
                tbl.add_row(
                    str(i), _fmt_numbers(t.numbers, width), str(t.total),
                    f"{t.odd_count}/{len(t.numbers) - t.odd_count}", str(t.overdue_sum),
                )
            console.print(tbl)

    console.print(
        "[dim]The cycle describes history. It does not change the chance of any number "
        "in the next draw. Every ticket of the same size has the same win probability.[/dim]"
    )
