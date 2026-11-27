"""
Observatory Command 🔭
======================
Thin-slice Exploratory Global Lottery Observatory subcommand inside `./p4lottery`.

Delivers:
  - 3-Altitude Progressive Disclosure (`--altitude ritual|explorer|lab`)
  - Modular Lens Patchbay (`--lenses "markov:50,weighted:30,random:20"`)
  - Orthodox Combinatorial Hygiene (`--hygiene off|balanced|strict`)
  - 3-Second Ticket X-Ray matching `DESIGN.md` Warm Observatory ANSI palette
    with `--plain` / `NO_COLOR` fallback
  - Spaghetti Comparison vs. Pure Random (OS Hardware)
"""

from __future__ import annotations

import math
import os
from typing import Annotated, List, Optional

import typer
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from engine.modules.observatory import (
    DEFAULT_LENSES,
    Altitude,
    HygieneLevel,
    ObservatoryResult,
    TicketXRay,
    run_observatory,
)


# DESIGN.md Warm Observatory Semantic ANSI Palette (Dark Terminal 24-bit parity)
PALETTE = {
    "primary": "#93A5FD",      # Luminous periwinkle-indigo (headers, game tags)
    "accent": "#FF8254",       # Warm solar coral (coalesced signal, bonus balls)
    "pass": "#4AD6C5",         # Clear mint-teal (hygiene pass ✓)
    "warning": "#FBBF24",      # Warm amber (notices, relaxed fallback)
    "error": "#F87171",        # Soft coral-red (hygiene fail ✗)
    "muted": "#B2A6C4",        # Soft lavender-gray (odds reality, metadata)
    "border": "#655972",       # Quiet hairline border
    "ink": "#FAF5EE",          # Warm chalk primary foreground
}


def _make_console(plain: bool) -> Console:
    """Create a Rich Console honoring --plain and NO_COLOR environment variable."""
    use_plain = plain or bool(os.environ.get("NO_COLOR"))
    if use_plain:
        return Console(no_color=True, highlight=False, color_system=None)
    return Console(highlight=False)


def _format_ball_width(rules_max: int) -> int:
    return max(2, len(str(rules_max)))


def _format_balls_with_tags(xray: TicketXRay, rules_max: int, plain: bool) -> Text:
    """Render sorted Specimen Balls with colorblind-safe ODD/EVN (and BON) tags."""
    width = _format_ball_width(rules_max)
    out = Text()
    for idx, n in enumerate(xray.numbers):
        if idx > 0:
            out.append("  ")
        tag = "ODD" if n % 2 != 0 else "EVN"
        num_str = f"{n:0{width}d}"
        if plain:
            out.append(f"{num_str}({tag})")
        else:
            out.append(num_str, style=f"bold {PALETTE['ink']}")
            out.append(f"[{tag}]", style=PALETTE["muted"])

    if xray.bonus:
        out.append("  + ")
        for idx, b in enumerate(xray.bonus):
            if idx > 0:
                out.append(" ")
            b_tag = "ODD" if b % 2 != 0 else "EVN"
            b_str = f"{b:02d}"
            if plain:
                out.append(f"BON:{b_str}({b_tag})")
            else:
                out.append(f"BON {b_str}", style=f"bold {PALETTE['accent']}")
                out.append(f"[{b_tag}]", style=PALETTE["muted"])
    return out


def _format_compact_numbers(xray: TicketXRay, rules_max: int) -> str:
    """Compact sorted numbers string for Spaghetti Comparison rows."""
    width = _format_ball_width(rules_max)
    main = " ".join(f"{n:0{width}d}" for n in xray.numbers)
    if xray.bonus:
        bon = " ".join(f"{b:02d}" for b in xray.bonus)
        return f"{main} + [{bon}]"
    return main


def _format_lens_blend(result: ObservatoryResult) -> str:
    parts = []
    for lens in result.lenses:
        pct_str = f"{lens.pct:.0f}%" if lens.pct == int(lens.pct) else f"{lens.pct:.1f}%"
        label = "Hardware RNG" if lens.is_random else f"{lens.name} ({lens.category})"
        parts.append(f"{pct_str} {label}")
    return " + ".join(parts)


