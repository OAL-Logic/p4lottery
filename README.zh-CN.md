[English](README.md) | 简体中文

# p4lottery（预测引擎 v0.1.0 — Singularity）🚀🌌

> **数学与跨学科彩票预测引擎**，提供 160 条 CLI 命令、103 种预测策略、121 个结构过滤器和 2,360 个组合覆盖设计。它包含一套 30 份文档的前沿架构系列（90 个科学领域）、一个浏览器模拟实验室，以及位于 pre-commit 钩子和 CI 中的 PII 防护机制。

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)]()
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)]()
[![Strategies](https://img.shields.io/badge/strategies-103-orange.svg)]()
[![Filters](https://img.shields.io/badge/filters-121-emerald.svg)]()
[![Wheels](https://img.shields.io/badge/wheels-2%2C360%20designs-cyan.svg)]()
[![Frontier Sciences](https://img.shields.io/badge/scientific%20horizons-90%20disciplines-purple.svg)]()
[![PII guardrail](https://img.shields.io/badge/PII-guardrail-success.svg)](docs/agents/pii-policy.md)

> **证据状态。** 彩票开奖是相互独立的随机事件。下列研究没有显示任何策略能胜过随机选出的一张彩票。
>
> - 边缘理论研究在 3 个游戏上检验了 9 种理论。没有任何理论在 $p < 0.01$ 水平上显示出正向效应。参见 [`fringe-theories-empirical-evaluation.md`](reports/br/studies/fringe-theories-empirical-evaluation.md)。
> - 在盲测基线研究中，没有任何 Lotofácil 策略在 $p < 0.05$ 水平上与平均命中 9.0 个号码的随机期望存在差异（合并 $N$ = 133 期，最小合并 $p$ = 0.203）。参见 [`blind-baseline-vs-predictive-lift.md`](reports/br/studies/blind-baseline-vs-predictive-lift.md)。
> - 对当前周期缺失号码的滚动前进（walk-forward）检验没有发现优势。Mega-Sena：$N$ = 2892，$z$ = -1.71。Lotofácil：$N$ = 3642，$z$ = +0.80。参见 [CHANGELOG](CHANGELOG.md)。
> - 过滤器、轮盘（wheel）和投注组合会改变彩票的号码模式和覆盖范围，但不会改变单张彩票的中奖概率。

---

## 🏛️ 系统架构

```mermaid
flowchart TB
    accTitle: 系统容器与生态架构
    accDescr: 高层容器图，展示展示层客户端、API 与 CLI 网关、多层预测核心、存储引擎以及官方数据源。

    subgraph clients["🖥️ 展示与执行层"]
        cli["CLI 启动器<br/><code>./p4lottery</code>"]
        desktop["桌面工作室<br/><code>PySide6 / Qt6</code>"]
        cockpit["操作员驾驶舱<br/><code>PySide6 / OpenGL</code>"]
        tui["终端界面<br/><code>OpenTUI / TypeScript</code>"]
        web["网页版<br/><code>Vite / React (静态)</code>"]
        mobile["移动应用<br/><code>React Native</code>"]
        lab["交互式实验室<br/><code>25 个 JS 模拟器</code>"]
        portal["动态门户<br/><code>161 份已索引文档</code>"]
    end

    subgraph gateway_layer["⚡ 控制与接口网关"]
        cli_router["CLI 命令分发器<br/>(160 条命令)"]
        fastapi["FastAPI 核心引擎服务<br/>(REST 与 WebSocket)"]
        pqc_gw["Go 网关中心<br/>(PQC 与遥测)"]
    end

    subgraph engine_core["🧠 预测与分析核心"]
        direction TB
        diag_scan["6 层诊断扫描<br/>(GO / NO-GO 过滤)"]
        strat_ensemble["103 种策略集成<br/>(统计、ML、DL、物理、玄学)"]
        filter_funnel["121 过滤器漏斗<br/>(5 层，N-of-M 容错)"]
        boundary_swap["边界交换平衡器<br/>(随机算子)"]
        wheel_engine["组合轮盘引擎<br/>(2,360 个覆盖设计)"]
        risk_kelly["凯利下注与投资组合<br/>(分数资金分配器)"]
    end

    subgraph storage_layer["💾 高性能存储层"]
        duckdb[("DuckDB 分析存储<br/><code>data/lottery.db</code>")]
        inspections[("分区开奖 JSON<br/><code>data/inspections/</code>")]
        json_cache[("JSON 缓存<br/><code>data/cache/</code>")]
        jsonl_logs[("JSONL 日志<br/><code>data/*.jsonl</code>")]
    end

    subgraph external_sources["🌐 外部官方数据接入"]
        caixa["Caixa Econômica Federal (BR)<br/>7 个游戏适配器 + 辅助投注"]
        intl_lotteries["美国 / 欧盟全球目录<br/>Powerball, Mega Millions, EuroMillions"]
    end

    cli --> cli_router
    desktop --> engine_core
    desktop -.->|"遥测 (WebSocket)"| pqc_gw
    cockpit --> engine_core
    tui --> pqc_gw
    mobile --> pqc_gw
    pqc_gw --> fastapi
    lab -.->|"独立本地引擎"| lab
    web -.->|"静态站点，无后端"| web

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

## 🗺️ 仓库结构与内容地图（MOC）

### 顶层目录布局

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

### 领域内容地图（MOC）

| 领域 | 子系统 / 目录 | 主要职责与关键模块 | 核心参考与文档 |
|---|---|---|---|
| **预测核心** | [`engine/strategies/`](engine/strategies/) | 103 个多模态模型：统计（41）、机器学习（15）、深度学习（6）、基础模型（2）、前沿（39） | [Doc 15](docs/reference/architecture/15-Multi-Modal-Prediction-Mechanics-and-Frontier-Synthesis.md) · [Doc 16](docs/reference/architecture/16-Cross-Disciplinary-Frontier-Sciences-and-Complex-Systems.md) |
| **过滤器漏斗** | [`engine/modules/filters/`](engine/modules/filters/) | 5 层共 121 个过滤器：结构与奇偶（25）、位置、间隔与离散度（24）、代数、模运算与数字和（32）、历史、经验与共现（19）、自定义、空间与图论（21） | [过滤器参考](docs/filters/LOTTERY_FILTERS_REFERENCE.md) · [Doc 03（69 个过滤器规范）](docs/reference/architecture/03-Filters-Reference.md) · [过滤器 CSV](docs/reference/architecture/filters-catalog.csv) |
| **组合数学** | [`engine/wheels/`](engine/wheels/) | 2,360 个组合覆盖轮盘 $C(v, k, t, m)$、遗传轮盘优化器、关键号码轮盘 | [Doc 04](docs/reference/architecture/04-Wheeling-Systems.md) · [轮盘 CSV](docs/reference/architecture/wheels-catalog.csv) |
| **平衡算子** | [`engine/modules/hybrid_synthesis.py`](engine/modules/hybrid_synthesis.py) | 边界交换随机算子，用于平衡号码和、奇偶、十位分布和 AC 指标 | [Doc 15 §4](docs/reference/architecture/15-Multi-Modal-Prediction-Mechanics-and-Frontier-Synthesis.md) |
| **数据接入** | [`engine/adapters/`](engine/adapters/) | 自动抓取并解析 Caixa (BR)、Powerball、Mega Millions (US)、EuroMillions 以及 222 个全球游戏 | [Doc 09](docs/reference/architecture/09-Database-Schema.md) · [游戏 CSV](docs/reference/architecture/games-catalog.csv) |
| **命令路由** | [`engine/cli/`](engine/cli/) | 160 条命令，涵盖诊断、预测、轮盘、回测和自主副驾驶 | [主要工作流](#-命令参考) |
| **操作员驾驶舱** | [`cockpit/`](cockpit/) | PySide6 / OpenGL 驾驶舱，含多个视角（`express`、`studio`、`esoteric`、`printer`）。用 `./p4lottery cockpit` 启动 | [`cockpit/src/app.py`](cockpit/src/app.py) |
| **网页版** | [`web/`](web/) | 使用 Vite 和 React 19 构建的零后端静态站点 | [`web/package.json`](web/package.json) |
| **桌面客户端** | [`desktop/`](desktop/) | 原生 PySide6 / Qt 6 图形界面，含虚拟化 `QTableView` 表格、PyQtGraph 图表和异步工作线程 | [Doc 08](docs/reference/architecture/08-UI-Screen-Design-and-Navigation.md) |
| **模拟实验室** | [`docs/reference/`](docs/reference/) | 基于浏览器的交互式实验室（`frontier-synthesis-lab.html`，25 个模拟器）和动态门户（`dynamic-portal.html`，161 份文档） | [交互式实验室指南](#-交互式实验室与动态门户) |
| **前沿科学** | [`docs/reference/architecture/`](docs/reference/architecture/INDEX.md) | 30 部分架构规范系列（00–29），探索 90 个跨学科科学前沿 | [架构矩阵](#-架构与科学参考-30-份规范) |
| **API 与网关** | [`engine/api/`](engine/api/) · [`gateway/`](gateway/) | FastAPI REST 服务 + 高吞吐 Go PQC / 遥测网关中心 | [Doc 07](docs/reference/architecture/07-Architecture-and-Data-Model.md) |
| **周期与 Teimosinha** | [`engine/modules/cycle.py`](engine/modules/cycle.py) | 号码周期状态、周期在某个窗口内闭合的精确概率、滚动前进零假设检验，以及基于周期的彩票（`./p4lottery cycle`） | [技能](.agents/skills/lottery-teimosinha-cycle/SKILL.md) · [定价](docs/reference/pricing-and-multiple-bets.md) |
| **辅助投注** | [`engine/modules/dispatch/`](engine/modules/dispatch/) | 面向 Caixa Loterias 的 Playwright 投注器。它填写投注单。你在浏览器中登录并付款 | [浏览器投注策略](docs/agents/browser-dispatch.md) |
| **智能体技能与规则** | [`.agents/`](.agents/) | `.agents/skills/` 中的技能负责编排 `./p4lottery`。`.agents/rules/` 中的规则设定项目策略 | [`AGENTS.md`](AGENTS.md) · [CLI 策略](docs/agents/cli-policy.md) |
| **报告** | [`reports/`](reports/) | 按辖区和游戏整理的精选报告，以及实证研究 | [报告策略](docs/agents/reports.md) |
| **打包与发布** | [`packaging/`](packaging/) · [`.github/workflows/`](.github/workflows/) | 安装程序、PyInstaller 规格文件、CI 和发布工作流 | [发布指南](docs/reference/release-and-distribution.md) |
| **验证与质量保证** | [`tests/`](tests/) · [`scripts/`](scripts/) | 135 个测试模块、盲测历史回测和 PII 防护检查 | [零 PII 策略](docs/agents/pii-policy.md) · [`scripts/check_no_pii.py`](scripts/check_no_pii.py) |

---

## 🔄 端到端预测流水线

```mermaid
flowchart LR
    accTitle: 端到端预测与执行流水线
    accDescr: 从历史开奖数据接入，经诊断扫描、多模态策略集成、121 过滤器漏斗、边界交换平衡器、轮盘组合和下注的顺序数据流。

    inflow(["📥 官方开奖数据接入<br/>(JSON / HTML / CSV)"])
    scan{"🔍 6 层诊断<br/>Chi² 与熵扫描"}
    ensemble["🔮 103 种多模态集成<br/>(统计、ML、DL、物理)"]
    candidates["🎯 候选池<br/>(加权号码 / 彩票)"]
    funnel["🛡️ 121 过滤器漏斗<br/>(第 1–5 层淘汰)"]
    balance["⚖️ 边界交换平衡器<br/>(和值、奇偶与十位均衡)"]
    wheel["🎡 2,360 个覆盖轮盘<br/>(缩减式 C(v,k,t,m))"]
    stake["💰 凯利下注引擎<br/>(分数资金规模)"]
    outflow(["✅ 已验证的投资组合<br/>(+ 扫描结论)"])

    inflow --> scan
    scan -->|"GO 结论"| ensemble
    scan -->|"NO-GO 警告"| ensemble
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

## 🛡️ 121 过滤器漏斗架构

```mermaid
flowchart TD
    accTitle: 五层 121 过滤器评估漏斗
    accDescr: 121 过滤器评估引擎的结构层次，展示依次经过结构、位置、代数、历史和自定义各层，并带有容错接受机制。

    raw_tickets["🎟️ 原始候选组合"]

    subgraph tier1["第 1 层：结构与奇偶（25 个过滤器）"]
        t1["算术复杂度、平均值、生日偏差、<br/>跨度、合数个数"]
    end

    subgraph tier2["第 2 层：位置、间隔与离散度（24 个过滤器）"]
        t2["号码和、各球范围、<br/>相邻间隔、象限平衡"]
    end

    subgraph tier3["第 3 层：代数、模运算与数字和（32 个过滤器）"]
        t3["整除计数、数字空间、<br/>幻方谐波"]
    end

    subgraph tier4["第 4 层：历史、经验与共现（19 个过滤器）"]
        t4["AC 范围、冷号、常见对子与三元组、<br/>连号与十位模式"]
    end

    subgraph tier5["第 5 层：自定义、空间与图论（21 个过滤器）"]
        t5["排除集合、极值、禁用对子、<br/>黄金比例、至少包含一个、内核"]
    end

    relaxer{"⚖️ N-of-M 容错放宽器<br/>接受阈值 ($\ge 90\%$)？"}
    accepted["🏆 已接受的彩票组合"]
    rejected["❌ 被淘汰的候选"]

    raw_tickets --> tier1
    tier1 --> tier2
    tier2 --> tier3
    tier3 --> tier4
    tier4 --> tier5
    tier5 --> relaxer
    relaxer -->|"通过"| accepted
    relaxer -->|"未通过"| rejected

    classDef tierStyle fill:#f0f9ff,stroke:#0284c7,stroke-width:2px,color:#0369a1;
    classDef filterGate fill:#fef9c3,stroke:#ca8a04,stroke-width:2px,color:#713f12;
    classDef finalPass fill:#dcfce7,stroke:#16a34a,stroke-width:2px,color:#15803d;
    classDef finalFail fill:#fee2e2,stroke:#dc2626,stroke-width:2px,color:#991b1b;

    class tier1,tier2,tier3,tier4,tier5 tierStyle;
    class relaxer filterGate;
    class accepted finalPass;
    class rejected finalFail;
```

### 🔍 过滤器发现与动态检查（`p4lottery docs --filter`）

直接在终端中检查 5 层目录（共 121 个过滤器）中的任意过滤器。每次检查都会显示**数学公式、可视化 ASCII 图、Mermaid 架构图和实时 ASCII 仪表评估**：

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

> 完整的 3,500 多行百科全书详述全部 121 个过滤器，参见 [`LOTTERY_FILTERS_REFERENCE.md`](docs/filters/LOTTERY_FILTERS_REFERENCE.md)；发现速查表参见 [`FILTER_DISCOVERY_GUIDE.md`](docs/filters/FILTER_DISCOVERY_GUIDE.md)。
>
> 架构系列（Doc 03）和 `filters-catalog.csv` 规定了 69 个过滤器。引擎实现了 121 个（`./p4lottery docs filters`）。

---

## 📦 快速安装（无需源代码）

直接安装独立的 `p4lottery` CLI，**无需克隆仓库，也无需安装 Python**：

### 1. Linux / macOS（一行命令）

```bash
curl -fsSL https://raw.githubusercontent.com/OAL-Logic/p4lottery/main/packaging/install.sh | bash
```

*对照 `SHA256SUMS.txt` 校验 SHA-256，安装到 `~/.local/share/p4lottery`，并把 `p4lottery` 链接到 `~/.local/bin`。可通过 `P4LOTTERY_VERSION=v0.1.0` 指定版本，或用 `--uninstall` 卸载。*

### 2. Windows PowerShell（一行命令）

```powershell
irm https://raw.githubusercontent.com/OAL-Logic/p4lottery/main/packaging/install.ps1 | iex
```

*对照 `SHA256SUMS.txt` 校验 SHA-256，安装到 `%LOCALAPPDATA%\p4lottery`，并以幂等方式更新用户 `PATH`。*

### 3. Python 包（`uv` / `pipx` / `pip`）

如果你已经安装了 Python 3.11+：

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

*wheel 文件名包含版本号。`latest` URL 会在下一次发布后失效，因此上面的命令固定了版本。*

### 4. 直接下载二进制文件（GitHub Releases）

从官方 **[GitHub Releases](https://github.com/OAL-Logic/p4lottery/releases)** 页面下载预构建的独立压缩包（校验和见 `SHA256SUMS.txt`）：

| 目标 | 操作系统 / 架构 | 发布资源 | 运行方式 |
|---|---|---|---|
| **独立 CLI** | Linux (`x86_64`) | `p4lottery-linux-x86_64.tar.gz` | 解压后运行 `./p4lottery/p4lottery --help` |
| **独立 CLI** | macOS (`arm64`) | `p4lottery-macos-arm64.tar.gz` | 解压后运行 `./p4lottery/p4lottery --help` |
| **独立 CLI** | Windows (`x86_64`) | `p4lottery-windows-x86_64.zip` | 解压后运行 `.\p4lottery\p4lottery.exe --help` |
| **桌面应用（GUI）** | Windows / Linux / macOS | `p4lottery-{windows,linux,macos}.zip` | 解压后启动 `p4lottery.exe`、`./p4lottery` 或 `p4lottery.app` |

### 5. 便携模式（CLI 与桌面）

独立 CLI 和桌面应用都支持便携的自包含数据存储，路径优先级固定：

1. **`P4LOTTERY_DATA_DIR`** 环境变量 — 用户显式配置的数据目录。
2. **便携模式** — 通过 `--portable`、`P4LOTTERY_PORTABLE=1`，或可执行文件旁的空文件 `portable.flag` 启用。它把数据库和缓存存放在 `<executable_dir>/data`（冻结构建）或 `<cwd>/data`，适用于 U 盘和自包含文件夹。
3. **默认** — 把数据存放在当前工作目录（`./data`）。

```bash
# Use portable data directory next to the binary:
p4lottery --portable games

# Or point both CLI and Desktop to a custom folder:
P4LOTTERY_DATA_DIR=/path/to/my-data p4lottery games
```

### 6. 发布版本（维护者）

推送语义化版本标签，即可自动构建、冒烟测试、生成校验和并发布跨平台的 CLI 与桌面版本：

```bash
git tag v0.1.0 && git push origin v0.1.0
```

也可以通过 GitHub Actions 的 **`workflow_dispatch`** 手动触发 **Build and Release Standalone CLI**（`.github/workflows/release-cli.yml`）。提供 `tag_name` 即可发布 GitHub Release；留空则只构建并验证工作流产物。

> 📖 流水线架构细节和发布步骤，参见 [**发布与分发指南**](docs/reference/release-and-distribution.md)。

---

## 🚀 快速上手

使用统一的可执行启动器 [`./p4lottery`](./p4lottery)：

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

## 🧩 BMAD 定制

本仓库改造了 BMAD 方法和 `bmad-loop`。`BMAD.md` 列出每一项改造：配置覆盖、技能、循环策略和开发模型路由器。路由器根据 TOML 配置为每张工单选择模型和投入程度。请从 `scripts/bmad_loop_router.example.toml` 开始。

## 🍀 Teimosinha、周期与辅助投注

Teimosinha 指在连续多期开奖中重复投注同一张彩票。下列命令用于生成彩票并填写 Caixa 购物车。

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

- **投注文件**：由 `{"modalidade", "descricao", "jogos", "teimosinha"}` 条目组成的 JSON 列表。
- **人在回路**：投注器会打开可见的浏览器。你自己登录并付款。它不会替你付款，也不会绕过身份验证。
- **预算**：`--budget` 默认值为 BRL 80。投注器会丢弃超出预算的彩票，并且不会为此给出警告。请把 `--budget` 设为不低于总费用的值。
- **周期**：当每个号码都至少出现一次时，一个周期闭合。周期不会改变任何号码的出现概率。它只是在等价彩票中做选择的一条规则。参见 [`lottery-teimosinha-cycle` 技能](.agents/skills/lottery-teimosinha-cycle/SKILL.md)。

---

## 🎰 支持的游戏

| 辖区 | 分析适配器（`engine/adapters/`） | 辅助投注（`./p4lottery dispatch --list`） |
|---|---|---|
| 巴西（Caixa） | Mega-Sena, Lotofácil, Quina, Dupla Sena, Dia de Sorte, Lotomania, +Milionária | Mega-Sena, Lotofácil, Quina, Dupla Sena, Dia de Sorte, Lotomania, Loteca, Timemania, +Milionária, Super Sete |
| 美国 | Powerball, Mega Millions | 无 |
| 欧盟 | EuroMillions | 无 |

Loteca、Timemania 和 Super Sete 有投注器，但没有分析适配器。目录 `games-catalog.csv` 列出了 222 个游戏。游戏规则和辖区代码按游戏相互隔离。参见[游戏兼容性](docs/agents/game-compatibility.md)。

---

## 🧪 交互式实验室与动态门户

本项目提供零依赖、自包含的交互式网页资源，用于本地研究和深入探索：

* 🧪 **[交互式前沿综合实验室](docs/reference/frontier-synthesis-lab.html)**：
  - **25 个交互式可视化模块**：
    - *核心与组合数学*：三模态随机模拟器、Follower 矩阵、轨道 Mod-9 谐波、2,360 个覆盖轮盘浏览器、Pari-Mutuel 优化器。
    - *非线性动力学*：Takens 吸引子、Ising 自旋玻璃退火器、Kuramoto 振子网络、Chladni 空腔、Lorenz 对流吸引子。
    - *量子与波*：Feynman 路径积分、二维光学波前、KdV 孤子、时空辫。
    - *几何与拓扑*：Poincaré 双曲圆盘、离散 Ricci 流手术、RMT Marchenko-Pastur 谱滤波器、Bethe 格渗流。
    - *生物学与突变*：Hebbian STDP、二维 Turing 形态发生、Thom 尖点突变、Waddington 表观遗传景观。
    - *行为与信息*：Kahneman-Tversky 前景加权、Tsallis 非广延 $q$-熵、Zipf-Mandelbrot 双对数频率。
* 🌐 **[主动态参考门户](docs/reference/dynamic-portal.html)**：
  - **161 份技术文档**已建立索引，支持即时的客户端模糊搜索、分类筛选和实时 Markdown 渲染。

---

## 📚 架构与科学参考 (30 份规范)

本仓库收录了一套权威且数学严谨的 **30 部分架构系列**，在 [`docs/reference/architecture/`](docs/reference/architecture/INDEX.md) 中编目了 90 个跨学科科学前沿：

| # | 规范文档 | 关键理论与算法视野 |
|---|---|---|
| `00`–`14` | **核心架构与功能对等** | 构建计划、69 个过滤器规范、数据模型、线路语法、数据库模式、验证夹具。 |
| `15` | **[多模态预测与前沿综合](docs/reference/architecture/15-Multi-Modal-Prediction-Mechanics-and-Frontier-Synthesis.md)** | 三模态凸融合、高斯轨道谐波、Laplace 后验衰减、边界交换和值平衡器、2,360 轮盘目录。 |
| `16` | **[跨学科前沿与复杂系统](docs/reference/architecture/16-Cross-Disciplinary-Frontier-Sciences-and-Complex-Systems.md)** | Ising 自旋玻璃退火、Takens 相空间重构、持续同调 TDA、连续时间量子行走、Kolmogorov NCD。 |
| `17` | **[普适科学前沿与控制论综合](docs/reference/architecture/17-Universal-Scientific-Frontiers-and-Cybernetic-Synthesis.md)** | Chladni 声学空腔节线、太阳 S2 气压潮、E8 准晶格、Poincaré 双曲圆盘、Kuramoto 同步器。 |
| `18` | **[相对论时空、量子作用量与孤子](docs/reference/architecture/18-Relativistic-Spacetime-Quantum-Action-and-Soliton-Physics.md)** | Minkowski 因果光锥（$ds^2$）、Feynman 驻定作用量（$\delta\mathcal{S}=0$）、二维光学波前衍射、KdV 孤子、Giry 单子。 |
| `19` | **[拓扑辫、Ricci 曲率与神经全息力学](docs/reference/architecture/19-Topological-Braids-Ricci-Curvature-and-Neuro-Holographic-Mechanics.md)** | Artin 辫群 $B_n$、Jones 多项式不变量、离散 Ollivier-Ricci 图流手术、Hebbian STDP、Kozai-Lidov 长期共振。 |
| `20` | **[主统一科学认识论与奇点](docs/reference/architecture/20-Master-Unified-Scientific-Epistemology-and-Singularity-Architecture.md)** | Wilson 重整化群（RG）粗粒化、随机矩阵理论（RMT）Marchenko-Pastur 阈值、Liouville 相不变性、Lindblad 主方程。 |
| `21` | **[凝聚态、量子张量与 Langlands](docs/reference/architecture/21-Condensed-Matter-Quantum-Tensor-and-Langlands-Frontiers.md)** | Bethe 渗流阈值、BKT 拓扑涡旋解束缚、颗粒力链、Parisi RSB 超度量性、CKW 纠缠单配性、MPS/DMRG 张量、Ramanujan 扩张图。 |
| `22` | **[地球物理流体、演化生物学与密码学](docs/reference/architecture/22-Geophysical-Fluids-Evolutionary-Bio-and-Cryptographic-Manifolds.md)** | Kolmogorov K41 湍流级联、Rossby 行星波、Rayleigh-Bénard 对流、沙堆自组织临界性、Kimura 基因扩散、Turing 形态发生、LLL 最短向量。 |
| `23` | **[天体物理共振、神经主动推断与突变奇点](docs/reference/architecture/23-Astrophysical-Resonances-Neuro-Active-Inference-and-Catastrophe-Singularities.md)** | KAM 不变环面与 Arnold 扩散、Mukhanov-Sasaki 量子模式、黑洞 Page 曲线、Friston 变分自由能、Amari 连续神经场、Thom 尖点突变。 |
| `24` | **[非交换几何、弦与随机热力学](docs/reference/architecture/24-Noncommutative-Geometry-String-Duality-and-Stochastic-Thermodynamics.md)** | Connes 非交换几何、Moyal 星乘积、AdS/CFT 全息投影、Calabi-Yau 镜像对称、T 对偶、Jarzynski 等式、热力学不确定性（TUR）、Tsallis $q$-熵。 |
| `25` | **[理论生物学、表观遗传学与语言学](docs/reference/architecture/25-Theoretical-Biology-Epigenetics-and-Linguistic-Semantics.md)** | Waddington 表观遗传发育景观与 chreode、细菌群体感应、Kauffman $NK$ 网络（$K=2$ 混沌边缘）、Nowak 演化博弈、Chomsky PCFG 文法、Zipf-Mandelbrot 定律。 |
| `26` | **[范畴论、超材料与断裂力学](docs/reference/architecture/26-Category-Theory-Metamaterials-Quantum-Finance-and-Materials-Fracture.md)** | Grothendieck topos 与层上同调、伴随函子与单子、辫状弦图、SOFAR 声波导、Veselago 负折射率、Kahneman-Tversky 前景理论、Griffith 断裂。 |
| `27` | **[量子混沌、谱刚性与双曲几何](docs/reference/architecture/27-Quantum-Chaos-Spectral-Rigidity-and-Hyperbolic-Curvature.md)** | Bohigas-Giannoni-Schmit（BGS）能级排斥、量子 Zeno 冻结、谱形状因子（SFF 斜坡/平台）、OTOC 扰乱、Forman-Ricci 胞腔曲率、Gromov $\delta$-双曲空间。 |
| `28` | **[同伦类型论、元胞自动机与等离子体 MHD](docs/reference/architecture/28-Homotopy-Type-Theory-Cellular-Automata-and-Plasma-MHD.md)** | Voevodsky 泛等公理（$\operatorname{Id}(A, B) \simeq (A \simeq B)$）、高阶归纳类型（HIT）、Joyal 拟范畴、Wolfram Rule 110 图灵完备性、Levin $Kt$ 复杂度、Sweet-Parker 重联。 |
| `29` | **[时间生物学、量子达尔文主义与多元拓扑](docs/reference/architecture/29-Chronobiology-Quantum-Darwinism-and-Multivariate-Topology.md)** | FitzHugh-Nagumo 弛豫振子与不应期、相位响应曲线（PRC）、随机共振信噪比增益、Zurek 指针态、二维多方向双滤过、杯积与 Steenrod 平方。 |

---

## 📐 策略层级（103）

| 层级 | 数量 | 说明与示例 |
|------|-------|------------------------|
| 📈 **统计** | 41 | `weighted`、`bayesian`、`markov`、`monte_carlo`、`spectral`、`fourier_forecast`、`nash_equilibrium`、`graph_influence`、`hurst_memory` |
| 🤖 **机器学习** | 15 | `random_forest`、`gradient_boost`、`ml_regressor`（XGB/LGBM/CAT）、`stacking_ai`、`ensemble_pro`、`synapse` |
| 🧠 **深度学习** | 6 | `transformer`、`lstm`、`lstm_crf`、`cnn_1d`、`gru` |
| 🔭 **基础模型** | 2 | `timesfm`（通过 Google TimesFM 做零样本时间序列预测）、`tabfm`（通过 TabPFN 做零样本表格分类） |
| ✨ **复杂系统与前沿**| 39 | `sacred_manifold`、`tda_topology`、`ising_model`、`zeno_quantum`、`lyapunov_chaos`、`chladni_nodal`、`feynman_action`、`ricci_flow` |

---

## 🎯 命令参考

表中列出主要命令。运行 `./p4lottery --help` 可查看全部 160 条。

### ⭐ 主要工作流
| 命令 | 说明 |
|---------|-------------|
| `wizard` | 交互式引导分析与预测向导 |
| `fetch` | 从官方来源获取并缓存历史开奖数据 |
| `suggest` | 使用任意策略或集成生成优化后的彩票 |
| `analyze` | 完整统计仪表盘（14 个以上分析可视化视图） |
| `backtest` | 盲测历史样本外策略检验与 ROI 审计 |
| `forecast` | 多策略加权共识彩票 |
| `next` | 单行流水线：扫描 → 预测 → 操作结论 |
| `daily` | 晨间简报与摘要流水线 |
| `session` | 完整的 5 阶段开奖前决策循环 |

### 🔬 诊断与物理引擎
| 命令 | 说明 |
|---------|-------------|
| `dashboard` | Rich 终端分析驾驶舱 |
| `scan` | 6 层诊断扫描（GO/NO-GO 关口） |
| `signal` | 信噪比滚动窗口分析 |
| `cluster` | 无监督开奖聚类（K-Means/DBSCAN） |
| `stress-test` | 对抗性模式幻觉检验 |
| `entropy-scan` | Shannon、Tsallis 和 Kolmogorov 信息熵 |
| `variance-report` | 5 维波动状态检测器 |
| `markov-table` | 转移概率矩阵与后续号码分布 |
| `number-heat` | 全号码池命中/遗漏热力图网格 |

### 🎟️ 组合数学与下注
| 命令 | 说明 |
|---------|-------------|
| `wheel` | 组合覆盖设计（含 2,360 个目录的 $C(v, k, t, m)$） |
| `genetic-wheel` | 带边界平衡的进化轮盘优化器 |
| `multi-ticket` | 多彩票覆盖与重叠最小化器 |
| `suggest-swaps` | 面向和值/AC 平衡的单号码交换优化器 |
| `ticket-grade` | 依据已验证的历史指标为彩票评级（$A^+ \to F$） |
| `risk` | 分数 Kelly 准则资金与下注优化器 |
| `hedge` | 组合对冲投资组合生成器 |

---

## 🖥️ 桌面驾驶舱（Prophet 仪表盘）

原生 PySide6/Qt 6 取证驾驶舱，具备与主流商业彩票工作室相当的能力，且序列化延迟为零：

```bash
pip install -e ".[desktop]"
lottery-desktop        # or: python3 -m desktop.src.main
```

命令 `./p4lottery cockpit`（别名 `./p4lottery desktop`）会启动位于 `cockpit/` 的独立操作员驾驶舱。

特性包括虚拟化的高密度网格（`QTableView`）、实时 PyQtGraph 直方图、和谐过滤关口、交互式号码网格，以及异步多线程计算流水线。

---

## 🧑‍💻 开发

```bash
pip install -e ".[dev]"                          # pytest, ruff, mypy
git config core.hooksPath .githooks              # once per clone
python3 -m pytest                                # test suite
python3 scripts/check_no_pii.py                  # PII guardrail
python3 scripts/check_popperian_governance.py    # strategy tier governance
vale README.md                                   # documentation style
```

完整指南参见 [`CONTRIBUTING.md`](CONTRIBUTING.md)。如需报告漏洞，请遵循 [`SECURITY.md`](SECURITY.md)。

- **唯一的 CLI**：`./p4lottery` 是唯一的 CLI。请在 `engine/` 内添加功能，并通过它对外提供。参见 [CLI 策略](docs/agents/cli-policy.md)。
- **任意游戏**：不要硬编码号码池大小或选号个数。请在至少 3 种游戏类型上测试每项功能。参见[游戏兼容性](docs/agents/game-compatibility.md)。
- **钩子**：`pre-commit` 运行 PII 检查、治理检查和 Vale。`commit-msg` 和 `pre-push` 扫描黑名单词条。
- **PII 黑名单**：把 `pii-blocklist.example.txt` 复制为 `.pii-blocklist.local`，并添加真实姓名和证件号。Git 会忽略该文件。参见 [PII 策略](docs/agents/pii-policy.md)。
- **行尾符**：`.gitattributes` 以 LF 存储文本文件。已使用 CRLF 的文件保留 CRLF。
- **孤立分支 `data`**：不要把 `data` 合并到 `main`。[`Web Edition - Data Sync`](.github/workflows/web-data-sync.yml) 工作流会强制推送只有一个提交的孤立 `data` 分支（`draws/*.json` 和 `feed-probe-report.json`），以避免快照历史让 `main` 不断膨胀；[`Web Edition - Pages`](.github/workflows/web-pages.yml) 在构建时摄取较新的快照。

---

## 📖 项目文档

| 文档 | 用途 |
|---|---|
| [`AGENTS.md`](AGENTS.md) | 面向智能体和贡献者的规则：PII、游戏兼容性、CLI、报告和文档风格 |
| [`CONTEXT.md`](CONTEXT.md) · [`GLOSSARY.md`](GLOSSARY.md) | 领域背景与术语表 |
| [`DESIGN.md`](DESIGN.md) · [`EXPERIENCE.md`](EXPERIENCE.md) | 视觉识别与体验契约（用户旅程、语气、状态、无障碍） |
| [`CHANGELOG.md`](CHANGELOG.md) | 发布说明 |
| [`LICENSE`](LICENSE) | MIT 许可证文本 |
| [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md) | 第三方许可证以及我们未核实的内容 |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | 如何搭建项目、遵循哪些规则以及如何提交变更 |
| [`SECURITY.md`](SECURITY.md) | 受支持的版本以及如何报告漏洞 |
| [`docs/adr/`](docs/adr/) | 架构决策记录 |
| [`docs/agents/`](docs/agents/) | CLI、浏览器投注、游戏兼容性、报告、PII 和文档风格的策略 |
| [`docs/wiki/`](docs/wiki/) | 关于产品、策略、规划和报告的笔记 |
| [`docs/reference/pricing-and-multiple-bets.md`](docs/reference/pricing-and-multiple-bets.md) | 彩票价格、复式投注和 Teimosinha 成本 |

---

## 🛡️ 零 PII 策略与完整性防护

1. **严格的零 PII 策略**：绝不在受版本控制的文件中保存或提交真实用户的个人身份信息（PII）。这禁止真实出生日期（`YYYY-MM-DD`）、全名、证件号、住址和个人账户。
2. **自动防护**：扫描器 `python3 scripts/check_no_pii.py` 在 pre-commit 钩子和测试套件中运行。它对照本地黑名单检查代码、配置、测试、报告和 Git 索引。[`docs/agents/pii-policy.md`](docs/agents/pii-policy.md) 列出了已知缺口。
3. **Chi² 公平性关口**：`./p4lottery scan` 用 Chi² 检验测试开奖历史的均匀性，并输出 GO/NO-GO 建议。p 值不低于 0.05 表示没有偏差迹象。

### 📝 文档风格（ASD-STE100 与 Vale）

核心英文文档遵循 **ASD-STE100 简化技术英语**和**科学严谨性**：

- 使用主动语态、简单时态和短句（操作性句子最多 20 词，描述性句子最多 25 词）。
- 通过 `.vale/styles/config/vocabularies/TechnicalNames/accept.txt` 保留精确的数学、统计和领域技术名称。
- 区分数学性质、经验回测结果和启发式方法，不做无依据的断言。

`reports/<country_code>/` 下的本地化报告和已归档的会话记录仍然豁免。

**快速安装并运行 Vale：**

```bash
# macOS: brew install vale | Windows: winget install errata-ai.Vale
# Linux: download release tarball into ~/.local/bin/vale (https://vale.sh/docs/install/)
vale docs/agents/documentation-style.md
vale README.md
```

`.git/hooks/pre-commit`（缺少 `vale` 时不阻塞）和 `.github/workflows/docs-style.yml` 会自动执行内置的离线规则。

- **完整风格与 Vale 指南**：[`docs/agents/documentation-style.md`](docs/agents/documentation-style.md)
- **智能体规则契约**：[`.agents/rules/documentation-style.md`](.agents/rules/documentation-style.md)
- **Vale 配置**：[`.vale.ini`](.vale.ini)

---

## ⚠️ 免责声明

本工具用于支持数学研究、复杂系统分析和统计探索。彩票开奖是相互独立的随机事件。引擎优化的是组合覆盖、投资组合均衡和结构过滤器。它不提供财务建议，也不保证中奖。请理性参与。

## 📄 许可证

MIT © 2026 `p4lottery` 贡献者。参见 [`LICENSE`](LICENSE)。

MIT 许可证涵盖本项目自行编写的代码、测试和文档。本仓库中的第三方材料保留其各自的许可证或版权，包括随附的智能体技能和数据文件。参见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。本仓库不存储第三方网页的全文副本。我们用自己的话写成的笔记位于 [`docs/research/discovery/`](docs/research/discovery/README.md)。
