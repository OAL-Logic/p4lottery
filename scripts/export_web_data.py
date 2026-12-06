#!/usr/bin/env python3
"""
Export `DrawRulesV1` JSON, draw snapshots and Python golden-master fixtures for `web/`.

This script is a data exporter only. It reads `engine/adapters/registry.py` and the bundled draw
files. It does not change engine behavior and it is not a CLI product. `./p4lottery` stays the only CLI.

Outputs (default paths):
    web/public/data/rules/<cc>-<game>.json      DrawRulesV1 per launch adapter (via web/scripts/export-draw-rules.py)
    web/public/data/rules/index.json            list of launch slugs (via web/scripts/export-draw-rules.py)
    web/public/data/draws/<cc>-<game>.json      compact draw snapshots (wire format)
    web/tests/fixtures/<cc>-<game>.json         rules + draws + golden values for the parity suite
    web/tests/fixtures/parity-fixture.v1.json   parity manifest: tolerance, per-file SHA-256, chi-square/lgamma grid

The golden values use an independent Python implementation (stdlib, numpy, scipy). The web tests
compare the TypeScript engine against them within 1e-9 for deterministic pipelines.
Fixtures use only public draw numbers or synthetic data. They hold no personal data.

Usage:
    python3 scripts/export_web_data.py [--out web/public/data] [--fixtures web/tests/fixtures]
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import re
import sys
from collections import Counter
from datetime import date, datetime, timezone
from itertools import combinations
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# DrawRulesV1 lives in web/scripts/export-draw-rules.py (single rules source). The file name has a
# hyphen, so load it by path.
_spec = importlib.util.spec_from_file_location("export_draw_rules", ROOT / "web/scripts/export-draw-rules.py")
assert _spec is not None and _spec.loader is not None
_rules_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_rules_mod)

LAUNCH_SLUGS = _rules_mod.LAUNCH_SLUGS
build_rules = _rules_mod.build_rules
url_slug = _rules_mod.url_slug
export_rules = _rules_mod.export_rules

PARITY_SLUGS = ["br/mega-sena", "br/lotofacil", "us/powerball", "br/lotomania"]

DRAW_FILES = {
    "br/mega-sena": "data/drawings/BrazilMegaSenaBR660.Txt",
    "br/quina": "data/drawings/BrazilQuinaBR580.Txt",
    "us/powerball": "data/drawings/PowerballPB553.Txt",
    "us/mega-millions": "data/drawings/MegaMillionsMM570.Txt",
    "eu/euro-millions": "data/drawings/EuroMillionsEURO550.Txt",
}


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


def golden_ever_won(rules, draws, ticket: list[list[int]], attributes: dict[str, int] | None = None) -> dict[str, Any]:
    """Scan every outcome of every draw under the era ruleset of its date.

    A draw is `{contestId, date, pools}` (one outcome) or `{contestId, date, outcomes: [{pools, attributes?}]}`
    (multi-draw or categorical games). Tier keys are `main+bonus`, or `main+bonus+cat` when the game has
    categorical pools. `hitsByTier[key]` lists `[contestId, date, outcome]` rows in draw order.
    """
    eras, edays = era_info(rules)
    sets = [set(p) for p in ticket]
    cat_pools = rules["categoricalPools"]
    attrs = attributes or {}
    combined: dict[str, int] = {}
    hits: dict[str, list[list[Any]]] = {}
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
        for o, oc in enumerate(d.get("outcomes") or [{"pools": d["pools"]}]):
            main = sum(1 for v in oc["pools"][0] if v in sets[0])
            bonus = 0
            for p in range(1, len(oc["pools"])):
                bonus += sum(1 for v in oc["pools"][p] if v in sets[p])
            key = f"{main}+{bonus}"
            if cat_pools:
                cat = sum(
                    1 for cp in cat_pools if cp["id"] in attrs and oc.get("attributes", {}).get(cp["id"], -1) == attrs[cp["id"]]
                )
                key = f"{key}+{cat}"
            combined[key] = combined.get(key, 0) + 1
            hits.setdefault(key, []).append([d["contestId"], d["date"], o])
    return {"eligible": eligible, "skippedByEra": skipped, "combined": combined, "hitsByTier": hits}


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


# ---------------------------------------------------------------------------
# Story 7.2 golden slices (independent of golden_analyze above)
# ---------------------------------------------------------------------------

PARITY_SCHEMA = "p4lottery.parity-fixture.v1"
PARITY_TOLERANCE = 1e-9
PARITY_WINDOWS: list[Any] = [20, 50, 100, "all", 100000]  # 100000 exceeds every fixture: clamps to all
PARITY_MANIFEST = "parity-fixture.v1.json"

# Ever-won-only golden for the archetypes the four parity fixtures cannot express: multi-draw
# (Dupla Sena), categorical (Dia de Sorte) and a bonus pool with matrix eras (Euro Millions).
# It stays out of the manifest and out of PARITY_SLUGS: every parity pipeline still applies to four games.
ARCHETYPES_SCHEMA = "p4lottery.ever-won-archetypes.v1"
ARCHETYPES_FILE = "ever-won-archetypes.v1.json"
ARCHETYPE_SLUGS = ["br/dupla-sena", "br/dia-de-sorte", "eu/euro-millions"]
MATH_DFS = [1, 2, 3, 5, 10, 24, 59, 68, 79, 99]
MATH_LGAMMA_ARGS = [0.1, 0.25, 0.5, 1, 1.5, 2]  # below 0.5 runs the reflection branch
MATH_STEPS = 15


def digit_sum(n: int) -> int:
    return sum(int(c) for c in str(abs(n)))


def digital_root(n: int) -> int:
    """Same rule as `engine/cli/commands/signature_audit.py:digital_root`."""
    return 0 if n == 0 else 1 + (n - 1) % 9


def band_full(vals: list[float]) -> dict[str, float]:
    b = band(vals)
    b["min"] = float(min(vals)) if vals else 0.0
    b["max"] = float(max(vals)) if vals else 0.0
    return b


def hist_bins(vals: list[int], lo: int, hi: int, nb: int) -> dict[str, Any]:
    bins = [0] * nb
    w = (hi - lo + 1) / nb
    for v in vals:
        bins[min(nb - 1, max(0, math.floor((v - lo) / w)))] += 1
    return {"lo": lo, "hi": hi, "bins": bins}


def int_hist(vals: list[int], lo: int, hi: int) -> dict[str, Any]:
    bins = [0] * (hi - lo + 1)
    for v in vals:
        if lo <= v <= hi:
            bins[v - lo] += 1
    return {"lo": lo, "hi": hi, "bins": bins}


def golden_cooccurrence(rules, obs, size: int) -> dict[str, Any]:
    d = rules["mainPool"]["drawCount"]
    mn = rules["mainPool"]["min"]
    dense = d / size > 0.3 or d >= 15
    depth = 2 if dense else (4 if d <= 8 else 3)
    counters = {w: Counter() for w in range(2, depth + 1)}
    for ob in obs:
        v = sorted(x - mn for x in ob["pools"][0] if 0 <= x - mn < size)
        for w, c in counters.items():
            c.update(combinations(v, w))

    def top(w: int) -> list[dict[str, Any]]:
        if w not in counters:
            return []
        items = sorted(counters[w].items(), key=lambda kv: (-kv[1], kv[0]))[:20]
        return [{"numbers": [o + mn for o in k], "count": c} for k, c in items]

    return {"depth": depth, "pairs": top(2), "triples": top(3), "quads": top(4)}


def golden_all_scope(rules, draws) -> dict[str, Any]:
    """`eraScope: 'all'` analysis: arrays sized to the largest era, expected counts per draw era."""
    from scipy.stats import chi2 as chi2d

    eras, edays = era_info(rules)
    active = len(eras) - 1
    n = len(draws)
    day_era = [era_of(days_of(d["date"]), edays) for d in draws]
    pools = []
    for p in range(1 + len(rules["bonusPools"])):
        pd = pool_def(rules, p)
        mn = pd["min"]
        # largest value of this pool in any era or in the base rules
        top_vals = [pd["max"]]
        if p == 0:
            top_vals += [e["mainMax"] for e in eras]
        elif p == 1:
            top_vals += [e.get("bonusMax") or pd["max"] for e in eras]
        active_size = pool_max(rules, eras, active, p) - mn + 1
        size = max(active_size, max(top_vals) - mn + 1)
        freq = [0] * size
        last = [-1] * size
        exp = [0.0] * size
        for idx, d in enumerate(draws):
            for v in d["pools"][p]:
                off = v - mn
                if 0 <= off < size:
                    freq[off] += 1
                    last[off] = idx
            e_size = pool_max(rules, eras, day_era[idx], p) - mn + 1
            for k in range(min(e_size, size)):
                exp[k] += pd["drawCount"] / e_size
        chi2v = sum((freq[k] - exp[k]) ** 2 / exp[k] for k in range(size) if exp[k] > 0)
        df = size - 1
        delay = [n if l < 0 else n - 1 - l for l in last]
        pools.append(
            {
                "size": size,
                "freq": freq,
                "chi2": chi2v,
                "df": df,
                "pValue": float(chi2d.sf(chi2v, df)) if n > 0 else 1.0,
                "delayZ": [delay_z(x, pd["drawCount"], active_size) for x in delay],
            }
        )
    return {"observations": n, "pools": pools}


def golden_slices(rules, draws) -> dict[str, Any]:
    eras, edays = era_info(rules)
    active = len(eras) - 1
    obs = [d for d in draws if era_of(days_of(d["date"]), edays) == active]
    mn = rules["mainPool"]["min"]
    mx = rules["mainPool"]["max"]
    d_main = rules["mainPool"]["drawCount"]
    size = pool_max(rules, eras, active, 0) - mn + 1
    mets: dict[str, list[int]] = {k: [] for k in ("sum", "odd", "span", "ac", "consecutive", "repeats", "digit", "root")}
    prev = None
    for d in obs:
        vals = sorted(d["pools"][0])
        s = structure(vals)
        for k in ("sum", "odd", "span", "ac", "consecutive"):
            mets[k].append(s[k])
        mets["digit"].append(sum(digit_sum(v) for v in vals))
        mets["root"].append(digital_root(s["sum"]))
        if prev is not None:
            mets["repeats"].append(sum(1 for v in vals if v in prev))
        prev = set(vals)
    hists = {
        "sum": hist_bins(mets["sum"], mn * d_main, (mn + size - 1) * d_main, 24),
        "odd": int_hist(mets["odd"], 0, d_main),
        "span": hist_bins(mets["span"], 0, size - 1, 20),
        "ac": int_hist(mets["ac"], 0, max(0, d_main * (d_main - 1) // 2 - (d_main - 1))),
        "consecutive": int_hist(mets["consecutive"], 0, max(0, d_main - 1)),
        "repeats": int_hist(mets["repeats"], 0, d_main),
        "digit": hist_bins(mets["digit"], 0, d_main * 9 * len(str(mx)) - 1, 20),
        "root": int_hist(mets["root"], 0, 9),
    }
    weekday_freq = [[0] * size for _ in range(7)]
    for d in obs:
        w = (date.fromisoformat(d["date"]).weekday() + 1) % 7
        for v in d["pools"][0]:
            if 0 <= v - mn < size:
                weekday_freq[w][v - mn] += 1
    windows = []
    for w in PARITY_WINDOWS:
        n_w = len(obs) if w == "all" else min(w, len(obs))
        freq = [0] * size
        for d in obs[len(obs) - n_w :]:
            for v in d["pools"][0]:
                if 0 <= v - mn < size:
                    freq[v - mn] += 1
        windows.append({"window": w, "observations": n_w, "freq": freq})
    return {
        "bands": {k: band_full(mets[k]) for k in ("digit", "root")},
        "hist": hists,
        "weekdayFreq": weekday_freq,
        "windows": windows,
        "cooccurrence": golden_cooccurrence(rules, obs, size),
        "allScope": golden_all_scope(rules, draws),
    }


def golden_math() -> dict[str, Any]:
    """Chi-square upper tail (scipy) and log-gamma (math.lgamma) grids for the TS Lanczos port."""
    from scipy.stats import chi2 as chi2d

    sf = []
    arg_set: set[float] = {float(a) for a in MATH_LGAMMA_ARGS}
    for df in MATH_DFS:
        arg_set.add(df / 2)
        for i in range(MATH_STEPS):
            x = df * (0.25 + 3.75 * i / (MATH_STEPS - 1))
            sf.append({"df": df, "x": x, "sf": float(chi2d.sf(x, df))})
            arg_set.add(x / 2)
    lgamma = [{"x": a, "value": math.lgamma(a)} for a in sorted(arg_set)]
    return {"chi2Sf": sf, "lgamma": lgamma}


def file_sha256(path: Path) -> str:
    """SHA-256 of the file bytes with CR removed, so a CRLF checkout keeps the same hash."""
    return hashlib.sha256(path.read_bytes().replace(b"\r", b"")).hexdigest()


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
        "slices": golden_slices(rules, draws),
    }
    del obs, eras
    return g


def archetype_draws(slug: str, rules, n: int, seed: int) -> tuple[list[dict[str, Any]], str]:
    """DrawRecord-shaped draws: `{contestId, date, draws: [{pools, attributes?}]}`. Synthetic unless official data exists."""
    if slug in DRAW_FILES:
        wire = build_wire(slug, rules)[0][-n:]
        return [{"contestId": w[0], "date": w[1], "draws": [{"pools": p} for p in w[2]]} for w in wire], "official"
    rng = SplitMix64(seed)
    main = rules["mainPool"]
    items = list(range(main["min"], main["max"] + 1))
    start = date(2020, 1, 4)
    out = []
    for i in range(n):
        outcomes = []
        for _ in range(rules["drawsPerEvent"]):
            oc: dict[str, Any] = {"pools": [sorted(sample_k(rng, items, main["drawCount"]))]}
            if rules["categoricalPools"]:
                oc["attributes"] = {cp["id"]: cp["values"][rng.int(len(cp["values"]))]["code"] for cp in rules["categoricalPools"]}
            outcomes.append(oc)
        out.append({"contestId": i + 1, "date": date.fromordinal(start.toordinal() + 7 * i).isoformat(), "draws": outcomes})
    return out, "synthetic"


def spread_pick(pd: dict[str, Any], k: int, offset: int = 0) -> list[int]:
    size = pd["max"] - pd["min"] + 1
    return [pd["min"] + (offset + (i * size) // k) % size for i in range(k)]


def archetype_tickets(slug: str, rules) -> list[dict[str, Any]]:
    main = rules["mainPool"]
    if slug == "eu/euro-millions":
        stars = rules["bonusPools"][0]
        top = [stars["max"] - 1, stars["max"]]  # star 12 did not exist before the 2016 era
        return [
            {"pools": [spread_pick(main, main["minPick"]), spread_pick(stars, 2)]},
            {"pools": [spread_pick(main, main["minPick"], 3), top]},
        ]
    tickets: list[dict[str, Any]] = [{"pools": [spread_pick(main, main["minPick"])]}, {"pools": [spread_pick(main, main["maxPick"])]}]
    if rules["categoricalPools"]:
        for t, code in zip(tickets, (3, 7)):
            t["attributes"] = {cp["id"]: code for cp in rules["categoricalPools"]}
    return tickets


def build_archetypes() -> dict[str, Any]:
    games = []
    for slug in ARCHETYPE_SLUGS:
        rules = build_rules(slug)
        draws, source = archetype_draws(slug, rules, 1200 if slug in DRAW_FILES else 300, 20260202)
        flat = [{"contestId": d["contestId"], "date": d["date"], "outcomes": d["draws"]} for d in draws]
        tickets = archetype_tickets(slug, rules)
        golden = [golden_ever_won(rules, flat, t["pools"], t.get("attributes")) for t in tickets]
        games.append({"slug": slug, "rules": rules, "source": source, "draws": draws, "tickets": tickets, "golden": golden})
    return {"schema": ARCHETYPES_SCHEMA, "games": games}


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

    export_rules(out)
    for slug in LAUNCH_SLUGS:
        rules = build_rules(slug)
        wire, source = build_wire(slug, rules)
        write_json(out / "draws" / f"{url_slug(slug)}.json", {"slug": slug, "source": source, "generatedAt": generated, "draws": wire})
        print(f"{slug}: {len(wire)} draws")

    manifest_games = []
    for slug in PARITY_SLUGS:
        rules = build_rules(slug)
        wire, source = build_wire(slug, rules)
        if slug == "br/lotomania":
            wire = synthetic_wire(rules, 400, 20260101, date(2020, 1, 4))
            source = "synthetic"
        else:
            wire = wire[-(1200 if slug == "us/powerball" else 500) :]
        golden = build_golden(rules, wire)
        fixture_path = fx / f"{url_slug(slug)}.json"
        write_json(fixture_path, {"rules": rules, "source": source, "draws": wire, "golden": golden})
        manifest_games.append({"slug": slug, "file": fixture_path.name, "draws": len(wire), "sha256": file_sha256(fixture_path)})
        print(f"fixture {slug}: {len(wire)} draws")
    write_json(
        fx / PARITY_MANIFEST,
        {"schema": PARITY_SCHEMA, "tolerance": PARITY_TOLERANCE, "games": manifest_games, "math": golden_math()},
        compact=False,
    )
    print(f"manifest {PARITY_MANIFEST}: {len(manifest_games)} games")
    write_json(fx / ARCHETYPES_FILE, build_archetypes())
    print(f"fixture {ARCHETYPES_FILE}: {', '.join(ARCHETYPE_SLUGS)}")


if __name__ == "__main__":
    main()
