"""
p4lottery Observatory Core Engine 🔭
===================================
Game-agnostic thin-slice Observatory engine delivering:
  1. 3-Altitude Progressive Disclosure (ritual | explorer | lab)
  2. Modular Lens Patchbay (blending OS hardware `secrets` Pure Random with
     registered engine strategies via normalized weights)
  3. Orthodox Combinatorial Hygiene (off | balanced | strict) derived strictly
     from `DrawRules` — prunes extreme candidates and reports prune counts &
     reasons without ever mutating scorer weight vectors
  4. 3-Second Ticket X-Ray metrics & exact hypergeometric odds
  5. Spaghetti Comparison (Coalesced Blend vs. Pure Random OS Hardware + lenses)

Strict invariants:
  - Universal Game Agnosticism (ADR-0004): zero hardcoded pool/pick assumptions;
    supports sparse, high-density, multi-pool/bonus, and zero-indexed games.
  - Offline-first by default: reads cached local draw archive via storage.
  - Zero-PII & Zero-Hype Responsible Play.
"""

from __future__ import annotations

import math
import random
import secrets
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Sequence, Tuple

import pandas as pd

from engine.adapters import DrawRules
from engine.adapters.registry import GameDefinition, registry as game_registry
from engine.modules.filters import get_ac_value
from engine.strategies import STRATEGY_REGISTRY, get_strategy


RANDOM_LENS_ALIASES = frozenset({
    "random",
    "pure_random",
    "hardware_rng",
    "os_random",
    "csprng",
})

DEFAULT_LENSES = "markov:50,weighted:30,random:20"

_JURISDICTION_VENDOR_MAP: Dict[str, str] = {
    "br": "Brazil / Caixa",
    "us": "US / Multi-State",
    "eu": "Europe / Transnational",
    "uk": "UK / National Lottery",
    "ca": "Canada / ILC",
    "au": "Australia / The Lott",
    "es": "Spain / SELAE",
    "it": "Italy / Sisal",
    "de": "Germany / DLTB",
    "fr": "France / FDJ",
    "pt": "Portugal / Jogos Santa Casa",
}


class Altitude(str, Enum):
    """3-Altitude progressive disclosure modes (CAP-2)."""
    RITUAL = "ritual"
    EXPLORER = "explorer"
    LAB = "lab"


class HygieneLevel(str, Enum):
    """Orthodox Combinatorial Hygiene strictness (CAP-4)."""
    OFF = "off"
    BALANCED = "balanced"
    STRICT = "strict"


@dataclass(frozen=True)
class LensSpec:
    """A single normalized lens entry in the Modular Lens Patchbay."""
    name: str
    weight: float  # Normalized weight in (0, 1], summing to 1.0 across active lenses
    category: str
    is_random: bool = False

    @property
    def pct(self) -> float:
        return round(self.weight * 100.0, 1)


@dataclass(frozen=True)
class HygieneThresholds:
    """Game-agnostic combinatorial hygiene bounds derived strictly from DrawRules."""
    level: HygieneLevel
    sum_min: int
    sum_max: int
    expected_sum: float
    sum_std: float
    odd_min: int
    odd_max: int
    ac_min: int
    ac_max: int
    max_consecutive: int
    require_non_low_contrarian: bool = False


@dataclass
class TicketXRay:
    """3-Second Ticket X-Ray evaluation for a single ticket (CAP-5)."""
    numbers: List[int]
    bonus: List[int]
    total_sum: int
    odd_count: int
    even_count: int
    ac_value: int
    ac_max: int
    max_consecutive: int
    contrarian_score: float
    contrarian_label: str  # "High" | "Medium" | "Low"
    sum_ok: bool
    parity_ok: bool
    ac_ok: bool
    consecutive_ok: bool
    contrarian_ok: bool
    hygiene_passed: bool
    failed_reasons: List[str]
    jackpot_odds: int


@dataclass
class HygieneAudit:
    """Non-destructive pruning telemetry from Orthodox Combinatorial Hygiene."""
    level: HygieneLevel
    thresholds: HygieneThresholds
    candidates_evaluated: int
    pruned_count: int
    prune_reasons: Dict[str, int] = field(default_factory=dict)
    relaxed_fallback: bool = False


