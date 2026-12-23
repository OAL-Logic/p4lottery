"""Unit tests for assisted passive Caixa Bolão capture, DOM parser, and loader.

All fixtures are strictly synthetic (zero real PII).
"""

from __future__ import annotations

import base64
import json
import sys
import types
from pathlib import Path
from typing import Any

import pytest

from engine.modules.dispatch import caixa_bolao as cb


# ---------------------------------------------------------------------------
# 1. Constants & Game Mapping
# ---------------------------------------------------------------------------

def test_bolao_urls_and_modalidade_normalization():
    assert cb.BOLAO_GAME_URLS["all"] == cb.BOLAO_BASE_URL
    for key in (
        "mega-da-virada",
        "mega-sena",
        "lotofacil",
        "quina",
        "dupla-sena",
        "dia-de-sorte",
        "lotomania",
        "mais-milionaria",
        "timemania",
        "loteca",
    ):
        assert key in cb.BOLAO_GAME_URLS
        assert cb.BOLAO_GAME_URLS[key].startswith("https://www.loteriasonline.caixa.gov.br/silce-web/#/")

    assert cb.normalize_game_id("MEGA_SENA") == "br/mega-sena"
    assert cb.normalize_game_id("MEGASENA") == "br/mega-sena"
    assert cb.normalize_game_id("mega") == "br/mega-sena"
    assert cb.normalize_game_id("mega-da-virada") == "br/mega-sena"
    assert cb.normalize_game_id("Lotofácil") == "br/lotofacil"
    assert cb.normalize_game_id("QUINA") == "br/quina"
    assert cb.normalize_game_id("DUPLA_SENA") == "br/dupla-sena"
    assert cb.normalize_game_id("Dia de Sorte") == "br/dia-de-sorte"
    assert cb.normalize_game_id("LOTOMANIA") == "br/lotomania"
    assert cb.normalize_game_id("+Milionária") == "br/mais-milionaria"
    assert cb.normalize_game_id("MAIS_MILIONARIA") == "br/mais-milionaria"
    assert cb.normalize_game_id("TIMEMANIA") == "br/timemania"
    assert cb.normalize_game_id("LOTECA") == "br/loteca"
    assert cb.normalize_game_id("br/mega-sena") == "br/mega-sena"
    assert cb.normalize_game_id({"nome": "MEGA_SENA"}) == "br/mega-sena"
    assert cb.normalize_game_id("UNKNOWN_GAME") is None
    assert cb.normalize_game_id(None) is None


# ---------------------------------------------------------------------------
# 2. URL Decoding & Endpoint Policy
# ---------------------------------------------------------------------------

def test_decode_silce_endpoint_base64_with_slash_and_padding():
    # Base64 of "boloes/cota?id=1" is "Ym9sb2VzL2NvdGE/aWQ9MQ==" (contains '/' and needs '==' padding)
    b64_with_slash = base64.b64encode(b"boloes/cota?id=1").decode("ascii").rstrip("=")
    assert "/" in b64_with_slash

    url_slash = f"https://www.loteriasonline.caixa.gov.br/silce-servico-rest/rest/v1/{b64_with_slash}/"
    assert cb.decode_silce_endpoint(url_slash) == "boloes/cota"

    # Base64 needing single '=' padding
    b64_unpadded = base64.b64encode(b"boloes/recuperar-boloes-disponiveis").decode("ascii").rstrip("=")
    url_unpadded = (
        f"https://www.loteriasonline.caixa.gov.br/silce-servico-rest/rest/v1/{b64_unpadded}/?pagina=2"
    )
    assert cb.decode_silce_endpoint(url_unpadded) == "boloes/recuperar-boloes-disponiveis"


def test_decode_silce_endpoint_gateway_and_non_rest():
    assert (
        cb.decode_silce_endpoint("https://api.loteriasonline.caixa.gov.br/bff/logado/boloes/detalhar-bolao?idBolao=99")
        == "boloes/detalhar-bolao"
    )
    assert (
        cb.decode_silce_endpoint("https://api.loteriasonline.caixa.gov.br/bff/publico/parametros/bolao-caixa/")
        == "parametros/bolao-caixa"
    )
    assert cb.decode_silce_endpoint("https://www.google.com/analytics/collect") is None
    assert cb.decode_silce_endpoint("https://www.loteriasonline.caixa.gov.br/silce-web/#/bolao-caixa") is None
    assert cb.decode_silce_endpoint("") is None


