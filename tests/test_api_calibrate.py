"""POST /games/{name}/calibrate runs the calibration service in a background task (R2, R3)."""

from __future__ import annotations

import ast
import logging
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

import engine.api.main as api_main
from engine.api.main import app
from engine.services.calibration import CalibrationResult, CalibrationRow, NoValidStrategiesError

client = TestClient(app)
GAME = "br/lotofacil"


def _result() -> CalibrationResult:
    row = CalibrationRow(
        name="weighted", mean_hits=9.2, std=0.4, hit_rate=0.61, lift=1.02, lift_pct=2.2,
        best=10, profit=-17.5, roi=0.0, precision=0.0, n=5,
    )
    return CalibrationResult(
        game_name="Lotofácil", strategies=["weighted"], n_targets=5, baseline=9.0,
        pick_count=15, pool_size=25, currency="BRL", rows=[row],
    )


@pytest.fixture
def service(monkeypatch):
    mock = MagicMock(return_value=_result())
    monkeypatch.setattr(api_main, "run_calibration", mock)
    return mock


def test_endpoint_starts_the_service_once_and_answers_at_once(service):
    response = client.post(f"/games/{GAME}/calibrate", json={})
    assert response.status_code == 200
    assert response.json() == {"message": f"Calibration started for {GAME}"}
    service.assert_called_once_with(GAME, draws=15, strategies="default", window=50, min_training=30)


def test_endpoint_passes_the_request_fields_to_the_service(service):
    body = {"draws": 7, "strategies": "weighted,markov", "limit": 40, "min_training": 20}
    assert client.post(f"/games/{GAME}/calibrate", json=body).status_code == 200
    service.assert_called_once_with(GAME, draws=7, strategies="weighted,markov", window=40, min_training=20)


def test_endpoint_still_answers_200_for_any_game_name(service):
    """Behavior kept: the endpoint does not check the game before it starts the job."""
    response = client.post("/games/xx/nope/calibrate", json={})
    assert response.status_code == 200
    assert response.json() == {"message": "Calibration started for xx/nope"}


def test_a_failed_job_is_logged_and_does_not_break_the_response(monkeypatch, caplog):
    monkeypatch.setattr(api_main, "run_calibration", MagicMock(side_effect=NoValidStrategiesError(["nonsense"])))
    with caplog.at_level(logging.WARNING, logger="engine.api.main"):
        response = client.post(f"/games/{GAME}/calibrate", json={"strategies": "nonsense"})
    assert response.status_code == 200
    assert "No valid strategies." in caplog.text


def test_the_api_imports_neither_the_game_lookup_nor_the_calibrate_command_from_the_cli():
    source = Path(api_main.__file__).read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("engine.cli"):
            assert node.module != "engine.cli.commands.calibrate"
            assert not (node.module == "engine.cli.utils" and any(a.name == "get_adapter" for a in node.names))
        if isinstance(node, ast.Import):
            assert all(not a.name.startswith("engine.cli.commands.calibrate") for a in node.names)
