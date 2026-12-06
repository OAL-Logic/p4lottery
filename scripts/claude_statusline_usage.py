#!/usr/bin/env python3
"""Claude Code status line command that also caches the plan rate limits for the router.

Claude Code passes a JSON object on stdin to the status line command. For Pro and Max
subscribers it holds `rate_limits` (`five_hour` and `seven_day`, each with `used_percentage`
and `resets_at`). The field is absent before the first API response and for other account
types, so this script treats it as optional.

This script writes the object to a cache file and prints a short line. The router reads the
cache (probe type `claude-statusline-cache` in the router config). It reads no login token
and calls no network endpoint.

Install in your own Claude Code settings (it is not installed for you):
    "statusLine": {"type": "command", "command": "python3 <repo>/scripts/claude_statusline_usage.py"}
For sessions that bmad-loop launches, add the same `statusLine` key to the settings file that
your dev tier passes with `--settings`.

Cache path: $BMAD_LOOP_USAGE_CACHE, else ~/.cache/bmad-loop/claude-rate-limits.json.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path


def main() -> int:
    try:
        data = json.load(sys.stdin)
    except ValueError:
        data = {}
    limits = data.get("rate_limits") if isinstance(data, dict) else None
    if isinstance(limits, dict):
        path = Path(os.environ.get("BMAD_LOOP_USAGE_CACHE", "~/.cache/bmad-loop/claude-rate-limits.json")).expanduser()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=path.parent)
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump({"rate_limits": limits}, fh)
            os.replace(tmp, path)  # atomic: the router never reads a half-written file
        except OSError:
            pass
    parts = []
    for key, label in (("five_hour", "5h"), ("seven_day", "7d")):
        window = (limits or {}).get(key)
        if isinstance(window, dict) and window.get("used_percentage") is not None:
            parts.append(f"{label} {float(window['used_percentage']):.0f}%")
    model = (data.get("model") or {}).get("display_name") if isinstance(data, dict) else None
    print(" · ".join(([model] if model else []) + parts) or "usage n/a")
    return 0


if __name__ == "__main__":
    sys.exit(main())