@dataclass
class SpaghettiRow:
    """A single row in the Spaghetti Comparison matrix (CAP-3)."""
    label: str
    category: str
    is_baseline: bool
    is_coalesced: bool
    xray: TicketXRay
    overlap_with_coalesced: int = 0


@dataclass
class ObservatoryResult:
    """Complete immutable snapshot produced by an Observatory session run."""
    game_id: str
    game_name: str
    vendor_label: str
    rules: DrawRules
    altitude: Altitude
    hygiene: HygieneLevel
    lenses: List[LensSpec]
    coalesced_scores: Dict[int, float]
    per_lens_scores: Dict[str, Dict[int, float]]
    primary_xray: TicketXRay
    baseline_xray: TicketXRay
    spaghetti_rows: List[SpaghettiRow]
    hygiene_audit: HygieneAudit
    budget_used: int
    budget_cap: int
    draws_loaded: int
    temperature: float


def resolve_vendor_label(game_id: str, game: Optional[GameDefinition] = None) -> str:
    """Derive a clean Country / Vendor label from a game ID."""
    prefix = game_id.split("/")[0].lower() if "/" in game_id else ""
    if prefix in _JURISDICTION_VENDOR_MAP:
        return _JURISDICTION_VENDOR_MAP[prefix]
    if prefix:
        return f"{prefix.upper()} / Official"
    if game and game.draw_city:
        return game.draw_city
    return "Global"


def parse_lens_spec(spec: str) -> List[LensSpec]:
    """
    Parse a Modular Lens Patchbay string into normalized LensSpec objects.

    Accepted formats:
      - 'markov:50,weighted:30,random:20'
      - 'markov,bayesian,random' (equal weights)
      - 'random' (100% Pure Random OS Hardware)

    Weights are auto-normalized to sum to 1.0.
    """
    raw = (spec or "").strip()
    if not raw:
        raw = DEFAULT_LENSES

    parsed_items: List[Tuple[str, float, str, bool]] = []
    seen: set[str] = set()

    for token in raw.split(","):
        part = token.strip()
        if not part:
            continue

        if ":" in part:
            name_raw, weight_raw = part.split(":", 1)
            name = name_raw.strip().lower()
            try:
                weight = float(weight_raw.strip().rstrip("%"))
            except ValueError as exc:
                raise ValueError(
                    f"Invalid weight '{weight_raw}' for lens '{name}'. Expected a positive number."
                ) from exc
            if weight <= 0:
                raise ValueError(f"Weight for lens '{name}' must be > 0 (got {weight}).")
        else:
            name = part.lower()
            weight = 1.0

        is_random = name in RANDOM_LENS_ALIASES
        canonical = "random" if is_random else name

        if not is_random and canonical not in STRATEGY_REGISTRY:
            sample_known = ", ".join(sorted(STRATEGY_REGISTRY.keys())[:10])
            raise ValueError(
                f"Unknown lens '{name}'. Use 'random' or a registered strategy (e.g. {sample_known}, ...)."
            )

        if canonical in seen:
            # Merge duplicate weights cleanly
            parsed_items = [
                (n, w + weight if n == canonical else w, cat, is_r)
                for (n, w, cat, is_r) in parsed_items
            ]
            continue

        seen.add(canonical)
        category = "hardware-rng" if is_random else str(STRATEGY_REGISTRY[canonical].get("tier", "statistical"))
        parsed_items.append((canonical, weight, category, is_random))

    if not parsed_items:
        raise ValueError("At least one lens must be specified.")

    total_w = sum(w for _, w, _, _ in parsed_items)
    return [
        LensSpec(name=n, weight=w / total_w, category=cat, is_random=is_r)
        for (n, w, cat, is_r) in parsed_items
    ]


