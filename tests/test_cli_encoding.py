"""Tests for UTF-8 stdio reconfiguration on legacy Windows cp1252 consoles."""

from __future__ import annotations

import io
import os
import subprocess
import sys

import pytest


def test_configure_utf8_stdio_reconfigures_cp1252_streams(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from engine.cli.main import _configure_utf8_stdio

    stdout_buf = io.BytesIO()
    stderr_buf = io.BytesIO()
    fake_stdout = io.TextIOWrapper(stdout_buf, encoding="cp1252", errors="strict")
    fake_stderr = io.TextIOWrapper(stderr_buf, encoding="cp1252", errors="strict")

    monkeypatch.setattr(sys, "stdout", fake_stdout)
    monkeypatch.setattr(sys, "stderr", fake_stderr)

    _configure_utf8_stdio()

    assert fake_stdout.encoding.lower() == "utf-8"
    assert fake_stdout.errors == "replace"
    assert fake_stderr.encoding.lower() == "utf-8"
    assert fake_stderr.errors == "replace"

    # Printing emojis that fail on cp1252 must now succeed cleanly.
    fake_stdout.write("⭐ Primary Golden Path 🚀 🏛️\n")
    fake_stdout.flush()
    assert "Primary Golden Path" in stdout_buf.getvalue().decode("utf-8")


def test_configure_utf8_stdio_ignores_non_reconfigurable_streams(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from engine.cli.main import _configure_utf8_stdio

    class _BrokenStream:
        def reconfigure(self, **kwargs: object) -> None:
            raise OSError("cannot reconfigure")

    monkeypatch.setattr(sys, "stdout", io.StringIO())
    monkeypatch.setattr(sys, "stderr", _BrokenStream())

    # Must not raise even when stdout lacks reconfigure or stderr raises.
    _configure_utf8_stdio()


def test_cli_help_succeeds_under_cp1252_pythonioencoding() -> None:
    env = os.environ.copy()
    env.pop("PYTHONUTF8", None)
    env["PYTHONIOENCODING"] = "cp1252"

    proc = subprocess.run(
        [sys.executable, "-m", "engine.cli.main", "--help"],
        env=env,
        capture_output=True,
        timeout=30,
    )

    stdout_text = proc.stdout.decode("utf-8", errors="replace")
    stderr_text = proc.stderr.decode("utf-8", errors="replace")

    assert proc.returncode == 0, f"stderr:\n{stderr_text}\nstdout:\n{stdout_text}"
    assert "UnicodeEncodeError" not in stderr_text
    assert "Usage:" in stdout_text or "lottery" in stdout_text.lower()
