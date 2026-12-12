"""
Management Commands 🛠️
======================
Administrative, secondary analytical, and strategy optimization commands.
"""

from __future__ import annotations

import json
import math
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Annotated, Optional, Any

import typer
import pandas as pd
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, MofNCompleteColumn

from engine.cli.utils import get_adapter, print_command_summary
from engine.i18n import t
from engine.strategies import get_strategy, list_strategies

console = Console()

# ── Historical Data ──────────────────────────────────────────────────────────

def history(
    lottery: Annotated[str, typer.Argument(help="Lottery name")],
    limit: Annotated[int, typer.Option("--limit", "-L", help="Number of draws to show")] = 10,
) -> None:
    """📅 Chronological Draw Navigator — browse previous results."""
    adapter = get_adapter(lottery)
    df = adapter.fetch().tail(limit)
    
    table = Table(title=t("management.history_title", name=adapter.rules.name), box=None)
    table.add_column(t("management.col_draw_id"), justify="right", style="cyan")
    table.add_column(t("management.col_date"), style="dim")
    table.add_column(t("management.col_winning_numbers"), style="bold green")
    table.add_column(t("management.col_sum"), justify="right")
    
    for _, row in df.iterrows():
        table.add_row(
            str(row["draw_id"]),
            str(row["date"])[:10],
            str(sorted(row["numbers"])),
            str(sum(row["numbers"]))
        )
    console.print(table)


def audit_data(
    lottery: Annotated[str, typer.Argument(help="Lottery name")],
) -> None:
    """🔍 Audit the integrity of cached data for a lottery."""
    adapter = get_adapter(lottery)
    df = adapter.fetch()
    
    console.rule(f"[bold cyan]{t('management.audit_rule', name=adapter.rules.name)}[/bold cyan]")
    
    # Continuity check
    ids = df["draw_id"].sort_values()
    diffs = ids.diff().dropna()
    gaps = diffs[diffs != 1]
    if gaps.empty:
        console.print(f"  [green]✓[/green] {t('management.audit_continuity_ok', count=len(df))}")
    else:
        console.print(f"  [red]✗[/red] {t('management.audit_continuity_gaps', count=len(gaps))}")
        
    # Anomaly Dashboard
    from engine.modules import frequency
    f_res = frequency.analyze(df, adapter.rules)
    console.print(f"\n  {t('management.audit_anomaly_title')}")
    console.print(f"    - {t('management.audit_global_freq', chi2=f_res.chi2_statistic, p=f_res.chi2_p_value)}")
    
    # Atmospheric Physics Layer
    console.print(f"\n  [bold dim]{t('management.audit_physics_title')}[/bold dim]")
    try:
        from engine.strategies.fun.weather import WeatherStrategy
        country = "br" if "br" in lottery else "us"
        w_strat = WeatherStrategy(country_hint=country)
        w_data = w_strat._fetch_upcoming_weather()
        p = w_data.get("surface_pressure_mean")
        t_val = w_data.get("temperature_2m_mean")
        if p and t_val is not None:
            n_idx = 77.6 * (p / (t_val + 273.15))
            state_lbl = t("management.audit_charge_high") if n_idx > 300 else t("management.audit_charge_low")
            console.print(f"    - {t('management.audit_refractive_ok', n_idx=n_idx, state=state_lbl)}")
        else:
            console.print(f"    - {t('management.audit_weather_unavail')}")
    except Exception as e:
        console.print(f"    - {t('management.audit_physics_err', error=e)}")


def export(
    lottery: Annotated[str, typer.Argument(help="Lottery name")],
    format:  Annotated[str, typer.Option("--format", "-f", help="json | csv")] = "json",
    output:  Annotated[Optional[str], typer.Option("--output", "-o", help="Output filename")] = None,
    console_out: Annotated[bool, typer.Option("--console", "-c", help="Print output to console instead of file")] = False,
) -> None:
    """📤 Export draw history to JSON or CSV."""
    adapter = get_adapter(lottery)
    df = adapter.fetch()
    
    if console_out:
        if format == "json":
            print(df.to_json(orient="records", date_format="iso", indent=2))
        elif format == "csv":
            print(df.to_csv(index=False))
        return

    filename = output or f"export_{lottery.replace('/', '_')}.{format}"
    if format == "json":
        df.to_json(filename, orient="records", date_format="iso", indent=2)
    elif format == "csv":
        df.to_csv(filename, index=False)
        
    console.print(f"[green]✓[/green] {t('management.export_done', count=len(df), filename=filename)}")