def compute_max_ac(rules: DrawRules) -> int:
    """
    Exact upper bound of Arithmetic Complexity (AC) for any (N, k) lottery.

    For k unique numbers from a contiguous pool of size N:
      max unique positive pairwise differences = min(C(k, 2), N - 1)
      AC_max = max(1, min(C(k, 2), N - 1) - (k - 1))

    Examples:
      - Mega-Sena (6/60): min(15, 59) - 5 = 10
      - Powerball (5/69): min(10, 68) - 4 = 6
      - Lotofácil (15/25): min(105, 24) - 14 = 10
    """
    lo, hi = rules.number_range
    pool_size = hi - lo + 1
    k = rules.pick_count
    if k <= 2:
        return 1
    max_unique_diffs = min(math.comb(k, 2), max(1, pool_size - 1))
    return max(1, max_unique_diffs - (k - 1))


def compute_hygiene_thresholds(rules: DrawRules, level: HygieneLevel) -> HygieneThresholds:
    """
    Derive game-agnostic combinatorial hygiene thresholds analytically from `DrawRules`.

    Uses exact hypergeometric / finite-population moments (no hardcoded 6/60 constants):
      - Sum mean:  mu = k * (lo + hi) / 2
      - Sum var:   sigma^2 = k * ((N^2 - 1) / 12) * ((N - k) / (N - 1))
      - Parity:    hypergeometric mean & std of odd count in pool [lo..hi]
      - AC value:  ratio of exact theoretical AC_max(N, k)
      - Consecutive run limit: density-aware scaling for sparse vs. high-density games
    """
    lo, hi = rules.number_range
    n_pool = hi - lo + 1
    k = rules.pick_count

    expected_sum = k * (lo + hi) / 2.0
    if n_pool > 1 and n_pool > k:
        sum_var = k * ((n_pool ** 2 - 1) / 12.0) * ((n_pool - k) / (n_pool - 1))
    else:
        sum_var = 0.0
    sum_std = math.sqrt(max(sum_var, 0.0))

    # Hypergeometric parity moments
    pool_odds = sum(1 for x in range(lo, hi + 1) if x % 2 != 0)
    p_odd = pool_odds / n_pool if n_pool > 0 else 0.5
    expected_odd = k * p_odd
    if n_pool > 1 and n_pool > k:
        odd_var = k * p_odd * (1.0 - p_odd) * ((n_pool - k) / (n_pool - 1))
    else:
        odd_var = 0.0
    odd_std = math.sqrt(max(odd_var, 0.0))

    ac_max = compute_max_ac(rules)
    density = k / n_pool if n_pool > 0 else 0.1

    if level == HygieneLevel.OFF:
        min_possible_sum = sum(range(lo, lo + k))
        max_possible_sum = sum(range(hi - k + 1, hi + 1))
        return HygieneThresholds(
            level=level,
            sum_min=min_possible_sum,
            sum_max=max_possible_sum,
            expected_sum=expected_sum,
            sum_std=sum_std,
            odd_min=0,
            odd_max=k,
            ac_min=0,
            ac_max=ac_max,
            max_consecutive=k,
            require_non_low_contrarian=False,
        )

    if level == HygieneLevel.STRICT:
        z_sum = 1.0
        odd_margin = max(1, int(math.floor(1.0 * odd_std + 0.5)))
        ac_ratio = 0.75
        if density < 0.25:
            max_consec = 2
        elif density < 0.50:
            max_consec = 3
        else:
            max_consec = max(4, int(round(density * 8)))
        require_contrarian = True
    else:  # BALANCED
        z_sum = 1.5
        odd_margin = max(1, int(math.ceil(1.5 * odd_std)))
        ac_ratio = 0.60
        if density < 0.25:
            max_consec = 3
        elif density < 0.50:
            max_consec = 4
        else:
            max_consec = max(5, int(round(density * 10)))
        require_contrarian = False

    sum_min = max(sum(range(lo, lo + k)), int(math.floor(expected_sum - z_sum * sum_std)))
    sum_max = min(sum(range(hi - k + 1, hi + 1)), int(math.ceil(expected_sum + z_sum * sum_std)))

    odd_min = max(0, int(math.floor(expected_odd - odd_margin)))
    odd_max = min(k, int(math.ceil(expected_odd + odd_margin)))
    # Never allow all-odd or all-even when k >= 3 and pool has both
    if k >= 3 and 0 < pool_odds < n_pool:
        odd_min = max(1, odd_min)
        odd_max = min(k - 1, odd_max)

    ac_min = max(1, int(round(ac_ratio * ac_max))) if ac_max > 1 else 0

    return HygieneThresholds(
        level=level,
        sum_min=sum_min,
        sum_max=sum_max,
        expected_sum=expected_sum,
        sum_std=sum_std,
        odd_min=odd_min,
        odd_max=odd_max,
        ac_min=ac_min,
        ac_max=ac_max,
        max_consecutive=max_consec,
        require_non_low_contrarian=require_contrarian,
    )


