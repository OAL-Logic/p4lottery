---
title: "Architecture Spine — p4lottery Exploratory Global Lottery Observatory"
name: p4lottery Exploratory Global Lottery Observatory
type: architecture-spine
purpose: build-substrate
altitude: feature
paradigm: Hexagonal (Ports & Adapters) with Dual-Layer Scoring/Pruning Pipeline
scope: Multi-surface Observatory evolution across CLI/TUI, PySide6 Desktop Cockpit, Responsive Web Observatory, and Expo Mobile Draw-Day Handoff
status: final
created: '2026-11-27'
updated: '2026-11-27'
binds:
  - CAP-1
  - CAP-2
  - CAP-3
  - CAP-4
  - CAP-5
  - CAP-6
  - CAP-7
  - CAP-8
sources:
  - _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/SPEC.md
  - _bmad-output/initiative-lottery-engine/tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/observatory-concepts.md
  - DESIGN.md
  - EXPERIENCE.md
  - AGENTS.md
  - docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
  - docs/adr/0005-fringe-crazy-theories-and-popperian-falsification.md
companions:
  - .memlog.md
---

# Architecture Spine — p4lottery Exploratory Global Lottery Observatory

## Design Paradigm

**Hexagonal (Ports & Adapters)** centered on `engine/` as the single authoritative headless domain core, coupled with a **Dual-Layer Scoring → Pruning Pipeline** (`ADR-0005`).

- **Domain Core (`engine/`):** Owns all game rules (`DrawRules`, `GameDefinition`), lens scoring, combinatorial hygiene pruning, budget wheels, Popperian falsification, Paper League state, CSV permutation testing, and PII-free export rendering.
- **Inbound Surface Adapters:**
  - `engine/cli/` + `engine/tui/` — Canonical `./p4lottery` (`lottery`) CLI and interactive Rich TUI studio (in-process).
  - `desktop/src/` — Native PySide6 Desktop Cockpit (in-process via `EngineBridge`).
  - `engine/api/` (+ optional `gateway/` Go reverse proxy) — Localhost FastAPI sidecar serving the Responsive Web Observatory.
  - `app/` — Expo React Native codebase serving both **Responsive Web Observatory** (`react-native-web` via `engine/api/`) and **Expo Mobile Draw-Day Companion** (offline-first consumer of PII-free local Handoff Relay payloads).
- **Outbound Infrastructure Adapters:** `engine/adapters/<country_code>/` (jurisdiction draw feeds), `engine/modules/storage.py` (DuckDB draw archive), `engine/modules/paper_league.py` (SQLite WAL arena state), `engine/modules/export_cards.py` (MD/PNG/ANSI), and opt-in `ExternalSeriesFetcher` plugins.

## Invariants & Rules

```mermaid
flowchart TD
    subgraph Surfaces["Inbound Surface Adapters (Zero Domain Logic)"]
        CLI["CLI / Rich TUI (./p4lottery)"]
        Desktop["PySide6 Desktop Cockpit (desktop/)"]
        Web["Responsive Web Observatory (app/ web)"]
        Mobile["Expo Mobile Companion (app/ native)"]
    end

    subgraph Transport["Local Transport & Handoff"]
        Bridge["EngineBridge (in-process)"]
        API["FastAPI Sidecar (engine/api/)"]
        GW["Go Gateway Proxy (gateway/, optional)"]
        Relay["Local Handoff Relay (QR / LAN / JSON)"]
    end

    subgraph Core["Authoritative Domain Core (engine/)"]
        Domain["Patchbay, Hygiene, X-Ray, Arena, SDK, Exporters"]
        Ports["Abstract Ports (DrawRules, BaseStrategy, Fetcher)"]
    end

    subgraph Outbound["Outbound Adapters & Local Stores"]
        Adapters["Jurisdiction Adapters (engine/adapters/br,us,eu)"]
        DuckDB["Draw Archive & Forensic Ledger (DuckDB)"]
        SQLite["Arena & Paper League Store (SQLite WAL)"]
        Files["Bundled CSVs & Recipes (data/samples, JSON/TOML)"]
    end

    CLI --> Domain
    Desktop --> Bridge --> Domain
    Web --> API --> Domain
    Web -.-> GW --> API
    CLI -.-> Relay
    Desktop -.-> Relay
    Web -.-> Relay
    Relay --> Mobile

    Domain --> Ports
    Ports --> Adapters
    Ports --> DuckDB
    Ports --> SQLite
    Ports --> Files
```

