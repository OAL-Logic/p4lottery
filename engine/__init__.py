"""
lottery-engine
==============
Open-source statistical analysis engine for lottery draws.

Modules:
    adapters  — fetch & normalize historical draw data per lottery
    modules   — frequency, deviation, correlation analysis
    cli       — Typer command-line interface
    api       — FastAPI sidecar (Sprint 2)
"""

from importlib.metadata import PackageNotFoundError, version as _pkg_version

try:
    __version__ = _pkg_version("lottery-engine")
except PackageNotFoundError:
    __version__ = "0.1.0"