def test_is_allowed_bolao_endpoint_allowlist_and_denylist():
    # Allowed read-only bolões endpoints
    assert cb.is_allowed_bolao_endpoint("boloes/recuperar-boloes-disponiveis") is True
    assert cb.is_allowed_bolao_endpoint("boloes/detalhar-bolao") is True
    assert cb.is_allowed_bolao_endpoint("boloes/detalhar-bolao?idBolao=123") is True
    assert cb.is_allowed_bolao_endpoint("boloes/consultar-bolao") is True
    assert cb.is_allowed_bolao_endpoint("boloes/apostas/999") is True
    assert cb.is_allowed_bolao_endpoint("boloes/cotas/999") is True
    assert cb.is_allowed_bolao_endpoint("boloes/dezenas/999") is True

    # Strictly blocked endpoints (user data, favorites, cart, purchase, auth)
    assert cb.is_allowed_bolao_endpoint("boloes/favoritas") is False
    assert cb.is_allowed_bolao_endpoint("boloes/recuperar-lotericas-favoritas") is False
    assert cb.is_allowed_bolao_endpoint("usuarios/recuperar-dados") is False
    assert cb.is_allowed_bolao_endpoint("carrinhos") is False
    assert cb.is_allowed_bolao_endpoint("compras") is False
    assert cb.is_allowed_bolao_endpoint("boloes/adicionar-carrinho") is False
    assert cb.is_allowed_bolao_endpoint("boloes/comprar-cota") is False
    assert cb.is_allowed_bolao_endpoint("boloes/pagamento-pix") is False
    assert cb.is_allowed_bolao_endpoint("boloes/auth/token") is False
    assert cb.is_allowed_bolao_endpoint("login/token") is False
    assert cb.is_allowed_bolao_endpoint("parametros/bolao-caixa") is False
    assert cb.is_allowed_bolao_endpoint("") is False


# ---------------------------------------------------------------------------
# 3. Recursive PII Redaction
# ---------------------------------------------------------------------------

def test_redact_pii_nested_dicts_and_lists():
    sample = {
        "codigoBolao": "B-001",
        "nomeFantasia": "LOTERICA EXEMPLO",
        "cpf": "123.456.789-00",
        "email": "jane@example.com",
        "e-mail": "jane@example.com",
        "nomeUsuario": "JANE DOE",
        "nomeApostador": "JOHN DOE",
        "telefone": "11999990000",
        "celular": "11988887777",
        "authorization": "Bearer synthetic-secret",
        "accessToken": "tok-123",
        "cookie": "session=abc",
        "senha": "mock-password",
        "password": "mock-password",
        "numeroRg": "12.345.678-9",
        "cep": "01001-000",
        "usuario": {
            "nome": "JANE DOE",
            "endereco": {"rua": "Rua Ficticia 100", "numeroCep": "01001-000"},
            "telefones": ["11999990000"],
        },
        "cotas": [
            {
                "codigoBolao": "B-002",
                "vrCotaComTarifa": 405.40,
                "margem": 0.35,  # must NOT trigger 'rg'
                "cpfResponsavel": "123.456.789-00",
            }
        ],
    }

    redacted = cb.redact_pii(sample)

    assert redacted["codigoBolao"] == "B-001"
    assert redacted["nomeFantasia"] == "LOTERICA EXEMPLO"
    assert redacted["cotas"][0]["vrCotaComTarifa"] == 405.40
    assert redacted["cotas"][0]["margem"] == 0.35

    for key in (
        "cpf",
        "email",
        "e-mail",
        "nomeUsuario",
        "nomeApostador",
        "telefone",
        "celular",
        "authorization",
        "accessToken",
        "cookie",
        "senha",
        "password",
        "numeroRg",
        "cep",
    ):
        assert redacted[key] == cb.REDACTED_PII

    assert redacted["usuario"]["nome"] == cb.REDACTED_PII
    assert redacted["usuario"]["endereco"]["rua"] == cb.REDACTED_PII
    assert redacted["usuario"]["endereco"]["numeroCep"] == cb.REDACTED_PII
    assert redacted["usuario"]["telefones"] == [cb.REDACTED_PII]
    assert redacted["cotas"][0]["cpfResponsavel"] == cb.REDACTED_PII

    serialized = json.dumps(redacted)
    assert "123.456.789-00" not in serialized
    assert "jane@example.com" not in serialized
    assert "JANE DOE" not in serialized
    assert "Rua Ficticia" not in serialized


# ---------------------------------------------------------------------------
# 4. DOM Detail Text Parser
# ---------------------------------------------------------------------------

def test_parse_dom_detail_text_brazilian_modal_ignores_metadata():
    modal_text = """
    Detalhes do Bolão - Mega da Virada
    Código do Bolão: MV-3100-01
    Concurso: 3100 - Sorteio: 31/12/2026 às 20:00
    Lotérica: LOTERICA EXEMPLO ALFA (9001) - CIDADE EXEMPLO/SP
    Valor da Cota: R$ 405,40 (Tarifa: R$ 105,10 / 35,0%)
    Cotas: 38 de 100 disponíveis
    3 apostas de 7 dezenas

    Aposta 1: 05 10 23 34 41 58 60
    Aposta 2: 01 - 02 - 03 - 04 - 05 - 06 - 17
    Jogo 03: 03, 12, 19, 27, 33, 44, 51
    """
    bets = cb.parse_dom_detail_text(modal_text, number_range=(1, 60), min_pick=6)
    assert bets == [
        [5, 10, 23, 34, 41, 58, 60],
        [1, 2, 3, 4, 5, 6, 17],
        [3, 12, 19, 27, 33, 44, 51],
    ]
    # Ensure bet index '1' from "Aposta 1:" was not leaked into bet 1
    assert 1 not in bets[0]


