"""
Calibrate Command 🎯
====================
Empirical strategy calibration — ranks strategies by real hit rates against
historical draws rather than statistical proxies.

The computation lives in `engine/services/calibration.py`. This module parses
the arguments, calls the service, renders the result, saves the cache and
exports the report.

Example
-------
  lottery calibrate br/lotofacil
  lottery calibrate br/lotofacil --draws 30
  lottery calibrate br/lotofacil --strategies statistical --draws 20
  lottery calibrate br/lotofacil --export-md calibration.md
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import date as _date
from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from engine.cli.utils import print_command_summary, report_unknown_game
from engine.services.calibration import (
    CalibrationError,
    CalibrationResult,
    NoResultsError,
    run_calibration,
)
from engine.services.games import UnknownGameError

console = Console()

_DATA_DIR = Path(__file__).parent.parent.parent.parent / "data"
_CAL_CACHE = _DATA_DIR / "calibration_cache.json"


def calibrate(
    lottery: Annotated[str, typer.Argument(help="Lottery name [Required]")],
    draws: Annotated[int, typer.Option("--draws", "-n",
        help="Number of recent draws to test against (more = slower)")] = 15,
    strategies: Annotated[str, typer.Option("--strategies", "-s",
        help="Group: default | fast | statistical | esoteric | comma-list")] = "default",
    window: Annotated[int, typer.Option("--limit", "-L",
        help="Training window size (draws before each target)")] = 50,
    export_md: Annotated[Optional[str], typer.Option("--export-md",
        help="Append calibration report to this .md file")] = None,
    min_training: Annotated[int, typer.Option("--min-training",
        help="Minimum training draws required; skip earlier targets")] = 30,
    metric: Annotated[str, typer.Option("--metric",
        help="Ranking metric: lift | hits | profit | roi | precision")] = "lift",
) -> None:
    """🎯 Empirical strategy calibration — rank by actual out-of-sample hit rates.

    Tests each strategy in strict out-of-sample fashion: train on draws before
    target, predict, count matches with actual draw. Ranks all strategies by
    mean hit count and lift over random baseline.

    Example: lottery calibrate br/lotofacil
             lottery calibrate br/lotofacil --draws 30
             lottery calibrate br/lotofacil --strategies statistical --draws 20
    """
    print_command_summary("calibrate", lottery, strategies=strategies, draws=draws, window=window)

    try:
        result = _run_with_status(
            lottery, draws=draws, strategies=strategies, window=window,
            min_training=min_training, metric=metric,
        )
    except UnknownGameError as exc:
        report_unknown_game(exc)
    except CalibrationError as exc:
        _print_skipped(exc.skipped)
        if isinstance(exc, NoResultsError):
            _print_header(len(exc.strategies), exc.n_targets, window)
        console.print(f"[red]{exc}[/red]")
        raise typer.Exit(1)

    _print_skipped(result.skipped)
    _print_header(len(result.strategies), result.n_targets, window)
    _print_table(result)
    _print_summary(result, window)

    # Save to cache (used by forecast --use-calibration)
    rows = [asdict(r) for r in result.rows]
    _save_cache(lottery, rows)
    console.print(f"[dim]✔ Calibration cached to {_CAL_CACHE.name}[/dim]")

    if export_md:
        _append_md(export_md, lottery, result.game_name, _date.today(), rows,
                   result.n_targets, window, result.baseline, result.pick_count,
                   result.pool_size, result.currency)
        console.print(f"[green]✔ Calibration report appended to {export_md}[/green]")


def _run_with_status(lottery: str, **options) -> CalibrationResult:
    """Run the service with a status line that shows the draw position and strategy name."""
    status = console.status("")
    spinning = False

    def on_progress(position: int, total: int, name: str) -> None:
        nonlocal spinning
        if not spinning:
            status.start()
            spinning = True
        status.update(f"[dim]draw {position}/{total}  strategy {name}…[/dim]")

    try:
        return run_calibration(lottery, on_progress=on_progress, **options)
    finally:
        if spinning:
            status.stop()


def _print_skipped(skipped: list[str]) -> None:
    for name in skipped:
        console.print(f"  [dim]skip {name} (not available)[/dim]")


def _print_header(n_strategies: int, n_targets: int, window: int) -> None:
    console.print(
        f"\n[dim]Testing {n_strategies} strategies over {n_targets} target draws "
        f"(training window ≤ {window} draws each)...[/dim]\n"
    )


def _print_table(result: CalibrationResult) -> None:
    table = Table(
        title=f"Strategy Calibration — {result.game_name}  ({result.n_targets} draws)",
        box=None, padding=(0, 1), header_style="bold",
    )
    table.add_column("#",         justify="right",  style="dim")
    table.add_column("Strategy",  style="cyan")
    table.add_column("Mean hits", justify="right")
    table.add_column("±σ",        justify="right",  style="dim")
    table.add_column("Hit rate",  justify="right")
    table.add_column("Lift",      justify="right")
    table.add_column("Lift %",    justify="right")
    table.add_column("Net Profit", justify="right")
    table.add_column("ROI%",       justify="right")
    table.add_column("Precision",  justify="right")
    table.add_column("Best",      justify="right",  style="dim")
    table.add_column("N",         justify="right",  style="dim")

    for rank, r in enumerate(result.rows, 1):
        lift_str  = f"{r.lift:.3f}"
        lift_fmt  = (
            f"[bold green]{lift_str}[/bold green]" if r.lift >= 1.05
            else f"[green]{lift_str}[/green]" if r.lift >= 1.01
            else f"[red]{lift_str}[/red]" if r.lift < 0.97
            else f"[dim]{lift_str}[/dim]"
        )
        lp        = r.lift_pct
        lp_str    = f"{'+'if lp >= 0 else ''}{lp:.1f}%"
        lp_fmt    = (
            f"[green]{lp_str}[/green]" if lp >= 1
            else f"[red]{lp_str}[/red]" if lp < -1
            else f"[dim]{lp_str}[/dim]"
        )
        profit_style = "bold green" if r.profit > 0 else "green" if r.profit == 0 else "red"
        roi_style = "bold green" if r.roi > 100 else "green" if r.roi > 0 else "red"

        table.add_row(
            str(rank),
            r.name,
            f"{r.mean_hits:.3f}",
            f"±{r.std:.3f}",
            f"{r.hit_rate:.4f}",
            lift_fmt,
            lp_fmt,
            f"[{profit_style}]{result.currency} {r.profit:.2f}[/]",
            f"[{roi_style}]{r.roi:.1f}%[/]",
            f"{r.precision:.2f}",
            str(r.best),
            str(r.n),
        )

    console.print()
    console.print(table)


def _print_summary(result: CalibrationResult, window: int) -> None:
    # Baseline row
    console.print(
        f"\n[dim]Random baseline: {result.baseline:.3f} expected hits/draw  "
        f"(pick {result.pick_count} from {result.pool_size})  |  "
        f"Lift > 1.0 = above random[/dim]"
    )

    # Best strategy summary
    if result.rows:
        top = result.rows[0]
        console.print()
        console.print(Panel(
            f"Best: [bold cyan]{top.name}[/bold cyan]  "
            f"mean hits={top.mean_hits:.3f}  lift={top.lift:.3f}  "
            f"Net Profit=[bold]{result.currency} {top.profit:.2f}[/] (ROI: {top.roi:.1f}%) · Precision={top.precision:.2f}\n"
            f"[dim]Tested {result.n_targets} draws  ·  training window ≤ {window}[/dim]",
            title="🎯 Calibration Summary",
            border_style="cyan",
        ))


def _save_cache(lottery: str, rows: list[dict]) -> None:
    """Persist calibration lift scores to data/calibration_cache.json."""
    try:
        existing: dict = {}
        if _CAL_CACHE.exists():
            existing = json.loads(_CAL_CACHE.read_text())
        existing[lottery] = {
            "date": _date.today().isoformat(),
            "strategies": {r["name"]: r["lift"] for r in rows},
        }
        _DATA_DIR.mkdir(parents=True, exist_ok=True)
        _CAL_CACHE.write_text(json.dumps(existing, indent=2))
    except Exception:
        pass


def load_calibration_weights(lottery: str, strat_names: list[str]) -> dict[str, float] | None:
    """Return lift-based weights for the given strategies, or None if no cache."""
    if not _CAL_CACHE.exists():
        return None
    try:
        cache = json.loads(_CAL_CACHE.read_text())
        entry = cache.get(lottery)
        if not entry:
            return None
        strat_lifts = entry.get("strategies", {})
        # Only return if we have lift data for at least one of the requested strategies
        weights = {name: max(0.01, strat_lifts.get(name, 1.0)) for name in strat_names}
        if all(w == 1.0 for w in weights.values()):
            return None  # No calibration data available for these strategies
        return weights
    except Exception:
        return None


def _append_md(
    path: str, lottery: str, game_name: str, today: _date,
    rows: list[dict], n_targets: int, window: int,
    baseline: float, pick_count: int, pool_size: int, currency: str
) -> None:
    top = rows[0]["name"] if rows else "—"
    top_lift = f"{rows[0]['lift']:.3f}" if rows else "—"
    top_profit = f"{rows[0]['profit']:.2f}" if rows else "—"
    top_roi = f"{rows[0]['roi']:.1f}%" if rows else "—"

    header = f"""