### AD-1 — Single Headless Core & Multi-Surface Topology `[ADOPTED]`

- **Binds:** `all` (`CAP-1`–`CAP-8`, `AGENTS.md` Single Canonical CLI)
- **Prevents:** Business logic drift across 4 UI surfaces, parallel CLI entrypoints outside `./p4lottery`, or introducing a fourth standalone web frontend framework.
- **Rule:** All computational logic (lens blending, hygiene pruning, hypergeometric odds, Popperian falsification, Paper League settlement, export redaction) lives exclusively in `engine/` and is exposed via `./p4lottery` (`engine/cli/main.py`). `desktop/` calls `engine/` in-process via `EngineBridge`; Responsive Web reuses `app/` (`react-native-web`) over `engine/api/` (and optionally `gateway/` for LAN/WebSocket telemetry); `tui/` (OpenTUI) remains an optional experimental shell and never forks domain logic. No standalone CLI entrypoints or shadow top-level packages may be created.

### AD-2 — PII-Free Local Mobile Draw-Day Handoff Relay

- **Binds:** `CAP-5`, `CAP-6`, `CAP-7`, `EXPERIENCE.md` Flow 1
- **Prevents:** Mandatory cloud accounts/servers, PII leakage onto mobile devices, or unverified ticket payloads.
- **Rule:** `Send to Mobile` serializes active `TicketXRay` items, Lens Blend metadata, Fun-Budget status, and Blind Taste Test lock state (`ALPHA`/`BETA` hashes) into a versioned JSON envelope (`schema: "p4.handoff.v1"`, `<= 2 KB` compressed for QR or local LAN POST/file drop) sealed with a SHA-256 receipt digest via `engine/modules/edge_pwa.py`. The envelope must pass the Zero-PII Redaction Gate (`AD-8`) before emission and contain zero personal numerology inputs, names, birth dates, or remote cloud tokens.

### AD-3 — Paper League & Arena Storage: SQLite WAL + JSON Snapshots (`CAP-6` Spike Resolution)

- **Binds:** `CAP-6`, `CAP-7`
- **Prevents:** DuckDB single-process write-lock collisions between concurrent CLI, Desktop, and FastAPI sessions, as well as JSON/TOML race conditions and brittle multi-draw settlement queries.
- **Rule:** Transactional Observatory state—**Lens Paper League** standings, multi-draw virtual entries, **Blind Taste Test** sealed/revealed envelopes, and **Fun-Budget** ledgers—is persisted in a dedicated local **SQLite database in WAL mode** (`data/observatory_arena.sqlite`, Python stdlib `sqlite3`, zero new dependencies), decoupled from the read-heavy DuckDB draw archive (`data/lottery.db`) and hash-chained forensic ledger (`data/forensic_ledger.duckdb`). Deterministic JSON snapshot export/import is provided for human inspection and Mobile Handoff; JSON/TOML files are reserved strictly for declarative user recipes and game bookmarks.

| Criterion | SQLite WAL (`observatory_arena.sqlite`) | JSON / TOML Session Files |
| --- | --- | --- |
| Concurrent CLI + Desktop + API access | Safe (WAL concurrent readers + busy timeout) | Unsafe (lost updates / partial writes) |
| Multi-draw Paper League settlement | ACID transactions + indexed SQL aggregation | O(N) full-file rewrite per draw |
| Blind Taste Test seal integrity | Atomic lock/reveal state transition | Fragile manual state mutation |
| Dependencies & offline posture | Python stdlib `sqlite3`, 100% local | Stdlib `json`/`tomllib`, 100% local |
| Human inspection / portability | Paired with JSON snapshot export | Native, but poor for relational queries |

