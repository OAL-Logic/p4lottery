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
import fnmatch
import os
import glob as globmod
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
    for i, lim in enumerate(cfg.get("limits", [])):
        if not lim.get("adapter") or not lim.get("window"):
            sys.exit(f"{chosen}: limits[{i}] needs 'adapter' and 'window'")
        if not (lim.get("budget_tokens") or lim.get("max_sessions")):
            sys.exit(f"{chosen}: limits[{i}] needs 'budget_tokens' or 'max_sessions'")
        parse_window(lim["window"])
    pp = cfg.setdefault("probe_policy", {})
    pp.setdefault("min_remaining_5h", 0.10)
    pp.setdefault("min_remaining_7d", 0.10)
    burn = cfg.setdefault("burn", {})
    burn.setdefault("enabled", False)
    burn.setdefault("hours_before_reset_5h", 1.5)
    burn.setdefault("hours_before_reset_7d", 12)
    burn.setdefault("min_remaining", 0.25)
    burn.setdefault("min_score", 2)
    burn.setdefault("reorder", False)
    names = {t["name"] for t in cfg["tiers"]}
    for t in cfg["tiers"]:
        if t.get("burn_tier") and t["burn_tier"] not in names:
            sys.exit(f"{chosen}: tier '{t['name']}' has burn_tier '{t['burn_tier']}', which is not a tier name")
    for t in cfg["tiers"]:
        for cand in (t, burn_variant(cfg, t)):
            msg = effort_conflict(cfg, cand) if cand else ""
            if msg:
                sys.exit(f"{chosen}: {msg}")
    ol = cfg.setdefault("on_limit", {})
    ol.setdefault("mode", "wait")
    ol.setdefault("max_wait_hours", 6)
    ol.setdefault("margin_min", 2)
    if ol["mode"] not in ("wait", "stop"):
        sys.exit(f"{chosen}: on_limit.mode must be 'wait' or 'stop'")
    pol = cfg.setdefault("limits_policy", {})
    pol.setdefault("prefer", "stronger")
    pol.setdefault("allow_cheaper", False)
    pol.setdefault("when_all_blocked", "stop")
    pol.setdefault("max_wait_hours", 6)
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


def effort_conflict(cfg: dict, tier: dict) -> str:
    """Some harnesses reject an effort flag with a model id that already carries an effort suffix."""
    spec = cfg.get("adapters", {}).get(tier["adapter"], {})
    suffixes = spec.get("model_effort_suffixes", [])
    if tier.get("effort") and tier.get("effort_via") != "model" and "effort_args" in spec:
        if any(str(tier["model"]).endswith(x) for x in suffixes):
            return (f"tier '{tier['name']}': model '{tier['model']}' already has an effort suffix, so the effort flag "
                    f"conflicts. Use a base model id with `effort`, or drop `effort` and keep the suffix.")
    return ""


def dev_block(cfg: dict, tier: dict) -> str:
    """Build the `[adapter.dev]` table. Adapter-specific flags come from `[adapters.<name>]`."""
    spec = cfg.get("adapters", {}).get(tier["adapter"], {})
    conflict = effort_conflict(cfg, tier)
    if conflict:
        sys.exit(conflict)
    opts: dict = {}
    args = list(spec.get("base_args", []))
    if tier.get("effort") and tier.get("effort_via") != "model":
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
        state = json.loads((run_dir / "state.json").read_text(encoding="utf-8"))
        task = state.get("tasks", {}).get(ref, {})
    except (OSError, ValueError):
        state, task = {}, {}
    if not done and state.get("stopped"):
        return None  # The operator stopped the run. That says nothing about the model.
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


# --- Usage limits per harness and model --------------------------------------------------


def parse_window(text: str) -> float:
    """Parse '90m', '5h', '24h' or '7d' into seconds."""
    m = re.fullmatch(r"(\d+)([mhd])", str(text).strip())
    if not m:
        sys.exit(f"bad window '{text}': use a number plus m, h or d (for example 5h, 7d)")
    return int(m.group(1)) * {"m": 60, "h": 3600, "d": 86400}[m.group(2)]


LEDGER = ROOT / ".bmad-loop" / "usage-ledger.local.jsonl"  # git-ignored, append only
ARCHIVE_DIR = ROOT / ".bmad-loop" / "archive"


def sibling_roots() -> list[Path]:
    """Other git worktrees of this repository (for example lanes). Their runs use the same quota.

    bmad-loop unit worktrees live under `.bmad-loop/runs/` and are skipped.
    """
    try:
        out = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=ROOT, capture_output=True,
                             text=True, timeout=20, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    roots = []
    for line in out.splitlines():
        if line.startswith("worktree "):
            path = Path(line[9:])
            if path != ROOT and ".bmad-loop" not in path.parts and (path / ".bmad-loop" / "runs").is_dir():
                roots.append(path)
    return roots


def _session_entries(run_id: str, events: list[dict]) -> list[dict]:
    """One ledger entry per finished session of a run journal."""
    sessions: dict[str, tuple[str, str]] = {}
    out = []
    for e in events:
        if e.get("kind") == "session-start":
            sessions[e.get("task_id")] = (e.get("adapter") or "", e.get("model") or "")
        elif e.get("kind") == "session-end" and e.get("task_id") in sessions:
            adapter, model = sessions[e["task_id"]]
            out.append({"k": f"{run_id}:{e['task_id']}", "ts": float(e.get("ts") or 0), "a": adapter, "m": model,
                        "t": float(e.get("tokens_weighted") or 0)})
    return out


def _archive_journal(path: Path) -> tuple[str, list[dict]] | None:
    """Read only the journal of an archived run (`bmad-loop archive`). The archive stays untouched."""
    import tarfile
    try:
        with tarfile.open(path, "r:gz") as tf:
            for member in tf:
                if member.name.endswith("/journal.jsonl") and member.name.count("/") == 1:
                    raw = tf.extractfile(member).read().decode("utf-8", "replace")
                    events = []
                    for line in raw.splitlines():
                        try:
                            events.append(json.loads(line))
                        except ValueError:
                            pass
                    return member.name.split("/")[0], events
    except (OSError, tarfile.TarError, EOFError):
        pass
    return None