def _status_mark(ok: bool, plain: bool) -> Text:
    sym = "✓" if ok else "✗"
    if plain:
        return Text(sym)
    color = PALETTE["pass"] if ok else PALETTE["error"]
    return Text(sym, style=f"bold {color}")


def _render_ticket_xray(result: ObservatoryResult, console: Console, plain: bool) -> None:
    """Render the 3-Second Ticket X-Ray card (CAP-5, DESIGN.md)."""
    xray = result.primary_xray
    hygiene_label = result.hygiene.value.capitalize()
    alt_label = result.altitude.value.capitalize()
    _, hi = result.rules.number_range

    header_title = (
        f"TICKET X-RAY [{result.game_id} | {hygiene_label} Hygiene | {alt_label}]"
    )

    body = Text()

    # Game & Vendor Header
    body.append("Game       : ", style="" if plain else f"bold {PALETTE['primary']}")
    body.append(
        f"{result.game_name} ({result.vendor_label}) · "
        f"{result.rules.pick_count}/{result.rules.number_range[1] - result.rules.number_range[0] + 1}"
        + (
            f" + {result.rules.bonus_count}/{result.rules.bonus_range[1] - result.rules.bonus_range[0] + 1}"
            if result.rules.bonus_count > 0 and result.rules.bonus_range
            else ""
        )
        + "\n",
        style="" if plain else PALETTE["ink"],
    )

    # Lens Blend
    body.append("Lens Blend : ", style="" if plain else f"bold {PALETTE['primary']}")
    body.append(_format_lens_blend(result) + "\n", style="" if plain else PALETTE["ink"])

    # Specimen Balls with ODD/EVN tags
    body.append("Numbers    : ", style="" if plain else f"bold {PALETTE['primary']}")
    body.append_text(_format_balls_with_tags(xray, hi, plain))
    body.append("\n")

    # Hygiene Strip (Sum / Parity / AC / Contrarian)
    body.append("Hygiene    : ", style="" if plain else f"bold {PALETTE['primary']}")
    body.append(f"Sum {xray.total_sum} ")
    body.append_text(_status_mark(xray.sum_ok, plain))
    body.append(f"  |  Odd/Even {xray.odd_count}:{xray.even_count} ")
    body.append_text(_status_mark(xray.parity_ok, plain))
    body.append(f"  |  AC {xray.ac_value}/{xray.ac_max} ")
    body.append_text(_status_mark(xray.ac_ok, plain))
    body.append(f"  |  Contrarian: {xray.contrarian_label} ({xray.contrarian_score:.2f}) ")
    body.append_text(_status_mark(xray.contrarian_ok, plain))
    body.append("\n")

    # Hygiene Prune summary (non-destructive)
    audit = result.hygiene_audit
    if result.hygiene != HygieneLevel.OFF:
        body.append("Signal     : ", style="" if plain else f"bold {PALETTE['accent']}")
        if audit.relaxed_fallback:
            body.append(
                f"Strict Hygiene pruned all {audit.candidates_evaluated} candidates — "
                "showing closest candidate (try --hygiene balanced or resample).\n",
                style="" if plain else PALETTE["warning"],
            )
        else:
            n_lenses = len(result.lenses)
            reason_bits = ", ".join(f"{k}:{v}" for k, v in sorted(audit.prune_reasons.items()))
            reason_clause = f" ({reason_bits})" if reason_bits else ""
            body.append(
                f"{n_lenses} lens(es) coalesced · {audit.pruned_count} extreme candidate(s) pruned"
                f"{reason_clause} · scorer weights unchanged.\n",
                style="" if plain else PALETTE["ink"],
            )

    # Exact Hypergeometric Odds & Fun Budget Reality Bar
    body.append("Reality    : ", style="" if plain else f"bold {PALETTE['muted']}")
    body.append(
        f"Exact jackpot odds 1 in {xray.jackpot_odds:,} "
        f"(Entertainment · Fun budget {result.budget_used}/{result.budget_cap})",
        style="" if plain else PALETTE["muted"],
    )

    title_text = Text(
        header_title,
        style="" if plain else f"bold {PALETTE['primary']}",
    )

    panel = Panel(
        body,
        title=title_text,
        title_align="left",
        border_style="none" if plain else PALETTE["accent"],
        box=box.SQUARE,
        padding=(0, 1),
    )
    console.print(panel)


