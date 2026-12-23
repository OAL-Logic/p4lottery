"""
Bolão Opportunity CLI (`p4lottery bolao`)
=========================================
Subcommands for assisted passive capture, exact opportunity ranking,
cross-draw empirical benchmarking, and read-only Chrome DevTools inspection.
"""

from __future__ import annotations

import json
import signal
import unicodedata
from dataclasses import asdict
from pathlib import Path
from typing import Annotated, Any, Optional

import typer
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from engine.modules.bolao import (
    BolaoEvaluation,
    BolaoQuota,
    DrawPrizeProfile,
    benchmark_structures,
    compare_across_games,
    get_reference_prize_profile,
    load_historical_prize_profile,
    rank_boloes,
)
from engine.modules.dispatch.caixa_bolao import (
    generate_devtools_inspector_js,
    load_captured_boloes,
    normalize_game_id,
    run_assisted_capture,
)

bolao_app = typer.Typer(
    name="bolao",
    help="🎯 Bolão opportunity analysis: passive capture, fee/EV ranking, cross-draw benchmarks, and DevTools helper.",
    no_args_is_help=True,
)

console = Console()


def _norm_text(value: str) -> str:
    s = unicodedata.normalize("NFKD", str(value or ""))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return " ".join(s.upper().split())


def _parse_int_csv(raw: Optional[str]) -> Optional[list[int]]:
    if not raw:
        return None
    nums: list[int] = []
    for part in raw.replace(";", ",").split(","):
        p = part.strip()
        if p.isdigit():
            nums.append(int(p))
    return nums or None


def _resolve_capture_game_slug(game: str, special: bool) -> str:
    g = (game or "all").strip().lower()
    if g in ("all", "todos"):
        return "all"
    if "virada" in g:
        return "mega-da-virada"
    canonical = normalize_game_id(g) or g
    if special and canonical in ("br/mega-sena", "mega-sena"):
        return "mega-da-virada"
    if canonical.startswith("br/"):
        return canonical.split("/", 1)[1]
    return g


def _fmt_odds(prob: float) -> str:
    if prob <= 0:
        return "-"
    return "1 in " + f"{round(1.0 / prob):,}"


def _fmt_pct(val: Optional[float], decimals: int = 1) -> str:
    if val is None:
        return "-"
    return f"{val * 100:.{decimals}f}%"


def _verdict_style(verdict: str, compact: bool = False) -> str:
    if compact:
        return {
            "LOW_FEE_ELITE": "[bold green]ELITE[/bold green]",
            "GOOD_OPPORTUNITY": "[green]GOOD[/green]",
            "FAIR_STANDARD": "[yellow]FAIR[/yellow]",
            "HIGH_FEE_DRAG": "[red]HI-FEE[/red]",
            "DUPLICATE_WASTE": "[bold red]DUP![/bold red]",
            "FACE_MISMATCH": "[bold magenta]FACE![/bold magenta]",
            "SOLD_OUT": "[dim]SOLD[/dim]",
        }.get(verdict, verdict)
    return {
        "LOW_FEE_ELITE": "[bold green]LOW_FEE_ELITE[/bold green]",
        "GOOD_OPPORTUNITY": "[green]GOOD_OPPORTUNITY[/green]",
        "FAIR_STANDARD": "[yellow]FAIR_STANDARD[/yellow]",
        "HIGH_FEE_DRAG": "[red]HIGH_FEE_DRAG[/red]",
        "DUPLICATE_WASTE": "[bold red]DUPLICATE_WASTE[/bold red]",
        "FACE_MISMATCH": "[bold magenta]FACE_MISMATCH[/bold magenta]",
        "SOLD_OUT": "[dim]SOLD_OUT[/dim]",
    }.get(verdict, verdict)