# ── Betting & Simulation ─────────────────────────────────────────────────────

def compare_bets(
    lottery: Annotated[str, typer.Argument(help="Lottery name")],
    numbers: Annotated[str, typer.Argument(help="Space or comma-separated numbers")],
    limit:   Annotated[int, typer.Option("--limit", "-L", help="Check against last N draws")] = 100,
) -> None:
    """⚖️ Compare your set of numbers against historical draws."""
    adapter = get_adapter(lottery)
    df = adapter.fetch().tail(limit)
    my_nums = set(int(n) for n in numbers.replace(",", " ").split())
    
    table = Table(title=t("management.compare_title", nums=sorted(list(my_nums))))
    table.add_column(t("management.col_draw_id"), justify="right")
    table.add_column(t("management.col_date"))
    table.add_column(t("management.col_matches"), justify="center", style="bold yellow")
    
    hits = {i: 0 for i in range(len(my_nums) + 1)}
    
    for _, row in df.iterrows():
        matches = len(my_nums & set(row["numbers"]))
        hits[matches] += 1
        if matches >= 3:
            table.add_row(str(row["draw_id"]), str(row["date"])[:10], t("management.hits_cell", matches=matches))
            
    console.print(table)
    console.print(f"\n[bold]{t('management.summary_title')}[/bold]")
    for m in sorted(hits.keys(), reverse=True):
        if hits[m] > 0 or m >= 3:
            console.print(f"  {t('management.match_row', m=m, count=hits[m])}")


def simulate(
    lottery: Annotated[str, typer.Argument(help="Lottery name")],
    numbers: Annotated[str, typer.Argument(help="Space or comma-separated numbers")],
    range_str: Annotated[str, typer.Option("--range", "-r", help="Draw ID range (e.g. 1000-2000) or 'all'")] = "all",
) -> None:
    """🎮 Run a high-fidelity historical simulation of a specific ticket."""
    adapter = get_adapter(lottery)
    df = adapter.fetch()
    my_nums = set(int(n) for n in numbers.replace(",", " ").split())
    
    if range_str != "all":
        start, end = map(int, range_str.split("-"))
        df = df[(df["draw_id"] >= start) & (df["draw_id"] <= end)]
        
    console.rule(f"[bold cyan]{t('management.sim_rule', name=adapter.rules.name)}[/bold cyan]")
    console.print(f"  [dim]{t('management.sim_numbers', nums=sorted(list(my_nums)))}[/dim]")
    console.print(f"  [dim]{t('management.sim_window', count=len(df))}[/dim]\n")
    
    hits = Counter()
    for _, row in df.iterrows():
        matches = len(my_nums & set(row["numbers"]))
        hits[matches] += 1
        
    table = Table(title=t("management.sim_table_title"), box=None)
    table.add_column(t("management.col_tier"), style="bold")
    table.add_column(t("management.col_frequency"), justify="right")
    table.add_column(t("management.col_chart"), width=40)
    
    max_h = max(hits.values()) if hits else 1
    for m in sorted(hits.keys(), reverse=True):
        if m < 2: continue
        bar = int((hits[m] / max_h) * 35)
        color = "green" if m >= adapter.rules.pick_count - 2 else "yellow"
        table.add_row(t("management.tier_match", m=m), str(hits[m]), f"[{color}]{'█' * bar}[/{color}]")
        
    console.print(table)


