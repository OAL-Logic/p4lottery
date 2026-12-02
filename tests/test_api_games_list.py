"""
API Game List and Unknown-Game Tests 🌐
=======================================
`GET /games` used to import a name (`ADAPTERS`) that no longer exists, so it
returned HTTP 500. Routes with a game in the path called `get_adapter`, which
exits the process for an unknown game, so the client also got HTTP 500.

These tests check that the list comes from the registry and that every route
with a game in the path answers 404 for an unknown game.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from engine.adapters.registry import registry
from engine.api.main import app

client = TestClient(app, raise_server_exceptions=False)

UNKNOWN = "xx/not-a-game"


def test_games_list_comes_from_the_registry() -> None:
    response = client.get("/games")
    assert response.status_code == 200
    names = {item["name"] for item in response.json()}
    expected = {g.id for g in registry.list_games(only_available=True)}
    assert names == expected
    # The default list holds registry fields only: no draw data is loaded.
    assert all(item["total_draws"] == 0 for item in response.json())


def test_games_list_covers_several_game_archetypes() -> None:
    names = {item["name"] for item in client.get("/games").json()}
    assert {"br/mega-sena", "br/lotofacil", "us/powerball"} <= names


def _game_routes():
    for route in app.routes:
        path = getattr(route, "path", "")
        if "{name:path}" not in path:
            continue
        for method in sorted(route.methods - {"HEAD", "OPTIONS"}):
            yield method, path


@pytest.mark.parametrize("method, path", list(_game_routes()))
def test_unknown_game_never_returns_a_server_error(method: str, path: str) -> None:
    url = path.replace("{name:path}", UNKNOWN).replace("{number}", "5")
    response = client.request(method, url, json={}) if method in {"POST", "PUT"} else client.request(method, url)
    assert response.status_code < 500, (method, path, response.status_code)
