"""Equivalence of the calibration service with the run recorded before the move (R4, R6, R7).

The goldens in `fixtures/calibration/golden_pre_change.json` come from commit
`d55d5b4`, before any calibration code moved to `engine/services`. The history
is synthetic. These tests read frozen history, block the network, and leave
every file under `data/` unchanged.
"""

from __future__ import annotations

from dataclasses import asdict

import pytest

import calibration_frozen as cf
from engine.services.calibration import run_calibration

GOLDEN = cf.load_golden()
WINDOWS = {"w30": 30, "w50": 50}


@pytest.fixture(autouse=True)
def offline_and_data_untouched():
    before = cf.data_stat_snapshot()
    with cf.block_network():
        yield
    assert cf.data_stat_snapshot() == before, "a calibration test changed a file under data/"


def assert_rows_equal(actual: list[dict], expected: list[dict]) -> None:
    """Compare rows figure by figure: exact for names and counts, tight tolerance for floats."""
    assert [r["name"] for r in actual] == [r["name"] for r in expected]
    for got, want in zip(actual, expected):
        assert got.keys() == want.keys()
        for key, value in want.items():
            if isinstance(value, float):
                assert got[key] == pytest.approx(value, rel=1e-12, abs=1e-12), (want["name"], key)
            else:
                assert got[key] == value, (want["name"], key)


@pytest.mark.parametrize("game", sorted(cf.GAMES))
@pytest.mark.parametrize("tag", sorted(WINDOWS))
def test_service_rows_equal_the_recorded_rows(game, tag):
    result = run_calibration(
        game,
        draws=5,
        strategies=cf.EXACT_STRATEGIES,
        window=WINDOWS[tag],
        history=cf.load_history(game),
    )
    assert_rows_equal([asdict(r) for r in result.rows], GOLDEN["rows"][tag][game])


@pytest.mark.parametrize("game", sorted(cf.GAMES))
@pytest.mark.parametrize("tag", sorted(WINDOWS))
def test_cli_rows_equal_the_recorded_rows(game, tag, tmp_path):
    args = ["--strategies", cf.EXACT_STRATEGIES, *GOLDEN["cli_args"][tag]]
    code, _out, captured = cf.run_calibrate_cli(game, args, tmp_path)
    assert code == 0
    assert len(captured) == 1 and captured[0][0] == game
    assert_rows_equal(captured[0][1], GOLDEN["rows"][tag][game])


def test_window_30_leaves_no_row_for_strategies_that_need_50_draws():
    """`markov`, `spectral` and `monte_carlo` raise below 50 draws, so no row appears."""
    for game in cf.GAMES:
        names = [r["name"] for r in GOLDEN["rows"]["w30"][game]]
        assert "markov" not in names and "spectral" not in names


@pytest.mark.parametrize("game", sorted(cf.GAMES))
def test_monte_carlo_row_has_the_expected_structure(game):
    """`monte_carlo` is not seeded, so only the structure is checked."""
    result = run_calibration(game, draws=5, strategies="monte_carlo", window=50, history=cf.load_history(game))
    assert [r.name for r in result.rows] == ["monte_carlo"]
    row = result.rows[0]
    assert 0 < row.n <= 5
    assert 0 <= row.best <= result.pick_count
    assert 0 <= row.mean_hits <= result.pick_count
    assert GOLDEN["monte_carlo_w50"][game][0]["n"] == 5


def _cli_case(name: str) -> tuple[str, list[str]]:
    case = GOLDEN["cli"][name]
    args = list(case["args"])
    if name == "unknown_game":
        return args[0], args[1:]
    return "br/lotofacil", args


@pytest.mark.parametrize(
    "name", ["happy", "happy_w50", "skipped_ok", "no_valid", "too_few_draws", "no_results", "unknown_game"]
)
def test_cli_text_equals_the_recording(name, tmp_path):
    game, args = _cli_case(name)
    code, out, _captured = cf.run_calibrate_cli(game, args, tmp_path)
    if name == "unknown_game":
        out = cf.normalize_unknown_game(out)
    assert code == GOLDEN["cli"][name]["exit_code"]
    assert out == GOLDEN["cli"][name]["output"]


def test_cli_export_equals_the_recording_except_the_date(tmp_path):
    case = GOLDEN["cli"]["export"]
    export = tmp_path / "report.md"
    args = [str(export) if a == "<EXPORT_PATH>" else a for a in case["args"]]
    code, out, _captured = cf.run_calibrate_cli("br/lotofacil", args, tmp_path)
    assert code == case["exit_code"]
    assert cf.normalize_report(out, export) == case["output"]
    assert cf.normalize_report(export.read_text(encoding="utf-8")) == case["report"]