def _max_consecutive_run(sorted_nums: Sequence[int]) -> int:
    if not sorted_nums:
        return 0
    best = 1
    run = 1
    for i in range(1, len(sorted_nums)):
        if sorted_nums[i] == sorted_nums[i - 1] + 1:
            run += 1
            if run > best:
                best = run
        else:
            run = 1
    return best


def compute_contrarian_score(numbers: Sequence[int], rules: DrawRules, ac_value: int, ac_max: int) -> Tuple[float, str]:
    """
    Game-agnostic Anti-Crowding / Contrarian score in [0, 1].

    Combines:
      1. Calendar/birthday anti-bias (active only when pool max > 31)
      2. Arithmetic Complexity ratio (non-pattern spread)
      3. Terminal-digit diversity (avoids crowded same-ending picks)
    """
    sorted_nums = sorted(numbers)
    k = len(sorted_nums)
    lo, hi = rules.number_range
    if k == 0:
        return 0.0, "Low"

    components: List[float] = []

    # 1. AC spread component (universal)
    ac_ratio = min(1.0, ac_value / max(ac_max, 1))
    components.append(ac_ratio)

    # 2. Birthday/calendar anti-crowding (only meaningful when pool extends beyond 31)
    if hi > 31:
        above_31 = sum(1 for n in sorted_nums if n > 31)
        expected_above_31 = k * (hi - 31) / max(1, hi - lo + 1)
        # Score >= 0.7 when meeting or exceeding natural share above 31
        bday_ratio = min(1.0, above_31 / max(expected_above_31, 1e-6))
        components.append(min(1.0, 0.35 + 0.65 * bday_ratio))

    # 3. Last-digit diversity (universal)
    unique_last_digits = len({n % 10 for n in sorted_nums})
    expected_unique = min(10, k)
    digit_ratio = unique_last_digits / max(expected_unique, 1)
    components.append(digit_ratio)

    score = sum(components) / len(components)
    if score >= 0.70:
        label = "High"
    elif score >= 0.45:
        label = "Medium"
    else:
        label = "Low"
    return round(score, 3), label


def evaluate_ticket_xray(
    numbers: Sequence[int],
    rules: DrawRules,
    thresholds: HygieneThresholds,
    bonus: Optional[Sequence[int]] = None,
) -> TicketXRay:
    """Compute the full 3-Second Ticket X-Ray profile for any valid ticket."""
    sorted_nums = sorted(int(x) for x in numbers)
    sorted_bonus = sorted(int(x) for x in (bonus or []))
    total_sum = sum(sorted_nums)
    odd_count = sum(1 for n in sorted_nums if n % 2 != 0)
    even_count = len(sorted_nums) - odd_count
    ac_val = get_ac_value(sorted_nums)
    ac_max = thresholds.ac_max
    max_consec = _max_consecutive_run(sorted_nums)
    c_score, c_label = compute_contrarian_score(sorted_nums, rules, ac_val, ac_max)

    sum_ok = thresholds.sum_min <= total_sum <= thresholds.sum_max
    parity_ok = thresholds.odd_min <= odd_count <= thresholds.odd_max
    ac_ok = ac_val >= thresholds.ac_min
    consecutive_ok = max_consec <= thresholds.max_consecutive
    contrarian_ok = (not thresholds.require_non_low_contrarian) or (c_label != "Low")

    failed: List[str] = []
    if thresholds.level != HygieneLevel.OFF:
        if not sum_ok:
            failed.append("sum_range")
        if not parity_ok:
            failed.append("parity")
        if not ac_ok:
            failed.append("ac_value")
        if not consecutive_ok:
            failed.append("consecutive_run")
        if not contrarian_ok:
            failed.append("contrarian_crowding")

    return TicketXRay(
        numbers=sorted_nums,
        bonus=sorted_bonus,
        total_sum=total_sum,
        odd_count=odd_count,
        even_count=even_count,
        ac_value=ac_val,
        ac_max=ac_max,
        max_consecutive=max_consec,
        contrarian_score=c_score,
        contrarian_label=c_label,
        sum_ok=sum_ok,
        parity_ok=parity_ok,
        ac_ok=ac_ok,
        consecutive_ok=consecutive_ok,
        contrarian_ok=contrarian_ok,
        hygiene_passed=(len(failed) == 0),
        failed_reasons=failed,
        jackpot_odds=rules.jackpot_odds,
    )


