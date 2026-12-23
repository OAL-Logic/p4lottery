"""Unit tests for SeismicStrategy (USGS + offline fallback) and space_weather NOAA parsing."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from unittest.mock import MagicMock

import pandas as pd
import pytest

from engine.adapters import DrawRules
from engine.cli.commands import space_weather as sw
from engine.strategies.fun import seismic as seismic_mod


def _fake_df(lo: int, hi: int, k: int, n_draws: int = 35) -> pd.DataFrame:
    rows = []
    for i in range(n_draws):
        nums = [lo + ((i + j) % (hi - lo + 1)) for j in range(k)]
        rows.append({"date": f"2026-11-{(i % 28) + 1:02d}", "numbers": sorted(nums)})
    return pd.DataFrame(rows)


@pytest.mark.parametrize(
    "name,lo,hi,k",
    [
        ("Mega-Sena", 1, 60, 6),
        ("Lotofacil", 1, 25, 15),
        ("Powerball", 1, 69, 5),
    ],
)
def test_seismic_strategy_usgs_and_offline_fallback_across_archetypes(monkeypatch, tmp_path, name, lo, hi, k):
    monkeypatch.setattr(seismic_mod, "_DATA_DIR", tmp_path)
    rules = DrawRules(name=name, number_range=(lo, hi), pick_count=k)
    df = _fake_df(lo, hi, k)
    strat = seismic_mod.SeismicStrategy()

    # 1. Mocked live USGS GeoJSON response
    ts_ms = int(datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc).timestamp() * 1000)
    mock_resp = MagicMock()
    mock_resp.json.return_value = {
        "features": [{"properties": {"mag": 4.2, "time": ts_ms}}],
    }
    mock_client = MagicMock()
    mock_client.__enter__.return_value.get.return_value = mock_resp
    monkeypatch.setattr(seismic_mod.httpx, "Client", lambda **_: mock_client)

    scores_usgs = strat.score(df, rules, draw_date="2026-11-10")
    assert set(scores_usgs.keys()) == set(range(lo, hi + 1))
    assert all(0.0 <= v <= 1.0 for v in scores_usgs.values())
    assert list(tmp_path.glob("seismic_cache_*.json"))

    # 2. Offline fallback when USGS fails and no cache exists
    monkeypatch.setattr(seismic_mod, "_DATA_DIR", tmp_path / "empty")
    failing_client = MagicMock()
    failing_client.__enter__.return_value.get.side_effect = RuntimeError("offline")
    monkeypatch.setattr(seismic_mod.httpx, "Client", lambda **_: failing_client)

    scores_offline = strat.score(df, rules, draw_date="2026-11-10")
    assert set(scores_offline.keys()) == set(range(lo, hi + 1))
    assert all(0.0 <= v <= 1.0 for v in scores_offline.values())


def test_space_weather_parses_new_noaa_schema(monkeypatch):
    def fake_get(url):
        r = MagicMock()
        if "k-index" in url:
            r.json.return_value = [{"time_tag": "2026-12-23T09:00:00", "Kp": 2.33}]
        else:
            r.json.return_value = [{"proton_speed": 412, "time_tag": "2026-12-23T09:00:00Z"}]
        return r

    mock_client = MagicMock()
    mock_client.__enter__.return_value.get.side_effect = fake_get
    monkeypatch.setattr(sw.httpx, "Client", lambda **_: mock_client)

    res = sw.fetch_space_weather()
    assert res["kp"] == pytest.approx(2.33)
    assert res["solar_wind"] == pytest.approx(412.0)
    assert "kp_error" not in res
    assert "solar_wind_error" not in res


def test_space_weather_preserves_cache_on_noaa_failure(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    cache = data_dir / "solar_k_index.json"
    cache.write_text(json.dumps({"2026-12-23": 2.67}), encoding="utf-8")

    monkeypatch.setattr(sw, "fetch_space_weather", lambda: {"kp_error": "timeout"})
    sw.space_weather(update_cache=True)

    saved = json.loads(cache.read_text(encoding="utf-8"))
    assert saved["2026-12-23"] == pytest.approx(2.67)
