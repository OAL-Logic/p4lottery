"""Calibration service: groups, errors, blind testing, ranking, silence and progress (R1, R6, R8, R10, R11).

Most tests use stub strategies, so each figure follows from the frozen history
and a fixed ticket. The history is synthetic (see `fixtures/calibration`).
"""

from __future__ import annotations

from dataclasses import asdict, fields
from pathlib import Path

import pytest

import calibration_frozen as cf
from engine.services import calibration as svc
from engine.services.calibration import (
    CalibrationResult,
    CalibrationRow,
    NoResultsError,
    NoValidStrategiesError,
    NotEnoughHistoryError,
    expand_strategies,
    run_calibration,
)
from engine.services.games import UnknownGameError
from engine.strategies import STRATEGY_PRESETS, list_strategies

GAME = "br/lotofacil"  # 15 of 25; the frozen history has 60 draws with ids 3600..3659
FIRST_ID = 3600


class _Result:
    def __init__(self, tickets):
        self.tickets = tickets


class FixedTicket:
    """A stub strategy that always picks the same numbers."""

    numbers: list[int] = []

    def suggest(self, train_df, rules, count=1, temperature=0.0):
        return _Result([list(self.numbers)])


class LowHalf(FixedTicket):
    numbers = list(range(1, 16))


class HighHalf(FixedTicket):
    numbers = list(range(11, 26))


class MiddleBand(FixedTicket):
    numbers = list(range(5, 20))


class Boom:
    def suggest(self, train_df, rules, count=1, temperature=0.0):
        raise RuntimeError("stub failure")


class Recorder(FixedTicket):
    numbers = list(range(1, 16))
    seen: list[tuple[int, int]] = []

    def suggest(self, train_df, rules, count=1, temperature=0.0):
        Recorder.seen.append((int(train_df["draw_id"].max()), len(train_df)))
        return super().suggest(train_df, rules, count, temperature)


STUBS = {"low": LowHalf, "high": HighHalf, "mid": MiddleBand, "boom": Boom, "recorder": Recorder}


@pytest.fixture
def stubs(monkeypatch):
    """Replace strategy lookup in the service with the stub table; any other name is unknown."""

    def fake_get_strategy(name, **kwargs):
        if name not in STUBS:
            raise KeyError(name)
        return STUBS[name]()

    monkeypatch.setattr(svc, "get_strategy", fake_get_strategy)
    Recorder.seen = []


@pytest.fixture(scope="module")
def history():
    return cf.load_history(GAME)


@pytest.fixture(autouse=True)
def offline():
    with cf.block_network():
        yield


# --- groups and expansion (R8) ---


def test_default_expands_through_the_default_preset():
    assert expand_strategies("default") == list(dict.fromkeys(STRATEGY_PRESETS["default"]))


def test_a_preset_name_expands_to_its_members():
    assert expand_strategies("fast") == list(dict.fromkeys(STRATEGY_PRESETS["fast"]))


def test_all_expands_to_every_registered_strategy():
    assert expand_strategies("all") == list(dict.fromkeys(s["name"] for s in list_strategies()))


def test_each_strategy_appears_once_in_first_seen_order():
    assert expand_strategies("weighted, weighted ,markov,,weighted") == ["weighted", "markov"]
    assert expand_strategies("markov,fast")[0] == "markov"
    assert expand_strategies("markov,fast").count("markov") == 1


def test_the_command_module_holds_no_six_strategy_branch():
    source = (Path(svc.__file__).parent.parent / "cli" / "commands" / "calibrate.py").read_text(encoding="utf-8")
    assert "monte_carlo" not in source and "STRATEGY_PRESETS" not in source


# --- errors (R8) ---


def test_an_unavailable_strategy_is_skipped_and_the_others_run(stubs, history):
    result = run_calibration(GAME, draws=3, strategies="low,nonsense", window=30, history=history)
    assert [r.name for r in result.rows] == ["low"]
    assert result.skipped == ["nonsense"]
    assert result.strategies == ["low"]


def test_no_available_strategy_raises_a_typed_error(stubs, history):
    with pytest.raises(NoValidStrategiesError) as caught:
        run_calibration(GAME, draws=3, strategies="nonsense,other", window=30, history=history)
    assert caught.value.skipped == ["nonsense", "other"]
    assert str(caught.value) == "No valid strategies."


def test_too_little_history_raises_a_typed_error_with_the_counts(stubs, history):
    with pytest.raises(NotEnoughHistoryError) as caught:
        run_calibration(GAME, draws=5, strategies="low,nonsense", window=30, min_training=100, history=history)
    error = caught.value
    assert (error.needed, error.available) == (105, 60)
    assert error.skipped == ["nonsense"]
    assert str(error) == "Not enough draws. Need ≥105, have 60."


