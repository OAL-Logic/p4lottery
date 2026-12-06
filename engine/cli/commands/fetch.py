"""
Fetch Command 📡
===============
Fetches and caches historical draw data for a lottery.
"""

from __future__ import annotations

from typing import Annotated, Optional

import typer
from rich.console import Console

from engine.cli.utils import get_adapter
from engine.i18n import t

console = Console()

def fetch(
    lottery: Annotated[str, typer.Argument(help="Lottery name [Required]")],
    limit: Annotated[Optional[int], typer.Option("--limit", "-L", help="Only fetch N most recent draws")] = None,
) -> None:
    """📡 Fetch and cache historical draw data for a lottery."""

    with console.status(f"[bold green]{t('fetch.fetching', lottery=lottery)}"):
        adapter = get_adapter(lottery)
        df = adapter.fetch(limit=limit)

    if df.empty:
        console.print(f"[red]{t('fetch.err_zero_draws', name=adapter.rules.name)}[/red]")
        console.print(f"  {t('fetch.err_sources_failed')}")
        console.print(f"  {t('fetch.err_debug_hint')}")
        raise typer.Exit(1)

    console.print(f"[green]✓[/green] {t('fetch.loaded_draws', count=len(df), name=adapter.rules.name)}")
    console.print(f"  {t('fetch.date_range', start=df['date'].min().date(), end=df['date'].max().date())}")
    console.print(f"  {t('fetch.storage_label')}")
    console.print(f"  {t('fetch.inspection_label', slug=lottery.replace('/', '_'))}")
