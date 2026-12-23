#!/usr/bin/env python3
"""
🚀 Playwright Caixa Universal — Automação Completa de Apostas Loterias Caixa
===========================================================================
Suporta as modalidades da Caixa (Mega-Sena, Lotofácil, Quina, Dupla Sena, +Milionária, Super Sete, Loteca, Timemania, etc.).

Principais recursos:
1. Sessão Persistente: Lembra o login Gov.br/Caixa (não precisa digitar senha toda vez).
2. Multi-Jogo e Multi-Modalidade: Preenche múltiplos jogos de diferentes loterias no mesmo carrinho.
3. Anti-Bot / Ritmo Humano: Cliques com delay natural e verificação de seleção no DOM.
4. Exportação & Auditoria: Salva comprovantes (screenshots) dos jogos inseridos no carrinho.
5. Integração com p4lottery: Pode ler listas de jogos via JSON, CLI ou matrizes Python.

Uso:
    ./p4lottery dispatch --file apostas.json
    python3 -m engine.modules.dispatch.caixa --file apostas.json
"""

import sys
import os
import re
import json
import math
import time
import argparse
import unicodedata
from pathlib import Path
from typing import List, Dict, Any, Optional, Sequence, Tuple

from engine.modules.dispatch.base import DispatchRequest, Dispatcher

URL_MODALIDADES = {
    "mega-sena": "https://www.loteriasonline.caixa.gov.br/silce-web/#/mega-sena",
    "mega-da-virada": "https://www.loteriasonline.caixa.gov.br/silce-web/#/mega-sena/especial",
    "mega-sena-especial": "https://www.loteriasonline.caixa.gov.br/silce-web/#/mega-sena/especial",
    "lotofacil": "https://www.loteriasonline.caixa.gov.br/silce-web/#/lotofacil",
    "lotofacil-da-independencia": "https://www.loteriasonline.caixa.gov.br/silce-web/#/lotofacil/especial",
    "lotofacil-especial": "https://www.loteriasonline.caixa.gov.br/silce-web/#/lotofacil/especial",
    "quina": "https://www.loteriasonline.caixa.gov.br/silce-web/#/quina",
    "quina-de-sao-joao": "https://www.loteriasonline.caixa.gov.br/silce-web/#/quina/especial",
    "quina-especial": "https://www.loteriasonline.caixa.gov.br/silce-web/#/quina/especial",
    "dupla-sena": "https://www.loteriasonline.caixa.gov.br/silce-web/#/dupla-sena",
    "dupla-de-pascoa": "https://www.loteriasonline.caixa.gov.br/silce-web/#/dupla-sena/especial",
    "dupla-sena-especial": "https://www.loteriasonline.caixa.gov.br/silce-web/#/dupla-sena/especial",
    "dia-de-sorte": "https://www.loteriasonline.caixa.gov.br/silce-web/#/dia-de-sorte",
    "lotomania": "https://www.loteriasonline.caixa.gov.br/silce-web/#/lotomania",
    "loteca": "https://www.loteriasonline.caixa.gov.br/silce-web/#/loteca",
    "timemania": "https://www.loteriasonline.caixa.gov.br/silce-web/#/timemania",
    "mais-milionaria": "https://www.loteriasonline.caixa.gov.br/silce-web/#/mais-milionaria",
    "super-sete": "https://www.loteriasonline.caixa.gov.br/silce-web/#/super-sete",
}

# Maior dezena esperada no volante SPA para detectar concurso especial/redirecionamento.
MAX_DEZENA_VOLANTE: Dict[str, int] = {
    "mega-sena": 60,
    "mega-da-virada": 60,
    "mega-sena-especial": 60,
    "lotofacil": 25,
    "lotofacil-da-independencia": 25,
    "lotofacil-especial": 25,
    "quina": 80,
    "quina-de-sao-joao": 80,
    "quina-especial": 80,
    "dupla-sena": 50,
    "dupla-de-pascoa": 50,
    "dupla-sena-especial": 50,
    "dia-de-sorte": 31,
    "lotomania": 99,
    "timemania": 80,
    "mais-milionaria": 50,
}

FALLBACK_ESPECIAL: Dict[str, str] = {
    "mega-sena": "mega-da-virada",
    "lotofacil": "lotofacil-da-independencia",
    "quina": "quina-de-sao-joao",
    "dupla-sena": "dupla-de-pascoa",
}

# Preço unitário por bilhete simples (Loteca é calculada por combinações em `custo_loteca`).
CUSTOS_UNITARIOS: Dict[str, float] = {
    "mega-sena": 6.00,
    "mega-da-virada": 6.00,
    "mega-sena-especial": 6.00,
    "lotofacil": 3.50,
    "lotofacil-da-independencia": 3.50,
    "lotofacil-especial": 3.50,
    "quina": 3.00,
    "quina-de-sao-joao": 3.00,
    "quina-especial": 3.00,
    "dupla-sena": 3.00,
    "dupla-de-pascoa": 3.00,
    "dupla-sena-especial": 3.00,
    "dia-de-sorte": 2.50,
    "lotomania": 3.00,
    "timemania": 3.50,
    "mais-milionaria": 6.00,
    "super-sete": 3.00,
}

# ── +Milionária: 6 números (1-50) + 2 trevos (1-6) na aposta simples ──
MILIONARIA_TREVOS_SIMPLES = 2
MILIONARIA_TREVO_FAIXA = (1, 6)

# ── Super Sete: 7 colunas, 1 dígito (0-9) por coluna na aposta simples ──
# Grade da página em ordem de linha: célula n{dígito * 7 + coluna}, coluna 1-7.
SUPER_SETE_COLUNAS = 7

# Modal de apresentação que algumas páginas abrem no primeiro acesso (ex.: +Milionária).
# Ele intercepta os cliques no volante; o botão "Pular" o fecha sem iniciar o tour.
SEL_TUTORIAL = "#abreTutorial"
SEL_TUTORIAL_PULAR = "#abreTutorial a.btnPularApresentacao"

# ── Timemania: 10 números (01-80) + Time do Coração obrigatório (carrossel com busca) ──
SEL_TIME_BUSCA = "#txtTimeCoracao"
SEL_TIME_ITENS = "#carrossel_timemania li"
SEL_TIME_NOME = "span.nomeTime"
SEL_TIME_IMG = "img.data-selecionar-time-do-coracao"

# ── Loteca: 14 partidas, palpite 1 (coluna 1) / X (empate) / 2 (coluna 2) por partida ──
# Volante: "Na aposta mínima, são 13 palpites simples e 1 duplo" = 2 combinações = R$ 4,00.
# Cada duplo multiplica as combinações por 2 e cada triplo por 3. O valor exibido na página
# (#valoraposta) é conferido antes de colocar no carrinho.
LOTECA_PARTIDAS = 14
LOTECA_PRECO_COMBINACAO = 2.00
LOTECA_COMBINACOES_MINIMAS = 2
LOTECA_COLUNAS = {"1": 0, "X": 1, "2": 2}
LOTECA_SIMBOLOS = {0: "1", 1: "X", 2: "2"}
SEL_LOTECA_LINHAS = "tr[ng-repeat^='partida in vm.partidas']"
SEL_LOTECA_PALPITE = "a.loteca_palpite"
CLASSE_LOTECA_SELECIONADO = "loteca_palpite_selecionado"
SEL_LOTECA_SIMPLES = ".data-simples-loteca"
SEL_LOTECA_DUPLOS = ".data-duplos-loteca"
SEL_LOTECA_TRIPLOS = ".data-triplos-loteca"
SEL_LOTECA_VALOR = "#valoraposta"
SEL_LOTECA_LIMPAR = "#limparvolante"
SEL_LOTECA_CARRINHO = "#colocarnocarrinho"

