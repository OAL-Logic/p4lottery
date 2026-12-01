"""
Browser dispatch (`p4lottery dispatch`)
=======================================
Resolves the dispatcher for a game (engine/modules/dispatch/) and runs it.
Every dispatcher is assisted: visible browser, manual login, manual payment.
"""

from __future__ import annotations

import signal
from pathlib import Path
from typing import Optional

import typer

from engine.modules.dispatch import DispatchRequest, get_dispatcher, list_dispatchers


def show_dispatchers() -> None:
    for d in list_dispatchers():
        typer.echo(f"{d.operator} ({d.jurisdiction})")
        typer.echo(f"  games:   {', '.join(d.game_ids)}")
        for name, help_text in d.supported_options.items():
            typer.echo(f"  option:  {name} — {help_text}")


def dispatch(request: DispatchRequest, list_only: bool = False) -> None:
    if list_only:
        show_dispatchers()
        return
    if request.file and not Path(request.file).exists():
        typer.echo(f"✗ Bets file not found: {request.file}", err=True)
        raise typer.Exit(1)
    try:
        dispatcher = get_dispatcher(request.game)
    except LookupError as exc:
        typer.echo(f"✗ {exc}", err=True)
        raise typer.Exit(1)

    # The global 30-minute runaway guard would kill the session while the user
    # logs in or pays. Interactive dispatch has no time limit.
    if hasattr(signal, "SIGALRM"):
        signal.alarm(0)

    rc = dispatcher.run(request)
    if rc:
        raise typer.Exit(rc)