def _render_spaghetti_comparison(result: ObservatoryResult, console: Console, plain: bool) -> None:
    """Render the Spaghetti Comparison matrix (Coalesced Blend vs. Pure Random OS Hardware)."""
    _, hi = result.rules.number_range
    show_lab = result.altitude == Altitude.LAB

    table_title = Text(
        "Spaghetti Comparison — Coalesced Blend vs. Pure Random (OS Hardware)",
        style="" if plain else f"bold {PALETTE['primary']}",
    )

    table = Table(
        title=table_title,
        title_justify="left",
        box=box.SIMPLE_HEAD,
        border_style="" if plain else PALETTE["border"],
        header_style="" if plain else f"bold {PALETTE['primary']}",
        show_edge=False,
        pad_edge=False,
        padding=(0, 1),
        expand=True,
    )

    table.add_column("Lens", justify="left", ratio=2)
    table.add_column("Numbers (Sorted)", justify="left", ratio=3, overflow="fold")
    table.add_column("Sum", justify="right", no_wrap=True)
    table.add_column("O:E", justify="right", no_wrap=True)
    table.add_column("AC", justify="right", no_wrap=True)
    table.add_column("Contrarian", justify="left", no_wrap=True)
    table.add_column("Hygiene", justify="left", no_wrap=True)
    if show_lab:
        table.add_column("Ovlp", justify="right", no_wrap=True)

    for row in result.spaghetti_rows:
        x = row.xray
        hygiene_str = "PASS ✓" if x.hygiene_passed else "PRUNED ✗"
        row_style = ""
        if not plain:
            if row.is_coalesced:
                row_style = f"bold {PALETTE['accent']}"
            elif row.is_baseline:
                row_style = PALETTE["pass"]
            else:
                row_style = PALETTE["ink"]

        lens_label = (
            f"{row.label} [{row.category}]"
            if row.is_baseline
            else row.label
        )

        cells: List[str] = [
            lens_label,
            _format_compact_numbers(x, hi),
            str(x.total_sum),
            f"{x.odd_count}:{x.even_count}",
            f"{x.ac_value}/{x.ac_max}",
            x.contrarian_label,
            hygiene_str,
        ]
        if show_lab:
            cells.append(f"{row.overlap_with_coalesced}/{result.rules.pick_count}")

        table.add_row(*cells, style=row_style)

    console.print(table)


def _render_lab_telemetry(result: ObservatoryResult, console: Console, plain: bool) -> None:
    """Render Altitude 3 (Lab) telemetry: H0, DrawRules thresholds, and raw coalesced weights."""
    th = result.hygiene_audit.thresholds
    scores = result.coalesced_scores
    lo, hi = result.rules.number_range
    width = _format_ball_width(hi)

    # Shannon entropy of normalized coalesced score distribution
    total_s = sum(scores.values()) or 1.0
    probs = [v / total_s for v in scores.values() if v > 0]
    entropy_bits = -sum(p * math.log2(p) for p in probs)
    max_entropy_bits = math.log2(max(len(scores), 1))

    top_items = sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))[:10]
    top_str = "  ".join(f"{n:0{width}d}:{w:.3f}" for n, w in top_items)

    lines = [
        f"Null Hypothesis (H0) : Uniform hypergeometric draw over [{lo}..{hi}] (pick {result.rules.pick_count}) — no lens guarantees an edge.",
        f"Local Archive        : {result.draws_loaded:,} cached draws loaded offline | Temp={result.temperature:.2f}",
        f"Hygiene Thresholds   : Level={th.level.value} | Sum=[{th.sum_min}..{th.sum_max}] (mu={th.expected_sum:.1f}, sigma={th.sum_std:.1f}) | Odd=[{th.odd_min}..{th.odd_max}] | AC>={th.ac_min}/{th.ac_max} | MaxConsec<={th.max_consecutive}",
        f"Hygiene Audit        : Evaluated={result.hygiene_audit.candidates_evaluated} | Pruned={result.hygiene_audit.pruned_count} | Reasons={result.hygiene_audit.prune_reasons or {'none': 0}}",
        f"Scorer Distribution  : Entropy={entropy_bits:.3f}/{max_entropy_bits:.3f} bits | Top-10 Coalesced Weights (unmutated): {top_str}",
    ]

    panel = Panel(
        "\n".join(lines),
        title=(
            "LAB TELEMETRY (Altitude 3)"
            if plain
            else f"[bold {PALETTE['primary']}]LAB TELEMETRY (Altitude 3)[/]"
        ),
        border_style="none" if plain else PALETTE["border"],
        box=box.SQUARE,
        padding=(0, 1),
    )
    console.print(panel)


