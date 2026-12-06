"""
Unit tests for the Internationalization (i18n) Engine.
"""

import string
from pathlib import Path

import pytest
import yaml
from engine.i18n import (
    DEFAULT_LOCALE,
    SUPPORTED_LOCALES,
    get_locale,
    get_weekday_names,
    normalize_locale,
    resolve_locale,
    set_locale,
    t,
)


def test_supported_locales():
    assert SUPPORTED_LOCALES == ("en", "pt_br", "zh_cn", "es", "fr", "de")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("pt-BR", "pt_br"),
        ("pt_br", "pt_br"),
        ("pt-PT", "pt_br"),
        ("PT", "pt_br"),
        ("en", "en"),
        ("en_US", "en"),
        ("en-GB", "en"),
        ("zh-CN", "zh_cn"),
        ("zh", "zh_cn"),
        ("zh_Hans", "zh_cn"),
        ("zh-Hans-CN", "zh_cn"),
        ("es", "es"),
        ("es-MX", "es"),
        ("es_ES", "es"),
        ("fr", "fr"),
        ("fr-CA", "fr"),
        ("fr_FR", "fr"),
        ("de", "de"),
        ("de-AT", "de"),
        ("de_DE", "de"),
        (None, DEFAULT_LOCALE),
        ("", DEFAULT_LOCALE),
        ("   ", DEFAULT_LOCALE),
        ("unknown_lang", DEFAULT_LOCALE),
        ("ja", DEFAULT_LOCALE),
        ("esperanto", DEFAULT_LOCALE),
    ],
)
def test_normalize_locale(raw, expected):
    assert normalize_locale(raw) == expected


def test_resolve_locale_hierarchy(monkeypatch):
    monkeypatch.delenv("P4_LOCALE", raising=False)
    monkeypatch.delenv("LOTTERY_LOCALE", raising=False)
    monkeypatch.delenv("LANG", raising=False)

    # 1. Flag overrides everything
    assert resolve_locale(cli_locale="en", game_id="br/mega-sena") == "en"
    assert resolve_locale(cli_locale="pt_br", game_id="us/powerball") == "pt_br"

    # 2. Config overrides heuristic
    assert resolve_locale(config_locale="en", game_id="br/mega-sena") == "en"

    # 3. Game jurisdiction heuristic
    assert resolve_locale(game_id="br/mega-sena") == "pt_br"
    assert resolve_locale(game_id="br/lotofacil") == "pt_br"
    assert resolve_locale(game_id="us/powerball") == "en"
    assert resolve_locale(game_id="eu/euro-millions") == "en"

    # 4. Fallback default
    assert resolve_locale() == DEFAULT_LOCALE


def test_translation_lookup_and_formatting():
    # English
    en_title = t("suggest.title", locale="en")
    assert en_title == "SUGGESTION ENGINE"

    en_clover = t(
        "suggest.lucky_clover_profile",
        locale="en",
        birth_date="1990-01-01",
        lucky_num=7,
        day="Sunday",
        lucky_days="[7, 16]",
        life_path=3,
    )
    assert "Lucky Clover Profile" in en_clover
    assert "Harmonic Day: Sunday" in en_clover

    # Portuguese
    pt_title = t("suggest.title", locale="pt_br")
    assert pt_title == "MOTOR DE SUGESTÕES"

    pt_clover = t(
        "suggest.lucky_clover_profile",
        locale="pt_br",
        birth_date="1990-01-01",
        lucky_num=7,
        day="Domingo",
        lucky_days="[7, 16]",
        life_path=3,
    )
    assert "Trevo da Sorte" in pt_clover
    assert "Dia Ideal: Domingo" in pt_clover


def test_fallback_behavior():
    # If key doesn't exist, returns key itself
    missing_key = "non.existent.key.xyz"
    assert t(missing_key, locale="pt_br") == missing_key


def test_weekday_names():
    en_short = get_weekday_names(short=True, locale="en")
    assert en_short == ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

    pt_short = get_weekday_names(short=True, locale="pt_br")
    assert pt_short == ["Seg", "Ter", "Qua", "Qui", "Sex", "Sáb", "Dom"]

    en_full = get_weekday_names(short=False, locale="en")
    assert en_full[0] == "Monday"

    pt_full = get_weekday_names(short=False, locale="pt_br")
    assert pt_full[0] == "Segunda-feira"