def test_parse_dom_detail_text_vertical_blocks_and_other_archetypes():
    vertical_text = """
    Concurso: 3100
    Aposta 1
    05
    10
    23
    34
    41
    58
    Aposta 2
    02
    11
    19
    28
    37
    49
    """
    assert cb.parse_dom_detail_text(vertical_text, number_range=(1, 60), min_pick=6) == [
        [5, 10, 23, 34, 41, 58],
        [2, 11, 19, 28, 37, 49],
    ]

    # Lotofácil (1..25, min_pick=15)
    lf_text = "Aposta 1: 01 02 03 04 05 07 09 11 13 15 17 19 21 23 25 24"
    lf_bets = cb.parse_dom_detail_text(lf_text, number_range=(1, 25), min_pick=15)
    assert len(lf_bets) == 1
    assert len(lf_bets[0]) == 16

    # +Milionária line with trevos suffix stripped cleanly
    mm_text = "Aposta 1: 04 11 22 33 44 50 | Trevos: 02 06"
    assert cb.parse_dom_detail_text(mm_text, number_range=(1, 50), min_pick=6) == [
        [4, 11, 22, 33, 44, 50]
    ]

    # Lotomania zero-indexed (00..99, min_pick=50)
    lm_nums = " ".join(f"{n:02d}" for n in range(50))
    lm_bets = cb.parse_dom_detail_text(f"Aposta 1: {lm_nums}", number_range=(0, 99), min_pick=50)
    assert lm_bets == [list(range(50))]


def test_extract_visible_bolao_details_js_is_strictly_read_only():
    js = cb.extract_visible_bolao_details_js()
    assert ".click(" not in js
    assert ".submit(" not in js
    assert "dispatchEvent" not in js
    assert "bolao_id" in js
    assert "number_groups" in js


# ---------------------------------------------------------------------------
# 5. Multi-Format Quota Normalization & Directory Loader
# ---------------------------------------------------------------------------

def _silce_quota(**overrides: Any) -> dict[str, Any]:
    base: dict[str, Any] = {
        "codigoBolao": "B-3100",
        "modalidade": "MEGA_SENA",
        "concurso": 3100,
        "tipoConcurso": 2,
        "nomeFantasia": "LOTÉRICA EXEMPLO ALFA",
        "nomeRazaoSocial": "LOTERICA EXEMPLO ALFA LTDA",
        "loterica": 9001,
        "municipio": {"nome": "Cidade Exemplo", "uf": {"sigla": "SP"}},
        "uf": {"sigla": "SP"},
        "qtdApostas": 1,
        "qtdNumeros": 15,
        "qtdTrevos": 0,
        "quantidadeTeimosinhas": 1,
        "qtdDuplosLoteca": 0,
        "qtdTriplosLoteca": 0,
        "qtdCotaTotal": 100,
        "qtdCotaDisponivel": 38,
        "qtdCotaDigital": 40,
        "vrCotaSemTarifa": 300.30,
        "vrCotaComTarifa": 405.40,
        "valorTarifaServico": 105.10,
        "vrUltimaCotaSemTarifa": 300.30,
        "vrUltimaCotaComTarifa": 405.90,
        "vrTarifaServicoUltimaCota": 105.60,
        "vrPremioEstimado": 600000000.0,
    }
    base.update(overrides)
    return base


