"""Generate the synthetic draw histories for the calibration equivalence tests.

The draws are synthetic. A fixed seed produces them. They are not real lottery
results, and they carry no third-party data. Run this script once to rewrite
the three `history_*.json` files. Do not run it again after the goldens are
recorded, because the goldens depend on these exact draws.

    python3 tests/fixtures/calibration/generate_history.py
"""

from __future__ import annotations

import json
import random
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
N_DRAWS = 60

# game id -> (file slug, seed, first draw id, first date, days between draws,
#             pool low, pool high, pick count, bonus pool high, bonus count)
GAMES = {
    "br/mega-sena": ("mega_sena", 20260101, 3000, date(2026, 1, 3), 3, 1, 60, 6, 0, 0),
    "br/lotofacil": ("lotofacil", 20260102, 3600, date(2026, 1, 1), 1, 1, 25, 15, 0, 0),
    "us/powerball": ("powerball", 20260103, 1000, date(2026, 1, 3), 3, 1, 69, 5, 26, 1),
}


def build(game: str) -> dict:
    slug, seed, first_id, first_date, step, lo, hi, pick, bonus_hi, bonus_n = GAMES[game]
    rng = random.Random(seed)
    draws = []
    for i in range(N_DRAWS):
        numbers = sorted(rng.sample(range(lo, hi + 1), pick))
        bonus = sorted(rng.sample(range(1, bonus_hi + 1), bonus_n)) if bonus_n else []
        draws.append(
            {
                "draw_id": first_id + i,
                "draw_date": (first_date + timedelta(days=step * i)).isoformat(),
                "numbers": numbers,
                "bonus": bonus,
            }
        )
    return {
        "synthetic": True,
        "note": "Synthetic draws from a fixed seed. Not real lottery results.",
        "game": game,
        "seed": seed,
        "draws": draws,
    }


def main() -> None:
    for game, spec in GAMES.items():
        path = HERE / f"history_{spec[0]}.json"
        path.write_text(json.dumps(build(game), indent=1) + "\n", encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
