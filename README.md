English | [简体中文](README.zh-CN.md)

# p4lottery (Prediction Engine v0.1.0 — Singularity) 🚀🌌

> **Mathematical & Cross-Disciplinary Lottery Prediction Engine** with 160 CLI commands, 103 prediction strategies, 121 structural filters, and 2,360 combinatorial covering designs. It includes a 30-document frontier architecture series (90 scientific faculties), a browser simulation laboratory, and PII guardrails in the pre-commit hook and in CI.

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)]()
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)]()
[![Strategies](https://img.shields.io/badge/strategies-103-orange.svg)]()
[![Filters](https://img.shields.io/badge/filters-121-emerald.svg)]()
[![Wheels](https://img.shields.io/badge/wheels-2%2C360%20designs-cyan.svg)]()
[![Frontier Sciences](https://img.shields.io/badge/scientific%20horizons-90%20disciplines-purple.svg)]()
[![PII guardrail](https://img.shields.io/badge/PII-guardrail-success.svg)](docs/agents/pii-policy.md)

> **Evidence status.** Lottery draws are independent random events. The studies below do not show that any strategy beats a random ticket.
>
> - The fringe-theory study tested 9 theories on 3 games. No theory showed a positive effect at $p < 0.01$. See [`fringe-theories-empirical-evaluation.md`](reports/br/studies/fringe-theories-empirical-evaluation.md).
> - In the blind baseline study, no Lotofácil strategy differed from the random expectation of 9.0 mean hits at $p < 0.05$ (pooled $N$ = 133 draws, smallest pooled $p$ = 0.203). See [`blind-baseline-vs-predictive-lift.md`](reports/br/studies/blind-baseline-vs-predictive-lift.md).
> - A walk-forward test of the numbers missing from the current cycle found no edge. Mega-Sena: $N$ = 2892, $z$ = -1.71. Lotofácil: $N$ = 3642, $z$ = +0.80. See the [CHANGELOG](CHANGELOG.md).
> - Filters, wheels, and portfolios change the ticket pattern and the coverage. They do not change the win probability of one ticket.

---

## 🏛️ System Architecture

```mermaid
flowchart TB
    accTitle: System Container and Ecosystem Architecture
    accDescr: High-level container diagram showing presentation clients, API and CLI gateways, the multi-tier prediction core, storage engines, and official data sources.

    subgraph clients["🖥️ Presentation & Execution Layer"]
        cli["CLI Launcher<br/><code>./p4lottery</code>"]
        desktop["Desktop Studio<br/><code>PySide6 / Qt6</code>"]
        cockpit["Operator Cockpit<br/><code>PySide6 / OpenGL</code>"]
        tui["Terminal UI<br/><code>OpenTUI / TypeScript</code>"]
        web["Web Edition<br/><code>Vite / React (static)</code>"]
        mobile["Mobile App<br/><code>React Native</code>"]
        lab["Interactive Lab<br/><code>25 JS Simulators</code>"]
        portal["Dynamic Portal<br/><code>161 Indexed Docs</code>"]
    end

    subgraph gateway_layer["⚡ Control & Interface Gateway"]
        cli_router["CLI Command Dispatcher<br/>(160 Commands)"]
        fastapi["FastAPI Core Engine Service<br/>(REST & WebSocket)"]
        pqc_gw["Go Gateway Hub<br/>(PQC & Telemetry)"]
    end

    subgraph engine_core["🧠 Prediction & Analytical Core"]
        direction TB
        diag_scan["6-Layer Diagnostic Scan<br/>(GO / NO-GO Filter)"]
        strat_ensemble["103 Strategy Ensemble<br/>(Statistical, ML, DL, Physics, Esoteric)"]
        filter_funnel["121-Filter Funnel<br/>(5 Tiers, N-of-M Fault Tolerance)"]
        boundary_swap["Boundary-Swap Balancer<br/>(Stochastic Operator)"]
        wheel_engine["Combinatorial Wheeling Engine<br/>(2,360 Covering Designs)"]
        risk_kelly["Kelly Staking & Portfolio<br/>(Fractional Capital Allocator)"]
    end

    subgraph storage_layer["💾 High-Performance Storage Layer"]
        duckdb[("DuckDB Analytical Store<br/><code>data/lottery.db</code>")]
        inspections[("Partitioned Draw JSON<br/><code>data/inspections/</code>")]
        json_cache[("JSON Caches<br/><code>data/cache/</code>")]
        jsonl_logs[("JSONL Logs<br/><code>data/*.jsonl</code>")]
    end

    subgraph external_sources["🌐 External Official Ingestion"]
        caixa["Caixa Econômica Federal (BR)<br/>7 Game Adapters + Assisted Dispatch"]
        intl_lotteries["US / EU Global Catalogs<br/>Powerball, Mega Millions, EuroMillions"]
    end

    cli --> cli_router
    desktop --> engine_core
    desktop -.->|"Telemetry (WebSocket)"| pqc_gw
    cockpit --> engine_core
    tui --> pqc_gw
    mobile --> pqc_gw
    pqc_gw --> fastapi
    lab -.->|"Independent Local Engine"| lab
    web -.->|"Static Site, No Backend"| web

    cli_router --> engine_core
    fastapi --> engine_core

    engine_core --> storage_layer
    caixa --> cli_router
    intl_lotteries --> cli_router

    classDef clientStyle fill:#e0f2fe,stroke:#0284c7,stroke-width:2px,color:#0f172a;
    classDef gatewayStyle fill:#fef3c7,stroke:#d97706,stroke-width:2px,color:#0f172a;
    classDef engineStyle fill:#f3e8ff,stroke:#7e22ce,stroke-width:2px,color:#0f172a;
    classDef storageStyle fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#0f172a;
    classDef externalStyle fill:#f1f5f9,stroke:#64748b,stroke-width:2px,color:#0f172a;

    class cli,desktop,cockpit,tui,web,mobile,lab,portal clientStyle;
    class cli_router,fastapi,pqc_gw gatewayStyle;
    class diag_scan,strat_ensemble,filter_funnel,boundary_swap,wheel_engine,risk_kelly engineStyle;
    class duckdb,inspections,json_cache,jsonl_logs storageStyle;
    class caixa,intl_lotteries externalStyle;
```

---

## 🗺️ Repository Topology & Map of Content (MOC)

### Macro Directory Layout

```
p4lottery/
├── engine/                     # Core Mathematical & Predictive Engine
│   ├── adapters/               # Official draw scrapers & data ingesters (BR Caixa, US, EU, Global)
│   ├── api/                    # High-throughput FastAPI REST & WebSocket endpoints
│   ├── cli/                    # 160 Typer-based CLI commands
│   ├── modules/                # 121-filter funnel, analytics, boundary balancer, hybrid synthesis
│   │   └── filters/            # 5-Tier filter implementation (structural, positional, algebraic, historical, custom)
│   ├── odds/                   # Hypergeometric distribution & probability calculators
│   ├── quina_unfold/           # Unfolding routines for Brazilian Quina combinations
│   ├── services/               # Background daemon, cache managers, synchronization schedulers
│   ├── strategies/             # 103 prediction strategies (statistical, ML, deep, foundation, frontier)
│   │   ├── statistical/        # 41 statistical & mathematical strategies (Markov, Poisson, Hurst, etc.)
│   │   ├── ml/                 # 15 machine learning regressors & classifiers (XGB, LightGBM, CatBoost)
│   │   ├── deep/               # 6 deep neural network architectures (Transformer, LSTM-CRF, CNN-1D)
│   │   ├── foundation/         # Foundation zero-shot models (Google TimesFM, TabPFN)
│   │   └── fun/                # 39 complex systems & frontier physics models (Ising, Ricci, Soliton)
│   └── wheels/                 # 2,360 Combinatorial covering wheels & evolutionary optimizers
├── desktop/                    # PySide6 / Qt 6 Native Forensic Desktop Application
│   └── src/                    # Views, models, viewmodels, interactive grids & PyQtGraph charts
├── cockpit/                    # Operator Cockpit (PySide6 / OpenGL), launched by `./p4lottery cockpit`
│   └── src/                    # App shell, perspectives, charts, widgets & services
├── tui/                        # High-Density Terminal User Interface (OpenTUI / TypeScript)
│   └── src/                    # Reactive terminal views, real-time logs & keyboard navigation
├── app/                        # Cross-Platform React Native Application
├── web/                        # Web Edition: zero-backend static site (Vite / React 19)
├── gateway/                    # High-Performance Go Gateway (Post-Quantum Cryptography & Telemetry)
├── docs/                       # Project Knowledge Base & Theoretical Documentation
│   ├── reference/              # Master reference manuals, interactive labs, and architecture series
│   │   ├── architecture/       # 30-document architectural series (00–29) spanning 90 scientific horizons
│   │   ├── dynamic-portal.html # Interactive reference portal indexing 161 technical specifications
│   │   └── frontier-synthesis-lab.html # Browser simulation lab featuring 25 interactive scientific models
│   ├── adr/                    # Architecture Decision Records
│   └── agents/                 # Agent operational policies, issue tracker, and Zero-PII specifications
├── data/                       # Local draw storage (DuckDB, partitioned JSON), JSON caches & JSONL logs
├── reports/                    # Curated reports by jurisdiction and game (reports/<country>/<game>/) and studies/
├── tuned/                      # Per-game strategy and filter presets (YAML)
├── examples/                   # Example pipeline configs and report templates
├── packaging/                  # Installers (install.sh, install.ps1) and PyInstaller specs
├── scripts/                    # Forensic tools, automated backfillers, and PII guardrail scripts
├── tests/                      # Comprehensive test suite (135 modules: unit, integration, and compliance)
├── .agents/                    # Agent rules (rules/) and skills (skills/) that orchestrate ./p4lottery
└── .github/                    # CI, release, docs-style, and web workflows; issue templates; dependabot
```

### Engineered Domain Map of Content (MOC)

| Domain | Subsystem / Directory | Primary Role & Key Modules | Core Reference & Docs |
|---|---|---|---|
| **Prediction Core** | [`engine/strategies/`](engine/strategies/) | 103 Multi-modal models: Statistical (41), ML (15), Deep Learning (6), Foundation (2), Frontier (39) | [Doc 15](docs/reference/architecture/15-Multi-Modal-Prediction-Mechanics-and-Frontier-Synthesis.md) · [Doc 16](docs/reference/architecture/16-Cross-Disciplinary-Frontier-Sciences-and-Complex-Systems.md) |
| **Filter Funnel** | [`engine/modules/filters/`](engine/modules/filters/) | 121 Filters in 5 Tiers: Structural & Parity (25), Positional, Gaps & Dispersion (24), Algebraic, Modular & Digit Sum (32), Historical, Empirical & Co-occurrence (19), Custom, Spatial & Graph-Theoretic (21) | [Filter Reference](docs/filters/LOTTERY_FILTERS_REFERENCE.md) · [Doc 03 (69-filter specification)](docs/reference/architecture/03-Filters-Reference.md) · [Filters CSV](docs/reference/architecture/filters-catalog.csv) |
| **Combinatorics** | [`engine/wheels/`](engine/wheels/) | 2,360 Combinatorial covering wheels $C(v, k, t, m)$, genetic wheel optimizers, key number wheels | [Doc 04](docs/reference/architecture/04-Wheeling-Systems.md) · [Wheels CSV](docs/reference/architecture/wheels-catalog.csv) |
| **Balance Operator** | [`engine/modules/hybrid_synthesis.py`](engine/modules/hybrid_synthesis.py) | Boundary-swap stochastic operator balancing sum, parity, decade spreads, and AC metrics | [Doc 15 §4](docs/reference/architecture/15-Multi-Modal-Prediction-Mechanics-and-Frontier-Synthesis.md) |
| **Data Ingestion** | [`engine/adapters/`](engine/adapters/) | Automated scraping and parsing for Caixa (BR), Powerball, Mega Millions (US), EuroMillions, and 222 global games | [Doc 09](docs/reference/architecture/09-Database-Schema.md) · [Games CSV](docs/reference/architecture/games-catalog.csv) |
| **Command Router** | [`engine/cli/`](engine/cli/) | 160 commands covering diagnostics, forecasting, wheeling, backtesting, and autonomous copilot | [Primary Workflows](#-command-reference) |
| **Operator Cockpit** | [`cockpit/`](cockpit/) | PySide6 / OpenGL cockpit with perspectives (`express`, `studio`, `esoteric`, `printer`). Launch it with `./p4lottery cockpit` | [`cockpit/src/app.py`](cockpit/src/app.py) |
| **Web Edition** | [`web/`](web/) | Zero-backend static site built with Vite and React 19 | [`web/package.json`](web/package.json) |
| **Desktop Client** | [`desktop/`](desktop/) | Native PySide6 / Qt 6 GUI with virtualized `QTableView` tables, PyQtGraph charts, and async workers | [Doc 08](docs/reference/architecture/08-UI-Screen-Design-and-Navigation.md) |
| **Simulation Lab** | [`docs/reference/`](docs/reference/) | Browser-based interactive lab (`frontier-synthesis-lab.html`, 25 simulators) and Dynamic Portal (`dynamic-portal.html`, 161 docs) | [Interactive Lab Guide](#-interactive-laboratory--dynamic-portal) |
| **Frontier Sciences** | [`docs/reference/architecture/`](docs/reference/architecture/INDEX.md) | 30-part architecture specification series (00–29) exploring 90 cross-disciplinary scientific horizons | [Architecture Matrix](#-architectural--scientific-reference-30-specifications) |
| **API & Gateway** | [`engine/api/`](engine/api/) · [`gateway/`](gateway/) | FastAPI REST service + high-throughput Go PQC/telemetry gateway hub | [Doc 07](docs/reference/architecture/07-Architecture-and-Data-Model.md) |
| **Cycle & Teimosinha** | [`engine/modules/cycle.py`](engine/modules/cycle.py) | Number cycle state, exact chance that a cycle closes in a window, a walk-forward null check, and cycle-based tickets (`./p4lottery cycle`) | [Skill](.agents/skills/lottery-teimosinha-cycle/SKILL.md) · [Pricing](docs/reference/pricing-and-multiple-bets.md) |
| **Assisted Dispatch** | [`engine/modules/dispatch/`](engine/modules/dispatch/) | Playwright dispatcher for Caixa Loterias. It fills the bet slip. You log in and pay in the browser | [Browser Dispatch Policy](docs/agents/browser-dispatch.md) |
| **Agent Skills & Rules** | [`.agents/`](.agents/) | Skills in `.agents/skills/` orchestrate `./p4lottery`. Rules in `.agents/rules/` set the project policies | [`AGENTS.md`](AGENTS.md) · [CLI Policy](docs/agents/cli-policy.md) |
| **Reports** | [`reports/`](reports/) | Curated reports by jurisdiction and game, plus empirical studies | [Reports Policy](docs/agents/reports.md) |
| **Packaging & Release** | [`packaging/`](packaging/) · [`.github/workflows/`](.github/workflows/) | Installers, PyInstaller specs, CI, and release workflows | [Release Guide](docs/reference/release-and-distribution.md) |
| **Verification & QA** | [`tests/`](tests/) · [`scripts/`](scripts/) | 135 test modules, blind historical backtesting, and PII guardrail checks | [Zero-PII Policy](docs/agents/pii-policy.md) · [`scripts/check_no_pii.py`](scripts/check_no_pii.py) |

---

## 🔄 End-to-End Prediction Pipeline

```mermaid
flowchart LR
    accTitle: End-to-End Prediction and Execution Pipeline
    accDescr: Sequential dataflow from historical draw ingestion to diagnostic scan, multi-modal strategy ensemble, 121-filter funnel, boundary-swap balancer, wheeling, and staking.

    inflow(["📥 Official Draw Ingestion<br/>(JSON / HTML / CSV)"])
    scan{"🔍 6-Layer Diagnostic<br/>Chi² & Entropy Scan"}
    ensemble["🔮 103 Multi-Modal Ensemble<br/>(Statistical, ML, DL, Physics)"]
    candidates["🎯 Candidate Pool<br/>(Weighted Numbers / Tickets)"]
    funnel["🛡️ 121-Filter Funnel<br/>(Tiers 1–5 Elimination)"]
    balance["⚖️ Boundary-Swap Balancer<br/>(Sum, Parity & Decade Equilibrium)"]
    wheel["🎡 2,360 Covering Wheels<br/>(Abbreviated C(v,k,t,m))"]
    stake["💰 Kelly Staking Engine<br/>(Fractional Capital Sizing)"]
    outflow(["✅ Validated Portfolio<br/>(+ Scan Verdict)"])

    inflow --> scan
    scan -->|"GO Verdict"| ensemble
    scan -->|"NO-GO Warning"| ensemble
    ensemble --> candidates
    candidates --> funnel
    funnel --> balance
    balance --> wheel
    wheel --> stake
    stake --> outflow

    classDef flowNode fill:#f8fafc,stroke:#3b82f6,stroke-width:2px,color:#0f172a;
    classDef decisionNode fill:#fef08a,stroke:#eab308,stroke-width:2px,color:#854d0e;
    classDef terminalNode fill:#dcfce7,stroke:#22c55e,stroke-width:2px,color:#14532d;

    class candidates,ensemble,funnel,balance,wheel,stake flowNode;
    class scan decisionNode;
    class inflow,outflow terminalNode;
```

---

## 🛡️ 121-Filter Funnel Architecture

```mermaid
flowchart TD
    accTitle: Five-Tier 121-Filter Evaluation Funnel
    accDescr: Structural hierarchy of the 121-filter evaluation engine showing progression through structural, positional, algebraic, historical, and custom tiers with fault-tolerant acceptance.

    raw_tickets["🎟️ Raw Candidate Combinations"]

    subgraph tier1["Tier 1: Structural & Parity (25 filters)"]
        t1["Arithmetic Complexity, Average Value, Birthday Bias,<br/>Breadth, Composite Count"]
    end

    subgraph tier2["Tier 2: Positional, Gaps & Dispersion (24 filters)"]
        t2["Ball Sums, Per-Ball Ranges,<br/>Adjacent Gaps, Quadrant Balance"]
    end

    subgraph tier3["Tier 3: Algebraic, Modular & Digit Sum (32 filters)"]
        t3["Divisibility Counts, Digit Spaces,<br/>Magic Square Harmonics"]
    end

    subgraph tier4["Tier 4: Historical, Empirical & Co-occurrence (19 filters)"]
        t4["AC Range, Cold Numbers, Common Pairs & Triplets,<br/>Consecutive and Decade Patterns"]
    end

    subgraph tier5["Tier 5: Custom, Spatial & Graph-Theoretic (21 filters)"]
        t5["Exclude Set, Extreme Value, Forbidden Pairs,<br/>Golden Ratio, Include-at-Least-One, Inner Core"]
    end

    relaxer{"⚖️ N-of-M Fault-Tolerant Relaxer<br/>Acceptance Threshold ($\ge 90\%$)?"}
    accepted["🏆 Accepted Tickets Portfolio"]
    rejected["❌ Eliminated Candidate"]

    raw_tickets --> tier1
    tier1 --> tier2
    tier2 --> tier3
    tier3 --> tier4
    tier4 --> tier5
    tier5 --> relaxer
    relaxer -->|"Pass"| accepted
    relaxer -->|"Fail"| rejected

    classDef tierStyle fill:#f0f9ff,stroke:#0284c7,stroke-width:2px,color:#0369a1;
    classDef filterGate fill:#fef9c3,stroke:#ca8a04,stroke-width:2px,color:#713f12;
    classDef finalPass fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#15803d;
    classDef finalFail fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#991b1b;

    class tier1,tier2,tier3,tier4,tier5 tierStyle;
    class relaxer filterGate;
    class accepted finalPass;
    class rejected finalFail;
```

### 🔍 Filter Discovery & Dynamic Inspection (`p4lottery docs --filter`)

Inspect any filter in the 5-tier catalog (121 total filters) directly in the terminal. Each inspection shows the **mathematical formulation, visual ASCII diagram, Mermaid architecture graph, and live ASCII gauge evaluation**:

```bash
# Browse full catalog or filter by tier
./p4lottery docs filters
./p4lottery docs filters --tier 1

# Inspect Arithmetic Complexity (AC) with live ticket evaluation
./p4lottery docs --filter structural_ac_value --ticket 4,11,23,35,48,59

# Inspect Dual-Mode Game-Adaptive Historical AC Range
./p4lottery docs --filter historical_ac_range --ticket 4,11,23,35,48,59

# Inspect Birthday Bias Clustering
./p4lottery docs --filter structural_birthday_bias --ticket 4,11,23,35,48,59

# Inspect Quadrant Balance on Cartesian Grid
./p4lottery docs --filter positional_quadrant_balance --ticket 4,11,23,35,48,59

# Inspect Magic Square Harmonics (Lo Shu Order-3 M=15)
./p4lottery docs --filter algebraic_magic_square --ticket 4,11,23,35,48,59

# Inspect Game-Adaptive Median Range across different draw rules (e.g. Lotofácil k=15)
./p4lottery docs --filter historical_median_range --game br/lotofacil --ticket 1,2,5,8,10,12,13,14,15,17,19,20,21,23,25

# Inspect Historical Co-occurrence Pair Graph
./p4lottery docs --filter historical_common_pair --ticket 10,23,34,42,51,58

# Inspect Sequential Ball Gaps
./p4lottery docs --filter positional_gap_1_2 --ticket 3,18,22,35,41,50

# Track elimination step-by-step through a candidate pool
./p4lottery filter-funnel br/mega-sena --pool 1,2,3,4,5,6,7,8,9,10,11,12 --filters parity,spread,historical_ac_range
```

> See [`LOTTERY_FILTERS_REFERENCE.md`](docs/filters/LOTTERY_FILTERS_REFERENCE.md) for the full 3,500+ line encyclopedia detailing all 121 filters, and [`FILTER_DISCOVERY_GUIDE.md`](docs/filters/FILTER_DISCOVERY_GUIDE.md) for the discovery cheat sheet.
>
> The architecture series (Doc 03) and `filters-catalog.csv` specify 69 filters. The engine implements 121 (`./p4lottery docs filters`).

---

## 📦 Quick Install (No Source Code Required)

Install the standalone `p4lottery` CLI directly **without cloning the repository or installing Python**:

### 1. Linux / macOS (One-Liner)

```bash
curl -fsSL https://raw.githubusercontent.com/OAL-Logic/p4lottery/main/packaging/install.sh | bash
```

*Verifies SHA-256 against `SHA256SUMS.txt`, installs into `~/.local/share/p4lottery`, and links `p4lottery` into `~/.local/bin`. Override version via `P4LOTTERY_VERSION=v0.1.0` or remove via `--uninstall`.*

### 2. Windows PowerShell (One-Liner)

```powershell
irm https://raw.githubusercontent.com/OAL-Logic/p4lottery/main/packaging/install.ps1 | iex
```

*Verifies SHA-256 against `SHA256SUMS.txt`, installs into `%LOCALAPPDATA%\p4lottery`, and updates the user `PATH` idempotently.*

### 3. Python Package (`uv` / `pipx` / `pip`)

If you already have Python 3.11+ installed:

```bash
# Pick a release at https://github.com/OAL-Logic/p4lottery/releases
VERSION=0.1.0

# Via uv (recommended isolated CLI tool):
uv tool install "https://github.com/OAL-Logic/p4lottery/releases/download/v${VERSION}/lottery_engine-${VERSION}-py3-none-any.whl"

# Via pipx:
pipx install "https://github.com/OAL-Logic/p4lottery/releases/download/v${VERSION}/lottery_engine-${VERSION}-py3-none-any.whl"

# Or via pip from a local clone:
pip install -e "."
```

*The wheel file name holds the version. A `latest` URL breaks after the next release, so the commands above pin the version.*

### 4. Direct Binary Download (GitHub Releases)

Download pre-built standalone archives from the official **[GitHub Releases](https://github.com/OAL-Logic/p4lottery/releases)** page (checksums in `SHA256SUMS.txt`):

| Target | Operating System / Arch | Release Asset | How to Run |
|---|---|---|---|
| **Standalone CLI** | Linux (`x86_64`) | `p4lottery-linux-x86_64.tar.gz` | Extract and run `./p4lottery/p4lottery --help` |
| **Standalone CLI** | macOS (`arm64`) | `p4lottery-macos-arm64.tar.gz` | Extract and run `./p4lottery/p4lottery --help` |
| **Standalone CLI** | Windows (`x86_64`) | `p4lottery-windows-x86_64.zip` | Extract and run `.\p4lottery\p4lottery.exe --help` |
| **Desktop App (GUI)** | Windows / Linux / macOS | `p4lottery-{windows,linux,macos}.zip` | Extract and launch `p4lottery.exe`, `./p4lottery`, or `p4lottery.app` |

### 5. Portable Mode (CLI & Desktop)

Both the standalone CLI and the Desktop app support portable, self-contained data storage with deterministic path precedence:

1. **`P4LOTTERY_DATA_DIR`** environment variable — explicit user-configured data directory.
2. **Portable mode** — Enable via `--portable`, `P4LOTTERY_PORTABLE=1`, or an empty `portable.flag` file next to the executable. It stores databases and caches in `<executable_dir>/data` (frozen builds) or `<cwd>/data` for USB drives and self-contained folders.
3. **Default** — stores data in the current working directory (`./data`).

```bash
# Use portable data directory next to the binary:
p4lottery --portable games

# Or point both CLI and Desktop to a custom folder:
P4LOTTERY_DATA_DIR=/path/to/my-data p4lottery games
```

### 6. Cutting a Release (Maintainers)

Push a semantic version tag to build, smoke-test, checksum, and publish cross-platform CLI & Desktop releases automatically:

```bash
git tag v0.1.0 && git push origin v0.1.0
```

Alternatively, trigger **Build and Release Standalone CLI** (`.github/workflows/release-cli.yml`) manually via GitHub Actions **`workflow_dispatch`**. Supply `tag_name` to publish a GitHub Release, or leave it blank to build and verify workflow artifacts only.

> 📖 For pipeline architecture details and release steps, see the [**Release & Distribution Guide**](docs/reference/release-and-distribution.md).

---

## 🚀 Quick Start

Use the unified executable launcher [`./p4lottery`](./p4lottery):

```bash
# 1. First run creates .venv and installs the project (pip install -e .)
./p4lottery --help

# 2. Ingest lottery results (e.g. Brazilian Lotofácil or Mega-Sena)
./p4lottery fetch br/lotofacil
./p4lottery fetch br/mega-sena

# 3. Diagnostic scan & statistical analysis
./p4lottery scan br/lotofacil        # 6-layer diagnostic scan (GO/NO-GO)
./p4lottery analyze br/lotofacil     # Full statistical dashboard

# 4. Generate optimized prediction tickets
./p4lottery suggest br/lotofacil --strategy weighted --count 3
./p4lottery forecast br/lotofacil    # Multi-strategy consensus ticket
./p4lottery next br/lotofacil        # One-line: scan + forecast + verdict

# 5. Combinatorial wheeling & portfolio optimization
./p4lottery wheel br/mega-sena -v 12 -k 6 -t 4 -m 4    # Abbreviated wheel
./p4lottery risk br/lotofacil --bankroll 500           # Kelly Criterion bet sizing

# 6. Autonomous Productivity Planner digest
./p4lottery daily br/lotofacil       # Morning pipeline digest
./p4lottery session br/lotofacil     # 5-stage pre-draw decision cycle
```

---

## 🧩 BMAD Customization

The repository adapts the BMAD method and `bmad-loop`. `BMAD.md` lists each adaptation: config overrides, skills, loop policy, and the dev-model router. The router chooses a model and effort for each ticket from a TOML config. Start with `scripts/bmad_loop_router.example.toml`.

## 🍀 Teimosinha, Cycle & Assisted Dispatch

A Teimosinha repeats the same ticket for several consecutive draws. These commands build the tickets and fill the Caixa cart.

```bash
# Number cycle: current state, exact chance that it closes in the window, and a walk-forward null check
./p4lottery cycle br/mega-sena --draws 3 --evidence

# Tickets that follow the cycle and pass the structural filters
./p4lottery cycle br/lotofacil --draws 6 --ticket --top 3

# Weekly Teimosinha package (simple, multiple, and wheeled bets)
./p4lottery teimosinha br/mega-sena --draws 3

# Wheel that fits a budget (Dual-Core 80/20)
./p4lottery omni br/lotofacil --budget 50

# Check a bet file without a browser, then fill the Caixa cart
./p4lottery dispatch --game br --file bets.json --budget 117 --dry-run
./p4lottery dispatch --game br --file bets.json --budget 117
```

- **Bet file**: A JSON list of `{"modalidade", "descricao", "jogos", "teimosinha"}` items.
- **Human in the loop**: The dispatcher opens a visible browser. You log in and pay. It does not pay for you and it does not bypass credentials.
- **Budget**: The default `--budget` is BRL 80. The dispatcher drops tickets that exceed the budget and prints no warning for them. Set `--budget` to at least the total cost.
- **Cycle**: A cycle closes when every number has appeared. The cycle does not change the chance of any number. It is a rule to pick among equal tickets. See the [`lottery-teimosinha-cycle` skill](.agents/skills/lottery-teimosinha-cycle/SKILL.md).

---

## 🎰 Supported Games

| Jurisdiction | Analysis adapters (`engine/adapters/`) | Assisted dispatch (`./p4lottery dispatch --list`) |
|---|---|---|
| Brazil (Caixa) | Mega-Sena, Lotofácil, Quina, Dupla Sena, Dia de Sorte, Lotomania, +Milionária | Mega-Sena, Lotofácil, Quina, Dupla Sena, Dia de Sorte, Lotomania, Loteca, Timemania, +Milionária, Super Sete |
| United States | Powerball, Mega Millions | None |
| European Union | EuroMillions | None |

Loteca, Timemania, and Super Sete have a dispatcher but no analysis adapter. The catalog `games-catalog.csv` lists 222 games. Game rules and jurisdiction code stay isolated per game. See [Game Compatibility](docs/agents/game-compatibility.md).

---

## 🧪 Interactive Laboratory & Dynamic Portal

The project features zero-dependency, self-contained interactive web assets designed for local research and deep exploration:

* 🧪 **[Interactive Frontier Synthesis Laboratory](docs/reference/frontier-synthesis-lab.html)**:
  - **25 interactive visual modules**:
    - *Core & Combinatorics*: Tri-Modal Stochastic Simulator, Follower Matrix, Orbital Mod-9 Harmonics, 2,360 Covering Wheels Explorer, Pari-Mutuel Optimizer.
    - *Nonlinear Dynamics*: Takens Attractor, Ising Spin-Glass Annealer, Kuramoto Oscillator Network, Chladni Cavity, Lorenz Convective Attractor.
    - *Quantum & Waves*: Feynman Path Integral, 2D Optical Wavefront, KdV Solitons, Spacetime Braids.
    - *Geometry & Topology*: Poincaré Hyperbolic Disk, Discrete Ricci Flow Surgery, RMT Marchenko-Pastur Spectral Filter, Bethe Lattice Percolation.
    - *Biology & Catastrophe*: Hebbian STDP, 2D Turing Morphogenesis, Thom Cusp Catastrophe, Waddington Epigenetic Landscape.
    - *Behavior & Information*: Kahneman-Tversky Prospect Weighting, Tsallis Non-Extensive $q$-Entropy, Zipf-Mandelbrot Log-Log Frequencies.
* 🌐 **[Master Dynamic Reference Portal](docs/reference/dynamic-portal.html)**:
  - **161 technical documents** indexed with instant fuzzy client-side search, category filters, and live markdown rendering.

---

## 📚 Architectural & Scientific Reference (30 Specifications)

The repository hosts an authoritative, mathematically rigorous **30-part architecture series** cataloging 90 cross-disciplinary scientific frontiers in [`docs/reference/architecture/`](docs/reference/architecture/INDEX.md):

| # | Specification Document | Key Theoretical & Algorithmic Horizons |
|---|---|---|
| `00`–`14` | **Core Architecture & Functional Parity** | Build plan, 69-filter specification, data models, wire grammar, database schemas, validation fixtures. |
| `15` | **[Multi-Modal Prediction & Frontier Synthesis](docs/reference/architecture/15-Multi-Modal-Prediction-Mechanics-and-Frontier-Synthesis.md)** | Tri-modal convex fusion, Gaussian orbital harmonics, Laplace posterior decay, Boundary-Swap sum balancer, 2,360-wheel catalog. |
| `16` | **[Cross-Disciplinary Frontiers & Complex Systems](docs/reference/architecture/16-Cross-Disciplinary-Frontier-Sciences-and-Complex-Systems.md)** | Ising spin-glass annealing, Takens' phase space reconstructor, persistent homology TDA, continuous-time quantum walks, Kolmogorov NCD. |
| `17` | **[Universal Scientific Frontiers & Cybernetic Synthesis](docs/reference/architecture/17-Universal-Scientific-Frontiers-and-Cybernetic-Synthesis.md)** | Chladni acoustic cavity nodal lines, solar S2 barometric tides, E8 quasicrystal lattices, Poincaré hyperbolic disk, Kuramoto synchronizers. |
| `18` | **[Relativistic Spacetime, Quantum Action & Solitons](docs/reference/architecture/18-Relativistic-Spacetime-Quantum-Action-and-Soliton-Physics.md)** | Minkowski causal lightcones ($ds^2$), Feynman stationary action ($\delta\mathcal{S}=0$), 2D optical wavefront diffraction, KdV solitons, Giry monads. |
| `19` | **[Topological Braids, Ricci Curvature & Neuro-Holography](docs/reference/architecture/19-Topological-Braids-Ricci-Curvature-and-Neuro-Holographic-Mechanics.md)** | Artin braid groups $B_n$, Jones polynomial invariants, discrete Ollivier-Ricci graph flow surgery, Hebbian STDP, Kozai-Lidov secular resonance. |
| `20` | **[Master Unified Epistemology & Singularity](docs/reference/architecture/20-Master-Unified-Scientific-Epistemology-and-Singularity-Architecture.md)** | Wilsonian Renormalization Group (RG) coarse-graining, Random Matrix Theory (RMT) Marchenko-Pastur thresholds, Liouville phase invariance, Lindblad master equations. |
| `21` | **[Condensed Matter, Quantum Tensors & Langlands](docs/reference/architecture/21-Condensed-Matter-Quantum-Tensor-and-Langlands-Frontiers.md)** | Bethe percolation thresholds, BKT topological vortex unbinding, granular force chains, Parisi RSB ultrametricity, CKW entanglement monogamy, MPS/DMRG tensors, Ramanujan expanders. |
| `22` | **[Geophysical Fluids, Evolutionary Bio & Cryptography](docs/reference/architecture/22-Geophysical-Fluids-Evolutionary-Bio-and-Cryptographic-Manifolds.md)** | Kolmogorov K41 turbulent cascades, Rossby planetary waves, Rayleigh-Bénard convection, Sandpile self-organized criticality, Kimura gene diffusion, Turing morphogenesis, LLL shortest vectors. |
| `23` | **[Astrophysical Resonances, Active Inference & Catastrophes](docs/reference/architecture/23-Astrophysical-Resonances-Neuro-Active-Inference-and-Catastrophe-Singularities.md)** | KAM invariant tori & Arnold diffusion, Mukhanov-Sasaki quantum modes, Black hole Page curve, Friston variational free energy, Amari continuous neural fields, Thom's cusp catastrophe. |
| `24` | **[Noncommutative Geometry, Strings & Stochastic Thermo](docs/reference/architecture/24-Noncommutative-Geometry-String-Duality-and-Stochastic-Thermodynamics.md)** | Connes' noncommutative geometry, Moyal star-products, AdS/CFT holographic projection, Calabi-Yau mirror symmetry, T-duality, Jarzynski equality, Thermodynamic Uncertainty (TUR), Tsallis $q$-entropy. |
| `25` | **[Theoretical Biology, Epigenetics & Linguistics](docs/reference/architecture/25-Theoretical-Biology-Epigenetics-and-Linguistic-Semantics.md)** | Waddington epigenetic developmental landscapes & chreodes, bacterial quorum sensing, Kauffman $NK$-networks ($K=2$ edge of chaos), Nowak evolutionary games, Chomsky PCFG grammars, Zipf-Mandelbrot laws. |
| `26` | **[Category Theory, Metamaterials & Fracture Mechanics](docs/reference/architecture/26-Category-Theory-Metamaterials-Quantum-Finance-and-Materials-Fracture.md)** | Grothendieck topos & sheaf cohomology, adjoint functors & monads, braided string diagrams, SOFAR acoustic waveguides, Veselago negative index, Kahneman-Tversky prospect theory, Griffith fracture. |
| `27` | **[Quantum Chaos, Spectral Rigidity & Hyperbolic Geometry](docs/reference/architecture/27-Quantum-Chaos-Spectral-Rigidity-and-Hyperbolic-Curvature.md)** | Bohigas-Giannoni-Schmit (BGS) level repulsion, quantum Zeno freezing, Spectral Form Factors (SFF ramp/plateau), OTOC scrambling, Forman-Ricci cellular curvature, Gromov $\delta$-hyperbolic spaces. |
| `28` | **[Homotopy Type Theory, Cellular Automata & Plasma MHD](docs/reference/architecture/28-Homotopy-Type-Theory-Cellular-Automata-and-Plasma-MHD.md)** | Voevodsky univalence axiom ($\operatorname{Id}(A, B) \simeq (A \simeq B)$), Higher Inductive Types (HITs), Joyal quasi-categories, Wolfram Rule 110 Turing completeness, Levin $Kt$ complexity, Sweet-Parker reconnection. |
| `29` | **[Chronobiology, Quantum Darwinism & Multivariate Topology](docs/reference/architecture/29-Chronobiology-Quantum-Darwinism-and-Multivariate-Topology.md)** | FitzHugh-Nagumo relaxation oscillators & refractory periods, Phase Response Curves (PRC), stochastic resonance SNR gain, Zurek pointer states, 2D multidirectional bifiltrations, cup products & Steenrod squares. |

---

## 📐 Strategy Tiers (103)

| Tier | Count | Description & Examples |
|------|-------|------------------------|
| 📈 **Statistical** | 41 | `weighted`, `bayesian`, `markov`, `monte_carlo`, `spectral`, `fourier_forecast`, `nash_equilibrium`, `graph_influence`, `hurst_memory` |
| 🤖 **Machine Learning** | 15 | `random_forest`, `gradient_boost`, `ml_regressor` (XGB/LGBM/CAT), `stacking_ai`, `ensemble_pro`, `synapse` |
| 🧠 **Deep Learning** | 6 | `transformer`, `lstm`, `lstm_crf`, `cnn_1d`, `gru` |
| 🔭 **Foundation** | 2 | `timesfm` (zero-shot time-series forecasting via Google TimesFM), `tabfm` (zero-shot tabular classification via TabPFN) |
| ✨ **Complex & Frontier**| 39 | `sacred_manifold`, `tda_topology`, `ising_model`, `zeno_quantum`, `lyapunov_chaos`, `chladni_nodal`, `feynman_action`, `ricci_flow` |

---

## 🎯 Command Reference

The tables list the main commands. Run `./p4lottery --help` to see all 160.

### ⭐ Primary Workflows
| Command | Description |
|---------|-------------|
| `wizard` | Interactive guided analysis & prediction wizard |
| `fetch` | Fetch & cache historical draw data from official sources |
| `suggest` | Generate optimized tickets using any strategy or ensemble |
| `analyze` | Full statistical dashboard (14+ analytical visualizer views) |
| `backtest` | Blind historical out-of-sample strategy testing & ROI audit |
| `forecast` | Multi-strategy weighted consensus ticket |
| `next` | One-line pipeline: scan → forecast → operational verdict |
| `daily` | Morning briefing & digest pipeline |
| `session` | Complete 5-stage pre-draw decision cycle |

### 🔬 Diagnostics & Physics Engines
| Command | Description |
|---------|-------------|
| `dashboard` | Rich terminal analytical cockpit |
| `scan` | 6-layer diagnostic scan (GO/NO-GO gate) |
| `signal` | Signal-to-noise rolling window analysis |
| `cluster` | Unsupervised draw clustering (K-Means/DBSCAN) |
| `stress-test` | Adversarial pattern hallucination test |
| `entropy-scan` | Shannon, Tsallis, and Kolmogorov information entropy |
| `variance-report` | 5-dimension volatility regime detector |
| `markov-table` | Transition probability matrix & follower distributions |
| `number-heat` | Full-pool hit/miss heatmap grid |

### 🎟️ Combinatorics & Staking
| Command | Description |
|---------|-------------|
| `wheel` | Combinatorial covering designs ($C(v, k, t, m)$ with 2,360 catalogs) |
| `genetic-wheel` | Evolutionary wheel optimizer with boundary balance |
| `multi-ticket` | Multi-ticket coverage and overlap minimizer |
| `suggest-swaps` | Single-number swap optimizer for sum/AC balancing |
| `ticket-grade` | Grade tickets against validated historical metrics ($A^+ \to F$) |
| `risk` | Fractional Kelly Criterion capital and staking optimizer |
| `hedge` | Combinatorial hedging portfolio generator |

---

## 🖥️ Desktop Cockpit (Prophet Dashboard)

A native PySide6/Qt 6 forensic cockpit matching standard commercial lottery studio capabilities with zero serialization latency:

```bash
pip install -e ".[desktop]"
lottery-desktop        # or: python3 -m desktop.src.main
```

The command `./p4lottery cockpit` (alias `./p4lottery desktop`) launches the separate Operator Cockpit in `cockpit/`.

Features virtualized high-density grids (`QTableView`), real-time PyQtGraph histograms, harmony filter gates, interactive number grids, and asynchronous multi-threaded compute pipelines.

---

## 🧑‍💻 Development

```bash
pip install -e ".[dev]"                          # pytest, ruff, mypy
git config core.hooksPath .githooks              # once per clone
python3 -m pytest                                # test suite
python3 scripts/check_no_pii.py                  # PII guardrail
python3 scripts/check_popperian_governance.py    # strategy tier governance
vale README.md                                   # documentation style
```

See [`CONTRIBUTING.md`](CONTRIBUTING.md) for the full guide. To report a vulnerability, follow [`SECURITY.md`](SECURITY.md).

- **One CLI**: `./p4lottery` is the only CLI. Add features inside `engine/` and expose them through it. See the [CLI Policy](docs/agents/cli-policy.md).
- **Any game**: Do not hard-code a pool size or a pick count. Test each feature on at least 3 game types. See [Game Compatibility](docs/agents/game-compatibility.md).
- **Hooks**: `pre-commit` runs the PII check, the governance check, and Vale. `commit-msg` and `pre-push` scan for blocklisted terms.
- **PII blocklist**: Copy `pii-blocklist.example.txt` to `.pii-blocklist.local` and add real names and IDs. Git ignores this file. See the [PII Policy](docs/agents/pii-policy.md).
- **Line endings**: `.gitattributes` stores text files as LF. Files that already use CRLF keep CRLF.
- **Orphan `data` branch**: Do not merge `data` into `main`. The [`Web Edition - Data Sync`](.github/workflows/web-data-sync.yml) workflow force-pushes a single-commit orphan `data` branch (`draws/*.json` and `feed-probe-report.json`) to keep `main` free of snapshot history growth, and [`Web Edition - Pages`](.github/workflows/web-pages.yml) ingests newer snapshots at build time.

---

## 📖 Project Documents

| Document | Purpose |
|---|---|
| [`AGENTS.md`](AGENTS.md) | Rules for agents and contributors: PII, game compatibility, CLI, reports, and documentation style |
| [`CONTEXT.md`](CONTEXT.md) · [`GLOSSARY.md`](GLOSSARY.md) | Domain context and glossary |
| [`DESIGN.md`](DESIGN.md) · [`EXPERIENCE.md`](EXPERIENCE.md) | Visual identity and experience contract (journeys, voice, states, accessibility) |
| [`CHANGELOG.md`](CHANGELOG.md) | Release notes |
| [`LICENSE`](LICENSE) | MIT license text |
| [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) | Third-party licenses and what we did not verify |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | How to set up the project, which rules to follow, and how to send a change |
| [`SECURITY.md`](SECURITY.md) | Supported versions and how to report a vulnerability |
| [`docs/adr/`](docs/adr/) | Architecture decision records |
| [`docs/agents/`](docs/agents/) | Policies for CLI, browser dispatch, game compatibility, reports, PII, and documentation style |
| [`docs/wiki/`](docs/wiki/) | Notes on product, strategies, planning, and reports |
| [`docs/reference/pricing-and-multiple-bets.md`](docs/reference/pricing-and-multiple-bets.md) | Ticket prices, multiple bets, and Teimosinha costs |

---

## 🛡️ Zero-PII Policy & Integrity Guardrails

1. **Strict Zero-PII Policy**: Never persist or commit real user Personal Identifiable Information (PII) in tracked files. This bans real birthdates (`YYYY-MM-DD`), full names, IDs, addresses, and personal accounts.
2. **Automated Guardrail**: The scanner `python3 scripts/check_no_pii.py` runs in the pre-commit hook and in the test suite. It checks code, configuration, tests, reports, and the Git index against a local blocklist. [`docs/agents/pii-policy.md`](docs/agents/pii-policy.md) lists the known gaps.
3. **Chi² Fairness Gate**: `./p4lottery scan` tests the draw history for uniformity with a Chi² test and prints a GO/NO-GO recommendation. A p-value of 0.05 or more shows no sign of bias.

### 📝 Documentation Style (ASD-STE100 & Vale)

Core English documentation follows **ASD-STE100 Simplified Technical English** and **Scientific Rigor**:

- Write in active voice with simple tenses and short sentences (max 20 words procedural, 25 words descriptive).
- Keep exact mathematical, statistical, and domain Technical Names via `.vale/styles/config/vocabularies/TechnicalNames/accept.txt`.
- Separate mathematical properties, empirical backtest results, and heuristic methods without unsubstantiated claims.

Localized reports under `reports/<country_code>/` and archived transcripts remain exempt.

**Quick Vale Install and Lint:**

```bash
# macOS: brew install vale | Windows: winget install errata-ai.Vale
# Linux: download release tarball into ~/.local/bin/vale (https://vale.sh/docs/install/)
vale docs/agents/documentation-style.md
vale README.md
```

`.git/hooks/pre-commit` (non-blocking when `vale` is absent) and `.github/workflows/docs-style.yml` enforce the bundled offline rules automatically.

- **Full Style and Vale Guide**: [`docs/agents/documentation-style.md`](docs/agents/documentation-style.md)
- **Agent Rule Contract**: [`.agents/rules/documentation-style.md`](.agents/rules/documentation-style.md)
- **Vale Configuration**: [`.vale.ini`](.vale.ini)

---

## ⚠️ Disclaimer

This tool supports mathematical research, complex systems analysis, and statistical exploration. Lottery draws are independent random events. The engine optimizes combinatorial coverage, portfolio equity, and structural filters. It does not provide financial advice or a guarantee of winning. Play responsibly.

## 📄 License

MIT © 2026 `p4lottery` Contributors. See [`LICENSE`](LICENSE).

The MIT license covers the code, tests, and documentation that this project wrote. Third-party material in this repository keeps its own license or copyright. This includes bundled agent skills and data files. See [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md). The repository does not store full-text copies of third-party pages. Our own-words notes are in [`docs/research/discovery/`](docs/research/discovery/README.md).