def test_normalize_caixa_quota_across_archetypes_and_legacy():
    from engine.modules.bolao import BolaoQuota, evaluate_bolao

    # 1. Mega da Virada (tipoConcurso=2, live valorTarifaServico)
    mv = cb.normalize_caixa_quota(_silce_quota())
    assert mv is not None
    assert mv["bolao_id"] == "B-3100"
    assert mv["game_id"] == "br/mega-sena"
    assert mv["is_special_draw"] is True
    assert mv["contest"] == 3100
    assert mv["city"] == "Cidade Exemplo"
    assert mv["state"] == "SP"
    assert mv["n_numbers"] == 15
    assert mv["total_quotas"] == 100
    assert mv["available_quotas"] == 38
    assert mv["digital_quotas"] == 40
    assert mv["quota_face_price"] == pytest.approx(300.30)
    assert mv["quota_service_fee"] == pytest.approx(105.10)
    assert mv["quota_total_price"] == pytest.approx(405.40)
    assert mv["last_quota_face_price"] == pytest.approx(300.30)
    assert mv["last_quota_total_price"] == pytest.approx(405.90)
    assert mv["estimated_jackpot"] == pytest.approx(600000000.0)
    # Must instantiate BolaoQuota and evaluate cleanly with zero translation
    mv_eval = evaluate_bolao(BolaoQuota(**mv))
    assert mv_eval.face_matches is True
    assert mv_eval.fee_pct == pytest.approx(105.10 / 300.30, rel=1e-3)

    # 2. Lotofácil with string municipio/uf and vrTarifaServicoCota fallback (zero fee)
    lf_raw = _silce_quota(
        codigoBolao="LF-1",
        modalidade="LOTOFACIL",
        concurso=3500,
        tipoConcurso=1,
        municipio="Campinas",
        uf="SP",
        qtdApostas=4,
        qtdNumeros=16,
        qtdCotaTotal=8,
        qtdCotaDisponivel=2,
        vrCotaSemTarifa=28.00,
        vrCotaComTarifa=28.00,
        valorTarifaServico=None,
        vrTarifaServicoCota=0.0,
        vrUltimaCotaSemTarifa=None,
        vrUltimaCotaComTarifa=None,
        vrTarifaServicoUltimaCota=None,
    )
    lf = cb.normalize_caixa_quota(lf_raw)
    assert lf is not None
    assert lf["game_id"] == "br/lotofacil"
    assert lf["is_special_draw"] is False
    assert lf["city"] == "Campinas"
    assert lf["state"] == "SP"
    assert lf["quota_service_fee"] == pytest.approx(0.0)
    assert lf["n_bets"] == 4
    assert lf["n_numbers"] == 16
    assert evaluate_bolao(BolaoQuota(**lf)).efficiency == pytest.approx(1.0)

    # 3. +Milionária with trevos
    mm_raw = _silce_quota(
        codigoBolao="MM-1",
        modalidade="MAIS_MILIONARIA",
        tipoConcurso=1,
        qtdApostas=2,
        qtdNumeros=7,
        qtdTrevos=3,
        qtdCotaTotal=10,
        qtdCotaDisponivel=4,
        vrCotaSemTarifa=25.20,
        vrCotaComTarifa=30.24,
        valorTarifaServico=None,
        vrUltimaCotaSemTarifa=None,
        vrUltimaCotaComTarifa=None,
        vrTarifaServicoUltimaCota=None,
    )
    mm = cb.normalize_caixa_quota(mm_raw)
    assert mm is not None
    assert mm["game_id"] == "br/mais-milionaria"
    assert mm["n_bonus"] == 3
    assert mm["quota_service_fee"] == pytest.approx(5.04)  # price difference fallback
    assert evaluate_bolao(BolaoQuota(**mm)).face_matches is True

    # 4. Loteca with doubles and triples
    loteca_raw = _silce_quota(
        codigoBolao="LT-1",
        modalidade="LOTECA",
        tipoConcurso=1,
        qtdApostas=1,
        qtdNumeros=14,
        qtdDuplosLoteca=3,
        qtdTriplosLoteca=1,
        qtdCotaTotal=6,
        qtdCotaDisponivel=3,
        vrCotaSemTarifa=8.00,
        vrCotaComTarifa=10.00,
        valorTarifaServico=2.00,
        vrUltimaCotaSemTarifa=None,
        vrUltimaCotaComTarifa=None,
        vrTarifaServicoUltimaCota=None,
    )
    lt = cb.normalize_caixa_quota(loteca_raw)
    assert lt is not None
    assert lt["game_id"] == "br/loteca"
    assert lt["loteca_doubles"] == 3
    assert lt["loteca_triples"] == 1
    assert evaluate_bolao(BolaoQuota(**lt)).total_combos == 24

    # 5. Legacy caixa_bolao_hunter.py JSON format
    legacy_raw = {
        "index": 4,
        "texto_resumo": "Mega da Virada 2 jogos de 8 dezenas R$ 85,00 3 de 10 cotas",
        "preco_cota": 85.0,
        "cotas_disponiveis": 3,
        "cotas_total": 10,
        "max_dezenas": 8,
        "detalhes_jogos": ["2 jogos de 8 dezenas"],
        "dezenas": [5, 10, 23, 34, 41, 58, 59, 60],
        "pode_comprar": True,
    }
    leg = cb.normalize_caixa_quota(legacy_raw)
    assert leg is not None
    assert leg["bolao_id"] == "legacy-4"
    assert leg["game_id"] == "br/mega-sena"
    assert leg["is_special_draw"] is True
    assert leg["n_bets"] == 2
    assert leg["n_numbers"] == 8
    assert leg["total_quotas"] == 10
    assert leg["available_quotas"] == 3
    assert leg["quota_total_price"] == pytest.approx(85.0)
    assert leg["quota_service_fee"] is None
    assert leg["bets"] == [[5, 10, 23, 34, 41, 58, 59, 60]]
    assert BolaoQuota(**leg).bolao_id == "legacy-4"