def _normalize_scores(raw_scores: Dict[int, float], rules: DrawRules) -> Dict[int, float]:
    """Normalize a per-number score dict cleanly onto [0.05, 1.0] across the exact DrawRules range."""
    lo, hi = rules.number_range
    pool = list(range(lo, hi + 1))
    vals = [float(raw_scores.get(n, 0.0)) for n in pool]
    vmin = min(vals)
    vmax = max(vals)
    span = vmax - vmin
    if span <= 1e-12:
        return {n: 0.5 for n in pool}
    return {n: 0.05 + 0.95 * ((float(raw_scores.get(n, vmin)) - vmin) / span) for n in pool}


def _weighted_sample_without_replacement(
    scores: Dict[int, float],
    k: int,
    temperature: float,
    rng: random.Random,
) -> List[int]:
    """Sample k unique numbers without replacement using softmax-temperature weights."""
    items = list(scores.keys())
    if k >= len(items):
        return sorted(items[:k])

    temp = max(temperature, 1e-4)
    logits = [scores[n] / temp for n in items]
    max_logit = max(logits)
    weights = [math.exp(l - max_logit) for l in logits]

    chosen: List[int] = []
    pool_items = list(items)
    pool_weights = list(weights)

    for _ in range(k):
        total = sum(pool_weights)
        if total <= 0:
            idx = rng.randrange(len(pool_items))
        else:
            r = rng.random() * total
            acc = 0.0
            idx = len(pool_items) - 1
            for i, w in enumerate(pool_weights):
                acc += w
                if r <= acc:
                    idx = i
                    break
        chosen.append(pool_items.pop(idx))
        pool_weights.pop(idx)

    return sorted(chosen)


def _sample_bonus_balls(rules: DrawRules, rng: random.Random) -> List[int]:
    """Sample bonus/power balls strictly from DrawRules (empty if bonus_count == 0)."""
    if rules.bonus_count <= 0 or not rules.bonus_range:
        return []
    blo, bhi = rules.bonus_range
    b_pool = list(range(blo, bhi + 1))
    count = min(rules.bonus_count, len(b_pool))
    return sorted(rng.sample(b_pool, count))


def sample_pure_random_ticket(rules: DrawRules, rng: Optional[random.Random] = None) -> Tuple[List[int], List[int]]:
    """
    Generate a Pure Random ticket using OS hardware cryptographic entropy (`secrets.SystemRandom`)
    by default, or a provided RNG for deterministic testing.
    """
    active_rng = rng if rng is not None else secrets.SystemRandom()
    lo, hi = rules.number_range
    pool = list(range(lo, hi + 1))
    numbers = sorted(active_rng.sample(pool, rules.pick_count))
    bonus = _sample_bonus_balls(rules, active_rng)
    return numbers, bonus


def _score_lens(
    lens: LensSpec,
    df: pd.DataFrame,
    rules: DrawRules,
    rng: random.Random,
) -> Dict[int, float]:
    """Produce a normalized score vector over rules.number_range for a single lens."""
    lo, hi = rules.number_range
    pool = list(range(lo, hi + 1))

    if lens.is_random:
        raw = {n: rng.random() for n in pool}
        return _normalize_scores(raw, rules)

    strategy = get_strategy(lens.name)
    if df.empty:
        raw = {n: 0.5 for n in pool}
    else:
        raw = strategy.score(df, rules)
    return _normalize_scores(raw, rules)


