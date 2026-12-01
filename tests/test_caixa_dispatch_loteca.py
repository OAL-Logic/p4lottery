"""Caixa dispatcher: Loteca (14 matches, 1/X/2 per match) support.

Loteca is a categorical game, not a number draw. A ticket is a list of 14 marks.
Each mark is one column ("1", "X", "2"), a double ("1X", "12", "X2") or a triple ("1X2").
The minimum bet is 13 simple marks and 1 double (2 combinations).
"""
from __future__ import annotations

import re

import pytest

from engine.modules.dispatch import caixa as cd

TEAMS = [
    ("BARCELONA", "ATLETICO MADRID"), ("REAL SOCIEDAD", "REAL MADRID"), ("BRENTFORD", "ARSENAL"),
    ("NEW CASTLE", "MANCHESTER UNITED"), ("CHELSEA", "CRYSTAL PALACE"), ("LIVERPOOL", "SUNDERLAND"),
    ("MANCHESTER CITY", "LEEDS UNITED"), ("ATHLETICO", "SAO PAULO"), ("CRUZEIRO", "INTERNACIONAL"),
    ("GREMIO", "MIRASSOL"), ("BRAGANTINO", "FLUMINENSE"), ("REMO", "CORINTHIANS"),
    ("SANTOS", "BOTAFOGO"), ("VASCO DA GAMA", "VITORIA"),
]
TICKET = ["X", "2", "2", "1", "2", "12", "1", "2", "2", "1", "2", "2", "1", "2"]


# ── Pure validation ──────────────────────────────────────────────────────────

def test_normalize_marks_to_column_indexes():
    marks = cd.normalizar_palpites_loteca(TICKET)
    assert len(marks) == 14
    assert marks[0] == (1,)          # X  -> middle column
    assert marks[1] == (2,)          # 2  -> coluna 2
    assert marks[3] == (0,)          # 1  -> coluna 1
    assert marks[5] == (0, 2)        # double 1 + 2


def test_normalize_accepts_lists_and_lowercase():
    t = list(TICKET)
    t[5] = ["2", "1"]
    t[0] = "x"
    marks = cd.normalizar_palpites_loteca(t)
    assert marks[5] == (0, 2) and marks[0] == (1,)


@pytest.mark.parametrize("bad", [
    TICKET[:13],                       # 13 matches
    TICKET[:13] + ["3"],               # invalid column
    TICKET[:13] + ["11"],              # repeated column
    TICKET[:13] + [""],                # empty mark
])
def test_normalize_rejects_invalid_tickets(bad):
    with pytest.raises(ValueError):
        cd.normalizar_palpites_loteca(bad)


def test_price_minimum_bet_is_one_double():
    assert cd.custo_loteca(cd.normalizar_palpites_loteca(TICKET)) == pytest.approx(4.00)


def test_price_scales_with_combinations():
    two_doubles = list(TICKET); two_doubles[0] = "1X"
    one_triple = ["1"] * 13 + ["1X2"]
    assert cd.custo_loteca(cd.normalizar_palpites_loteca(two_doubles)) == pytest.approx(8.00)
    assert cd.custo_loteca(cd.normalizar_palpites_loteca(one_triple)) == pytest.approx(6.00)


def test_price_rejects_all_simple_ticket():
    with pytest.raises(ValueError, match="duplo"):
        cd.custo_loteca(cd.normalizar_palpites_loteca(["1"] * 14))


# ── Budget and summary (the number-game path must keep working) ─────────────

def _pacote():
    return [
        {"modalidade": "mega-sena", "jogos": [[1, 2, 3, 4, 5, 6]]},
        {"modalidade": "lotofacil", "jogos": [list(range(1, 16))]},
        {"modalidade": "dia-de-sorte", "jogos": [[1, 2, 3, 4, 5, 6, 7]], "mes_de_sorte": [6]},
        {"modalidade": "loteca", "concurso": 1286, "partidas": [list(t) for t in TEAMS], "jogos": [TICKET]},
    ]


def test_budget_counts_loteca_price():
    kept = cd.aplicar_teto_orcamento(_pacote(), 6.00 + 3.50 + 2.50 + 4.00)
    assert [i["modalidade"] for i in kept] == ["mega-sena", "lotofacil", "dia-de-sorte", "loteca"]
    dropped = cd.aplicar_teto_orcamento(_pacote(), 6.00 + 3.50 + 2.50 + 3.99)
    assert [i["modalidade"] for i in dropped] == ["mega-sena", "lotofacil", "dia-de-sorte"]


def test_summary_prints_loteca_marks(capsys):
    cd.exibir_resumo_pacote(_pacote(), max_budget=16.0)
    out = capsys.readouterr().out
    assert "LOTECA" in out
    assert "X 2 2 1 2 12 1 2 2 1 2 2 1 2" in out
    assert "R$ 16.00 / R$ 16.00" in out


# ── Browser filling with a fake Loteca page ──────────────────────────────────