---
type: diagnostic
subtype: calibration
date: {today.isoformat()}
game: {lottery}
game_name: {game_name}
draws_tested: {n_targets}
training_window: {window}
baseline_hits: {baseline:.3f}
top_strategy: {top}
top_lift: {top_lift}
top_profit: {top_profit}
top_roi: {top_roi}
---

## Calibration: {game_name} ({today.isoformat()})

| # | Strategy | Mean Hits | Hit Rate | Lift | Lift % | Net Profit | ROI % | Precision | Best | N |
|---|----------|-----------|----------|------|--------|------------|-------|-----------|------|---|
"""
    table_rows = ""
    for rank, r in enumerate(rows, 1):
        lp = f"+{r['lift_pct']:.1f}%" if r["lift_pct"] >= 0 else f"{r['lift_pct']:.1f}%"
        table_rows += (
            f"| {rank} | {r['name']} | {r['mean_hits']:.3f} | {r['hit_rate']:.4f} "
            f"| {r['lift']:.3f} | {lp} | {currency} {r['profit']:.2f} | {r['roi']:.1f}% | {r['precision']:.2f} | {r['best']} | {r['n']} |\n"
        )

    footer = f"\n*Random baseline: {baseline:.3f} hits/draw  ·  pick {pick_count} from {pool_size}*\n"

    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        f.write(header + table_rows + footer)
