"""
Internationalization (i18n) Engine 🌐
====================================
Lightweight, dictionary-driven internationalization framework for universal lottery terminology,
CLI output formatting, desktop localization, and report generation.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List, Optional, overload
import yaml

from engine._paths import PROJECT_ROOT

DEFAULT_LOCALE = "en"
SUPPORTED_LOCALES = ("en", "pt_br", "zh_cn", "es", "fr", "de")

_LOCALE_PREFIX_MAP = (
    ("pt", "pt_br"),
    ("zh", "zh_cn"),
    ("es", "es"),
    ("fr", "fr"),
    ("de", "de"),
    ("en", "en"),
)

_current_locale: str = DEFAULT_LOCALE
_catalogs: Dict[str, Dict[str, Any]] = {}
_BUNDLED_LOCALES_DIR = PROJECT_ROOT / "engine" / "i18n" / "locales"
_LOCALES_DIR = _BUNDLED_LOCALES_DIR if _BUNDLED_LOCALES_DIR.exists() else Path(__file__).parent / "locales"


@overload
def normalize_locale(locale: Optional[str]) -> str: ...
@overload
def normalize_locale(locale: Optional[str], default: Optional[str]) -> Optional[str]: ...
def normalize_locale(locale: Optional[str], default: Optional[str] = DEFAULT_LOCALE) -> Optional[str]:
    """Normalizes language/locale strings (e.g. 'pt-BR', 'zh-CN', 'es-MX' -> 'pt_br', 'zh_cn', 'es').

    This is the single normalization path for ``--locale``, ``P4_LOCALE`` and config values.
    The function matches the language prefix, so 'pt-PT' returns 'pt_br'.

    Traditional Chinese tags ('zh-TW', 'zh-HK', 'zh_Hant') use the Simplified Chinese catalog
    and return 'zh_cn'. The engine has no Traditional Chinese catalog.

    An empty or unsupported tag (for example 'ja') returns ``default``, which is 'en' unless
    the caller passes another value. Pass ``default=None`` to detect an unsupported tag.
    """
    if not locale:
        return default
    clean = locale.lower().strip().replace("-", "_")
    if not clean:
        return default
    for prefix, canonical in _LOCALE_PREFIX_MAP:
        if clean == prefix or clean.startswith(f"{prefix}_"):
            return canonical
    return clean if clean in SUPPORTED_LOCALES else default


def _load_catalog(locale: str) -> Dict[str, Any]:
    """Loads and caches the translation dictionary for a specific locale."""
    norm = normalize_locale(locale)
    if norm in _catalogs:
        return _catalogs[norm]

    yaml_file = _LOCALES_DIR / f"{norm}.yaml"
    if not yaml_file.exists():
        if norm != DEFAULT_LOCALE:
            return _load_catalog(DEFAULT_LOCALE)
        return {}

    try:
        with open(yaml_file, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
            _catalogs[norm] = data
            return data
    except Exception as exc:
        import logging
        logging.getLogger(__name__).warning("Failed to load translation catalog '%s': %s", yaml_file, exc)
        return {}


def set_locale(locale: str) -> str:
    """Sets the active global locale for this session."""
    global _current_locale
    _current_locale = normalize_locale(locale)
    return _current_locale


def get_locale() -> str:
    """Gets the currently active locale."""
    return _current_locale


_cli_locale_override: Optional[str] = None


def set_cli_locale_override(locale: Optional[str]) -> None:
    """Set or clear the root CLI `--locale` / `P4_LOCALE` override for the active invocation."""
    global _cli_locale_override
    _cli_locale_override = normalize_locale(locale) if locale else None


def resolve_locale(
    cli_locale: Optional[str] = None,
    game_id: Optional[str] = None,
    config_locale: Optional[str] = None,
) -> str:
    """
    Resolves the appropriate locale using the priority hierarchy:
    1. Explicit CLI argument (--locale / -l, including root CLI --locale)
    2. User configuration file (config.yaml / personal.local.yaml)
    3. P4_LOCALE environment variable (normalized like --locale; an unsupported tag is skipped)
    4. Game jurisdiction heuristic (e.g. 'br/*' lotteries default to 'pt_br', others to 'en')
    5. Environment variable fallback (LOTTERY_LOCALE or LANG)
    6. Default fallback ('en')
    """
    effective_cli_locale = cli_locale or _cli_locale_override
    if effective_cli_locale:
        return normalize_locale(effective_cli_locale)

    if config_locale:
        return normalize_locale(config_locale)

    p4_locale = normalize_locale(os.environ.get("P4_LOCALE"), default=None)
    if p4_locale:
        return p4_locale

    if game_id:
        gid = game_id.lower().strip()
        if gid.startswith("br/") or gid.startswith("br-"):
            return "pt_br"
        try:
            from engine.adapters.registry import registry
            game = registry.get_game(game_id)
            if game and (game.country.lower() == "br" or game.currency.upper() == "BRL"):
                return "pt_br"
        except Exception:
            pass

    env_loc = os.environ.get("LOTTERY_LOCALE") or os.environ.get("LANG")
    if env_loc:
        norm_env = normalize_locale(env_loc.split(".")[0])
        if norm_env in SUPPORTED_LOCALES:
            return norm_env

    return DEFAULT_LOCALE


def t(key: str, locale: Optional[str] = None, **kwargs: Any) -> Any:
    """
    Translates a dot-notated key with optional formatting arguments.
    Falls back gracefully from target locale -> 'en' -> key itself.
    """
    active_loc = normalize_locale(locale or _current_locale)
    catalog = _load_catalog(active_loc)

    parts = key.split(".")
    val: Any = catalog
    found = True
    for p in parts:
        if isinstance(val, dict) and p in val:
            val = val[p]
        else:
            found = False
            break

    # Fallback to English if not found in active locale
    if not found and active_loc != DEFAULT_LOCALE:
        en_catalog = _load_catalog(DEFAULT_LOCALE)
        val = en_catalog
        found = True
        for p in parts:
            if isinstance(val, dict) and p in val:
                val = val[p]
            else:
                found = False
                break

    if not found:
        return key

    if isinstance(val, str) and kwargs:
        try:
            return val.format(**kwargs)
        except (KeyError, ValueError, IndexError):
            return val

    return val


def get_weekday_names(short: bool = True, locale: Optional[str] = None) -> List[str]:
    """Returns a list of 7 weekday names (Monday to Sunday) for the given locale."""
    key = "weekdays_short" if short else "weekdays_full"
    res = t(key, locale=locale)
    if isinstance(res, list) and len(res) == 7:
        return res
    return ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"] if short else [
        "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"
    ]