# Templates neutros (sem jogos de sorteios passados não realizados).
# Gere novos jogos para o próximo sorteio ativo via `./p4lottery suggest` e passe com `--file apostas.json`.
PACOTE_VARIACOES_CIRURGICO: List[Dict[str, Any]] = [
    {
        "modalidade": "mega-sena",
        "descricao": "Carteira Cirúrgica Sem Exagero — 1 Jogo de Cada Variação (Celeste, Magnética, Quântica, Atrasão e Síntese 4 Forças)",
        "jogos": [],
    },
    {
        "modalidade": "lotofacil",
        "descricao": "Carteira Cirúrgica Sem Exagero — 1 Jogo de Cada Variação (Celeste, Magnética, Quântica, Atrasão e Síntese 4 Forças)",
        "jogos": [],
    },
]

PACOTE_ENXUTO_4: List[Dict[str, Any]] = [
    {
        "modalidade": "mega-sena",
        "descricao": "Carteira Ultra-Enxuta 4 Forças Puras (1 Celeste + 1 Magnética + 1 Quântica + 1 Atrasão)",
        "jogos": [],
    },
    {
        "modalidade": "lotofacil",
        "descricao": "Carteira Ultra-Enxuta 4 Forças Puras (1 Celeste + 1 Magnética + 1 Quântica + 1 Atrasão)",
        "jogos": [],
    },
]

PACOTE_ORCAMENTO_80: List[Dict[str, Any]] = [
    {
        "modalidade": "mega-sena",
        "descricao": "Carteira Omni Teto R$ 80 (5 Variações Cirúrgicas + Wheel G=4 + Caos)",
        "jogos": [],
    },
    {
        "modalidade": "lotofacil",
        "descricao": "Carteira Omni Teto R$ 80 (5 Variações Cirúrgicas + Wheel G=14 + Caos)",
        "jogos": [],
    },
]

PACOTE_PADRAO_EXEMPLO = PACOTE_VARIACOES_CIRURGICO

PACOTE_WHEEL_COMPLETO: List[Dict[str, Any]] = [
    {
        "modalidade": "mega-sena",
        "descricao": "Cobertura Ortogonal do Wheel Abreviado (G=4)",
        "jogos": [],
    },
    {
        "modalidade": "lotofacil",
        "descricao": "Cobertura Ortogonal do Wheel Abreviado (G=14)",
        "jogos": [],
    },
]


