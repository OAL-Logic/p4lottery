"""
Check Command ✅
==============
Ticket structural evaluator and validator.
"""

from __future__ import annotations

from typing import Annotated
from collections import Counter

import typer
from rich.console import Console
from rich.table import Table

from engine.cli.utils import get_adapter
from engine.i18n import t

console = Console()

def check(
    lottery: Annotated[str, typer.Argument(help="Lottery name [Required]")],
    numbers: Annotated[str, typer.Argument(help="Space or comma-separated numbers [Required]")],
    show_range: Annotated[bool, typer.Option("--range", "-r", help="Visualize sum in analytical distribution")] = False,
) -> None:
    """✅ Check a ticket's structural patterns against historical rules."""
    from engine.modules.sum_range import classify, most_probable_range
    from engine.modules import filters as f_mod
    from engine.modules.harmony import registry

    adapter = get_adapter(lottery)
    rules = adapter.rules
    nums = sorted([int(n) for n in numbers.replace(",", " ").split()])

    if not adapter.validate(nums):
        console.print(f"[red]{t('check.err_invalid_format', name=rules.name)}[/red]")
        return

    console.rule(f"[bold cyan]{t('check.audit_rule', nums=nums)}[/bold cyan]")
    
    table = Table(box=None)
    table.add_column(t("check.col_metric"), style="dim")
    table.add_column(t("check.col_value"), style="bold")
    table.add_column(t("check.col_status"))
    
    # 1. Sum Range
    lo, hi, mean, sigma = most_probable_range(rules)
    s_val = sum(nums)
    s_status = f"[green]{t('check.status_pass')}[/green]" if lo <= s_val <= hi else f"[red]{t('check.status_fail')}[/red]"
    table.add_row(t("check.metric_sum"), t("check.sum_val", s_val=s_val, mean=mean), s_status)
    
    # 2. Odd/Even (Parity)
    odds = [n for n in nums if n % 2 != 0]
    evens = [n for n in nums if n % 2 == 0]
    p_status = f"[green]{t('check.status_balanced')}[/green]" if abs(len(odds) - len(evens)) <= 2 else f"[yellow]{t('check.status_skewed')}[/yellow]"
    table.add_row(t("check.metric_odd_even"), f"{len(odds)}/{len(evens)}", p_status)

    # 3. High/Low
    mid = (rules.number_range[0] + rules.number_range[1]) / 2
    highs = [n for n in nums if n > mid]
    lows = [n for n in nums if n <= mid]
    hl_status = f"[green]{t('check.status_balanced')}[/green]" if abs(len(highs) - len(lows)) <= 2 else f"[yellow]{t('check.status_skewed')}[/yellow]"
    table.add_row(t("check.metric_high_low"), f"{len(highs)}/{len(lows)}", hl_status)

    # 4. Decades (Decade Groups)
    decades = Counter(n // 10 for n in nums)
    d_count = len(decades)
    d_status = f"[green]{t('check.status_well_spread')}[/green]" if d_count >= (3 if rules.pick_count <= 6 else 4) else f"[yellow]{t('check.status_clustered')}[/yellow]"
    table.add_row(t("check.metric_decades"), t("check.decades_val", count=d_count), d_status)

    # 5. Last Digits (Unit Different)
    units = {n % 10 for n in nums}
    u_status = f"[green]{t('check.status_unique')}[/green]" if len(units) >= (rules.pick_count - 2) else f"[yellow]{t('check.status_repeated')}[/yellow]"
    table.add_row(t("check.metric_last_digits"), t("check.digits_val", count=len(units)), u_status)

    # 6. Consecutive (Successive)
    succ = f_mod.get_successive_metrics(nums)
    c_status = f"[green]{t('check.status_normal')}[/green]" if succ["max_successive"] < 3 else f"[red]{t('check.status_clustered')}[/red]"
    table.add_row(t("check.metric_max_consec"), t("check.consec_val", count=succ['max_successive']), c_status)

    # 7. Advanced (AC, Root Sum)
    ac = f_mod.get_ac_value(nums)
    rs = f_mod.get_root_sum(nums)
    table.add_row(t("check.metric_ac"), str(ac), f"[green]{t('check.status_pass')}[/green]" if ac >= (rules.pick_count - 1) else f"[red]{t('check.status_low')}[/red]")
    table.add_row(t("check.metric_root_sum"), str(rs), "")
    
    console.print(table)

    # Final Structural Score (Heuristic)
    passed = sum(1 for status in [s_status, p_status, hl_status, d_status, u_status, c_status] if "green" in status)
    score = int((passed / 6) * 100)
    
    color = "green" if score >= 80 else "yellow" if score >= 50 else "red"
    console.print(f"\n[bold]{t('check.structural_score')}[/bold] [{color}]{score}/100[/{color}]")


def validate(
    lottery: Annotated[str, typer.Argument(help="Lottery name [Required]")],
    numbers: Annotated[str, typer.Argument(help="Numbers to validate [Required]")],
) -> None:
    """✔️ Quickly check if a set of numbers is valid for a given lottery's rules."""
    adapter = get_adapter(lottery)
    nums = [int(n) for n in numbers.replace(",", " ").split()]
    
    if adapter.validate(nums):
        console.print(f"[green]{t('check.valid_ticket')}[/green] {t('check.for_game', name=adapter.rules.name, nums=nums)}")
    else:
        console.print(f"[red]{t('check.invalid_ticket')}[/red] {t('check.invalid_for_game', name=adapter.rules.name)}")
        r = adapter.rules
        console.print(f"  {t('check.rules_hint', pick=r.pick_count, lo=r.number_range[0], hi=r.number_range[1])}")
