"""Tests for portable data-directory precedence and PyInstaller frozen-binary path resolution."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest
from typer.testing import CliRunner


@pytest.fixture(autouse=True)
def _reset_portable_state(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure clean env and programmatic portable state for each test."""
    from engine import _paths

    monkeypatch.delenv("P4LOTTERY_DATA_DIR", raising=False)
    monkeypatch.delenv("P4LOTTERY_PORTABLE", raising=False)
    _paths.set_portable_mode(None)
    yield
    _paths.set_portable_mode(None)


def test_default_data_dir_is_cwd_data(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from engine._paths import get_data_dir

    monkeypatch.chdir(tmp_path)
    assert get_data_dir() == tmp_path / "data"


def test_env_var_overrides_everything(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from engine._paths import get_data_dir, set_portable_mode

    custom_dir = tmp_path / "custom-data"
    exe_dir = tmp_path / "bin"
    exe_dir.mkdir()
    (exe_dir / "portable.flag").write_text("", encoding="utf-8")

    monkeypatch.setenv("P4LOTTERY_DATA_DIR", str(custom_dir))
    monkeypatch.setenv("P4LOTTERY_PORTABLE", "1")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe_dir / "p4lottery"), raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(exe_dir / "_internal"), raising=False)
    set_portable_mode(True)

    assert get_data_dir() == custom_dir.resolve()


def test_portable_flag_arg_when_frozen_uses_exe_dir_not_meipass(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from engine._paths import get_data_dir, get_project_root, set_portable_mode

    exe_dir = tmp_path / "install"
    meipass_dir = exe_dir / "_internal"
    work_dir = tmp_path / "workdir"
    meipass_dir.mkdir(parents=True)
    work_dir.mkdir()

    monkeypatch.chdir(work_dir)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe_dir / "p4lottery"), raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(meipass_dir), raising=False)

    # Default frozen mode -> CWD/data (never _MEIPASS)
    assert get_project_root() == meipass_dir
    assert get_data_dir() == work_dir / "data"
    assert get_data_dir() != meipass_dir / "data"

    # Explicit --portable / set_portable_mode(True) -> <exe_dir>/data
    set_portable_mode(True)
    assert get_data_dir() == exe_dir / "data"


def test_portable_env_var_when_frozen_uses_exe_dir(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from engine._paths import get_data_dir

    exe_dir = tmp_path / "app"
    exe_dir.mkdir()
    work_dir = tmp_path / "other"
    work_dir.mkdir()

    monkeypatch.chdir(work_dir)
    monkeypatch.setenv("P4LOTTERY_PORTABLE", "1")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe_dir / "p4lottery"), raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(exe_dir / "_internal"), raising=False)

    assert get_data_dir() == exe_dir / "data"


def test_portable_flag_file_next_to_exe_activates_portable_mode(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from engine._paths import get_data_dir, is_portable_mode

    exe_dir = tmp_path / "usb_drive"
    exe_dir.mkdir()
    (exe_dir / "portable.flag").write_text("", encoding="utf-8")
    work_dir = tmp_path / "elsewhere"
    work_dir.mkdir()

    monkeypatch.chdir(work_dir)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", str(exe_dir / "p4lottery"), raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(exe_dir / "_internal"), raising=False)

    assert is_portable_mode() is True
    assert get_data_dir() == exe_dir / "data"


def test_portable_mode_in_source_checkout_uses_cwd_data(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from engine._paths import get_data_dir, set_portable_mode

    monkeypatch.chdir(tmp_path)
    set_portable_mode(True)
    assert get_data_dir() == tmp_path / "data"


def test_bundled_data_file_falls_back_to_meipass_and_allows_user_override(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from engine._paths import get_bundled_data_file

    meipass_dir = tmp_path / "_internal"
    bundled_data = meipass_dir / "data"
    bundled_data.mkdir(parents=True)
    bundled_reg = bundled_data / "registry.yaml"
    bundled_reg.write_text("[]\n", encoding="utf-8")

    work_dir = tmp_path / "work"
    work_dir.mkdir()

    monkeypatch.chdir(work_dir)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(meipass_dir), raising=False)

    # No user override -> resolves bundled read-only asset in _MEIPASS/data
    assert get_bundled_data_file("registry.yaml") == bundled_reg

    # User places an override in their active data dir -> user override wins
    user_data = work_dir / "data"
    user_data.mkdir()
    user_reg = user_data / "registry.yaml"
    user_reg.write_text("[]\n", encoding="utf-8")
    assert get_bundled_data_file("registry.yaml") == user_reg


def test_paths_module_reload_uses_meipass_when_frozen(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    import engine._paths as paths_mod

    work_dir = tmp_path / "cwd"
    work_dir.mkdir()
    monkeypatch.chdir(work_dir)
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(tmp_path / "_internal"), raising=False)

    reloaded = importlib.reload(paths_mod)
    try:
        assert reloaded.PROJECT_ROOT == tmp_path / "_internal"
        assert reloaded.BUNDLED_DATA_DIR == tmp_path / "_internal" / "data"
        assert reloaded.DATA_DIR == work_dir / "data"
    finally:
        monkeypatch.delattr(sys, "frozen", raising=False)
        monkeypatch.delattr(sys, "_MEIPASS", raising=False)
        importlib.reload(paths_mod)


def test_cli_portable_option_sets_portable_mode(monkeypatch: pytest.MonkeyPatch) -> None:
    from engine import _paths
    from engine.cli.main import app

    runner = CliRunner()
    result = runner.invoke(app, ["--portable", "games"])
    assert result.exit_code == 0, result.output
    assert _paths.is_portable_mode() is True


def test_filter_registry_discovers_without_source_py_files(monkeypatch: pytest.MonkeyPatch) -> None:
    from engine.modules.filters import VectorRegistry

    reg = VectorRegistry()
    # Simulate a frozen PYZ layout where Path(__file__).parent.glob("tier*.py") finds no .py files.
    monkeypatch.setattr(Path, "glob", lambda self, pattern: iter(()))

    reg._discover()
    assert len(reg._module_map) > 10
    assert any(uid.startswith("structural_") for uid in reg._module_map)


def test_i18n_loads_catalogs_outside_repo_cwd(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from engine import i18n

    monkeypatch.chdir(tmp_path)
    i18n._catalogs.clear()
    en = i18n._load_catalog("en")
    pt = i18n._load_catalog("pt_br")
    assert isinstance(en, dict) and len(en) > 0
    assert isinstance(pt, dict) and len(pt) > 0


def test_bundled_assets_resolve_outside_repo_cwd(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from engine._paths import get_bundled_data_file

    monkeypatch.chdir(tmp_path)
    assert get_bundled_data_file("registry.yaml").is_file()
    assert get_bundled_data_file("pricing_and_multiple_bets.yaml").is_file()
    assert get_bundled_data_file("drawings/BrazilMegaSenaBR660.Txt").is_file()


def test_cli_spec_exists_and_excludes_gui_and_torch() -> None:
    from engine._paths import PROJECT_ROOT

    spec_path = PROJECT_ROOT / "packaging" / "p4lottery-cli.spec"
    assert spec_path.exists()
    content = spec_path.read_text(encoding="utf-8")
    assert "engine" in content and "main.py" in content
    assert "console=True" in content
    assert "exclude_binaries=True" in content
    assert '"PySide6"' in content
    assert '"torch"' in content
    assert 'name="p4lottery"' in content