def construir_pacote_dinamico(
    preset: str = "variacoes",
    target_date: str = "2026-10-29",
    target_time: str = "20:00",
    locale: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Constrói dinamicamente a carteira determinística para a data/hora alvo usando
    EsotericPipeline.generate_surgical_variations (Celeste, Magnética, Quântica,
    Atrasão e Síntese 4 Forças + extensões combinatórias para budget80/wheel).
    """
    from datetime import date as _date
    from engine.cli.utils import get_adapter
    from engine.modules.esoteric_pipeline import EsotericPipeline
    from engine.i18n import resolve_locale, t

    loc = resolve_locale(cli_locale=locale, game_id="br/mega-sena")
    t_date = _date.fromisoformat(target_date[:10]) if target_date else _date.today()
    ep = EsotericPipeline()

    configs = [
        ("mega-sena", "br/mega-sena", 3),
        ("lotofacil", "br/lotofacil", 4),
    ]
    resultado: List[Dict[str, Any]] = []

    for mod_slug, game_id, extra_cnt in configs:
        adapter = get_adapter(game_id)
        df = adapter.fetch()
        surg = ep.generate_surgical_variations(
            df=df,
            rules=adapter.rules,
            target_date=t_date,
            target_time=target_time or "20:00",
            extra_wheel_tickets=extra_cnt,
            locale=loc,
        )
        vars_5 = surg.get("variations", [])
        exts = surg.get("extensions", [])

        if preset == "enxuto4":
            selecionados = vars_5[:4]
            desc = t("variations.enxuto4_desc", locale=loc, date=t_date.isoformat(), time=target_time)
        elif preset in ("variacoes", "omni"):
            selecionados = vars_5[:5]
            desc = t("variations.cirurgico_desc", locale=loc, date=t_date.isoformat(), time=target_time)
        elif preset == "wheel":
            selecionados = vars_5[:4] + exts[:2]
            desc = t("variations.wheel_desc", locale=loc, date=t_date.isoformat(), time=target_time)
        else:
            # budget80: 5 variações + 3 extensões Mega-Sena (8 jogos = R$ 48) e 5 variações + 4 extensões Lotofácil (9 jogos = R$ 31,50) -> R$ 79,50
            selecionados = vars_5 + exts
            desc = t("variations.budget80_desc", locale=loc, date=t_date.isoformat(), time=target_time)

        resultado.append({
            "modalidade": mod_slug,
            "descricao": desc,
            "jogos": [it["numbers"] for it in selecionados],
            "rotulos": [it["label"] for it in selecionados],
        })

    return resultado

def selecionar_mes_de_sorte(page, mes_val: Any = None, delay_click: float = 0.15) -> bool:
    """
    Localiza e clica no Mês de Sorte para apostas do Dia de Sorte no portal Loterias Caixa (SILCE).
    """
    meses_info = {
        1: ("Janeiro", "JAN"),
        2: ("Fevereiro", "FEV"),
        3: ("Março", "MAR"),
        4: ("Abril", "ABR"),
        5: ("Maio", "MAI"),
        6: ("Junho", "JUN"),
        7: ("Julho", "JUL"),
        8: ("Agosto", "AGO"),
        9: ("Setembro", "SET"),
        10: ("Outubro", "OUT"),
        11: ("Novembro", "NOV"),
        12: ("Dezembro", "DEZ"),
    }

    num = 10
    if isinstance(mes_val, int) and 1 <= mes_val <= 12:
        num = mes_val
    elif isinstance(mes_val, str):
        mv = mes_val.strip().lower()
        if mv.isdigit() and 1 <= int(mv) <= 12:
            num = int(mv)
        else:
            for k, (nome, abbr) in meses_info.items():
                if mv in (nome.lower(), abbr.lower(), nome.lower().replace("ç", "c")):
                    num = k
                    break

    nome, abbr = meses_info[num]
    print(f"    📅 Selecionando Mês de Sorte: {nome} (mês {num:02d})...")

    selectors = [
        f"#mes{num:02d}",
        f"#mes{num}",
        f"#mes-{num:02d}",
        f"#mes-{num}",
        f"#m{num:02d}",
        f"#m{num}",
        f"#mes-{nome.lower()}",
        f"[data-mes='{num:02d}']",
        f"[data-mes='{num}']",
        f"[data-mes='{nome}']",
        f"[data-mes='{nome.lower()}']",
        f"[data-mes-numero='{num}']",
        f"[data-mes-numero='{num:02d}']",
        f"button:text-is('{nome}')",
        f"button:text-is('{nome.upper()}')",
        f"button:text-is('{abbr}')",
        f"a:text-is('{nome}')",
        f"a:text-is('{nome.upper()}')",
        f"div[ng-click*='Mes']:has-text('{nome}')",
        f"div[ng-click*='mes']:has-text('{nome}')",
        f".mes:has-text('{nome}')",
        f".mes:has-text('{nome.upper()}')",
        f"li:has-text('{nome}')",
        f"span:has-text('{nome}')",
        f"span:has-text('{nome.upper()}')",
    ]

    for sel in selectors:
        try:
            loc = page.locator(sel)
            if loc.count() > 0:
                target = loc.first
                target.scroll_into_view_if_needed(timeout=800)
                target.click(timeout=1000)
                time.sleep(delay_click)
                print(f"    ✓ Mês de Sorte '{nome}' ({num:02d}) selecionado via seletor: {sel}")
                return True
        except Exception:
            continue

    try:
        container = page.locator(".meses, #meses, .mes-de-sorte, #mes-de-sorte, div[class*='mes']").first
        if container.count() > 0:
            btn = container.locator("button, a, div[role='button'], [ng-click]").nth(num - 1)
            btn.scroll_into_view_if_needed(timeout=800)
            btn.click(timeout=1000)
            time.sleep(delay_click)
            print(f"    ✓ Mês de Sorte '{nome}' ({num:02d}) selecionado via container de meses.")
            return True
    except Exception:
        pass

    print(f"    ⚠️ Não foi possível clicar automaticamente no Mês de Sorte '{nome}'. Por favor, clique nele no navegador.")
    return False

def _ajustar_contador_teimosinha(page, alvo: int, delay_click: float = 0.15, max_cliques: int = 60) -> bool:
    """Clica em +/- do contador de Teimosinha ate ele mostrar `alvo`. Retorna True so se confirmado."""
    mais = page.locator("#aumentarteimosinha").first
    menos = page.locator("#diminuirteimosinha").first
    valor_loc = page.locator(".input-mais-menos:has(#aumentarteimosinha) > span").first
    try:
        if mais.count() == 0 or valor_loc.count() == 0:
            return False
        mais.scroll_into_view_if_needed(timeout=1000)

        def ler() -> int:
            txt = (valor_loc.inner_text(timeout=1000) or "").strip()
            return int(txt) if txt.isdigit() else -1

        atual = ler()
        for _ in range(max_cliques):
            if atual == alvo:
                return True
            antes = atual
            (mais if atual < alvo else menos).click(timeout=1000)
            time.sleep(max(delay_click, 0.1))
            atual = ler()
            if atual == antes:  # limite do contador atingido
                break
        return atual == alvo
    except Exception:
        return False


def selecionar_teimosinha(page, teimosinha_qtd: Optional[int], delay_click: float = 0.15) -> bool:
    """
    Localiza e seleciona a quantidade de concursos da Teimosinha no volante da Caixa (SILCE).
    """
    if not teimosinha_qtd or teimosinha_qtd <= 1:
        return True

    t_str = str(teimosinha_qtd)
    print(f"    🔁 Configurando Teimosinha para {t_str} concursos...")

    # Caminho principal: contador com botoes +/- (#aumentarteimosinha / #diminuirteimosinha).
    # O valor inicial e 0 e os passos permitidos sao definidos pela Caixa, entao clicamos
    # ate o contador exibir o valor desejado e confirmamos lendo o proprio contador.
    if _ajustar_contador_teimosinha(page, int(teimosinha_qtd), delay_click):
        print(f"    ✓ Teimosinha ({t_str} concursos) confirmada no contador do volante.")
        return True

    # 0. Procura e ativa o switch/checkbox "Teimosinha" no volante caso exista
    try:
        toggle = page.locator("input[type='checkbox'][name*='teim'], input[type='checkbox'][id*='teim'], label:has-text('Teimosinha'), .switch-teimosinha").first
        if toggle.count() > 0:
            toggle.scroll_into_view_if_needed(timeout=500)
            toggle.click(timeout=800)
            time.sleep(0.3)
    except Exception:
        pass

    # 1. Se a área de Teimosinha estiver colapsada em um accordion, tenta expandir
    try:
        acc = page.locator("#accordion-teimosinha, #btn-teimosinha, a:has-text('Teimosinha'), button:has-text('Teimosinha'), [ng-click*='teimosinha']").first
        if acc.count() > 0 and acc.is_visible():
            acc.click(timeout=800)
            time.sleep(0.3)
    except Exception:
        pass

    # 2. Tenta encontrar container específico da Teimosinha para evitar cliques em números do jogo
    try:
        container = page.locator(".teimosinha, #teimosinha, [class*='teimosinha'], [id*='teimosinha']").first
        if container.count() > 0:
            for s in [
                f"button:text-is('{t_str}')",
                f"button:has-text('{t_str}')",
                f"a:text-is('{t_str}')",
                f"label:text-is('{t_str}')",
                f"label:has-text('{t_str}')",
                f"[data-valor='{t_str}']",
                f"input[value='{t_str}']",
            ]:
                alvo = container.locator(s).first
                if alvo.count() > 0:
                    alvo.scroll_into_view_if_needed(timeout=800)
                    alvo.click(timeout=1000)
                    time.sleep(delay_click)
                    print(f"    ✓ Teimosinha ({t_str} concursos) selecionada com sucesso no volante.")
                    return True
    except Exception:
        pass

    # 3. Tenta seletores diretos com atributos específicos
    selectors = [
        f"#teimosinha-{t_str}",
        f"#teimosinha{t_str}",
        f"[data-teimosinha='{t_str}']",
        f"[data-concursos='{t_str}']",
        f"input[name*='teimosinha'][value='{t_str}']",
        f"button:has-text('{t_str} concurso')",
        f"button:has-text('{t_str} Concurso')",
        f"button:has-text('{t_str} CONCURSO')",
        f"label:has-text('{t_str} concurso')",
        f"label:has-text('{t_str} Concurso')",
        f"label:has-text('{t_str} CONCURSO')",
        f"button[ng-click*='teimosinha']:has-text('{t_str}')",
        f"a[ng-click*='teimosinha']:has-text('{t_str}')",
    ]

    for sel in selectors:
        try:
            loc = page.locator(sel)
            if loc.count() > 0:
                target = loc.first
                target.scroll_into_view_if_needed(timeout=800)
                target.click(timeout=1000)
                time.sleep(delay_click)
                print(f"    ✓ Teimosinha ({t_str} concursos) selecionada via seletor: {sel}")
                return True
        except Exception:
            continue

    # 4. Caso seja um elemento <select>
    try:
        dropdown = page.locator("select[name*='teimosinha'], select[ng-model*='teimosinha']").first
        if dropdown.count() > 0:
            dropdown.select_option(value=t_str)
            time.sleep(delay_click)
            print(f"    ✓ Teimosinha ({t_str} concursos) selecionada via dropdown.")
            return True
    except Exception:
        pass

    print(f"    ⚠️ Não foi possível marcar Teimosinha ({t_str} concursos) automaticamente. Verifique no volante ou carrinho.")
    return False

def normalizar_palpites_loteca(jogo: Sequence[Any]) -> Tuple[Tuple[int, ...], ...]:
    """Converte 14 palpites ("1", "X", "2", "1X", "12", "X2", "1X2" ou listas) em índices de coluna.

    Coluna 0 = coluna 1 (mandante), 1 = empate (X), 2 = coluna 2 (visitante).
    Levanta ValueError para quantidade de partidas errada, coluna inválida, vazia ou repetida.
    """
    if len(jogo) != LOTECA_PARTIDAS:
        raise ValueError(f"Loteca exige {LOTECA_PARTIDAS} palpites; recebido {len(jogo)}")
    palpites: List[Tuple[int, ...]] = []
    for i, palpite in enumerate(jogo, start=1):
        texto = palpite if isinstance(palpite, str) else "".join(str(p) for p in palpite)
        simbolos = [c for c in texto.upper() if not c.isspace()]
        if not simbolos:
            raise ValueError(f"partida {i:02d}: palpite vazio")
        invalidos = [c for c in simbolos if c not in LOTECA_COLUNAS]
        if invalidos:
            raise ValueError(f"partida {i:02d}: palpite inválido {texto!r} (use 1, X ou 2)")
        colunas = [LOTECA_COLUNAS[c] for c in simbolos]
        if len(set(colunas)) != len(colunas):
            raise ValueError(f"partida {i:02d}: coluna repetida em {texto!r}")
        palpites.append(tuple(sorted(colunas)))
    return tuple(palpites)


def custo_loteca(palpites: Sequence[Sequence[int]]) -> float:
    """Valor da aposta: combinações (2 por duplo, 3 por triplo) × R$ 2,00; mínimo 1 duplo."""
    combinacoes = 1
    for p in palpites:
        combinacoes *= len(p)
    if combinacoes < LOTECA_COMBINACOES_MINIMAS:
        raise ValueError("Loteca: a aposta mínima exige 13 palpites simples e 1 duplo")
    return round(combinacoes * LOTECA_PRECO_COMBINACAO, 2)


def formatar_palpites_loteca(palpites: Sequence[Sequence[int]]) -> str:
    return " ".join("".join(LOTECA_SIMBOLOS[c] for c in p) for p in palpites)


def _texto_normalizado(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    return " ".join(re.sub(r"[^A-Z0-9]+", " ", sem_acento.upper()).split())


def _ler_inteiro(page, seletor: str) -> Optional[int]:
    m = re.search(r"(\d+)", page.locator(seletor).first.inner_text(timeout=2000))
    return int(m.group(1)) if m else None


def _ler_valor_reais(page, seletor: str) -> Optional[float]:
    m = re.search(r"(\d{1,3}(?:\.\d{3})*,\d{2})", page.locator(seletor).first.inner_text(timeout=2000))
    return float(m.group(1).replace(".", "").replace(",", ".")) if m else None


def _fechar_tutorial(page) -> None:
    """Fecha o modal de apresentação se estiver visível (botão "Pular"; Escape como reserva)."""
    try:
        if page.locator(SEL_TUTORIAL).first.is_visible(timeout=1000):
            page.locator(SEL_TUTORIAL_PULAR).first.click(timeout=2000)
            time.sleep(0.8)
            print("  ℹ️ Apresentação da página fechada (Pular).")
    except Exception:
        try:
            page.keyboard.press("Escape")
            time.sleep(0.5)
        except Exception:
            pass


def _conferir_concurso(page, concurso: Optional[int]) -> Optional[str]:
    """Compara o número do concurso exibido na página com o esperado (se informado)."""
    if not concurso:
        return None
    corpo = page.locator("body").inner_text(timeout=5000)
    m = re.search(r"Concurso\s*n\S*\s*(\d+)", corpo)
    na_pagina = int(m.group(1)) if m else None
    if na_pagina != int(concurso):
        return f"concurso na página: {na_pagina} (esperado {concurso})"
    return None


def _classe_tem(elemento, classe: str, tentativas: int = 5) -> bool:
    for _ in range(tentativas):
        if classe in (elemento.get_attribute("class") or "").split():
            return True
        time.sleep(0.2)
    return False


def _conferir_valor(page, esperado: float) -> Optional[str]:
    valor = _ler_valor_reais(page, SEL_LOTECA_VALOR)
    if valor is None or abs(valor - esperado) > 0.005:
        return f"valor na página R$ {valor} ≠ esperado R$ {esperado:.2f}"
    return None


def _conferir_grade_loteca(page, partidas: Optional[Sequence[Sequence[str]]], concurso: Optional[int]) -> Optional[str]:
    """Confere concurso e times na página. Retorna a mensagem de erro, ou None se a grade confere."""
    erro = _conferir_concurso(page, concurso)
    if erro:
        return erro
    linhas = page.locator(SEL_LOTECA_LINHAS)
    n = linhas.count()
    if n != LOTECA_PARTIDAS:
        return f"volante com {n} partidas (esperado {LOTECA_PARTIDAS})"
    for i, par in enumerate(partidas or [], start=1):
        time1, time2 = (_texto_normalizado(t) for t in par)
        texto = _texto_normalizado(linhas.nth(i - 1).inner_text(timeout=2000))
        p1 = texto.find(time1)
        if p1 < 0 or texto.find(time2, p1 + len(time1)) < 0:
            return f"partida {i:02d}: esperado {par[0]} x {par[1]}, página mostra {texto!r}"
    return None


def _palpite_marcado(ancora, tentativas: int = 5) -> bool:
    for _ in range(tentativas):
        if CLASSE_LOTECA_SELECIONADO in (ancora.get_attribute("class") or ""):
            return True
        time.sleep(0.2)
    return False


def _limpar_volante_loteca(page) -> None:
    try:
        page.locator(SEL_LOTECA_LIMPAR).first.click(timeout=1500)
        time.sleep(0.4)
    except Exception:
        pass


def preencher_loteca(page, jogos: List[Sequence[Any]], partidas: Optional[Sequence[Sequence[str]]] = None,
                     concurso: Optional[int] = None, delay_click: float = 0.15) -> List[Any]:
    """Preenche bilhetes da Loteca. Qualquer divergência pula o bilhete: nunca vai ao carrinho incompleto.

    Guardas: concurso e times da página (se informados), marcação confirmada pela classe do DOM,
    contadores Simples/Duplos/Triplos e valor exibido iguais ao esperado.
    """
    pulados: List[Any] = []
    validos = []
    for idx, jogo in enumerate(jogos, start=1):
        try:
            palpites = normalizar_palpites_loteca(jogo)
            validos.append((idx, palpites, custo_loteca(palpites)))
        except ValueError as e:
            print(f"    ⛔ Loteca jogo {idx:02d} PULADO: {e}")
            pulados.append(("loteca", idx, str(e)))
    if not validos:
        return pulados

    url = URL_MODALIDADES["loteca"]
    print(f"\n🌐 Navegando para LOTECA: {url}")
    page.goto(url)
    page.wait_for_load_state("networkidle")
    time.sleep(1.2)
    _fechar_tutorial(page)

    if not partidas:
        print("  ⚠️ Sem 'partidas' no JSON: a grade de times não será conferida.")
    erro = _conferir_grade_loteca(page, partidas, concurso)
    if erro:
        print(f"  ⛔ Grade da Loteca não confere ({erro}). Nenhum bilhete da Loteca foi ao carrinho.")
        pulados.extend(("loteca", idx, erro) for idx, _, _ in validos)
        return pulados

    linhas = page.locator(SEL_LOTECA_LINHAS)
    for idx, palpites, preco in validos:
        print(f"  [Jogo {idx:02d}/{len(jogos):02d}] Palpites: {formatar_palpites_loteca(palpites)} (R$ {preco:.2f})")
        _limpar_volante_loteca(page)
        falhas: List[str] = []
        for i, colunas in enumerate(palpites):
            ancoras = linhas.nth(i).locator(SEL_LOTECA_PALPITE)
            for c in colunas:
                rotulo = f"{i + 1:02d}{LOTECA_SIMBOLOS[c]}"
                try:
                    ancora = ancoras.nth(c)
                    ancora.click(timeout=1500)
                    time.sleep(delay_click)
                    if not _palpite_marcado(ancora):
                        falhas.append(f"{rotulo} não marcou")
                except Exception as e:
                    falhas.append(f"{rotulo} clique falhou: {e}")

        if not falhas:
            esperado = tuple(sum(1 for p in palpites if len(p) == k) for k in (1, 2, 3))
            lido = tuple(_ler_inteiro(page, s) for s in (SEL_LOTECA_SIMPLES, SEL_LOTECA_DUPLOS, SEL_LOTECA_TRIPLOS))
            if lido != esperado:
                falhas.append(f"contadores simples/duplos/triplos na página {lido} ≠ esperado {esperado}")
            valor = _ler_valor_reais(page, SEL_LOTECA_VALOR)
            if valor is None or abs(valor - preco) > 0.005:
                falhas.append(f"valor na página R$ {valor} ≠ esperado R$ {preco:.2f}")

        if falhas:
            print(f"    ⛔ Jogo {idx:02d} PULADO: {falhas}. Não foi ao carrinho.")
            _limpar_volante_loteca(page)
            pulados.append(("loteca", idx, falhas))
            continue

        try:
            page.locator(SEL_LOTECA_CARRINHO).first.click(timeout=2500)
            print(f"    ✓ Jogo {idx:02d} adicionado ao carrinho com sucesso.")
            time.sleep(1.0)
        except Exception as e:
            print(f"    ❌ Erro ao clicar no carrinho para o jogo {idx:02d}: {e}")
            pulados.extend(("loteca", i, ["carrinho"]) for i, _, _ in validos if i >= idx)
            break
    return pulados


def selecionar_time_do_coracao(page, nome: Optional[str], delay_click: float = 0.15) -> Optional[str]:
    """Seleciona o Time do Coração da Timemania. Retorna a mensagem de erro, ou None se ficou selecionado.

    Busca pelo nome antes da barra, exige exatamente 1 clube correspondente (nome/UF sem acento)
    e confirma a seleção pela classe `active` do escudo.
    """
    if not nome:
        return "Time do Coração não informado (campo 'time_do_coracao')"
    alvo = _texto_normalizado(nome)
    base = nome.split("/")[0].strip()
    achados: List[Any] = []
    for busca in dict.fromkeys([_texto_normalizado(base), base]):
        try:
            page.locator(SEL_TIME_BUSCA).first.fill(busca, timeout=2000)
        except Exception as e:
            return f"campo de busca do Time do Coração indisponível: {e}"
        time.sleep(0.6)
        itens = page.locator(SEL_TIME_ITENS)
        achados = []
        for i in range(itens.count()):
            item = itens.nth(i)
            texto = item.locator(SEL_TIME_NOME).first.inner_text(timeout=1500)
            if _texto_normalizado(texto) == alvo or (
                "/" not in nome and _texto_normalizado(texto.split("/")[0]) == alvo
            ):
                achados.append((item, texto))
        if achados:
            break
    if len(achados) != 1:
        return f"Time do Coração {nome!r}: {len(achados)} clube(s) correspondente(s) na página"
    item, texto = achados[0]
    escudo = item.locator(SEL_TIME_IMG).first
    try:
        escudo.click(timeout=2000)
        time.sleep(delay_click)
    except Exception as e:
        # O carrossel horizontal da Timemania pode manter o <li> filtrado fora da viewport
        # entre bilhetes sucessivos na mesma rota SPA; aciona o ng-click diretamente e ainda
        # exige a classe `active` abaixo para confirmar a seleção.
        try:
            escudo.evaluate("el => el.click()")
            time.sleep(delay_click)
        except Exception:
            return f"clique no Time do Coração {texto} falhou: {e}"
    for _ in range(5):
        if "active" in (escudo.get_attribute("class") or "").split():
            print(f"    ✓ Time do Coração '{texto}' selecionado.")
            return None
        time.sleep(0.2)
    return f"Time do Coração {texto} não ficou selecionado"


def selecionar_trevos(page, trevos: Optional[Sequence[Any]], delay_click: float = 0.15) -> Optional[str]:
    """+Milionária: marca os 2 trevos da aposta simples. Retorna a mensagem de erro, ou None."""
    lo, hi = MILIONARIA_TREVO_FAIXA
    try:
        alvo = [int(t) for t in (trevos or [])]
    except (TypeError, ValueError):
        return f"trevos inválidos: {trevos!r}"
    if len(alvo) != MILIONARIA_TREVOS_SIMPLES or len(set(alvo)) != len(alvo) or not all(lo <= t <= hi for t in alvo):
        return f"trevos inválidos {trevos!r}: a aposta simples exige {MILIONARIA_TREVOS_SIMPLES} trevos distintos de {lo} a {hi}"
    for t in alvo:
        trevo = page.locator(f"#trevo{t}").first
        try:
            trevo.click(timeout=1500)
            time.sleep(delay_click)
        except Exception as e:
            return f"clique no trevo {t} falhou: {e}"
        if not _classe_tem(trevo, "selected"):
            return f"trevo {t} não ficou marcado"
    print(f"    ✓ Trevos {alvo} marcados.")
    return None


def normalizar_super_sete(jogo: Sequence[Any]) -> Tuple[int, ...]:
    """Valida 7 colunas com 1 dígito (0-9) cada (aposta simples)."""
    if len(jogo) != SUPER_SETE_COLUNAS:
        raise ValueError(f"Super Sete exige {SUPER_SETE_COLUNAS} colunas; recebido {len(jogo)}")
    digitos = []
    for c, d in enumerate(jogo, start=1):
        try:
            v = int(d)
        except (TypeError, ValueError):
            raise ValueError(f"coluna {c}: dígito inválido {d!r}") from None
        if not 0 <= v <= 9:
            raise ValueError(f"coluna {c}: dígito {v} fora de 0-9")
        digitos.append(v)
    return tuple(digitos)


def celula_super_sete(column: int, digit: int) -> int:
    """Id numérico da célula na grade da Caixa (ordem de linha: 7 colunas por dígito)."""
    return digit * SUPER_SETE_COLUNAS + column


def preencher_super_sete(page, jogos: List[Sequence[Any]], concurso: Optional[int] = None,
                         delay_click: float = 0.15) -> List[Any]:
    """Preenche bilhetes simples do Super Sete. Confere concurso, dígito de cada célula, marcação e valor."""
    pulados: List[Any] = []
    validos = []
    for idx, jogo in enumerate(jogos, start=1):
        try:
            validos.append((idx, normalizar_super_sete(jogo)))
        except ValueError as e:
            print(f"    ⛔ Super Sete jogo {idx:02d} PULADO: {e}")
            pulados.append(("super-sete", idx, str(e)))
    if not validos:
        return pulados

    url = URL_MODALIDADES["super-sete"]
    print(f"\n🌐 Navegando para SUPER-SETE: {url}")
    page.goto(url)
    page.wait_for_load_state("networkidle")
    time.sleep(1.2)
    _fechar_tutorial(page)
    erro = _conferir_concurso(page, concurso)
    if erro:
        print(f"  ⛔ Super Sete: {erro}. Nenhum bilhete do Super Sete foi ao carrinho.")
        pulados.extend(("super-sete", idx, erro) for idx, _ in validos)
        return pulados

    for idx, digitos in validos:
        print(f"  [Jogo {idx:02d}/{len(jogos):02d}] Colunas 1-7: {' '.join(map(str, digitos))}")
        _limpar_volante_loteca(page)
        falhas: List[str] = []
        for coluna, d in enumerate(digitos, start=1):
            celula = page.locator(f"#n{celula_super_sete(coluna, d)}").first
            try:
                texto = celula.inner_text(timeout=1500).strip()
                if texto != str(d):
                    falhas.append(f"coluna {coluna}: célula mostra {texto!r}, esperado {d}")
                    continue
                celula.click(timeout=1500)
                time.sleep(delay_click)
                if not _classe_tem(celula, "selected"):
                    falhas.append(f"coluna {coluna}: dígito {d} não marcou")
            except Exception as e:
                falhas.append(f"coluna {coluna}: clique falhou: {e}")
        if not falhas:
            erro_valor = _conferir_valor(page, CUSTOS_UNITARIOS["super-sete"])
            if erro_valor:
                falhas.append(erro_valor)
        if falhas:
            print(f"    ⛔ Jogo {idx:02d} PULADO: {falhas}. Não foi ao carrinho.")
            _limpar_volante_loteca(page)
            pulados.append(("super-sete", idx, falhas))
            continue
        try:
            page.locator(SEL_LOTECA_CARRINHO).first.click(timeout=2500)
            print(f"    ✓ Jogo {idx:02d} adicionado ao carrinho com sucesso.")
            time.sleep(1.0)
        except Exception as e:
            print(f"    ❌ Erro ao clicar no carrinho para o jogo {idx:02d}: {e}")
            pulados.extend(("super-sete", i, ["carrinho"]) for i, _ in validos if i >= idx)
            break
    return pulados


def preencher_item(page, item: Dict[str, Any]) -> List[Any]:
    """Encaminha um item do pacote para o preenchedor da modalidade."""
    modalidade = item["modalidade"]
    jogos = item["jogos"]
    if modalidade.lower().replace("_", "-") == "loteca":
        return preencher_loteca(page, jogos, partidas=item.get("partidas"), concurso=item.get("concurso"))
    if modalidade.lower().replace("_", "-") == "super-sete":
        return preencher_super_sete(page, jogos, concurso=item.get("concurso"))
    meses = item.get("mes_de_sorte") or item.get("meses") or item.get("mes")
    especial = item.get("especial", False) or ("virada" in modalidade.lower()) or ("especial" in modalidade.lower())
    teimosinha = item.get("teimosinha")
    return preencher_modalidade(page, modalidade, jogos, meses=meses, especial=especial, teimosinha=teimosinha,
                                time_do_coracao=item.get("time_do_coracao"), trevos=item.get("trevos"))


def _volante_carregado(page, mod_norm: str) -> bool:
    """Confirma se a maior dezena da modalidade existe no DOM atual (detecta SPA parado em outra grade)."""
    max_num = MAX_DEZENA_VOLANTE.get(mod_norm)
    if max_num is None:
        return True
    s2 = f"{max_num:02d}"
    selector = f"#n{s2}, #n{max_num}, [data-numero='{s2}'], [data-numero='{max_num}']"
    try:
        cnt = page.locator(selector).count()
        return not (isinstance(cnt, int) and cnt == 0)
    except Exception:
        return True


def preencher_modalidade(page, modalidade: str, jogos: List[List[int]], delay_click: float = 0.15, meses: Optional[Any] = None, especial: bool = False, teimosinha: Optional[int] = None, time_do_coracao: Optional[str] = None, trevos: Optional[Sequence[Any]] = None) -> List[Any]:
    mod_norm = modalidade.lower().replace("_", "-")
    if especial:
        already_especial = mod_norm in URL_MODALIDADES and "/especial" in URL_MODALIDADES[mod_norm]
        if mod_norm == "mega-sena":
            mod_norm = "mega-da-virada"
        elif not already_especial and not mod_norm.endswith("-especial") and "virada" not in mod_norm:
            mod_norm = f"{mod_norm}-especial"

    url = URL_MODALIDADES.get(mod_norm)
    if not url:
        print(f"❌ Modalidade '{modalidade}' (normalizada: '{mod_norm}') desconhecida. Pulando...")
        return []

    print(f"\n🌐 Navegando para {mod_norm.upper()}: {url}")
    page.goto(url)
    page.wait_for_load_state("networkidle")
    time.sleep(1.2)

    # Em períodos de concurso especial (ex.: Mega da Virada), a rota regular fica fechada
    # e o SPA pode manter a grade anterior; tenta automaticamente a rota especial equivalente.
    if not _volante_carregado(page, mod_norm) and mod_norm in FALLBACK_ESPECIAL:
        mod_esp = FALLBACK_ESPECIAL[mod_norm]
        url = URL_MODALIDADES[mod_esp]
        print(f"  ⚠️ Volante regular de {mod_norm} indisponível (possível concurso especial). Alternando para {mod_esp.upper()}: {url}")
        mod_norm = mod_esp
        page.goto(url)
        page.wait_for_load_state("networkidle")
        time.sleep(1.2)

    # Se for modalidade especial (ex: Mega da Virada), assegura que a aba 'Especial' está ativa
    if "especial" in url or "virada" in mod_norm:
        try:
            aba_esp = page.locator("a:text-is('Especial'), button:text-is('Especial'), #abaEspecial, [href*='especial'], button:has-text('Mega da Virada'), a:has-text('Mega da Virada')").first
            if aba_esp.count() > 0:
                aba_esp.click(timeout=1500)
                time.sleep(0.8)
                print("  ✨ Aba Especial / Mega da Virada ativada.")
        except Exception:
            pass

    _fechar_tutorial(page)

    is_dia_de_sorte = mod_norm == "dia-de-sorte"
    is_timemania = mod_norm == "timemania"
    is_milionaria = mod_norm == "mais-milionaria"
    pulados: List[Any] = []

    for idx, jogo in enumerate(jogos, start=1):
        print(f"  [Jogo {idx:02d}/{len(jogos):02d}] Marcando {len(jogo)} dezenas: {jogo}")

        # 1. Limpa volante anterior se botão existir
        try:
            page.locator("#limparvolante, #limpar-volante, #btn-limpar").first.click(timeout=800)
            time.sleep(0.2)
        except Exception:
            pass

        # 2. Clica nas dezenas (qualquer falha invalida o bilhete: nunca vai ao carrinho incompleto)
        falhas: List[int] = []
        for num in jogo:
            s2 = f"{num:02d}"
            s1 = f"{num}"
            selector = f"#n{s2}, #n{s1}, [data-numero='{s2}'], [data-numero='{s1}'], button:text-is('{s2}'), button:text-is('{s1}')"
            try:
                elem = page.locator(selector).first
                elem.click(timeout=1500)
                time.sleep(delay_click)
            except Exception as e:
                falhas.append(num)
                print(f"    ⚠️ Falha ao clicar na dezena {s2}: {e}")

        if falhas:
            print(f"    ⛔ Jogo {idx:02d} PULADO: {len(falhas)} dezena(s) não marcada(s) {falhas}. Não foi ao carrinho.")
            try:
                page.locator("#limparvolante, #limpar-volante, #btn-limpar").first.click(timeout=800)
            except Exception:
                pass
            pulados.append((modalidade, idx, falhas))
            continue

        # 2.1 Para Dia de Sorte: seleciona o Mês de Sorte obrigatório
        if is_dia_de_sorte:
            mes_alvo = "Outubro"
            if isinstance(meses, list) and idx - 1 < len(meses):
                mes_alvo = meses[idx - 1]
            elif meses:
                mes_alvo = meses
            selecionar_mes_de_sorte(page, mes_alvo, delay_click=delay_click)

        # 2.1b Timemania: Time do Coração obrigatório. +Milionária: 2 trevos obrigatórios.
        erro_time: Optional[str] = None
        if is_timemania:
            erro_time = selecionar_time_do_coracao(page, time_do_coracao, delay_click=delay_click)
        elif is_milionaria:
            erro_time = selecionar_trevos(page, trevos, delay_click=delay_click)
        if erro_time:
            print(f"    ⛔ Jogo {idx:02d} PULADO: {erro_time}. Não foi ao carrinho.")
            try:
                page.locator("#limparvolante, #limpar-volante, #btn-limpar").first.click(timeout=800)
            except Exception:
                pass
            pulados.append((modalidade, idx, erro_time))
            continue

        # 2.2 Seleciona Teimosinha se configurada
        if teimosinha and teimosinha > 1:
            selecionar_teimosinha(page, teimosinha, delay_click=delay_click)

        time.sleep(0.4)

        # 3. Clica no botão de colocar no carrinho (ID exato da Caixa: #colocarnocarrinho)
        try:
            btn_carrinho = page.locator("#colocarnocarrinho, #colocar-carrinho, button[ng-click*='incluirAposta'], button:text-is('Colocar no Carrinho')").first
            btn_carrinho.click(timeout=2500)
            print(f"    ✓ Jogo {idx:02d} adicionado ao carrinho com sucesso.")
            time.sleep(1.0)
        except Exception as e:
            print(f"    ❌ Erro ao clicar no carrinho para o jogo {idx:02d}: {e}")
            pulados.extend((modalidade, i, ["carrinho"]) for i in range(idx, len(jogos) + 1))
            break

    return pulados

def ajustar_teimosinhas_no_carrinho(page, pacote_jogos: List[Dict[str, Any]]):
    """
    Navega para o Carrinho e configura as Teimosinhas diretamente em cada bilhete do carrinho.
    """
    teimosinhas_alvo = []
    for item in pacote_jogos:
        teim = item.get("teimosinha")
        if teim and int(teim) > 1 and not item.get("especial", False):
            teimosinhas_alvo.append({
                "modalidade": item["modalidade"].lower().replace("_", "-"),
                "teimosinha": int(teim),
                "jogos_count": len(item["jogos"]),
            })

    if not teimosinhas_alvo:
        return

    print("\n🛒 NAVEGANDO PARA O CARRINHO PARA AJUSTAR TEIMOSINHAS...")
    try:
        page.goto("https://www.loteriasonline.caixa.gov.br/silce-web/#/carrinho")
        page.wait_for_load_state("networkidle")
        time.sleep(2.0)
    except Exception as e:
        print(f"⚠️ Erro ao navegar para o carrinho: {e}")

    mod_nomes = {
        "lotofacil": ["LOTOFÁCIL", "LOTOFACIL", "Lotofácil", "Lotofacil"],
        "mega-sena": ["MEGA-SENA", "MEGA SENA", "Mega-Sena", "Mega Sena"],
        "dia-de-sorte": ["DIA DE SORTE", "DIA-DE-SORTE", "Dia de Sorte"],
    }

    for alvo in teimosinhas_alvo:
        mod = alvo["modalidade"]
        t_str = str(alvo["teimosinha"])
        print(f"  🔍 Buscando item '{mod.upper()}' para aplicar Teimosinha ({t_str}x)...")
        nomes = mod_nomes.get(mod, [mod.upper()])

        card_encontrado = False
        for nome in nomes:
            cards = page.locator(f"div:has-text('{nome}'), tr:has-text('{nome}'), li:has-text('{nome}')")
            for i in range(min(cards.count(), 10)):
                card = cards.nth(i)
                dropdown = card.locator("select[ng-model*='teimosinha'], select[name*='teimosinha'], select").first
                if dropdown.count() > 0:
                    try:
                        dropdown.scroll_into_view_if_needed(timeout=800)
                        dropdown.select_option(value=t_str)
                        time.sleep(0.5)
                        print(f"    ✓ Teimosinha de {t_str} concursos aplicada no carrinho para {nome}!")
                        card_encontrado = True
                        break
                    except Exception:
                        try:
                            dropdown.select_option(label=f"{t_str} concursos")
                            time.sleep(0.5)
                            print(f"    ✓ Teimosinha de {t_str} concursos aplicada no carrinho para {nome}!")
                            card_encontrado = True
                            break
                        except Exception:
                            pass
            if card_encontrado:
                break

        if not card_encontrado:
            # Fallback procurando selects que contenham a opção
            try:
                all_selects = page.locator("select")
                for s_idx in range(all_selects.count()):
                    sel = all_selects.nth(s_idx)
                    opt = sel.locator(f"option[value='{t_str}'], option:has-text('{t_str}')")
                    if opt.count() > 0:
                        sel.scroll_into_view_if_needed(timeout=500)
                        sel.select_option(value=t_str)
                        time.sleep(0.5)
                        print(f"    ✓ Teimosinha ({t_str}x) selecionada via fallback no carrinho!")
                        card_encontrado = True
                        break
            except Exception:
                pass

        if not card_encontrado:
            print(f"    ℹ️ Verifique a opção de Teimosinha ({t_str} concursos) no carrinho da Caixa.")

def executar_automacao(pacote_jogos: List[Dict[str, Any]], user_data_dir: str = ".browser_session", materializar: bool = True):
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("❌ Playwright não instalado no ambiente.")
        print("Instale com: pip install playwright && playwright install chromium")
        sys.exit(1)

    profile_path = Path(user_data_dir).resolve()
    profile_path.mkdir(parents=True, exist_ok=True)

    print("=" * 65)
    print("🚀 LOTERIAS CAIXA — PLAYWRIGHT UNIVERSAL BETTING DISPATCHER")
    print(f"📁 Diretório de Sessão Persistente: {profile_path}")
    print("=" * 65)

    with sync_playwright() as p:
        # Lança navegador com contexto persistente (mantém login ativo)
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_path),
            headless=False,
            viewport={"width": 1280, "height": 850},
            args=["--disable-blink-features=AutomationControlled"]
        )

        page = context.pages[0] if context.pages else context.new_page()

        # Abre página inicial
        page.goto("https://www.loteriasonline.caixa.gov.br/silce-web/#/home")
        print("\n🔑 VERIFICAÇÃO DE LOGIN:")
        print("1. Se você já fez login antes, sua sessão continuará salva.")
        print("2. Se não estiver logado, faça seu Login da Caixa (CPF e senha) na janela aberta.")
        print("\n👉 Pressione ENTER no terminal quando estiver logado para iniciar o envio...")
        input()

        # Itera por cada modalidade configurada
        todos_pulados: List[Any] = []
        for item in pacote_jogos:
            todos_pulados.extend(preencher_item(page, item))

        # Ajusta as Teimosinhas diretamente no Carrinho
        ajustar_teimosinhas_no_carrinho(page, pacote_jogos)

        # Screenshot de conferência do carrinho (salvo em .scratch para não versionar PII)
        screenshots_dir = Path(".scratch/comprovantes")
        screenshots_dir.mkdir(parents=True, exist_ok=True)
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        carrinho_screenshot = screenshots_dir / f"carrinho_{timestamp}.png"

        try:
            page.screenshot(path=str(carrinho_screenshot), full_page=True)
            print(f"\n📸 Comprovante do carrinho salvo em: {carrinho_screenshot}")
        except Exception:
            pass

        if todos_pulados:
            print("\n⛔ ATENÇÃO: JOGOS NÃO ADICIONADOS AO CARRINHO (preencha manualmente):")
            for mod, n, detalhe in todos_pulados:
                print(f"   - {mod} jogo {n:02d}: {detalhe}")
            print("Confira o carrinho antes de pagar: ele está INCOMPLETO.")
        else:
            print("\n🎉 TODOS OS JOGOS FORAM INJETADOS NO CARRINHO!")
        print("Confira os valores na janela aberta e finalize o pagamento (PIX ou Cartão).")
        if materializar:
            print("\n👉 Pressione ENTER após confirmar que o jogo foi feito para iniciar:")
            print("   🥁 QUE RUFEM OS TAMBORES & SESSÃO IMERSIVA DE MATERIALIZAÇÃO...")
            input()

            try:
                from engine.cli.commands.materialize import run_materialize
                html_path = run_materialize(interactive=True)
                mat_page = context.new_page()
                mat_page.goto(f"file://{html_path.resolve()}")
                print(f"\n✨ Câmara Imersiva de Materialização aberta no navegador: {html_path}")
            except Exception as exc:
                print(f"⚠️ Aviso ao abrir Câmara de Materialização: {exc}")

        print("\n🙏 Pressione ENTER após finalizar o pagamento para encerrar a sessão do navegador..." if not materializar else "\n🙏 Pressione ENTER quando desejar encerrar a sessão do navegador...")
        input()
        try:
            context.close()
        except Exception:
            pass

# Mínimo de dezenas para modalidades com aposta múltipla combinatória C(n, k_min) × preço simples.
DEZENAS_MINIMAS_MULTIPLA: Dict[str, int] = {
    "mega-sena": 6,
    "mega-da-virada": 6,
    "mega-sena-especial": 6,
    "lotofacil": 15,
    "lotofacil-da-independencia": 15,
    "lotofacil-especial": 15,
    "quina": 5,
    "quina-de-sao-joao": 5,
    "quina-especial": 5,
    "dupla-sena": 6,
    "dupla-de-pascoa": 6,
    "dupla-sena-especial": 6,
    "dia-de-sorte": 7,
    "mais-milionaria": 6,
}

def custo_jogo(modalidade: str, jogo: Sequence[Any], teimosinha: int = 1) -> float:
    """Preço de um bilhete. Suporta apostas múltiplas C(n, k_min) e Loteca por combinações."""
    mod = modalidade.lower().replace("_", "-")
    if mod == "loteca":
        return custo_loteca(normalizar_palpites_loteca(jogo))
    unit = CUSTOS_UNITARIOS.get(mod, 0.0)
    k_min = DEZENAS_MINIMAS_MULTIPLA.get(mod)
    if k_min is not None and len(jogo) > k_min:
        combos = math.comb(len(jogo), k_min)
        return round(unit * combos * teimosinha, 2)
    return round(unit * teimosinha, 2)


def aplicar_teto_orcamento(pacote: List[Dict[str, Any]], max_budget: float) -> List[Dict[str, Any]]:
    custo_acum = 0.0
    novo_pacote = []
    for item in pacote:
        mod = item["modalidade"].lower()
        teim = int(item.get("teimosinha") or 1)
        jogos_validos = []
        for j in item["jogos"]:
            try:
                preco = custo_jogo(mod, j, teim)
            except ValueError as e:
                print(f"⛔ {mod} jogo removido do pacote: {e}")
                continue
            if custo_acum + preco <= max_budget + 1e-6:
                jogos_validos.append(j)
                custo_acum += preco
        if jogos_validos:
            novo_item = dict(item)
            novo_item["jogos"] = jogos_validos
            novo_pacote.append(novo_item)
    return novo_pacote


def exibir_resumo_pacote(pacote: List[Dict[str, Any]], max_budget: float = 80.0) -> None:
    total_jogos = 0
    custo_total = 0.0
    print("=" * 72)
    print(f"📋 RESUMO DO PACOTE DE APOSTAS (TETO ORÇAMENTO: R$ {max_budget:.2f})")
    print("=" * 72)
    for item in pacote:
        mod = item["modalidade"].lower()
        jogos = item["jogos"]
        desc = item.get("descricao", "")
        teim = int(item.get("teimosinha") or 1)
        subtotal = 0.0
        for j in jogos:
            try:
                subtotal += custo_jogo(mod, j, teim)
            except ValueError:
                pass
        total_jogos += len(jogos)
        custo_total += subtotal
        teim_info = f" — Teimosinha {teim}x" if teim > 1 else ""
        print(f"\n🎯 Modalidade: {mod.upper()} ({len(jogos)} jogos{teim_info} — R$ {subtotal:.2f})")
        if desc:
            print(f"   ℹ️  {desc}")
        mes_info = item.get("mes_de_sorte") or item.get("meses") or item.get("mes")
        if mes_info:
            print(f"   📅 Mês de Sorte: {mes_info}")
        if mod == "timemania":
            print(f"   ⚽ Time do Coração: {item.get('time_do_coracao') or 'NÃO INFORMADO (o bilhete será pulado)'}")
        if mod == "mais-milionaria":
            trevos_txt = ", ".join(str(t) for t in item.get("trevos") or []) or "NÃO INFORMADOS (o bilhete será pulado)"
            print(f"   🍀 Trevos: {trevos_txt}")
        rotulos = item.get("rotulos", [])
        if mod == "loteca" and item.get("concurso"):
            print(f"   🏟️ Concurso {item['concurso']} — grade de times conferida: {'sim' if item.get('partidas') else 'NÃO'}")
        for idx, j in enumerate(jogos, start=1):
            rot = f"  [{rotulos[idx - 1]}]" if idx - 1 < len(rotulos) else ""
            if mod == "loteca":
                try:
                    fmt = formatar_palpites_loteca(normalizar_palpites_loteca(j))
                except ValueError as e:
                    fmt = f"INVÁLIDO: {e}"
                print(f"   Jogo {idx:02d}: [{fmt}]{rot}")
                continue
            if mod == "super-sete":
                print(f"   Jogo {idx:02d}: Colunas 1-7: {' '.join(str(d) for d in j)}{rot}")
                continue
            fmt = " - ".join(f"{n:02d}" for n in j)
            print(f"   Jogo {idx:02d}: [{fmt}]  (soma={sum(j)}){rot}")
    print("\n" + "-" * 72)
    pct_uso = (custo_total / max_budget * 100.0) if max_budget > 0 else 0.0
    print(
        f"💰 Total de Bilhetes: {total_jogos}   |   Custo Carrinho: R$ {custo_total:.2f} / R$ {max_budget:.2f} ({pct_uso:.1f}%)"
    )
    print("=" * 72)


def main(argv: Optional[List[str]] = None):
    parser = argparse.ArgumentParser(description="Automação Playwright Universal para Loterias Caixa")
    parser.add_argument("--file", "-f", type=str, help="Caminho para arquivo JSON com as apostas")
    parser.add_argument("--interactive", "-i", action="store_true", help="Executa em modo interativo passo a passo")
    parser.add_argument(
        "--preset",
        choices=["variacoes", "enxuto4", "budget80", "omni", "wheel"],
        default="variacoes",
        help="Preset de apostas: 'variacoes' (5+5 = R$ 47,50 Sem Exagero), 'enxuto4' (4+4 = R$ 38,00), 'budget80' (8+9 = R$ 79,50) ou 'wheel' (R$ 57,00)",
    )
    parser.add_argument(
        "--budget",
        type=float,
        default=80.0,
        help="Teto máximo de orçamento em Reais (default: R$ 80.00)",
    )
    parser.add_argument("--target-date", type=str, default="2026-10-29", help="Data alvo do sorteio YYYY-MM-DD (default: 2026-10-29)")
    parser.add_argument("--target-time", type=str, default="20:00", help="Horário previsto do sorteio HH:MM (default: 20:00)")
    parser.add_argument("--dry-run", action="store_true", help="Apenas exibe e valida os jogos sem abrir o navegador")
    parser.add_argument("--materialize", "-m", action="store_true", help="Executa a sessão imersiva de materialização (Terminal + HTML5 Chamber)")
    parser.add_argument("--dump-json", type=str, help="Exporta o pacote selecionado para um arquivo JSON")
    parser.add_argument("--profile-dir", type=str, default=".scratch/browser_session", help="Pasta do perfil persistente")
    parser.add_argument("--locale", "-l", type=str, default=None, help="Language/locale (en, pt_br)")
    args = parser.parse_args(argv)

    if args.file and os.path.exists(args.file):
        with open(args.file, "r", encoding="utf-8") as fp:
            pacote = json.load(fp)
    else:
        pacote = construir_pacote_dinamico(
            preset=args.preset,
            target_date=args.target_date,
            target_time=args.target_time,
            locale=args.locale,
        )

    if args.budget and args.budget > 0:
        pacote = aplicar_teto_orcamento(pacote, args.budget)

    if args.dump_json:
        out_path = Path(args.dump_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(pacote, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"💾 Pacote exportado para: {out_path}")

    exibir_resumo_pacote(pacote, max_budget=args.budget)

    if args.materialize:
        from engine.cli.commands.materialize import run_materialize
        run_materialize(
            target_date=args.target_date,
            target_time=args.target_time,
            budget=args.budget,
            interactive=False,
            locale=args.locale,
        )

    if args.dry_run:
        print("\n✅ Modo --dry-run concluído. Para disparar no navegador da Caixa, execute sem --dry-run.")
        return

    # Com --file as apostas vem do usuario: sem a sessao de materializacao (a menos que --materialize).
    executar_automacao(pacote, user_data_dir=args.profile_dir, materializar=not bool(args.file))

if __name__ == "__main__":
    main()


class CaixaDispatcher(Dispatcher):
    """Caixa Econômica Federal (Brazil) — loteriasonline.caixa.gov.br."""

    jurisdiction = "br"
    operator = "Caixa Econômica Federal"
    game_ids = (
        "br/mega-sena",
        "br/lotofacil",
        "br/quina",
        "br/dupla-sena",
        "br/dia-de-sorte",
        "br/lotomania",
        "br/loteca",
        "br/timemania",
        "br/mais-milionaria",
        "br/super-sete",
    )
    supported_options = {
        "mes_de_sorte": "Dia de Sorte: month name or number per ticket (default: October)",
        "teimosinha": "Number of consecutive draws to repeat the ticket (Teimosinha)",
        "especial": "true to use the special draw (Mega da Virada, Quina de São João, ...)",
        "concurso": "Loteca: expected contest number; the ticket is skipped if the page shows another",
        "partidas": "Loteca: expected [team 1, team 2] per match; the ticket is skipped if the grid differs",
        "time_do_coracao": "Timemania: club as listed by Caixa (e.g. SAO PAULO/SP); required, else the ticket is skipped",
        "trevos": "+Milionária: the 2 trevos (1-6) of a simple bet; required, else the ticket is skipped",
    }

    def run(self, request: DispatchRequest) -> int:
        argv = [
            "--preset", request.preset,
            "--budget", str(request.budget),
            "--target-date", request.target_date,
            "--target-time", request.target_time,
            "--profile-dir", request.profile_dir,
        ]
        if request.file:
            argv += ["--file", request.file]
        if request.dry_run:
            argv.append("--dry-run")
        if request.materialize:
            argv.append("--materialize")
        if request.dump_json:
            argv += ["--dump-json", request.dump_json]
        if request.locale:
            argv += ["--locale", request.locale]
        main(argv)
        return 0
