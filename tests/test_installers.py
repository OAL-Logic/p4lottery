"""Tests for cross-platform standalone CLI installers (packaging/install.sh and packaging/install.ps1)."""

from __future__ import annotations

import functools
import hashlib
import http.server
import os
import platform
import stat
import subprocess
import tarfile
import threading
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
INSTALL_SH = REPO_ROOT / "packaging" / "install.sh"
INSTALL_PS1 = REPO_ROOT / "packaging" / "install.ps1"


def _expected_unix_asset_name() -> str:
    system = platform.system()
    machine = platform.machine().lower()
    if system == "Linux" and machine in ("x86_64", "amd64"):
        return "p4lottery-linux-x86_64.tar.gz"
    if system == "Darwin" and machine in ("arm64", "aarch64"):
        return "p4lottery-macos-arm64.tar.gz"
    if system == "Darwin" and machine in ("x86_64", "amd64"):
        return "p4lottery-macos-x86_64.tar.gz"
    pytest.skip(f"Unsupported host platform for unix installer E2E test: {system}/{machine}")


def _build_mock_release_dir(serve_dir: Path, asset_name: str, *, corrupt_checksum: bool = False) -> Path:
    """Create a fake --onedir p4lottery archive and SHA256SUMS.txt in serve_dir."""
    staging = serve_dir / "_staging" / "p4lottery"
    staging.mkdir(parents=True, exist_ok=True)

    fake_bin = staging / "p4lottery"
    fake_bin.write_text(
        "#!/usr/bin/env bash\n"
        'if [ "${1:-}" = "--help" ]; then\n'
        '    echo "p4lottery mock CLI usage"\n'
        "    exit 0\n"
        "fi\n"
        'echo "p4lottery mock ok"\n',
        encoding="utf-8",
    )
    fake_bin.chmod(fake_bin.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    # Include a bundled data file to verify full --onedir extraction.
    (staging / "registry.yaml").write_text("games: []\n", encoding="utf-8")

    archive_path = serve_dir / asset_name
    with tarfile.open(archive_path, "w:gz") as tar:
        tar.add(staging, arcname="p4lottery")

    digest = hashlib.sha256(archive_path.read_bytes()).hexdigest()
    if corrupt_checksum:
        digest = "0" * 64

    (serve_dir / "SHA256SUMS.txt").write_text(
        f"{digest}  {asset_name}\n",
        encoding="utf-8",
    )
    return archive_path


class _QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        return


@pytest.fixture()
def mock_http_server(tmp_path: Path):
    """Factory fixture that serves a directory over localhost HTTP."""
    servers: list[http.server.ThreadingHTTPServer] = []

    def _start(serve_dir: Path) -> str:
        handler = functools.partial(_QuietHandler, directory=str(serve_dir))
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        servers.append(server)
        host, port = server.server_address
        return f"http://{host}:{port}"

    yield _start

    for srv in servers:
        srv.shutdown()
        srv.server_close()


def test_install_sh_exists_and_passes_bash_syntax_check() -> None:
    assert INSTALL_SH.is_file(), "packaging/install.sh must exist"
    result = subprocess.run(
        ["bash", "-n", str(INSTALL_SH)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, f"bash -n failed:\n{result.stderr}"


@pytest.mark.skipif(platform.system() not in ("Linux", "Darwin"), reason="Unix shell installer test")
def test_install_sh_end_to_end_install_upgrade_and_uninstall(tmp_path: Path, mock_http_server) -> None:
    asset_name = _expected_unix_asset_name()
    serve_dir = tmp_path / "serve"
    serve_dir.mkdir()
    _build_mock_release_dir(serve_dir, asset_name)

    base_url = mock_http_server(serve_dir)
    install_dir = tmp_path / "opt" / "p4lottery"
    bin_dir = tmp_path / "bin"

    env = os.environ.copy()
    env.update(
        {
            "P4LOTTERY_BASE_URL": base_url,
            "P4LOTTERY_INSTALL_DIR": str(install_dir),
            "P4LOTTERY_BIN_DIR": str(bin_dir),
            # Deliberately exclude bin_dir from PATH to verify the PATH hint is printed.
            "PATH": "/usr/local/bin:/usr/bin:/bin",
        }
    )

    # 1. Fresh install
    res = subprocess.run(
        ["bash", str(INSTALL_SH)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0, f"install.sh failed:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}"
    assert "SHA256 checksum verified" in res.stdout
    assert str(bin_dir) in res.stdout, "Expected PATH hint mentioning P4LOTTERY_BIN_DIR"

    installed_bin = install_dir / "p4lottery"
    assert installed_bin.is_file()
    assert os.access(installed_bin, os.X_OK)
    assert (install_dir / "registry.yaml").is_file()

    primary_link = bin_dir / "p4lottery"
    alias_link = bin_dir / "lottery"
    assert primary_link.is_symlink()
    assert primary_link.resolve() == installed_bin.resolve()
    assert alias_link.is_symlink()
    assert alias_link.resolve() == installed_bin.resolve()

    # Running the installed symlink works
    run_res = subprocess.run(
        [str(primary_link), "--help"],
        capture_output=True,
        text=True,
        check=False,
    )
    assert run_res.returncode == 0
    assert "p4lottery mock CLI usage" in run_res.stdout

    # 2. Idempotent re-install (upgrade) over existing install_dir
    res_upgrade = subprocess.run(
        ["bash", str(INSTALL_SH)],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_upgrade.returncode == 0, f"upgrade failed:\n{res_upgrade.stderr}"
    assert installed_bin.is_file()
    assert primary_link.is_symlink()

    # 3. Uninstall
    res_uninstall = subprocess.run(
        ["bash", str(INSTALL_SH), "--uninstall"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_uninstall.returncode == 0, f"uninstall failed:\n{res_uninstall.stderr}"
    assert not install_dir.exists()
    assert not primary_link.exists() and not primary_link.is_symlink()
    assert not alias_link.exists() and not alias_link.is_symlink()


@pytest.mark.skipif(platform.system() not in ("Linux", "Darwin"), reason="Unix shell installer test")
def test_install_sh_preserves_conflicting_lottery_binary(tmp_path: Path, mock_http_server) -> None:
    asset_name = _expected_unix_asset_name()
    serve_dir = tmp_path / "serve"
    serve_dir.mkdir()
    _build_mock_release_dir(serve_dir, asset_name)

    base_url = mock_http_server(serve_dir)
    install_dir = tmp_path / "opt" / "p4lottery"
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(parents=True)

    # Pre-existing unrelated 'lottery' file must not be overwritten or deleted on uninstall.
    existing_lottery = bin_dir / "lottery"
    existing_lottery.write_text("#!/bin/sh\necho custom-tool\n", encoding="utf-8")

    env = os.environ.copy()
    env.update(
        {
            "P4LOTTERY_BASE_URL": base_url,
            "P4LOTTERY_INSTALL_DIR": str(install_dir),
            "P4LOTTERY_BIN_DIR": str(bin_dir),
        }
    )

    res = subprocess.run(["bash", str(INSTALL_SH)], env=env, capture_output=True, text=True, check=False)
    assert res.returncode == 0, res.stderr
    assert not existing_lottery.is_symlink()
    assert "custom-tool" in existing_lottery.read_text(encoding="utf-8")

    res_un = subprocess.run(
        ["bash", str(INSTALL_SH), "--uninstall"],
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert res_un.returncode == 0, res_un.stderr
    assert existing_lottery.is_file(), "Uninstall must not delete an unrelated 'lottery' binary"


@pytest.mark.skipif(platform.system() not in ("Linux", "Darwin"), reason="Unix shell installer test")
def test_install_sh_rejects_checksum_mismatch(tmp_path: Path, mock_http_server) -> None:
    asset_name = _expected_unix_asset_name()
    serve_dir = tmp_path / "serve_bad"
    serve_dir.mkdir()
    _build_mock_release_dir(serve_dir, asset_name, corrupt_checksum=True)

    base_url = mock_http_server(serve_dir)
    install_dir = tmp_path / "opt" / "p4lottery"
    bin_dir = tmp_path / "bin"

    env = os.environ.copy()
    env.update(
        {
            "P4LOTTERY_BASE_URL": base_url,
            "P4LOTTERY_INSTALL_DIR": str(install_dir),
            "P4LOTTERY_BIN_DIR": str(bin_dir),
        }
    )

    res = subprocess.run(["bash", str(INSTALL_SH)], env=env, capture_output=True, text=True, check=False)
    assert res.returncode != 0, "Installer must fail when SHA256 checksum mismatches"
    assert "checksum mismatch" in res.stderr.lower()
    assert not install_dir.exists(), "Install directory must not be created on checksum failure"
    assert not (bin_dir / "p4lottery").exists(), "Symlink must not be created on checksum failure"


def test_install_ps1_structure_and_contract_tokens() -> None:
    assert INSTALL_PS1.is_file(), "packaging/install.ps1 must exist"
    content = INSTALL_PS1.read_text(encoding="utf-8")

    required_tokens = [
        "$ErrorActionPreference = 'Stop'",
        "OAL-Logic/p4lottery",
        "P4LOTTERY_REPO",
        "P4LOTTERY_VERSION",
        "P4LOTTERY_INSTALL_DIR",
        "P4LOTTERY_BASE_URL",
        "[switch]$Uninstall",
        "p4lottery-windows-x86_64.zip",
        "SHA256SUMS.txt",
        "Get-FileHash",
        "SHA256",
        "Expand-P4Zip",
        "tar.exe",
        "ZipFile",
        "System.IO.Compression.FileSystem",
        "p4l-",
        "Protection history",
        "p4lottery.exe",
        "GetEnvironmentVariable('Path', 'User')",
        "SetEnvironmentVariable('Path'",
        "Tls12",
    ]
    for token in required_tokens:
        assert token in content, f"packaging/install.ps1 is missing required token: {token}"

    assert "Expand-Archive" not in content, "packaging/install.ps1 must not use PowerShell 5.1 Expand-Archive"

    # Verify balanced curly braces as a basic structural sanity check.
    assert content.count("{") == content.count("}"), "Unbalanced braces in packaging/install.ps1"
