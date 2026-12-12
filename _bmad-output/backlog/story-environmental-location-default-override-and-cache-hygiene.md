---
type: story
title: "environmental commands default to draw location, accept custom coords, and ignore runtime caches"
context:
  - "engine/cli/main.py"
  - "engine/cli/commands/suggest.py"
  - "engine/cli/commands/seed_audit.py"
  - "engine/cli/commands/genetic_wheel.py"
  - "engine/cli/commands/detect_patterns.py"
  - "engine/cli/commands/scan.py"
  - "engine/cli/commands/news.py"
  - "engine/modules/esoteric_pipeline.py"
  - ".gitignore"
after: []
refined: false
hitl: false
risk: low
---

<!-- Unrefined backlog story captured from live session on 2026-12-12. Requirement IDs are local REQ-xx until refined and approved. -->

# environmental commands default to draw location, accept custom coords, and ignore runtime caches

## Description

Commands that fetch weather, solar, or seismic context (`suggest --weather-seed`, `seed-audit`, `genetic-wheel`, `detect-patterns`, `scan`, and `news`) do not share one location resolver and do not let the user override coordinates from the CLI. `suggest.py` resolves the physical draw site through `_resolve_draw_location()` (adapter -> registry -> country capital -> Greenwich), whereas `seed_audit.py`, `genetic_wheel.py`, `detect_patterns.py`, `scan.py`, and `news.py` still fall back to hardcoded São Paulo coordinates `(-23.5505, -46.6333)`. In addition, Open-Meteo and NOAA runtime caches (`data/weather_*.json`, `data/solar_k_index.json`) are tracked on `main`, so every `--weather-seed` run dirties the Git working tree with location-specific cache files.

This story unifies the draw-location default across all environmental commands, adds an optional runtime coordinate override (so a user can seed from where tickets are played or picked without hardcoding or leaking personal coordinates), and removes runtime weather/solar caches from tracked Git history on `main`.

## Requirements

- **REQ-01 — Single shared draw-location resolver:** Extract `_resolve_draw_location(adapter, lottery)` into a shared engine helper and call it from `suggest`, `seed-audit`, `genetic-wheel`, `detect-patterns`, `scan`, and `news` (removing all hardcoded `(-23.5505, -46.6333)` fallbacks).
- **REQ-02 — Draw-site default preserved:** WHEN no custom coordinates are supplied, every environmental command shall default to the game's physical draw location (adapter -> registry `(draw_lat, draw_lon)` -> country capital -> neutral Greenwich fallback).
- **REQ-03 — CLI coordinate override:** Add an optional `--coords "<lat>,<lon>"` option on `suggest`, `seed-audit`, `genetic-wheel`, `detect-patterns`, and `scan` that overrides the draw location for that run.
- **REQ-04 — Coordinate validation:** IF `--coords` is malformed or out of range (`lat` not in `[-90, 90]` or `lon` not in `[-180, 180]`), THEN the command shall exit with a clear error message and status code 1.
- **REQ-05 — Optional local-only config fallback:** Allow an optional default location in git-ignored `personal.local.yaml` (precedence: `--coords` CLI flag -> `personal.local.yaml` -> official draw site).
- **REQ-06 — No-PII redaction in exports and logs:** WHEN a user supplies custom coordinates (via `--coords` or `personal.local.yaml`), exported Markdown/JSON/CSV reports and `data/*.jsonl` logs shall redact custom coordinates as `[REDACTED PII]` rather than persisting personal GPS coordinates to disk.
- **REQ-07 — Runtime environmental cache hygiene:** Stop tracking local runtime environmental caches (`data/weather_*.json`, `data/solar_k_index.json`, `data/cache/seismic_*.json`) on `main` and add matching patterns to `.gitignore` so `--weather-seed` for any location leaves `git status` clean.
- **REQ-08 — Multi-archetype verification:** Verify default location resolution and `--coords` override across at least 3 distinct game archetypes (`br/mega-sena` 6/60, `br/lotofacil` 15/25, `us/powerball` 5/69+1/26) plus a game without explicit coordinates.
- **REQ-09 — Scientific honesty:** Any displayed seed/context panel shall keep stating that environmental coordinates affect only deterministic seed reproducibility and do not change fair-draw win probability.

## Invariants & Boundaries

- Must not change: deterministic seed output when running with the official draw location and no `--coords` override for games that already used `adapter.get_draw_location()`.
- Must not break: `origin/data` nightly draw snapshot sync in `.github/workflows/web-data-sync.yml` (which force-pushes only `draws/*.json` and `feed-probe-report.json`).
- Must not persist: user-supplied coordinates in tracked files, committed reports, or `data/*.jsonl` logs (strictly bound by `docs/agents/pii-policy.md` and `scripts/check_no_pii.py`).
- Out of scope: adding weather or solar snapshots to `origin/data` unless a future Web Edition feature explicitly requires them in CI.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-02 | Search `engine/cli/commands/` for `-23.55` | Zero hardcoded São Paulo fallbacks outside BR adapter definitions | Automated check / grep |
| REQ-02, REQ-08 | Run shared resolver for `br/mega-sena`, `br/lotofacil`, `us/powerball`, and a coordinate-less game | Resolves each game's draw site or neutral fallback accurately | Automated pytest |
| REQ-03 | `seed-audit br/mega-sena --coords "40.7128,-74.0060"` (stubbed HTTP) | Uses `(40.7128, -74.0060)` for environmental fetch and seed | Automated CliRunner test |
| REQ-04 | `seed-audit br/mega-sena --coords "999,0"` and `--coords "abc"` | Prints validation error and exits with code 1 | Automated CliRunner test |
| REQ-05, REQ-06 | `suggest br/mega-sena --weather-seed --coords "40.7128,-74.0060" --export-md <tmp>` | Exported file redacts custom coords (`[REDACTED PII]`); `check_no_pii.py` passes | Automated pytest |
| REQ-07 | Run `suggest br/mega-sena --weather-seed` after untracking cache files | `git status` shows no dirty `data/weather_*.json` or `data/solar_k_index.json` | Automated / CLI check |

## References

- source — `engine/cli/commands/suggest.py` (`_resolve_draw_location`, lines 57-80)
- source — `engine/cli/commands/seed_audit.py` (line 37), `genetic_wheel.py` (line 87), `detect_patterns.py` (line 379), `scan.py` (line 174), `news.py` (line 95)
- workflow — `.github/workflows/web-data-sync.yml` (orphan `data` branch scope)
- policy — `docs/agents/pii-policy.md` (exact home GPS coordinates are PII)
- policy — `docs/agents/game-compatibility.md` (no jurisdiction-specific hardcoded fallbacks in core)

## Notes

- Captured on 2026-12-12 after dropping `chore(data): refresh solar k-index and weather cache` from `main`.
- User preference noted on 2026-12-12: keep the official draw site (where the game is drawn) as the default, while allowing optional user customization for where tickets are played/picked, and avoid committing local weather/solar cache churn to `main`.
