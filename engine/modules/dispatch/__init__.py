"""
Dispatcher registry (`p4lottery dispatch`)
==========================================
Maps a game id (e.g. ``br/mega-sena``) to the dispatcher that serves it.
A jurisdiction code alone (``br``) selects that jurisdiction's default.

To add a jurisdiction: create ``engine/modules/dispatch/<code>.py`` with a
`Dispatcher` subclass and add it to `_DISPATCHERS` below.
"""

from __future__ import annotations

from typing import Optional

from engine.modules.dispatch.base import DispatchRequest, Dispatcher
from engine.modules.dispatch.caixa import CaixaDispatcher

_DISPATCHERS: tuple[Dispatcher, ...] = (CaixaDispatcher(),)

#: Used when --game is omitted (keeps pre-registry behavior).
DEFAULT_JURISDICTION = "br"


def list_dispatchers() -> tuple[Dispatcher, ...]:
    return _DISPATCHERS


def get_dispatcher(game: Optional[str] = None) -> Dispatcher:
    """Resolve a dispatcher by game id or jurisdiction code. Raise LookupError if none."""
    key = (game or DEFAULT_JURISDICTION).strip().lower()
    for d in _DISPATCHERS:
        if key in d.game_ids or key == d.jurisdiction:
            return d
    available = ", ".join(sorted(g for d in _DISPATCHERS for g in d.game_ids))
    raise LookupError(f"No dispatcher for '{game}'. Available games: {available}")


__all__ = ["DispatchRequest", "Dispatcher", "get_dispatcher", "list_dispatchers", "DEFAULT_JURISDICTION"]
