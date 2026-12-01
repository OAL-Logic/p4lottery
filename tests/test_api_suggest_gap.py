"""
API Suggest and Gap Endpoint Tests 🎟️
=====================================
POST /games/{name}/suggest and GET /games/{name}/gap/{number} called
``adapter.load_data()``, which no adapter defines, so both returned HTTP 500.
They also returned HTTP 500 for an unknown game, because the CLI helper
``get_adapter`` raises ``typer.Exit`` instead of an HTTP error.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from engine.api.main import app
from engine.cli.utils import get_adapter

client = TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize("game", ["br/lotofacil", "br/mega-sena"])
def test_suggest_returns_valid_tickets(game: str) -> None:
    rules = get_adapter(game).rules
    response = client.post(f"/games/{game}/suggest", json={"strategy": "weighted", "count": 2})
    assert response.status_code == 200, response.text

    tickets = response.json()["tickets"]
    lo, hi = rules.number_range
    assert len(tickets) == 2
    for ticket in tickets:
        assert len(ticket) == rules.pick_count
        assert len(set(ticket)) == len(ticket)
        assert all(lo <= n <= hi for n in ticket)


def test_gap_returns_result_for_the_requested_number() -> None:
    response = client.get("/games/br/lotofacil/gap/5")
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["game"] == "br/lotofacil"
    assert data["number"] == 5


@pytest.mark.parametrize(
    "method, path",
    [
        ("get", "/games/xx/no-such-game/analysis"),
        ("get", "/games/xx/no-such-game/gap/5"),
        ("post", "/games/xx/no-such-game/suggest"),
    ],
)
def test_unknown_game_returns_404(method: str, path: str) -> None:
    kwargs = {"json": {"strategy": "weighted", "count": 1}} if method == "post" else {}
    response = getattr(client, method)(path, **kwargs)
    assert response.status_code == 404, response.text