### AD-4 — Dual-Layer Lens Patchbay & Non-Destructive Hygiene Pipeline `[ADOPTED]`

- **Binds:** `CAP-3`, `CAP-4`, `ADR-0005`
- **Prevents:** Combinatorial filters silently distorting scorer probability vectors, or speculative lenses masquerading as production ensembles without a Pure Random reference.
- **Rule:** Ticket generation executes in two strictly decoupled stages:
  1. **Layer 1 (Lens Patchbay Scorers):** Evaluates selected lenses—including selectable Pure Random entropy flavors (`/dev/urandom`, Lorenz chaos, local quantum sim, fractal noise), Statistical, Scientific-Paper, Esoteric, and Custom Plugins—into normalized per-number weight vectors over `DrawRules.number_range`, coalesced via weighted linear or entropic softmax blending.
  2. **Layer 2 (Orthodox Hygiene & Contrarian Pruning):** Applies `Off` / `Balanced` / `Strict` hypergeometric hygiene bounds and optional anti-crowding filters solely to candidate tickets *post-scoring*, returning exact prune counts and top prune reasons without mutating Layer 1 weights.
  Spaghetti Comparison always includes **Pure Random (OS `/dev/urandom`)** as an unremovable peer baseline row.

### AD-5 — Canonical Ticket X-Ray, 3-Altitude Projection & Zero-Hype Contract

- **Binds:** `CAP-2`, `CAP-5`, `CAP-7`, `DESIGN.md`, `EXPERIENCE.md`
- **Prevents:** Divergence between CLI/Desktop/Web/Mobile ticket readouts, state loss when switching altitudes, or predatory win-hype copy.
- **Rule:** `engine/` emits immutable `TicketXRay`, `SpaghettiComparison`, and `RealityGuardrail` DTOs containing exact hypergeometric odds (`DrawRules.jackpot_odds`), hygiene badges, contrarian score, and fun-budget utilization. The three altitudes (`Ritual`, `Explorer`, `Lab`) are stateless UI projection masks over the same active session—switching altitude never mutates the active game, lens weights, or budget cap. All surfaces enforce Zero-Hype copy and trigger the non-preachy Dome Shutter Cool-Down when fun-budget caps or lucky-streak thresholds trip, while keeping zero-money Paper League open.

### AD-6 — 30-Line Hypothesis Plugin SDK & Popperian Governance

- **Binds:** `CAP-8`, `ADR-0004`, `ADR-0005`
- **Prevents:** Boilerplate-heavy plugin authoring, game-hardcoded user scripts, or unverified user hypotheses leaking into production auto-ensembles.
- **Rule:** Custom hypothesis plugins register via a lightweight `@hypothesis_plugin(name, null_hypothesis, tier="fun")` decorator (or `BaseStrategy` subclass) implementing `score(df: pd.DataFrame, rules: DrawRules) -> dict[int, float]` in `<= 30` lines. The SDK loader enforces: (a) mandatory explicit `null_hypothesis` ($H_0$) string; (b) default `tier="fun"` isolated from `default`/`fast` production presets by `engine/modules/popperian_governance.py` unless Bonferroni-corrected $p < 0.01$ is certified; (c) strict output validation (all keys within `rules.number_range`, finite non-negative floats, 0-index and bonus-pool safe); and (d) automated multi-archetype verification across `br/mega-sena`, `br/lotofacil`, and `us/powerball`.

### AD-7 — Offline-Default External CSV Sandbox & Fetcher Plugin Isolation

- **Binds:** `CAP-8`, `ADR-0005`
- **Prevents:** Network calls during ticket generation/backtesting, flaky external APIs breaking core simulations, or silent failures on malformed CSVs.
- **Rule:** Core lag-correlation and permutation significance testing (`engine/modules/csv_sandbox.py`) executes 100% offline against bundled sample CSVs (`data/samples/*.csv`) or user-supplied local CSVs with strict schema validation (ISO date + numeric value columns). Opt-in external data fetchers (lunar, geomagnetic, weather, seismic) implement a separate `ExternalSeriesFetcher` port that is **never** called during scoring, backtesting, or wizard runs; fetchers execute only on explicit user invocation (`./p4lottery observatory fetch-series <fetcher>`) and persist sanitized CSVs to `data/cache/series/`. Offline runs seamlessly fall back to cached or bundled CSVs.

