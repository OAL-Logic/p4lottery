#!/usr/bin/env python3
"""
Export `DrawRulesV1` JSON, draw snapshots and Python golden-master fixtures for `web/`.

This script is a data exporter only. It reads `engine/adapters/registry.py` and the bundled draw
files. It does not change engine behavior and it is not a CLI product. `./p4lottery` stays the only CLI.

Outputs (default paths):
    web/public/data/rules/<cc>-<game>.json      DrawRulesV1 per launch adapter
    web/public/data/rules/index.json            list of launch slugs
    web/public/data/draws/<cc>-<game>.json      compact draw snapshots (wire format)
    web/tests/fixtures/<cc>-<game>.json         rules + draws + golden values for the parity suite

The golden values use an independent Python implementation (stdlib, numpy, scipy). The web tests
compare the TypeScript engine against them within 1e-9 for deterministic pipelines.
Fixtures use only public draw numbers or synthetic data. They hold no personal data.

Usage:
    python3 scripts/export_web_data.py [--out web/public/data] [--fixtures web/tests/fixtures]
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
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
PARITY_SLUGS = ["br/mega-sena", "br/lotofacil", "us/powerball", "br/lotomania"]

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

DRAW_FILES = {
    "br/mega-sena": "data/drawings/BrazilMegaSenaBR660.Txt",
    "br/quina": "data/drawings/BrazilQuinaBR580.Txt",
    "us/powerball": "data/drawings/PowerballPB553.Txt",
    "us/mega-millions": "data/drawings/MegaMillionsMM570.Txt",
    "eu/euro-millions": "data/drawings/EuroMillionsEURO550.Txt",
}


def url_slug(slug: str) -> str:
    return slug.replace("/", "-")


# ---------------------------------------------------------------------------
# DrawRulesV1
# ---------------------------------------------------------------------------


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


# ---------------------------------------------------------------------------
# Draw snapshots
# ---------------------------------------------------------------------------


def iso(d: str) -> str:
    m, dd, y = d.split("/")
    return f"{int(y):04d}-{int(m):02d}-{int(dd):02d}"


def load_txt(slug: str, rules: dict[str, Any]) -> list[list[Any]]:
    path = ROOT / DRAW_FILES[slug]
    d_main = rules["mainPool"]["drawCount"]
    rows = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        parts = line.split()
        if len(parts) < 1 + d_main or "/" not in parts[0]:
            continue
        nums = [int(x) for x in parts[1:]]
        rows.append((iso(parts[0]), nums))
    rows.sort(key=lambda r: r[0])
    wire = []
    for i, (d, nums) in enumerate(rows, start=1):
        pools = [sorted(nums[:d_main])]
        rest = nums[d_main:]
        for bp in rules["bonusPools"]:
            c = bp["drawCount"]
            pools.append(sorted(rest[:c]))
            rest = rest[c:]
        wire.append([i, d, [pools]])
    return wire


def load_lotofacil() -> list[list[Any]]:
    data = json.loads((ROOT / "data/br_lotofacil.json").read_text(encoding="utf-8"))
    wire = []
    for r in sorted(data, key=lambda r: r["draw_id"]):
        d = r.get("draw_date") or r.get("date")
        wire.append([int(r["draw_id"]), d, [[sorted(r["numbers"])]]])
    return wire


def synthetic_wire(rules: dict[str, Any], n: int, seed: int, start: date) -> list[list[Any]]:
    rng = SplitMix64(seed)
    main = rules["mainPool"]
    items = list(range(main["min"], main["max"] + 1))
    wire = []
    for i in range(n):
        d = date.fromordinal(start.toordinal() + 7 * i)
        wire.append([i + 1, d.isoformat(), [[sorted(sample_k(rng, items, main["drawCount"]))]]])
    return wire


def build_wire(slug: str, rules: dict[str, Any]) -> tuple[list[list[Any]], str]:
    if slug in DRAW_FILES:
        return load_txt(slug, rules), "official"
    if slug == "br/lotofacil":
        return load_lotofacil(), "official"
    return [], "official"


# ---------------------------------------------------------------------------
# SplitMix64 and shared sampling (mirrors web/src/engine/rng.ts)
# ---------------------------------------------------------------------------

M64 = (1 << 64) - 1


class SplitMix64:
    def __init__(self, seed: int):
        self.s = seed & M64

    def next(self) -> int:
        self.s = (self.s + 0x9E3779B97F4A7C15) & M64
        z = self.s
        z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
        return z ^ (z >> 31)

    def float(self) -> float:
        return (self.next() >> 11) / float(1 << 53)

    def int(self, bound: int) -> int:
        return int(self.float() * bound)


def sample_k(rng: SplitMix64, items: list[int], k: int) -> list[int]:
    a = list(items)
    n = len(a)
    kk = min(k, n)
    for i in range(kk):
        j = i + rng.int(n - i)
        a[i], a[j] = a[j], a[i]
    return a[:kk]


# ---------------------------------------------------------------------------
# Golden master (independent implementation of the TS engine definitions)
# ---------------------------------------------------------------------------


def days_of(iso_date: str) -> int:
    y, m, d = (int(x) for x in iso_date.split("-"))
    return (date(y, m, d) - date(1970, 1, 1)).days


def era_info(rules: dict[str, Any]):
    eras = sorted(rules["matrixEras"], key=lambda e: e["effectiveFrom"])
    if not eras:
        b = rules["bonusPools"][0]["max"] if rules["bonusPools"] else None
        eras = [{"id": "era-0", "effectiveFrom": "0000-01-01", "mainMax": rules["mainPool"]["max"], "bonusMax": b}]
    edays = [-10**9 if e["effectiveFrom"].startswith("0000") else days_of(e["effectiveFrom"]) for e in eras]
    return eras, edays


def era_of(day: int, edays: list[int]) -> int:
    e = 0
    for j, ed in enumerate(edays):
        if day >= ed:
            e = j
    return e


def pool_max(rules: dict[str, Any], eras, e: int, p: int) -> int:
    if p == 0:
        return eras[e]["mainMax"]
    if p == 1:
        return eras[e].get("bonusMax") or rules["bonusPools"][0]["max"]
    return rules["bonusPools"][p - 1]["max"]


def pool_def(rules: dict[str, Any], p: int) -> dict[str, Any]:
    return rules["mainPool"] if p == 0 else rules["bonusPools"][p - 1]


def percentile(vals: list[float], p: float) -> float:
    s = sorted(vals)
    n = len(s)
    if n == 0:
        return float("nan")
    if n == 1:
        return float(s[0])
    pos = p / 100 * (n - 1)
    lo = math.floor(pos)
    hi = min(lo + 1, n - 1)
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def pstdev(vals: list[float]) -> float:
    if not vals:
        return 0.0
    m = sum(vals) / len(vals)
    return math.sqrt(sum((v - m) ** 2 for v in vals) / len(vals))


def structure(vals: list[int]) -> dict[str, int]:
    s = sorted(vals)
    diffs = {s[j] - s[i] for i in range(len(s)) for j in range(i + 1, len(s))}
    return {
        "sum": sum(s),
        "odd": sum(1 for v in s if v % 2 != 0),
        "span": s[-1] - s[0] if s else 0,
        "ac": len(diffs) - (len(s) - 1),
        "consecutive": sum(1 for i in range(1, len(s)) if s[i] - s[i - 1] == 1),
    }


def delay_z(delay: int, d: int, size: int) -> float:
    p = d / size
    if p >= 1:
        return 0.0
    mu = (1 - p) / p
    sd = math.sqrt(1 - p) / p
    return (delay - mu) / sd


def band(vals: list[float]) -> dict[str, float]:
    return {"p10": percentile(vals, 10), "p90": percentile(vals, 90), "mean": (sum(vals) / len(vals)) if vals else 0.0, "sd": pstdev(vals)}


def golden_analyze(rules, draws) -> dict[str, Any]:
    from scipy.stats import chi2 as chi2d

    eras, edays = era_info(rules)
    active = len(eras) - 1
    obs = [d for d in draws if era_of(days_of(d["date"]), edays) == active]
    n = len(obs)
    pools = []
    for p in range(1 + len(rules["bonusPools"])):
        pd = pool_def(rules, p)
        size = pool_max(rules, eras, active, p) - pd["min"] + 1
        freq = [0] * size
        last = [-1] * size
        for idx, d in enumerate(obs):
            for v in d["pools"][p]:
                off = v - pd["min"]
                if 0 <= off < size:
                    freq[off] += 1
                    last[off] = idx
        expected = n * pd["drawCount"] / size
        chi2v = sum((f - expected) ** 2 / expected for f in freq) if expected > 0 else 0.0
        df = size - 1
        delay = [n if l < 0 else n - 1 - l for l in last]
        pools.append(
            {
                "size": size,
                "freq": freq,
                "chi2": chi2v,
                "df": df,
                "pValue": float(chi2d.sf(chi2v, df)) if n > 0 else 1.0,
                "delayZ": [delay_z(x, pd["drawCount"], size) for x in delay],
            }
        )
    mets = {k: [] for k in ("sum", "odd", "span", "ac", "consecutive", "repeats")}
    prev = None
    for d in obs:
        vals = sorted(d["pools"][0])
        s = structure(vals)
        for k in ("sum", "odd", "span", "ac", "consecutive"):
            mets[k].append(s[k])
        if prev is not None:
            mets["repeats"].append(sum(1 for v in vals if v in prev))
        prev = set(vals)
    bands = {k: band(v) for k, v in mets.items()}

    # cycles over the main pool
    size = pools[0]["size"]
    mn = rules["mainPool"]["min"]
    seen = [False] * size
    seen_count = 0
    fresh_in_draw: list[int] = []
    completed = 0
    bucket = [0.0] * 5
    for d in obs:
        fresh = 0
        for v in d["pools"][0]:
            off = v - mn
            if 0 <= off < size and not seen[off]:
                seen[off] = True
                seen_count += 1
                fresh += 1
        fresh_in_draw.append(fresh)
        if seen_count == size:
            L = len(fresh_in_draw)
            for pos, f in enumerate(fresh_in_draw):
                bucket[min(4, (pos * 5) // L)] += f / size
            completed += 1
            seen = [False] * size
            seen_count = 0
            fresh_in_draw = []
    remaining = [off + mn for off in range(size) if not seen[off]]
    era_counts = [sum(1 for d in draws if era_of(days_of(d["date"]), edays) == i) for i in range(len(eras))]
    weekday = [0] * 7
    for d in obs:
        weekday[(date.fromisoformat(d["date"]).weekday() + 1) % 7] += 1
    return {
        "observations": n,
        "pools": pools,
        "bands": bands,
        "cycle": {
            "completed": completed,
            "bucketFreshShare": [b / completed if completed else 0.0 for b in bucket],
            "currentLength": len(fresh_in_draw),
            "currentSeen": seen_count,
            "remaining": remaining,
        },
        "eraCounts": era_counts,
        "weekdayCounts": weekday,
        "_obs": obs,
    }


def gauss(z: float) -> float:
    return math.exp(-0.5 * z * z)


def band_score(v: float, p10: float, p90: float) -> float:
    if p10 <= v <= p90:
        return 1.0
    scale = max(p90 - p10, 1) / 2.56
    dist = p10 - v if v < p10 else v - p90
    return gauss(dist / scale)


def golden_rank(rules, draws, ana, ticket_main: list[int]) -> dict[str, Any]:
    main = sorted(ticket_main)
    pool = ana["pools"][0]
    mn = rules["mainPool"]["min"]
    rem = set(ana["cycle"]["remaining"])
    fresh = sum(1 for v in main if v in rem) / len(main)
    target = len(rem) / pool["size"]
    cycle = gauss((fresh - target) / 0.25)
    last = set(draws[-1]["pools"][0]) if draws else set()
    overlap = sum(1 for v in main if v in last)
    rep = ana["bands"]["repeats"]
    repetition = gauss((overlap - rep["mean"]) / max(rep["sd"], 0.5))
    mean_z = sum(pool["delayZ"][v - mn] for v in main) / len(main)
    delay = gauss(mean_z)
    s = structure(main)
    b = ana["bands"]
    parts = [band_score(s[k], b[k]["p10"], b[k]["p90"]) for k in ("sum", "odd", "span", "ac")]
    structure_s = sum(parts) / 4
    score = 100 * (0.3 * cycle + 0.25 * repetition + 0.2 * delay + 0.25 * structure_s)
    return {"ticket": main, "score": score, "pillars": {"cycle": cycle, "repetition": repetition, "delay": delay, "structure": structure_s}}


def comb(n: int, k: int) -> int:
    return math.comb(n, k) if 0 <= k <= n else 0


def golden_odds(rules, picks: int) -> list[dict[str, Any]]:
    eras, _ = era_info(rules)
    active = len(eras) - 1
    n_main = pool_max(rules, eras, active, 0) - rules["mainPool"]["min"] + 1
    d = rules["mainPool"]["drawCount"]
    main_ways = {j: comb(picks, j) * comb(n_main - picks, d - j) for j in range(d + 1) if comb(picks, j) * comb(n_main - picks, d - j) > 0}
    total = comb(n_main, d)
    bonus_ways = {0: 1}
    for i, bp in enumerate(rules["bonusPools"]):
        size = pool_max(rules, eras, active, i + 1) - bp["min"] + 1
        n = bp["minPick"]
        w = {j: comb(n, j) * comb(size - n, bp["drawCount"] - j) for j in range(bp["drawCount"] + 1)}
        w = {j: x for j, x in w.items() if x > 0}
        total *= comb(size, bp["drawCount"])
        nxt: dict[int, int] = {}
        for a, wa in bonus_ways.items():
            for b, wb in w.items():
                nxt[a + b] = nxt.get(a + b, 0) + wa * wb
        bonus_ways = nxt
    out = []
    for j, wj in main_ways.items():
        for b, wb in bonus_ways.items():
            out.append({"key": f"{j}+{b}", "ways": str(wj * wb), "total": str(total)})
    return out


def golden_ever_won(rules, draws, ticket: list[list[int]]) -> dict[str, Any]:
    eras, edays = era_info(rules)
    sets = [set(p) for p in ticket]
    combined: dict[str, int] = {}
    eligible = 0
    skipped = 0
    for d in draws:
        e = era_of(days_of(d["date"]), edays)
        ok = True
        for p, vals in enumerate(ticket):
            for v in vals:
                if v > pool_max(rules, eras, e, p) or v < pool_def(rules, p)["min"]:
                    ok = False
        if not ok:
            skipped += 1
            continue
        eligible += 1
        main = sum(1 for v in d["pools"][0] if v in sets[0])
        bonus = 0
        for p in range(1, len(d["pools"])):
            bonus += sum(1 for v in d["pools"][p] if v in sets[p])
        key = f"{main}+{bonus}"
        combined[key] = combined.get(key, 0) + 1
    return {"eligible": eligible, "skippedByEra": skipped, "combined": combined}


def golden_backtest(rules, draws, strategy: str) -> dict[str, Any]:
    eras, edays = era_info(rules)
    mn = rules["mainPool"]["min"]
    max_size = rules["mainPool"]["max"] - mn + 1
    pick = rules["mainPool"]["drawCount"]
    n = len(draws)
    W = max(1, math.floor(n * 0.5))
    freq = [0] * max_size
    last = [-1] * max_size

    def feed(idx: int):
        for v in draws[idx]["pools"][0]:
            off = v - mn
            if 0 <= off < max_size:
                freq[off] += 1
                last[off] = idx

    for idx in range(min(W, n)):
        feed(idx)
    hist = [0] * (pick + 1)
    total = 0
    tested = 0
    for idx in range(W, n):
        e = era_of(days_of(draws[idx]["date"]), edays)
        size = eras[e]["mainMax"] - mn + 1
        cand = list(range(size))
        if strategy == "hot":
            cand.sort(key=lambda o: (-freq[o], o))
        else:
            cand.sort(key=lambda o: (-(idx - last[o]), o))
        tick = set(cand[:pick])
        hits = sum(1 for v in draws[idx]["pools"][0] if (v - mn) in tick)
        hist[hits] += 1
        total += hits
        tested += 1
        feed(idx)
    return {"strategy": strategy, "tested": tested, "hitHistogram": hist, "meanHits": total / tested if tested else 0.0}


def golden_generate(rules, fixed: list[int], excluded: list[int], count: int, seed: int) -> list[list[list[int]]]:
    rng = SplitMix64(seed)
    eras, _ = era_info(rules)
    active = len(eras) - 1
    main = rules["mainPool"]
    size = pool_max(rules, eras, active, 0) - main["min"] + 1
    allv = list(range(main["min"], main["min"] + size))
    fx = [v for v in dict.fromkeys(fixed) if v not in excluded]
    variable = [v for v in allv if v not in excluded and v not in fx]
    need = main["minPick"] - len(fx)
    tickets = []
    for _ in range(count):
        cand = sorted(fx + sample_k(rng, variable, need))
        pools = [cand]
        for i, bp in enumerate(rules["bonusPools"]):
            bsize = pool_max(rules, eras, active, i + 1) - bp["min"] + 1
            bpool = list(range(bp["min"], bp["min"] + bsize))
            pools.append(sorted(sample_k(rng, bpool, bp["minPick"])))
        tickets.append(pools)
    return tickets


def golden_monte_carlo(rules, ticket: list[list[int]], trials: int, seed: int) -> dict[str, Any]:
    rng = SplitMix64(seed)
    eras, _ = era_info(rules)
    active = len(eras) - 1
    n_pools = 1 + len(rules["bonusPools"])
    sizes = [pool_max(rules, eras, active, p) - pool_def(rules, p)["min"] + 1 for p in range(n_pools)]
    draws = [rules["mainPool"]["drawCount"]] + [b["drawCount"] for b in rules["bonusPools"]]
    mins = [pool_def(rules, p)["min"] for p in range(n_pools)]
    bufs = [list(range(s)) for s in sizes]
    marks = []
    for p in range(n_pools):
        m = [0] * sizes[p]
        for v in ticket[p]:
            m[v - mins[p]] = 1
        marks.append(m)
    hist: dict[str, int] = {}
    total_hits = 0
    for _ in range(trials):
        main_hits = 0
        bonus_hits = 0
        for p in range(n_pools):
            buf = bufs[p]
            n = sizes[p]
            h = 0
            for i in range(draws[p]):
                j = i + rng.int(n - i)
                buf[i], buf[j] = buf[j], buf[i]
                h += marks[p][buf[i]]
            if p == 0:
                main_hits = h
            else:
                bonus_hits += h
        key = f"{main_hits}+{bonus_hits}"
        hist[key] = hist.get(key, 0) + 1
        total_hits += main_hits
    return {"trials": trials, "histogram": hist, "meanHits": total_hits / trials}


def spread_ticket(rules, p: int) -> list[int]:
    eras, _ = era_info(rules)
    active = len(eras) - 1
    pd = pool_def(rules, p)
    size = pool_max(rules, eras, active, p) - pd["min"] + 1
    k = pd["minPick"] if p > 0 else pd["drawCount"]
    return [pd["min"] + (i * size) // k for i in range(k)]


def build_golden(rules, wire) -> dict[str, Any]:
    draws = [{"contestId": w[0], "date": w[1], "pools": w[2][0]} for w in wire]
    ana = golden_analyze(rules, draws)
    ticket_pools = [spread_ticket(rules, p) for p in range(1 + len(rules["bonusPools"]))]
    seq_pools = [list(range(rules["mainPool"]["min"], rules["mainPool"]["min"] + rules["mainPool"]["drawCount"]))] + [
        list(range(b["min"], b["min"] + b["minPick"])) for b in rules["bonusPools"]
    ]
    sm = SplitMix64(42)
    first = [sm.next() for _ in range(6)]
    fl = SplitMix64(42)
    floats = [fl.float() for _ in range(6)]
    obs = ana.pop("_obs")
    eras, _ = era_info(rules)
    mn = rules["mainPool"]["min"]
    mc_ticket = [list(t) for t in ticket_pools]
    g: dict[str, Any] = {
        "splitmix": {
            "seed": 42,
            "hex": [format(x, "016x") for x in first],
            "floats": floats,
            "sample": sample_k(SplitMix64(7), list(range(mn, mn + 20)), 5),
        },
        "analyze": ana,
        "rank": golden_rank(rules, draws, ana, ticket_pools[0]),
        "odds": {
            str(n): golden_odds(rules, n) for n in sorted({rules["mainPool"]["minPick"], rules["mainPool"]["maxPick"]})
        },
        "everWon": [golden_ever_won(rules, draws, ticket_pools), golden_ever_won(rules, draws, seq_pools)],
        "backtest": [golden_backtest(rules, draws, "hot"), golden_backtest(rules, draws, "overdue")],
        "generate": {
            "fixed": [mn],
            "excluded": [mn + 1],
            "seed": 2026,
            "count": 5,
            "tickets": golden_generate(rules, [mn], [mn + 1], 5, 2026),
        },
        "monteCarlo": golden_monte_carlo(rules, mc_ticket, 3000, 99),
        "ticketPools": ticket_pools,
        "seqPools": seq_pools,
    }
    del obs, eras
    return g


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def write_json(path: Path, obj: Any, compact: bool = True) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        if compact:
            json.dump(obj, f, ensure_ascii=False, separators=(",", ":"))
        else:
            json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(ROOT / "web/public/data"))
    ap.add_argument("--fixtures", default=str(ROOT / "web/tests/fixtures"))
    args = ap.parse_args()
    out = Path(args.out)
    fx = Path(args.fixtures)
    generated = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    for slug in LAUNCH_SLUGS:
        rules = build_rules(slug)
        wire, source = build_wire(slug, rules)
        write_json(out / "rules" / f"{url_slug(slug)}.json", rules, compact=False)
        write_json(out / "draws" / f"{url_slug(slug)}.json", {"slug": slug, "source": source, "generatedAt": generated, "draws": wire})
        print(f"{slug}: {len(wire)} draws")
    write_json(out / "rules" / "index.json", {"slugs": LAUNCH_SLUGS}, compact=False)

    for slug in PARITY_SLUGS:
        rules = build_rules(slug)
        wire, source = build_wire(slug, rules)
        if slug == "br/lotomania":
            wire = synthetic_wire(rules, 400, 20260101, date(2020, 1, 4))
            source = "synthetic"
        else:
            wire = wire[-(1200 if slug == "us/powerball" else 500) :]
        golden = build_golden(rules, wire)
        write_json(fx / f"{url_slug(slug)}.json", {"rules": rules, "source": source, "draws": wire, "golden": golden})
        print(f"fixture {slug}: {len(wire)} draws")


if __name__ == "__main__":
    main()