def test_extract_detail_bets_supports_api_and_dom_formats():
    api_detail = {
        "versao": "1.0",
        "payload": {
            "codigoBolao": "B-900",
            "apostas": [
                {"dezenas": ["05", "10", "23", "34", "41", "58"]},
                {"numeros": [1, 2, 3, 4, 5, 6, 7]},
            ],
        },
    }
    assert cb.extract_detail_bets(api_detail) == {
        "B-900": [
            [5, 10, 23, 34, 41, 58],
            [1, 2, 3, 4, 5, 6, 7],
        ]
    }

    dom_detail = {
        "type": "dom_details",
        "snapshots": [
            {
                "bolao_id": "B-901",
                "bets": [[2, 8, 14, 29, 44, 55]],
            }
        ],
    }
    assert cb.extract_detail_bets(dom_detail) == {"B-901": [[2, 8, 14, 29, 44, 55]]}


def test_load_captured_boloes_joins_dom_details_dedups_and_filters(tmp_path: Path):
    # Earlier listing capture (38 quotas available)
    cap1 = {
        "versao": "1.0",
        "payload": {
            "cotas": [
                _silce_quota(
                    codigoBolao="B-100",
                    nomeFantasia="LOTÉRICA EXEMPLO SÃO JOÃO",
                    loterica=9001,
                    qtdCotaDisponivel=38,
                ),
                _silce_quota(
                    codigoBolao="B-200",
                    modalidade="LOTOFACIL",
                    tipoConcurso=1,
                    nomeFantasia="TREVO DA SORTE EXEMPLO",
                    loterica=9002,
                    qtdNumeros=16,
                    qtdCotaDisponivel=5,
                ),
            ]
        },
    }
    # Later listing capture updates B-100 availability to 35
    cap2 = {
        "versao": "1.0",
        "payload": {
            "cotas": [
                _silce_quota(
                    codigoBolao="B-100",
                    nomeFantasia="LOTÉRICA EXEMPLO SÃO JOÃO",
                    loterica=9001,
                    qtdCotaDisponivel=35,
                )
            ]
        },
    }
    # Passive DOM details capture with visible numbers for B-100
    dom_details = {
        "type": "dom_details",
        "captured_session": "20261212_150000",
        "snapshots": [
            {
                "bolao_id": "B-100",
                "concurso": 3100,
                "header_text": "Mega da Virada",
                "raw_text": (
                    "Concurso: 3100 - Sorteio: 31/12/2026\n"
                    "Valor da Cota: R$ 405,40\n"
                    "Aposta 1: 05 10 23 34 41 58 60\n"
                ),
            }
        ],
    }

    (tmp_path / "20261212_150001_000_recuperar-boloes-disponiveis.json").write_text(
        json.dumps(cap1), encoding="utf-8"
    )
    (tmp_path / "20261212_150005_001_recuperar-boloes-disponiveis.json").write_text(
        json.dumps(cap2), encoding="utf-8"
    )
    (tmp_path / "20261212_150000_dom_details.json").write_text(
        json.dumps(dom_details), encoding="utf-8"
    )

    all_boloes = cb.load_captured_boloes([tmp_path])
    assert len(all_boloes) == 2
    by_id = {b["bolao_id"]: b for b in all_boloes}
    assert by_id["B-100"]["available_quotas"] == 35  # latest capture kept
    assert by_id["B-100"]["bets"] == [[5, 10, 23, 34, 41, 58, 60]]  # joined from dom_details.json

    # Filter by game
    only_virada = cb.load_captured_boloes([tmp_path], game_filter="mega-da-virada")
    assert [b["bolao_id"] for b in only_virada] == ["B-100"]

    only_lf = cb.load_captured_boloes([tmp_path], game_filter="br/lotofacil")
    assert [b["bolao_id"] for b in only_lf] == ["B-200"]

    # Accent-insensitive retailer name filter & exact code filter
    by_name = cb.load_captured_boloes([tmp_path], retailer_filters=["sao joao"])
    assert [b["bolao_id"] for b in by_name] == ["B-100"]

    by_code = cb.load_captured_boloes([tmp_path], retailer_filters=["9002"])
    assert [b["bolao_id"] for b in by_code] == ["B-200"]