### AD-8 — Wave 1 PII-Free Experiment Card Export Pipeline `[ADOPTED]`

- **Binds:** `CAP-5`, `CAP-8`, `AGENTS.md` Zero-PII Policy
- **Prevents:** Raw PII (real names, birth dates, CPF/SSN, coordinates) leaking into shared syndicate cards or inconsistent rendering across formats.
- **Rule:** A single `engine/modules/export_cards.py` pipeline renders `ExperimentCard` and `TicketXRay` DTOs into **Markdown**, **PNG** (offscreen Matplotlib/Pillow using `DESIGN.md` Light/Dark tokens and `JetBrains Mono` tabular numerals), and **TUI ANSI** (Rich with automatic `NO_COLOR` / `--plain` ASCII fallback). Every rendered payload passes through a mandatory centralized PII Redaction Gate (`redact_pii()`, aligned with `scripts/check_no_pii.py`) before bytes are written to disk, stdout, clipboard, or Mobile Handoff. Reports committed to `reports/` must obey `reports/<country_code>/<game_slug>/` taxonomy.

### AD-9 — Universal Game Agnosticism & Assisted-Only Dispatch `[ADOPTED]`

- **Binds:** `CAP-1`, `ADR-0004`, `AGENTS.md`
- **Prevents:** Hardcoded pool sizes (`N=60`, `k=6`), 1-based indexing assumptions, or autonomous real-money wagering / CAPTCHA bypass.
- **Rule:** Every Observatory module operates strictly on `DrawRules`, `GameDefinition`, and `LotteryAdapter` with pluggable feature-hook overrides for game idiosyncrasies (e.g., Lotomania 00–99, Lotofácil 15/25 density, Powerball bonus pool). Every new feature must pass automated tests across `>= 3` archetypes (`br/mega-sena`, `br/lotofacil`, `us/powerball`). Browser bet-slip filling remains human-in-the-loop via `scripts/playwright_caixa_universal.py` scoped exclusively to `br/*`.

## Consistency Conventions

| Concern | Convention |
| --- | --- |
| Naming (entities, files, plugins) | `snake_case` Python modules in `engine/modules/` & `engine/cli/commands/`; `lottery_id` as `<country_code>/<game_slug>` (e.g., `br/mega-sena`, `us/powerball`); plugin slugs lowercase alphanumeric + underscore. |
| Data & formats (dates, numbers, envelopes) | UTC ISO-8601 dates (`YYYY-MM-DD`); zero-padded tabular ball formatting respecting `rules.number_range[0]`; versioned JSON envelopes (`schema: "p4.<name>.v1"`). |
| State & error handling | Pure functions for scoring/pruning; immutable `@dataclass(frozen=True)` DTOs across engine boundaries; SQLite WAL (`PRAGMA journal_mode=WAL; PRAGMA busy_timeout=5000;`); zero silent empty states (all-pruned or invalid-CSV return structured recovery actions). |
| Privacy & governance | Only approved generic mocks (`JANE DOE`, `1990-01-01`) in code/tests/docs; personal numerology inputs runtime-only or `*.local.yaml`; `python3 scripts/check_no_pii.py` and `popperian_governance.py` run in CI. |
| Visual & ANSI parity | All PNG/Desktop/Web/Mobile surfaces consume `DESIGN.md` Light (`#FAF4EA`) / Dark (`#15121F`) tokens; CLI/TUI maps semantic roles 1:1 with `NO_COLOR` / `--plain` fallback. |

## Stack

