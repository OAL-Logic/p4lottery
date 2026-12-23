"""CLI integration tests for `./p4lottery bolao` (`capture`, `rank`, `benchmark`, `devtools`)."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from typer.testing import CliRunner

from engine.cli.main import app

runner = CliRunner()


def _write_synthetic_capture(capture_dir: Path) -> None:
    capture_dir.mkdir(parents=True, exist_ok=True)
    listing = {
        "versao": "1.0",
        "payload": {
            "totalRegistros": 3,
            "cotas": [
                {
                    "codigoBolao": "VIRADA-LOWFEE",
                    "modalidade": "MEGA_SENA",
                    "concurso": 3100,
                    "tipoConcurso": 2,
                    "qtdApostas": 1,
                    "qtdNumeros": 10,
                    "qtdTrevos": 0,
                    "qtdCotaTotal": 25,
                    "qtdCotaDisponivel": 10,
                    "vrCotaSemTarifa": 50.40,
                    "valorTarifaServico": 5.04,
                    "vrCotaComTarifa": 55.44,
                    "vrPremioEstimado": 1_000_000_000.0,
                    "loterica": 1001,
                    "nomeFantasia": "LOTERICA EXEMPLO ALFA",
                    "municipio": {"nome": "CIDADE EXEMPLO", "uf": {"sigla": "SP"}},
                    "uf": {"sigla": "SP"},
                },
                {
                    "codigoBolao": "VIRADA-HIGHFEE",
                    "modalidade": "MEGA_SENA",
                    "concurso": 3100,
                    "tipoConcurso": 2,
                    "qtdApostas": 1,
                    "qtdNumeros": 15,
                    "qtdTrevos": 0,
                    "qtdCotaTotal": 100,
                    "qtdCotaDisponivel": 25,
                    "vrCotaSemTarifa": 300.30,
                    "valorTarifaServico": 105.10,
                    "vrCotaComTarifa": 405.40,
                    "vrPremioEstimado": 1_000_000_000.0,
                    "loterica": 2002,
                    "nomeFantasia": "LOTERICA EXEMPLO BETA",
                    "municipio": {"nome": "OUTRA CIDADE", "uf": {"sigla": "RJ"}},
                    "uf": {"sigla": "RJ"},
                },
                {
                    "codigoBolao": "VIRADA-DUP",
                    "modalidade": "MEGA_SENA",
                    "concurso": 3100,
                    "tipoConcurso": 2,
                    "qtdApostas": 2,
                    "qtdNumeros": 7,
                    "qtdTrevos": 0,
                    "qtdCotaTotal": 4,
                    "qtdCotaDisponivel": 2,
                    "vrCotaSemTarifa": 21.00,
                    "valorTarifaServico": 2.10,
                    "vrCotaComTarifa": 23.10,
                    "vrPremioEstimado": 1_000_000_000.0,
                    "loterica": 3003,
                    "nomeFantasia": "LOTERICA EXEMPLO GAMA",
                    "municipio": {"nome": "CIDADE EXEMPLO", "uf": {"sigla": "SP"}},
                    "uf": {"sigla": "SP"},
                },
            ],
        },
    }
    (capture_dir / "20261212_120000_000_recuperar-boloes-disponiveis.json").write_text(
        json.dumps(listing), encoding="utf-8"
    )
    dom_details = {
        "snapshots": [
            {
                "bolao_id": "VIRADA-LOWFEE",
                "bets": [[33, 35, 38, 41, 44, 49, 52, 55, 58, 60]],
            },
            {
                "bolao_id": "VIRADA-DUP",
                "bets": [
                    [1, 2, 3, 4, 5, 6, 7],
                    [1, 2, 3, 4, 5, 6, 8],
                ],
            },
        ]
    }
    (capture_dir / "20261212_120005_dom_details.json").write_text(
        json.dumps(dom_details), encoding="utf-8"
    )


def test_bolao_help_lists_all_subcommands():
    res = runner.invoke(app, ["bolao", "--help"])
    assert res.exit_code == 0
    for cmd in ("capture", "rank", "benchmark", "devtools"):
        assert cmd in res.stdout


def test_bolao_rank_filters_and_exports_json(tmp_path: Path):
    cap_dir = tmp_path / "caps"
    _write_synthetic_capture(cap_dir)
    out_json = tmp_path / "ranked.json"

    res = runner.invoke(
        app,
        [
            "bolao",
            "rank",
            str(cap_dir),
            "--game",
            "br/mega-sena",
            "--max-fee",
            "0.20",
            "--require-unique-combos",
            "--city",
            "CIDADE EXEMPLO",
            "--json-out",
            str(out_json),
        ],
    )
    assert res.exit_code == 0, res.stdout
    data = json.loads(out_json.read_text(encoding="utf-8"))
    # Only VIRADA-LOWFEE passes: VIRADA-HIGHFEE has 35% fee, VIRADA-DUP has duplicate combos
    assert len(data) == 1
    assert data[0]["bolao_id"] == "VIRADA-LOWFEE"
    assert data[0]["verdict"] == "LOW_FEE_ELITE"
    assert data[0]["anti_crowding_subspace"] == "anti-popular"


def test_bolao_rank_missing_path_exits_nonzero(tmp_path: Path):
    res = runner.invoke(app, ["bolao", "rank", str(tmp_path / "does-not-exist")])
    assert res.exit_code != 0


def test_bolao_benchmark_exports_structures_and_cross_game(tmp_path: Path):
    out_json = tmp_path / "bench.json"
    res = runner.invoke(
        app,
        [
            "bolao",
            "benchmark",
            "--game",
            "br/mega-sena",
            "--jackpot",
            "1000000000",
            "--volume-combos",
            "500000000",
            "--fee",
            "0.10",
            "--json-out",
            str(out_json),
        ],
    )
    assert res.exit_code == 0, res.stdout
    payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert payload["primary_game"] == "br/mega-sena"
    assert len(payload["structures"]) >= 3
    assert all(abs(row["fee_rate"] - 0.10) < 1e-9 for row in payload["structures"])
    assert len(payload["cross_game"]["entries"]) >= 4


def test_bolao_devtools_writes_readonly_snippet(tmp_path: Path):
    js_path = tmp_path / "inspect.js"
    res = runner.invoke(
        app,
        [
            "bolao",
            "devtools",
            "--game",
            "br/lotofacil",
            "--min-numbers",
            "16",
            "--max-fee",
            "0.20",
            "--out",
            str(js_path),
        ],
    )
    assert res.exit_code == 0, res.stdout
    js = js_path.read_text(encoding="utf-8")
    assert "console.table" in js
    assert ".click()" not in js


def test_bolao_capture_invokes_assisted_capture_and_exports_json(tmp_path: Path):
    out_json = tmp_path / "virada_capture.local.json"
    session_dir = tmp_path / "virada_capture.local_session"

    def _fake_capture(output_dir, profile_dir, game, max_minutes):
        _write_synthetic_capture(Path(output_dir))
        return {
            "output_dir": str(output_dir),
            "endpoints_log": str(Path(output_dir) / "endpoints.log"),
            "saved_files": ["20261212_120000_000_recuperar-boloes-disponiveis.json"],
            "dom_details_file": str(Path(output_dir) / "20261212_120005_dom_details.json"),
            "dom_snapshots_count": 2,
            "candidate_routes": [],
            "stop_reason": "window_closed",
        }

    with patch("engine.cli.commands.bolao.run_assisted_capture", side_effect=_fake_capture) as mock_cap:
        res = runner.invoke(
            app,
            [
                "bolao",
                "capture",
                "--game",
                "br/mega-sena",
                "--special",
                "--out",
                str(out_json),
                "--max-minutes",
                "5",
            ],
        )
    assert res.exit_code == 0, res.stdout
    mock_cap.assert_called_once()
    assert mock_cap.call_args.kwargs["game"] == "mega-da-virada"
    assert Path(mock_cap.call_args.kwargs["output_dir"]) == session_dir
    exported = json.loads(out_json.read_text(encoding="utf-8"))
    assert len(exported["quotas"]) == 3


def test_regression_mixed_special_regular_and_game_filters(tmp_path: Path):
    cap_file = tmp_path / "mixed.json"
    cap_file.write_text(
        json.dumps(
            {
                "quotas": [
                    {
                        "bolao_id": "MS-VIRADA",
                        "game_id": "br/mega-sena",
                        "is_special_draw": True,
                        "n_bets": 1,
                        "n_numbers": 15,
                        "total_quotas": 100,
                        "available_quotas": 10,
                        "quota_face_price": 300.30,
                        "quota_service_fee": 30.03,
                        "quota_total_price": 330.33,
                        # Partial DOM capture (only 7 of 15 numbers): must NOT trigger DUPLICATE_WASTE
                        "bets": [[5, 10, 23, 34, 41, 58, 60]],
                        "extra_annotation_key": "ignored-safely",
                    },
                    {
                        "bolao_id": "MS-REG",
                        "game_id": "br/mega-sena",
                        "is_special_draw": False,
                        "n_bets": 1,
                        "n_numbers": 8,
                        "total_quotas": 10,
                        "available_quotas": 5,
                        "quota_face_price": 16.80,
                        "quota_service_fee": 1.68,
                        "quota_price": 18.48,
                    },
                    {
                        "bolao_id": "US-PB-1",
                        "game_id": "us/powerball",
                        "is_special_draw": False,
                        "n_bets": 1,
                        "n_numbers": 5,
                        "n_bonus": 1,
                        "total_quotas": 2,
                        "available_quotas": 1,
                        "quota_face_price": 1.00,
                        "quota_service_fee": 0.10,
                        "quota_total_price": 1.10,
                    },
                ]
            }
        ),
        encoding="utf-8",
    )

    # 1. --game mega-da-virada excludes regular Mega-Sena and partial DOM is not DUPLICATE_WASTE
    out_virada = tmp_path / "virada.json"
    res = runner.invoke(app, ["bolao", "rank", str(cap_file), "--game", "mega-da-virada", "--json-out", str(out_virada)])
    assert res.exit_code == 0, res.stdout
    virada_rows = json.loads(out_virada.read_text(encoding="utf-8"))
    assert [r["bolao_id"] for r in virada_rows] == ["MS-VIRADA"]
    assert virada_rows[0]["duplicate_combos"] == 0
    assert virada_rows[0]["verdict"] != "DUPLICATE_WASTE"

    # 2. --game us/powerball filters international games cleanly
    out_pb = tmp_path / "pb.json"
    res_pb = runner.invoke(app, ["bolao", "rank", str(cap_file), "--game", "us/powerball", "--json-out", str(out_pb)])
    assert res_pb.exit_code == 0, res_pb.stdout
    pb_rows = json.loads(out_pb.read_text(encoding="utf-8"))
    assert [r["bolao_id"] for r in pb_rows] == ["US-PB-1"]


def test_regression_benchmark_overrides_apply_to_non_mega_games(tmp_path: Path):
    out_json = tmp_path / "lf_bench.json"
    res = runner.invoke(
        app,
        [
            "bolao",
            "benchmark",
            "--game",
            "br/lotofacil",
            "--jackpot",
            "200000000",
            "--volume-combos",
            "100000000",
            "--fee",
            "0.10",
            "--no-cross-game",
            "--json-out",
            str(out_json),
        ],
    )
    assert res.exit_code == 0, res.stdout
    payload = json.loads(out_json.read_text(encoding="utf-8"))
    assert payload["profile"]["jackpot_pool_estimate"] == 200_000_000.0
    assert payload["profile"]["estimated_total_bets"] == 100_000_000.0


def test_cli_bolao_capture_passes_auto_crawl_and_auto_rank(monkeypatch, tmp_path: Path):
    import engine.cli.commands.bolao as bolao_cli

    captured_kwargs = {}
    ranked_calls = []

    def fake_capture(**kwargs):
        captured_kwargs.update(kwargs)
        return {
            "output_dir": str(kwargs["output_dir"]),
            "saved_files": [],
            "dom_snapshots_count": 2,
            "stop_reason": "auto_crawl_complete",
            "crawl_stats": {"pages_crawled": 2, "details_opened": 3, "unsafe_skipped": 0},
        }

    monkeypatch.setattr(bolao_cli, "run_assisted_capture", fake_capture)
    monkeypatch.setattr(bolao_cli, "bolao_rank", lambda **kw: ranked_calls.append(kw))

    out_file = tmp_path / "auto.json"
    res = runner.invoke(
        app,
        [
            "bolao", "capture",
            "--game", "mega-da-virada",
            "--out", str(out_file),
            "--auto-crawl",
            "--max-pages", "4",
            "--auto-rank",
        ],
    )
    assert res.exit_code == 0, res.stdout
    assert captured_kwargs["game"] == "mega-da-virada"
    assert captured_kwargs["auto_crawl"] is True
    assert captured_kwargs["max_pages"] == 4
    assert len(ranked_calls) == 1
    assert ranked_calls[0]["paths"] == [str(out_file)]