def test_load_captured_boloes_joins_keyless_detalhar_bolao_by_signature(tmp_path: Path):
    """Live `detalhar-bolao` omits `codigoBolao`; multiple detail files must never collide
    and must attach their `apostas` onto matching listing quotas by composite signature."""
    listing = {
        "versao": "1.0",
        "payload": {
            "cotas": [
                _silce_quota(
                    codigoBolao="LIST-1X9",
                    qtdApostas=1,
                    qtdNumeros=9,
                    qtdCotaTotal=51,
                    qtdCotaDisponivel=42,
                    vrCotaSemTarifa=9.88,
                    valorTarifaServico=3.45,
                    vrCotaComTarifa=13.33,
                    loterica=9001,
                ),
                _silce_quota(
                    codigoBolao="LIST-1X11",
                    qtdApostas=1,
                    qtdNumeros=11,
                    qtdCotaTotal=100,
                    qtdCotaDisponivel=42,
                    vrCotaSemTarifa=27.72,
                    valorTarifaServico=9.70,
                    vrCotaComTarifa=37.42,
                    loterica=9001,
                ),
            ]
        },
    }
    det_1x9 = {
        "versao": "1.0",
        "payload": {
            "modalidade": "MEGA_SENA",
            "concurso": 3100,
            "tipoConcurso": 2,
            "loterica": 9001,
            "qtdApostas": 1,
            "qtdNumeros": 9,
            "qtdCotaTotal": 51,
            "qtdCotaDisponivel": 42,
            "vrCotaSemTarifa": 9.88,
            "vrTarifaServicoCota": 3.45,
            "vrCotaComTarifa": 13.33,
            "apostas": [{"indicadorSurpresinha": True, "dezenas": [10, 26, 28, 32, 34, 38, 46, 51, 60]}],
        },
    }
    det_1x11 = {
        "versao": "1.0",
        "payload": {
            "modalidade": "MEGA_SENA",
            "concurso": 3100,
            "tipoConcurso": 2,
            "loterica": 9001,
            "qtdApostas": 1,
            "qtdNumeros": 11,
            "qtdCotaTotal": 100,
            "qtdCotaDisponivel": 42,
            "vrCotaSemTarifa": 27.72,
            "vrTarifaServicoCota": 9.70,
            "vrCotaComTarifa": 37.42,
            "apostas": [{"indicadorSurpresinha": False, "dezenas": [4, 7, 13, 23, 26, 34, 39, 43, 47, 55, 58]}],
        },
    }
    (tmp_path / "000_recuperar-boloes-disponiveis.json").write_text(json.dumps(listing), encoding="utf-8")
    (tmp_path / "001_detalhar-bolao.json").write_text(json.dumps(det_1x9), encoding="utf-8")
    (tmp_path / "002_detalhar-bolao.json").write_text(json.dumps(det_1x11), encoding="utf-8")

    loaded = cb.load_captured_boloes([tmp_path])
    assert len(loaded) == 2
    by_id = {q["bolao_id"]: q for q in loaded}
    assert by_id["LIST-1X9"]["bets"] == [[10, 26, 28, 32, 34, 38, 46, 51, 60]]
    assert by_id["LIST-1X11"]["bets"] == [[4, 7, 13, 23, 26, 34, 39, 43, 47, 55, 58]]


# ---------------------------------------------------------------------------
# 6. Read-Only Chrome DevTools Inspector Generator
# ---------------------------------------------------------------------------

def test_generate_devtools_inspector_js_is_read_only_and_game_aware():
    js_mega = cb.generate_devtools_inspector_js(game="mega-da-virada", max_fee_pct=0.25, min_numbers=7)
    assert "console.table" in js_mega
    assert "br/mega-sena" in js_mega
    assert "function comb(n, k)" in js_mega
    assert ".click(" not in js_mega
    assert "caixaComprarBolao" not in js_mega
    assert "adicionarMelhorAoCarrinho" not in js_mega

    js_lf = cb.generate_devtools_inspector_js(game="lotofacil", max_fee_pct=0.20, min_numbers=16)
    assert "br/lotofacil" in js_lf
    assert '"poolSize": 25' in js_lf
    assert '"basePick": 15' in js_lf
    assert '"defaultMinNumbers": 16' in js_lf
    assert ".click(" not in js_lf

    js_mm = cb.generate_devtools_inspector_js(game="mais-milionaria", max_fee_pct=0.30, min_numbers=7)
    assert "br/mais-milionaria" in js_mm
    assert '"bonusPool": 6' in js_mm
    assert '"bonusBase": 2' in js_mm
    assert ".click(" not in js_mm


# ---------------------------------------------------------------------------
# 7. Assisted Capture Policy Enforcement (Mocked Playwright)
# ---------------------------------------------------------------------------

