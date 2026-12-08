"""Game lookup service: typed error, CLI mapping and API mapping (R1, R8, R9)."""

from __future__ import annotations

import pytest
import typer
from fastapi.testclient import TestClient

from engine.api.main import app
from engine.cli.utils import ADAPTER_MAP as CLI_ADAPTER_MAP
from engine.cli.utils import get_adapter
from engine.i18n import get_locale, set_locale
from engine.services.backtest import run_backtest
from engine.services.games import ADAPTER_MAP, UnknownGameError, get_game_adapter

client = TestClient(app)


@pytest.fixture
def english():
    saved = get_locale()
    set_locale("en")
    yield
    set_locale(saved)


def test_lookup_returns_the_adapter_for_a_game_id():
    adapter = get_game_adapter("br/lotofacil")
    assert adapter.rules.pick_count == 15


def test_lookup_resolves_an_alias_to_the_same_adapter_class():
    assert type(get_game_adapter("lotofacil")) is type(get_game_adapter("br/lotofacil"))


def test_lookup_error_names_the_id_and_the_available_ids():
    with pytest.raises(UnknownGameError) as caught:
        get_game_adapter("xx/nope")
    error = caught.value
    assert error.game_id == "xx/nope"
    assert "br/lotofacil" in error.available
    assert "xx/nope" in str(error)
    assert "br/lotofacil" in str(error)


def test_lookup_error_converts_a_non_string_id():
    with pytest.raises(UnknownGameError) as caught:
        get_game_adapter(1)
    assert caught.value.game_id == "1"


def test_lookup_writes_nothing_to_the_terminal(capsys):
    with pytest.raises(UnknownGameError):
        get_game_adapter("xx/nope")
    get_game_adapter("br/lotofacil")
    captured = capsys.readouterr()
    assert captured.out == "" and captured.err == ""


def test_cli_still_exports_the_adapter_map():
    assert CLI_ADAPTER_MAP is ADAPTER_MAP


def test_cli_wrapper_prints_the_existing_message_and_exits_with_code_1(capsys, english):
    with pytest.raises(typer.Exit) as caught:
        get_adapter("xx/nope")
    assert caught.value.exit_code == 1
    out = capsys.readouterr().out
    assert "Lottery 'xx/nope' is not available in the registry." in out
    assert "Available: br/mega-sena" in out


def test_cli_wrapper_returns_the_adapter_for_a_known_game():
    assert type(get_adapter("br/lotofacil")) is type(get_game_adapter("br/lotofacil"))


def test_backtest_service_raises_the_typed_error_for_an_unknown_game():
    with pytest.raises(UnknownGameError):
        run_backtest("xx/nope", prev="1", strategy_names=["weighted"])


def test_backtest_endpoint_answers_404_for_an_unknown_game():
    response = client.post("/games/xx/nope/backtest", json={"strategy": "weighted", "prev": "1"})
    assert response.status_code == 404
    assert response.json() == {"detail": "Unknown or unavailable game: xx/nope"}


def test_backtest_endpoint_keeps_400_for_an_unknown_strategy_on_a_known_game():
    response = client.post("/games/br/lotofacil/backtest", json={"strategy": "not-a-real-strategy", "prev": "1"})
    assert response.status_code == 400


def test_other_endpoints_still_answer_404_for_an_unknown_game():
    response = client.post("/games/xx/nope/check", json={"numbers": [1, 2, 3, 4, 5, 6]})
    assert response.status_code == 404
    assert response.json() == {"detail": "Unknown or unavailable game: xx/nope"}