def render_observatory_result(result: ObservatoryResult, console: Console, plain: bool = False) -> None:
    """Render an ObservatoryResult respecting the active 3-Altitude disclosure level."""
    # Altitude 1 (Ritual): Only the 3-Second Ticket X-Ray card — zero statistical clutter.
    _render_ticket_xray(result, console, plain=plain)

    if result.altitude == Altitude.RITUAL:
        return

    # Altitude 2 (Explorer) & Altitude 3 (Lab): Add Spaghetti Comparison
    _render_spaghetti_comparison(result, console, plain=plain)

    # Altitude 3 (Lab): Add Null Hypothesis, DrawRules hygiene bounds & raw weights
    if result.altitude == Altitude.LAB:
        _render_lab_telemetry(result, console, plain=plain)


def observatory(
    lottery: Annotated[str, typer.Argument(help="Lottery slug or alias (e.g. br/mega-sena, br/lotofacil, us/powerball)")],
    altitude: Annotated[
        Altitude,
        typer.Option("--altitude", "-a", help="Progressive disclosure altitude: ritual | explorer | lab"),
    ] = Altitude.EXPLORER,
    lenses: Annotated[
        str,
        typer.Option(
            "--lenses",
            "-l",
            help="Weighted Modular Lens Patchbay blend (e.g. 'markov:50,weighted:30,random:20').",
        ),
    ] = DEFAULT_LENSES,
    hygiene: Annotated[
        HygieneLevel,
        typer.Option("--hygiene", "-H", help="Orthodox Combinatorial Hygiene level: off | balanced | strict"),
    ] = HygieneLevel.BALANCED,
    temperature: Annotated[
        float,
        typer.Option("--temp", "-t", help="Sampling temperature (>0; lower = sharper lens weights)"),
    ] = 0.85,
    limit: Annotated[
        Optional[int],
        typer.Option("--limit", "-L", help="Use only the N most recent cached draws"),
    ] = 250,
    budget_used: Annotated[
        int,
        typer.Option("--budget-used", help="Current fun-budget ticket counter"),
    ] = 1,
    budget_cap: Annotated[
        int,
        typer.Option("--budget-cap", help="Voluntary fun-budget ticket cap"),
    ] = 6,
    plain: Annotated[
        bool,
        typer.Option("--plain", help="Disable ANSI colors (plain ASCII/text fallback; also honors NO_COLOR)"),
    ] = False,
    seed: Annotated[
        Optional[int],
        typer.Option("--seed", help="Optional deterministic seed (default uses OS hardware secrets)"),
    ] = None,
) -> None:
    """🔭 Exploratory Global Lottery Observatory — 3-Altitude Lens Patchbay, Ticket X-Ray & Spaghetti Comparison."""
    console = _make_console(plain=plain)
    effective_plain = plain or bool(os.environ.get("NO_COLOR"))

    try:
        result = run_observatory(
            game_id=lottery,
            lenses_spec=lenses,
            altitude=altitude,
            hygiene=hygiene,
            temperature=temperature,
            limit=limit,
            budget_used=budget_used,
            budget_cap=budget_cap,
            seed=seed,
        )
    except ValueError as exc:
        console.print(f"Error: {exc}")
        raise typer.Exit(1)

    render_observatory_result(result, console, plain=effective_plain)
