"""Caixa dispatcher: +Milionária (6 of 1-50 + 2 trevos of 1-6) and Super Sete (7 columns, digit 0-9 each).

Super Sete grid on the Caixa page: cell id n{digit * 7 + column}, column 1-7, digit 0-9 (row-major).
"""
from __future__ import annotations

import re

import pytest

from engine.modules.dispatch import caixa as cd

MM_TICKET = [10, 12, 15, 33, 38, 42]
SS_TICKET = [6, 7, 4, 9, 1, 2, 3]


class _El:
    def __init__(self, page, kind, key=None):
        self.page, self.kind, self.key = page, kind, key

    @property
    def first(self):
        return self

    def count(self):
        return 1

    def is_visible(self, **_):
        assert self.kind == "modal"
        return self.page.tutorial

    def click(self, **_):
        p = self.page
        if self.kind == "pular":
            p.tutorial = False
            return
        if p.tutorial:
            raise RuntimeError("abreTutorial subtree intercepts pointer events")
        if self.kind == "cell":
            if self.key in p.fail_cells:
                raise RuntimeError("click failed")
            if self.key not in p.dead_cells:
                p.selected ^= {self.key}
        elif self.kind == "trevo":
            if self.key not in p.dead_trevos:
                p.trevos ^= {self.key}
        elif self.kind == "limpar":
            p.selected, p.trevos = set(), set()
        elif self.kind == "carrinho":
            p.cart.append((sorted(p.selected), sorted(p.trevos)))

    def get_attribute(self, name, **_):
        assert name == "class"
        on = self.key in (self.page.selected if self.kind == "cell" else self.page.trevos)
        return "selected" if on else ""

    def inner_text(self, **_):
        p = self.page
        if self.kind == "cell":
            return p.cell_text(self.key)
        if self.kind == "valor":
            return p.valor
        if self.kind == "body":
            return f"Concurso nº {p.concurso}\nEncerramento das Apostas"
        raise AssertionError(self.kind)