def test_set_and_get_locale():
    original = get_locale()
    try:
        set_locale("pt_br")
        assert get_locale() == "pt_br"
        assert t("suggest.title") == "MOTOR DE SUGESTÕES"

        set_locale("en")
        assert get_locale() == "en"
        assert t("suggest.title") == "SUGGESTION ENGINE"
    finally:
        set_locale(original)


def test_materialize_and_variations_i18n():
    """Verify materialize, variations, and chamber translations in en and pt_br."""
    # English
    assert "LET THE DRUMS ROLL" in t("materialize.title", locale="en")
    assert "Variation 1 — Celestial" in t("variations.celeste", locale="en")
    assert "Variation 2 — Magnetic Force" in t("variations.magnetica", locale="en")
    assert "Variation 3 — Quantum Force" in t("variations.quantica", locale="en")
    assert "Variation 4 — Overdue Lag" in t("variations.atrasao", locale="en")
    assert "Variation 5 — 4-Force Synthesis" in t("variations.sintese", locale="en")
    assert "Extension #3" in t("variations.extension", locale="en", idx=3)

    # Portuguese
    assert "QUE RUFEM OS TAMBORES" in t("materialize.title", locale="pt_br")
    assert "Variação 1 — Celeste" in t("variations.celeste", locale="pt_br")
    assert "Variação 2 — Força Magnética" in t("variations.magnetica", locale="pt_br")
    assert "Variação 3 — Força Quântica" in t("variations.quantica", locale="pt_br")
    assert "Variação 4 — Atrasão" in t("variations.atrasao", locale="pt_br")
    assert "Variação 5 — Síntese 4 Forças" in t("variations.sintese", locale="pt_br")
    assert "Extensão #3" in t("variations.extension", locale="pt_br", idx=3)


def test_html_materialization_chamber_multilanguage(tmp_path):
    """Verify HTML5 chamber generates valid language tags and localized buttons."""
    from engine.cli.commands.materialize import generate_html_materialization_chamber

    dummy_pacote = [{"modalidade": "mega-sena", "jogos": [[1, 2, 3, 4, 5, 6]], "rotulos": ["Var 1"]}]
    dummy_eph = {
        "target_date": "2026-10-29",
        "target_time": "20:00",
        "lunar_phase_name": "Full Moon",
        "lunar_phase_ratio": 0.62,
        "sun_longitude_deg": 216.5,
        "sun_zodiac_sign": "Scorpio",
        "earth_heliocentric_lon_deg": 36.5,
        "earth_zodiac_sign": "Taurus",
        "earth_orbital_speed_kms": 29.99,
    }

    # EN
    en_file = tmp_path / "chamber_en.html"
    generate_html_materialization_chamber(dummy_pacote, dummy_eph, 12345, out_path=en_file, locale="en")
    en_content = en_file.read_text(encoding="utf-8")
    assert '<html lang="en">' in en_content
    assert "LET THE DRUMS ROLL" in en_content
    assert "Roll Drums" in en_content
    assert "Consecrate & Seal" in en_content
    assert "INHALE (4s)" in en_content

    # PT_BR
    pt_file = tmp_path / "chamber_pt.html"
    generate_html_materialization_chamber(dummy_pacote, dummy_eph, 12345, out_path=pt_file, locale="pt_br")
    pt_content = pt_file.read_text(encoding="utf-8")
    assert '<html lang="pt-BR">' in pt_content
    assert "QUE RUFEM OS TAMBORES" in pt_content
    assert "Rufar Tambores" in pt_content
    assert "Consagrar & Selar" in pt_content
    assert "INSPIRAR (4s)" in pt_content


