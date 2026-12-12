"""Caixa dispatcher: Timemania support (10 numbers of 1-80 + mandatory Time do Coração)."""
from __future__ import annotations

import pytest

from engine.modules.dispatch import caixa as cd

CLUBS = ["SANTOS/SP", "SAO BERNARDO/SP", "SAO JOSE/RS", "SAO PAULO/SP", "SPORT/PE", "VASCO DA GAMA/RJ"]
TICKET = [1, 6, 9, 15, 19, 37, 49, 60, 64, 78]


class _Loc:
    def __init__(self, page, kind, idx=None):
        self.page, self.kind, self.idx = page, kind, idx

    @property
    def first(self):
        return self

    def visible_clubs(self):
        f = self.page.filtro.upper()
        return [c for c in self.page.clubs if f in c.upper()]

    def count(self):
        return len(self.visible_clubs()) if self.kind == "items" else 1

    def nth(self, i):
        assert self.kind == "items"
        return _Loc(self.page, "item", idx=i)

    def locator(self, sel):
        assert self.kind == "item"
        return _Loc(self.page, "img" if "img" in sel else "name", idx=self.idx)

    def _club(self):
        return self.visible_clubs()[self.idx]

    def inner_text(self, **_):
        assert self.kind == "name"
        return self._club()

    def get_attribute(self, name, **_):
        assert self.kind == "img" and name == "class"
        return "data-selecionar-time-do-coracao" + (" active" if self.page.team == self._club() else "")

    def fill(self, text, **_):
        assert self.kind == "busca"
        self.page.filtro = text

    def click(self, **_):
        p = self.page
        if self.kind == "img":
            if p.outside_viewport:
                raise RuntimeError("element is outside of the viewport")
            if not p.dead_team_click:
                p.team = self._club()
        elif self.kind == "number":
            p.numbers.append(self.idx)
        elif self.kind == "carrinho":
            p.cart.append((sorted(p.numbers), p.team))
        elif self.kind == "limpar":
            p.numbers, p.team = [], None

    def evaluate(self, _script, **_):
        p = self.page
        if self.kind == "img" and not p.dead_team_click:
            p.team = self._club()


class FakeTimemaniaPage:
    def __init__(self):
        self.clubs = list(CLUBS)
        self.filtro = ""
        self.team = None
        self.numbers: list = []
        self.cart: list = []
        self.urls: list = []
        self.dead_team_click = False
        self.outside_viewport = False

    def goto(self, url, **_):
        self.urls.append(url)

    def wait_for_load_state(self, *_, **__):
        pass

    def locator(self, sel):
        if sel == cd.SEL_TIME_BUSCA:
            return _Loc(self, "busca")
        if sel == cd.SEL_TIME_ITENS:
            return _Loc(self, "items")
        if "colocarnocarrinho" in sel:
            return _Loc(self, "carrinho")
        if "limparvolante" in sel:
            return _Loc(self, "limpar")
        if sel.startswith("#n"):
            return _Loc(self, "number", idx=int(sel[2:4]))
        raise AssertionError(f"unexpected selector {sel}")


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    monkeypatch.setattr(cd.time, "sleep", lambda *_: None)


def test_selects_team_and_adds_ticket():
    page = FakeTimemaniaPage()
    assert cd.preencher_modalidade(page, "timemania", [TICKET], time_do_coracao="SAO PAULO/SP") == []
    assert page.urls == [cd.URL_MODALIDADES["timemania"]]
    assert page.cart == [(TICKET, "SAO PAULO/SP")]


def test_team_match_ignores_accents_and_case():
    page = FakeTimemaniaPage()
    assert cd.preencher_modalidade(page, "timemania", [TICKET], time_do_coracao="São Paulo/SP") == []
    assert page.cart == [(TICKET, "SAO PAULO/SP")]


def test_missing_team_skips_ticket():
    page = FakeTimemaniaPage()
    pulados = cd.preencher_modalidade(page, "timemania", [TICKET])
    assert page.cart == []
    assert pulados and "time do cora" in str(pulados[0][2]).lower()


def test_unknown_team_skips_ticket():
    page = FakeTimemaniaPage()
    pulados = cd.preencher_modalidade(page, "timemania", [TICKET], time_do_coracao="XYZ/ZZ")
    assert page.cart == []
    assert len(pulados) == 1


def test_team_click_not_registered_skips_ticket():
    page = FakeTimemaniaPage()
    page.dead_team_click = True
    pulados = cd.preencher_modalidade(page, "timemania", [TICKET], time_do_coracao="SAO PAULO/SP")
    assert page.cart == []
    assert len(pulados) == 1


def test_team_click_outside_viewport_uses_js_fallback():
    page = FakeTimemaniaPage()
    page.outside_viewport = True
    assert cd.preencher_modalidade(page, "timemania", [TICKET], time_do_coracao="VASCO DA GAMA/RJ") == []
    assert page.cart == [(TICKET, "VASCO DA GAMA/RJ")]


def test_price_and_router():
    assert cd.custo_jogo("timemania", TICKET) == pytest.approx(3.50)
    calls = []
    orig = cd.preencher_modalidade
    try:
        cd.preencher_modalidade = lambda page, mod, jogos, **k: calls.append(k) or []
        cd.preencher_item(object(), {"modalidade": "timemania", "jogos": [TICKET], "time_do_coracao": "SAO PAULO/SP"})
    finally:
        cd.preencher_modalidade = orig
    assert calls[0]["time_do_coracao"] == "SAO PAULO/SP"


def test_registry_lists_timemania():
    from engine.modules.dispatch import get_dispatcher

    assert get_dispatcher("br/timemania").jurisdiction == "br"


def test_summary_shows_team(capsys):
    cd.exibir_resumo_pacote([{"modalidade": "timemania", "jogos": [TICKET], "time_do_coracao": "SAO PAULO/SP"}], max_budget=3.5)
    out = capsys.readouterr().out
    assert "Time do Coração: SAO PAULO/SP" in out
    assert "R$ 3.50 / R$ 3.50" in out