class FakePage:
    def __init__(self, game, concurso=929, valor="R$ 3,00"):
        self.game, self.concurso, self.valor = game, concurso, valor
        self.selected: set = set()
        self.trevos: set = set()
        self.cart: list = []
        self.urls: list = []
        self.fail_cells: set = set()
        self.dead_cells: set = set()
        self.dead_trevos: set = set()
        self.wrong_text: dict = {}
        self.tutorial = False

    def cell_text(self, n):
        if n in self.wrong_text:
            return self.wrong_text[n]
        return str((n - 1) // 7) if self.game == "super-sete" else f"{n:02d}"

    def goto(self, url, **_):
        self.urls.append(url)

    def wait_for_load_state(self, *_, **__):
        pass

    def locator(self, sel):
        if "btnPularApresentacao" in sel:
            return _El(self, "pular")
        if sel == "#abreTutorial":
            return _El(self, "modal")
        if m := re.match(r"#trevo(\d)$", sel):
            return _El(self, "trevo", int(m.group(1)))
        if m := re.match(r"#n0?(\d+)", sel):
            return _El(self, "cell", int(m.group(1)))
        for pat, kind in (("colocarnocarrinho", "carrinho"), ("limparvolante", "limpar"),
                          ("valoraposta", "valor"), ("^body$", "body")):
            if re.search(pat, sel):
                return _El(self, kind)
        raise AssertionError(f"unexpected selector {sel}")


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    monkeypatch.setattr(cd.time, "sleep", lambda *_: None)


# ── +Milionária ──────────────────────────────────────────────────────────────

def test_milionaria_marks_numbers_and_trevos():
    page = FakePage("mais-milionaria", valor="R$ 6,00")
    assert cd.preencher_modalidade(page, "mais-milionaria", [MM_TICKET], trevos=[3, 6]) == []
    assert page.urls == [cd.URL_MODALIDADES["mais-milionaria"]]
    assert page.cart == [(MM_TICKET, [3, 6])]


@pytest.mark.parametrize("trevos", [None, [3], [3, 3], [0, 6], [3, 7], [1, 2, 3]])
def test_milionaria_invalid_trevos_skip_ticket(trevos):
    page = FakePage("mais-milionaria", valor="R$ 6,00")
    pulados = cd.preencher_modalidade(page, "mais-milionaria", [MM_TICKET], trevos=trevos)
    assert page.cart == []
    assert pulados and "trevo" in str(pulados[0][2]).lower()


def test_milionaria_trevo_not_registered_skips_ticket():
    page = FakePage("mais-milionaria", valor="R$ 6,00")
    page.dead_trevos = {6}
    pulados = cd.preencher_modalidade(page, "mais-milionaria", [MM_TICKET], trevos=[3, 6])
    assert page.cart == [] and len(pulados) == 1


# ── Super Sete ───────────────────────────────────────────────────────────────

def test_super_sete_normalize():
    assert cd.normalizar_super_sete(SS_TICKET) == tuple(SS_TICKET)
    assert cd.normalizar_super_sete(["0", "9", 5, 5, 5, 5, 5]) == (0, 9, 5, 5, 5, 5, 5)


@pytest.mark.parametrize("bad", [SS_TICKET[:6], SS_TICKET + [1], [10, 0, 0, 0, 0, 0, 0], [-1, 0, 0, 0, 0, 0, 0], ["a"] * 7])
def test_super_sete_rejects_invalid(bad):
    with pytest.raises(ValueError):
        cd.normalizar_super_sete(bad)


def test_super_sete_cell_ids_follow_row_major_grid():
    assert cd.celula_super_sete(column=1, digit=0) == 1
    assert cd.celula_super_sete(column=7, digit=0) == 7
    assert cd.celula_super_sete(column=1, digit=1) == 8
    assert cd.celula_super_sete(column=7, digit=9) == 70


def test_super_sete_fills_columns_and_adds_to_cart():
    page = FakePage("super-sete")
    assert cd.preencher_super_sete(page, [SS_TICKET], concurso=929) == []
    expected = sorted(cd.celula_super_sete(c, d) for c, d in enumerate(SS_TICKET, start=1))
    assert page.urls == [cd.URL_MODALIDADES["super-sete"]]
    assert page.cart == [(expected, [])]


def test_super_sete_skips_on_other_concurso():
    page = FakePage("super-sete", concurso=930)
    pulados = cd.preencher_super_sete(page, [SS_TICKET], concurso=929)
    assert page.cart == [] and "concurso" in str(pulados[0][2]).lower()


def test_super_sete_skips_when_cell_shows_other_digit():
    page = FakePage("super-sete")
    page.wrong_text = {cd.celula_super_sete(3, 4): "5"}
    pulados = cd.preencher_super_sete(page, [SS_TICKET], concurso=929)
    assert page.cart == [] and len(pulados) == 1


def test_super_sete_skips_when_mark_not_registered():
    page = FakePage("super-sete")
    page.dead_cells = {cd.celula_super_sete(1, 6)}
    assert len(cd.preencher_super_sete(page, [SS_TICKET], concurso=929)) == 1
    assert page.cart == []


def test_super_sete_skips_when_price_differs():
    page = FakePage("super-sete", valor="R$ 6,00")
    pulados = cd.preencher_super_sete(page, [SS_TICKET], concurso=929)
    assert page.cart == [] and "R$" in str(pulados[0][2])


def test_invalid_super_sete_never_touches_page():
    page = FakePage("super-sete")
    assert len(cd.preencher_super_sete(page, [[1, 2, 3]], concurso=929)) == 1
    assert page.urls == []


# ── Shared: router, price, summary, registry ─────────────────────────────────

def test_router_price_summary_registry(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(cd, "preencher_super_sete", lambda page, jogos, **k: calls.append(("super-sete", k)) or [])
    monkeypatch.setattr(cd, "preencher_modalidade", lambda page, mod, jogos, **k: calls.append((mod, k)) or [])
    pacote = [
        {"modalidade": "mais-milionaria", "jogos": [MM_TICKET], "trevos": [3, 6]},
        {"modalidade": "super-sete", "concurso": 929, "jogos": [SS_TICKET]},
    ]
    for item in pacote:
        cd.preencher_item(object(), item)
    assert calls[0] == ("mais-milionaria", calls[0][1]) and calls[0][1]["trevos"] == [3, 6]
    assert calls[1] == ("super-sete", {"concurso": 929})

    assert cd.custo_jogo("mais-milionaria", MM_TICKET) == pytest.approx(6.00)
    assert cd.custo_jogo("super-sete", SS_TICKET) == pytest.approx(3.00)

    cd.exibir_resumo_pacote(pacote, max_budget=9.0)
    out = capsys.readouterr().out
    assert "Trevos: 3, 6" in out
    assert "Colunas 1-7: 6 7 4 9 1 2 3" in out
    assert "R$ 9.00 / R$ 9.00" in out

    from engine.modules.dispatch import get_dispatcher
    assert get_dispatcher("br/mais-milionaria").jurisdiction == "br"
    assert get_dispatcher("br/super-sete").jurisdiction == "br"


def test_tutorial_modal_is_skipped_before_marking():
    page = FakePage("mais-milionaria", valor="R$ 6,00")
    page.tutorial = True
    assert cd.preencher_modalidade(page, "mais-milionaria", [MM_TICKET], trevos=[3, 6]) == []
    assert page.cart == [(MM_TICKET, [3, 6])]


def test_tutorial_modal_is_skipped_on_super_sete():
    page = FakePage("super-sete")
    page.tutorial = True
    assert cd.preencher_super_sete(page, [SS_TICKET], concurso=929) == []
    assert len(page.cart) == 1
