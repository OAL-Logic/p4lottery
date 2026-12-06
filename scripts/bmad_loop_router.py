#!/usr/bin/env python3
"""Route each ready ticket to a dev model, then run bmad-loop for that ticket.

bmad-loop reads one fixed `[adapter.dev]` table from `.bmad-loop/policy.toml`.
This script scores each ready ticket, rewrites that table for the chosen tier,
and runs `bmad-loop run --story <ref> --max-stories 1`. It restores the original
policy file when it exits.

Scope: this is a helper script, not a CLI for the lottery engine. It uses no PII.

Usage (from the repository root):
    python3 scripts/bmad_loop_router.py --dry-run          # show the plan only
    python3 scripts/bmad_loop_router.py --max 3            # run at most 3 tickets
    python3 scripts/bmad_loop_router.py --epic 10 --max 4
    python3 scripts/bmad_loop_router.py --force 11.2=5     # force tier 5 for 11.2

The score is a heuristic. It is not validated against real outcomes.
Review the dry-run plan and tune TIERS, THRESHOLDS and the keyword lists.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POLICY = ROOT / ".bmad-loop" / "policy.toml"
TICKETS = ROOT / "_bmad" / "method" / "scripts" / "tickets.py"
CLAUDE_DEV_SETTINGS = str(Path.home() / ".config" / "bmad-loop" / "claude-dev-settings.json")

# Tier table. Order = cheapest to strongest. Edit freely.
# The relative strength of Hydrogen, Carbon and Neon is an ASSUMPTION.
# Run `agy models` to confirm that each id exists.
# kind "agy": effort is part of the model id. kind "claude": effort is a flag.
TIERS: list[dict] = [
    {"name": "hydrogen-medium", "kind": "agy", "model": "gemini-4-hydrogen-medium"},
    {"name": "carbon-medium", "kind": "agy", "model": "gemini-4-carbon-medium"},
    {"name": "neon-high", "kind": "agy", "model": "gemini-4-neon-high"},
    {"name": "sonnet-medium", "kind": "claude", "model": "sonnet", "effort": "medium", "advisor": True},
    {"name": "sonnet-high", "kind": "claude", "model": "sonnet", "effort": "high", "advisor": True},
    {"name": "opus-high", "kind": "claude", "model": "opus", "effort": "high", "advisor": False},
]
# A score at or below THRESHOLDS[i] selects tier i. A higher score selects the last tier.
THRESHOLDS = [0, 2, 4, 6, 9]

HARD_WORDS = {
    "security": 2, "pii": 2, "concurren": 2, "websocket": 2, "migration": 2,
    "refactor": 2, "architecture": 2, "contract": 1, "multi-archetype": 2,
    "cross-archetype": 2, "fdr": 2, "bayes": 2, "hypergeometric": 2, "e2e": 2,
    "gateway": 2, "telemetry": 1, "sdk": 2, "plugin": 1, "mcp": 2, "worker": 1,
    "heap": 2, "wheel": 1, "backtest": 2, "significance": 2, "regression": 1,
    "lstm": 2, "crf": 2, "router": 1, "adapter": 1, "ci ": 1,
}
EASY_WORDS = {
    "readme": -2, "translation": -1, "locale": -1, "catalog": -1, "typo": -2,
    "rename": -1, "docs": -1, "documentation": -1, "cut-out": -1, "printable": -1,
}


def run_json(args: list[str]) -> dict:
    out = subprocess.run(
        ["python3", str(TICKETS), *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout
    return json.loads(out)


def load_entries() -> dict[tuple[str, int], dict]:
    """Map (epic folder name, entry id) to its tickets.toml entry."""
    entries: dict[tuple[str, int], dict] = {}
    for toml_path in (ROOT / "_bmad-output").glob("**/tickets/tickets.toml"):
        epic = toml_path.parent.parent.name
        data = tomllib.loads(toml_path.read_text(encoding="utf-8"))
        for entry in data.get("entry", []):
            entries[(epic, int(entry["id"]))] = entry
    return entries


def score(row: dict, entry: dict | None) -> tuple[int, list[str]]:
    """Return a difficulty score and the reasons for it."""
    reasons: list[str] = []
    entry = entry or {}
    text = " ".join(
        str(x) for x in (row.get("title"), entry.get("description"), entry.get("verify")) if x
    ).lower()
    total = 0

    risk = row.get("risk") or entry.get("risk") or "low"
    risk_pts = {"low": 0, "medium": 3, "high": 5}.get(risk, 0)
    if risk_pts:
        total += risk_pts
        reasons.append(f"risk={risk} (+{risk_pts})")

    words = len(text.split())
    size_pts = 0 if words < 60 else 1 if words < 120 else 2 if words < 200 else 3
    if size_pts:
        total += size_pts
        reasons.append(f"text={words} words (+{size_pts})")

    cover_pts = max(0, len(row.get("covers") or []) - 1)
    after_pts = max(0, len(row.get("after") or []) - 1)
    if cover_pts or after_pts:
        total += cover_pts + after_pts
        reasons.append(f"covers/after (+{cover_pts + after_pts})")

    for table, cap in ((HARD_WORDS, 6), (EASY_WORDS, -3)):
        pts = sum(v for k, v in table.items() if k in text)
        pts = min(pts, cap) if cap > 0 else max(pts, cap)
        if pts:
            total += pts
            reasons.append(f"keywords ({pts:+d})")
    return total, reasons


def tier_for(points: int) -> int:
    for i, limit in enumerate(THRESHOLDS):
        if points <= limit:
            return i
    return len(TIERS) - 1


def dev_block(tier: dict) -> str:
    lines = ["[adapter.dev]"]
    if tier["kind"] == "agy":
        lines += ['name = "antigravity"', f'model = "{tier["model"]}"', "stop_without_result_nudges = 5"]
    else:
        args = ["--permission-mode", "bypassPermissions", "--effort", tier["effort"]]
        if tier.get("advisor"):
            args += ["--settings", CLAUDE_DEV_SETTINGS]
        lines += ['name = "claude"', f'model = "{tier["model"]}"', "extra_args = " + json.dumps(args)]
    return "\n".join(lines)


def write_policy(original: str, tier: dict) -> None:
    # Replace the `[adapter.dev]` header and its key lines, up to the first blank line.
    pattern = re.compile(r"^\[adapter\.dev\]\n(?:.+\n)*", re.MULTILINE)
    if not pattern.search(original):
        sys.exit("policy.toml has no [adapter.dev] table")
    POLICY.write_text(pattern.sub(dev_block(tier) + "\n", original, count=1), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--epic", help="only tickets whose ref starts with '<epic>.'")
    ap.add_argument("--max", type=int, default=1, help="tickets to run (default 1)")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, change nothing")
    ap.add_argument("--force", action="append", default=[], metavar="REF=TIER", help="fixed tier index")
    args = ap.parse_args()
    forced = {k: int(v) for k, v in (f.split("=", 1) for f in args.force)}

    if not args.dry_run:
        dirty = subprocess.run(
            ["git", "status", "--porcelain"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
        if dirty:
            print("bmad-loop needs a clean git worktree. Commit or stash these first:")
            print(dirty)
            return 2

    entries = load_entries()
    original = POLICY.read_text(encoding="utf-8")
    done: list[str] = []
    try:
        while len(done) < args.max:
            ready = run_json(["next"])["ready_to_start"]
            ready = [r for r in ready if r["ref"] not in done and not r.get("hitl")]
            if args.epic:
                ready = [r for r in ready if str(r["ref"]).startswith(f"{args.epic}.")]
            if not ready:
                print("No ready ticket left.")
                break
            row = ready[0]
            entry = entries.get((row["epic"], int(row["id"]))) if row.get("id") is not None else None
            points, reasons = score(row, entry)
            idx = forced.get(row["ref"], tier_for(points))
            tier = TIERS[idx]
            print(f"\n[{row['ref']}] {row['title'][:80]}")
            print(f"  score={points} -> tier {idx} {tier['name']}  ({', '.join(reasons) or 'no signals'})")
            if args.dry_run:
                done.append(row["ref"])
                continue
            write_policy(original, tier)
            rc = subprocess.run(
                ["bmad-loop", "run", "--story", str(row["ref"]), "--max-stories", "1"], cwd=ROOT
            ).returncode
            done.append(row["ref"])
            if rc != 0:
                print(f"bmad-loop exited {rc} on {row['ref']}. Stopping. Use `bmad-loop resolve`/`resume`.")
                return rc
            still = {r["ref"] for r in run_json(["next"])["ready_to_start"]}
            if row["ref"] in still:
                print(f"{row['ref']} is still ready after the run. Stopping to avoid a loop.")
                return 1
    finally:
        if not args.dry_run:
            POLICY.write_text(original, encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
