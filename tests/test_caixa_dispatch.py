"""Caixa dispatcher: failed dezena click must skip the ticket; dispatch must disarm the alarm."""
import signal
from unittest.mock import MagicMock

import pytest

from engine.modules import caixa_dispatch as cd


def _page(fail_numbers=()):
    page = MagicMock()
    carrinho_clicks = []

    def locator(sel):
        loc = MagicMock()
        first = MagicMock()
        if "colocarnocarrinho" in sel:
            first.click.side_effect = lambda **k: carrinho_clicks.append(1)
        elif sel.startswith("#n"):
            bad = any(f"#n{n:02d}," in sel for n in fail_numbers)
            if bad:
                first.click.side_effect = RuntimeError("not found")
        loc.first = first
        return loc

    page.locator.side_effect = locator
    return page, carrinho_clicks


def test_failed_click_skips_ticket(monkeypatch):
    monkeypatch.setattr(cd.time, "sleep", lambda *_: None)
    page, cart = _page(fail_numbers=[5])
    pulados = cd.preencher_modalidade(page, "mega-sena", [[1, 2, 3, 4, 5, 6], [7, 8, 9, 10, 11, 12]])
    assert len(cart) == 1  # only the complete ticket reached the cart
    assert pulados == [("mega-sena", 1, [5])]


def test_all_clicks_ok_adds_all(monkeypatch):
    monkeypatch.setattr(cd.time, "sleep", lambda *_: None)
    page, cart = _page()
    assert cd.preencher_modalidade(page, "mega-sena", [[1, 2, 3, 4, 5, 6]]) == []
    assert len(cart) == 1


@pytest.mark.skipif(not hasattr(signal, "SIGALRM"), reason="POSIX only")
def test_dispatch_disarms_alarm(monkeypatch):
    from engine.cli.commands import dispatch as d

    monkeypatch.setattr(cd, "main", lambda: None)
    signal.alarm(1800)
    try:
        d.dispatch(None, "variacoes", 80.0, "2026-10-29", "20:00", True, False, None, ".scratch/x", None)
        assert signal.alarm(0) == 0  # already cancelled
    finally:
        signal.alarm(0)