| Name | Version |
| --- | --- |
| Python | `>=3.11` |
| Typer | `>=0.12` |
| Rich | `>=13` |
| Pandas | `>=2.2` |
| NumPy | `>=1.26` |
| SciPy | `>=1.13` |
| DuckDB | `>=1.0` |
| SQLite3 | Python `>=3.11` stdlib (WAL mode) |
| FastAPI | `>=0.111` |
| PySide6 | `>=6.7` |
| Matplotlib | `>=3.9` |
| Expo | `~54.0.33` |
| React | `19.1.0` |
| React Native | `0.81.5` |
| react-native-web | `^0.21.0` |
| Go (Gateway) | `1.23.0` (`chi v5.2.5`) |
| OpenTUI (experimental shell) | `@opentui/core ^0.2.10` |

## Structural Seed

### Dual-Layer Pipeline & Plugin SDK Dataflow

```mermaid
flowchart LR
    Rules["DrawRules + History (DuckDB)"] --> Patchbay["Layer 1: Lens Patchbay"]
    Samples["Bundled / Cached CSVs"] --> Sandbox["CSV Lag & Permutation Sandbox"]
    Fetcher["Opt-in Fetcher Plugin (manual CLI only)"] -.->|writes local cache| Samples
    Sandbox --> Patchbay
    Plugin["30-Line Hypothesis Plugin (tier=fun, H0)"] -->|validated dict int->float| Patchbay
    Patchbay -->|normalized weight vector| Gen["Candidate & Budget Wheel Generator"]
    Gen --> Hygiene["Layer 2: Hygiene (Off/Balanced/Strict) + Contrarian"]
    Hygiene -->|prune counts + valid tickets| XRay["TicketXRay + SpaghettiComparison DTO"]
    XRay --> Export["PII Redaction Gate -> MD / PNG / ANSI / QR Relay"]
    XRay --> Arena["Popperian Arena (SQLite WAL)"]
```

### Arena & Paper League Entity Model (SQLite WAL)

```mermaid
erDiagram
    PAPER_LEAGUE ||--o{ LEAGUE_ENTRY : contains
    LEAGUE_ENTRY ||--o{ DRAW_SCORE : settles
    BLIND_TEST ||--o{ BLIND_SPECIMEN : masks
    FUN_BUDGET_LEDGER {
        string period_key PK
        string lottery_id
        int ticket_cap
        int tickets_used
    }
    PAPER_LEAGUE {
        string league_id PK
        string lottery_id
        string created_at
    }
    LEAGUE_ENTRY {
        string entry_id PK
        string league_id FK
        string lens_recipe_json
        string hygiene_level
    }
    DRAW_SCORE {
        string entry_id FK
        int draw_id
        int main_hits
        int bonus_hits
        float baseline_delta
    }
    BLIND_TEST {
        string test_id PK
        string lottery_id
        int target_draw_id
        string status
    }
    BLIND_SPECIMEN {
        string specimen_id PK
        string test_id FK
        string label
        string sealed_lens_hash
        string revealed_lens
    }
```

### Operational Envelope & Deployment

- **Local-First Single-Node:** Zero cloud backend required. `./p4lottery` and `desktop/` run locally with `data/lottery.db` (DuckDB), `data/observatory_arena.sqlite` (SQLite WAL), and `data/samples/`.
- **Optional Local Sidecar:** Running `./p4lottery serve` starts `engine/api/` (`127.0.0.1:8000`) for Responsive Web (`app/` web build) and optional local-LAN Mobile sync (optionally fronted by `gateway/` on `:8080` for PQC/telemetry streaming).

### Minimal Source Tree Seed

