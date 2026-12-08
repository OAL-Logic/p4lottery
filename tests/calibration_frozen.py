"""Frozen history and a CLI harness for the calibration equivalence tests.

The histories are synthetic (see `fixtures/calibration/generate_history.py`).
The harness runs the real `calibrate` command against a frozen frame. It
works before and after the move of the calibration code to `engine/services`.
It patches only names that exist in both versions:

* the adapter class `fetch`, so no network request happens;
* `calibrate.console` and the global Rich console, for width 200 and no color;
* the active locale, set to `en`;
* `calibrate._save_cache`, to capture the full-precision rows;
* `calibrate._CAL_CACHE` and `calibrate._DATA_DIR`, set to a temp folder.
"""

from __future__ import annotations

import json
import re
import socket
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import Iterator
from unittest.mock import patch

import pandas as pd

FIXTURE_DIR = Path(__file__).parent / "fixtures" / "calibration"
GOLDEN_PATH = FIXTURE_DIR / "golden_pre_change.json"

# game id -> history file slug
GAMES = {
    "br/mega-sena": "mega_sena",
    "br/lotofacil": "lotofacil",
    "us/powerball": "powerball",
}

# Strategies that give equal results on equal history (checked by the recorder).
EXACT_STRATEGIES = "weighted,markov,bayesian,spectral"
# `markov`, `spectral` and `monte_carlo` need at least 50 draws and `cycle` needs 100,
# so they leave no row at window 30. Window 50 gives all of them a row.
CLI_BASE = ["--draws", "5", "--limit", "30"]
CLI_W50 = ["--draws", "5", "--limit", "50"]


def load_history(game: str) -> pd.DataFrame:
    """Return the frozen history of `game` with the column set and dtypes of a real fetch."""
    raw = json.loads((FIXTURE_DIR / f"history_{GAMES[game]}.json").read_text(encoding="utf-8"))
    draws = raw["draws"]
    frame = pd.DataFrame(
        {
            "draw_id": pd.Series([d["draw_id"] for d in draws], dtype="int64"),
            "draw_date": [d["draw_date"] for d in draws],
            "numbers": [list(d["numbers"]) for d in draws],
            "bonus": [list(d["bonus"]) for d in draws],
        }
    )
    if game == "br/mega-sena":
        frame["raw_json"] = [{"synthetic": True, "concurso": d["draw_id"]} for d in draws]
    frame["date"] = pd.to_datetime(frame["draw_date"], utc=True).astype("datetime64[us, UTC]")
    return frame


def adapter_for(game: str):
    """Return the real adapter object for `game` (no network request)."""
    from engine.cli.utils import get_adapter

    return get_adapter(game)


@contextmanager
def block_network() -> Iterator[None]:
    def refuse(*_args, **_kwargs):
        raise RuntimeError("network request blocked by the calibration test harness")

    with patch.object(socket.socket, "connect", refuse):
        yield


def data_stat_snapshot(root: Path | None = None) -> dict[str, tuple[int, int]]:
    """Map every file under `data/` to (size, mtime_ns), without reading content."""
    data_dir = root or Path(__file__).parent.parent / "data"
    snapshot: dict[str, tuple[int, int]] = {}
    for path in data_dir.rglob("*"):
        if path.is_file():
            stat = path.stat()
            snapshot[path.relative_to(data_dir).as_posix()] = (stat.st_size, stat.st_mtime_ns)
    return snapshot


@contextmanager
def frozen_cli_env(game: str, cache_dir: Path, captured_rows: list) -> Iterator[None]:
    """Patch the CLI so `calibrate` reads the frozen history of `game` and nothing else."""
    import rich
    from rich.console import Console

    from engine.cli.commands import calibrate as calibrate_mod
    from engine.i18n import get_locale, set_locale

    known = game in GAMES
    adapter_cls = type(adapter_for(game)) if known else None
    frame = load_history(game) if known else None

    def fake_fetch(self, limit=None):
        return frame.copy()

    def capture_rows(lottery, rows):
        captured_rows.append((lottery, [dict(r) for r in rows]))

    global_console = rich.get_console()
    saved_global = dict(global_console.__dict__)
    saved_locale = get_locale()
    saved_local = calibrate_mod.console
    try:
        rich.reconfigure(width=200, no_color=True, force_terminal=False, color_system=None)
        calibrate_mod.console = Console(width=200, no_color=True, force_terminal=False, color_system=None)
        set_locale("en")
        with ExitStack() as stack:
            stack.enter_context(block_network())
            if adapter_cls is not None:
                stack.enter_context(patch.object(adapter_cls, "fetch", fake_fetch))
            stack.enter_context(patch.object(calibrate_mod, "_save_cache", capture_rows))
            stack.enter_context(patch.object(calibrate_mod, "_CAL_CACHE", cache_dir / "calibration_cache.json"))
            stack.enter_context(patch.object(calibrate_mod, "_DATA_DIR", cache_dir))
            yield
    finally:
        calibrate_mod.console = saved_local
        global_console.__dict__.clear()
        global_console.__dict__.update(saved_global)
        set_locale(saved_locale)


def run_calibrate_cli(game: str, args: list[str], cache_dir: Path) -> tuple[int, str, list]:
    """Run the real `calibrate` command; return (exit code, output, captured rows)."""
    import typer
    from typer.testing import CliRunner

    from engine.cli.commands import calibrate as calibrate_mod

    app = typer.Typer()
    app.command()(calibrate_mod.calibrate)
    captured: list = []
    with frozen_cli_env(game, cache_dir, captured):
        result = CliRunner().invoke(app, [game, *args])
    return result.exit_code, result.output, captured


def normalize_report(text: str, export_path: Path | None = None) -> str:
    """Replace the run date and the export path, so a recording stays stable."""
    text = re.sub(r"\d{4}-\d{2}-\d{2}", "<DATE>", text)
    if export_path is not None:
        text = text.replace(str(export_path), "<EXPORT_PATH>")
    return text


def normalize_unknown_game(text: str) -> str:
    """Hide the registry id list and its count, which change when a game is added."""
    return re.sub(r"Available:.*?\(\+\d+ more\)", "Available: <LIST>", text, flags=re.S)


def load_golden() -> dict:
    return json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))


__all__ = [
    "CLI_BASE",
    "CLI_W50",
    "EXACT_STRATEGIES",
    "GAMES",
    "GOLDEN_PATH",
    "adapter_for",
    "block_network",
    "data_stat_snapshot",
    "frozen_cli_env",
    "load_golden",
    "load_history",
    "normalize_report",
    "normalize_unknown_game",
    "run_calibrate_cli",
]
