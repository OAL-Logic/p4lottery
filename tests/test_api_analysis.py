"""
API Analysis Endpoint Tests 📊
==============================
GET /games/{name}/analysis returned HTTP 500 for every game. The handler
called ``adapter.load_data()``, which no adapter defines, and then read keys
from a ``FrequencyResult`` that is a dataclass and has no such keys.

These tests lock in a real response on four game types: Lotofácil 15/25,
Mega-Sena 6/60, Powerball 5/69 + 1/26, and Lotomania (a large pool).
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from engine.api.main import UNIFORMITY_ALPHA, app
from engine.cli.utils import get_adapter

client = TestClient(app, raise_server_exceptions=False)

GAMES = ["br/lotofacil", "br/mega-sena", "us/powerball", "br/lotomania"]
TOP_N = 10  # default of frequency.analyze()


@pytest.fixture(params=GAMES)
def game(request: pytest.FixtureRequest) -> str:
    name = request.param
    if get_adapter(name).fetch().empty:
        pytest.skip(f"no local draw data for {name}")
    return name


def test_analysis_returns_frequency_summary(game: str) -> None:
    response = client.get(f"/games/{game}/analysis")
    assert response.status_code == 200, response.text

    data = response.json()
    lo, hi = get_adapter(game).rules.number_range
    pool = set(range(lo, hi + 1))

    assert data["game"] == game
    assert data["draw_count"] > 0
    assert len(data["hot_numbers"]) == TOP_N
    assert len(data["cold_numbers"]) == TOP_N
    assert set(data["hot_numbers"]) <= pool
    assert set(data["cold_numbers"]) <= pool
    # The expected frequency comes from the pool size, not from a fixed 60 or 25.
    assert data["expected_frequency"] == pytest.approx(1 / len(pool), abs=1e-6)
    assert 0.0 <= data["chi_squared_p_value"] <= 1.0


def test_is_predictive_means_chi_squared_rejects_uniformity(game: str) -> None:
    data = client.get(f"/games/{game}/analysis").json()
    assert data["is_predictive"] == (data["chi_squared_p_value"] < UNIFORMITY_ALPHA)


def test_unknown_game_returns_404() -> None:
    response = client.get("/games/xx/no-such-game/analysis")
    assert response.status_code == 404
