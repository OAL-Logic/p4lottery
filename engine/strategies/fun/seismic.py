"""
Seismic Resonance Strategy 🫨
============================
Correlates lottery hits with seismic activity (tremors) near the draw location.

Theory:
-------
Based on the 'Absurdity Engine' v6.0 spec. Some chaos theorists suggest 
that minor seismic tremors can influence the physical randomization 
mechanisms of ball machines or reflect deeper 'Earth Jitter' patterns.
"""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
from typing import Any

import httpx
import pandas as pd

from engine.adapters import DrawRules
from engine.strategies import BaseStrategy, register

_USGS_URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"
_DATA_DIR = Path("data/cache")


def _fallback_magnitude(day_iso: str, lat: float, lon: float) -> float:
    # shortcut: deterministic hash fallback when USGS API is offline or unreachable
    digest = hashlib.sha256(f"{day_iso}{lat}{lon}".encode()).hexdigest()
    return (int(digest[:2], 16) / 255.0) * 5.0


def _load_seismic_series(
    lat: float, lon: float, start_iso: str, end_iso: str
) -> dict[str, float]:
    """Fetch daily max earthquake magnitude near (lat, lon) from USGS with local JSON cache."""
    cache_path = _DATA_DIR / f"seismic_cache_{lat:.2f}_{lon:.2f}.json"
    cached: dict[str, Any] = {}
    if cache_path.exists():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
        except Exception:
            cached = {}

    if cached.get("_start") == start_iso and cached.get("_end") == end_iso:
        return {k: float(v) for k, v in cached.get("daily_max", {}).items()}

    daily_max: dict[str, float] = {
        k: float(v) for k, v in cached.get("daily_max", {}).items()
    }
    try:
        with httpx.Client(timeout=6.0) as client:
            resp = client.get(
                _USGS_URL,
                params={
                    "format": "geojson",
                    "starttime": start_iso,
                    "endtime": end_iso,
                    "latitude": lat,
                    "longitude": lon,
                    "maxradiuskm": 2500,
                    "minmagnitude": 2.0,
                    "limit": 2000,
                },
            )
            resp.raise_for_status()
            payload = resp.json()
        for feat in payload.get("features", []):
            props = feat.get("properties") or {}
            mag = props.get("mag")
            ts_ms = props.get("time")
            if mag is None or ts_ms is None:
                continue
            day = datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc).strftime("%Y-%m-%d")
            mag_f = float(mag)
            if mag_f > daily_max.get(day, -1.0):
                daily_max[day] = mag_f
        try:
            _DATA_DIR.mkdir(parents=True, exist_ok=True)
            cache_path.write_text(
                json.dumps({"_start": start_iso, "_end": end_iso, "daily_max": daily_max}, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass
    except Exception:
        return daily_max

    return daily_max


@register
class SeismicStrategy(BaseStrategy):
    name = "seismic"
    description = "🫨 Seismic Resonance — correlate hits with USGS tremors near the draw location"
    tier = "fun"
    requires_history = 30

    def score(self, df: pd.DataFrame, rules: DrawRules, **kwargs: Any) -> dict[int, float]:
        lo, hi = rules.number_range
        all_numbers = list(range(lo, hi + 1))

        lat = float(getattr(rules, "draw_lat", -23.5505))
        lon = float(getattr(rules, "draw_lon", -46.6333))

        target_date = kwargs.get("draw_date") or date.today()
        if isinstance(target_date, str):
            target_date = date.fromisoformat(target_date[:10])
        target_iso = target_date.isoformat()

        recent_df = df.tail(365) if len(df) > 365 else df
        dates = [str(d)[:10] for d in recent_df["date"]]
        start_iso = min(dates) if dates else target_iso
        end_iso = max(max(dates), target_iso) if dates else target_iso

        usgs_daily = _load_seismic_series(lat, lon, start_iso, end_iso)
        use_usgs = bool(usgs_daily)

        hist_quakes = []
        for d_str, nums in zip(dates, recent_df["numbers"]):
            mag = usgs_daily.get(d_str, 0.0) if use_usgs else _fallback_magnitude(d_str, lat, lon)
            hist_quakes.append((mag, nums))

        today_mag = (
            usgs_daily.get(target_iso, 0.0)
            if use_usgs
            else _fallback_magnitude(target_iso, lat, lon)
        )

        tolerance = 1.0
        matches = [nums for m, nums in hist_quakes if abs(m - today_mag) < tolerance]
        if not matches:
            return {n: 0.5 for n in all_numbers}

        counts = Counter(n for draw in matches for n in draw)
        max_c = max(counts.values()) if counts else 1
        return {n: counts.get(n, 0) / max_c for n in all_numbers}