def _select_with_hygiene(
    scores: Dict[int, float],
    rules: DrawRules,
    thresholds: HygieneThresholds,
    temperature: float,
    rng: random.Random,
    max_candidates: int = 120,
) -> Tuple[TicketXRay, HygieneAudit]:
    """
    Sample candidate tickets from `scores` (WITHOUT mutating `scores`) and apply
    Orthodox Combinatorial Hygiene, tracking prune counts and reasons.
    """
    prune_counter: Counter[str] = Counter()
    evaluated = 0
    best_fallback: Optional[TicketXRay] = None
    best_fallback_failures = 999

    attempts = 1 if thresholds.level == HygieneLevel.OFF else max_candidates

    for _ in range(attempts):
        evaluated += 1
        nums = _weighted_sample_without_replacement(scores, rules.pick_count, temperature, rng)
        bonus = _sample_bonus_balls(rules, rng)
        xray = evaluate_ticket_xray(nums, rules, thresholds, bonus=bonus)

        if xray.hygiene_passed:
            audit = HygieneAudit(
                level=thresholds.level,
                thresholds=thresholds,
                candidates_evaluated=evaluated,
                pruned_count=evaluated - 1,
                prune_reasons=dict(prune_counter),
                relaxed_fallback=False,
            )
            return xray, audit

        for reason in xray.failed_reasons:
            prune_counter[reason] += 1

        if len(xray.failed_reasons) < best_fallback_failures:
            best_fallback = xray
            best_fallback_failures = len(xray.failed_reasons)

    # Graceful non-blank fallback when Strict hygiene prunes all sampled candidates
    assert best_fallback is not None
    audit = HygieneAudit(
        level=thresholds.level,
        thresholds=thresholds,
        candidates_evaluated=evaluated,
        pruned_count=evaluated,
        prune_reasons=dict(prune_counter),
        relaxed_fallback=True,
    )
    return best_fallback, audit


def _load_local_draws(game_id: str, limit: Optional[int]) -> pd.DataFrame:
    """Offline-first local draw archive loader via engine.modules.storage."""
    try:
        from engine.modules.storage import storage
        df = storage.load_draws(game_id)
        if df is not None and not df.empty:
            if limit is not None and limit > 0:
                return df.tail(limit).reset_index(drop=True)
            return df.reset_index(drop=True)
    except Exception:
        pass
    return pd.DataFrame(columns=["draw_id", "date", "numbers", "bonus"])


