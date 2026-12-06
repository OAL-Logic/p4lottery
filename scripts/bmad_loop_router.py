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

Configuration (tiers, thresholds, keywords) lives in a TOML file, not in this script.
Copy `scripts/bmad_loop_router.example.toml` to `.bmad-loop/router.local.toml` and edit it,
or pass `--config <path>`. The score is a heuristic. It is not validated against real outcomes.
"""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import re
import subprocess
import sys
import time
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
POLICY = ROOT / ".bmad-loop" / "policy.toml"
TICKETS = ROOT / "_bmad" / "method" / "scripts" / "tickets.py"
EXAMPLE_CONFIG = ROOT / "scripts" / "bmad_loop_router.example.toml"
USER_CONFIG = ROOT / ".bmad-loop" / "router.local.toml"


def load_config(path: Path | None) -> dict:
    """Load and validate the router config. Lookup: --config, user file, example file."""
    chosen = path or (USER_CONFIG if USER_CONFIG.exists() else EXAMPLE_CONFIG)
    cfg = tomllib.loads(chosen.read_text(encoding="utf-8"))
    cfg["_path"] = chosen
    tiers = cfg.get("tiers") or []
    if not tiers:
        sys.exit(f"{chosen}: define at least one [[tiers]] table")
    for i, t in enumerate(tiers):
        for key in ("name", "adapter", "model"):
            if not t.get(key):
                sys.exit(f"{chosen}: tiers[{i}] needs '{key}'")
    st = cfg.setdefault("settings", {})
    thr = st.setdefault("thresholds", [])
    if len(thr) != len(tiers) - 1 or thr != sorted(thr):
        sys.exit(f"{chosen}: settings.thresholds needs {len(tiers) - 1} ascending values")
    st.setdefault("risk_points", {"low": 0, "medium": 3, "high": 5})
    st.setdefault("size_breaks", [60, 120, 200])
    st.setdefault("hard_cap", 6)
    st.setdefault("easy_cap", -3)
    cfg.setdefault("adapters", {})
    cfg.setdefault("keywords", {}).setdefault("hard", {})
    cfg["keywords"].setdefault("easy", {})
    return cfg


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


def score(cfg: dict, row: dict, entry: dict | None) -> tuple[int, list[str]]:
    """Return a difficulty score and the reasons for it."""
    reasons: list[str] = []
    entry = entry or {}
    text = " ".join(
        str(x) for x in (row.get("title"), entry.get("description"), entry.get("verify")) if x
    ).lower()
    total = 0

    risk = row.get("risk") or entry.get("risk") or "low"
    st = cfg["settings"]
    risk_pts = st["risk_points"].get(risk, 0)
    if risk_pts:
        total += risk_pts
        reasons.append(f"risk={risk} (+{risk_pts})")

    words = len(text.split())
    size_pts = sum(words >= b for b in st["size_breaks"])
    if size_pts:
        total += size_pts
        reasons.append(f"text={words} words (+{size_pts})")

    cover_pts = max(0, len(row.get("covers") or []) - 1)
    after_pts = max(0, len(row.get("after") or []) - 1)
    if cover_pts or after_pts:
        total += cover_pts + after_pts
        reasons.append(f"covers/after (+{cover_pts + after_pts})")

    for table, cap in ((cfg["keywords"]["hard"], st["hard_cap"]), (cfg["keywords"]["easy"], st["easy_cap"])):
        pts = sum(v for k, v in table.items() if k in text)
        pts = min(pts, cap) if cap > 0 else max(pts, cap)
        if pts:
            total += pts
            reasons.append(f"keywords ({pts:+d})")
    return total, reasons


def tier_for(cfg: dict, points: int) -> int:
    for i, limit in enumerate(cfg["settings"]["thresholds"]):
        if points <= limit:
            return i
    return len(cfg["tiers"]) - 1


def dev_block(cfg: dict, tier: dict) -> str:
    """Build the `[adapter.dev]` table. Adapter-specific flags come from `[adapters.<name>]`."""
    spec = cfg.get("adapters", {}).get(tier["adapter"], {})
    opts: dict = {}
    args = list(spec.get("base_args", []))
    if tier.get("effort"):
        if "effort_args" in spec:
            args += [a.replace("{effort}", tier["effort"]) for a in spec["effort_args"]]
        elif "effort_key" in spec:
            opts[spec["effort_key"]] = tier["effort"]
        else:
            sys.exit(
                f"tier '{tier['name']}' sets effort, but [adapters.{tier['adapter']}] has no "
                "effort_args or effort_key. Put the effort in the model id instead."
            )
    if tier.get("settings"):
        if "settings_args" not in spec:
            sys.exit(f"tier '{tier['name']}' sets settings, but [adapters.{tier['adapter']}] has no settings_args")
        path = str(Path(tier["settings"]).expanduser())
        args += [a.replace("{settings}", path) for a in spec["settings_args"]]
    if args:
        opts["extra_args"] = args
    opts.update(tier.get("options", {}))
    lines = ["[adapter.dev]", f"name = {json.dumps(tier['adapter'])}", f"model = {json.dumps(tier['model'])}"]
    lines += [f"{k} = {json.dumps(v)}" for k, v in opts.items()]
    return "\n".join(lines)


def write_policy(original: str, cfg: dict, tier: dict) -> None:
    # Replace the `[adapter.dev]` header and its key lines, up to the first blank line.
    pattern = re.compile(r"^\[adapter\.dev\]\n(?:.+\n)*", re.MULTILINE)
    if not pattern.search(original):
        sys.exit("policy.toml has no [adapter.dev] table")
    POLICY.write_text(pattern.sub(dev_block(cfg, tier) + "\n", original, count=1), encoding="utf-8")


def run_stop_reason(started: float, ref: str) -> str:
    """Return why a run of ticket `ref`, started after `started`, ended early. "" if it did not.

    The stop-request file is deleted when a stop completes, so read the run state instead:
    `stopped` is true after a hard or graceful stop, and `paused_reason` is set after a pause.
    """
    begin = datetime.fromtimestamp(started - 5)
    for state_file in (ROOT / ".bmad-loop" / "runs").glob("*/state.json"):
        try:
            state = json.loads(state_file.read_text(encoding="utf-8"))
            if str(state.get("story_filter")) != str(ref):
                continue
            if datetime.fromisoformat(state["started_at"]) < begin:
                continue
        except (OSError, ValueError, KeyError):
            continue
        if state.get("stopped"):
            return f"run {state.get('run_id')} was stopped"
        if state.get("paused_reason"):
            return f"run {state.get('run_id')} is paused: {state['paused_reason']}"
        if state.get("crashed"):
            return f"run {state.get('run_id')} crashed"
    return ""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--epic", help="only tickets whose ref starts with '<epic>.'")
    ap.add_argument("--max", type=int, default=1, help="tickets to run (default 1)")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, change nothing")
    ap.add_argument("--config", type=Path, help="router TOML (default: .bmad-loop/router.local.toml, else the example)")
    ap.add_argument("--force", action="append", default=[], metavar="REF=TIER", help="fixed tier index")
    args = ap.parse_args()
    cfg = load_config(args.config)
    tiers = cfg["tiers"]
    print(f"Router config: {cfg['_path'].relative_to(ROOT) if cfg['_path'].is_relative_to(ROOT) else cfg['_path']}")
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
            points, reasons = score(cfg, row, entry)
            idx = forced.get(row["ref"], tier_for(cfg, points))
            tier = tiers[idx]
            print(f"\n[{row['ref']}] {row['title'][:80]}")
            print(f"  score={points} -> tier {idx} {tier['name']}  ({', '.join(reasons) or 'no signals'})")
            if args.dry_run:
                done.append(row["ref"])
                continue
            write_policy(original, cfg, tier)
            started = time.time()
            rc = subprocess.run(
                ["bmad-loop", "run", "--story", str(row["ref"]), "--max-stories", "1"], cwd=ROOT
            ).returncode
            done.append(row["ref"])
            reason = run_stop_reason(started, str(row["ref"]))
            if reason:
                print(f"{reason}. Stopping the router.")
                return rc or 3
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