```text
engine/
  adapters/            # Global DrawRules, GameDefinition, br/, us/, eu/ adapters
  api/                 # FastAPI sidecar endpoints for Web & local Mobile sync
  cli/commands/        # ./p4lottery subcommands (observatory, arena, plugin, export)
  modules/
    patchbay.py        # Multi-lens blending + selectable entropy flavors (CAP-3)
    hygiene.py         # Non-destructive Off/Balanced/Strict + contrarian pruner (CAP-4)
    xray.py            # TicketXRay, SpaghettiComparison, RealityGuardrail DTOs (CAP-5, CAP-7)
    paper_league.py    # SQLite WAL store for Paper League, Blind Test, Fun Budget (CAP-6)
    csv_sandbox.py     # Offline lag-correlation & permutation tester + Fetcher port (CAP-8)
    export_cards.py    # PII-redacted Markdown, PNG, TUI ANSI, and QR Handoff renderer (CAP-8)
    popperian_governance.py  # Tier isolation & H0 enforcement (ADR-0005)
  plugins/             # 30-Line Hypothesis Plugin SDK loader & archetype validator (CAP-8)
  tui/                 # Interactive Rich TUI Observatory studio (CAP-2)
desktop/src/           # PySide6 Desktop Cockpit (EngineBridge -> engine/)
app/                   # Expo React Native (Web Observatory + Mobile Draw-Day Companion)
gateway/               # Optional Go reverse proxy & WebSocket telemetry hub
data/
  samples/             # Bundled offline CSVs (lunar_sample.csv, geomagnetic_sample.csv)
  cache/series/        # Local cache populated only by explicit opt-in fetcher runs
```

## Capability → Architecture Map

| Capability | Lives in | Governed by |
| --- | --- | --- |
| `CAP-1` Global Atlas & Lens Teleport | `engine/adapters/`, `data/registry.yaml`, `engine/modules/patchbay.py` | `AD-1`, `AD-9`, `ADR-0004` |
| `CAP-2` 3-Altitude Progressive Disclosure | `engine/tui/`, `desktop/src/`, `app/` | `AD-1`, `AD-5`, `EXPERIENCE.md` |
| `CAP-3` Lens Patchbay & Spaghetti Comparison | `engine/modules/patchbay.py`, `engine/wheels/budget_wheel.py` | `AD-1`, `AD-4` |
| `CAP-4` Orthodox Hygiene & Contrarian Filter | `engine/modules/hygiene.py`, `engine/modules/filters/` | `AD-4`, `AD-9`, `ADR-0005` |
| `CAP-5` 3-Second Ticket X-Ray | `engine/modules/xray.py`, `engine/modules/export_cards.py` | `AD-2`, `AD-5`, `DESIGN.md` |
| `CAP-6` Popperian Arena & Paper League | `engine/modules/paper_league.py`, `engine/services/backtest.py` | `AD-3`, `AD-4`, `ADR-0005` |
| `CAP-7` Responsible-Play Guardrails | `engine/modules/xray.py`, `engine/modules/paper_league.py` | `AD-3`, `AD-5`, `EXPERIENCE.md` |
| `CAP-8` Recipes, CSV Sandbox, Plugins & Cards | `engine/plugins/`, `engine/modules/csv_sandbox.py`, `engine/modules/export_cards.py` | `AD-6`, `AD-7`, `AD-8`, `AD-9` |

## Deferred

- **Plugin Sandboxing (Subprocess / RestrictedPython Isolation):** Deferred to Wave 3 implementation. Plugins are local user-authored scripts run by the user on their own machine; Wave 3 will decide whether process-level timeout/memory guards are needed beyond static AST/contract checks.
- **Multi-Device Bidirectional Cloud Sync:** Deferred indefinitely (out of scope for local-first Observatory; `AD-2` local QR/LAN relay satisfies draw-day handoff without hosting infrastructure or privacy risk).
- **OpenTUI (`tui/`) Full Observatory Parity:** Deferred until Rich TUI (`engine/tui/`) stabilizes in Wave 1; `tui/` remains an optional thin consumer of `engine/api/`.
- **PNG Rendering Backend Optimization (Matplotlib vs. Cairo/SVG-to-PNG):** Deferred to Wave 1 story implementation; `AD-8` binds the `DESIGN.md` token fidelity and PII redaction gate, not the low-level rasterizer.
- **Automated Draw-Fairness Alert Thresholds (Wave 3):** Deferred to Wave 3 statistical calibration; must follow `ADR-0005` Bonferroni multiple-testing bounds.