def _read_ledger(path: Path) -> tuple[dict[str, dict], set[str]]:
    known: dict[str, dict] = {}
    seen: set[str] = set()
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if "archive" in row:
                seen.add(row["archive"])
            elif "k" in row:
                known[row["k"]] = row
    except OSError:
        pass
    return known, seen


def usage_events(since: float) -> list[tuple[float, str, str, float]]:
    """(time, adapter, model, weighted tokens) for every finished session of every bmad-loop run.

    Sources: live run journals and archived runs. Each session is saved once in a local ledger,
    so `bmad-loop archive` or `delete` of a run does not erase its usage from the limits.
    This counts all roles and all launchers, not only router runs. Only the weighted tokens that
    bmad-loop reports are known. Usage outside bmad-loop is invisible.
    """
    known, archives_seen = _read_ledger(LEDGER)
    fresh: list[dict] = []
    journals = list(RUNS_DIR.glob("*/journal.jsonl"))
    # Other worktrees of this repository (the main checkout, lanes) share the same account quota.
    # Their data is read, never written: each checkout keeps its own ledger.
    for root in sibling_roots():
        theirs, their_seen = _read_ledger(root / ".bmad-loop" / "usage-ledger.local.jsonl")
        for k, row in theirs.items():
            known.setdefault(k, row)
        for tar in sorted((root / ".bmad-loop" / "archive").glob("*.tar.gz")):
            if tar.name in their_seen or tar.name in archives_seen:
                continue
            got = _archive_journal(tar)
            for row in _session_entries(*got) if got else []:
                known.setdefault(row["k"], row)
        journals += list((root / ".bmad-loop" / "runs").glob("*/journal.jsonl"))
    for journal in journals:
        for row in _session_entries(journal.parent.name, read_journal(journal.parent)):
            if row["k"] not in known:
                known[row["k"]] = row
                fresh.append(row)
    if ARCHIVE_DIR.exists():
        for tar in sorted(ARCHIVE_DIR.glob("*.tar.gz")):
            if tar.name in archives_seen:
                continue
            got = _archive_journal(tar)
            fresh.append({"archive": tar.name})
            if got:
                for row in _session_entries(*got):
                    if row["k"] not in known:
                        known[row["k"]] = row
                        fresh.append(row)
    if fresh:
        try:
            with LEDGER.open("a", encoding="utf-8") as fh:
                for row in fresh:
                    fh.write(json.dumps(row) + "\n")
        except OSError:
            pass
    return [(r["ts"], r["a"], r["m"], r["t"]) for r in known.values() if r["ts"] >= since]


def _to_epoch(value) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        pass
    try:
        return datetime.fromisoformat(str(value)).timestamp()
    except ValueError:
        return None


