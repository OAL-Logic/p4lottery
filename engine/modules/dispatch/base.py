"""
Browser dispatcher contract
===========================
Every dispatcher is ASSISTED, never autonomous:

- It opens a visible browser with a persistent profile.
- The user logs in, solves any CAPTCHA, and pays. The dispatcher never does.
- It only fills in numbers. A ticket it cannot fill completely is skipped and
  reported at the end. It is never added incomplete.

Game- and jurisdiction-specific behavior (URLs, selectors, prices, extra
options) lives in each dispatcher, never in shared code.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class DispatchRequest:
    """Game-agnostic request built by the `p4lottery dispatch` command."""

    game: Optional[str] = None
    file: Optional[str] = None
    preset: str = "variacoes"
    budget: float = 80.0
    target_date: str = "2026-10-29"
    target_time: str = "20:00"
    dry_run: bool = False
    materialize: bool = False
    dump_json: Optional[str] = None
    profile_dir: str = ".scratch/browser_session"
    locale: Optional[str] = None


class Dispatcher(ABC):
    """Contract for one jurisdiction's browser dispatcher."""

    #: Jurisdiction code, e.g. "br". Matches engine/adapters/<code>/.
    jurisdiction: str
    #: Registry game ids this dispatcher serves, e.g. ("br/mega-sena",).
    game_ids: tuple[str, ...]
    #: Human-readable operator name.
    operator: str
    #: Game-specific options the bets file accepts: name -> help text.
    supported_options: dict[str, str] = {}

    @abstractmethod
    def run(self, request: DispatchRequest) -> int:
        """Run the assisted dispatch. Return a process exit code."""