class _El:
    def __init__(self, page, kind, row=None, col=None):
        self.page, self.kind, self.row, self.col = page, kind, row, col

    # locator API subset used by the dispatcher
    @property
    def first(self):
        return self

    def count(self):
        if self.kind == "rows":
            return len(self.page.rows)
        if self.kind == "anchors":
            return 3
        return 1

    def nth(self, i):
        if self.kind == "rows":
            return _El(self.page, "row", row=i)
        if self.kind == "anchors":
            return _El(self.page, "anchor", row=self.row, col=i)
        raise AssertionError(self.kind)

    def locator(self, sel):
        assert self.kind == "row" and "loteca_palpite" in sel
        return _El(self.page, "anchors", row=self.row)

    def inner_text(self, **_):
        p = self.page
        if self.kind == "row":
            a, b = p.rows[self.row]
            return f"{self.row + 1:02d}\n| {a}/XX\n{b}/YY |"
        if self.kind == "body":
            return f"Loteca\nConcurso nº {p.concurso}\nEncerramento das Apostas"
        n_simple = sum(1 for s in p.selected if len(s) == 1)
        n_double = sum(1 for s in p.selected if len(s) == 2)
        n_triple = sum(1 for s in p.selected if len(s) == 3)
        if self.kind == "simples":
            return f"Simples: {n_simple}"
        if self.kind == "duplos":
            return f"Duplos: {n_double}" + (" de 1" if not (n_double or n_triple) else "")
        if self.kind == "triplos":
            return f"Triplos: {n_triple}"
        if self.kind == "valor":
            return p.valor_override or "R$ {:.2f}".format(p.price()).replace(".", ",")
        raise AssertionError(self.kind)

    def get_attribute(self, name, **_):
        assert self.kind == "anchor" and name == "class"
        on = self.col in self.page.selected[self.row]
        return "loteca_palpite loteca_palpite_selecionado" if on else "loteca_palpite"

    def click(self, **_):
        p = self.page
        if self.kind == "anchor":
            if (self.row, self.col) in p.fail_clicks:
                raise RuntimeError("click failed")
            if (self.row, self.col) not in p.dead_clicks:
                p.selected[self.row] ^= {self.col}
        elif self.kind == "limpar":
            p.selected = [set() for _ in p.rows]
        elif self.kind == "carrinho":
            p.cart.append([tuple(sorted(s)) for s in p.selected])
        else:
            raise AssertionError(self.kind)


class FakeLotecaPage:
    def __init__(self, rows=TEAMS, concurso=1286):
        self.rows = list(rows)
        self.concurso = concurso
        self.selected = [set() for _ in self.rows]
        self.cart: list = []
        self.fail_clicks: set = set()
        self.dead_clicks: set = set()
        self.valor_override = None
        self.urls: list = []

    def price(self):
        combos = 1
        for s in self.selected:
            combos *= max(1, len(s))
        return 2.0 * combos

    def goto(self, url, **_):
        self.urls.append(url)

    def wait_for_load_state(self, *_, **__):
        pass

    def locator(self, sel):
        table = [
            (r"ng-repeat", "rows"), (r"data-simples-loteca", "simples"), (r"data-duplos-loteca", "duplos"),
            (r"data-triplos-loteca", "triplos"), (r"valoraposta", "valor"), (r"limparvolante", "limpar"),
            (r"colocarnocarrinho", "carrinho"), (r"^body$", "body"),
        ]
        for pat, kind in table:
            if re.search(pat, sel):
                return _El(self, kind)
        raise AssertionError(f"unexpected selector {sel}")


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    monkeypatch.setattr(cd.time, "sleep", lambda *_: None)


def _fill(page, jogos=(TICKET,), partidas=TEAMS, concurso=1286):
    return cd.preencher_loteca(page, [list(j) for j in jogos], partidas=[list(t) for t in partidas], concurso=concurso)


def test_fills_ticket_and_adds_to_cart():
    page = FakeLotecaPage()
    assert _fill(page) == []
    assert page.urls == [cd.URL_MODALIDADES["loteca"]]
    assert page.cart == [list(cd.normalizar_palpites_loteca(TICKET))]


def test_skips_when_concurso_differs():
    page = FakeLotecaPage(concurso=1287)
    pulados = _fill(page)
    assert page.cart == []
    assert pulados and "concurso" in str(pulados[0][2]).lower()


def test_skips_when_team_grid_differs():
    rows = list(TEAMS)
    rows[7] = ("FLAMENGO", "SAO PAULO")
    page = FakeLotecaPage(rows=rows)
    pulados = _fill(page)
    assert page.cart == []
    assert pulados and "08" in str(pulados[0][2])


def test_skips_ticket_when_a_click_fails():
    page = FakeLotecaPage()
    page.fail_clicks = {(5, 2)}
    pulados = _fill(page)
    assert page.cart == []
    assert pulados == [("loteca", 1, pulados[0][2])]


def test_skips_ticket_when_mark_does_not_register():
    page = FakeLotecaPage()
    page.dead_clicks = {(0, 1)}
    pulados = _fill(page)
    assert page.cart == []
    assert len(pulados) == 1


def test_skips_ticket_when_displayed_price_differs():
    page = FakeLotecaPage()
    page.valor_override = "R$ 8,00"
    pulados = _fill(page)
    assert page.cart == []
    assert "R$" in str(pulados[0][2])


def test_invalid_ticket_never_touches_page():
    page = FakeLotecaPage()
    pulados = _fill(page, jogos=(["1"] * 14,))
    assert page.cart == [] and page.urls == []
    assert len(pulados) == 1


def test_item_router_sends_loteca_to_loteca_filler(monkeypatch):
    calls = []
    monkeypatch.setattr(cd, "preencher_loteca", lambda page, jogos, **k: calls.append(("loteca", k)) or [])
    monkeypatch.setattr(cd, "preencher_modalidade", lambda page, mod, jogos, **k: calls.append((mod, k)) or [])
    for item in _pacote():
        cd.preencher_item(object(), item)
    assert [c[0] for c in calls] == ["mega-sena", "lotofacil", "dia-de-sorte", "loteca"]
    assert calls[-1][1]["concurso"] == 1286 and len(calls[-1][1]["partidas"]) == 14


def test_registry_lists_loteca():
    from engine.modules.dispatch import get_dispatcher

    assert get_dispatcher("br/loteca").jurisdiction == "br"
