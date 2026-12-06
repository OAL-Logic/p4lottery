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


RUNS_DIR = ROOT / ".bmad-loop" / "runs"
HISTORY = ROOT / ".bmad-loop" / "router-history.local.jsonl"


def find_runs(started: float, ref: str) -> list[tuple[Path, dict]]:
    """Run folders for ticket `ref` that started after `started`, with their state."""
    begin = datetime.fromtimestamp(started - 5)
    found = []
    for state_file in RUNS_DIR.glob("*/state.json"):
        try:
            state = json.loads(state_file.read_text(encoding="utf-8"))
            if str(state.get("story_filter")) == str(ref) and datetime.fromisoformat(state["started_at"]) >= begin:
                found.append((state_file.parent, state))
        except (OSError, ValueError, KeyError):
            continue
    return found


def run_stop_reason(started: float, ref: str) -> str:
    """Return why a run of ticket `ref`, started after `started`, ended early. "" if it did not.

    The stop-request file is deleted when a stop completes, so read the run state instead:
    `stopped` is true after a hard or graceful stop, and `paused_reason` is set after a pause.
    """
    for _, state in find_runs(started, ref):
        rid = state.get("run_id")
        if state.get("stopped"):
            return f"run {rid} was stopped"
        if state.get("paused_reason"):
            return f"run {rid} is paused: {state['paused_reason']}"
        if state.get("crashed"):
            return f"run {rid} crashed"
    return ""


# --- Outcome history and self-evaluation -------------------------------------------------


def read_journal(run_dir: Path) -> list[dict]:
    events = []
    try:
        for line in (run_dir / "journal.jsonl").read_text(encoding="utf-8").splitlines():
            try:
                events.append(json.loads(line))
            except ValueError:
                continue
    except OSError:
        pass
    return events


def collect_outcome(run_dir: Path, ref: str) -> dict | None:
    """Summarize how the dev work for ticket `ref` went in one run. None if it never started."""
    events = [e for e in read_journal(run_dir) if e.get("story_key") == ref or str(e.get("task_id", "")).startswith(f"{ref}-")]
    starts = [e for e in events if e.get("kind") == "session-start" and e.get("role") == "dev"]
    if not starts:
        return None
    ends = [e for e in events if e.get("kind") == "session-end" and str(e.get("task_id", "")).startswith(f"{ref}-dev")]
    done = any(e.get("kind") == "story-done" for e in events)
    verify_fail = sum(1 for e in events if e.get("kind") == "verify-command-result" and e.get("returncode") not in (0, None))
    try:
        task = json.loads((run_dir / "state.json").read_text(encoding="utf-8")).get("tasks", {}).get(ref, {})
    except (OSError, ValueError):
        task = {}
    attempts = max(len(starts), int(task.get("attempt") or 1))
    review_cycles = int(task.get("review_cycle") or 0)
    return {
        "run_id": run_dir.name,
        "adapter": starts[-1].get("adapter"),
        "model": starts[-1].get("model"),
        "outcome": "done" if done else str(task.get("phase") or "incomplete"),
        "attempts": attempts,
        "review_cycles": review_cycles,
        "verify_failures": verify_fail,
        "tokens_weighted": sum(float(e.get("tokens_weighted") or 0) for e in ends),
        "worked_s": round(sum(float(e.get("worked_s") or 0) for e in ends), 1),
        # Rework = any sign that the first dev pass was not enough.
        "rework": (not done) or attempts > 1 or review_cycles > 0 or verify_fail > 0,
    }