def test_run_assisted_capture_enforces_safeguards_with_mock_playwright(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    launch_kwargs: dict[str, Any] = {}
    denied_body_called = False

    class FakeRequest:
        def __init__(self, method: str = "GET", resource_type: str = "xhr"):
            self.method = method
            self.resource_type = resource_type

    class FakeResponse:
        def __init__(
            self,
            url: str,
            body_bytes: bytes,
            status: int = 200,
            headers: dict[str, str] | None = None,
            forbid_body: bool = False,
        ):
            self.url = url
            self._body = body_bytes
            self.status = status
            self.headers = headers or {"content-type": "application/json", "content-length": str(len(body_bytes))}
            self.request = FakeRequest()
            self._forbid_body = forbid_body

        def body(self) -> bytes:
            nonlocal denied_body_called
            if self._forbid_body:
                denied_body_called = True
            return self._body

    class FakePage:
        def __init__(self, stop_file: Path, emit_events_fn):
            self._closed = False
            self._stop_file = stop_file
            self._emit = emit_events_fn
            self._ticks = 0

        def on(self, event: str, cb_fn: Any) -> None:
            pass

        def goto(self, url: str) -> None:
            self.url = url

        def is_closed(self) -> bool:
            return self._closed

        def evaluate(self, script: str) -> list[dict[str, Any]]:
            return [
                {
                    "bolao_id": "B-3100",
                    "concurso": 3100,
                    "header_text": "Detalhes Bolão Mega da Virada",
                    "raw_text": (
                        "Concurso: 3100\n"
                        "Valor: R$ 405,40\n"
                        "Aposta 1: 05 10 23 34 41 58 60\n"
                    ),
                    "number_groups": [[5, 10, 23, 34, 41, 58, 60]],
                }
            ]

        def wait_for_timeout(self, ms: int) -> None:
            self._ticks += 1
            if self._ticks == 1:
                self._emit()
                self._stop_file.write_text("stop", encoding="utf-8")

    class FakeContext:
        def __init__(self, stop_file: Path):
            self._handlers: dict[str, Any] = {}
            self.pages = [FakePage(stop_file, self._emit_events)]

        def on(self, event: str, cb_fn: Any) -> None:
            self._handlers[event] = cb_fn

        def _emit_events(self) -> None:
            on_resp = self._handlers["response"]
            # 1. Allowed bolão listing response (contains synthetic PII to verify redaction)
            b64_ok = base64.b64encode(b"boloes/recuperar-boloes-disponiveis").decode("ascii").rstrip("=")
            ok_payload = json.dumps(
                {
                    "payload": {
                        "cotas": [_silce_quota(codigoBolao="B-3100", cpf="123.456.789-00")]
                    }
                }
            ).encode("utf-8")
            on_resp(
                FakeResponse(
                    f"https://www.loteriasonline.caixa.gov.br/silce-servico-rest/rest/v1/{b64_ok}/",
                    ok_payload,
                )
            )
            # 2. Denylisted usuarios endpoint (body MUST NOT be read or saved)
            on_resp(
                FakeResponse(
                    "https://api.loteriasonline.caixa.gov.br/bff/logado/usuarios/recuperar-dados",
                    b'{"cpf": "123.456.789-00"}',
                    forbid_body=True,
                )
            )
            # 3. Denylisted favoritas endpoint
            on_resp(
                FakeResponse(
                    "https://api.loteriasonline.caixa.gov.br/bff/logado/boloes/favoritas",
                    b'{"favoritas": []}',
                    forbid_body=True,
                )
            )
            # 4. Unknown diagnostic bolão route (body not saved, route flagged!)
            on_resp(
                FakeResponse(
                    "https://api.loteriasonline.caixa.gov.br/bff/logado/v2/detalhe-bolao-novo",
                    b'{"apostas": []}',
                    forbid_body=True,
                )
            )

        def close(self) -> None:
            pass

    class FakeChromium:
        def __init__(self, stop_file: Path):
            self._stop_file = stop_file

        def launch_persistent_context(self, **kwargs: Any) -> FakeContext:
            launch_kwargs.update(kwargs)
            return FakeContext(self._stop_file)

    class FakePlaywrightCM:
        def __init__(self, stop_file: Path):
            self.chromium = FakeChromium(stop_file)

        def __enter__(self) -> "FakePlaywrightCM":
            return self

        def __exit__(self, *args: Any) -> None:
            pass

    out_dir = tmp_path / "captures"
    stop_file = out_dir / "STOP"

    fake_sync_mod = types.ModuleType("playwright.sync_api")
    fake_sync_mod.sync_playwright = lambda: FakePlaywrightCM(stop_file)  # type: ignore[attr-defined]
    fake_pw_pkg = types.ModuleType("playwright")
    fake_pw_pkg.sync_api = fake_sync_mod  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "playwright", fake_pw_pkg)
    monkeypatch.setitem(sys.modules, "playwright.sync_api", fake_sync_mod)

    summary = cb.run_assisted_capture(
        output_dir=out_dir,
        profile_dir=tmp_path / "profile",
        game="mega-da-virada",
        max_minutes=1.0,
        dom_poll_interval=0.01,
    )

    assert launch_kwargs["headless"] is False
    assert denied_body_called is False
    assert summary["stop_reason"] == "stop_file"
    assert len(summary["saved_files"]) == 1
    assert summary["dom_snapshots_count"] == 1
    assert "v2/detalhe-bolao-novo" in summary["candidate_routes"]

    # Saved listing payload must be PII-redacted
    saved_text = Path(summary["saved_files"][0]).read_text(encoding="utf-8")
    assert "123.456.789-00" not in saved_text
    assert cb.REDACTED_PII in saved_text

    # Diagnostic log flags unknown bolão route without writing denylisted bodies
    log_text = Path(summary["endpoints_log"]).read_text(encoding="utf-8")
    assert "[CANDIDATE_BOLAO_ROUTE]" in log_text
    assert "usuarios/recuperar-dados" in log_text
    assert "123.456.789-00" not in log_text

    # Loader seamlessly joins the captured listing and passive DOM details!
    loaded = cb.load_captured_boloes([out_dir])
    assert len(loaded) == 1
    assert loaded[0]["bolao_id"] == "B-3100"
    assert loaded[0]["bets"] == [[5, 10, 23, 34, 41, 58, 60]]


