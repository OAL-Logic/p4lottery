"""Import guard for `engine/services` (INV-1).

No module under `engine/services` may import `engine.cli`, Typer, Rich or
FastAPI. The guard reads import statements with `ast.walk`, so it also finds an
import inside a function. It does not follow transitive imports.
"""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

SERVICES_DIR = Path(__file__).parent.parent / "engine" / "services"
FORBIDDEN = ("engine.cli", "typer", "rich", "fastapi")


def _is_forbidden(module: str) -> bool:
    return any(module == name or module.startswith(name + ".") for name in FORBIDDEN)


def forbidden_imports(source: str, package: str = "engine.services") -> list[str]:
    """Return the forbidden module names that `source` imports, at any depth."""
    found: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.extend(alias.name for alias in node.names if _is_forbidden(alias.name))
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                parts = package.split(".")
                parts = parts[: len(parts) - (node.level - 1)]
                base = ".".join(parts + ([node.module] if node.module else []))
            if _is_forbidden(base):
                found.append(base)
            else:
                # `from engine import cli` imports the module `engine.cli`.
                found.extend(
                    f"{base}.{alias.name}" for alias in node.names if _is_forbidden(f"{base}.{alias.name}")
                )
    return sorted(set(found))


def test_guard_finds_a_top_level_import():
    assert forbidden_imports("import typer\n") == ["typer"]


def test_guard_finds_a_function_level_import():
    source = "def f():\n    from rich.console import Console\n"
    assert forbidden_imports(source) == ["rich.console"]


def test_guard_finds_a_from_import_of_the_cli_package():
    assert forbidden_imports("from engine import cli\n") == ["engine.cli"]
    assert forbidden_imports("from engine.cli.utils import get_adapter\n") == ["engine.cli.utils"]


def test_guard_finds_a_relative_import_of_the_cli_package():
    assert forbidden_imports("from ..cli import utils\n") == ["engine.cli"]


def test_guard_finds_fastapi():
    assert forbidden_imports("from fastapi import HTTPException\n") == ["fastapi"]


def test_guard_accepts_allowed_imports():
    source = "import pandas as pd\nfrom engine.services.games import get_game_adapter\nfrom engine import strategies\n"
    assert forbidden_imports(source) == []


def test_services_folder_holds_modules():
    assert sorted(path.name for path in SERVICES_DIR.glob("*.py")) != []


@pytest.mark.parametrize(
    "path",
    sorted(SERVICES_DIR.rglob("*.py")),
    ids=lambda path: path.relative_to(SERVICES_DIR).as_posix(),
)
def test_service_module_imports_no_framework(path: Path):
    assert forbidden_imports(path.read_text(encoding="utf-8")) == []
