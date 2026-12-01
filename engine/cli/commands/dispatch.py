"""
Browser dispatch (`p4lottery dispatch`)
=======================================
Runs the assisted Caixa Playwright dispatcher (engine/modules/caixa_dispatch.py).
The dispatch is assisted: a visible browser, manual login, manual payment.
"""

from __future__ import annotations

import signal
import sys
from pathlib import Path
from typing import Optional

import typer


def build_argv(
    file: Optional[str],
    preset: str,
    budget: float,
    target_date: str,
    target_time: str,
    dry_run: bool,
    materialize: bool,
    dump_json: Optional[str],
    profile_dir: str,
    locale: Optional[str],
) -> list[str]:
    argv = [
        "--preset", preset,
        "--budget", str(budget),
        "--target-date", target_date,
        "--target-time", target_time,
        "--profile-dir", profile_dir,
    ]
    if file:
        argv += ["--file", file]
    if dry_run:
        argv.append("--dry-run")
    if materialize:
        argv.append("--materialize")
    if dump_json:
        argv += ["--dump-json", dump_json]
    if locale:
        argv += ["--locale", locale]
    return argv


def dispatch(
    file: Optional[str],
    preset: str,
    budget: float,
    target_date: str,
    target_time: str,
    dry_run: bool,
    materialize: bool,
    dump_json: Optional[str],
    profile_dir: str,
    locale: Optional[str],
) -> None:
    if file and not Path(file).exists():
        typer.echo(f"✗ Bets file not found: {file}", err=True)
        raise typer.Exit(1)
    # The global 30-minute runaway guard would kill the session while the user
    # logs in or pays. Interactive dispatch has no time limit.
    if hasattr(signal, "SIGALRM"):
        signal.alarm(0)

    from engine.modules.caixa_dispatch import main as run

    argv = build_argv(file, preset, budget, target_date, target_time,
                      dry_run, materialize, dump_json, profile_dir, locale)
    old = sys.argv
    sys.argv = ["p4lottery dispatch", *argv]
    try:
        run()
    finally:
        sys.argv = old