def _format_budget_wheel_output(result: Any, ctx: Any, rules: Any) -> None:
    """Render Rich tables for budget-constrained Dual-Core wheel results."""
    from rich.box import ROUNDED
    from rich.panel import Panel

    astro = ctx.astronomy
    phase_names = [
        t("management.moon_new"),
        t("management.moon_first_q"),
        t("management.moon_full"),
        t("management.moon_last_q"),
    ]
    phase_idx = int((astro.lunar_phase + 0.125) % 1.0 / 0.25)
    phase_name = phase_names[phase_idx]

    info = (
        f"[bold cyan]{t('management.ctx_target_date')}[/bold cyan]            {astro.target_time.strftime('%Y-%m-%d %H:%M:%S %Z')}\n"
        f"[bold cyan]{t('management.ctx_lunar_phase')}[/bold cyan]    {astro.lunar_phase:.4f} ({phase_name}, {t('management.ctx_illumination')} {astro.lunar_illumination * 100:.1f}%)\n"
        f"[bold cyan]{t('management.ctx_solar_decl')}[/bold cyan]      {astro.solar_declination_deg:+.2f}° ({t('management.ctx_day_of_year')} {astro.day_of_year}/365)\n"
        f"[bold cyan]{t('management.ctx_seasonal_harmonics')}[/bold cyan]     sin={astro.solar_harmonic_sin:+.4f}, cos={astro.solar_harmonic_cos:+.4f}\n"
        f"[bold cyan]{t('management.ctx_det_mapping')}[/bold cyan]  {t('management.ctx_det_mapping_val')}"
    )
    console.print(Panel(info, title=t("omni.context_title"), border_style="cyan"))

    has_recurrence = any(tkt.recurrence_count is not None for tkt in result.tickets)
    has_bonus = any(bool(tkt.bonus) for tkt in result.tickets)

    tkt_table = Table(
        title=t("omni.table_tickets_title", game=rules.name.upper()),
        box=ROUNDED,
        show_header=True,
        header_style="bold cyan",
    )
    tkt_table.add_column(t("management.col_tkt_num"), justify="center", style="bold yellow")
    tkt_table.add_column(t("management.col_numbers"), justify="left", style="bold green")
    if has_bonus:
        tkt_table.add_column(t("common.bonus"), justify="center", style="bold magenta")
    tkt_table.add_column(t("management.col_evens_odds"), justify="center")
    tkt_table.add_column(t("management.col_sum"), justify="center")
    tkt_table.add_column(t("management.col_mean_score"), justify="right", style="cyan")
    if has_recurrence:
        tkt_table.add_column(t("management.col_recurrence"), justify="center", style="magenta")

    for tkt in result.tickets:
        nums_str = " ".join(f"{n:02d}" for n in tkt.numbers)
        parity_str = f"{tkt.even_count}E / {tkt.odd_count}O"
        row_cells = [f"#{tkt.ticket_id:02d}", nums_str]
        if has_bonus:
            row_cells.append(" ".join(f"{b:02d}" for b in tkt.bonus))
        row_cells.extend([parity_str, str(tkt.total_sum), f"{tkt.mean_score:.4f}"])
        if has_recurrence:
            rec_str = f"{tkt.recurrence_count} / {rules.pick_count}" if tkt.recurrence_count is not None else "—"
            row_cells.append(rec_str)
        tkt_table.add_row(*row_cells)

    console.print(tkt_table)

    audit = result.audit
    cur = audit.currency
    audit_table = Table(
        title=t("omni.audit_title"),
        box=ROUNDED,
        show_header=True,
        header_style="bold magenta",
    )
    audit_table.add_column(t("management.col_metric"), style="bold white")
    audit_table.add_column(t("management.col_value"), style="cyan")

    audit_table.add_row(t("omni.metric_game"), rules.name)
    audit_table.add_row(t("omni.metric_strategy"), audit.reduction_strategy_used)
    audit_table.add_row(t("omni.metric_pool_v"), t("management.numbers_count", count=audit.total_pool_v))
    audit_table.add_row(t("omni.metric_ticket_k"), t("management.numbers_count", count=audit.ticket_size_k))
    audit_table.add_row(t("omni.metric_guarantee_t"), t("management.match_t_of_m", t=audit.guarantee_t, m=audit.drawn_m))
    audit_table.add_row(t("omni.metric_subsets_total"), f"{audit.total_subsets_to_cover:,}")
    audit_table.add_row(t("omni.metric_subsets_covered"), f"{audit.subsets_covered:,}")
    cov_style = "bold green" if audit.coverage_percentage >= 99.9 else "bold yellow"
    audit_table.add_row(t("omni.metric_coverage_pct"), f"[{cov_style}]{audit.coverage_percentage:.2f}%[/{cov_style}]")
    audit_table.add_row(t("omni.metric_guarantee_100"), t("management.yes") if audit.is_100_percent_guarantee else t("management.no_partial"))
    audit_table.add_row(t("omni.metric_tickets_gen"), t("management.tickets_count", count=audit.tickets_generated))
    audit_table.add_row(t("omni.metric_ticket_cost"), f"{cur} {audit.ticket_cost:.2f}")
    audit_table.add_row(t("omni.metric_spend_total"), f"{cur} {audit.total_cost:.2f}")
    audit_table.add_row(t("omni.metric_budget_allocated"), f"{cur} {audit.total_budget:.2f}")
    audit_table.add_row(t("omni.metric_budget_headroom"), f"{cur} {audit.total_budget - audit.total_cost:.2f}")
    audit_table.add_row(t("omni.metric_active_pool"), " ".join(f"{n:02d}" for n in audit.pool_numbers))
    console.print(audit_table)