def test_esoteric_surgical_variations_multilanguage():
    """Verify EsotericPipeline.generate_surgical_variations supports explicit locale."""
    import pandas as pd
    from engine.cli.utils import get_adapter
    from engine.modules.esoteric_pipeline import EsotericPipeline

    adapter = get_adapter("br/mega-sena")
    lo, hi = adapter.rules.number_range
    df = pd.DataFrame({
        "draw_id": list(range(1, 16)),
        "date": [f"2025-10-{15 + i:02d}" for i in range(15)],
        "numbers": [list(range(lo + (i % 5), lo + (i % 5) + 6)) for i in range(15)],
    })

    ep = EsotericPipeline()
    res_en = ep.generate_surgical_variations(df, adapter.rules, target_date="2026-10-29", extra_wheel_tickets=1, locale="en")
    assert any("Variation 1 — Celestial" in v["label"] for v in res_en["variations"])
    assert "Extension #1" in res_en["extensions"][0]["label"]

    res_pt = ep.generate_surgical_variations(df, adapter.rules, target_date="2026-10-29", extra_wheel_tickets=1, locale="pt_br")
    assert any("Variação 1 — Celeste" in v["label"] for v in res_pt["variations"])
    assert "Extensão #1" in res_pt["extensions"][0]["label"]


@pytest.mark.parametrize(
    ("loc", "expected_title", "expected_mon_short", "expected_mon_full"),
    [
        ("zh_cn", "推荐引擎", "周一", "星期一"),
        ("es", "MOTOR DE SUGERENCIAS", "Lun", "Lunes"),
        ("fr", "MOTEUR DE SUGGESTIONS", "Lun", "Lundi"),
        ("de", "EMPFEHLUNGSMOTOR", "Mo", "Montag"),
    ],
)
def test_new_locales_smoke_translations_and_weekdays(
    loc, expected_title, expected_mon_short, expected_mon_full
):
    assert t("suggest.title", locale=loc) == expected_title

    clover = t(
        "suggest.lucky_clover_profile",
        locale=loc,
        birth_date="1990-01-01",
        lucky_num=7,
        day=expected_mon_full,
        lucky_days="[7, 16]",
        life_path=3,
    )
    assert "1990-01-01" in clover
    assert expected_mon_full in clover

    ext = t("variations.extension", locale=loc, idx=4)
    assert "#4" in ext

    short_days = get_weekday_names(short=True, locale=loc)
    full_days = get_weekday_names(short=False, locale=loc)
    assert len(short_days) == 7
    assert len(full_days) == 7
    assert short_days[0] == expected_mon_short
    assert full_days[0] == expected_mon_full


def _flatten_catalog(data, prefix=""):
    """Flatten nested dict into dot-separated key -> leaf value."""
    leaves = {}
    for key, val in data.items():
        full_key = f"{prefix}.{key}" if prefix else str(key)
        if isinstance(val, dict):
            leaves.update(_flatten_catalog(val, full_key))
        else:
            leaves[full_key] = val
    return leaves


def _extract_placeholders(text: str):
    """Extract sorted (field_name, format_spec) pairs using string.Formatter."""
    formatter = string.Formatter()
    return sorted(
        (field_name, format_spec or "")
        for _, field_name, format_spec, _ in formatter.parse(text)
        if field_name is not None
    )