def run_observatory(
    game_id: str,
    lenses_spec: str = DEFAULT_LENSES,
    altitude: Altitude = Altitude.EXPLORER,
    hygiene: HygieneLevel = HygieneLevel.BALANCED,
    temperature: float = 0.85,
    limit: Optional[int] = 250,
    budget_used: int = 1,
    budget_cap: int = 6,
    max_candidates: int = 120,
    seed: Optional[int] = None,
    df_override: Optional[pd.DataFrame] = None,
) -> ObservatoryResult:
    """
    Execute a full game-agnostic Observatory thin-slice session.

    Parameters
    ----------
    game_id : str
        Canonical game slug or alias (e.g. 'br/mega-sena', 'br/lotofacil', 'us/powerball').
    lenses_spec : str
        Weighted lens blend string (e.g. 'markov:50,weighted:30,random:20').
    altitude : Altitude
        Progressive disclosure level: ritual | explorer | lab.
    hygiene : HygieneLevel
        Orthodox Combinatorial Hygiene level: off | balanced | strict.
    temperature : float
        Softmax sampling temperature for candidate generation.
    limit : int | None
        Recent draw history window loaded from local archive.
    budget_used / budget_cap : int
        Responsible-play fun-budget counter.
    max_candidates : int
        Maximum candidates evaluated before hygiene relaxes gracefully.
    seed : int | None
        Optional deterministic seed for testing; defaults to OS hardware `secrets.SystemRandom()`.
    df_override : pd.DataFrame | None
        Optional pre-loaded DataFrame (for unit tests).
    """
    game = game_registry.get_game(game_id)
    if game is None:
        available = [g.id for g in game_registry.list_games(only_available=True)[:10]]
        raise ValueError(
            f"Unknown game '{game_id}'. Examples from registry: {', '.join(available)}"
        )

    canonical_id = game.id
    rules = game.to_rules()
    vendor_label = resolve_vendor_label(canonical_id, game)
    lenses = parse_lens_spec(lenses_spec)

    # Use OS hardware cryptographic randomness by default; seeded PRNG only when requested
    rng: random.Random = random.Random(seed) if seed is not None else secrets.SystemRandom()

    df = df_override if df_override is not None else _load_local_draws(canonical_id, limit)

    # Score each lens over rules.number_range
    per_lens_scores: Dict[str, Dict[int, float]] = {}
    for lens in lenses:
        per_lens_scores[lens.name] = _score_lens(lens, df, rules, rng)

    # Coalesce weighted blend — immutable vector (hygiene NEVER mutates this!)
    lo, hi = rules.number_range
    coalesced_scores: Dict[int, float] = {}
    for n in range(lo, hi + 1):
        coalesced_scores[n] = sum(
            lens.weight * per_lens_scores[lens.name][n] for lens in lenses
        )

    thresholds = compute_hygiene_thresholds(rules, hygiene)

    # Generate primary coalesced ticket with non-destructive hygiene auditing
    primary_xray, hygiene_audit = _select_with_hygiene(
        scores=coalesced_scores,
        rules=rules,
        thresholds=thresholds,
        temperature=temperature,
        rng=rng,
        max_candidates=max_candidates,
    )

    # Generate Pure Random (OS Hardware) baseline ticket for Spaghetti Comparison
    base_nums, base_bonus = sample_pure_random_ticket(rules, rng=rng)
    baseline_xray = evaluate_ticket_xray(base_nums, rules, thresholds, bonus=base_bonus)

    primary_set = set(primary_xray.numbers)
    spaghetti_rows: List[SpaghettiRow] = [
        SpaghettiRow(
            label="Coalesced Blend",
            category="patchbay",
            is_baseline=False,
            is_coalesced=True,
            xray=primary_xray,
            overlap_with_coalesced=len(primary_set),
        ),
        SpaghettiRow(
            label="Pure Random (OS Hardware)",
            category="Baseline (Ref)",
            is_baseline=True,
            is_coalesced=False,
            xray=baseline_xray,
            overlap_with_coalesced=len(primary_set & set(baseline_xray.numbers)),
        ),
    ]

    # Add individual non-random lenses so Explorer/Lab users see multi-lens divergence
    for lens in lenses:
        if lens.is_random:
            continue
        lens_nums = _weighted_sample_without_replacement(
            per_lens_scores[lens.name], rules.pick_count, temperature, rng
        )
        lens_bonus = _sample_bonus_balls(rules, rng)
        lens_xray = evaluate_ticket_xray(lens_nums, rules, thresholds, bonus=lens_bonus)
        spaghetti_rows.append(
            SpaghettiRow(
                label=f"Lens: {lens.name}",
                category=lens.category,
                is_baseline=False,
                is_coalesced=False,
                xray=lens_xray,
                overlap_with_coalesced=len(primary_set & set(lens_xray.numbers)),
            )
        )

    return ObservatoryResult(
        game_id=canonical_id,
        game_name=game.name,
        vendor_label=vendor_label,
        rules=rules,
        altitude=altitude,
        hygiene=hygiene,
        lenses=lenses,
        coalesced_scores=dict(coalesced_scores),
        per_lens_scores=per_lens_scores,
        primary_xray=primary_xray,
        baseline_xray=baseline_xray,
        spaghetti_rows=spaghetti_rows,
        hygiene_audit=hygiene_audit,
        budget_used=budget_used,
        budget_cap=budget_cap,
        draws_loaded=len(df),
        temperature=temperature,
    )