def test_no_result_raises_a_typed_error(stubs, history):
    """A window below the minimum training leaves every target draw untested."""
    with pytest.raises(NoResultsError) as caught:
        run_calibration(GAME, draws=5, strategies="low", window=20, min_training=30, history=history)
    assert caught.value.strategies == ["low"] and caught.value.n_targets == 5
    assert str(caught.value) == "No results produced."


def test_an_unknown_game_raises_before_any_strategy_check(stubs, history):
    with pytest.raises(UnknownGameError):
        run_calibration("xx/nope", draws=3, strategies="nonsense", history=history)


# --- blind testing and failures (R6) ---


def test_a_strategy_sees_only_earlier_draws_capped_at_the_window(stubs, history):
    run_calibration(GAME, draws=5, strategies="recorder", window=30, history=history)
    expected = [(FIRST_ID + pos - 1, 30) for pos in range(55, 60)]
    assert Recorder.seen == expected


def test_a_failing_strategy_leaves_no_row_and_other_rows_stay_equal(stubs, history):
    alone = run_calibration(GAME, draws=5, strategies="low", window=30, history=history)
    mixed = run_calibration(GAME, draws=5, strategies="boom,low", window=30, history=history)
    assert [r.name for r in mixed.rows] == ["low"]
    assert mixed.rows == alone.rows
    assert mixed.strategies == ["boom", "low"]


@pytest.mark.parametrize(
    "metric,key",
    [
        ("lift", "lift"),
        ("hits", "mean_hits"),
        ("profit", "profit"),
        ("roi", "roi"),
        ("precision", "precision"),
        ("nonsense", "lift"),
    ],
)
def test_rows_are_ordered_by_the_chosen_metric_highest_first(stubs, history, metric, key):
    result = run_calibration(GAME, draws=5, strategies="low,high,mid", window=30, metric=metric, history=history)
    values = [getattr(r, key) for r in result.rows]
    assert len(values) == 3
    assert values == sorted(values, reverse=True)


def test_an_unknown_metric_ranks_like_lift(stubs, history):
    by_lift = run_calibration(GAME, draws=5, strategies="low,high,mid", window=30, metric="lift", history=history)
    by_other = run_calibration(GAME, draws=5, strategies="low,high,mid", window=30, metric="nonsense", history=history)
    assert [r.name for r in by_other.rows] == [r.name for r in by_lift.rows]


# --- result shape and silence (R10, R11) ---


def test_the_result_is_a_dataclass_with_the_game_facts(stubs, history):
    result = run_calibration(GAME, draws=5, strategies="low,high", window=30, history=history)
    assert isinstance(result, CalibrationResult)
    assert result.game_name == "Lotofácil"
    assert (result.pick_count, result.pool_size, result.currency) == (15, 25, "BRL")
    assert result.n_targets == 5
    assert result.baseline == pytest.approx(15 * 15 / 25)
    assert all(isinstance(r, CalibrationRow) for r in result.rows)


def test_each_row_holds_the_eleven_figures(stubs, history):
    row = run_calibration(GAME, draws=5, strategies="low", window=30, history=history).rows[0]
    assert {f.name for f in fields(row)} == {
        "name", "mean_hits", "std", "hit_rate", "lift", "lift_pct", "best", "profit", "roi", "precision", "n",
    }
    assert row.n == 5 and set(asdict(row)) == {f.name for f in fields(CalibrationRow)}


def test_the_service_writes_nothing_to_the_terminal(stubs, history, capsys):
    run_calibration(GAME, draws=5, strategies="low,boom,nonsense", window=30, history=history)
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err == ""


def test_the_service_reads_the_adapter_when_no_history_is_given(stubs, history, monkeypatch):
    calls = []

    class FakeAdapter:
        rules = cf.adapter_for(GAME).rules

        def fetch(self, limit=None):
            calls.append(limit)
            return history

    monkeypatch.setattr(svc, "get_game_adapter", lambda game_id: FakeAdapter())
    result = run_calibration(GAME, draws=5, strategies="low", window=30)
    assert calls == [None] and result.n_targets == 5


# --- progress (R11) ---


def test_progress_runs_before_each_strategy_on_each_target_draw(stubs, history):
    calls = []
    run_calibration(
        GAME, draws=3, strategies="low,high", window=30, history=history,
        on_progress=lambda position, total, name: calls.append((position, total, name)),
    )
    assert calls == [
        (1, 3, "low"), (1, 3, "high"),
        (2, 3, "low"), (2, 3, "high"),
        (3, 3, "low"), (3, 3, "high"),
    ]


def test_progress_does_not_run_for_a_draw_with_too_little_training(stubs, history):
    calls = []
    with pytest.raises(NoResultsError):
        run_calibration(
            GAME, draws=5, strategies="low", window=20, min_training=30, history=history,
            on_progress=lambda *args: calls.append(args),
        )
    assert calls == []
