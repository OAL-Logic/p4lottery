"""
Game Lookup Service 🎲
======================
Finds the adapter for a game id or alias.

Framework-agnostic: no Typer, Rich or FastAPI. A caller that needs terminal or
HTTP behavior catches `UnknownGameError` and maps it. The CLI prints the
"not available" message and exits with code 1 (`engine.cli.utils.get_adapter`).
The API answers HTTP 404 (`engine.api.main`).
"""

from __future__ import annotations

import importlib
from typing import Any

from engine.adapters.registry import registry

# Adapter short-name (registry.yaml's `adapter:` field) -> fully-qualified class path.
# Module-level (rather than local to get_game_adapter()) so it can be cross-checked against
# data/registry.yaml directly — see tests/test_adapters_registry_consistency.py, added
# after dupla_sena/dia_de_sorte/lotomania sat here fully wired but missing from the
# registry, making them unreachable from the CLI despite being fully implemented.
ADAPTER_MAP = {
    "mega_sena": "engine.adapters.br.mega_sena.MegaSenaAdapter",
    "lotofacil": "engine.adapters.br.lotofacil.LotofacilAdapter",
    "quina": "engine.adapters.br.quina.QuinaAdapter",
    "dupla_sena": "engine.adapters.br.dupla_sena.DuplaSenaAdapter",
    "dia_de_sorte": "engine.adapters.br.dia_de_sorte.DiaDeSorteAdapter",
    "mais_milionaria": "engine.adapters.br.mais_milionaria.MaisMilionariaAdapter",
    "lotomania": "engine.adapters.br.lotomania.LotomaniaAdapter",
    "powerball": "engine.adapters.us.powerball.PowerballAdapter",
    "mega_millions": "engine.adapters.us.mega_millions.MegaMillionsAdapter",
    "euro_millions": "engine.adapters.eu.euro_millions.EuroMillionsAdapter",
}

_MESSAGE_ID_LIMIT = 15


class UnknownGameError(LookupError):
    """Raised when a game id is not in the registry or has no data.

    `game_id` holds the id as the caller gave it. `available` holds the ids of
    every game that has data.
    """

    def __init__(self, game_id: str, available: list[str]) -> None:
        self.game_id = game_id
        self.available = list(available)
        shown = ", ".join(self.available[:_MESSAGE_ID_LIMIT])
        more = len(self.available) - _MESSAGE_ID_LIMIT
        suffix = f" (+{more} more)" if more > 0 else ""
        super().__init__(f"Unknown or unavailable game: {game_id}. Available: {shown}{suffix}")


def get_game_adapter(game_id: Any) -> Any:
    """Return the adapter for a game id or alias.

    Raise `UnknownGameError` when the game is not in the registry or has no data.
    """
    game_id = str(game_id)

    game = registry.get_game(game_id)
    if not game or not game.data_available:
        available = [g.id for g in registry.list_games(only_available=True)]
        raise UnknownGameError(game_id, available)

    # Resolve adapter class path if explicit adapter specified
    if game.adapter:
        path = ADAPTER_MAP.get(game.adapter, game.adapter)
        if path and "." in path:
            module_path, class_name = path.rsplit(".", 1)
            module = importlib.import_module(module_path)
            cls = getattr(module, class_name)
            return cls()

    # Fallback to generic adapter using registry rules and draw_file/storage
    from engine.adapters import GenericLotteryAdapter

    return GenericLotteryAdapter(game)