def load_history() -> list[dict]:
    if not HISTORY.exists():
        return []
    out = []
    for line in HISTORY.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def append_history(record: dict) -> None:
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    with HISTORY.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def backfill(cfg: dict) -> int:
    """Import past runs that the router did not record. Their score and effort are unknown."""
    known = {(r.get("run_id"), r.get("ref")) for r in load_history()}
    added = 0
    for run_dir in sorted(RUNS_DIR.glob("*")):
        try:
            state = json.loads((run_dir / "state.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not (state.get("finished") or state.get("stopped") or state.get("crashed") or state.get("paused_reason")):
            continue  # still running: its outcome is not known yet
        refs = {e.get("story_key") for e in read_journal(run_dir) if e.get("kind") == "session-start" and e.get("role") == "dev"}
        for ref in sorted(r for r in refs if r):
            if (run_dir.name, ref) in known:
                continue
            out = collect_outcome(run_dir, ref)
            if not out:
                continue
            # Match a tier only when adapter and model name exactly one tier. Effort is not in the journal.
            matches = [t for t in cfg["tiers"] if t["adapter"] == out["adapter"] and t["model"] == out["model"]]
            tier = matches[0] if len(matches) == 1 else None
            append_history({"ref": ref, "score": None, "tier": tier["name"] if tier else None, "source": "backfill", **out})
            added += 1
    return added


def tier_label(rec: dict) -> str:
    return rec.get("tier") or f"unmatched:{rec.get('adapter')}/{rec.get('model')}"


def tier_stats(records: list[dict]) -> dict[str, dict]:
    groups: dict[str, list[dict]] = {}
    for r in records:
        groups.setdefault(tier_label(r), []).append(r)
    stats = {}
    for label, rs in groups.items():
        n = len(rs)
        stats[label] = {
            "n": n,
            "done": sum(r["outcome"] == "done" for r in rs) / n,
            "rework": sum(bool(r["rework"]) for r in rs) / n,
            "tokens": sum(r["tokens_weighted"] for r in rs) / n,
            "worked_s": sum(r["worked_s"] for r in rs) / n,
            "scores": [r["score"] for r in rs if r.get("score") is not None],
            "rework_scores": [r["score"] for r in rs if r["rework"] and r.get("score") is not None],
        }
    return stats


def print_report(cfg: dict, records: list[dict]) -> None:
    adaptive = cfg.get("adaptive", {})
    min_n = int(adaptive.get("min_samples", 5))
    if not records:
        print("No history yet. Run tickets through the router, or use --backfill.")
        return
    stats = tier_stats(records)
    print(f"{len(records)} recorded tickets. Rework = not done, retry, review cycle or failed verify.")
    print(f"{'tier':34} {'n':>3} {'done':>6} {'rework':>7} {'tokens':>9} {'sec':>6}")
    for label, st in stats.items():
        flag = "  (n too small)" if st["n"] < min_n else ""
        print(f"{label:34} {st['n']:>3} {st['done']:>6.0%} {st['rework']:>7.0%} {st['tokens']:>9,.0f} {st['worked_s']:>6.0f}{flag}")
    print("Rates from a small n are noise. Tickets in different tiers also differ in difficulty,")
    print("so a rate is not a clean comparison between models.")


def print_suggestions(cfg: dict, records: list[dict]) -> None:
    adaptive = cfg.get("adaptive", {})
    min_n = int(adaptive.get("min_samples", 5))
    max_rate = float(adaptive.get("max_rework_rate", 0.4))
    stats = tier_stats(records)
    thresholds = cfg["settings"]["thresholds"]
    shown = False
    for i, tier in enumerate(cfg["tiers"]):
        st = stats.get(tier["name"])
        if not st or st["n"] < min_n:
            continue
        if st["rework"] >= max_rate:
            shown = True
            if i == len(cfg["tiers"]) - 1:
                print(f"- Tier {i} '{tier['name']}': rework {st['rework']:.0%} over {st['n']} tickets. "
                      "It is the last tier. Consider a stronger model or a better ticket plan.")
            elif st["rework_scores"]:
                new = min(thresholds[i], min(st["rework_scores"]) - 1)
                print(f"- Tier {i} '{tier['name']}': rework {st['rework']:.0%} over {st['n']} tickets. "
                      f"Lower settings.thresholds[{i}] from {thresholds[i]} to {new} to send harder tickets up.")
            else:
                print(f"- Tier {i} '{tier['name']}': rework {st['rework']:.0%} over {st['n']} tickets, "
                      "but no scores are recorded (backfill). Re-run through the router to learn the score range.")
        nxt = stats.get(cfg["tiers"][i + 1]["name"]) if i + 1 < len(cfg["tiers"]) else None
        if nxt and nxt["n"] >= min_n and nxt["rework"] >= st["rework"] and nxt["tokens"] > st["tokens"]:
            shown = True
            print(f"- Tier {i + 1} '{cfg['tiers'][i + 1]['name']}' is not measurably cleaner than tier {i} "
                  f"({nxt['rework']:.0%} vs {st['rework']:.0%} rework) and uses more tokens. It may not pay off at this n.")
    if not shown:
        print(f"No change suggested. Either every tier has fewer than {min_n} tickets or none passes the rework limit.")
    print("These are hints from a small, confounded sample. Apply them by hand, then re-check later.")


def adapt_tier(cfg: dict, records: list[dict], idx: int) -> tuple[int, str]:
    """Raise the tier by one when recent tickets of that tier needed rework too often."""
    adaptive = cfg.get("adaptive", {})
    if idx >= len(cfg["tiers"]) - 1:
        return idx, ""
    window = int(adaptive.get("window", 10))
    min_n = int(adaptive.get("min_samples", 5))
    max_rate = float(adaptive.get("max_rework_rate", 0.4))
    recent = [r for r in records if r.get("tier") == cfg["tiers"][idx]["name"]][-window:]
    if len(recent) < min_n:
        return idx, ""
    rate = sum(bool(r["rework"]) for r in recent) / len(recent)
    if rate >= max_rate:
        return idx + 1, f"adaptive: tier {idx} had {rate:.0%} rework over its last {len(recent)} tickets"
    return idx, ""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--epic", help="only tickets whose ref starts with '<epic>.'")
    ap.add_argument("--max", type=int, default=1, help="tickets to run (default 1)")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, change nothing")
    ap.add_argument("--config", type=Path, help="router TOML (default: .bmad-loop/router.local.toml, else the example)")
    ap.add_argument("--adaptive", action="store_true", help="raise a tier when its recent rework rate is too high")
    ap.add_argument("--report", action="store_true", help="print outcome statistics per tier, then exit")
    ap.add_argument("--suggest", action="store_true", help="print config change hints from the history, then exit")
    ap.add_argument("--backfill", action="store_true", help="import past bmad-loop runs into the history, then exit")
    ap.add_argument("--force", action="append", default=[], metavar="REF=TIER", help="fixed tier index")
    args = ap.parse_args()
    cfg = load_config(args.config)
    tiers = cfg["tiers"]
    print(f"Router config: {cfg['_path'].relative_to(ROOT) if cfg['_path'].is_relative_to(ROOT) else cfg['_path']}")
    if args.backfill:
        print(f"Imported {backfill(cfg)} past ticket runs into {HISTORY.relative_to(ROOT)}.")
        return 0
    if args.report or args.suggest:
        records = load_history()
        print_report(cfg, records)
        if args.suggest:
            print()
            print_suggestions(cfg, records)
        return 0
    adaptive_on = args.adaptive or bool(cfg.get("adaptive", {}).get("enabled"))
    history = load_history()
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
            note = ""
            if adaptive_on and row["ref"] not in forced:
                idx, note = adapt_tier(cfg, history, idx)
            tier = tiers[idx]
            print(f"\n[{row['ref']}] {row['title'][:80]}")
            print(f"  score={points} -> tier {idx} {tier['name']}  ({', '.join(reasons) or 'no signals'})")
            if note:
                print(f"  {note}")
            if args.dry_run:
                done.append(row["ref"])
                continue
            write_policy(original, cfg, tier)
            started = time.time()
            rc = subprocess.run(
                ["bmad-loop", "run", "--story", str(row["ref"]), "--max-stories", "1"], cwd=ROOT
            ).returncode
            done.append(row["ref"])
            for run_dir, _ in find_runs(started, str(row["ref"])):
                out = collect_outcome(run_dir, str(row["ref"]))
                if out:
                    rec = {"ref": str(row["ref"]), "score": points, "tier": tier["name"], "tier_index": idx,
                           "effort": tier.get("effort"), "source": "router", **out}
                    append_history(rec)
                    history.append(rec)
                    verdict = "rework" if rec["rework"] else "clean"
                    print(f"  outcome: {rec['outcome']}, {verdict}, {rec['tokens_weighted']:,.0f} weighted tokens, {rec['worked_s']:.0f}s")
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
