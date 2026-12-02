import filecmp
import json
import shutil
import tempfile
import time
from pathlib import Path

import pytest

# Many engine modules write to the repository folders `data/` and `tuned/`
# (draw log, ticket log, inspection files, the draw database, tuned presets).
# The modules build these paths from `__file__`, so a test cannot redirect them
# with one setting. The helpers below copy both folders before the session and
# put them back after it, so a test run leaves no change in tracked files.
_CLOSED_DASHBOARDS: list = []
_RUNTIME_DIRS = ("data", "tuned")
_RUNTIME_SKIP = ("data/model_cache",)  # large, git-ignored, and rebuilt on demand


def _is_skipped(root: Path, path: Path) -> bool:
    rel = path.relative_to(root).as_posix()
    return any(rel == s or rel.startswith(s + "/") for s in _RUNTIME_SKIP)


def _snapshot_runtime_dirs(root: Path, dest: Path) -> None:
    for name in _RUNTIME_DIRS:
        src = root / name
        if src.is_dir():
            shutil.copytree(
                src,
                dest / name,
                ignore=lambda d, names: [n for n in names if _is_skipped(root, Path(d) / n)],
            )


def _restore_runtime_dirs(root: Path, snap: Path) -> None:
    for name in _RUNTIME_DIRS:
        live, saved = root / name, snap / name
        if not saved.is_dir():
            continue
        # 1. Remove files and folders that the session created.
        for path in sorted(live.rglob("*"), key=lambda p: len(p.parts), reverse=True):
            if _is_skipped(root, path) or (saved / path.relative_to(live)).exists():
                continue
            try:
                shutil.rmtree(path) if path.is_dir() else path.unlink()
            except OSError:
                pass
        # 2. Put back every file that the session changed.
        for path in saved.rglob("*"):
            if path.is_dir():
                continue
            target = live / path.relative_to(saved)
            try:
                if not target.exists() or not filecmp.cmp(path, target, shallow=False):
                    target.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(path, target)
            except OSError:
                pass


@pytest.fixture
def close_dashboards(monkeypatch):
    """Close every `ProphetDashboard` that a test creates.

    The dashboard starts a telemetry QThread in its constructor and stops it in
    `closeEvent`. A test that drops the window without closing it makes Qt abort
    the whole process with "QThread: Destroyed while thread is still running".
    """
    from desktop.src.main import ProphetDashboard

    created = []
    original_init = ProphetDashboard.__init__

    def tracking_init(self, *args, **kwargs):
        original_init(self, *args, **kwargs)
        created.append(self)

    monkeypatch.setattr(ProphetDashboard, "__init__", tracking_init)
    # Do not start the real telemetry thread: it connects to a gateway on port 8080.
    monkeypatch.setattr("desktop.src.telemetry.client.TelemetryClient.start", lambda self, *a, **k: None)
    # Skip the matplotlib chart and the statistics table of the analysis tab. With
    # PySide6 6.12 and numpy 2.5, repeated AnalysisTab.update_chart calls corrupt the
    # heap and the process dies (SIGSEGV or SIGABRT) after a few dashboards. The
    # dashboard tests check the window wiring, not the chart. Tests that use an
    # AnalysisTab on its own do not use this fixture and still draw the chart.
    monkeypatch.setattr("desktop.src.tabs.analysis.AnalysisTab.update_chart", lambda self, *a, **k: None)
    yield created

    # Stop the telemetry thread of each window. Keep the windows alive until the end
    # of the session, so that no C++ object is destroyed while a later test runs.
    for window in created:
        window.close()
        window.telemetry_client.wait(5000)
    _CLOSED_DASHBOARDS.extend(created)


@pytest.fixture(scope="session", autouse=True)
def mock_fetch_cooldown():
    import engine
    
    # Pre-import heavy modules on the main thread to prevent PySide6/Shiboken import deadlocks in QThreads during tests
    try:
        import engine.modules.environment
        import engine.modules.cosmic
        import engine.modules.geometry
        import engine.strategies
        import engine.cli.utils
    except ImportError:
        pass

    engine_dir = Path(engine.__file__).resolve().parent
    project_root = engine_dir.parent
    snapshot_dir = Path(tempfile.mkdtemp(prefix="p4lottery-test-data-"))
    _snapshot_runtime_dirs(project_root, snapshot_dir)
    data_dir = project_root / "data"
    cache_dir = data_dir / "cache"
    
    # Write cooldown files to prevent network fetches during tests
    game_slugs = ["lotofacil", "megasena", "quina"]
    for slug in game_slugs:
        cooldown_file = data_dir / f".last_fetch_{slug}"
        try:
            cooldown_file.write_text(str(time.time()))
        except Exception:
            pass
            
    # Write environment jitter cache to prevent solar/seismic network fetches
    cache_file = cache_dir / "env_jitter.json"
    try:
        cache_dir.mkdir(parents=True, exist_ok=True)
        jitter_mock = {
            "timestamp": time.time(),
            "jitter": {
                "kp": 3.0,
                "f107": 120.0,
                "seismic_mag": 0.0,
                "j_solar": 0.0,
                "j_seismic": 0.0,
                "total_boost": 0.0
            }
        }
        cache_file.write_text(json.dumps(jitter_mock))
    except Exception:
        pass
            
    yield
    
    # Clean up cooldown files after session
    for slug in game_slugs:
        cooldown_file = data_dir / f".last_fetch_{slug}"
        if cooldown_file.exists():
            try:
                cooldown_file.unlink()
            except Exception:
                pass
                
    # Clean up mock jitter cache
    if cache_file.exists():
        try:
            cache_file.unlink()
        except Exception:
            pass

    # Undo every other change that the tests made to data/ and tuned/
    try:
        _restore_runtime_dirs(project_root, snapshot_dir)
    finally:
        shutil.rmtree(snapshot_dir, ignore_errors=True)