def test_is_safe_readonly_button_blocks_buy_cart_and_login():
    assert cb._is_safe_readonly_button("Ver dezenas", "detalharBolao(item)") is True
    assert cb._is_safe_readonly_button("Próxima", "proximaPagina()") is True
    assert cb._is_safe_readonly_button("Comprar cota", "adicionarCarrinho()") is False
    assert cb._is_safe_readonly_button("Detalhes", "finalizarCompra()") is False
    assert cb._is_safe_readonly_button("Entrar", "login()") is False
    assert cb._is_safe_readonly_button("", "") is False


def test_auto_crawl_bolao_pages_paginates_and_skips_unsafe_buttons(tmp_path: Path):
    import time as _time
    from unittest.mock import MagicMock

    page_state = {"num": 1}
    clicks: list[str] = []
    polls: list[int] = []

    def _make_btn(text: str, attrs: dict[str, str]):
        b = MagicMock()
        b.is_visible.return_value = True
        b.inner_text.return_value = text
        b.get_attribute.side_effect = lambda k: attrs.get(k, "")
        b.click.side_effect = lambda **_: clicks.append(text)
        b.count.return_value = 1
        return b

    safe_detail = _make_btn("Ver dezenas", {"ng-click": "detalharBolao(1)"})
    unsafe_buy = _make_btn("Comprar", {"ng-click": "adicionarCarrinho(1)"})
    close_btn = _make_btn("Fechar", {})

    def _next_btn():
        b = MagicMock()
        b.count.return_value = 1 if page_state["num"] < 2 else 0
        b.is_visible.return_value = page_state["num"] < 2
        b.inner_text.return_value = "Próxima"
        b.get_attribute.side_effect = lambda k: "next" if k == "class" else "proxima()"
        b.click.side_effect = lambda **_: page_state.__setitem__("num", page_state["num"] + 1)
        return b

    def locator(sel: str):
        loc = MagicMock()
        if "card-bolao" in sel:
            loc.count.return_value = 1
        elif "Ver dezenas" in sel:
            btns = [safe_detail, unsafe_buy] if page_state["num"] == 1 else [safe_detail]
            loc.count.return_value = len(btns)
            loc.nth.side_effect = lambda i: btns[i]
        elif "Fechar" in sel:
            loc.first = close_btn
        elif "Próxima" in sel:
            loc.first = _next_btn()
        else:
            loc.count.return_value = 0
        return loc

    page = MagicMock()
    page.is_closed.return_value = False
    page.locator.side_effect = locator

    stats = cb._auto_crawl_bolao_pages(
        page,
        poll_dom_fn=lambda pages: polls.append(len(pages)),
        stop_file=tmp_path / "STOP",
        deadline=_time.time() + 10.0,
        max_pages=5,
        click_delay_ms=1,
    )

    assert stats["pages_crawled"] == 2
    assert stats["details_opened"] == 2
    assert stats["unsafe_skipped"] == 1
    assert "Comprar" not in clicks
    assert len(polls) == 2


def test_matches_retailer_ignores_leading_zeros_on_numeric_code():
    quota = {"retailer_code": "12345", "retailer_name": "Loterica Exemplo"}
    assert cb._matches_retailer(quota, ["012345"]) is True
    assert cb._matches_retailer(quota, ["12345"]) is True
    assert cb._matches_retailer(quota, ["99999"]) is False


def test_auto_crawl_bolao_pages_uses_seguinte_primary_pagination(tmp_path: Path):
    import time as _time
    from unittest.mock import MagicMock

    page_state = {"num": 1}

    def _seguinte_btn():
        b = MagicMock()
        b.is_visible.return_value = page_state["num"] < 2
        b.is_disabled.return_value = page_state["num"] >= 2
        b.inner_text.return_value = "Seguinte"
        b.get_attribute.side_effect = lambda k: "funcaoProxima()" if k == "ng-click" else ""
        b.click.side_effect = lambda **_: page_state.__setitem__("num", page_state["num"] + 1)
        return b

    def locator(sel: str):
        loc = MagicMock()
        if "card-bolao" in sel:
            loc.count.return_value = 1
        elif "funcaoProxima" in sel and "Seguinte" in sel and "Próxima" not in sel:
            loc.count.return_value = 1 if page_state["num"] < 2 else 0
            loc.first = _seguinte_btn()
        else:
            loc.count.return_value = 0
        return loc

    page = MagicMock()
    page.is_closed.return_value = False
    page.locator.side_effect = locator

    stats = cb._auto_crawl_bolao_pages(
        page,
        poll_dom_fn=lambda pages: None,
        stop_file=tmp_path / "STOP",
        deadline=_time.time() + 10.0,
        max_pages=5,
        click_delay_ms=1,
        open_details=False,
    )

    assert stats["pages_crawled"] == 2
    assert stats["details_opened"] == 0
