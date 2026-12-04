#!/usr/bin/env python3
"""
Export `DrawRulesV1` JSON for the 10 web launch adapters.

This file is a build-time generator for `web/`. It is not a CLI product: `./p4lottery` stays the
only CLI. It reads `engine/adapters/registry.py` as the single source of truth for game rules. It
needs the engine's Python dependencies, because the registry imports PyYAML.

Outputs (default `--out web/public/data`):
    <out>/rules/<cc>-<game>.json    DrawRulesV1 per launch adapter
    <out>/rules/index.json          {"slugs": [...]} in launch order

The canonical internal key is `<cc>/<game>`. The `<cc>-<game>` form appears only in file names.
The web contract test checks that each file name equals `toUrlSlug(rules.slug)`.

Usage:
    python3 web/scripts/export-draw-rules.py [--out web/public/data]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from engine.adapters.registry import registry  # noqa: E402

LAUNCH_SLUGS = [
    "br/mega-sena",
    "br/lotofacil",
    "br/quina",
    "br/lotomania",
    "br/dupla-sena",
    "br/dia-de-sorte",
    "br/mais-milionaria",
    "us/powerball",
    "us/mega-millions",
    "eu/euro-millions",
]

# Facts that the registry does not hold: multi-pick limits, matrix eras, categorical pools.
MAX_PICK = {"br/dupla-sena": 15, "br/dia-de-sorte": 15}
ERAS: dict[str, list[dict[str, Any]]] = {
    "us/powerball": [
        {"id": "era-2002", "effectiveFrom": "2002-10-09", "mainMax": 53, "bonusMax": 42},
        {"id": "era-2009", "effectiveFrom": "2009-01-07", "mainMax": 59, "bonusMax": 39},
        {"id": "era-2012", "effectiveFrom": "2012-01-15", "mainMax": 59, "bonusMax": 35},
        {"id": "era-2015", "effectiveFrom": "2015-10-07", "mainMax": 69, "bonusMax": 26},
    ],
    "us/mega-millions": [
        {"id": "era-2013", "effectiveFrom": "2013-10-19", "mainMax": 75, "bonusMax": 15},
        {"id": "era-2017", "effectiveFrom": "2017-10-28", "mainMax": 70, "bonusMax": 25},
    ],
    "eu/euro-millions": [
        {"id": "era-2004", "effectiveFrom": "2004-02-13", "mainMax": 50, "bonusMax": 9},
        {"id": "era-2011", "effectiveFrom": "2011-05-10", "mainMax": 50, "bonusMax": 11},
        {"id": "era-2016", "effectiveFrom": "2016-09-24", "mainMax": 50, "bonusMax": 12},
    ],
}
BONUS_IDS = {
    "us/powerball": "powerball",
    "us/mega-millions": "megaball",
    "eu/euro-millions": "stars",
    "br/mais-milionaria": "trevos",
}
MONTHS = [{"code": i, "i18nKey": f"months.{i}"} for i in range(1, 13)]


def url_slug(slug: str) -> str:
    """Return the flat file-name form `<cc>-<game>` of a registered `<cc>/<game>` slug."""
    cc, sep, game = slug.partition("/")
    if not sep or not cc or not game or "/" in game or registry.get_game(slug) is None:
        raise SystemExit(f"Unknown slug {slug}")
    return f"{cc}-{game}"


def build_rules(slug: str) -> dict[str, Any]:
    g = registry.get_game(slug)
    if g is None:
        raise SystemExit(f"Unknown slug {slug}")
    cc = slug.split("/")[0]
    lo = g.number_range_min
    hi = lo + g.pool_size - 1
    max_pick = MAX_PICK.get(slug, g.max_picks or g.pick_count)
    draw_count = g.pick_count
    min_pick = g.pick_count
    main: dict[str, Any] = {"min": lo, "max": hi, "drawCount": draw_count, "minPick": min_pick, "maxPick": max_pick}
    bonus_pools: list[dict[str, Any]] = []
    categorical: list[dict[str, Any]] = []
    draws_per_event = 1
    extra: dict[str, Any] = {}

    if slug == "br/lotomania":
        main.update({"drawCount": 20, "minPick": 50, "maxPick": 50, "zeroPad": 2})
        extra["supportsZeroMatchPrize"] = True
    elif slug == "br/dupla-sena":
        draws_per_event = 2
    elif slug == "br/dia-de-sorte":
        categorical.append({"id": "month", "labelKey": "games.diaDeSorte.month", "values": MONTHS})
    elif g.bonus_count and g.bonus_pool:
        bid = BONUS_IDS.get(slug, "bonus")
        bonus_pools.append(
            {
                "id": bid,
                "min": 1,
                "max": g.bonus_pool,
                "drawCount": g.bonus_count,
                "minPick": g.bonus_count,
                "maxPick": g.bonus_count,
                "labelKey": f"games.bonus.{bid}",
            }
        )

    density = "high" if main["drawCount"] / g.pool_size > 0.3 else "sparse"
    rules: dict[str, Any] = {
        "slug": slug,
        "jurisdiction": cc,
        "displayName": g.name,
        "mainPool": main,
        "bonusPools": bonus_pools,
        "drawsPerEvent": draws_per_event,
        "categoricalPools": categorical,
        "costMultiplier": "binomial",
        "currency": g.currency,
        "ticketCost": g.ticket_price,
        "matrixEras": ERAS.get(slug, []),
        "boardCols": g.board_cols,
        "density": density,
        "drawDays": g.draw_days,
    }
    rules.update(extra)
    return rules


def _write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def export_rules(out_dir: str | Path, slugs: list[str] | None = None) -> list[Path]:
    """Write `rules/<cc>-<game>.json` and `rules/index.json` under `out_dir`. Return the written paths."""
    slugs = list(LAUNCH_SLUGS if slugs is None else slugs)
    rules_dir = Path(out_dir) / "rules"
    written: list[Path] = []
    for slug in slugs:
        rules = build_rules(slug)
        path = rules_dir / f"{url_slug(slug)}.json"
        _write_json(path, rules)
        written.append(path)
    index = rules_dir / "index.json"
    _write_json(index, {"slugs": slugs})
    written.append(index)
    return written


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "web/public/data"))
    args = ap.parse_args(argv)
    for path in export_rules(args.out):
        print(path)


if __name__ == "__main__":
    main()