def cooldowns(now: float) -> list[tuple[str, str, float]]:
    """(adapter, model, until) for runs that a harness usage limit paused and that have not reset.

    bmad-loop records `paused_limit_class` and `paused_reset_at`. The value formats are not
    verified here: an unreadable reset time is ignored.
    """
    found = []
    for state_file in RUNS_DIR.glob("*/state.json"):
        try:
            state = json.loads(state_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        until = _to_epoch(state.get("paused_reset_at")) if state.get("paused_limit_class") else None
        if not until or until <= now:
            continue
        stage = state.get("paused_stage") or "dev"
        events = read_journal(state_file.parent)
        starts = [e for e in events if e.get("kind") == "session-start" and e.get("role") == stage]
        if starts:
            found.append((starts[-1].get("adapter") or "", starts[-1].get("model") or "", until))
    return found


def _match(adapter: str, model: str, want_adapter: str, want_model: str | None) -> bool:
    return adapter == want_adapter and (not want_model or fnmatch.fnmatch(model or "", want_model))


def next_reset(lim: dict, now: float) -> float | None:
    """Next reset of a limit with a known `resets_at` (ISO time, local zone). It repeats every window."""
    if not lim.get("resets_at"):
        return None
    base = _to_epoch(lim["resets_at"])
    if base is None:
        sys.exit(f"limit '{lim.get('name')}': bad resets_at '{lim['resets_at']}' (use 2026-12-06T22:00)")
    window = parse_window(lim["window"])
    while base <= now:
        base += window
    return base


def limit_usage(lim: dict, events: list, now: float) -> tuple[float, int, list]:
    window = parse_window(lim["window"])
    reset = next_reset(lim, now)
    start = reset - window if reset else now - window  # a known reset makes the window fixed, not rolling
    inside = sorted(
        (e for e in events if start < e[0] <= now and _match(e[1], e[2], lim["adapter"], lim.get("model"))),
        key=lambda e: e[0],
    )
    return sum(e[3] for e in inside), len(inside), inside


def limit_buckets(cfg: dict, events: list, now: float) -> list[dict]:
    """Quota buckets from [[limits]] that have a budget and a known `resets_at`. Used for burn only."""
    out = []
    for lim in cfg.get("limits", []):
        reset = next_reset(lim, now)
        if not reset or not lim.get("budget_tokens"):
            continue
        used, _, _ = limit_usage(lim, events, now)
        out.append({"adapter": lim["adapter"], "models": [lim["model"]] if lim.get("model") else [],
                    "window": "5h" if parse_window(lim["window"]) <= 86400 else "7d",
                    "remaining": max(0.0, 1 - used / lim["budget_tokens"]), "reset": reset})
    return out


# --- Real quota from the harness itself ----------------------------------------------------
# Each probe reads a first-party surface of one harness and returns buckets:
#   {"adapter", "models": [globs], "window": "5h" | "7d", "remaining": 0..1, "reset": epoch | None}
# Surfaces used (all documented or built into the harness, none uses a stored login token):
#   antigravity: the `agy usage --json` command.
#   claude:      the `rate_limits` field of the status line input, cached by
#                `scripts/claude_statusline_usage.py`.
#   codex:       `rate_limits` snapshots that the Codex CLI writes into its own session logs.
# `remaining` counts ALL use of the account (chats, other tools, other machines), unlike [[limits]].


def _iso_epoch(text) -> float | None:
    try:
        value = datetime.fromisoformat(str(text).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None
    return value if value > 86400 else None  # 1970-01-01 means "no reset time"


def _window_name(minutes: float) -> str | None:
    return "5h" if 240 <= minutes <= 360 else "7d" if 9000 <= minutes <= 11000 else None


def probe_agy(spec: dict) -> list[dict]:
    cmd = spec.get("command") or ["agy", "usage", "--json"]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=int(spec.get("timeout_s", 30)), cwd=ROOT).stdout
    groups = json.loads(out)["command"]["data"]["groups"]
    mapping = spec.get("group_models", {})
    buckets = []
    for g in groups:
        name = g.get("name", "")
        low = name.lower()
        models = mapping.get(name) or (["gemini-*"] if "gemini" in low else ["claude-*", "gpt-*"] if "claude" in low or "gpt" in low else [])
        for b in g.get("buckets", []):
            window = {"weekly": "7d", "5h": "5h"}.get(b.get("window"))
            if window and b.get("remaining_fraction") is not None:
                buckets.append({"adapter": "antigravity", "models": models, "window": window,
                                "remaining": float(b["remaining_fraction"]), "reset": _iso_epoch(b.get("reset_time"))})
    return buckets


def probe_claude(spec: dict, now: float) -> list[dict]:
    path = Path(spec.get("path", "~/.cache/bmad-loop/claude-rate-limits.json")).expanduser()
    if not path.exists() or now - path.stat().st_mtime > float(spec.get("max_age_min", 30)) * 60:
        return []  # no fresh reading: unknown, so never block on it
    limits = json.loads(path.read_text(encoding="utf-8")).get("rate_limits") or {}
    buckets = []
    for key, window in (("five_hour", "5h"), ("seven_day", "7d")):
        w = limits.get(key)
        if not isinstance(w, dict) or w.get("used_percentage") is None:
            continue
        reset = _to_epoch(w.get("resets_at"))
        used = float(w["used_percentage"]) / 100
        if reset and reset <= now:
            used = 0.0  # the window has reset since the reading
        buckets.append({"adapter": "claude", "models": spec.get("models", []), "window": window,
                        "remaining": max(0.0, 1 - used), "reset": reset})
    return buckets


def probe_codex(spec: dict, now: float) -> list[dict]:
    root = Path(spec.get("dir", "~/.codex/sessions")).expanduser()
    files = sorted(globmod.glob(str(root / "**" / "rollout-*.jsonl"), recursive=True), key=os.path.getmtime)
    if not files or now - os.path.getmtime(files[-1]) > float(spec.get("max_age_min", 60)) * 60:
        return []
    snap = None
    with open(files[-1], encoding="utf-8", errors="replace") as fh:
        for line in fh:
            if "rate_limits" in line:
                try:
                    payload = json.loads(line).get("payload") or {}
                except ValueError:
                    continue
                if isinstance(payload.get("rate_limits"), dict):
                    snap = payload["rate_limits"]
    buckets = []
    for key in ("primary", "secondary"):
        w = (snap or {}).get(key)
        if not isinstance(w, dict) or w.get("used_percent") is None:
            continue
        window = _window_name(float(w.get("window_minutes") or 0))
        if not window:
            continue
        reset = _to_epoch(w.get("resets_at"))
        used = float(w["used_percent"]) / 100
        if reset and reset <= now:
            used = 0.0
        buckets.append({"adapter": "codex", "models": spec.get("models", []), "window": window,
                        "remaining": max(0.0, 1 - used), "reset": reset})
    return buckets


PROBE_TYPES = {"agy-usage": lambda spec, now: probe_agy(spec), "claude-statusline-cache": probe_claude,
               "codex-sessions": probe_codex}


REFRESH = False  # set from --refresh-probes
PROBE_CACHE_FILE = ROOT / ".bmad-loop" / "probe-cache.local.json"  # git-ignored
# Probes that run a harness command (they contact a vendor service) are rate limited:
#   - one call per `min_interval_s` (default 30 minutes), shared by every router process
#     through a cache file, so restarting the router never repeats a recent call;
#   - never below 5 minutes, even if the config asks for less.
COMMAND_PROBES = {"agy-usage"}
DEFAULT_PROBE_INTERVAL_S = 1800
MIN_PROBE_INTERVAL_S = 300


def _read_probe_cache() -> dict:
    try:
        return json.loads(PROBE_CACHE_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write_probe_cache(cache: dict) -> None:
    try:
        PROBE_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        PROBE_CACHE_FILE.write_text(json.dumps(cache), encoding="utf-8")
    except OSError:
        pass


def probe_buckets(cfg: dict, now: float, refresh: bool = False) -> list[dict]:
    """Run every configured probe. A probe that fails is reported and skipped, never fatal."""
    buckets = []
    for spec in cfg.get("probes", []):
        key = json.dumps(spec, sort_keys=True)
        interval = max(MIN_PROBE_INTERVAL_S, float(spec.get("min_interval_s", DEFAULT_PROBE_INTERVAL_S)))
        if spec.get("type") in COMMAND_PROBES:
            hit = _read_probe_cache().get(key)
            if hit and 0 <= now - hit["at"] < interval and not (refresh and now - hit["at"] >= MIN_PROBE_INTERVAL_S):
                buckets += hit["buckets"]
                continue
        fn = PROBE_TYPES.get(spec.get("type"))
        if not fn:
            print(f"  probe: unknown type '{spec.get('type')}' (known: {', '.join(PROBE_TYPES)})")
            continue
        try:
            got = fn(spec, now)
            if spec.get("type") in COMMAND_PROBES:
                cache = _read_probe_cache()
                cache[key] = {"at": now, "buckets": got}
                _write_probe_cache(cache)
            buckets += got
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
            print(f"  probe {spec.get('type')} failed ({type(exc).__name__}: {exc}); ignoring it")
    return buckets


def tier_block(cfg: dict, tier: dict, events: list, cools: list, now: float, est: float, buckets: list | None = None) -> tuple[bool, str, float | None]:
    """Is the tier blocked now? Returns (blocked, reason, time it frees up or None if unknown)."""
    reasons, frees = [], []
    for adapter, model, until in cools:
        if _match(tier["adapter"], tier["model"], adapter, model):
            reasons.append(f"usage-limit pause until {datetime.fromtimestamp(until):%m-%d %H:%M}")
            frees.append(until)
    for b in buckets or []:
        if b["adapter"] != tier["adapter"]:
            continue
        if b["models"] and not any(fnmatch.fnmatch(tier["model"] or "", g) for g in b["models"]):
            continue
        floor = float(cfg["probe_policy"][f"min_remaining_{b['window']}"])
        if b["remaining"] < floor and not (b["reset"] and b["reset"] <= now):
            when = f", resets {datetime.fromtimestamp(b['reset']):%m-%d %H:%M}" if b["reset"] else ""
            reasons.append(f"{b['adapter']} {b['window']} quota {b['remaining']:.0%} left (floor {floor:.0%}{when})")
            frees.append(b["reset"])
    for lim in cfg.get("limits", []):
        if not _match(tier["adapter"], tier["model"], lim["adapter"], lim.get("model")):
            continue
        used, sessions, inside = limit_usage(lim, events, now)
        budget, cap = lim.get("budget_tokens"), lim.get("max_sessions")
        over_tokens = bool(budget) and used + est > budget
        over_sessions = bool(cap) and sessions + 1 > cap
        if not (over_tokens or over_sessions):
            continue
        what = f"{used:,.0f}+{est:,.0f}/{budget:,.0f} tokens" if over_tokens else f"{sessions}/{cap} sessions"
        reasons.append(f"{lim.get('name') or lim['adapter']} {lim['window']}: {what}")
        # Find when enough old usage leaves the rolling window.
        window, t_used, t_n, free_at = parse_window(lim["window"]), used, sessions, None
        if next_reset(lim, now):
            frees.append(next_reset(lim, now))  # a fixed window frees everything at its reset
            continue
        for ev in inside:
            t_used -= ev[3]
            t_n -= 1
            if not ((budget and t_used + est > budget) or (cap and t_n + 1 > cap)):
                free_at = ev[0] + window
                break
        frees.append(free_at)
    if not reasons:
        return False, "", None
    known = None if any(f is None for f in frees) else max(frees)
    return True, "; ".join(reasons), known


# --- Use-it-or-lose-it: spend quota that is about to reset ---------------------------------
# Quota that is still unused when its window resets is lost. Near a reset, a tier whose quota
# is healthy may run a stronger variant (higher effort, a stronger model, or another tier).


def matching_buckets(tier: dict, buckets: list[dict]) -> list[dict]:
    out = []
    for b in buckets:
        if b["adapter"] != tier["adapter"]:
            continue
        if b["models"] and not any(fnmatch.fnmatch(tier["model"] or "", g) for g in b["models"]):
            continue
        out.append(b)
    return out


def burn_state(cfg: dict, tier: dict, buckets: list[dict], now: float) -> tuple[bool, str]:
    """True when a reset is near and every quota bucket of the tier has plenty left."""
    cfgb = cfg["burn"]
    mine = matching_buckets(tier, buckets)
    if not mine or any(b["remaining"] < float(cfgb["min_remaining"]) for b in mine):
        return False, ""
    for b in mine:
        hours = float(cfgb["hours_before_reset_5h" if b["window"] == "5h" else "hours_before_reset_7d"])
        if b["reset"] and 0 < b["reset"] - now <= hours * 3600:
            left = (b["reset"] - now) / 3600
            return True, f"{b['adapter']} {b['window']} quota {b['remaining']:.0%} left, resets in {left:.1f}h"
    return False, ""


def burn_variant(cfg: dict, tier: dict) -> dict | None:
    """The stronger variant of a tier, from its burn_tier, burn_model or burn_effort keys."""
    if tier.get("burn_tier"):
        return next(t for t in cfg["tiers"] if t["name"] == tier["burn_tier"])
    if tier.get("burn_model") or tier.get("burn_effort"):
        variant = dict(tier)
        variant["name"] = f"{tier['name']}+burn"
        if tier.get("burn_model"):
            variant["model"] = tier["burn_model"]
        if tier.get("burn_effort"):
            variant["effort"] = tier["burn_effort"]
        return variant
    return None


def try_burn(cfg: dict, tier: dict, points: int, buckets: list[dict], now: float, events: list | None = None) -> tuple[dict, str]:
    """Swap to the burn variant when it makes sense for this ticket. Returns (tier, note)."""
    if not cfg["burn"]["enabled"] or points < int(cfg["burn"]["min_score"]):
        return tier, ""
    variant = burn_variant(cfg, tier)
    if not variant:
        return tier, ""
    burning, why = burn_state(cfg, tier, buckets, now)
    if not burning:
        return tier, ""
    # The variant must also be on quota that is healthy and about to reset.
    ok, _ = burn_state(cfg, variant, buckets, now)
    blocked, _, _ = tier_block(cfg, variant, events or [], [], now, 0, buckets)
    if blocked or not ok:
        return tier, ""
    return variant, f"burn: {why}; using {variant['name']}"


def burn_sources(cfg: dict) -> bool:
    """Burn needs a reset time: from a probe, or from a [[limits]] entry with `resets_at`."""
    return bool(cfg.get("probes")) or any(lim.get("resets_at") for lim in cfg.get("limits", []))


def limit_events(cfg: dict, now: float) -> list:
    longest = max([parse_window(lim["window"]) for lim in cfg.get("limits", [])] or [0])
    return usage_events(now - longest) if longest else []


def burn_buckets(cfg: dict, now: float) -> list[dict]:
    return probe_buckets(cfg, now) + limit_buckets(cfg, limit_events(cfg, now), now)


def tier_estimate(cfg: dict, tier: dict, records: list[dict]) -> float:
    """Expected weighted tokens for one ticket on this tier: history mean, else the config value."""
    recent = [r["tokens_weighted"] for r in records if r.get("tier") == tier["name"] and r.get("tokens_weighted")][-10:]
    return sum(recent) / len(recent) if recent else float(tier.get("est_tokens", 0))


def pick_available(cfg: dict, idx: int, events: list, cools: list, now: float, records: list[dict], buckets: list | None = None):
    """Return (tier index or None, note, earliest free time or None).

    A blocked tier gives way to the nearest free tier. Direction order comes from
    `[limits_policy]`: `prefer` first, and the other way only when `allow_cheaper` is true
    (a cheaper tier for a hard ticket is a quality risk, so it is opt-in).
    """
    tiers, pol = cfg["tiers"], cfg["limits_policy"]
    order = [idx]
    stronger = list(range(idx + 1, len(tiers)))
    cheaper = list(range(idx - 1, -1, -1))
    if pol["prefer"] == "stronger":
        order += stronger + (cheaper if pol["allow_cheaper"] else [])
    else:
        order += (cheaper if pol["allow_cheaper"] else []) + stronger
    frees, first_reason = [], ""
    for cand in order:
        blocked, reason, free_at = tier_block(cfg, tiers[cand], events, cools, now, tier_estimate(cfg, tiers[cand], records), buckets)
        if not blocked:
            note = "" if cand == idx else f"limits: tier {idx} '{tiers[idx]['name']}' is blocked ({first_reason}); using tier {cand}"
            return cand, note, None
        if cand == idx:
            first_reason = reason
        frees.append(free_at)
    known = None if any(f is None for f in frees) else min(frees)
    return None, f"limits: no tier is free ({first_reason})", known


def print_usage(cfg: dict) -> None:
    now = datetime.now().timestamp()
    limits = cfg.get("limits", [])
    if not limits and not cfg.get("probes"):
        print("No [[limits]] or [[probes]] in the config.")
        return
    for b in probe_buckets(cfg, now, refresh=REFRESH):
        reset = f", resets {datetime.fromtimestamp(b['reset']):%m-%d %H:%M}" if b["reset"] else ""
        floor = float(cfg["probe_policy"][f"min_remaining_{b['window']}"])
        flag = " BLOCKED" if b["remaining"] < floor and not (b["reset"] and b["reset"] <= now) else ""
        print(f"  probe {b['adapter']}/{','.join(b['models']) or '*'} {b['window']}: {b['remaining']:.0%} left{reset}{flag}")
    if not limits:
        return
    longest = max(parse_window(lim["window"]) for lim in limits)
    events = usage_events(now - longest)
    print("Usage from bmad-loop run journals only (weighted tokens). Other use of the same quota is invisible.")
    for lim in limits:
        used, sessions, inside = limit_usage(lim, events, now)
        parts = []
        if lim.get("budget_tokens"):
            parts.append(f"{used:,.0f}/{lim['budget_tokens']:,.0f} tokens ({used / lim['budget_tokens']:.0%})")
        if lim.get("max_sessions"):
            parts.append(f"{sessions}/{lim['max_sessions']} sessions")
        reset = f", oldest entry leaves at {datetime.fromtimestamp(inside[0][0] + parse_window(lim['window'])):%m-%d %H:%M}" if inside else ""
        warn = " WARN" if lim.get("budget_tokens") and used / lim["budget_tokens"] >= float(lim.get("warn_at", 0.8)) else ""
        label = f"{lim.get('name') or lim['adapter']} [{lim['adapter']}/{lim.get('model') or '*'}] {lim['window']}"
        print(f"  {label}: {', '.join(parts)}{reset}{warn}")
    for adapter, model, until in cooldowns(now):
        print(f"  usage-limit pause: {adapter}/{model} until {datetime.fromtimestamp(until):%m-%d %H:%M}")


# --- Concurrency guard ---------------------------------------------------------------------

LOCK = ROOT / ".bmad-loop" / "router.local.lock"


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def live_runs() -> list[dict]:
    """bmad-loop runs of this project whose engine process is alive and that are not finished.

    bmad-loop does not mark a ticket as taken until it is built. A second run with no story
    filter (for example a resumed run) can therefore pick the same ticket as a running run.
    """
    found = []
    for run_dir in RUNS_DIR.glob("*"):
        try:
            state = json.loads((run_dir / "state.json").read_text(encoding="utf-8"))
            pid = int((run_dir / "engine.pid").read_text(encoding="utf-8").strip().split()[0])
        except (OSError, ValueError, IndexError):
            continue
        if state.get("finished") or state.get("stopped") or state.get("crashed"):
            continue
        if _alive(pid):
            found.append({"run_id": state.get("run_id") or run_dir.name, "story_filter": state.get("story_filter"),
                          "tasks": sorted(state.get("tasks", {}))})
    return found


def take_router_lock() -> str:
    """Refuse to start when another router is alive. Returns an error text or ''."""
    if LOCK.exists():
        try:
            other = int(LOCK.read_text(encoding="utf-8").strip())
            if other != os.getpid() and _alive(other):
                return f"another router is running (pid {other})"
        except (OSError, ValueError):
            pass
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    LOCK.write_text(str(os.getpid()), encoding="utf-8")
    return ""


def release_router_lock() -> None:
    try:
        if LOCK.read_text(encoding="utf-8").strip() == str(os.getpid()):
            LOCK.unlink()
    except OSError:
        pass


# --- Runs paused on a usage limit ------------------------------------------------------------
# bmad-loop pauses a run when a harness reports a usage limit that its own wait cannot cover
# (`quota_wait_max_min`). The pause records `paused_limit_class` ("wait" or "blocked") and
# `paused_reset_at` (an ISO time). `bmad-loop resolve <run> --at-reset` waits for the reset and
# resumes the run. Credit exhaustion ("blocked") never resumes on its own.


def limit_pause(state: dict) -> dict | None:
    cls = state.get("paused_limit_class")
    if not cls:
        return None
    reset = None
    if state.get("paused_reset_at"):
        try:
            reset = datetime.fromisoformat(state["paused_reset_at"]).timestamp()
        except ValueError:
            reset = None
    return {"class": cls, "reset": reset, "run_id": state.get("run_id"), "story": state.get("paused_story_key")}


def schedule_hint(wake: float) -> str:
    """Commands that restart this router at `wake`. Printed only: nothing is installed."""
    import shlex
    argv = [a for a in sys.argv[1:] if a not in ("--dry-run",)]
    inner = ["python3", str(Path(__file__).resolve()), *argv]
    when = datetime.fromtimestamp(wake)
    cmd = " ".join(shlex.quote(a) for a in inner)
    return (
        f"  To restart the router at {when:%Y-%m-%d %H:%M}, run one of these yourself:\n"
        f"    systemd-run --user --unit=bmad-router-resume --on-calendar='{when:%Y-%m-%d %H:%M:%S}' "
        f"--working-directory={shlex.quote(str(ROOT))} {cmd}\n"
        f"    (crontab, one shot: {when.minute} {when.hour} {when.day} {when.month} * cd {shlex.quote(str(ROOT))} && {cmd})\n"
        "  The WSL machine must be running at that time. Remove the timer afterwards: "
        "systemctl --user stop bmad-router-resume.timer"
    )


def handle_limit_pause(cfg: dict, mode: str, run_dir: Path, state: dict, now: float) -> tuple[str, int]:
    """React to a run paused on a usage limit. Returns ("resumed", rc) or ("stop", exit code)."""
    pause = limit_pause(state)
    rid = pause["run_id"]
    ol = cfg["on_limit"]
    if pause["class"] == "blocked":
        print(f"  Run {rid} is paused on a blocking limit (credit exhaustion). It never resumes by itself.")
        print(f"  Add credit or change the model, then: bmad-loop resolve {rid} --no-interactive")
        return "stop", 6
    if pause["reset"] is None:
        print(f"  Run {rid} is paused on a usage limit with no usable reset time.")
        print(f"  Wait it out, then: bmad-loop resolve {rid} --no-interactive")
        return "stop", 6
    margin = int(ol["margin_min"])
    wake = pause["reset"] + margin * 60
    wait_s = wake - now
    cap_s = float(ol["max_wait_hours"]) * 3600
    when = datetime.fromtimestamp(pause["reset"])
    if mode == "stop" or wait_s > cap_s:
        why = "on-limit is 'stop'" if mode == "stop" else f"the reset is {wait_s / 3600:.1f}h away (max_wait_hours {ol['max_wait_hours']})"
        print(f"  Run {rid} is paused on a usage limit that resets {when:%m-%d %H:%M}; not waiting ({why}).")
        print(f"  Resume it by hand after the reset: bmad-loop resolve {rid} --at-reset")
        print(schedule_hint(max(wake, now + 60)))
        return "stop", 6
    cap_min = int(((state.get("policy_snapshot") or {}).get("limits") or {}).get("quota_wait_max_min", 300) or 0)
    if wait_s <= 0 or not cap_min or wait_s / 60 <= cap_min:
        cmd = ["bmad-loop", "resolve", rid, "--at-reset", "--margin-min", str(margin)]
        print(f"  Run {rid} is paused on a usage limit (reset {when:%m-%d %H:%M}). Waiting with bmad-loop, then resuming.")
    else:
        print(f"  Run {rid} is paused on a usage limit (reset {when:%m-%d %H:%M}). Sleeping {wait_s / 60:.0f} min here, then resuming.")
        while (left := wake - datetime.now().timestamp()) > 0:
            time.sleep(min(left, 60))
        cmd = ["bmad-loop", "resolve", rid, "--no-interactive"]
    rc = subprocess.run(cmd, cwd=ROOT).returncode
    return "resumed", rc


def paused_runs() -> list[tuple[Path, dict]]:
    """Runs that are paused or stopped, not finished, and whose engine is gone. They wait for a person or a reset."""
    found = []
    for run_dir in RUNS_DIR.glob("*"):
        try:
            state = json.loads((run_dir / "state.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if state.get("finished") or state.get("crashed") or not state.get("paused_reason"):
            continue
        try:
            pid = int((run_dir / "engine.pid").read_text(encoding="utf-8").strip().split()[0])
            if _alive(pid):
                continue
        except (OSError, ValueError, IndexError):
            pass
        found.append((run_dir, state))
    return found


def paused_refs(runs: list[tuple[Path, dict]]) -> set[str]:
    refs: set[str] = set()
    for _, state in runs:
        if state.get("story_filter"):
            refs.add(str(state["story_filter"]))
        refs.update(str(k) for k, t in (state.get("tasks") or {}).items() if t.get("phase") not in ("done", None))
    return refs


# --- Lanes: one checkout per parallel epic ----------------------------------------------------
# bmad-loop runs one ticket at a time per checkout. Two writers in one checkout race on the
# merge and on shared data files. A lane is a git worktree on its own `lane/<name>` branch with
# its own copy of the local config. Each lane runs its own router. Usage from every lane counts
# against the same quota, because `usage_events` also reads the journals of sibling worktrees.

LANE_FILES = [".bmad-loop/policy.toml", ".bmad-loop/router.local.toml", ".pii-blocklist.local"]
LANE_MARK = ".bmad-loop/lane.local.json"


def story_contexts(epic: str) -> dict[str, list[str]]:
    """Map story ref to its `context:` paths, for the not finished stories of an epic number."""
    rows = [r for r in run_json(["next"])["ready_to_start"] + run_json(["next"]).get("blocked", [])
            if str(r["ref"]).startswith(f"{epic}.")]
    out: dict[str, list[str]] = {str(r["ref"]): [] for r in rows}
    for row in rows:
        for f in ROOT.glob(f"_bmad-output/**/{row['epic']}/tickets/story-*.md"):
            text = f.read_text(encoding="utf-8")
            if re.search(rf"^id:\s*{re.escape(str(row['id']))}\s*$", text, re.M):
                m = re.search(r"^context:\s*\[(.*?)\]", text, re.M)
                out[str(row["ref"])] = re.findall(r"[\"']([^\"']+)[\"']", m.group(1)) if m else []
    return out


def paths_overlap(a: str, b: str) -> bool:
    a, b = a.rstrip("/"), b.rstrip("/")
    return a == b or a.startswith(b + "/") or b.startswith(a + "/")


def lane_worktrees() -> list[dict]:
    lanes = []
    for root in sibling_roots_all():
        mark = root / LANE_MARK
        if mark.is_file():
            try:
                lanes.append({"path": root, **json.loads(mark.read_text(encoding="utf-8"))})
            except ValueError:
                pass
    return lanes


def sibling_roots_all() -> list[Path]:
    try:
        out = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=ROOT, capture_output=True,
                             text=True, timeout=20, check=True).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [Path(l[9:]) for l in out.splitlines() if l.startswith("worktree ") and ".bmad-loop" not in Path(l[9:]).parts]


def lane_add(name: str, epic: str | None, vs: list[str]) -> int:
    if not epic:
        print("--lane-add needs --epic <number>: the epic this lane owns.")
        return 2
    if not re.fullmatch(r"[A-Za-z0-9._-]+", name):
        print("Lane names use letters, digits, dot, dash and underscore only.")
        return 2
    dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT,
                           capture_output=True, text=True).stdout.strip()
    if dirty:
        print("The git tree is not clean. Commit or stash first: the lane starts from HEAD.")
        return 2
    for lane in lane_worktrees():
        if str(lane["epic"]) == str(epic):
            print(f"Epic {epic} already belongs to lane '{lane['name']}' ({lane['path']}). One lane owns one epic.")
            return 2
    mine = story_contexts(epic)
    if not mine:
        print(f"No open ticket found for epic {epic}.")
        return 2
    others = {e: story_contexts(e) for e in set(vs) | {str(l["epic"]) for l in lane_worktrees()} if e != epic}
    clash = []
    for e, stories in others.items():
        for ref_a, ctx_a in mine.items():
            for ref_b, ctx_b in stories.items():
                for pa in ctx_a:
                    for pb in ctx_b:
                        if paths_overlap(pa, pb):
                            clash.append(f"{ref_a} ({pa}) and {ref_b} ({pb})")
    if clash:
        print(f"Overlap between epic {epic} and the other lane epics. Parallel writers would conflict on these paths:")
        for line in sorted(set(clash))[:12]:
            print(f"  - {line}")
        print("Pick epics that touch different paths, or run these tickets in series. Nothing was created.")
        return 2
    unknown = sorted(r for e, st in {epic: mine, **others}.items() for r, c in st.items() if not c)
    if unknown:
        print(f"Warning: {len(unknown)} tickets have no `context:` paths (not refined), so overlap cannot be checked for them:")
        print("  " + ", ".join(unknown[:14]) + (" ..." if len(unknown) > 14 else ""))
        print("  Refine them first for a real check, or confirm by hand that the epics touch different code.")
    path = ROOT.parent / f"{ROOT.name}-lane-{name}"
    branch = f"lane/{name}"
    if path.exists():
        print(f"{path} already exists.")
        return 2
    rc = subprocess.run(["git", "worktree", "add", "-b", branch, str(path)], cwd=ROOT).returncode
    if rc:
        return rc
    for rel in LANE_FILES:
        src, dst = ROOT / rel, path / rel
        if src.is_file() and not dst.exists():
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_bytes(src.read_bytes())
            print(f"  copied {rel}")
    (path / LANE_MARK).parent.mkdir(parents=True, exist_ok=True)
    (path / LANE_MARK).write_text(json.dumps({"name": name, "epic": epic, "branch": branch}) + "\n", encoding="utf-8")
    print(f"Lane '{name}' ready: {path}  (branch {branch}, epic {epic}, {len(mine)} open tickets)")
    print(f"  Run it:   cd {path} && python3 scripts/bmad_loop_router.py --epic {epic}")
    print(f"  Merge it: from {ROOT}, when the lane has no live run: git merge {branch}")
    print("  Tickets of the other epics stay with their own lane. Usage from all lanes counts on one quota.")
    return 0


def lane_list() -> int:
    lanes = lane_worktrees()
    if not lanes:
        print("No lanes. Create one with: --lane-add NAME --epic N")
        return 0
    for lane in lanes:
        root = lane["path"]
        ahead = subprocess.run(["git", "rev-list", "--count", f"HEAD..{lane['branch']}"], cwd=ROOT,
                               capture_output=True, text=True).stdout.strip() or "?"
        live = 0
        for rd in (root / ".bmad-loop" / "runs").glob("*"):
            try:
                pid = int((rd / "engine.pid").read_text(encoding="utf-8").split()[0])
                live += _alive(pid)
            except (OSError, ValueError, IndexError):
                pass
        print(f"{lane['name']}: epic {lane['epic']}, branch {lane['branch']}, {ahead} commits to merge, "
              f"{'LIVE run' if live else 'no live run'}\n  {root}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--epic", help="only tickets whose ref starts with '<epic>.'")
    ap.add_argument("--max", type=int, default=1, help="tickets to run (default 1)")
    ap.add_argument("--dry-run", action="store_true", help="print the plan, change nothing")
    ap.add_argument("--config", type=Path, help="router TOML (default: .bmad-loop/router.local.toml, else the example)")
    ap.add_argument("--adaptive", action="store_true", help="raise a tier when its recent rework rate is too high")
    ap.add_argument("--report", action="store_true", help="print outcome statistics per tier, then exit")
    ap.add_argument("--suggest", action="store_true", help="print config change hints from the history, then exit")
    ap.add_argument("--allow-concurrent", action="store_true",
                    help="start tickets even when another bmad-loop run is live (can pick the same ticket)")
    ap.add_argument("--usage", action="store_true", help="print usage against [[limits]], then exit")
    ap.add_argument("--refresh-probes", action="store_true",
                    help="allow --usage to refresh a command probe once its cache is older than 5 minutes")
    ap.add_argument("--on-limit", choices=["wait", "stop"],
                    help="when a run pauses on a usage limit: wait for the reset and resume, or stop (default: config)")
    ap.add_argument("--lane-add", metavar="NAME", help="create a parallel lane (git worktree) for --epic; see --lanes")
    ap.add_argument("--lane-vs", action="append", default=[], metavar="EPIC",
                    help="also check the lane epic for overlap with this epic (repeatable), for example the main checkout's epic")
    ap.add_argument("--lanes", action="store_true", help="list lanes with their epic, branch and live runs")
    ap.add_argument("--no-limits", action="store_true", help="ignore [[limits]] for this run")
    ap.add_argument("--backfill", action="store_true", help="import past bmad-loop runs into the history, then exit")
    ap.add_argument("--force", action="append", default=[], metavar="REF=TIER", help="fixed tier index")
    args = ap.parse_args()
    cfg = load_config(args.config)
    if args.on_limit:
        cfg["on_limit"]["mode"] = args.on_limit
    if args.lanes:
        return lane_list()
    if args.lane_add:
        return lane_add(args.lane_add, args.epic, args.lane_vs)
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
    if args.usage:
        global REFRESH
        REFRESH = args.refresh_probes
        print_usage(cfg)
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

    if not args.dry_run:
        err = take_router_lock()
        if err:
            print(f"{err}. Stopping.")
            return 5
    entries = load_entries()
    original = POLICY.read_text(encoding="utf-8")
    done: list[str] = []
    if args.dry_run and (cfg.get("probes") or cfg.get("limits")) and not args.no_limits:
        print_usage(cfg)
    skip_refs: set[str] = set()
    for run_dir, state in paused_runs():
        pause = limit_pause(state)
        label = f"{state.get('run_id')} ({state.get('story_filter') or 'all tickets'})"
        if not pause:
            print(f"Skipping tickets of paused run {label}: {state.get('paused_reason')}. Resolve it with bmad-loop resolve.")
            skip_refs |= paused_refs([(run_dir, state)])
            continue
        if args.dry_run:
            reset = f" (resets {datetime.fromtimestamp(pause['reset']):%m-%d %H:%M})" if pause["reset"] else ""
            print(f"Run {label} is paused on a usage limit{reset}. Its ticket is skipped.")
            skip_refs |= paused_refs([(run_dir, state)])
            continue
        print(f"Recovering run {label}, paused on a usage limit.")
        action, rc0 = handle_limit_pause(cfg, cfg["on_limit"]["mode"], run_dir, state, datetime.now().timestamp())
        if action == "stop":
            print("  Its ticket is skipped. The router goes on with other tickets.")
            skip_refs |= paused_refs([(run_dir, state)])
        elif rc0 != 0:
            print(f"  The resumed run exited {rc0}. Stopping.")
            return rc0
    try:
        while len(done) < args.max:
            if not args.allow_concurrent and not args.dry_run:
                live = live_runs()
                if live:
                    names = ", ".join(f"{r['run_id']} ({r['story_filter'] or 'all tickets'})" for r in live)
                    print(f"Another bmad-loop run is live: {names}.")
                    print("It can pick the same ticket as the router. Stop it first, or use --allow-concurrent.")
                    return 5
            ready = run_json(["next"])["ready_to_start"]
            ready = [r for r in ready if r["ref"] not in done and r["ref"] not in skip_refs and not r.get("hitl")]
            if args.epic:
                ready = [r for r in ready if str(r["ref"]).startswith(f"{args.epic}.")]
            if not ready:
                print("No ready ticket left.")
                break
            row = ready[0]
            if cfg["burn"]["enabled"] and cfg["burn"]["reorder"] and burn_sources(cfg) and not args.no_limits and len(ready) > 1:
                # While a quota burns, start the hardest ticket that can use it, not the first in order.
                now0 = datetime.now().timestamp()
                top_buckets = burn_buckets(cfg, now0)
                best = None
                for cand in ready:
                    pts, _ = score(cfg, cand, entries.get((cand["epic"], int(cand["id"]))) if cand.get("id") is not None else None)
                    base = tiers[tier_for(cfg, pts)]
                    if pts >= int(cfg["burn"]["min_score"]) and burn_variant(cfg, base) and burn_state(cfg, base, top_buckets, now0)[0]:
                        if best is None or pts > best[0]:
                            best = (pts, cand)
                if best and best[1] is not ready[0]:
                    print(f"\nreorder: starting {best[1]['ref']} (score {best[0]}) first, because its quota is about to reset")
                    row = best[1]
            entry = entries.get((row["epic"], int(row["id"]))) if row.get("id") is not None else None
            points, reasons = score(cfg, row, entry)
            idx = forced.get(row["ref"], tier_for(cfg, points))
            note = ""
            print(f"\n[{row['ref']}] {row['title'][:80]}")
            if adaptive_on and row["ref"] not in forced:
                idx, note = adapt_tier(cfg, history, idx)
            if (cfg.get("limits") or cfg.get("probes")) and not args.no_limits:
                if row["ref"] in forced:
                    pass  # A forced tier is obeyed, even over a limit.
                else:
                    while True:
                        now = datetime.now().timestamp()
                        longest = max([parse_window(lim["window"]) for lim in cfg.get("limits", [])] or [0])
                        new_idx, lim_note, free_at = pick_available(
                            cfg, idx, usage_events(now - longest) if longest else [], cooldowns(now), now, history,
                            probe_buckets(cfg, now),
                        )
                        if new_idx is not None:
                            if lim_note:
                                note = (note + "; " if note else "") + lim_note
                            idx = new_idx
                            break
                        print(f"  {lim_note}")
                        wait_cap = float(cfg["limits_policy"]["max_wait_hours"]) * 3600
                        waits = cfg["limits_policy"]["when_all_blocked"] == "wait"
                        if args.dry_run or not waits or free_at is None or free_at - now > wait_cap:
                            when = f"free at {datetime.fromtimestamp(free_at):%m-%d %H:%M}" if free_at else "free time unknown"
                            print(f"  Stopping: all tiers are blocked ({when}).")
                            return 0 if args.dry_run else 4
                        print(f"  Waiting until {datetime.fromtimestamp(free_at):%m-%d %H:%M} for a tier to free up.")
                        time.sleep(max(60, free_at - now + 30))
            tier = tiers[idx]
            if cfg["burn"]["enabled"] and row["ref"] not in forced and burn_sources(cfg) and not args.no_limits:
                nowb = datetime.now().timestamp()
                tier, burn_note = try_burn(cfg, tier, points, burn_buckets(cfg, nowb), nowb, limit_events(cfg, nowb))
                if burn_note:
                    note = (note + "; " if note else "") + burn_note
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
            for run_dir, state in find_runs(started, str(row["ref"])):
                if limit_pause(state):
                    action, rc2 = handle_limit_pause(cfg, cfg["on_limit"]["mode"], run_dir, state, datetime.now().timestamp())
                    if action == "stop":
                        return rc2
                    rc = rc2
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
            release_router_lock()
    return 0


if __name__ == "__main__":
    sys.exit(main())
