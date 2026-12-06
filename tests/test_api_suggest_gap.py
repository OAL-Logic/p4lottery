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


# ── Multi-archetype suggest contract (story 11.4) ────────────────────────────
# Bounds come from `get_adapter(game).rules`, never from game-slug constants.


def test_lotomania_suggest_returns_200_with_full_pick() -> None:
    """S4-a: a pick count (50) above the draw width (20) must not raise HTTP 500."""
    rules = get_adapter("br/lotomania").rules
    response = client.post(
        "/games/br/lotomania/suggest", json={"strategy": "weighted", "count": 2, "seed": 7}
    )
    assert response.status_code == 200, response.text

    data = response.json()
    assert data["strategy_used"] == "weighted"
    assert isinstance(data["confidence"], float)
    tickets = data["tickets"]
    lo, hi = rules.number_range
    assert len(tickets) == 2
    for ticket in tickets:
        assert len(ticket) == rules.pick_count
        assert len(set(ticket)) == rules.pick_count
        assert all(lo <= n <= hi for n in ticket)


def test_lotomania_key_holds_zero_indexed_pool_edges() -> None:
    """S4-b: key numbers at both pool edges, including 0, appear in every ticket."""
    rules = get_adapter("br/lotomania").rules
    lo, hi = rules.number_range
    response = client.post(
        "/games/br/lotomania/suggest",
        json={"strategy": "weighted", "count": 2, "seed": 7, "key": [lo, hi]},
    )
    assert response.status_code == 200, response.text

    tickets = response.json()["tickets"]
    assert len(tickets) == 2
    for ticket in tickets:
        assert lo in ticket and hi in ticket
        assert len(set(ticket)) == len(ticket)
        assert all(lo <= n <= hi for n in ticket)


def test_powerball_suggest_exposes_bonus_tickets() -> None:
    """S4-c: one bonus list per ticket, each inside `rules.bonus_range`."""
    rules = get_adapter("us/powerball").rules
    assert rules.bonus_range is not None and rules.bonus_count > 0
    response = client.post(
        "/games/us/powerball/suggest", json={"strategy": "weighted", "count": 3, "seed": 7}
    )
    assert response.status_code == 200, response.text

    data = response.json()
    assert data["strategy_used"] == "weighted"
    assert isinstance(data["confidence"], float)
    assert len(data["tickets"]) == 3
    bonus = data["bonus_tickets"]
    b_lo, b_hi = rules.bonus_range
    assert len(bonus) == 3
    for balls in bonus:
        assert len(balls) == rules.bonus_count
        assert all(b_lo <= n <= b_hi for n in balls)


@pytest.mark.parametrize("game", ["br/mega-sena", "br/lotofacil"])
def test_suggest_without_bonus_pool_returns_empty_bonus_tickets(game: str) -> None:
    """S4-d: games without a bonus pool return `bonus_tickets == []`; other fields stay."""
    assert get_adapter(game).rules.bonus_range is None
    response = client.post(
        f"/games/{game}/suggest", json={"strategy": "weighted", "count": 2, "seed": 7}
    )
    assert response.status_code == 200, response.text

    data = response.json()
    assert data["bonus_tickets"] == []
    assert data["strategy_used"] == "weighted"
    assert isinstance(data["confidence"], float)
    assert len(data["tickets"]) == 2
    assert isinstance(data["metadata"], dict)


def test_unknown_game_suggest_404_names_the_slug() -> None:
    """S4-g: an unknown game gives HTTP 404 and the detail names the slug."""
    response = client.post("/games/xx/none/suggest", json={"strategy": "weighted", "count": 1})
    assert response.status_code == 404, response.text
    assert "xx/none" in response.json()["detail"]