def test_locale_catalogs_parity():
    """Verify every catalog in SUPPORTED_LOCALES matches en.yaml keys, weekdays, and placeholders."""
    locales_dir = Path(__file__).resolve().parent.parent / "engine" / "i18n" / "locales"
    en_path = locales_dir / "en.yaml"
    en_data = yaml.safe_load(en_path.read_text(encoding="utf-8"))
    assert isinstance(en_data, dict)
    en_flat = _flatten_catalog(en_data)
    en_keys = set(en_flat.keys())

    for loc in SUPPORTED_LOCALES:
        loc_path = locales_dir / f"{loc}.yaml"
        assert loc_path.exists(), f"Missing catalog file: {loc_path}"
        loc_data = yaml.safe_load(loc_path.read_text(encoding="utf-8"))
        assert isinstance(loc_data, dict), f"Catalog {loc} did not parse to a dict"

        loc_flat = _flatten_catalog(loc_data)
        loc_keys = set(loc_flat.keys())

        missing = sorted(en_keys - loc_keys)
        extra = sorted(loc_keys - en_keys)
        assert not missing, f"[{loc}] Missing keys compared to en.yaml: {missing}"
        assert not extra, f"[{loc}] Extra keys compared to en.yaml: {extra}"

        for weekday_key in ("weekdays_short", "weekdays_full"):
            days = loc_data.get(weekday_key)
            assert isinstance(days, list) and len(days) == 7, (
                f"[{loc}] {weekday_key} must be a 7-item list, got: {days}"
            )
            assert all(isinstance(d, str) and d.strip() for d in days), (
                f"[{loc}] {weekday_key} must contain non-empty strings: {days}"
            )

        for key in sorted(en_keys):
            en_val = en_flat[key]
            loc_val = loc_flat[key]
            if isinstance(en_val, str):
                assert isinstance(loc_val, str) and loc_val.strip(), (
                    f"[{loc}] Key '{key}' must be a non-empty string"
                )
                en_ph = _extract_placeholders(en_val)
                loc_ph = _extract_placeholders(loc_val)
                assert loc_ph == en_ph, (
                    f"[{loc}] Placeholder mismatch for '{key}': expected {en_ph}, got {loc_ph}"
                )


def test_resolve_locale_p4_locale_env(monkeypatch):
    """Verify P4_LOCALE acts as environment fallback and precedes LOTTERY_LOCALE/LANG."""
    monkeypatch.setenv("P4_LOCALE", "zh-CN")
    monkeypatch.setenv("LOTTERY_LOCALE", "fr")
    monkeypatch.setenv("LANG", "es_ES.UTF-8")
    assert resolve_locale() == "zh_cn"

    monkeypatch.delenv("P4_LOCALE", raising=False)
    assert resolve_locale() == "fr"


def test_cli_root_locale_flag_and_p4_locale_env(monkeypatch):
    """Verify root --locale/-l and P4_LOCALE activate locale before command execution and propagate to subcommands."""
    from typer.testing import CliRunner
    from engine.cli.main import app
    import engine.cli.commands.news as news_mod

    runner = CliRunner()
    original = get_locale()
    observed = {}

    def fake_news(lottery=None, locale=None):
        observed["active"] = get_locale()
        observed["resolved"] = resolve_locale(cli_locale=locale, game_id=lottery or "br/mega-sena")

    monkeypatch.setattr(news_mod, "news", fake_news)
    try:
        monkeypatch.delenv("P4_LOCALE", raising=False)
        monkeypatch.delenv("LOTTERY_LOCALE", raising=False)
        monkeypatch.delenv("LANG", raising=False)

        res = runner.invoke(app, ["--locale", "zh_cn", "news", "br/mega-sena"])
        assert res.exit_code == 0
        assert observed == {"active": "zh_cn", "resolved": "zh_cn"}

        res = runner.invoke(app, ["-l", "es", "news", "br/mega-sena"])
        assert res.exit_code == 0
        assert observed == {"active": "es", "resolved": "es"}

        monkeypatch.setenv("P4_LOCALE", "fr")
        res = runner.invoke(app, ["news", "br/mega-sena"])
        assert res.exit_code == 0
        assert observed == {"active": "fr", "resolved": "fr"}

        # --locale overrides P4_LOCALE
        res = runner.invoke(app, ["--locale", "de", "news", "br/mega-sena"])
        assert res.exit_code == 0
        assert observed == {"active": "de", "resolved": "de"}

        # Invalid locale falls back to DEFAULT_LOCALE ('en')
        monkeypatch.delenv("P4_LOCALE", raising=False)
        res = runner.invoke(app, ["--locale", "invalid_xyz", "news", "br/mega-sena"])
        assert res.exit_code == 0
        assert observed == {"active": DEFAULT_LOCALE, "resolved": DEFAULT_LOCALE}

        # Subcommand --locale overrides root --locale
        res = runner.invoke(app, ["--locale", "zh_cn", "news", "br/mega-sena", "--locale", "pt_br"])
        assert res.exit_code == 0
        assert observed == {"active": "zh_cn", "resolved": "pt_br"}
    finally:
        set_locale(original)
