"""Assisted, passive Caixa Bolão capture, DOM detail extractor, and payload loader.

This module implements human-in-the-loop capture and normalization for Caixa
Econômica Federal Bolão listings on SILCE-Web (`loteriasonline.caixa.gov.br`).

Strict policy safeguards:
- Visible browser only (`headless=False`) with a persistent local profile
  (default `.scratch/browser_session`). The user logs in manually.
- Never bypass credentials, solve CAPTCHAs, decrypt AES request/response
  payloads, replay stolen session tokens, or click cart/purchase buttons.
- Passive capture only: record read-only `boloes/` JSON responses received by
  the browser and optionally snapshot visible read-only detail modal DOM text.
- Strict endpoint denylist: never persist bodies from `usuarios/`, `favorita`,
  `carrinho`, `compra`, `pagamento`, `login`, `auth`, or `token`.
- Strict recursive PII redaction (`redact_pii`) before writing any file to disk.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import time
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable, Optional, Sequence
from urllib.parse import parse_qs, urlsplit


# ---------------------------------------------------------------------------
# Constants & Canonical Game Mapping
# ---------------------------------------------------------------------------

BOLAO_BASE_URL = "https://www.loteriasonline.caixa.gov.br/silce-web/#/bolao-caixa"
DEFAULT_PROFILE_DIR = ".scratch/browser_session"
REDACTED_PII = "[REDACTED PII]"

BOLAO_GAME_URLS: dict[str, str] = {
    "all": BOLAO_BASE_URL,
    "mega-da-virada": "https://www.loteriasonline.caixa.gov.br/silce-web/#/mega-sena/especial",
    "mega-sena": "https://www.loteriasonline.caixa.gov.br/silce-web/#/mega-sena",
    "lotofacil": "https://www.loteriasonline.caixa.gov.br/silce-web/#/lotofacil",
    "quina": "https://www.loteriasonline.caixa.gov.br/silce-web/#/quina",
    "dupla-sena": "https://www.loteriasonline.caixa.gov.br/silce-web/#/dupla-sena",
    "dia-de-sorte": "https://www.loteriasonline.caixa.gov.br/silce-web/#/dia-de-sorte",
    "lotomania": "https://www.loteriasonline.caixa.gov.br/silce-web/#/lotomania",
    "mais-milionaria": "https://www.loteriasonline.caixa.gov.br/silce-web/#/mais-milionaria",
    "timemania": "https://www.loteriasonline.caixa.gov.br/silce-web/#/timemania",
    "loteca": "https://www.loteriasonline.caixa.gov.br/silce-web/#/loteca",
}

CAIXA_MODALIDADE_TO_GAME_ID: dict[str, str] = {
    # Mega-Sena / Mega da Virada
    "MEGA_SENA": "br/mega-sena",
    "MEGASENA": "br/mega-sena",
    "MEGA-SENA": "br/mega-sena",
    "MEGA": "br/mega-sena",
    "MEGA_DA_VIRADA": "br/mega-sena",
    "MEGA-DA-VIRADA": "br/mega-sena",
    "MEGADAVIRADA": "br/mega-sena",
    "MEGA_SENA_ESPECIAL": "br/mega-sena",
    "MEGA-SENA-ESPECIAL": "br/mega-sena",
    "BR/MEGA-SENA": "br/mega-sena",
    # Lotofácil
    "LOTOFACIL": "br/lotofacil",
    "LOTO_FACIL": "br/lotofacil",
    "LOTOFACIL_DA_INDEPENDENCIA": "br/lotofacil",
    "LOTOFACIL-DA-INDEPENDENCIA": "br/lotofacil",
    "LOTOFACIL_ESPECIAL": "br/lotofacil",
    "BR/LOTOFACIL": "br/lotofacil",
    # Quina
    "QUINA": "br/quina",
    "QUINA_DE_SAO_JOAO": "br/quina",
    "QUINA-DE-SAO-JOAO": "br/quina",
    "QUINA_ESPECIAL": "br/quina",
    "BR/QUINA": "br/quina",
    # Dupla Sena
    "DUPLA_SENA": "br/dupla-sena",
    "DUPLASENA": "br/dupla-sena",
    "DUPLA-SENA": "br/dupla-sena",
    "DUPLA_DE_PASCOA": "br/dupla-sena",
    "DUPLA-DE-PASCOA": "br/dupla-sena",
    "DUPLA_SENA_ESPECIAL": "br/dupla-sena",
    "BR/DUPLA-SENA": "br/dupla-sena",
    # Dia de Sorte
    "DIA_DE_SORTE": "br/dia-de-sorte",
    "DIADESORTE": "br/dia-de-sorte",
    "DIA-DE-SORTE": "br/dia-de-sorte",
    "BR/DIA-DE-SORTE": "br/dia-de-sorte",
    # Lotomania
    "LOTOMANIA": "br/lotomania",
    "LOTO_MANIA": "br/lotomania",
    "BR/LOTOMANIA": "br/lotomania",
    # +Milionária
    "MAIS_MILIONARIA": "br/mais-milionaria",
    "MAISMILIONARIA": "br/mais-milionaria",
    "MAIS-MILIONARIA": "br/mais-milionaria",
    "+MILIONARIA": "br/mais-milionaria",
    "MILIONARIA": "br/mais-milionaria",
    "BR/MAIS-MILIONARIA": "br/mais-milionaria",
    # Timemania
    "TIMEMANIA": "br/timemania",
    "TIME_MANIA": "br/timemania",
    "BR/TIMEMANIA": "br/timemania",
    # Loteca
    "LOTECA": "br/loteca",
    "BR/LOTECA": "br/loteca",
    # Super Sete
    "SUPER_SETE": "br/super-sete",
    "SUPERSETE": "br/super-sete",
    "SUPER-SETE": "br/super-sete",
    "BR/SUPER-SETE": "br/super-sete",
}

_COMPACT_MODALIDADE_MAP: dict[str, str] = {
    re.sub(r"[^A-Z0-9]+", "", k.replace("+", "MAIS")): v
    for k, v in CAIXA_MODALIDADE_TO_GAME_ID.items()
}


@dataclass(frozen=True)
class _GameSpec:
    game_id: str
    name: str
    pool_size: int
    range_min: int
    base_pick: int
    drawn_count: int
    base_price: float
    draws_per_ticket: int = 1
    bonus_pool: int = 0
    bonus_base: int = 0
    categorical: bool = False

    @property
    def number_range(self) -> tuple[int, int]:
        return (self.range_min, self.range_min + self.pool_size - 1)


# Fallback Caixa game rules (overlaid from engine.adapters.registry when present).
_FALLBACK_GAME_SPECS: dict[str, _GameSpec] = {
    "br/mega-sena": _GameSpec("br/mega-sena", "Mega-Sena", 60, 1, 6, 6, 6.00),
    "br/lotofacil": _GameSpec("br/lotofacil", "Lotofácil", 25, 1, 15, 15, 3.50),
    "br/quina": _GameSpec("br/quina", "Quina", 80, 1, 5, 5, 3.00),
    "br/dupla-sena": _GameSpec("br/dupla-sena", "Dupla Sena", 50, 1, 6, 6, 3.00, draws_per_ticket=2),
    "br/dia-de-sorte": _GameSpec("br/dia-de-sorte", "Dia de Sorte", 31, 1, 7, 7, 2.50),
    "br/lotomania": _GameSpec("br/lotomania", "Lotomania", 100, 0, 50, 20, 3.00),
    "br/mais-milionaria": _GameSpec(
        "br/mais-milionaria", "+Milionária", 50, 1, 6, 6, 6.00, bonus_pool=6, bonus_base=2
    ),
    "br/timemania": _GameSpec("br/timemania", "Timemania", 80, 1, 10, 7, 3.50),
    "br/loteca": _GameSpec("br/loteca", "Loteca", 3, 1, 14, 14, 2.00, categorical=True),
    "br/super-sete": _GameSpec("br/super-sete", "Super Sete", 10, 0, 7, 7, 3.00, categorical=True),
}


def _strip_accents_upper(value: Any) -> str:
    raw = unicodedata.normalize("NFKD", str(value or ""))
    ascii_only = "".join(ch for ch in raw if not unicodedata.combining(ch))
    return " ".join(ascii_only.upper().split())


def normalize_game_id(modalidade: Any) -> Optional[str]:
    """Map a Caixa modality string or alias to its canonical registry game ID."""
    if modalidade is None:
        return None
    if isinstance(modalidade, dict):
        modalidade = (
            modalidade.get("nome")
            or modalidade.get("sigla")
            or modalidade.get("descricao")
            or modalidade.get("codigo")
            or modalidade.get("id")
        )
        if modalidade is None:
            return None

    text = _strip_accents_upper(modalidade)
    if not text:
        return None

    if text in CAIXA_MODALIDADE_TO_GAME_ID:
        return CAIXA_MODALIDADE_TO_GAME_ID[text]

    normalized = text.replace("+", "MAIS_")
    normalized = re.sub(r"[^A-Z0-9]+", "_", normalized).strip("_")
    if normalized in CAIXA_MODALIDADE_TO_GAME_ID:
        return CAIXA_MODALIDADE_TO_GAME_ID[normalized]

    compact = normalized.replace("_", "")
    if compact.startswith("BR") and compact[2:] in _COMPACT_MODALIDADE_MAP:
        return _COMPACT_MODALIDADE_MAP[compact[2:]]
    return _COMPACT_MODALIDADE_MAP.get(compact)


def _resolve_game_spec(game: str) -> _GameSpec:
    """Resolve game rules from the global registry with Caixa fallback overrides."""
    game_id = normalize_game_id(game) or "br/mega-sena"
    fallback = _FALLBACK_GAME_SPECS.get(game_id, _FALLBACK_GAME_SPECS["br/mega-sena"])
    try:
        from engine.adapters.registry import registry

        gdef = registry.get_game(game_id)
        if gdef is not None:
            bonus_pool = gdef.bonus_pool or 0 if gdef.bonus_required_for_jackpot else 0
            bonus_base = gdef.bonus_count if gdef.bonus_required_for_jackpot else 0
            return _GameSpec(
                game_id=gdef.id,
                name=gdef.name,
                pool_size=gdef.pool_size,
                range_min=gdef.number_range_min,
                base_pick=gdef.pick_count,
                drawn_count=fallback.drawn_count if fallback.drawn_count != fallback.base_pick else gdef.pick_count,
                base_price=float(gdef.ticket_price or fallback.base_price),
                draws_per_ticket=fallback.draws_per_ticket,
                bonus_pool=bonus_pool or fallback.bonus_pool,
                bonus_base=bonus_base or fallback.bonus_base,
                categorical=fallback.categorical,
            )
    except Exception:
        pass
    return fallback


# ---------------------------------------------------------------------------
# URL Decoding, Endpoint Policy & PII Redaction
# ---------------------------------------------------------------------------

SILCE_REST_MARKER = "/silce-servico-rest/rest/v1/"
SILCE_GATEWAY_RE = re.compile(r"/(?:publico|logado)/(.+)$")

DENYLISTED_ENDPOINT_SUBSTRINGS: tuple[str, ...] = (
    "usuarios/",
    "usuario",
    "favorita",
    "carrinho",
    "compra",
    "pagamento",
    "login",
    "auth",
    "token",
    "senha",
    "cpf",
    "perfil",
    "cadastro",
    "salvar",
    "incluir",
    "excluir",
    "remover",
    "adicionar",
    "reservar",
    "pagar",
    "finalizar",
)

ALLOWED_BOLAO_ENDPOINT_PREFIXES: tuple[str, ...] = (
    "recuperar-boloes-disponiveis",
    "recuperar-bolao",
    "detalhar-bolao",
    "detalhar",
    "detalhe",
    "consultar",
    "aposta",
    "cota",
    "dezena",
    "listar",
    "buscar",
    "pesquisar",
    "obter",
)

BOLAO_DIAGNOSTIC_RE = re.compile(
    r"bolao|boloes|cota|detalh|aposta|dezena|volante",
    re.IGNORECASE,
)

# Recursive PII key matchers (substring terms + token-bounded short terms rg/cep).
PII_KEY_SUBSTRING_RE = re.compile(
    r"cpf|e-?mail|telefone|celular|nome_?usuario|nome_?apostador|"
    r"usuario|token|authorization|cookie|endere[cç]o|senha|password|"
    r"nascimento|birth",
    re.IGNORECASE,
)
PII_KEY_TOKEN_RE = re.compile(
    r"(?:^|[^a-z0-9])(?:rg|cep)(?:$|[^a-z0-9])",
    re.IGNORECASE,
)

# Inline PII sanitizer for unstructured DOM text snapshots.
_INLINE_CPF_RE = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
_INLINE_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")


def _try_b64_ascii(segment: str) -> Optional[str]:
    if not segment:
        return None
    padded = segment + "=" * (-len(segment) % 4)
    try:
        decoded = base64.b64decode(padded, validate=True).decode("ascii")
    except Exception:
        return None
    if not decoded or not all(32 <= ord(ch) < 127 for ch in decoded):
        return None
    return decoded


def decode_silce_endpoint(url: str) -> Optional[str]:
    """Decode a SILCE-Web REST or BFF gateway URL into its normalized app path.

    Supports both:
    - Legacy base64 REST URLs: `.../silce-servico-rest/rest/v1/<base64>/`
      (handles embedded `/` characters and missing `=` padding).
    - Cloud BFF / gateway URLs: `.../(publico|logado)/<path>`.

    Query strings and URL fragments are stripped cleanly. Returns `None` for
    non-SILCE URLs.
    """
    if not url or not isinstance(url, str):
        return None

    clean = url.split("#", 1)[0].split("?", 1)[0].strip()
    if not clean:
        return None

    if SILCE_REST_MARKER in clean:
        raw_seg = clean.split(SILCE_REST_MARKER, 1)[1]
        candidates: list[str] = []
        stripped = raw_seg.rstrip("/")
        if stripped:
            candidates.append(stripped)
        if raw_seg.endswith("/") and len(raw_seg) > 1:
            one_less = raw_seg[:-1]
            if one_less not in candidates:
                candidates.append(one_less)
        if raw_seg and raw_seg not in candidates:
            candidates.append(raw_seg)

        for seg in candidates:
            decoded = _try_b64_ascii(seg)
            if decoded is not None:
                path = decoded.split("#", 1)[0].split("?", 1)[0].strip("/")
                return path or None
        return None

    match = SILCE_GATEWAY_RE.search(clean)
    if match:
        path = match.group(1).strip("/")
        return path or None

    return None


def is_allowed_bolao_endpoint(endpoint: str) -> bool:
    """Return True only for read-only bolão listing/detail endpoints under `boloes/`.

    Strictly rejects any endpoint containing denylisted substrings (`favorita`,
    `usuario`, `carrinho`, `compra`, `pagamento`, `auth`, `token`, `login`, etc.).
    """
    if not endpoint or not isinstance(endpoint, str):
        return False

    ep = endpoint.split("#", 1)[0].split("?", 1)[0].strip().lower().strip("/")
    if not ep:
        return False

    for denied in DENYLISTED_ENDPOINT_SUBSTRINGS:
        if denied in ep:
            return False

    if not ep.startswith("boloes/"):
        return False

    subpath = ep[len("boloes/"):]
    return any(subpath.startswith(prefix) for prefix in ALLOWED_BOLAO_ENDPOINT_PREFIXES)


def _is_denylisted_endpoint(endpoint_or_url: str) -> bool:
    low = (endpoint_or_url or "").lower()
    return any(denied in low for denied in DENYLISTED_ENDPOINT_SUBSTRINGS)


def _is_pii_key(key: Any) -> bool:
    raw = str(key)
    ascii_key = unicodedata.normalize("NFKD", raw).encode("ascii", "ignore").decode("ascii")
    snake = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", ascii_key)
    return bool(
        PII_KEY_SUBSTRING_RE.search(ascii_key)
        or PII_KEY_SUBSTRING_RE.search(snake)
        or PII_KEY_TOKEN_RE.search(snake)
    )


def redact_pii(obj: Any, *, _inside_pii: bool = False) -> Any:
    """Recursively replace values of identity/credential keys with `[REDACTED PII]`."""
    if isinstance(obj, dict):
        result: dict[str, Any] = {}
        for k, v in obj.items():
            key_is_pii = _inside_pii or _is_pii_key(k)
            if isinstance(v, (dict, list, tuple)):
                result[k] = redact_pii(v, _inside_pii=key_is_pii)
            elif key_is_pii:
                result[k] = REDACTED_PII
            else:
                result[k] = v
        return result

    if isinstance(obj, list):
        return [
            redact_pii(item, _inside_pii=_inside_pii)
            if isinstance(item, (dict, list, tuple))
            else (REDACTED_PII if _inside_pii else item)
            for item in obj
        ]

    if isinstance(obj, tuple):
        return tuple(
            redact_pii(item, _inside_pii=_inside_pii)
            if isinstance(item, (dict, list, tuple))
            else (REDACTED_PII if _inside_pii else item)
            for item in obj
        )

    return REDACTED_PII if _inside_pii else obj


def _sanitize_dom_text(text: str) -> str:
    """Redact obvious inline CPF or email patterns from unstructured DOM text."""
    cleaned = _INLINE_CPF_RE.sub(REDACTED_PII, text or "")
    cleaned = _INLINE_EMAIL_RE.sub(REDACTED_PII, cleaned)
    return cleaned


# ---------------------------------------------------------------------------
# Passive Read-Only DOM Detail Extractor & Text Parser
# ---------------------------------------------------------------------------

def extract_visible_bolao_details_js() -> str:
    """Return a read-only JS function that snapshots visible bolão detail modals.

    The script inspects the live DOM without clicking, focusing, or mutating any
    page element.
    """
    return r"""
    () => {
        const selectors = [
            '.modal.in',
            '.modal.show',
            '.modal[style*="display: block"]',
            '.modal[style*="display:block"]',
            '[role="dialog"]',
            '.modal-dialog',
            '.detalhe-bolao',
            '.detalhes-bolao',
            '[class*="detalhe"][class*="bolao"]',
            '[class*="modal-bolao"]',
            '[id*="detalheBolao"]',
            '[id*="modalBolao"]'
        ];

        const isVisible = (el) => {
            if (!el) return false;
            const style = window.getComputedStyle(el);
            if (!style || style.display === 'none' || style.visibility === 'hidden' || style.opacity === '0') {
                return false;
            }
            const rect = el.getBoundingClientRect();
            return rect.width > 40 && rect.height > 40;
        };

        const seen = new Set();
        const containers = [];
        for (const sel of selectors) {
            for (const el of document.querySelectorAll(sel)) {
                if (!seen.has(el) && isVisible(el)) {
                    seen.add(el);
                    containers.push(el);
                }
            }
        }

        // Keep innermost/relevant containers that mention bolão, aposta, dezena, or cota.
        const snapshots = [];
        for (const box of containers) {
            const rawText = (box.innerText || '').trim();
            if (!rawText || rawText.length < 20) continue;
            const low = rawText.toLowerCase();
            const relevant = (
                low.includes('bolão') || low.includes('bolao') ||
                low.includes('aposta') || low.includes('dezena') ||
                low.includes('número') || low.includes('numero') ||
                low.includes('cota')
            );
            if (!relevant) continue;

            const headerEl = box.querySelector('h1, h2, h3, h4, .modal-title, .modal-header');
            const headerText = headerEl ? (headerEl.innerText || '').trim() : '';

            const bolaoIdMatch =
                rawText.match(/(?:c[óo]d(?:igo)?\.?\s*(?:do\s*)?bol[ãa]o|bol[ãa]o\s*n[º°]?\.?|id\s*bol[ãa]o)\s*[:#\-]?\s*([A-Za-z0-9\-_\/]{2,32})/i);
            const dataId =
                box.getAttribute('data-codigo-bolao') ||
                box.getAttribute('data-id-bolao') ||
                box.getAttribute('data-bolao-id');
            const bolaoId = (dataId || (bolaoIdMatch ? bolaoIdMatch[1] : '')).trim() || null;

            const concursoMatch = rawText.match(/concurso\s*(?:n[º°]?\.?)?\s*[:\-]?\s*(\d{1,6})/i);
            const concurso = concursoMatch ? parseInt(concursoMatch[1], 10) : null;

            const lotericaMatch = rawText.match(/lot[ée]rica\s*[:\-]?\s*([^\n\r]{2,80})/i);
            const loterica = lotericaMatch ? lotericaMatch[1].trim() : null;

            const rowSelectors = [
                '[ng-repeat*="aposta"]',
                '[ng-repeat*="jogo"]',
                '[ng-repeat*="dezena"]',
                '.aposta',
                '.jogo',
                '.linha-dezenas',
                '.dezenas',
                'tbody tr',
                'ul li'
            ];
            const numberGroups = [];
            const rowSeen = new Set();
            for (const rsel of rowSelectors) {
                for (const row of box.querySelectorAll(rsel)) {
                    if (rowSeen.has(row) || !isVisible(row)) continue;
                    rowSeen.add(row);
                    const balls = Array.from(
                        row.querySelectorAll('.dezena, .bola, .numero, .num, span, td, li')
                    )
                        .map(el => (el.innerText || '').trim())
                        .filter(t => /^\d{1,2}$/.test(t))
                        .map(t => parseInt(t, 10));
                    if (balls.length >= 5 && balls.length <= 60) {
                        const uniq = Array.from(new Set(balls)).sort((a, b) => a - b);
                        if (uniq.length >= 5) {
                            numberGroups.push(uniq);
                        }
                    }
                }
            }

            snapshots.push({
                bolao_id: bolaoId,
                concurso: concurso,
                loterica: loterica,
                header_text: headerText.slice(0, 300),
                raw_text: rawText.slice(0, 20000),
                number_groups: numberGroups,
                url_hash: (window.location.hash || '').split('?')[0],
                captured_at: new Date().toISOString()
            });
        }
        return snapshots;
    }
    """


_BET_PREFIX_RE = re.compile(
    r"^\s*(?:(?:aposta|jogo|bilhete|volante|combina[cç][aã]o)\s*(?:n[º°]?\.?|#)?\s*\d*\s*[:\-\)\.]\s*"
    r"|\d{1,2}\s*[\)\.]\s+)",
    re.IGNORECASE,
)
_BET_HEADER_ONLY_RE = re.compile(
    r"^\s*(?:aposta|jogo|bilhete|volante|combina[cç][aã]o)\s*(?:n[º°]?\.?|#)?\s*\d+\s*[:\-]?\s*$",
    re.IGNORECASE,
)
_TREVOS_SUFFIX_RE = re.compile(r"(?:\||-|,)?\s*trevos?\s*[:\-].*$", re.IGNORECASE)
_INLINE_LABEL_RE = re.compile(r"^\s*(?:dezenas|n[úu]meros)\s*[:\-]\s*", re.IGNORECASE)
_METADATA_LINE_RE = re.compile(
    r"R\$|\b\d{1,2}/\d{1,2}/\d{2,4}\b|\b\d{1,2}:\d{2}\b|\d+\s*%|"
    r"\b(?:concurso|sorteio|valor|tarifa|cotas?|lot[ée]rica|munic[íi]pio|"
    r"dispon[íi]ve(?:l|is)|teimosinha|pr[êe]mio|c[óo]digo|p[áa]gina|total|"
    r"bol[ãa]o|apostas?\s+de|jogos?\s+de)\b",
    re.IGNORECASE,
)
_PURE_NUMBERS_LINE_RE = re.compile(r"^[\s\d,\-\u2013\u2014;|•·\[\]\(\)]+$")


def parse_dom_detail_text(
    text: str,
    number_range: tuple[int, int] = (1, 60),
    min_pick: int = 6,
) -> list[list[int]]:
    """Parse visible bet lines from Caixa Bolão detail modal text.

    Extracts sorted unique integer lists per bet while ignoring dates, prices,
    times, percentages, contest numbers, quota counts, and bet index prefixes.
    """
    if not text or not isinstance(text, str):
        return []

    lo, hi = number_range
    max_digits = max(2, len(str(hi)))
    bets: list[list[int]] = []
    vertical_buf: list[int] = []

    def _flush_vertical() -> None:
        if len(vertical_buf) >= min_pick:
            uniq = sorted(set(vertical_buf))
            if len(uniq) >= min_pick:
                bets.append(uniq)
        vertical_buf.clear()

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            _flush_vertical()
            continue

        # Standalone bet header (e.g. "Aposta 1") separates vertical ball blocks.
        if _BET_HEADER_ONLY_RE.match(line):
            _flush_vertical()
            continue

        had_bet_prefix = False
        prefix_match = _BET_PREFIX_RE.match(line)
        if prefix_match:
            had_bet_prefix = True
            line = line[prefix_match.end():].strip()

        line = _INLINE_LABEL_RE.sub("", line).strip()
        line = _TREVOS_SUFFIX_RE.sub("", line).strip()
        if not line:
            _flush_vertical()
            continue

        # Reject metadata lines (prices, dates, times, contest, quota counts).
        if not had_bet_prefix and _METADATA_LINE_RE.search(line):
            _flush_vertical()
            continue
        if had_bet_prefix and (
            "R$" in line
            or re.search(r"\b\d{1,2}/\d{1,2}/\d{2,4}\b", line)
            or re.search(r"\b\d{1,2}:\d{2}\b", line)
            or "%" in line
        ):
            _flush_vertical()
            continue

        # Require the remaining bet text to contain only numbers and standard separators.
        if not _PURE_NUMBERS_LINE_RE.match(line):
            _flush_vertical()
            continue

        # Guard against decimal prices (e.g. "405,40") without R$ prefix.
        if re.search(r"\d,\d{2}\b", line) and len(re.findall(r"\d+", line)) < min_pick:
            _flush_vertical()
            continue

        tokens = re.findall(r"\d+", line)
        if not tokens:
            _flush_vertical()
            continue

        if any(len(tok) > max_digits for tok in tokens):
            _flush_vertical()
            continue

        nums = [int(tok) for tok in tokens]
        if not all(lo <= n <= hi for n in nums):
            _flush_vertical()
            continue

        # Single ball per line (e.g. grid divs rendered vertically).
        if len(nums) == 1 and not had_bet_prefix:
            vertical_buf.append(nums[0])
            continue

        _flush_vertical()
        uniq = sorted(set(nums))
        if len(uniq) >= min_pick:
            bets.append(uniq)

    _flush_vertical()
    return bets


_UNSAFE_CLICK_RE = re.compile(
    r"(comprar|compra|carrinho|apostar|pagar|pagamento|finalizar|confirmar|checkout|entrar|login|senha|pix|cart[aã]o)",
    re.IGNORECASE,
)


def _is_safe_readonly_button(text: str, attrs: str = "") -> bool:
    """Return True only when a UI control's label and attributes carry zero buy/cart/login actions."""
    combined = f"{text or ''} {attrs or ''}".strip()
    if not combined:
        return False
    return _UNSAFE_CLICK_RE.search(combined) is None


def _auto_crawl_bolao_pages(
    page: Any,
    poll_dom_fn: Any,
    stop_file: Path,
    deadline: float,
    max_pages: int = 10,
    click_delay_ms: int = 700,
    target_game: str = "mega-da-virada",
    on_listing_count_fn: Optional[Any] = None,
    open_details: bool = True,
) -> dict[str, int]:
    """Read-only automated pagination & detail inspection AFTER manual login.

    Never bypasses authentication/CAPTCHA and never clicks buy, cart, or checkout controls.
    """
    stats = {"pages_crawled": 0, "details_opened": 0, "unsafe_skipped": 0}
    bolao_tab_sel = "a:has-text('Bolão'), button:has-text('Bolão'), [href*='bolao']"
    card_sel = ".card-bolao, .item-bolao, [ng-repeat*='bolao'], .bolao-item, .box-bolao"
    detail_sel = (
        "button:has-text('Ver dezenas'), button:has-text('Ver jogos'), "
        "button:has-text('Detalhes'), button:has-text('Visualizar'), "
        "a:has-text('Ver dezenas'), a:has-text('Ver jogos'), "
        "a:has-text('Detalhes'), [ng-click*='detalh']"
    )
    close_sel = "button:has-text('Fechar'), button.close, .modal button[aria-label='Close'], .btn-fechar"
    next_arrow_sel = (
        "button[ng-click*='funcaoProxima'], button:has-text('Seguinte'), a:has-text('Seguinte'), "
        "button:has-text('Carregar mais'), a:has-text('Carregar mais'), "
        "button:has-text('Ver mais'), a:has-text('Ver mais'), "
        "button:has-text('Mostrar mais'), a:has-text('Mostrar mais'), "
        "[ng-click*='carregarMais'], [ng-click*='verMais'], [ng-click*='Proxima'], [ng-click*='proxima'], [ng-click*='avancar'], "
        "li.next:not(.disabled) a, li.next:not(.disabled) button, "
        "a:has-text('Próxima'), button:has-text('Próxima'), "
        "a:has-text('Próximo'), button:has-text('Próximo'), "
        "a[aria-label*='Próxim'], button[aria-label*='Próxim'], "
        "a[title*='Próxim'], button[title*='Próxim'], "
        "[class*='pagin'] a:has-text('›'), [class*='pagin'] button:has-text('›'), "
        "[class*='pagin'] a:has-text('>'), [class*='pagin'] button:has-text('>'), "
        "[class*='pagin'] button:has(.fa-angle-right, .fa-chevron-right), "
        "[class*='pagin'] a:has(.fa-angle-right, .fa-chevron-right)"
    )

    game_labels_map = {
        "mega-da-virada": ["Mega da Virada", "Mega-Sena"],
        "mega-sena": ["Mega da Virada", "Mega-Sena"],
        "lotofacil": ["Lotofácil"],
        "quina": ["Quina"],
        "dupla-sena": ["Dupla Sena"],
        "mais-milionaria": ["+Milionária"],
    }
    game_labels = game_labels_map.get((target_game or "").lower(), [])

    def _try_select_game_on_hub() -> bool:
        for lbl in game_labels:
            sel = (
                f"div[ng-click*='redirecionaBolao']:has-text('{lbl}'), "
                f"a:has-text('{lbl}'), button:has-text('{lbl}'), [ng-click]:has-text('{lbl}')"
            )
            try:
                loc = page.locator(sel)
                for i in range(min(loc.count(), 5)):
                    el = loc.nth(i)
                    if not el.is_visible():
                        continue
                    txt = el.inner_text(timeout=800) or ""
                    attrs = f"{el.get_attribute('href') or ''} {el.get_attribute('ng-click') or ''}"
                    if _is_safe_readonly_button(txt, attrs):
                        el.click(timeout=1500)
                        page.wait_for_timeout(1500)
                        return True
            except Exception:
                continue
        # Fallback: direct Bolão CAIXA nav link when hub cards don't match by label.
        try:
            nav_link = page.locator("#bolao-caixa, a[ng-click*='paginaBolao']").first
            if nav_link.count() > 0 and nav_link.is_visible():
                nav_link.click(timeout=1500)
                page.wait_for_timeout(1500)
                return True
        except Exception:
            pass
        return False

    def _advance_to_page(next_page_num: int) -> bool:
        before_count = on_listing_count_fn() if on_listing_count_fn else None
        # Scroll to bottom first (reveals lazy pagination or triggers infinite scroll).
        try:
            page.evaluate("() => window.scrollTo(0, document.body.scrollHeight)")
            page.wait_for_timeout(600)
        except Exception:
            pass
        if before_count is not None and on_listing_count_fn is not None and on_listing_count_fn() > before_count:
            return True

        candidates = [
            "button[ng-click*='funcaoProxima'], button:has-text('Seguinte')",
            f"[class*='pagin'] a:text-is('{next_page_num}'), [class*='pagin'] button:text-is('{next_page_num}'), "
            f"ul.pagination a:text-is('{next_page_num}'), nav a:text-is('{next_page_num}'), "
            f"nav button:text-is('{next_page_num}'), li a:text-is('{next_page_num}')",
            next_arrow_sel,
        ]
        for sel in candidates:
            try:
                loc = page.locator(sel)
                if loc.count() == 0:
                    continue
                nxt = loc.first
                if nxt.count() == 0 or not nxt.is_visible():
                    continue
                txt = nxt.inner_text(timeout=800) or ""
                attrs = f"{nxt.get_attribute('class') or ''} {nxt.get_attribute('ng-click') or ''} {nxt.get_attribute('aria-disabled') or ''}"
                is_dis = False
                try:
                    is_dis = nxt.is_disabled() is True
                except Exception:
                    pass
                if (
                    is_dis
                    or "disabled" in attrs.lower()
                    or "true" == (nxt.get_attribute("aria-disabled") or "").lower()
                ):
                    continue
                if not _is_safe_readonly_button(txt or f"page-{next_page_num}", attrs):
                    continue
                try:
                    nxt.scroll_into_view_if_needed(timeout=1000)
                except Exception:
                    pass
                nxt.click(timeout=2000)
                page.wait_for_timeout(1500)
                if before_count is not None and on_listing_count_fn is not None:
                    # Wait briefly for recuperar-boloes-disponiveis of the next page to arrive
                    for _ in range(4):
                        if on_listing_count_fn() > before_count:
                            return True
                        page.wait_for_timeout(500)
                return True
            except Exception:
                continue
        return False

    # Wait politely for the user to finish any manual login/CAPTCHA until Bolão listing is visible.
    ready = False
    while time.time() < deadline and not stop_file.exists():
        if page.is_closed():
            return stats
        try:
            cur_url = str(getattr(page, "url", "") or "").lower()
            if "login.caixa" in cur_url or "authenticate" in cur_url:
                page.wait_for_timeout(1000)
                continue
            if page.locator(detail_sel).count() > 0 or (
                "bolao-caixa" in cur_url and page.locator(card_sel).count() > 0
            ):
                ready = True
                break
            if "inicio-bolao" in cur_url:
                if _try_select_game_on_hub():
                    if page.locator(card_sel).count() > 0 or page.locator(detail_sel).count() > 0:
                        ready = True
                        break
            elif page.locator(card_sel).count() > 0:
                ready = True
                break
            else:
                tab = page.locator(bolao_tab_sel).first
                if tab.count() > 0 and tab.is_visible():
                    t_txt = tab.inner_text(timeout=800) or ""
                    t_attr = f"{tab.get_attribute('href') or ''} {tab.get_attribute('ng-click') or ''}"
                    if _is_safe_readonly_button(t_txt, t_attr):
                        tab.click(timeout=1500)
                        page.wait_for_timeout(1500)
        except Exception:
            pass
        try:
            page.wait_for_timeout(1000)
        except Exception:
            return stats

    if not ready:
        return stats

    prev_detail_count = 0
    for page_num in range(1, max(1, int(max_pages)) + 1):
        if time.time() >= deadline or stop_file.exists() or page.is_closed():
            break
        stats["pages_crawled"] += 1
        try:
            page.wait_for_timeout(1000)
        except Exception:
            break

        if open_details:
            # Open each read-only detail button on the current page to capture bets/dezenas.
            # If the portal appends cards ("Carregar mais"), start from prev_detail_count to avoid re-opening page 1.
            try:
                btns = page.locator(detail_sel)
                count = btns.count()
            except Exception:
                count = 0
            start_idx = prev_detail_count if (page_num > 1 and count > prev_detail_count) else 0
            prev_detail_count = count

            for idx in range(start_idx, count):
                if time.time() >= deadline or stop_file.exists() or page.is_closed():
                    break
                try:
                    btn = btns.nth(idx)
                    if not btn.is_visible():
                        continue
                    txt = btn.inner_text(timeout=800) or ""
                    attrs = f"{btn.get_attribute('ng-click') or ''} {btn.get_attribute('href') or ''}"
                    if not _is_safe_readonly_button(txt, attrs):
                        stats["unsafe_skipped"] += 1
                        continue
                    btn.click(timeout=1500)
                    page.wait_for_timeout(click_delay_ms)
                    poll_dom_fn([page])
                    stats["details_opened"] += 1
                    # Close modal cleanly before moving to the next card.
                    closed = False
                    try:
                        cbtn = page.locator(close_sel).first
                        if cbtn.count() > 0 and cbtn.is_visible():
                            cbtn.click(timeout=1000)
                            closed = True
                    except Exception:
                        pass
                    if not closed:
                        try:
                            page.keyboard.press("Escape")
                        except Exception:
                            pass
                    page.wait_for_timeout(300)
                except Exception:
                    continue

        if page_num >= max(1, int(max_pages)):
            break
        if not _advance_to_page(page_num + 1):
            break

    return stats


# ---------------------------------------------------------------------------
# Assisted Passive Playwright Capture Loop
# ---------------------------------------------------------------------------

def run_assisted_capture(
    output_dir: str | Path = ".scratch/bolao_captures",
    profile_dir: str | Path = DEFAULT_PROFILE_DIR,
    game: str = "all",
    max_minutes: float = 30.0,
    dom_poll_interval: float = 2.0,
    auto_crawl: bool = False,
    max_pages: int = 10,
    open_details: bool = True,
) -> dict[str, Any]:
    """Run an assisted, passive, visible-browser capture session on Bolão CAIXA.

    Safeguards enforced unconditionally:
    - Always launches Chromium with `headless=False` (visible browser).
    - Never performs automated login, CAPTCHA solving, cart clicks, or decryption.
    - Persists JSON bodies only for allowlisted read-only `boloes/` endpoints,
      recursively redacted via `redact_pii`.
    - Logs decoded endpoint paths and flags unknown bolão-related routes for
      diagnostics without ever saving non-allowed response bodies.
    - Passively snapshots visible detail modals into `<stamp>_dom_details.json`.

    Stops gracefully when the user closes the browser window, when
    `<output_dir>/STOP` is created, or when `max_minutes` elapses.
    """
    from playwright.sync_api import sync_playwright

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    stop_file = out_path / "STOP"
    stop_file.unlink(missing_ok=True)

    game_key = (game or "all").strip().lower().removeprefix("br/")
    start_url = BOLAO_BASE_URL if auto_crawl else BOLAO_GAME_URLS.get(game_key, BOLAO_BASE_URL)
    game_spec = _resolve_game_spec(game_key if game_key != "all" else "mega-sena")

    stamp = time.strftime("%Y%m%d_%H%M%S")
    endpoints_log_path = out_path / f"{stamp}_endpoints.log"
    dom_details_path = out_path / f"{stamp}_dom_details.json"

    saved_files: list[str] = []
    candidate_routes: list[str] = []
    dom_snapshots: list[dict[str, Any]] = []
    seen_dom_fingerprints: set[str] = set()
    dom_js = extract_visible_bolao_details_js()

    with endpoints_log_path.open("a", encoding="utf-8") as log_fp:

        def _log(msg: str) -> None:
            log_fp.write(f"{time.strftime('%H:%M:%S')} {msg}\n")
            log_fp.flush()

        def on_nav(frame: Any) -> None:
            if frame.parent_frame is None:
                route = frame.url.split("#", 1)[1] if "#" in frame.url else frame.url.split("?", 1)[0]
                route = route.split("?", 1)[0]
                _log(f"NAV {route}")

        def on_response(resp: Any) -> None:
            ep = decode_silce_endpoint(resp.url)
            method = resp.request.method
            status = resp.status
            ctype = resp.headers.get("content-type", "")
            content_len = resp.headers.get("content-length")

            if not ep:
                if resp.request.resource_type in ("xhr", "fetch"):
                    clean_url = resp.url.split("?", 1)[0]
                    flag = ""
                    if BOLAO_DIAGNOSTIC_RE.search(clean_url) and not _is_denylisted_endpoint(clean_url):
                        flag = " [CANDIDATE_BOLAO_ROUTE]"
                        if clean_url not in candidate_routes:
                            candidate_routes.append(clean_url)
                    _log(f"{status} {method} OTHER {clean_url[:180]} {ctype} {content_len or '?'}B{flag}")
                return

            # Never read or persist bodies for non-allowed or denylisted endpoints.
            if not is_allowed_bolao_endpoint(ep):
                flag = ""
                if BOLAO_DIAGNOSTIC_RE.search(ep) and not _is_denylisted_endpoint(ep):
                    flag = " [CANDIDATE_BOLAO_ROUTE]"
                    if ep not in candidate_routes:
                        candidate_routes.append(ep)
                _log(f"{status} {method} {ep} {ctype} {content_len or '?'}B (body not saved){flag}")
                return

            try:
                raw = resp.body()
            except Exception:
                raw = b""
            size_label = f"{len(raw)}B"
            prefix = f"{status} {method} {ep} {ctype} {size_label}"

            if not (200 <= status < 300) or not raw:
                _log(f"{prefix} (non-2xx or empty; not saved)")
                return

            try:
                payload = json.loads(raw.decode("utf-8"))
            except Exception:
                # Never decrypt AES or persist opaque non-JSON payloads.
                _log(f"{prefix} (non-JSON payload; skipped without decryption)")
                return

            redacted = redact_pii(payload)
            qs = parse_qs(urlsplit(resp.url).query)
            captured_bid = (qs.get("idBolao") or qs.get("codigoBolao") or [None])[0]
            if captured_bid and isinstance(redacted, dict):
                redacted["_captured_bolao_id"] = str(captured_bid).strip()
                if isinstance(redacted.get("payload"), dict) and not (
                    redacted["payload"].get("codigoBolao") or redacted["payload"].get("idBolao")
                ):
                    redacted["payload"]["_captured_bolao_id"] = str(captured_bid).strip()
            slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", ep.split("/")[-1]).strip("_") or "bolao"
            filename = f"{time.strftime('%Y%m%d_%H%M%S')}_{len(saved_files):03d}_{slug}.json"
            target = out_path / filename
            target.write_text(json.dumps(redacted, ensure_ascii=False, indent=2), encoding="utf-8")
            saved_files.append(str(target))
            _log(f"{prefix} -> {filename}")
            print(f"  [saved] {ep} -> {filename}", flush=True)

        def _poll_dom_details(pages: list[Any]) -> None:
            changed = False
            for pg in pages:
                try:
                    raw_snaps = pg.evaluate(dom_js)
                except Exception:
                    continue
                if not isinstance(raw_snaps, list):
                    continue
                for snap in raw_snaps:
                    if not isinstance(snap, dict):
                        continue
                    safe_snap = redact_pii(snap)
                    raw_text = _sanitize_dom_text(str(safe_snap.get("raw_text") or ""))
                    safe_snap["raw_text"] = raw_text
                    if safe_snap.get("header_text"):
                        safe_snap["header_text"] = _sanitize_dom_text(str(safe_snap["header_text"]))

                    inferred_gid = _infer_game_from_text(
                        f"{safe_snap.get('header_text', '')} {raw_text[:400]}"
                    )
                    spec = _resolve_game_spec(inferred_gid or game_spec.game_id)
                    parsed_bets = parse_dom_detail_text(
                        raw_text,
                        number_range=spec.number_range,
                        min_pick=spec.base_pick,
                    )
                    if not parsed_bets and isinstance(safe_snap.get("number_groups"), list):
                        lo, hi = spec.number_range
                        for grp in safe_snap["number_groups"]:
                            if isinstance(grp, list):
                                nums = sorted({int(x) for x in grp if isinstance(x, int) and lo <= x <= hi})
                                if len(nums) >= spec.base_pick:
                                    parsed_bets.append(nums)

                    safe_snap["game_id"] = spec.game_id
                    safe_snap["bets"] = parsed_bets

                    fp_payload = json.dumps(
                        {
                            "bolao_id": safe_snap.get("bolao_id"),
                            "concurso": safe_snap.get("concurso"),
                            "bets": parsed_bets,
                            "text_hash": hashlib.sha256(raw_text.encode("utf-8")).hexdigest()[:16],
                        },
                        sort_keys=True,
                    )
                    if fp_payload in seen_dom_fingerprints:
                        continue
                    seen_dom_fingerprints.add(fp_payload)
                    dom_snapshots.append(safe_snap)
                    changed = True
                    _log(
                        f"DOM_DETAIL bolao_id={safe_snap.get('bolao_id')} "
                        f"concurso={safe_snap.get('concurso')} bets={len(parsed_bets)}"
                    )

            if changed:
                doc = {
                    "type": "dom_details",
                    "captured_session": stamp,
                    "snapshots": dom_snapshots,
                }
                dom_details_path.write_text(
                    json.dumps(redact_pii(doc), ensure_ascii=False, indent=2),
                    encoding="utf-8",
                )

        profile_resolved = Path(profile_dir).resolve()
        profile_resolved.mkdir(parents=True, exist_ok=True)

        with sync_playwright() as pw:
            ctx = pw.chromium.launch_persistent_context(
                user_data_dir=str(profile_resolved),
                headless=False,
                viewport={"width": 1280, "height": 900},
                args=["--disable-blink-features=AutomationControlled"],
            )
            ctx.on("response", on_response)
            for pg in ctx.pages:
                pg.on("framenavigated", on_nav)
            ctx.on("page", lambda pg: pg.on("framenavigated", on_nav))

            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(start_url)
            print("1. Log in manually in the browser window if not already signed in.", flush=True)
            print("2. Browse Bolão CAIXA pages and open any bolão details you want to inspect.", flush=True)
            print(f"3. Close the browser window (or create {stop_file}) to end capture.", flush=True)

            deadline = time.time() + max(0.1, float(max_minutes)) * 60.0
            last_dom_poll = 0.0
            stop_reason = "max_minutes"
            crawl_stats: Optional[dict[str, int]] = None

            try:
                if auto_crawl:
                    print("Auto-crawl enabled: waiting for Bolão listing after manual login (read-only; zero cart/buy clicks)...", flush=True)
                    crawl_stats = _auto_crawl_bolao_pages(
                        page,
                        poll_dom_fn=_poll_dom_details,
                        stop_file=stop_file,
                        deadline=deadline,
                        max_pages=max_pages,
                        target_game=game_key,
                        on_listing_count_fn=lambda: sum(1 for p in saved_files if "recuperar-boloes" in p),
                        open_details=open_details,
                    )
                    _poll_dom_details([pg for pg in ctx.pages if not pg.is_closed()])
                    stop_reason = "stop_file" if stop_file.exists() else "auto_crawl_complete"
                else:
                    while time.time() < deadline:
                        if stop_file.exists():
                            stop_reason = "stop_file"
                            break
                        open_pages = [pg for pg in ctx.pages if not pg.is_closed()]
                        if not open_pages:
                            stop_reason = "window_closed"
                            break
                        now = time.time()
                        if dom_poll_interval > 0 and (now - last_dom_poll) >= dom_poll_interval:
                            _poll_dom_details(open_pages)
                            last_dom_poll = now
                        try:
                            open_pages[0].wait_for_timeout(1000)
                        except Exception:
                            stop_reason = "window_closed"
                            break
            except KeyboardInterrupt:
                stop_reason = "keyboard_interrupt"
            finally:
                try:
                    ctx.close()
                except Exception:
                    pass

    stop_file.unlink(missing_ok=True)
    summary: dict[str, Any] = {
        "output_dir": str(out_path),
        "endpoints_log": str(endpoints_log_path),
        "saved_files": saved_files,
        "dom_details_file": str(dom_details_path) if dom_snapshots else None,
        "dom_snapshots_count": len(dom_snapshots),
        "candidate_routes": candidate_routes,
        "stop_reason": stop_reason,
    }
    if crawl_stats is not None:
        summary["crawl_stats"] = crawl_stats
    return summary


# ---------------------------------------------------------------------------
# Multi-Format Capture Loader & Normalizer
# ---------------------------------------------------------------------------

def _as_float(record: dict[str, Any], *keys: str, default: Optional[float] = None) -> Optional[float]:
    for key in keys:
        val = record.get(key)
        if val not in (None, ""):
            try:
                return float(val)
            except (TypeError, ValueError):
                continue
    return default


def _as_int(record: dict[str, Any], *keys: str, default: Optional[int] = None) -> Optional[int]:
    for key in keys:
        val = record.get(key)
        if val not in (None, ""):
            try:
                return int(float(val))
            except (TypeError, ValueError):
                continue
    return default


def _extract_city_state(record: dict[str, Any]) -> tuple[str, str]:
    mun = record.get("municipio") or record.get("municipioCota") or record.get("city")
    city = mun.get("nome") if isinstance(mun, dict) else mun

    uf = record.get("uf") or record.get("state")
    state = uf.get("sigla") if isinstance(uf, dict) else uf
    if not state and isinstance(mun, dict):
        mun_uf = mun.get("uf")
        state = mun_uf.get("sigla") if isinstance(mun_uf, dict) else mun_uf

    return str(city or "").strip(), str(state or "").strip().upper()


def _infer_game_from_text(text: str) -> Optional[str]:
    norm = _strip_accents_upper(text)
    if not norm:
        return None
    patterns: tuple[tuple[str, str], ...] = (
        ("MEGA DA VIRADA", "br/mega-sena"),
        ("MEGA SENA", "br/mega-sena"),
        ("MEGA-SENA", "br/mega-sena"),
        ("LOTOFACIL", "br/lotofacil"),
        ("DUPLA SENA", "br/dupla-sena"),
        ("DUPLA DE PASCOA", "br/dupla-sena"),
        ("DIA DE SORTE", "br/dia-de-sorte"),
        ("LOTOMANIA", "br/lotomania"),
        ("MILIONARIA", "br/mais-milionaria"),
        ("TIMEMANIA", "br/timemania"),
        ("LOTECA", "br/loteca"),
        ("SUPER SETE", "br/super-sete"),
        ("QUINA", "br/quina"),
    )
    for token, game_id in patterns:
        if token in norm:
            return game_id
    return None


def _coerce_bet_ints(raw_bet: Any) -> list[int]:
    if isinstance(raw_bet, str):
        tokens = re.findall(r"\d+", raw_bet)
        return sorted({int(t) for t in tokens})
    if isinstance(raw_bet, dict):
        for key in ("dezenas", "numeros", "listaDezenas", "numerosApostados", "numbers"):
            if key in raw_bet:
                return _coerce_bet_ints(raw_bet[key])
        return []
    if isinstance(raw_bet, (list, tuple)):
        nums: list[int] = []
        for item in raw_bet:
            if isinstance(item, dict):
                val = item.get("numero") or item.get("dezena") or item.get("valor")
                if val is not None:
                    try:
                        nums.append(int(val))
                    except (TypeError, ValueError):
                        pass
            else:
                try:
                    nums.append(int(item))
                except (TypeError, ValueError):
                    pass
        return sorted(set(nums))
    return []


def _extract_bets_from_list(raw_list: Any) -> list[list[int]]:
    if not isinstance(raw_list, list) or not raw_list:
        return []
    # Single bet represented as a flat list of ints/digit strings.
    if all(isinstance(x, int) or (isinstance(x, str) and x.strip().isdigit()) for x in raw_list):
        bet = _coerce_bet_ints(raw_list)
        return [bet] if bet else []

    bets: list[list[int]] = []
    for entry in raw_list:
        bet = _coerce_bet_ints(entry)
        if bet:
            bets.append(bet)
    return bets


def extract_raw_quotas(payload: Any) -> list[dict[str, Any]]:
    """Recursively locate quota dicts in SILCE JSON or legacy hunter payloads."""
    found: list[dict[str, Any]] = []
    if isinstance(payload, dict):
        is_silce_quota = any(k in payload for k in ("qtdCotaTotal", "vrCotaComTarifa", "vrCotaSemTarifa"))
        is_legacy_quota = "preco_cota" in payload or (
            "max_dezenas" in payload and "cotas_disponiveis" in payload
        )
        is_normalized_quota = (
            "bolao_id" in payload
            and "game_id" in payload
            and ("quota_total_price" in payload or "quota_price" in payload)
        )
        if is_silce_quota or is_legacy_quota or is_normalized_quota:
            found.append(payload)
        else:
            for val in payload.values():
                found.extend(extract_raw_quotas(val))
    elif isinstance(payload, list):
        for item in payload:
            found.extend(extract_raw_quotas(item))
    return found


def extract_detail_bets(payload: Any) -> dict[str, list[list[int]]]:
    """Extract bet number lists keyed by `bolao_id` from detail API or DOM captures."""
    out: dict[str, list[list[int]]] = {}

    def _record(bolao_id: Any, bets: list[list[int]]) -> None:
        if bolao_id is None or not bets:
            return
        key = str(bolao_id).strip()
        if key:
            out[key] = bets

    def _walk(node: Any) -> None:
        if isinstance(node, list):
            for item in node:
                _walk(item)
            return

        if not isinstance(node, dict):
            return

        # 1. DOM detail snapshot wrapper: {"type": "dom_details", "snapshots": [...]}
        if node.get("type") == "dom_details" and isinstance(node.get("snapshots"), list):
            for snap in node["snapshots"]:
                _walk(snap)
            return

        # 2. Direct mapping format: {"B1": [[1, 2, 3, 4, 5, 6], ...]}
        if node and all(
            isinstance(v, list)
            and v
            and all(isinstance(row, list) and row and all(isinstance(x, int) for x in row) for row in v)
            for v in node.values()
        ):
            for k, v in node.items():
                _record(k, [sorted(set(row)) for row in v])
            return

        bolao_id = node.get("codigoBolao") or node.get("idBolao") or node.get("bolao_id")

        if bolao_id is not None:
            # Explicit structured bets list (DOM detail snapshot or normalized format)
            for bet_key in (
                "bets",
                "apostas",
                "listaApostas",
                "jogos",
                "combinacoes",
                "dezenas",
                "listaDezenas",
                "numerosApostados",
            ):
                if bet_key in node and node[bet_key]:
                    bets = _extract_bets_from_list(node[bet_key])
                    if bets:
                        _record(bolao_id, bets)
                        break

            # Fallback to DOM number_groups or raw_text parsing
            if str(bolao_id).strip() not in out:
                game_hint = (
                    normalize_game_id(node.get("game_id") or node.get("modalidade"))
                    or _infer_game_from_text(
                        f"{node.get('header_text', '')} {str(node.get('raw_text', ''))[:400]}"
                    )
                    or "br/mega-sena"
                )
                spec = _resolve_game_spec(game_hint)
                raw_text = node.get("raw_text")
                if isinstance(raw_text, str) and raw_text.strip():
                    parsed = parse_dom_detail_text(
                        raw_text,
                        number_range=spec.number_range,
                        min_pick=spec.base_pick,
                    )
                    if parsed:
                        _record(bolao_id, parsed)

                if str(bolao_id).strip() not in out and isinstance(node.get("number_groups"), list):
                    lo, hi = spec.number_range
                    groups: list[list[int]] = []
                    for grp in node["number_groups"]:
                        nums = [n for n in _coerce_bet_ints(grp) if lo <= n <= hi]
                        if len(nums) >= spec.base_pick:
                            groups.append(nums)
                    if groups:
                        _record(bolao_id, groups)

        # Continue recursing into nested dicts/lists (e.g. {"payload": {...}}).
        for k, val in node.items():
            if k in ("bets", "number_groups", "dezenas", "listaDezenas"):
                continue
            if isinstance(val, (dict, list)):
                _walk(val)

    _walk(payload)
    return out


def _parse_legacy_num_bets(raw: dict[str, Any]) -> int:
    details = raw.get("detalhes_jogos") or []
    if isinstance(details, str):
        details = [details]
    total = 0
    for item in details:
        m = re.search(r"(\d+)\s*(?:jogos?|apostas?)\s*de\s*\d+", str(item), re.IGNORECASE)
        if m:
            total += int(m.group(1))
    if total > 0:
        return total
    summary = str(raw.get("texto_resumo") or "")
    m = re.search(r"(\d+)\s*(?:jogos?|apostas?)\s*de\s*\d+", summary, re.IGNORECASE)
    if m:
        return int(m.group(1))
    return 1


_BOLAO_QUOTA_FIELDS: frozenset[str] = frozenset({
    "bolao_id",
    "game_id",
    "contest",
    "is_special_draw",
    "n_bets",
    "n_numbers",
    "n_bonus",
    "loteca_doubles",
    "loteca_triples",
    "consecutive_draws",
    "total_quotas",
    "available_quotas",
    "digital_quotas",
    "quota_face_price",
    "quota_service_fee",
    "quota_total_price",
    "last_quota_face_price",
    "last_quota_total_price",
    "estimated_jackpot",
    "retailer_name",
    "retailer_code",
    "city",
    "state",
    "bets",
    "bonus_bets",
    "source_file",
})


def normalize_caixa_quota(
    raw: dict[str, Any],
    bets: Optional[list[list[int]]] = None,
    source_file: Optional[str] = None,
) -> Optional[dict[str, Any]]:
    """Normalize a raw SILCE API, DevTools, or legacy hunter quota record into `BolaoQuota` fields."""
    if not isinstance(raw, dict) or not raw:
        return None

    # Already-normalized passthrough (restricted strictly to BolaoQuota fields).
    if "bolao_id" in raw and "game_id" in raw and (
        "quota_total_price" in raw or "quota_price" in raw
    ):
        out = {k: v for k, v in raw.items() if k in _BOLAO_QUOTA_FIELDS}
        if "quota_total_price" not in out and "quota_price" in raw:
            out["quota_total_price"] = float(raw["quota_price"])
        if bets is not None:
            out["bets"] = [sorted(set(int(n) for n in b)) for b in bets if b] or None
        if source_file is not None and not out.get("source_file"):
            out["source_file"] = str(source_file)
        return out

    is_silce = any(k in raw for k in ("qtdCotaTotal", "vrCotaComTarifa", "vrCotaSemTarifa"))
    is_legacy = not is_silce and (
        "preco_cota" in raw or ("max_dezenas" in raw and "cotas_disponiveis" in raw)
    )
    if not is_silce and not is_legacy:
        return None

    if is_silce:
        modalidade_raw = (
            raw.get("modalidade")
            or raw.get("nomeModalidade")
            or raw.get("descricaoModalidade")
        )
        game_id = normalize_game_id(modalidade_raw)
        if game_id is None:
            return None

        spec = _resolve_game_spec(game_id)

        normalized_bets: Optional[list[list[int]]] = None
        if bets is not None:
            cleaned_bets = [sorted(set(int(n) for n in b)) for b in bets if b]
            normalized_bets = cleaned_bets or None
        else:
            for bkey in ("apostas", "listaApostas", "jogos", "dezenas"):
                if raw.get(bkey):
                    extracted = _extract_bets_from_list(raw[bkey])
                    if extracted:
                        normalized_bets = extracted
                        break

        bolao_id_raw = raw.get("codigoBolao") or raw.get("idBolao") or raw.get("_captured_bolao_id")
        if bolao_id_raw is None or str(bolao_id_raw).strip() == "":
            if normalized_bets:
                bet_sig = hashlib.sha1(
                    json.dumps(normalized_bets, separators=(",", ":")).encode("utf-8")
                ).hexdigest()[:10]
                bolao_id = (
                    f"{game_id}:{raw.get('concurso', 'na')}:{raw.get('loterica', 'na')}:detail-{bet_sig}"
                )
            else:
                bolao_id = f"{game_id}:{raw.get('concurso', 'na')}:{raw.get('loterica', 'na')}:{raw.get('index', 0)}"
        else:
            bolao_id = str(bolao_id_raw).strip()

        contest = _as_int(raw, "concurso", "concursoAlvo")
        tipo_concurso = _as_int(raw, "tipoConcurso", default=1)
        is_special = bool(
            tipo_concurso == 2
            or raw.get("especial")
            or any(
                tag in _strip_accents_upper(modalidade_raw)
                for tag in ("VIRADA", "INDEPENDENCIA", "SAO JOAO", "PASCOA", "ESPECIAL")
            )
        )

        retailer_name = str(raw.get("nomeFantasia") or raw.get("nomeRazaoSocial") or "").strip()
        loterica_val = raw.get("loterica")
        retailer_code = str(loterica_val).strip() if loterica_val not in (None, "") else None
        city, state = _extract_city_state(raw)

        n_bets = max(1, _as_int(raw, "qtdApostas", "quantidadeApostas", default=1) or 1)
        n_numbers = _as_int(raw, "qtdNumeros", default=spec.base_pick) or spec.base_pick
        raw_trevos = _as_int(raw, "qtdTrevos", default=0) or 0
        n_bonus = raw_trevos if raw_trevos > 0 else (spec.bonus_base if spec.bonus_pool else 0)
        consecutive_draws = max(1, _as_int(raw, "quantidadeTeimosinhas", "teimosinha", default=1) or 1)
        loteca_doubles = max(0, _as_int(raw, "qtdDuplosLoteca", default=0) or 0)
        loteca_triples = max(0, _as_int(raw, "qtdTriplosLoteca", default=0) or 0)

        total_quotas = max(1, _as_int(raw, "qtdCotaTotal", "quantidadeCotas", default=1) or 1)
        available_quotas = max(0, _as_int(raw, "qtdCotaDisponivel", default=0) or 0)
        digital_quotas = _as_int(raw, "qtdCotaDigital")

        face_price = _as_float(raw, "vrCotaSemTarifa", "vrCotaInicial", default=0.0) or 0.0
        explicit_fee = _as_float(raw, "valorTarifaServico", "vrTarifaServicoCota")
        total_price = _as_float(raw, "vrCotaComTarifa")

        if total_price is None:
            total_price = round(face_price + max(0.0, explicit_fee or 0.0), 2)
        if explicit_fee is not None:
            service_fee: Optional[float] = round(max(0.0, explicit_fee), 2)
        elif face_price > 0:
            service_fee = round(max(0.0, total_price - face_price), 2)
        else:
            service_fee = None

        last_face = _as_float(raw, "vrUltimaCotaSemTarifa")
        last_total = _as_float(raw, "vrUltimaCotaComTarifa")
        estimated_jackpot = _as_float(raw, "vrPremioEstimado")

        return {
            "bolao_id": bolao_id,
            "game_id": game_id,
            "contest": contest,
            "is_special_draw": is_special,
            "n_bets": n_bets,
            "n_numbers": n_numbers,
            "n_bonus": n_bonus,
            "loteca_doubles": loteca_doubles,
            "loteca_triples": loteca_triples,
            "consecutive_draws": consecutive_draws,
            "total_quotas": total_quotas,
            "available_quotas": available_quotas,
            "digital_quotas": digital_quotas,
            "quota_face_price": round(face_price, 2),
            "quota_service_fee": service_fee,
            "quota_total_price": round(total_price, 2),
            "last_quota_face_price": round(last_face, 2) if last_face is not None else None,
            "last_quota_total_price": round(last_total, 2) if last_total is not None else None,
            "estimated_jackpot": estimated_jackpot,
            "retailer_name": retailer_name,
            "retailer_code": retailer_code,
            "city": city,
            "state": state,
            "bets": normalized_bets,
            "bonus_bets": None,
            "source_file": str(source_file) if source_file else None,
        }

    # Legacy `scripts/caixa_bolao_hunter.py` format
    summary = str(raw.get("texto_resumo") or "")
    modalidade_raw = raw.get("modalidade")
    game_id = (
        normalize_game_id(modalidade_raw)
        or _infer_game_from_text(summary)
        or "br/mega-sena"
    )
    spec = _resolve_game_spec(game_id)
    idx = raw.get("index", 0)
    bolao_id = str(raw.get("codigoBolao") or raw.get("bolao_id") or f"legacy-{idx}").strip()

    is_special = any(
        tag in _strip_accents_upper(f"{modalidade_raw or ''} {summary}")
        for tag in ("VIRADA", "INDEPENDENCIA", "SAO JOAO", "PASCOA", "ESPECIAL")
    )
    n_bets = _parse_legacy_num_bets(raw)
    n_numbers = _as_int(raw, "max_dezenas", default=spec.base_pick) or spec.base_pick
    available_quotas = max(0, _as_int(raw, "cotas_disponiveis", default=1) or 0)
    total_quotas = _as_int(raw, "cotas_total")
    if total_quotas is None or total_quotas < 1:
        total_quotas = max(1, available_quotas)
    total_price = _as_float(raw, "preco_cota", default=0.0) or 0.0

    normalized_bets = None
    if bets is not None:
        cleaned_bets = [sorted(set(int(n) for n in b)) for b in bets if b]
        normalized_bets = cleaned_bets or None
    elif isinstance(raw.get("dezenas"), list) and len(raw["dezenas"]) >= spec.base_pick:
        coerced = _coerce_bet_ints(raw["dezenas"])
        if len(coerced) >= spec.base_pick:
            normalized_bets = [coerced]

    return {
        "bolao_id": bolao_id,
        "game_id": game_id,
        "contest": _as_int(raw, "concurso"),
        "is_special_draw": is_special,
        "n_bets": n_bets,
        "n_numbers": n_numbers,
        "n_bonus": spec.bonus_base if spec.bonus_pool else 0,
        "loteca_doubles": 0,
        "loteca_triples": 0,
        "consecutive_draws": 1,
        "total_quotas": total_quotas,
        "available_quotas": available_quotas,
        "digital_quotas": None,
        "quota_face_price": 0.0,
        "quota_service_fee": None,
        "quota_total_price": round(total_price, 2),
        "last_quota_face_price": None,
        "last_quota_total_price": None,
        "estimated_jackpot": None,
        "retailer_name": str(raw.get("loterica") or raw.get("nomeFantasia") or "").strip(),
        "retailer_code": str(raw["codigo_loterica"]).strip() if raw.get("codigo_loterica") else None,
        "city": str(raw.get("cidade") or "").strip(),
        "state": str(raw.get("uf") or "").strip().upper(),
        "bets": normalized_bets,
        "bonus_bets": None,
        "source_file": str(source_file) if source_file else None,
    }


def _matches_retailer(
    quota: dict[str, Any],
    terms: Sequence[str],
    extra_legal_name: str = "",
) -> bool:
    cleaned = [str(t).strip() for t in terms if str(t).strip()]
    if not cleaned:
        return True
    names = _strip_accents_upper(f"{quota.get('retailer_name', '')} | {extra_legal_name}")
    code = str(quota.get("retailer_code") or "").strip()
    for term in cleaned:
        if term.isdigit():
            if code == term or (code.isdigit() and code.lstrip("0") == term.lstrip("0")):
                return True
        else:
            if _strip_accents_upper(term) in names:
                return True
    return False


def _collect_json_files(paths: str | Path | Sequence[str | Path]) -> list[Path]:
    if isinstance(paths, (str, Path)):
        raw_paths: Sequence[str | Path] = [paths]
    else:
        raw_paths = paths

    files: list[Path] = []
    for entry in raw_paths:
        p = Path(entry)
        if p.is_dir():
            files.extend(sorted(p.glob("*.json")))
        elif p.is_file() and p.suffix.lower() == ".json":
            files.append(p)
    return files


def load_captured_boloes(
    paths: str | Path | Sequence[str | Path],
    game_filter: Optional[str] = None,
    retailer_filters: Optional[Sequence[str]] = None,
) -> list[dict[str, Any]]:
    """Load, join, deduplicate, and filter captured bolão JSON files or directories.

    Automatically joins `bets` from `detalhar-bolao` responses and `dom_details.json`
    snapshots by `bolao_id`, deduplicates keeping the latest capture, and applies
    optional game and accent-insensitive retailer filters.
    """
    files = _collect_json_files(paths)
    detail_bets_by_id: dict[str, list[list[int]]] = {}
    raw_entries: list[tuple[dict[str, Any], Path]] = []

    for fpath in files:
        try:
            payload = json.loads(fpath.read_text(encoding="utf-8"))
        except Exception:
            continue

        bets_map = extract_detail_bets(payload)
        if bets_map:
            detail_bets_by_id.update(bets_map)

        for raw_quota in extract_raw_quotas(payload):
            raw_entries.append((raw_quota, fpath))

    def _detail_signature(q: dict[str, Any], include_avail: bool = True) -> tuple[Any, ...]:
        base = (
            q.get("game_id"),
            q.get("contest"),
            str(q.get("retailer_code") or "").strip(),
            int(q.get("n_bets") or 1),
            int(q.get("n_numbers") or 0),
            int(q.get("total_quotas") or 1),
            round(float(q.get("quota_total_price") or 0.0), 2),
        )
        if include_avail:
            return base + (int(q.get("available_quotas") or 0),)
        return base

    deduped: dict[str, dict[str, Any]] = {}
    synthetic_details: dict[str, dict[str, Any]] = {}
    legal_names_by_id: dict[str, str] = {}
    for raw_quota, fpath in raw_entries:
        prelim = normalize_caixa_quota(raw_quota, source_file=str(fpath))
        if prelim is None:
            continue
        bid = prelim["bolao_id"]
        joined_bets = detail_bets_by_id.get(bid)
        if joined_bets:
            prelim["bets"] = joined_bets
        legal = str(raw_quota.get("nomeRazaoSocial") or "").strip()
        if ":detail-" in bid and prelim.get("bets"):
            synthetic_details[bid] = prelim
            if legal:
                legal_names_by_id[bid] = legal
            continue
        if bid in deduped and not prelim["bets"] and deduped[bid].get("bets"):
            prelim["bets"] = deduped[bid]["bets"]
        deduped[bid] = prelim
        if legal:
            legal_names_by_id[bid] = legal

    # Match keyless `detalhar-bolao` payloads onto listing entries by exact composite signature
    # (and fall back to keeping standalone detail entries when no listing match exists).
    used_listing_ids: set[str] = set()
    for det_id, det_q in synthetic_details.items():
        matched_bid: Optional[str] = None
        for include_avail in (True, False):
            target_sig = _detail_signature(det_q, include_avail=include_avail)
            for lid, lq in deduped.items():
                if lid in used_listing_ids or lq.get("bets"):
                    continue
                if _detail_signature(lq, include_avail=include_avail) == target_sig:
                    matched_bid = lid
                    break
            if matched_bid is not None:
                break
        if matched_bid is not None:
            deduped[matched_bid]["bets"] = det_q["bets"]
            used_listing_ids.add(matched_bid)
        else:
            deduped[det_id] = det_q

    results = list(deduped.values())

    if game_filter:
        target_gid = normalize_game_id(game_filter)
        if target_gid is None and "/" in str(game_filter):
            target_gid = str(game_filter).strip().lower()
        wants_special = any(
            tok in _strip_accents_upper(game_filter)
            for tok in ("VIRADA", "INDEPENDENCIA", "SAO JOAO", "PASCOA", "ESPECIAL")
        )
        if target_gid is None:
            results = []
        else:
            results = [
                q
                for q in results
                if q["game_id"] == target_gid and (not wants_special or q.get("is_special_draw"))
            ]

    if retailer_filters:
        results = [
            q
            for q in results
            if _matches_retailer(q, retailer_filters, extra_legal_name=legal_names_by_id.get(q["bolao_id"], ""))
        ]

    return results


# ---------------------------------------------------------------------------
# Read-Only Chrome DevTools Inspector Generator
# ---------------------------------------------------------------------------

def generate_devtools_inspector_js(
    game: str = "mega-da-virada",
    max_fee_pct: float = 0.25,
    min_numbers: int = 7,
) -> str:
    """Generate a read-only Chrome DevTools console snippet for Bolão inspection.

    Uses exact combinatorics for the selected game to compute service fee % and
    cost efficiency, renders a sorted `console.table`, and never clicks buy or
    cart buttons.
    """
    spec = _resolve_game_spec(game)
    effective_min = max(spec.base_pick, int(min_numbers)) if not spec.categorical else int(min_numbers)
    max_fee_float = max(0.0, float(max_fee_pct))

    config_json = json.dumps(
        {
            "gameId": spec.game_id,
            "gameName": spec.name,
            "poolSize": spec.pool_size,
            "rangeMin": spec.range_min,
            "basePick": spec.base_pick,
            "drawnCount": spec.drawn_count,
            "basePrice": spec.base_price,
            "drawsPerTicket": spec.draws_per_ticket,
            "bonusPool": spec.bonus_pool,
            "bonusBase": spec.bonus_base,
            "categorical": spec.categorical,
            "defaultMinNumbers": effective_min,
            "defaultMaxFeePct": max_fee_float,
        },
        ensure_ascii=False,
    )

    return f"""// Read-only Bolão CAIXA Inspector ({spec.name} / {spec.game_id})
// Policy: READ-ONLY inspection only. Never clicks buy, cart, or checkout controls.
(() => {{
    const GAME = {config_json};

    function comb(n, k) {{
        if (k < 0 || k > n) return 0;
        k = Math.min(k, n - k);
        let num = 1;
        let den = 1;
        for (let i = 1; i <= k; i++) {{
            num *= (n - k + i);
            den *= i;
        }}
        return Math.round(num / den);
    }}

    function combosPerBet(n, bonusCount, doubles, triples) {{
        if (GAME.categorical) {{
            return Math.pow(2, doubles || 0) * Math.pow(3, triples || 0);
        }}
        let c = comb(n || GAME.basePick, GAME.basePick);
        if (GAME.bonusPool > 0 && GAME.bonusBase > 0) {{
            c *= comb(bonusCount || GAME.bonusBase, GAME.bonusBase);
        }}
        return c;
    }}

    function topPrizeChancePerBet(n, bonusCount, doubles, triples) {{
        if (GAME.categorical) {{
            return combosPerBet(n, bonusCount, doubles, triples) / Math.pow(GAME.poolSize, GAME.basePick);
        }}
        let p = comb(n || GAME.basePick, GAME.drawnCount) / comb(GAME.poolSize, GAME.drawnCount);
        if (GAME.bonusPool > 0 && GAME.bonusBase > 0) {{
            p *= comb(bonusCount || GAME.bonusBase, GAME.bonusBase) / comb(GAME.bonusPool, GAME.bonusBase);
        }}
        return Math.min(1, p * GAME.drawsPerTicket);
    }}

    window.inspectCaixaBoloes = function (opts = {{}}) {{
        const minNumbers = opts.minNumbers ?? GAME.defaultMinNumbers;
        const maxFeePct = opts.maxFeePct ?? GAME.defaultMaxFeePct;

        const selectors = [
            '.card-bolao', '.item-bolao', '[ng-repeat*="bolao"]', '.bolao-item',
            '.card-aposta', '.box-bolao', '.card-jogo', 'div[class*="bolao"]'
        ];
        let cards = Array.from(document.querySelectorAll(selectors.join(', '))).filter(el => {{
            const txt = (el.innerText || '').toLowerCase();
            return (txt.includes('cota') || txt.includes('bolão') || txt.includes('bolao')) && txt.includes('r$');
        }});

        if (cards.length === 0) {{
            cards = Array.from(document.querySelectorAll('div, li, tr')).filter(el => {{
                if (el.children.length > 25 || el.children.length < 2) return false;
                const txt = (el.innerText || '');
                return /cota/i.test(txt) && txt.includes('R$');
            }});
        }}

        if (cards.length === 0) {{
            console.warn('No visible Bolão cards found on this page.');
            return [];
        }}

        const rows = [];
        cards.forEach((card, index) => {{
            const txt = (card.innerText || '').trim();
            if (!txt) return;

            const priceMatch = txt.match(/R\\$\\s*([\\d\\.]+,\\d{{2}})/i);
            const quotaPrice = priceMatch
                ? parseFloat(priceMatch[1].replace(/\\./g, '').replace(',', '.'))
                : 0;

            const quotaMatch =
                txt.match(/(\\d+)\\s*(?:de|\\/)\\s*(\\d+)\\s*cotas?/i) ||
                txt.match(/cotas?\\s*[:\\-]?\\s*(\\d+)\\s*(?:de|\\/)\\s*(\\d+)/i);
            const quotasAvail = quotaMatch ? parseInt(quotaMatch[1], 10) : null;
            const quotasTotal = quotaMatch ? parseInt(quotaMatch[2], 10) : null;

            let numBets = 1;
            let numPicked = GAME.basePick;
            const structMatch = txt.match(/(\\d+)\\s*(?:jogos?|apostas?)\\s*de\\s*(\\d+)\\s*(?:n[úu]meros|dezenas)/i);
            if (structMatch) {{
                numBets = parseInt(structMatch[1], 10);
                numPicked = parseInt(structMatch[2], 10);
            }} else {{
                const singleMatch = txt.match(/(\\d+)\\s*(?:n[úu]meros|dezenas)/i);
                if (singleMatch) numPicked = parseInt(singleMatch[1], 10);
            }}

            const trevoMatch = txt.match(/(\\d+)\\s*trevos?/i);
            const bonusCount = trevoMatch ? parseInt(trevoMatch[1], 10) : GAME.bonusBase;

            if (!GAME.categorical && numPicked < minNumbers) return;

            const combos = combosPerBet(numPicked, bonusCount, 0, 0) * numBets;
            const faceValue = combos * GAME.basePrice;
            const totalPaid = (quotaPrice > 0 && quotasTotal) ? quotaPrice * quotasTotal : null;
            const efficiency = (totalPaid && totalPaid > 0) ? (faceValue / totalPaid) : null;
            const feePct = (totalPaid && faceValue > 0) ? ((totalPaid - faceValue) / faceValue) : null;

            if (feePct !== null && feePct > maxFeePct) return;

            const pBolao = Math.min(1, topPrizeChancePerBet(numPicked, bonusCount, 0, 0) * numBets);
            const pQuota = (quotasTotal && quotasTotal > 0) ? (pBolao / quotasTotal) : null;
            const facePerQuota = (quotasTotal && quotasTotal > 0) ? Number((faceValue / quotasTotal).toFixed(2)) : 0;
            const feePerQuota = (facePerQuota > 0 && quotaPrice > 0) ? Number(Math.max(0, quotaPrice - facePerQuota).toFixed(2)) : null;

            rows.push({{
                cardIndex: index,
                game: GAME.gameName,
                structure: `${{numBets}}x${{numPicked}}`,
                combos: combos,
                quotaPriceBRL: Number(quotaPrice.toFixed(2)),
                quotas: quotasTotal ? `${{quotasAvail ?? '?'}}/${{quotasTotal}}` : 'N/A',
                faceValueBRL: Number(faceValue.toFixed(2)),
                feePct: feePct !== null ? `${{(feePct * 100).toFixed(1)}}%` : 'N/A',
                efficiency: efficiency !== null ? Number(efficiency.toFixed(4)) : null,
                jackpotOddsPerQuota: pQuota ? `1 in ${{Math.round(1 / pQuota).toLocaleString('en-US')}}` : 'N/A',
                _effNum: efficiency ?? -1,
                _pQuotaNum: pQuota ?? -1,
                _quotaRecord: {{
                    bolao_id: `devtools-${{GAME.gameId.replace('/', '-')}}-${{index}}`,
                    game_id: GAME.gameId,
                    is_special_draw: /virada|especial|independencia|sao joao|pascoa/i.test(txt),
                    n_bets: numBets,
                    n_numbers: numPicked,
                    n_bonus: bonusCount,
                    total_quotas: quotasTotal || 1,
                    available_quotas: quotasAvail !== null ? quotasAvail : 1,
                    quota_face_price: facePerQuota,
                    quota_service_fee: feePerQuota,
                    quota_total_price: Number(quotaPrice.toFixed(2))
                }}
            }});
        }});

        rows.sort((a, b) => (b._effNum - a._effNum) || (b._pQuotaNum - a._pQuotaNum));

        const display = rows.map(({{ _effNum, _pQuotaNum, _quotaRecord, ...rest }}) => rest);
        const exportPayload = {{ quotas: rows.map(r => r._quotaRecord) }};
        window.__lastBolaoExport = exportPayload;
        console.log(`[Bolão Inspector] ${{GAME.gameName}} (${{GAME.gameId}}) — ${{display.length}} matching card(s) (read-only).`);
        console.table(display);
        console.log('[Bolão Inspector] Copy for `p4lottery bolao rank`: copy(JSON.stringify(window.__lastBolaoExport, null, 2))');
        return display;
    }};

    console.log(`[Bolão Inspector] Loaded for ${{GAME.gameName}} (read-only). Run: inspectCaixaBoloes()`);
}})();
"""


__all__ = [
    "ALLOWED_BOLAO_ENDPOINT_PREFIXES",
    "BOLAO_BASE_URL",
    "BOLAO_DIAGNOSTIC_RE",
    "BOLAO_GAME_URLS",
    "CAIXA_MODALIDADE_TO_GAME_ID",
    "DEFAULT_PROFILE_DIR",
    "DENYLISTED_ENDPOINT_SUBSTRINGS",
    "PII_KEY_SUBSTRING_RE",
    "PII_KEY_TOKEN_RE",
    "REDACTED_PII",
    "SILCE_GATEWAY_RE",
    "SILCE_REST_MARKER",
    "decode_silce_endpoint",
    "extract_detail_bets",
    "extract_raw_quotas",
    "extract_visible_bolao_details_js",
    "generate_devtools_inspector_js",
    "is_allowed_bolao_endpoint",
    "load_captured_boloes",
    "normalize_caixa_quota",
    "normalize_game_id",
    "parse_dom_detail_text",
    "redact_pii",
    "run_assisted_capture",
]