def _export_budget_wheel_json(result: Any, path: Path, ctx: Any) -> None:
    """Export budget-constrained wheel execution result and audit metadata to JSON."""
    from datetime import datetime
    data = {
        "generator": "p4lottery",
        "generated_at": datetime.now().isoformat(),
        "target_context": {
            "iso_timestamp": ctx.astronomy.iso_timestamp,
            "lunar_phase": ctx.astronomy.lunar_phase,
            "lunar_illumination": ctx.astronomy.lunar_illumination,
            "solar_declination_deg": ctx.astronomy.solar_declination_deg,
            "day_of_year": ctx.astronomy.day_of_year,
        },
        "audit": {
            "game": result.audit.game,
            "currency": result.audit.currency,
            "reduction_strategy": result.audit.reduction_strategy_used,
            "total_pool_v": result.audit.total_pool_v,
            "ticket_size_k": result.audit.ticket_size_k,
            "guarantee_t": result.audit.guarantee_t,
            "subsets_covered": result.audit.subsets_covered,
            "total_subsets": result.audit.total_subsets_to_cover,
            "coverage_percentage": result.audit.coverage_percentage,
            "is_100_percent_guarantee": result.audit.is_100_percent_guarantee,
            "tickets_generated": result.audit.tickets_generated,
            "ticket_cost": result.audit.ticket_cost,
            "total_cost": result.audit.total_cost,
            "total_budget": result.audit.total_budget,
            "pool_numbers": result.audit.pool_numbers,
        },
        "candidate_scores": result.candidate_scores,
        "tickets": [
            {
                "ticket_id": t.ticket_id,
                "numbers": t.numbers,
                "bonus": t.bonus,
                "even_count": t.even_count,
                "odd_count": t.odd_count,
                "total_sum": t.total_sum,
                "mean_score": t.mean_score,
                "recurrence_count": t.recurrence_count,
            }
            for t in result.tickets
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def wheel(
    lottery: Annotated[str, typer.Argument(help="Lottery name [Required]")],
    pool: Annotated[Optional[str], typer.Option("--pool", "-p", help="Space/comma-separated list of numbers to wheel")] = None,
    mode: Annotated[str, typer.Option("--mode", "-m", help="Wheel type: full | key | abbreviated | budget")] = "full",
    keys: Annotated[Optional[str], typer.Option("--keys", "-k", help="Numbers that MUST appear in every ticket (for key mode)")] = None,
    guarantee: Annotated[Optional[int], typer.Option("--guarantee", "-g", "-t", help="Match guarantee (e.g. 4 for '4 if 6')")] = None,
    test: Annotated[Optional[str], typer.Option("--test", help="Evaluate wheel against these winning numbers")] = None,
    preset: Annotated[Optional[str], typer.Option("--preset", help="Use a predefined number pool (e.g. 'hot-10', 'overdue-12', 'dual-core')")] = None,
    budget: Annotated[Optional[float], typer.Option("--budget", "-b", help="Total financial budget for budget-constrained wheeling")] = None,
    reduction_strategy: Annotated[str, typer.Option("--reduction-strategy", "-r", help="Budget reduction mode: reduce-coverage | reduce-pool")] = "reduce-coverage",
    pool_size: Annotated[Optional[int], typer.Option("--pool-size", "-v", help="Candidate pool size v when auto-scoring pool")] = None,
    target_date: Annotated[Optional[str], typer.Option("--target-date", "-d", help="Target draw ISO date/datetime for Dual-Core contextual scoring")] = None,
    annealing: Annotated[bool, typer.Option("--annealing", help="Apply Simulated Annealing meta-heuristic to prune and refine covering tickets")] = False,
    export_json_path: Annotated[Optional[str], typer.Option("--export", "-o", help="Export generated wheel combinations and coverage audit to a JSON file")] = None,
) -> None:
    """🎡 Generate combinatorial wheels for a pool of numbers."""
    from engine.wheels import (
        WheelEngine,
        evaluate_prizes,
        generate_abbreviated_wheel,
        generate_full_wheel,
        generate_key_wheel,
    )

    adapter = get_adapter(lottery)
    rules = adapter.rules

    use_budget_engine = (
        budget is not None
        or mode == "budget"
        or preset == "dual-core"
        or pool_size is not None
        or export_json_path is not None
        or annealing
    )

    if use_budget_engine:
        from engine.modules.dual_core import ContextEngine, DualCoreScorer, StatisticalPipeline
        from engine.modules.storage import storage

        df = adapter.fetch()
        ctx_engine = ContextEngine(target_iso=target_date)
        s_ctx = ctx_engine.generate_context_scores(rules)
        pipeline = StatisticalPipeline(history=df, rules=rules)
        s_stat = pipeline.compute_stat_scores()
        composite_scores = DualCoreScorer(stat_scores=s_stat, ctx_scores=s_ctx).compute_composite_scores()

        explicit_pool = sorted(dict.fromkeys(int(n) for n in pool.replace(",", " ").split())) if pool else None
        effective_budget = budget if budget is not None else float(rules.ticket_price * 10)

        wheel_engine = WheelEngine(rules=rules, cache=storage)
        try:
            result = wheel_engine.generate_wheel(
                scores=composite_scores,
                budget=effective_budget,
                pool_size=pool_size,
                pool_numbers=explicit_pool,
                guarantee_t=guarantee,
                reduction_strategy=reduction_strategy,
                last_draw=pipeline.last_draw,
                annealing=annealing,
            )
        except ValueError as exc:
            console.print(f"[bold red]✗ {exc}[/bold red]")
            raise typer.Exit(1)

        _format_budget_wheel_output(result, ctx_engine, rules)

        if export_json_path:
            out_path = Path(export_json_path)
            _export_budget_wheel_json(result, out_path, ctx_engine)
            console.print(f"\n[bold green]✓[/bold green] {t('omni.export_success', path=out_path)}")

        if test:
            win_nums = set(int(n) for n in test.replace(",", " ").split())
            raw_tickets = [tkt.numbers for tkt in result.tickets]
            prizes = evaluate_prizes(raw_tickets, win_nums, rules)
            console.print(f"\n[bold]{t('management.test_results')}[/bold]")
            for match, count in sorted(prizes.items(), reverse=True):
                if count > 0:
                    console.print(f"  {t('management.test_match_tickets', match=match, count=count)}")
        return

    if not pool and not preset:
        console.print(f"[red]{t('management.err_pool_required')}[/red]")
        raise typer.Exit(1)

    if guarantee is None:
        eff_guarantee = min(rules.pick_count, max(1, rules.pick_count - 2))
    else:
        eff_guarantee = min(rules.pick_count, max(1, guarantee))

    # Resolve numbers
    if preset:
        from engine.modules import frequency
        df = adapter.fetch()
        f_res = frequency.analyze(df, rules)
        if preset == "hot-10":
            nums = f_res.hot[:10]
        elif preset == "overdue-12":
            from engine.modules import tendency
            t_res = tendency.analyze_numbers(df, list(range(rules.number_range[0], rules.number_range[1]+1)))
            nums = [s.number for s in sorted(t_res.stats, key=lambda x: x.delay, reverse=True)[:12]]
        else:
            console.print(f"[red]{t('management.err_unknown_preset', preset=preset)}[/red]")
            raise typer.Exit(1)
    else:
        nums = sorted(dict.fromkeys(int(n) for n in pool.replace(",", " ").split()))

    # Key numbers
    key_nums = []
    if keys:
        key_nums = list(dict.fromkeys(int(n) for n in keys.replace(",", " ").split()))

    console.rule(f"[bold cyan]{t('management.wheel_rule', name=rules.name)}[/bold cyan]")
    console.print(f"  [dim]{t('management.wheel_pool', nums=nums, count=len(nums))}[/dim]")
    console.print(f"  [dim]{t('management.wheel_mode', mode=mode, guarantee=eff_guarantee)}[/dim]\n")

    tickets = []
    if mode == "full":
        tickets = generate_full_wheel(nums, rules.pick_count)
    elif mode == "key":
        tickets = generate_key_wheel(nums, rules.pick_count, key_nums)
    elif mode == "abbreviated":
        tickets = generate_abbreviated_wheel(nums, rules.pick_count, eff_guarantee)

    for i, tkt in enumerate(tickets[:20]):
        console.print(f"  {t('common.ticket')} {i+1:2}: {sorted(tkt)}")
    
    if len(tickets) > 20:
        console.print(f"  [dim]{t('management.wheel_more_tickets', count=len(tickets)-20)}[/dim]")

    console.print(f"\n  [bold green]{t('management.wheel_total_tickets', count=len(tickets))}[/bold green]")
    console.print(f"  [dim]{t('management.wheel_est_cost', currency=rules.currency, cost=len(tickets) * rules.ticket_price)}[/dim]")

    if test:
        win_nums = set(int(n) for n in test.replace(",", " ").split())
        prizes = evaluate_prizes(tickets, win_nums, rules)
        console.print(f"\n[bold]{t('management.test_results')}[/bold]")
        for match, count in sorted(prizes.items(), reverse=True):
            if count > 0:
                console.print(f"  {t('management.test_match_tickets', match=match, count=count)}")


def savings(
    lottery: Annotated[str, typer.Argument(help="Lottery name")],
    pool_size: Annotated[int, typer.Option("--pool", "-p", help="Size of your candidate pool")],
) -> None:
    """💰 Wheel Savings Calculator — compare the cost of a wheel vs. a full large bet."""
    adapter = get_adapter(lottery)
    rules = adapter.rules
    price = rules.ticket_price
    
    giant_count = math.comb(pool_size, rules.pick_count)
    giant_cost = giant_count * price
    est_wheel_count = pool_size * 2
    est_wheel_cost = est_wheel_count * price
    
    console.print(f"\n  [bold cyan]{t('management.savings_title', name=rules.name)}[/bold cyan]")
    table = Table(box=None)
    table.add_column(t("management.col_method"))
    table.add_column(t("management.col_tickets"), justify="right")
    table.add_column(t("management.col_total_cost"), justify="right", style="bold green")
    table.add_row(t("management.savings_giant_bet"), f"{giant_count:,}", f"{giant_cost:,.2f} {rules.currency}")
    table.add_row(t("management.savings_wheeled"), f"{est_wheel_count:,}", f"{est_wheel_cost:,.2f} {rules.currency}")
    console.print(table)


# ── Optimization ─────────────────────────────────────────────────────────────

def optimize(
    lottery: Annotated[str, typer.Argument(help="Lottery name")],
    strategies: Annotated[str, typer.Option("--strategies", "-s", help="Comma-separated strategies to test. Use 'all' for everything.")] = "weighted,markov,momentum",
    limits: Annotated[str, typer.Option("--limits", "-L", help="Comma-separated history limits to test (e.g. '50,100,200')")] = "50,100,200",
    temps: Annotated[str, typer.Option("--temps", "-t", help="Comma-separated temperatures to test (e.g. '0.0,0.5')")] = "0.0",
    prev: Annotated[str, typer.Option("--prev", "-p", help="Range of draws to use for validation (e.g. '1-10')")] = "1-10",
    top_n: Annotated[int, typer.Option("--top-n", help="Number of top picks to check for capture rate")] = None,
) -> None:
    """⚙️ Search for the best strategy configuration."""
    from itertools import product
    print_command_summary("optimize", lottery, strategies=strategies, limits=limits, temps=temps, prev=prev)

    adapter = get_adapter(lottery)
    df = adapter.fetch()

    s_list = [s["name"] for s in list_strategies()] if strategies.lower() == "all" else [s.strip() for s in strategies.split(",")]
    l_list = [int(l.strip()) for l in limits.split(",")]
    t_list = [float(t.strip()) for t in temps.split(",")]

    start_p, end_p = map(int, prev.split("-")) if "-" in prev else (int(prev), int(prev))
    validation_indices = list(range(start_p, end_p + 1))
    target_top_n = top_n or adapter.rules.pick_count

    grid = list(product(s_list, l_list, t_list))
    results = []

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), BarColumn(), MofNCompleteColumn(), transient=True) as progress:
        task = progress.add_task(f"[cyan]{t('management.opt_searching')}", total=len(grid))
        for s_name, limit, temp in grid:
            progress.update(task, description=f"[cyan]{t('management.opt_testing', strategy=s_name, limit=limit, temp=temp)}")
            total_winners, captured_winners, ranks = 0, 0, []
            for p_idx in validation_indices:
                try:
                    target_row = df.iloc[-p_idx]
                    t_id, t_date = int(target_row["draw_id"]), target_row["date"]
                    if hasattr(t_date, "date"): t_date = t_date.date()
                    train_df = df[df["draw_id"] < t_id].copy()
                    if train_df.empty: continue
                    
                    strat_kwargs = {}
                    if s_name in ["weather", "moon_phase"]: strat_kwargs["upcoming_draw_date"] = t_date
                    elif s_name in ["numerology"]: strat_kwargs["target_date"] = t_date
                    elif s_name in ["biorhythm", "zodiac"]: strat_kwargs["draw_date"] = t_date
                    
                    strat_obj = get_strategy(s_name, **strat_kwargs)
                    res = strat_obj.suggest(train_df, adapter.rules, count=1, temperature=temp, history_limit=limit)
                    sorted_scores = sorted(res.scores.items(), key=lambda x: x[1], reverse=True)
                    num_ranks = {num: rank + 1 for rank, (num, score) in enumerate(sorted_scores)}
                    draw_ranks = [num_ranks.get(n, 999) for n in target_row["numbers"]]
                    ranks.extend(draw_ranks)
                    captured_winners += sum(1 for r in draw_ranks if r <= target_top_n)
                    total_winners += len(target_row["numbers"])
                except Exception:
                    continue
            
            if total_winners > 0:
                results.append({
                    "strategy": s_name, 
                    "limit": limit, 
                    "temp": temp, 
                    "capture_rate": (captured_winners / total_winners) * 100, 
                    "avg_rank": sum(ranks) / len(ranks)
                })
            progress.advance(task)

    results.sort(key=lambda x: x["capture_rate"], reverse=True)
    
    table = Table(title=t("management.opt_title", name=adapter.rules.name, top_n=target_top_n), header_style="bold cyan")
    table.add_column(t("management.col_rank"), justify="right", style="dim")
    table.add_column(t("management.col_strategy"), style="bold yellow")
    table.add_column(t("management.col_limit"), justify="right")
    table.add_column(t("management.col_temp"), justify="right")
    table.add_column(t("management.col_capture_rate"), justify="right", style="bold green")
    table.add_column(t("management.col_avg_rank"), justify="right")

    for i, res in enumerate(results[:20]):
        table.add_row(
            str(i+1),
            res["strategy"],
            str(res["limit"]),
            f"{res['temp']:.1f}",
            f"{res['capture_rate']:.1f}%",
            f"{res['avg_rank']:.1f}"
        )
    
    console.print(table)
    console.print(f"\n[dim]{t('management.opt_summary', combos=len(grid), draws=len(validation_indices))}[/dim]")
