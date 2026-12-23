"""Caixa dispatcher: failed dezena click must skip the ticket; dispatch must disarm the alarm."""
import signal
from unittest.mock import MagicMock

import pytest

from engine.modules.dispatch import caixa as cd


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
    from engine.modules.dispatch import DispatchRequest

    monkeypatch.setattr(cd, "main", lambda argv=None: None)
    signal.alarm(1800)
    try:
        d.dispatch(DispatchRequest(dry_run=True))
        assert signal.alarm(0) == 0  # already cancelled
    finally:
        signal.alarm(0)


def test_registry_resolves_games_and_jurisdiction():
    from engine.modules.dispatch import get_dispatcher

    assert get_dispatcher("br/lotofacil").jurisdiction == "br"
    assert get_dispatcher("br").operator.startswith("Caixa")
    assert get_dispatcher(None).jurisdiction == "br"  # default


def test_registry_rejects_unknown_game():
    from engine.modules.dispatch import get_dispatcher

    with pytest.raises(LookupError, match="us/powerball"):
        get_dispatcher("us/powerball")


def test_custo_jogo_multiple_bets_combinatorial_pricing():
    assert cd.custo_jogo("mega-da-virada", [34, 37, 39, 41, 43, 46]) == 6.0
    assert cd.custo_jogo("mega-da-virada", [34, 37, 39, 41, 43, 46, 47]) == 42.0
    assert cd.custo_jogo("mega-da-virada", [34, 37, 39, 41, 43, 46, 47, 48]) == 168.0
    assert cd.custo_jogo("mega-da-virada", [34, 37, 39, 41, 43, 46, 47, 48, 49]) == 504.0
    assert cd.custo_jogo("lotofacil", list(range(1, 17))) == 56.0
    assert cd.custo_jogo("quina", [10, 20, 30, 40, 50, 60]) == 18.0
    # Budget cap respects combinatorial multiple cost (drops 9-num R$ 504 bet under R$ 200 cap)
    pacote = [{"modalidade": "mega-da-virada", "especial": True, "jogos": [
        [34, 37, 39, 41, 43, 46, 47, 48],       # R$ 168
        [34, 37, 39, 41, 43, 46, 47, 48, 49],   # R$ 504 -> exceeds R$ 200
    ]}]
    capped = cd.aplicar_teto_orcamento(pacote, max_budget=200.0)
    assert len(capped) == 1
    assert len(capped[0]["jogos"]) == 1


@pytest.mark.parametrize(
    "modalidade,jogo,expected_url",
    [
        ("lotofacil", list(range(1, 16)), "https://www.loteriasonline.caixa.gov.br/silce-web/#/lotofacil/especial"),
        ("quina", [1, 2, 3, 4, 5], "https://www.loteriasonline.caixa.gov.br/silce-web/#/quina/especial"),
        ("dupla-sena", [1, 2, 3, 4, 5, 6], "https://www.loteriasonline.caixa.gov.br/silce-web/#/dupla-sena/especial"),
        ("lotofacil-da-independencia", list(range(1, 16)), "https://www.loteriasonline.caixa.gov.br/silce-web/#/lotofacil/especial"),
        ("quina-de-sao-joao", [1, 2, 3, 4, 5], "https://www.loteriasonline.caixa.gov.br/silce-web/#/quina/especial"),
        ("dupla-de-pascoa", [1, 2, 3, 4, 5, 6], "https://www.loteriasonline.caixa.gov.br/silce-web/#/dupla-sena/especial"),
    ],
)
def test_especial_modalidades_route_to_especial_urls(monkeypatch, modalidade, jogo, expected_url):
    monkeypatch.setattr(cd.time, "sleep", lambda *_: None)
    page, cart = _page()
    pulados = cd.preencher_modalidade(page, modalidade, [jogo], especial=True)
    assert pulados == []
    assert len(cart) == 1
    page.goto.assert_called_once_with(expected_url)


def test_regular_mega_sena_falls_back_to_virada_when_grid_missing(monkeypatch):
    monkeypatch.setattr(cd.time, "sleep", lambda *_: None)
    page, cart = _page()
    visits = []

    def goto(url):
        visits.append(url)

    page.goto.side_effect = goto
    orig_locator = page.locator.side_effect

    def locator(sel):
        loc = orig_locator(sel)
        if "#n60" in sel:
            # First visit (#/mega-sena) lacks #n60 (stale Lotofacil grid); fallback (#/mega-sena/especial) has it
            loc.count.return_value = 0 if len(visits) == 1 else 1
        return loc

    page.locator.side_effect = locator
    pulados = cd.preencher_modalidade(page, "mega-sena", [[4, 14, 23, 40, 43, 44]])
    assert pulados == []
    assert len(cart) == 1
    assert visits == [
        cd.URL_MODALIDADES["mega-sena"],
        cd.URL_MODALIDADES["mega-da-virada"],
    ]
