#!/usr/bin/env python3
"""Compatibility shim. The dispatcher lives in engine/modules/dispatch/caixa.py.

Prefer: ./p4lottery dispatch
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from engine.modules.dispatch.caixa import *  # noqa: F401,F403,E402
from engine.modules.dispatch.caixa import main  # noqa: E402

if __name__ == "__main__":
    main()
