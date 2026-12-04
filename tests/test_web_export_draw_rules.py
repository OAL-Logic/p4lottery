"""Tests for `web/scripts/export-draw-rules.py` (DrawRulesV1 build-time generator)."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "web" / "scripts" / "export-draw-rules.py"
COMMITTED = ROOT / "web" / "public" / "data" / "rules"


def _load():
    spec = importlib.util.spec_from_file_location("export_draw_rules_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def mod():
    return _load()


@pytest.fixture()
def exported(mod, tmp_path: Path) -> Path:
    mod.export_rules(tmp_path)
    return tmp_path / "rules"


def _rules(d: Path, name: str) -> dict:
    return json.loads((d / f"{name}.json").read_text(encoding="utf-8"))


def test_writes_ten_files_and_index(mod, exported: Path) -> None:
    files = sorted(p.name for p in exported.glob("*.json") if p.name != "index.json")
    assert len(files) == 10
    assert files == sorted(f"{s.replace('/', '-', 1)}.json" for s in mod.LAUNCH_SLUGS)
    assert _rules(exported, "index")["slugs"] == mod.LAUNCH_SLUGS


def test_output_equals_committed_files(exported: Path) -> None:
    committed = sorted(p.name for p in COMMITTED.glob("*.json"))
    assert sorted(p.name for p in exported.glob("*.json")) == committed
    for name in committed:
        assert (exported / name).read_bytes() == (COMMITTED / name).read_bytes(), name


def test_lotomania_zero_indexed(exported: Path) -> None:
    main = _rules(exported, "br-lotomania")["mainPool"]
    assert main == {"min": 0, "max": 99, "drawCount": 20, "minPick": 50, "maxPick": 50, "zeroPad": 2}


def test_powerball_bonus_pool(exported: Path) -> None:
    r = _rules(exported, "us-powerball")
    assert (r["mainPool"]["min"], r["mainPool"]["max"], r["mainPool"]["drawCount"]) == (1, 69, 5)
    assert len(r["bonusPools"]) == 1
    b = r["bonusPools"][0]
    assert (b["min"], b["max"], b["drawCount"]) == (1, 26, 1)


def test_dupla_sena_two_draws(exported: Path) -> None:
    assert _rules(exported, "br-dupla-sena")["drawsPerEvent"] == 2


def test_dia_de_sorte_month_pool(exported: Path) -> None:
    cats = _rules(exported, "br-dia-de-sorte")["categoricalPools"]
    assert len(cats) == 1 and cats[0]["id"] == "month"
    assert [v["code"] for v in cats[0]["values"]] == list(range(1, 13))


def test_lotofacil_high_density(exported: Path) -> None:
    r = _rules(exported, "br-lotofacil")
    assert (r["mainPool"]["max"], r["mainPool"]["drawCount"], r["density"]) == (25, 15, "high")


def test_unknown_slug_exits_with_its_name(mod, tmp_path: Path) -> None:
    with pytest.raises(SystemExit) as exc:
        mod.export_rules(tmp_path, ["xx/nope"])
    assert "xx/nope" in str(exc.value)


def test_script_entry_point(tmp_path: Path) -> None:
    subprocess.run([sys.executable, str(SCRIPT), "--out", str(tmp_path)], check=True, capture_output=True)
    rules = tmp_path / "rules"
    assert len([p for p in rules.glob("*.json") if p.name != "index.json"]) == 10
    assert (rules / "index.json").is_file()
