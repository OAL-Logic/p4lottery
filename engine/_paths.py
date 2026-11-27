"""
Project root & portable data-directory resolution 🗂️
====================================================
Centralizes path resolution for both the CLI (`p4lottery`) and Desktop app
across source checkouts and PyInstaller frozen bundles (`packaging/p4lottery-cli.spec`
and `packaging/lottery-desktop.spec`).

Two distinct path concepts are maintained:
1. **Bundled read-only assets** (`get_project_root()` / `PROJECT_ROOT` / `BUNDLED_DATA_DIR`):
   - In a PyInstaller frozen build (`sys.frozen == True`), points to `sys._MEIPASS`
     where `datas=[...]` (registry.yaml, pricing_and_multiple_bets.yaml, drawings/,
     engine/i18n/locales/) are unpacked.
   - In a source checkout, points to the repository root.
   - Frozen binaries must NEVER write into `sys._MEIPASS`.

2. **Writable runtime data directory** (`get_data_dir()` / `DATA_DIR`):
   Precedence (highest to lowest):
   1. `P4LOTTERY_DATA_DIR` environment variable (explicit user override)
   2. Portable mode (`--portable` CLI flag / `set_portable_mode(True)`,
      `P4LOTTERY_PORTABLE=1`, or a `portable.flag` file next to the executable
      when frozen or in the current working directory):
      -> `<exe_dir>/data` when frozen, or `<cwd>/data` when running from source.
   3. Default -> `<cwd>/data` (current working directory), ensuring frozen
      binaries never attempt to write inside `sys._MEIPASS`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

_TRUTHY = {"1", "true", "yes", "on"}
_PORTABLE_OVERRIDE: bool | None = None


def is_frozen() -> bool:
    """Return True when running inside a PyInstaller frozen executable."""
    return bool(getattr(sys, "frozen", False))


def get_project_root() -> Path:
    """Return the read-only bundle root (`sys._MEIPASS` when frozen, repo root otherwise)."""
    if is_frozen():
        return Path(sys._MEIPASS)  # type: ignore[attr-defined]
    return Path(__file__).resolve().parent.parent


def get_executable_dir() -> Path:
    """Return the directory containing the running executable (frozen) or current working dir."""
    if is_frozen():
        return Path(sys.executable).resolve().parent
    return Path.cwd()


def set_portable_mode(enabled: bool | None) -> None:
    """Programmatically enable/disable portable mode (used by `--portable` CLI flag)."""
    global _PORTABLE_OVERRIDE
    _PORTABLE_OVERRIDE = enabled


def is_portable_mode(portable: bool | None = None) -> bool:
    """Return True if portable mode is active via flag, env var, or `portable.flag`."""
    if portable is not None:
        return bool(portable)
    if _PORTABLE_OVERRIDE is not None:
        return _PORTABLE_OVERRIDE

    env_val = os.environ.get("P4LOTTERY_PORTABLE", "").strip().lower()
    if env_val in _TRUTHY:
        return True

    if is_frozen() and (get_executable_dir() / "portable.flag").is_file():
        return True

    if (Path.cwd() / "portable.flag").is_file():
        return True

    return False


def get_data_dir(portable: bool | None = None) -> Path:
    """
    Resolve the writable runtime data directory with strict precedence:
      1. `P4LOTTERY_DATA_DIR` env var
      2. Portable mode (`--portable`, `P4LOTTERY_PORTABLE=1`, or `portable.flag`)
         -> `<exe_dir>/data` (frozen) or `<cwd>/data` (source)
      3. Default -> `<cwd>/data`
    """
    env_dir = os.environ.get("P4LOTTERY_DATA_DIR", "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()

    if is_portable_mode(portable=portable):
        if is_frozen():
            return get_executable_dir() / "data"
        return Path.cwd() / "data"

    return Path.cwd() / "data"


def get_bundled_data_file(rel_path: str | Path) -> Path:
    """
    Locate a read-only data asset (e.g. `registry.yaml`, `pricing_and_multiple_bets.yaml`).
    Checks the user's active data directory first (allowing local overrides), then
    falls back to the bundled read-only `data/` directory inside `get_project_root()`.
    """
    rel = Path(rel_path)
    if rel.is_absolute():
        return rel

    user_candidate = get_data_dir() / rel
    if user_candidate.exists():
        return user_candidate

    return get_project_root() / "data" / rel


# Module-level defaults evaluated at import time for backwards compatibility.
PROJECT_ROOT = get_project_root()
BUNDLED_DATA_DIR = PROJECT_ROOT / "data"
DATA_DIR = get_data_dir()
