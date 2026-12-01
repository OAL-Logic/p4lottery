"""
Browser dispatch (`p4lottery dispatch`)
=======================================
Thin wrapper over ``scripts/playwright_caixa_universal.py``. The Playwright
code stays in ``scripts/`` (see docs/agents/browser-dispatch.md). This command
only maps CLI options to the script and runs it.

The dispatch is assisted: a visible browser, manual login, manual payment.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Optional

import typer

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "playwright_caixa_universal.py"


def build_command(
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
    cmd = [
        sys.executable, str(SCRIPT),
        "--preset", preset,
        "--budget", str(budget),
        "--target-date", target_date,
        "--target-time", target_time,
        "--profile-dir", profile_dir,
    ]
    if file:
        cmd += ["--file", file]
    if dry_run:
        cmd.append("--dry-run")
    if materialize:
        cmd.append("--materialize")
    if dump_json:
        cmd += ["--dump-json", dump_json]
    if locale:
        cmd += ["--locale", locale]
    return cmd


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
    if not SCRIPT.exists():
        typer.echo(f"✗ Dispatcher script missing: {SCRIPT}", err=True)
        raise typer.Exit(1)
    cmd = build_command(file, preset, budget, target_date, target_time,
                        dry_run, materialize, dump_json, profile_dir, locale)
    rc = subprocess.run(cmd).returncode
    if rc:
        raise typer.Exit(rc)