@bolao_app.command("capture")
def bolao_capture(
    game: Annotated[str, typer.Option("--game", "-g", help="Game id or slug (e.g. br/mega-sena, mega-da-virada, br/lotofacil, all).")] = "mega-da-virada",
    special: Annotated[bool, typer.Option("--special", help="Open special draw tab (e.g. Mega da Virada for br/mega-sena).")] = False,
    profile_dir: Annotated[str, typer.Option("--profile-dir", help="Persistent Playwright profile directory.")] = ".scratch/browser_session",
    out: Annotated[str, typer.Option("--out", "--output-dir", help="Output directory (or .json file path) for redacted captures.")] = ".scratch/bolao_captures",
    max_minutes: Annotated[float, typer.Option("--max-minutes", help="Maximum capture session duration in minutes.")] = 30.0,
    auto_crawl: Annotated[bool, typer.Option("--auto-crawl", help="Automatically paginate Bolão listings and open read-only details after manual login.")] = False,
    max_pages: Annotated[int, typer.Option("--max-pages", help="Maximum Bolão listing pages to crawl when --auto-crawl is enabled.")] = 10,
    auto_rank: Annotated[bool, typer.Option("--auto-rank", help="Immediately rank captured bolões after capture ends.")] = False,
) -> None:
    """🕵️ Passively capture Caixa Bolão listings & viewed details (assisted: visible browser, manual login)."""
    if hasattr(signal, "SIGALRM"):
        signal.alarm(0)

    out_path = Path(out)
    export_json_file: Optional[Path] = None
    if out_path.suffix.lower() == ".json":
        export_json_file = out_path
        capture_dir = out_path.parent / f"{out_path.stem}_session"
    else:
        capture_dir = out_path

    game_slug = _resolve_capture_game_slug(game, special)
    mode_label = f"assisted auto-crawl (max {max_pages} pages, read-only)" if auto_crawl else "passive capture"
    console.print(
        Panel.fit(
            f"[bold cyan]Assisted Bolão Capture ({mode_label})[/bold cyan]\n"
            f"Game target: [bold]{game_slug}[/bold]\n"
            f"Profile:     {Path(profile_dir).resolve()}\n"
            f"Output dir:  {capture_dir.resolve()}\n"
            f"Safeguards:  visible browser (headless=False), manual login, PII redacted, zero checkout clicks.",
            border_style="cyan",
        )
    )

    cap_kwargs: dict[str, Any] = {
        "output_dir": capture_dir,
        "profile_dir": profile_dir,
        "game": game_slug,
        "max_minutes": max_minutes,
    }
    if auto_crawl:
        cap_kwargs["auto_crawl"] = True
        cap_kwargs["max_pages"] = max_pages
    summary = run_assisted_capture(**cap_kwargs)

    if export_json_file is not None:
        normalized = load_captured_boloes([capture_dir])
        export_json_file.parent.mkdir(parents=True, exist_ok=True)
        export_json_file.write_text(
            json.dumps({"quotas": normalized, "capture_summary": summary}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        console.print(f"[green]✓ Combined normalized capture written to {export_json_file} ({len(normalized)} bolões).[/green]")

    crawl_stats = summary.get("crawl_stats")
    crawl_note = ""
    if isinstance(crawl_stats, dict):
        crawl_note = (
            f", {crawl_stats.get('pages_crawled', 0)} pages crawled, "
            f"{crawl_stats.get('details_opened', 0)} detail modals opened"
        )
    console.print(
        f"[bold green]Capture finished[/bold green] ({summary.get('stop_reason', 'done')}): "
        f"{len(summary.get('saved_files', []))} API files, {summary.get('dom_snapshots_count', 0)} DOM detail snapshots{crawl_note}."
    )

    if auto_rank:
        rank_target = str(export_json_file if export_json_file is not None else capture_dir)
        bolao_rank(paths=[rank_target], game=game)


@bolao_app.command("rank")
def bolao_rank(
    paths: Annotated[Optional[list[str]], typer.Argument(help="Capture files or directories to evaluate.")] = None,
    game: Annotated[Optional[str], typer.Option("--game", "-g", help="Filter by game id or slug (e.g. br/mega-sena, br/lotofacil).")] = None,
    max_fee: Annotated[Optional[float], typer.Option("--max-fee", help="Maximum service fee fraction (e.g. 0.20 for 20%).")] = None,
    min_numbers: Annotated[int, typer.Option("--min-numbers", help="Minimum marked numbers per bet (e.g. 8, 10, 15).")] = 0,
    max_quota_price: Annotated[Optional[float], typer.Option("--max-quota-price", "--max-price", help="Maximum quota price including fee.")] = None,
    require_unique_combos: Annotated[bool, typer.Option("--require-unique-combos", help="Exclude bolões with duplicate base combinations.")] = False,
    retailer: Annotated[Optional[list[str]], typer.Option("--retailer", "--loterica", help="Filter by retailer code or name fragment (repeatable).")] = None,
    city: Annotated[Optional[str], typer.Option("--city", help="Filter by city fragment (accent-insensitive).")] = None,
    target_numbers: Annotated[Optional[str], typer.Option("--target-numbers", help="Comma-separated numbers to track overlap.")] = None,
    sort_by: Annotated[str, typer.Option("--sort-by", help="Sort metric: opportunity | efficiency | fee | ev | chance | price")] = "opportunity",
    include_sold_out: Annotated[bool, typer.Option("--include-sold-out", help="Include bolões with 0 available quotas.")] = False,
    only_with_bets: Annotated[bool, typer.Option("--only-with-bets", help="Show only bolões whose bet numbers were captured via details/DOM.")] = False,
    special: Annotated[bool, typer.Option("--special", help="Force special-draw historical profile (e.g. Mega da Virada) for EV modeling.")] = False,
    jackpot: Annotated[Optional[float], typer.Option("--jackpot", help="Override estimated jackpot pool for EV calculations.")] = None,
    volume_combos: Annotated[Optional[float], typer.Option("--volume-combos", help="Override estimated total base combinations bet.")] = None,
    db: Annotated[str, typer.Option("--db", help="Path to local DuckDB historical database.")] = "data/lottery.db",
    top: Annotated[int, typer.Option("--top", help="Maximum rows to display.")] = 25,
    json_out: Annotated[Optional[str], typer.Option("--json-out", help="Optional path to export ranked evaluations as JSON.")] = None,
) -> None:
    """🏆 Rank captured bolões by fee efficiency, duplicate waste, cascade EV, and anti-crowding."""
    input_paths = paths or [".scratch/bolao_captures"]
    existing_paths = [Path(p) for p in input_paths if Path(p).exists()]
    if not existing_paths:
        console.print(f"[red]✗ No capture files or directories found in: {', '.join(input_paths)}[/red]")
        raise typer.Exit(1)

    raw_items = load_captured_boloes(
        existing_paths,
        game_filter=game,
        retailer_filters=retailer or None,
    )

    if city:
        city_norm = _norm_text(city)
        raw_items = [q for q in raw_items if city_norm in _norm_text(q.get("city", ""))]

    quotas_by_id: dict[str, BolaoQuota] = {}
    quotas: list[BolaoQuota] = []
    for item in raw_items:
        q = BolaoQuota(**item)
        if special:
            q.is_special_draw = True
        if jackpot is not None and jackpot > 0:
            q.estimated_jackpot = float(jackpot)
        quotas.append(q)
        quotas_by_id[q.bolao_id] = q

    # Load empirical historical prize profiles (falling back to statutory/reference
    # profiles so --jackpot and --volume-combos always apply, and keying special draws
    # under "{gid}:special" so mixed regular + special captures never collide).
    db_path = Path(db) if Path(db).exists() else None
    prize_profiles: dict[str, DrawPrizeProfile] = {}
    game_keys = {(q.game_id, q.is_special_draw) for q in quotas}
    for gid, is_spec in game_keys:
        prof = load_historical_prize_profile(gid, special_only=is_spec, db_path=db_path)
        if prof is None:
            prof = get_reference_prize_profile(gid, special_only=is_spec)
        if prof is not None:
            if jackpot is not None and jackpot > 0:
                prof.jackpot_pool_estimate = float(jackpot)
                if prof.tier_prizes:
                    top_tier = max(prof.tier_prizes)
                    prof.tier_prizes[top_tier] = float(jackpot)
            if volume_combos is not None and volume_combos > 0:
                prof.estimated_total_bets = float(volume_combos)
            profile_key = f"{gid}:special" if is_spec else gid
            prize_profiles[profile_key] = prof

    target_list = _parse_int_csv(target_numbers)
    evals: list[BolaoEvaluation] = rank_boloes(
        quotas,
        prize_profiles=prize_profiles,
        min_numbers=min_numbers,
        max_price=max_quota_price,
        max_fee_pct=max_fee,
        include_sold_out=include_sold_out,
        target_numbers=target_list,
        sort_by=sort_by,
    )

    if require_unique_combos:
        evals = [e for e in evals if e.duplicate_combos == 0]
    if only_with_bets:
        evals = [e for e in evals if bool(quotas_by_id.get(e.bolao_id) and quotas_by_id[e.bolao_id].bets)]

    unique_games = sorted({e.game_name for e in evals})
    unique_draws = sorted({(e.contest, e.is_special_draw) for e in evals})
    header_tags: list[str] = []
    if len(unique_games) == 1:
        header_tags.append(unique_games[0])
    if len(unique_draws) == 1 and unique_draws[0][0] is not None:
        c_num, c_spec = unique_draws[0]
        header_tags.append(f"Draw {c_num}{'*' if c_spec else ''}")
    header_suffix = f" [{' · '.join(header_tags)}]" if header_tags else ""
    with_bets_count = sum(1 for e in evals if quotas_by_id.get(e.bolao_id) and quotas_by_id[e.bolao_id].bets)

    console.print(
        f"[bold cyan]Bolão Opportunity Ranking{header_suffix}[/bold cyan] — "
        f"{len(raw_items)} captured, [bold]{len(evals)}[/bold] matching "
        f"({with_bets_count} with captured numbers, sorted by [yellow]{sort_by}[/yellow])"
    )
    if not evals:
        console.print("[yellow]No bolões matched your filter criteria.[/yellow]")
        if json_out:
            Path(json_out).parent.mkdir(parents=True, exist_ok=True)
            Path(json_out).write_text("[]", encoding="utf-8")
        return

    show_game_col = len(unique_games) > 1
    show_draw_col = len(unique_draws) > 1
    table = Table(show_header=True, header_style="bold cyan", box=box.SIMPLE_HEAVY, pad_edge=False, padding=(0, 1))
    table.add_column("#", justify="right", no_wrap=True)
    if show_game_col:
        table.add_column("Game", no_wrap=True)
    if show_draw_col:
        table.add_column("Draw", justify="right", no_wrap=True)
    table.add_column("Struct", justify="right", no_wrap=True)
    table.add_column("Cotas", justify="right", no_wrap=True)
    table.add_column("Price", justify="right", no_wrap=True)
    table.add_column("Fee", justify="right", no_wrap=True)
    table.add_column("P(Any)", justify="right", no_wrap=True)
    table.add_column("ROI", justify="right", no_wrap=True)
    table.add_column(">31", justify="right", no_wrap=True)
    table.add_column("Scr", justify="right", no_wrap=True)
    table.add_column("Verd", no_wrap=True)

    displayed = evals[:top]
    for idx, ev in enumerate(displayed, start=1):
        struct = f"{ev.n_bets}x{ev.n_numbers}"
        if ev.n_bonus:
            struct += f"+{ev.n_bonus}"
        if ev.duplicate_combos > 0:
            struct += f"(-{ev.duplicate_combos}d)"
        draw_str = str(ev.contest or "-") + ("*" if ev.is_special_draw else "")
        ev_roi_str = f"{ev.ev_roi_pct:+.0f}%" if ev.ev_roi_pct is not None else "-"
        gt31_str = f"{ev.frac_above_31 * 100:.0f}%" if ev.frac_above_31 is not None else "-"
        row_cells = [str(idx)]
        if show_game_col:
            row_cells.append(ev.game_name[:10])
        if show_draw_col:
            row_cells.append(draw_str)
        row_cells.extend([
            struct,
            f"{ev.available_quotas}/{ev.total_quotas}",
            f"{ev.quota_total_price:,.2f}",
            _fmt_pct(ev.fee_pct, 1),
            _fmt_pct(ev.p_any_prize_bolao, 2),
            ev_roi_str,
            gt31_str,
            f"{ev.opportunity_score:.1f}",
            _verdict_style(ev.verdict, compact=True),
        ])
        table.add_row(*row_cells)

    console.print(table)

    # Show exact captured numbers & anti-crowding audit for displayed bolões that have bets
    detailed_rows = [
        (idx, ev, quotas_by_id[ev.bolao_id].bets)
        for idx, ev in enumerate(displayed, start=1)
        if ev.bolao_id in quotas_by_id and quotas_by_id[ev.bolao_id].bets
    ]
    if detailed_rows:
        console.print("[bold cyan]Captured Numbers & Anti-Crowding Breakdown[/bold cyan]")
        for idx, ev, bets_list in detailed_rows:
            gt31 = f"{ev.frac_above_31 * 100:.1f}%" if ev.frac_above_31 is not None else "-"
            run_str = f"max_run={ev.max_consecutive_run}" if ev.max_consecutive_run is not None else ""
            dups_str = f"unique={ev.unique_combos}/{ev.total_combos}" if ev.unique_combos is not None else f"combos={ev.total_combos}"
            console.print(
                f"  [bold]#{idx}[/bold] {ev.n_bets}x{ev.n_numbers} (R$ {ev.quota_total_price:,.2f}, {ev.available_quotas}/{ev.total_quotas}) | "
                f"[bold]{ev.anti_crowding_subspace}[/bold] (>31: {gt31}, {run_str}, {dups_str})"
            )
            if bets_list and len(bets_list) <= 3:
                for b_i, bet in enumerate(bets_list, start=1):
                    nums_s = " ".join(f"{n:02d}" for n in bet)
                    console.print(f"     bet {b_i}: [{nums_s}]")
            elif bets_list:
                nums_s = " ".join(f"{n:02d}" for n in bets_list[0])
                console.print(f"     bet 1/{len(bets_list)}: [{nums_s}] (+{len(bets_list) - 1} more bets)")

    console.print(
        "[dim]* Special draw. Efficiency = (unique combos × base price × draws) / total paid (≤ 1.000). "
        "A bolão never increases EV over a zero-fee direct bet; lower fee and anti-crowding reduce drag.[/dim]"
    )

    if json_out:
        out_file = Path(json_out)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        payload = [asdict(e) for e in evals]
        out_file.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        console.print(f"[green]✓ Exported {len(payload)} evaluations to {out_file}.[/green]")


@bolao_app.command("benchmark")
def bolao_benchmark(
    game: Annotated[str, typer.Option("--game", "-g", help="Primary game to benchmark (default: br/mega-sena).")] = "br/mega-sena",
    db: Annotated[str, typer.Option("--db", help="Path to DuckDB historical database.")] = "data/lottery.db",
    special: Annotated[bool, typer.Option("--special/--no-special", help="Use special-draw profile (e.g. Mega da Virada) for primary game.")] = True,
    jackpot: Annotated[Optional[float], typer.Option("--jackpot", help="Override jackpot pool estimate for primary scenario.")] = None,
    volume_combos: Annotated[Optional[float], typer.Option("--volume-combos", help="Override estimated base combinations bet.")] = None,
    fee: Annotated[Optional[float], typer.Option("--fee", help="Evaluate a single service fee fraction (e.g. 0.10) instead of sweep.")] = None,
    cross_game: Annotated[bool, typer.Option("--cross-game/--no-cross-game", help="Include cross-draw comparison across other Caixa games.")] = True,
    json_out: Annotated[Optional[str], typer.Option("--json-out", help="Optional path to export benchmark JSON.")] = None,
) -> None:
    """📊 Benchmark bolão structures & fees across Mega da Virada, regular draws, and other games."""
    canonical_game = normalize_game_id(game) or game
    db_path = Path(db) if Path(db).exists() else None

    profile = load_historical_prize_profile(canonical_game, special_only=special, db_path=db_path)
    if profile is None:
        profile = get_reference_prize_profile(canonical_game, special_only=special)
    if profile is not None:
        if jackpot is not None and jackpot > 0:
            profile.jackpot_pool_estimate = float(jackpot)
            if profile.tier_prizes:
                top_tier = max(profile.tier_prizes)
                profile.tier_prizes[top_tier] = float(jackpot)
        if volume_combos is not None and volume_combos > 0:
            profile.estimated_total_bets = float(volume_combos)

    fee_rates = (float(fee),) if fee is not None else (0.0, 0.10, 0.20, 0.35)
    rows = benchmark_structures(
        game_id=canonical_game,
        fee_rates=fee_rates,
        prize_profile=profile,
        special_draw=special,
        db_path=db_path,
    )

    header_label = profile.label if profile else f"{canonical_game} ({'special' if special else 'regular'})"
    console.print(Panel.fit(f"[bold cyan]Bolão Structure & Fee Benchmark[/bold cyan]\nScenario: [bold]{header_label}[/bold]", border_style="cyan"))

    if profile is not None:
        console.print(
            f"  Sample draws: [bold]{profile.sample_size}[/bold] | "
            f"Est. jackpot pool: [bold]R$ {profile.jackpot_pool_estimate:,.0f}[/bold] | "
            f"Est. combos bet: [bold]{profile.estimated_total_bets:,.0f}[/bold]"
        )
        tiers_str = ", ".join(f"tier {t}: R$ {v:,.2f}" for t, v in sorted(profile.tier_prizes.items(), reverse=True))
        console.print(f"  Prize table:  {tiers_str}\n")

    table = Table(show_header=True, header_style="bold cyan", box=box.SIMPLE_HEAVY, pad_edge=False)
    table.add_column("Structure")
    table.add_column("Combos", justify="right")
    table.add_column("Fee", justify="right")
    table.add_column("Quota", justify="right")
    table.add_column("Eff", justify="right")
    table.add_column("P(Jackpot)", justify="right")
    table.add_column("P(Any)", justify="right")
    table.add_column("Bolão ROI", justify="right")
    table.add_column("Direct ROI", justify="right")
    table.add_column("Verdict")

    for row in rows:
        ev_roi = f"{row['ev_roi_pct']:+.1f}%" if row.get("ev_roi_pct") is not None else "-"
        dir_roi = f"{row['direct_bet_roi_pct']:+.1f}%" if row.get("direct_bet_roi_pct") is not None else "-"
        table.add_row(
            str(row["structure"]),
            f"{row['total_combos']:,}",
            f"{row['fee_rate'] * 100:.0f}%",
            f"{row['quota_total_price']:,.2f}",
            f"{row['efficiency']:.3f}" if row.get("efficiency") is not None else "-",
            _fmt_odds(row["p_jackpot_bolao"]),
            _fmt_pct(row.get("p_any_prize_bolao"), 2),
            ev_roi,
            dir_roi,
            _verdict_style(str(row["verdict"])),
        )
    console.print(table)

    comparison_data: Optional[dict[str, Any]] = None
    if cross_game:
        comparison_data = compare_across_games(db_path=db_path)
        console.print("\n[bold cyan]Cross-Draw & Cross-Game Benchmark Examples[/bold cyan]")
        cg_table = Table(show_header=True, header_style="bold cyan", box=box.SIMPLE_HEAVY, pad_edge=False)
        cg_table.add_column("Scenario")
        cg_table.add_column("Src")
        cg_table.add_column("N", justify="right")
        cg_table.add_column("Base", justify="right")
        cg_table.add_column("Jackpot Odds", justify="right")
        cg_table.add_column("P(Any) 1x", justify="right")
        cg_table.add_column("Unfolded P(Any)", justify="right")
        cg_table.add_column("0% ROI", justify="right")
        cg_table.add_column("35% ROI", justify="right")

        for entry in comparison_data.get("entries", []):
            r0 = entry.get("direct_ev_roi_pct")
            r35 = entry.get("bolao_35pct_fee_roi_pct")
            raw_label = str(entry.get("game_name", entry.get("game_id")))
            label = (
                raw_label
                .replace(" (historical special draws)", "")
                .replace(" (regular draws)", " (Regular)")
                .replace(" (statutory reference)", "")
            )
            src = "db" if entry.get("profile_source") == "historical_db" else "ref"
            unfolded_n = entry.get("unfolded_example_n")
            unfolded_p = entry.get("p_any_prize_unfolded_example")
            unfolded_str = (
                f"n={unfolded_n}: {_fmt_pct(unfolded_p, 1)}"
                if unfolded_n and unfolded_p is not None
                else "-"
            )
            odds_val = entry.get("jackpot_odds")
            odds_str = f"1:{round(odds_val):,}" if odds_val else "-"
            cg_table.add_row(
                label,
                src,
                str(entry.get("sample_size", 0)),
                f"{entry.get('ticket_price', 0.0):.2f}",
                odds_str,
                _fmt_pct(entry.get("p_any_prize_single_bet"), 2),
                unfolded_str,
                f"{r0:+.1f}%" if r0 is not None else "-",
                f"{r35:+.1f}%" if r35 is not None else "-",
            )
        console.print(cg_table)

    if json_out:
        out_file = Path(json_out)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        out_file.write_text(
            json.dumps(
                {
                    "primary_game": canonical_game,
                    "special": special,
                    "profile": asdict(profile) if profile else None,
                    "structures": rows,
                    "cross_game": comparison_data,
                },
                indent=2,
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )
        console.print(f"[green]✓ Exported benchmark JSON to {out_file}.[/green]")


@bolao_app.command("devtools")
def bolao_devtools(
    game: Annotated[str, typer.Option("--game", "-g", help="Game id or slug (default: mega-da-virada).")] = "mega-da-virada",
    min_numbers: Annotated[int, typer.Option("--min-numbers", help="Minimum marked numbers per bet.")] = 7,
    max_fee: Annotated[float, typer.Option("--max-fee", help="Maximum service fee fraction (e.g. 0.25 for 25%).")] = 0.25,
    out: Annotated[Optional[str], typer.Option("--out", help="Write JS snippet to a file instead of stdout.")] = None,
) -> None:
    """🛠️ Generate a read-only Chrome DevTools inspection snippet (zero checkout clicks)."""
    js = generate_devtools_inspector_js(game=game, max_fee_pct=max_fee, min_numbers=min_numbers)
    if out:
        out_path = Path(out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(js, encoding="utf-8")
        console.print(f"[green]✓ Read-only Chrome DevTools snippet written to {out_path}.[/green]")
    else:
        typer.echo(js)
