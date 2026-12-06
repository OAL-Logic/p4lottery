---
stepsCompleted: ['step-01-validate-prerequisites', 'step-02-design-epics', 'step-03-create-stories', 'step-04-final-validation']
status: final
inputDocuments: [
  '_bmad-output/planning-artifacts/prd.md',
  '_bmad-output/planning-artifacts/ux-design-specification.md',
  '_bmad-output/planning-artifacts/architecture.md',
  'mnt/c/ws/prj-lotto.LottoProphet',
  '_bmad-output/specs/spec-lottery-analytics-web-app/SPEC.md',
  '_bmad-output/specs/spec-lottery-analytics-web-app/stack-and-architecture.md',
  '_bmad-output/specs/spec-lottery-analytics-web-app/game-archetypes-and-features.md',
  '_bmad-output/specs/spec-lottery-analytics-web-app/failure-modes-and-compliance.md',
  '_bmad-output/planning-artifacts/architecture/web-pwa-architecture.md',
  '_bmad-output/planning-artifacts/architecture/web-pwa-contracts.md',
  '_bmad-output/planning-artifacts/architecture/architecture-lottery-engine-2026-11-27/ARCHITECTURE-SPINE.md',
  '_bmad-output/specs/spec-empirical-bias-and-validation-upgrades/SPEC.md',
  '_bmad-output/specs/spec-lottery-observatory/SPEC.md',
  '_bmad-output/specs/spec-pattern-flow-dashboard-and-chat/SPEC.md',
  '_bmad-output/specs/spec-epic-5-remediation/SPEC.md',
  '_bmad-output/specs/spec-epic-6-remediation/SPEC.md',
  'DESIGN.md',
  'EXPERIENCE.md'
]
version: '1.0.0'
---

# lottery-engine - Epic Breakdown v1.0.0

## Overview
This document provides the complete epic and story breakdown for the v11.1 Prophet Synthesis. We are integrating the analytical depth and desktop GUI capabilities of the LottoProphet project as a new alternative interface and intelligence tier.

## Requirements Inventory (v11.1 Additions)

### Functional Requirements
- **FR20 (Expected Value)**: Implement the game-theory based expected value model for combination scoring.
- **FR21 (LSTM-CRF)**: Implement sequence modeling for inter-number dependency detection.
- **FR22 (ML Ensemble)**: Integrate XGBoost, LightGBM, and CatBoost into a unified regressor tier.
- **FR23 (Desktop Client)**: Develop a multi-platform PySide6 interface with tabbed analysis.
- **FR24 (Feature Engineering)**: Implement sliding window time-series feature extraction.

### FR Coverage Map (v11.1 Additions)
- FR20: Epic 5 Story 5.1 - Game-Theoretic Expected Value Model
- FR21: Epic 5 Story 5.2 - Sequence Logic Brain (LSTM-CRF)
- FR22: Epic 5 Story 5.3 - Extended ML Hub (XGB/LGBM/CAT)
- FR23: Epic 5 Story 5.4 - Desktop Client Interface (PySide6)
- FR24: Epic 5 Story 5.3 - Extended ML Hub (Feature Engineering)

## Requirements Inventory (v11.0 Foundation — restored)

### Functional Requirements

FR1: Serialize planetary data (AC, MC, DC, IC) into agentic context via MCP.
FR2: Ingest real-time hardware-distilled entropy from physical QPUs.
FR3: Visualize "Resonance Intersection" point where planetary transits and quantum entropy converge.
FR4: Auto-adjust sampling temp based on real-time Solar (Kp-Index) and Seismic (USGS) jitter.
FR5: Simulate "Muon Strikes" (quantum bit-flips) during Riemannian projection.
FR6: Deploy distributed swarm of MARL agents to model lottery manifold.
FR7: Agents collaboratively evolve shared Riemannian state-vector based on collective lift.
FR8: Distill complex quantum models into classical-efficient policies (e.g., LSTMs) for edge inference.
FR9: Interactively weight "Expert Agent" priorities in TUI/App.
FR10: Automatically "hibernate" underperforming agents using recursive alpha-pruning.
FR11: Generate "Justified Number" backed by deterministic geodesic audit trail.
FR12: Maintain persistent, append-only Forensic Audit Ledger of all calculations.
FR13: Verify ticket against historical manifold state (Forensic Replay).
FR14: Calculate optimal bet sizes using Kelly Criterion based on swarm confidence.
FR15: Export narratives to Obsidian with deep-links to Geodesic Evidence Panel.
FR16: Terminate PQC-level TLS (Kyber) at gateway to protect agent tunnels.
FR17: Process sensitive hashing data (Name/Birth Date) on local device (Sovereignty).
FR18: Rotate crypto-algorithms without interrupting live predictive swarm.
FR19: Switch between Cloud QPU and Local VAE simulators based on latency/noise thresholds.

### NonFunctional Requirements

NFR1: Distilled inferences must complete in < 500ms (P99).
NFR2: Gateway PQC/MCP overhead must not exceed 20ms per request.
NFR3: 99.9% uptime for Astro-Quantum sidecar integration.
NFR4: 100% of agentic reasoning trajectories must be encrypted via PQC tunnels.
NFR5: Support up to 1,000 parallel MARL agents within a single Ray cluster.
NFR6: 3D visualization must handle 100k+ historical nodes with 60 FPS fluidity.
NFR7: 100% compatibility with Model Context Protocol 2.1 (JSON-RPC 2.0).

### Additional Requirements

- Initialize Ray RLlib Cluster v2.55.1 for decentralized orchestration.
- Implement PennyLane + AS-SQD for active sampling quantum bridge.
- Implement FastMCP (Python SDK 2.1) for Astro-Cartography Hub.
- Use Hybrid Data Tier: DuckDB (Audit Ledger) + Qdrant (Agent Memory).
- Implement X25519MLKEM768 at Gateway for PQC security.
- Standardize on WebGPU via @react-three/fiber v9.6 for cross-platform 3D parity.
- Frontend State: Zustand for real-time low-latency reactive updates.

### UX Design Requirements

UX-DR1: SpatialRetina component for interactive 3D Riemannian manifold with Astro-Lines.
UX-DR2: ForensicLedger component for live-scrolling, bi-directional audit trail.
UX-DR3: ResonanceSigil component for visual lock-on confirmation (Scanning, Converging, Locked).
UX-DR4: SwarmEqualizer component for tactile vertical sliders for multi-agent weighting.
UX-DR5: DistillationWaterfall component for binary-stream visualization of training convergence.
UX-DR6: Geodesic Ghosting pattern showing historical state-vector overlay during replay.
UX-DR7: Adhere to "Forensic Neon" color palette across TUI and App.

### FR Coverage Map

- FR1: Epic 1 Story 1.2 - Astro-Cartography MCP Server
- FR2: Epic 1 Story 1.3 - Quantum Distillation Sidecar
- FR3: Epic 2 Story 2.1 - The Spatial Retina (Riemannian Manifold)
- FR4: Epic 1 Story 1.2 - Astro-Cartography MCP Server
- FR5: Epic 2 Story 2.4 - Muon Strike Simulation (Cosmic Ray)
- FR6: Epic 3 Story 3.1 - Distributed MARL Swarm Orchestrator
- FR7: Epic 3 Story 3.2 - Collaborative Riemannian Evolution
- FR8: Epic 3 Story 3.5 - Algorithm Distillation Pipeline
- FR9: Epic 3 Story 3.3 - The Swarm Equalizer (Weighting UI)
- FR10: Epic 3 Story 3.4 - Automated Agent Hibernation
- FR11: Epic 4 Story 4.1 - Immutable Forensic Audit Ledger
- FR12: Epic 4 Story 4.1 - Immutable Forensic Audit Ledger
- FR13: Epic 4 Story 4.2 - Forensic Replay & Geodesic Ghosting
- FR14: Epic 4 Story 4.3 - Swarm-based Kelly Optimizer
- FR15: Epic 4 Story 4.4 - Intelligence Narrative Obsidian Export
- FR16: Epic 1 Story 1.1 - Post-Quantum Gateway Middleware
- FR17: Epic 1 Story 1.4 - Sovereign Local Hashing
- FR18: Epic 1 Story 1.5 - Zero-Downtime Crypto Rotation
- FR19: Epic 1 Story 1.3 - Quantum Distillation Sidecar

## Epic List

> **Execution Priority & Sequencing (Course Correction `2026-12-05` — see `sprint-change-proposal-2026-12-05.md`):**
> All numeric Epic IDs (`epic-1`–`epic-15`) remain unchanged to preserve git, retrospective, and story traceability. Active execution follows this priority queue:
> 1. **Finish Epic 7** (`7-4` `ready-for-dev`)
> 2. **Pull Epic 11 ahead** (`11-1`–`11-6`, Shared-Core Remediation from Epics 1 & 2 Retrospectives) immediately after Story `7-4`, ahead of Epics 8–10. *(Tracker note: `sprint_plan.py` sorts `development_status` numerically; stage `11-1` to `ready-for-dev` as soon as `7-4` closes so `sprint_plan.py status` routes to Epic 11 ahead of `8-1`.)*
> 3. **Resume Web PWA & Backlog:** **Epic 8** → **Epic 9** → **Epic 10** → **Epic 12** → **Epics 13–15**.

### Historical Baseline (v10.0 Pre-Public — Archived)
**Goal**: Archived pre-public internal milestone (`epic-0` in `historical_sprints`; `v10.0.0`, `2026-05-14`; superseded by the `0.1.0` public SemVer restart on `2026-11-27`, see `CHANGELOG.md` and `docs/CHANGELOG-legacy.md`). Summarizes the already-shipped cognitive narrative/Kelly core, 100+ vectorized filters, Go–Python bridge, TUI cockpit prototypes, sequential deep models (`v10-epic-7`), and regime/environmental telemetry modules (`v10-epic-8`).

### Epic 1: The Resonance Bridge (Foundation)
**Goal**: Synchronize the engine with physical planetary and quantum entropy sources via a secure Go Gateway hub.
**FRs covered**: FR1, FR2, FR4, FR16, FR17, FR18, FR19.

### Epic 2: The Oracle’s Retina (Spatial Visualization)
**Goal**: Visually explore the "Resonance Intersection" in a 3D high-dimensional manifold across TUI and App.
**FRs covered**: FR3, FR5.

### Epic 3: Bio-Cosmic Intelligence Swarm (The Brain)
**Goal**: Orchestrate a distributed swarm of MARL agents to model non-linear manifold curvature and distill policies.
**FRs covered**: FR6, FR7, FR8, FR9, FR10.

### Epic 4: The Asset Class Factory (Forensic Integrity)
**Goal**: Manage "Justified Numbers" backed by a deterministic, immutable audit trail and optimized bet sizing.
**FRs covered**: FR11, FR12, FR13, FR14, FR15.

### Epic 5: Prophet Synthesis (Interface & Intelligence)
**Goal**: Integrate the full analytical depth and GUI capabilities of LottoProphet as a cross-platform desktop alternative.
**FRs covered**: FR20, FR21, FR22, FR23, FR24.

### Epics 6–15 Overview Index
- **Epic 6:** Global Lottery Observatory Shell, Multi-Language SSG & Resilient Draw Archive *(done)*
- **Epic 7:** Off-Main-Thread Statistical Diagnostics, Bet-Slip X-Ray & Smart Filter Studio *(in-progress — finish `7-4` next)*
- **Epic 11 *(Pulled Ahead — Next after Epic 7)*:** Shared-Core Remediation from the Epic 1 & Epic 2 Retrospectives
- **Epic 8:** Verified Covering Wheel Lab, Full-History Checker & Monte Carlo Simulator
- **Epic 9:** Hypergeometric Odds/Tax Calculators, Offline Paper-Trade Vault & A4 Printable Slips
- **Epic 10:** CLI Internationalization & Multilingual Repository Documentation
- **Epic 12:** Epics 3–6 Retrospective Remediation
- **Epic 13:** Empirical Lottery Bias Remediation, Anti-Crowd Scorer & Validation Stack
- **Epic 14:** Exploratory Global Lottery Observatory (Waves 1–3)
- **Epic 15:** Pattern Flow Dashboard, Hypothesis Chat Workbench & Local MCP Server

---

## Historical Baseline: Pre-Public v10.0 (Archived — Done)

**Status:** `done` (Closed historical baseline — completed `2026-05-14`; retired individual v10 story files removed `2026-12-05` to eliminate prefix collisions with active Epics 1–8).  
**Traceability:** Preserved in `historical_sprints` in `_bmad-output/implementation-artifacts/sprint-status.yaml`, `_bmad-output/implementation-artifacts/legacy-v10-golden-master-report-2026-05-14.md`, and `docs/CHANGELOG-legacy.md`.

**Delivered Capabilities (Already Present in Codebase):**
- **Cognitive Briefing, Sentiment Matrix & Kelly Sizing** (`engine/modules/narrative.py`, `engine/modules/decision_matrix.py`, `engine/modules/risk.py`, `tests/test_narrative.py`, `tests/test_decision_matrix.py`, `tests/test_risk.py`)
- **Vectorized Filter Protocol (Tiers 1–5) & K-of-N Harmony Gate** (`engine/modules/filters/__init__.py`, `tier1_structural.py`..`tier5_custom.py`, `tests/test_filter_factory.py`, `tests/test_architect_compliance.py`)
- **Go–Python Bridge, Obsidian Metadata & TUI Cockpit Prototypes** (`engine/api/main.py`, `gateway/main.go`, `tests/test_bridge_timeout.py`, `engine/modules/geometry.py`, `engine/modules/wheels_wrg.py`, `tui/src/components/{FilterPalette,WheelMatrix,SpatialRetina}.ts`)
- **Deep Learning & Stacking AI (`v10-epic-7`)** (`engine/strategies/deep/{transformer,lstm_gru}.py`, `engine/strategies/ml/{stacking_ai,synapse}.py`, `tests/test_strategy_{transformer,recurrent,stacking}.py`)
- **Regime Dashboard & Environmental Chaos Prototypes (`v10-epic-8`)** (`engine/modules/{regime,environment,cosmic}.py`, `tests/test_{regime,environment,cosmic}.py`)

> **Note:** Active Epic 1 Story 1.5 (`1-5-zero-downtime-crypto-rotation.md`) belongs to Epic 1 (`FR18` Go Gateway PQC rotation), not Epic 0. Open runtime defects discovered in legacy code during Epics 1–6 retrospectives are tracked in **Epic 11** and **Epic 12**.

---

## Epic 1: The Resonance Bridge (Foundation)

Goal: Synchronize the engine with physical planetary and quantum entropy sources via a secure Go Gateway hub.

### Story 1.1: Post-Quantum Gateway Middleware

As a **Strategic Custodian**,
I want my predictive reasoning trajectories to be encrypted via post-quantum hybrid tunnels,
So that my high-value assets remain secure from future decryption attacks.

**Acceptance Criteria:**

**Given** the Go Gateway is running
**When** a client initiates a v11.0 session
**Then** the gateway must negotiate a `X25519MLKEM768` hybrid handshake
**And** all subsequent agent reasoning payloads must be 100% encrypted.

### Story 1.2: Astro-Cartography MCP Server

As a **Chaos Researcher**,
I want arcsecond-accurate planetary Great Circle data injected into the agentic context,
So that my predictions resonate with real-time cosmic geometry.

**Acceptance Criteria:**

**Given** the FastMCP server is active in `engine/modules/environment.py`
**When** a MARL agent requests `get_planetary_resonance`
**Then** the server must return coordinates for AC/MC/DC/IC lines using EAA standards.

### Story 1.3: Quantum Distillation Sidecar

As a **Data Alchemist**,
I want to ingest hardware-distilled entropy from physical QPUs,
So that my predictive swarm uses true quantum uncertainty instead of simulated noise.

**Acceptance Criteria:**

**Given** an active Amazon Braket session in `engine/modules/cosmic.py`
**When** a distillation job is triggered
**Then** the system must fetch hardware-distilled entropy
**And** automatically switch to the Local VAE simulator if latency exceeds 10s.

### Story 1.4: Sovereign Local Hashing

As a **Sovereign User**,
I want my intentional hashing data to be processed locally,
So that my private vibrational inputs (Name/Birth Date) never leave my device.

**Acceptance Criteria:**

**Given** user input in the Expo App
**When** the "Capture" button is triggered
**Then** the BLAKE2b hash must be calculated on-device
**And** only the resulting fingerprint is transmitted to the gateway.

### Story 1.5: Zero-Downtime Crypto Rotation

As a **Swarm Architect**,
I want to rotate cryptographic algorithms and keys without interrupting the live swarm,
So that the platform remains secure from quantum threats without predictive downtime.

**Acceptance Criteria:**

**Given** the Go Gateway `PQCMiddleware` and `CryptoRegistry`
**When** a key or algorithm rotation event is triggered during active sessions
**Then** the gateway must support versioned overlapping validity for old and new hybrid key pairs (`X25519` / `ML-KEM-768` / `ML-DSA-44`) without dropping live trajectories (`FR18`)
**And** broadcast a `ROTATION_EVENT` signal to the Telemetry Hub.

## Epic 2: The Oracle’s Retina (Spatial Visualization)

Goal: Visually explore the "Resonance Intersection" in a 3D high-dimensional manifold across TUI and App.

### Story 2.1: The Spatial Retina (Riemannian Manifold)

As a **Data Alchemist**,
I want an intuitive 3D exploration of non-linear lottery clusters,
So that I can identify geodesic minima in the high-dimensional manifold.

**Acceptance Criteria:**

**Given** a historical dataset in QCSC Mode
**When** the user opens the manifold view
**Then** the system must render a fluid 3D Riemannian surface
**And** maintain a stable 60 FPS fluidity even with 100k+ historical nodes.

### Story 2.2: The Resonance Intersection Sigil

As a **Strategic Custodian**,
I want clear visual feedback when a high-confidence vector is identified,
So that I can confidently "capture" a justified ticket.

**Acceptance Criteria:**

**Given** an agentic swarm finding a geodesic minimum
**When** the vector aligns with a planetary Great Circle intersection
**Then** the `ResonanceSigil` component must transition to a high-luminescence Matrix Green glow
**And** provide a "Geodesic Lock" haptic pulse on mobile devices.

### Story 2.3: The Distillation Waterfall UI

As a **Chaos Researcher**,
I want to visualize the active learning progress of the quantum distillation,
So that I can monitor the convergence of the quantum signal in real-time.

**Acceptance Criteria:**

**Given** a long-running QPU job from the Gateway
**When** progress tokens are received by the UI
**Then** the system must render a cascading hex-bit waterfall
**And** the waterfall must "crystallize" into nodes in the 3D manifold as the job completes.

### Story 2.4: Muon Strike Simulation (Cosmic Ray)

As a **Nerd Mode User**,
I want quantum bit-flips injected into my ticket generation process,
So that I can account for cosmic noise and prevent deterministic traps.

**Acceptance Criteria:**

**Given** a ticket generation sequence in Chaos Mode
**When** a simulated muon strike occurs (~0.5% probability)
**Then** a single number in the ticket must undergo a bit-flip mutation
**And** the event must be logged with a "COSMIC_RAY_DETECTED" tag in the Evidence Panel.

## Epic 3: Bio-Cosmic Intelligence Swarm (The Brain)

Goal: Orchestrate a distributed swarm of MARL agents to model non-linear manifold curvature and distill policies.

### Story 3.1: Distributed MARL Swarm Orchestrator

As a **Swarm Reliability Engineer**,
I want to scale predictive modeling to include hundreds of independent "Expert" agents,
So that I can maximize the search space for non-linear lottery clusters.

**Acceptance Criteria:**

**Given** a high-performance compute environment (Ray RLlib)
**When** the swarm is initialized via `engine/swarm/cluster.py`
**Then** the system must support up to 1,000 parallel MARL agents
**And** each agent must be able to independently sample from the QPU sidecar.

### Story 3.2: Collaborative Riemannian Evolution

As a **Data Alchemist**,
I want agents to share intelligence to find the global "Geodesic Minimum" faster,
So that the manifold curvature reflects the collective learning of the entire swarm.

**Acceptance Criteria:**

**Given** a distributed swarm in a learning session
**When** agents receive reward signals from out-of-sample draws
**Then** they must collaboratively update a shared Riemannian state-vector
**And** this manifold evolution must be visible in real-time in the 3D Spatial Retina.

### Story 3.3: The Swarm Equalizer (Weighting UI)

As a **Strategic Custodian**,
I want to directly influence agentic consensus via a tactile interaction model,
So that I can align the swarm with my own intuition or specific analytical focus.

**Acceptance Criteria:**

**Given** a live v11.0 orchestration session
**When** a user adjusts an agent's weight slider in the `SwarmEqualizer`
**Then** the system must immediately trigger a "Riemannian Ripple" color-wave in the 3D manifold
**And** recalculate the consensus ticket scores in less than 100ms.

### Story 3.4: Automated Agent Hibernation

As a **System Architect**,
I want to automatically silence "noisy" or underperforming agents,
So that the system maintains a high signal-to-noise ratio during consensus.

**Acceptance Criteria:**

**Given** a rolling 50-draw audit window
**When** an agent's "Lift over Random" falls below the statistical threshold
**Then** the system must automatically hibernate that agent from the active swarm
**And** log the hibernation event and rationale in the Forensic Ledger.

### Story 3.5: Algorithm Distillation Pipeline

As a **Mobile User**,
I want "Quantum-grade intuition" at the edge without a constant QPU connection,
So that I can generate high-fidelity tickets with sub-500ms latency on my device.

**Acceptance Criteria:**

**Given** a trained quantum model in the Amazon Braket cloud
**When** the `DistillationWaterfall` completes the training-transfer loop
**Then** the system must produce a classical-efficient LSTM policy
**And** verify the distilled policy maintains ≥ 90% signal fidelity compared to the original QPU sampling.

## Epic 4: The Asset Class Factory (Forensic Integrity)

Goal: Manage "Justified Numbers" backed by a deterministic, immutable audit trail and optimized bet sizing.

### Story 4.1: Immutable Forensic Audit Ledger

As a **Strategic Custodian**,
I want guaranteed integrity and reproducibility of every "Justified Number,"
So that I can mathematically defend my chosen assets.

**Acceptance Criteria:**

**Given** a generated ticket vector
**When** the "Capture" event is logged in `engine/modules/ledger.py`
**Then** the system must store the complete geodesic state-vector, agentic weights, and QPU fidelity scores
**And** this entry must be mathematically immutable within the DuckDB ledger.

### Story 4.2: Forensic Replay & Geodesic Ghosting

As a **Data Alchemist**,
I want to visually verify the exact mathematical conditions of a past winning ticket,
So that I can refine my swarm orchestration based on historical resonance.

**Acceptance Criteria:**

**Given** a ticket stored in the Sovereign Vault
**When** the user triggers "Forensic Replay" in the 3D view
**Then** the manifold must fade out the current state
**And** fade in a transparent "ghost" wireframe of the original geodesic convergence point.

### Story 4.3: Swarm-based Kelly Optimizer

As a **Strategic Player**,
I want mathematically optimal bet sizing to maximize long-term wealth growth,
So that I can leverage the swarm's confidence without over-exposing my bankroll.

**Acceptance Criteria:**

**Given** a consensus prediction from the MARL swarm
**When** the swarm confidence exceeds the baseline threshold
**Then** the system must calculate the optimal fractional bet size based on the user's vault balance
**And** display this as a "Confidence Leverage" signal in the dashboard.

### Story 4.4: Intelligence Narrative Obsidian Export

As a **Chaos Researcher**,
I want to maintain a personal research journal of "justified" predictive assets,
So that I can track long-term resonance trends in my Obsidian vault.

**Acceptance Criteria:**

**Given** a finalized v11.0 intelligence session
**When** the user triggers "Export to Obsidian"
**Then** the system must produce a formatted `.md` file containing the narrative
**And** include functional deep-links to the specific Geodesic Evidence Panel coordinates.

---

## Epic 5: Prophet Synthesis (Interface & Intelligence)

**Context Reference**: [Prophet Concepts: Game Theory & Sequence Modeling](docs/research/prophet-concepts.md)

### Story 5.1: Game-Theoretic Expected Value Model
**Technical Grounding**: Ported from `expected_value_model.py`.
```python
# LottoProphet Pattern: Feature Valuation
value_dict = {
    'even_odd_ratio': {},  # Parity logic
    'high_low_ratio': {},  # Magnitude logic
    'sum_range': {},       # Arithmetic logic
    'span_range': {},      # Spread logic
    'sequence_pattern': {} # Succession logic
}
```
**User Value**: Identify combinations that maximize the "Advantage Principle" based on historical structural ratios.

**Acceptance Criteria:**
- **Given** a historical dataset
- **When** the Expected Value strategy is invoked
- **Then** the system must calculate value scores for `even_odd_ratio`, `high_low_ratio`, and `sum_range`
- **And** output a normalized combination value score [0.0, 1.0].

### Story 5.2: Sequence Logic Brain (LSTM-CRF)
**Technical Grounding**: Ported from `model.py`.
```python
# LottoProphet Pattern: Deep Sequence Labeling
class LstmCRFModel(nn.Module):
    def __init__(self, input_dim, hidden_dim, output_dim, output_seq_length):
        self.lstm = nn.LSTM(input_dim, hidden_dim, batch_first=True)
        self.fc = nn.Linear(hidden_dim, output_dim * output_seq_length)
        self.crf = CRF(output_dim, batch_first=True)
```
**User Value**: Deep sequence modeling to ensure predicted tickets follow realistic dependency patterns.

**Acceptance Criteria:**
- **Given** a PyTorch environment
- **When** the LSTM-CRF model is initialized
- **Then** it must utilize a Bi-LSTM layer followed by a Conditional Random Field (CRF)
- **And** achieve a sequence-labeling accuracy ≥ v10.0 baselines.

### Story 5.3: Extended ML Hub (XGBoost/LightGBM/CatBoost)
**Technical Grounding**: Ported from `ml_models.py`.
```python
# LottoProphet Pattern: Multi-Regressor Ensemble
MODEL_TYPES = {
    'random_forest': 'random forest',
    'xgboost': 'XGBoost',
    'gbdt': 'gradient boosted tree',
    'ensemble': 'integrated model'
}
# Supports optional: lightgbm, catboost
```
**User Value**: Superior predictive lift via high-performance gradient boosting ensembles.

**Acceptance Criteria:**
- **Given** sliding-window features (frequency, gap, trend)
- **When** the ML Regressor hub is trained
- **Then** it must optimize parameters for XGBoost, LightGBM, and CatBoost
- **And** store the serialized models in `data/model_cache/`.

### Story 5.4: Desktop Client Interface (PySide6)
**Technical Grounding**: Ported from `lottery_predictor_app_new.py`.
```python
# LottoProphet Pattern: Multi-Tab Dashboard
self.tab_widget = QTabWidget()
self.tab_widget.addTab(self.main_tab, "predict")
self.tab_widget.addTab(self.expectedvalue_tab, "Expected value model")
self.tab_widget.addTab(self.analysis_tab, "data analysis")
```
**User Value**: A feature-rich desktop alternative for professional deep-dives.

**Acceptance Criteria:**
- **Given** a PySide6 environment
- **When** the Desktop Client launches
- **Then** it must present a multi-tabbed dashboard (Predict | Expected Value | Analysis | Logs)
- **And** adhere to the "Forensic Neon" color palette.

### Story 5.5: Real-time Telemetry WebSocket
**Technical Grounding**: Ported from `thread_utils.py`.
```python
# LottoProphet Pattern: Non-blocking Log Emitting
class LogEmitter(QObject):
    new_log = pyqtSignal(str)
    def emit_log(self, message):
        self.new_log.emit(message)
```
**User Value**: Real-time feedback for long-running distillation and training jobs.

**Acceptance Criteria:**
- **Given** an active analytical job
- **When** the Go Gateway emits a signal
- **Then** the Desktop Client must render a live-scrolling monospaced log stream
- **And** provide semantic highlighting for critical events.

---

## Requirements Inventory (v1.0.0 Web PWA — Epics 6+)

### Functional Requirements (Web PWA)

- **FR25 (Universal 6-Archetype Game Selection & `DrawRulesV1`):** Select any of `p4lottery`'s 10 launch adapters across all 6 global archetypes (sparse single-pool, high-density single-pool, zero-indexed `00–99`, multi-pool/bonus ball, multi-draw, categorical attributes) using `<cc>/<game>` canonical internal keys (mapped to `<cc>-<game>` URLs/filenames via `toUrlSlug()`/`fromUrlSlug()`), canonical `contestId` records (`draws: DrawOutcome[]`, ordered `pools: number[][]` + optional `attributes`), and 0-based `BigInt`/multi-word `Uint32Array` bitmasks (`value - pool.minNumber`, $N > 64$).
- **FR26 (Resilient Draw Ingestion & First-Class CSV/JSON Import):** Load pre-synced static draw snapshots (CI-ingested from the single-commit force-pushed orphan `data` branch into `web/public/data/`, never browser-fetched from GitHub Releases) with visible `Last Synced: Draw #N (YYYY-MM-DD)` freshness badges, cadence-derived stale-feed alerts, `workflow_dispatch` manual sync triggers, monotonic `contestId` guard rejecting stale regressions, and client-side manual CSV/JSON draw import.
- **FR27 (Exact Statistical Diagnostics & Spatial Heatmap):** Compute exact upper-tail $\chi^2$ uniformity p-values (Lanczos `lnGamma` + incomplete gamma), delay/gap Z-scores, p10–p90 bands, 5-bucket cycle-stage tracking, co-occurrence tables (pairs/triples/quads, depth-capped on high-density games), and 2D spatial board heatmaps (defaulting to `eraScope: 'active'`).
- **FR28 (Regional Analytical Slices):** Support US matrix-era date filtering, EU day-of-week splits (e.g., Tue vs. Fri) & rolling windows (`20/50/100/All`), and Asia combinatorial metrics (AC value, span, digit/root sums).
- **FR29 (3-State Pick Grid & Dual-Pool Anchors):** Cycle numbers across main and bonus pools through `Variable → Fixed → Excluded` (plus categorical chips for Dia de Sorte and mirror-ticket hook for Lotomania `00–99`).
- **FR30 (Histogram-Overlaid Filter Sliders & 4-Pillar Adherence Scorer):** Adjust dual-thumb combinatorial filter bounds overlaid on empirical historical histograms with a 1-click `"Recommended"` p10–p90 snap, and rank/score candidates via the transparent 4-pillar scorer (`cycle 30%`, `repetition 25%`, `delay 20%`, `structure 25%`) emitting per-ticket `reasons[]`/`warnings[]`.
- **FR31 (Verified $C(v,k,t,m)$ Covering Wheels & Budget/Key Modes):** Construct mathematically verified covering wheels (`full`, `abbreviated`, `key`, `budget`) from build-compiled exhaustively verified `CoveringDesignV1` tables (`web/public/data/covering/`, `source: 'mit-records' | 'generated-verified'`, with optional MIT `WynandVStaden/covering-design-records` component ingest and `recordSize` annotation) storing 0-based indices (`0..v-1`), explicit secondary/categorical attachment (`fixed`/`round-robin`/`cartesian`), recoverable `WHEEL_DESIGN_UNAVAILABLE` errors, and exact ticket counts/cost savings vs. full wheels.
- **FR32 (3-Step Live Wheel Walkthrough & Guarantee Simulator):** Execute `Pick → Generate → Check` with a `"Draw another simulated result"` button proving the conditional $t$-if-$m$ guarantee live on highlighted wheel tickets.
- **FR33 (*"Have My Numbers Ever Won?"* Full-History Checker):** Scan any single or multi-pick ticket (including bonus pools, categorical attributes, and multi-draw sub-draws) against every draw since Draw #1 using per-draw `matrixEra` ruleset lookup, reporting exact tier-by-tier hit counts and draw dates.
- **FR34 (Historical Strategy Backtesting & Monte Carlo EV Simulation):** Run multi-era historical backtests (per-draw `matrixEra` lookup) and `O(1)` streaming 100,000-trial Monte Carlo EV convergence simulations safely on desktop and mobile (capping above-100k stress runs on constrained devices with an inline notice) off-main-thread with streaming `PROGRESS`, macrotask `~40 ms` cooperative `CANCEL`, and `SplitMix64` stochastic parity.
- **FR35 (Interactive Hypergeometric Odds/Cost Table & Tax Calculator):** Render multi-pick (`minPick` to `maxPick`) exact `BigInt`/log-gamma hypergeometric odds and localized costs with expandable *"How it's calculated"* formula explainers, plus a Cash-vs-Annuity + Federal/State tax calculator.
- **FR36 (Paper-Trading Ledger & Syndicate Split Sheet):** Store virtual paper-traded ticket packs (auto-evaluated when new draws load) and multi-member syndicate share/prize split sheets using short non-PII seat aliases (e.g., `Seat 1`, `Member A`) with strict PII allowlist enforcement.
- **FR37 (Plain-Paper A4 Cut-Out Printable Slips):** Generate ink-efficient isolated `@media print` A4/Letter cut-out bet slips with exact grid marks, tabular numerals, and game/contest metadata.
- **FR38 (5-Locale SSG Routes, `?view=` Query Routing, `Intl` & RTL Plumbing):** Serve 56 pre-rendered Vite 8 SSR + `react-dom/server` routes (`/`, 5 `/<locale>/` hubs, 50 `/<locale>/<game>/` routes) across 5 launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`) with `import.meta.env.BASE_URL` resolution, `?view=<tool>` query routing (`dashboard`, `xray`, `wheels`, `ever-won`, `odds`, `vault`, `settings`) reserving `window.location.hash` exclusively for `#v1=` `UrlPackPayloadV1`, deterministic `dashboard` hydration, `Intl.NumberFormat`/`Intl.DateTimeFormat`, localized prize tiers/disclaimers, and `<html dir="rtl|ltr">` logical-layout plumbing.
- **FR39 (Offline PWA & Portable Vault Backup):** Operate cached games and tools 100% offline via tiered `vite-plugin-pwa@2.0.0` caching (`Precache` shell/fonts/rules, `NetworkFirst` draws, `CacheFirst` wheels) + Dexie 4 (6 stores + `Map` fallback + `navigator.storage?.persist?.()`), and export/import merge-default `VaultExportV1` JSON (with `BroadcastChannel` multi-tab sync) and PII-free compressed `#v1=` URL-hash ticket packs (`UrlPackPayloadV1`, `<= 4 KB` cap).

### Non-Functional Requirements (Web PWA)

> **Scope Note:** `NFR8`–`NFR16` below apply strictly to the Web PWA (`web/`) and are distinct from legacy Desktop v11.1 `NFR8`/`NFR9` in `_bmad-output/planning-artifacts/architecture.md`.

- **NFR8 (Static Hosting Envelope):** Published site strictly `< 1 GB` (`< 50 MB` initial artifact budget) and fits GitHub Pages' `100 GB/month` soft bandwidth envelope; zero backend servers, zero custom HTTP headers (`SharedArrayBuffer`/`coi-serviceworker` not required for default bundle; `AD-9`).
- **NFR9 (UI Responsiveness & Cooperative Cancellation):** All heavy compute (`INIT`, `ANALYZE`, `GENERATE`, `RANK`, `EVER_WON`, `BACKTEST`, `MONTE_CARLO`, `WHEEL`, `CANCEL`) runs in pure-TS Web Workers (with lazy dynamic `import()` chunked main-thread fallback; UI never imports `web/src/engine/` directly), fencing every request/response with `(jobId, gameSlug, datasetRevision)`, loading draws solely via `web/src/storage/` (`INIT` once per revision), yielding to the macrotask queue (`setTimeout(resolve, 0)` / `MessageChannel`) every `~40 ms` for prompt `CANCEL`, and using latest-wins superseding on `RANK`/`GENERATE` (`AD-2`).
- **NFR10 (Python-vs-TS Numerical Parity):** Deterministic math (`ANALYZE`, `RANK`, `EVER_WON`, deterministic `BACKTEST`, and `BigInt`/log-gamma hypergeometric odds) matches `p4lottery` Python golden-master fixtures within `<= 1e-9` tolerance across `br/mega-sena`, `br/lotofacil`, `us/powerball`, and `br/lotomania`; stochastic pipelines (`GENERATE`, `MONTE_CARLO`) validate parity via shared `SplitMix64` PRNG or bounded statistical convergence tolerances (`AD-3`).
- **NFR11 (Mobile Memory / iOS Jetsam Safety):** Worker strips raw draw arrays via `trimAnalysis()` before `postMessage` and executes Monte Carlo with bounded streaming chunk sizes and `O(1)` running accumulators so `100,000` trials complete safely within mobile iOS Safari Jetsam limits (capping above-100k stress runs on constrained devices with an inline stability notice; `AD-7`).
- **NFR12 (Safari/iOS 7-Day ITP Eviction Resilience):** `web/src/storage/` invokes `navigator.storage?.persist?.()` on initialization, and non-installed Safari/WebKit sessions with saved Vault data surface a non-blocking portability banner offering 1-click Vault JSON export, `#v1=` URL-hash copy (`<= 4 KB`), and "Add to Home Screen" PWA guidance (`AD-7`).
- **NFR13 (SEO-Safe Pre-Rendering):** Vite 8 SSR + `react-dom/server` pre-renders all 56 static routes (`/`, 5 `/<locale>/` hubs, 50 `/<locale>/<game>/index.html` routes) returning HTTP `200` with `import.meta.env.BASE_URL` resolution, localized `<title>`, `<meta>`, and `hreflang` tags, `?view=<tool>` query routing, and deterministic `dashboard` hydration—zero `404.html` SPA redirect hacks or `HashRouter` URLs (`AD-5`).
- **NFR14 (Accessibility Floor):** Both adaptive Light and Dark themes meet WCAG 2.2 AA+ (`>= 4.5:1` body, `>= 3:1` UI boundaries), keyboard/roving-`tabindex` pick grids, `aria-live="polite"` job status, zero-dependency inline `<svg>` charts (`AD-11`) with `<title>`/`<desc>` + shared-`Intl` `View Data Table` toggle, and `prefers-reduced-motion` support.
- **NFR15 (Radical Math Honesty & Regulatory Compliance):** Non-dismissible inline equal-probability notice inside generator/filter/wheel controls, responsible-play disclaimers resolved by `(game.jurisdiction, active locale)` with universal baseline (including Brazil Law 14,790/2023 SPA/MF & UKGC/ASA), strictly zero ads, zero affiliate/operator links, zero wager/payment facilitation, zero external telemetry/font CDNs, zero user accounts, and zero odds-improvement claims (`AD-8`, `AD-10`).
- **NFR16 (Zero PII & Single Canonical CLI):** Strict schema allowlist rejecting/stripping PII fields (`fullName`, `email`, `phone`, `birthDate`, government IDs) in `VaultExportV1` and `UrlPackPayloadV1`, short non-PII syndicate seat aliases only, `python3 scripts/check_no_pii.py` passes in CI, and `web/` never creates a competing CLI or embeds desktop Playwright dispatch (`AD-1`, `AD-8`).

### Additional Requirements (Web PWA Architecture)

- **Starter Template (Epic 6 Story 6.1):** Initialize monorepo `web/` with `node >= 22.12.0` (`npm`), `vite@8.4.0`, `react`/`react-dom@19.3.1`, `typescript@5.x` (strict mode), `vitest@4.x`, `react-i18next@18.0.3`, `i18next@27.2.10`, `dexie@4.4.7`, `vite-plugin-pwa@2.0.0`, CSS Modules (`*.module.css`) + `DESIGN.md` tokens, and self-hosted `.woff2` Observatory fonts (zero external font CDNs, zero `comlink`, zero Pyodide in default bundle; Phase 2 opt-in `pyodide@314.0.8` ML Lab deferred per `AD-9`).
- **Pre-Lock Live GitHub Actions Feed-Availability Probe:** Build and run a probe script generating `FeedProbeReportV1` across candidate global lottery endpoints to verify which official feeds are non-WAF-blocked from Actions runners before locking automated sync workflows (`AD-6`).
- **Contract Export & Parity Pipeline (`web/scripts/`):** Export `DrawRulesV1` JSON and `parity-fixture.v1.json` from Python `engine/adapters/`, enforce `<cc>/<game>` canonical internal keys vs. `<cc>-<game>` URL/filename slugs via `toUrlSlug()`/`fromUrlSlug()`, and run Python-vs-TS golden-master parity tests in CI (`AD-3`).
- **Verified Covering-Design Build Compiler (`AD-4`):** Compile compact, exhaustively verified `CoveringDesignV1` (`web/public/data/covering/index.json` + `<id>.json`) tables storing 0-based block indices (`0..v-1`) via `web/scripts/build-covering-designs.mjs` — ingesting MIT `WynandVStaden/covering-design-records` component files when supplied via `COVERING_RECORDS_DIR` (`source: 'mit-records'`) and annotating `recordSize` from MIT `data/*.tsv`, and otherwise constructing exhaustively verified greedy covers with redundancy removal (`source: 'generated-verified'`), supporting explicit secondary/categorical attachment (`fixed`/`round-robin`/`cartesian`) and recoverable `WHEEL_DESIGN_UNAVAILABLE` errors (`AD-4`).
- **Zero-Dependency Typed `postMessage` Worker RPC:** Implement discriminated unions (`INIT`, `ANALYZE`, `GENERATE`, `RANK`, `EVER_WON`, `BACKTEST`, `MONTE_CARLO`, `WHEEL`, `CANCEL` → `PROGRESS`, `RESULT`, `ERROR`, `CANCELLED`) fenced by `(jobId, gameSlug, datasetRevision)`, `web/src/storage/` as sole draw loader (`INIT` once per revision), macrotask `~40 ms` yields (`setTimeout(resolve, 0)` / `MessageChannel`), latest-wins `RANK`/`GENERATE`, and lazy dynamic `import()` `MainThreadChunkedExecutor` fallback in `web/src/worker/client.ts` (`AD-2`).
- **Single Storage Repository Facade (`web/src/storage/`):** Encapsulate Dexie 4 (6 stores: `games`, `presets`, `analyses` keyed by `(gameSlug, datasetRevision)`, `settings`, `cache`, `metadata`) + in-memory `Map` fallback, `navigator.storage?.persist?.()`, `localStorage['p4_theme']` pre-paint mirror, merge-default `VaultExportV1` (`presets` + `settings`) + `BroadcastChannel` multi-tab sync, and `#v1=` `UrlPackPayloadV1` (`<= 4 KB` cap) (`AD-7`).
- **Zero-Bloat GitHub Pages CI/CD:** Deploy via `actions/configure-pages` → `actions/upload-pages-artifact` (`retention-days: 1`) → `actions/deploy-pages` with incremental snapshots persisted exclusively on a **single-commit force-pushed orphan `data` branch** ingested into `web/public/data/` at CI build time (never browser-fetched from GitHub Releases), `workflow_dispatch` manual sync trigger, cadence-derived stale-feed alerts, and tiered `vite-plugin-pwa@2.0.0` caching (`Precache` shell/fonts/rules, `NetworkFirst` draws, `CacheFirst` wheels) (`AD-6`).

### UX Design Requirements (Web PWA)

- **UX-DR8 (Observatory Adaptive Tokens & Typography):** Implement `DESIGN.md` CSS custom properties for Light (`#FAF4EA`) and Dark (`#15121F`) via CSS Modules (`*.module.css`), self-hosted `.woff2` `Space Grotesk` / `Hanken Grotesk` / `JetBrains Mono` (`tabular-nums`, zero external font CDNs), printmaker offset shadows, `localStorage['p4_theme']` pre-paint FOUC prevention, and CSS Logical Properties (`margin-inline-start`, `border-inline-start`) for RTL mirroring (`AD-7`, `AD-10`).
- **UX-DR9 (Responsive PWA Shell):** Build `{components.pwa-topbar}` (Game Switcher, Locale/RTL Switcher, `{components.freshness-pill}`, Theme toggle), collapsible Desktop/Tablet sidebar (`220px`), and Mobile `{components.pwa-bottom-nav}` (`Dashboard | X-Ray | Wheels | Vault`) navigating via `?view=<tool>` (`AD-5`).
- **UX-DR10 (Specimen Balls & 3-Second Ticket X-Ray Card):** Implement `{components.specimen-ball}` (primary indigo) and `{components.specimen-ball-bonus}` (vermilion wash) with colorblind-safe `ODD`/`EVN` micro-labels and `{components.ticket-xray-card}` (`4px` inline-start rail, 3-tile Hygiene strip, Honest Odds footer).
- **UX-DR11 (Interactive 3-State Bet-Slip X-Ray Pick Grid):** Tap/`Space`/`Enter` + roving-`tabindex` grid cycling `{components.pick-cell-variable}` → `{components.pick-cell-fixed}` → `{components.pick-cell-excluded}` (`VAR`/`FIX`/`EXC` badges), dual-pool `{components.pick-cell-bonus}`, `00–99` Lotomania scaling, and live ball/slip X-Ray inspection.
- **UX-DR12 (Histogram-Overlaid Filter Sliders):** Dual-thumb `{components.filter-histogram-slider}` layered over empirical SVG histograms with `{colors.chart-band-p10-p90}` 1-click **`Recommended`** (`r` shortcut) snap.
- **UX-DR13 (Inline Equal-Probability Honesty Badge & Observatory Voice):** Render non-dismissible `{components.honesty-badge}` inside generator/filter/wheel controls using warm Observatory microcopy (zero casino hype, zero scolding; `AD-8`).
- **UX-DR14 (3-Step Wheel Lab & Live Guarantee Highlight):** Guided `Pick → Generate → Check` UI with explicit secondary/categorical attachment controls (`fixed`/`round-robin`/`cartesian`), cost-savings callout, and Botanical Teal (`{colors.pass}`) live ticket highlight on `"Draw another simulated result"` (`AD-4`).
- **UX-DR15 (*"Ever Won?"*, Odds/Tax & Reality Cards):** Tier-by-tier history hit view (per-draw `matrixEra` lookup) and multi-pick `BigInt`/log-gamma odds/tax calculator wrapped in `{components.odds-reality-card}` with expandable formula explainer (`AD-3`).
- **UX-DR16 (Offline, Stale-Feed, Worker Progress & Safari-ITP States):** Implement `{components.status-banner-offline}`, `{components.status-banner-stale}` (cadence-derived alert linking to `?view=settings` CSV/JSON import), `{components.worker-progress-bar}` (with `Esc`/Cancel & above-100k constrained-device stress-run cap notice), and the Safari 7-Day ITP Vault Portability Banner (`AD-6`, `AD-7`).
- **UX-DR17 (Zero-Dependency Inline SVG Charts + Data Tables — `AD-11`):** Accessible inline `<svg>` charts (`role="img"`, `<title>`/`<desc>`) accepting raw typed data series + locale/unit metadata so `<svg>` ticks and the keyboard-accessible **`View Data Table`** toggle share a single `Intl` formatting path for frequency, delay heatmap (`heatmap-low/mid/high`), sum histogram, cycle bars, co-occurrence matrix, and Monte Carlo convergence.
- **UX-DR18 (Plain-Paper A4 `@media print` Bet Slips):** Ink-efficient isolated `@media print` hairline-bordered A4/Letter cut-out sheet (`Ctrl/Cmd + P`) from `?view=wheels` and `?view=vault` with zero PII (`AD-10`).
- **UX-DR19 (Elena's E2E PWA Journey Verification):** End-to-end UX validation matching `EXPERIENCE.md` Flow 3 across Desktop/Mobile viewports, Light/Dark themes, and LTR/RTL locales.

### FR Coverage Map (v1.0.0 Web PWA — Epics 6+)

- **FR25:** Epic 6 — Universal 6-Archetype Game Selection & `DrawRulesV1`
- **FR26:** Epic 6 — Resilient Draw Ingestion & First-Class CSV/JSON Import
- **FR27:** Epic 7 — Exact Statistical Diagnostics & Spatial Heatmap
- **FR28:** Epic 7 — Regional Analytical Slices (Matrix-Era, Weekday, AC Value)
- **FR29:** Epic 7 — 3-State Pick Grid & Dual-Pool Anchors
- **FR30:** Epic 7 — Histogram-Overlaid Filter Sliders & 4-Pillar Adherence Scorer
- **FR31:** Epic 8 — Verified $C(v,k,t,m)$ Covering Wheels & Budget/Key Modes
- **FR32:** Epic 8 — 3-Step Live Wheel Walkthrough & Guarantee Simulator
- **FR33:** Epic 8 — *"Have My Numbers Ever Won?"* Full-History Checker
- **FR34:** Epic 8 — Historical Strategy Backtesting & Monte Carlo EV Simulation
- **FR35:** Epic 9 — Interactive Hypergeometric Odds/Cost Table & Tax Calculator
- **FR36:** Epic 9 — Paper-Trading Ledger & Syndicate Split Sheet
- **FR37:** Epic 9 — Plain-Paper A4 Cut-Out Printable Slips
- **FR38:** Epic 6 — 5-Locale 56-Route SSG, `?view=` Query Routing, `Intl` Formatting & RTL Plumbing
- **FR39:** Epic 9 — Offline PWA & Portable Vault Backup

## Epic List (v1.0.0 Web PWA — Epics 6–9)

### Epic 6: Global Lottery Observatory Shell, Multi-Language SSG & Resilient Draw Archive
**Goal:** Users worldwide open any of 56 pre-rendered Vite 8 SSR/SSG routes (`/`, 5 `/<locale>/` hubs, and 50 `/<locale>/<game>/` routes with `?view=<tool>` query routing) across 5 launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`, RTL-ready) and 10 global adapters (all 6 archetypes), switch games and Light/Dark Observatory themes without FOUC, inspect cadence-derived draw freshness badges, import custom CSV/JSON draw histories, and receive zero-bloat GitHub Pages updates from probe-verified feeds via a single-commit orphan `data` branch.
**FRs covered:** FR25, FR26, FR38.

### Epic 7: Off-Main-Thread Statistical Diagnostics, Bet-Slip X-Ray & Smart Filter Studio
**Goal:** Users run exact $\chi^2$ uniformity tests, delay Z-scores, 5-bucket cycles, co-occurrence tables, 2D spatial heatmaps, and regional slices (matrix-era, Tue/Fri splits, AC value) without UI freezes via `(jobId, gameSlug, datasetRevision)`-fenced Worker RPC and `AD-11` inline SVG charts, then use the 3-state Bet-Slip X-Ray (`Variable / Fixed / Excluded`) and histogram-overlaid filter sliders (`Recommended` p10–p90 band) on `?view=xray` to generate and score tickets with transparent rationales and inline equal-probability honesty.
**FRs covered:** FR27, FR28, FR29, FR30.

### Epic 8: Verified Covering Wheel Lab, Full-History Checker & Monte Carlo Simulator
**Goal:** Users construct mathematically verified $C(v,k,t,m)$ covering wheels (compiled via `web/scripts/build-covering-designs.mjs` into `web/public/data/covering/` with 0-based indices, exhaustively verified `mit-records` / `generated-verified` provenance, explicit secondary/categorical attachment, and recoverable `WHEEL_DESIGN_UNAVAILABLE` handling) with exact cost-savings vs. full wheels on `?view=wheels`, prove conditional win guarantees live via `"Draw another simulated result"`, run 1-click *"Have My Numbers Ever Won?"* scans since Draw #1 (per-draw `matrixEra` lookup) on `?view=ever-won`, and execute cancellable `O(1)` streaming 100,000-trial Monte Carlo EV simulations (Jetsam-safe on mobile) and historical backtests.
**FRs covered:** FR31, FR32, FR33, FR34.

### Epic 9: Hypergeometric Odds/Tax Calculators, Offline Paper-Trade Vault & A4 Printable Slips
**Goal:** Users inspect exact `BigInt`/log-gamma multi-pick hypergeometric odds/cost tables with math explainers on `?view=odds`, estimate jackpot Cash-vs-Annuity tax payouts, track zero-money paper-traded tickets and PII-free syndicate splits offline on `?view=vault` in Dexie 4 (`BroadcastChannel` multi-tab sync), protect saved state from Safari's 7-day ITP eviction via `navigator.storage?.persist?.()`, merge-default Vault JSON, `#v1=` URL-hash (`<= 4 KB`), and PWA install prompts, and print plain-paper A4 cut-out bet slips.
**FRs covered:** FR35, FR36, FR37, FR39.

---

## Epic 6: Global Lottery Observatory Shell, Multi-Language SSG & Resilient Draw Archive

### Story 6.1: Monorepo `web/` Starter, `DrawRulesV1` Contract Export & Adaptive Observatory Tokens

As a `p4lottery` user opening the web app,
I want a fast, cleanly themed Observatory foundation backed by the exact same universal game rules as `./p4lottery`,
So that every global lottery archetype loads accurately in Light or Dark mode with zero hardcoded pool limits or external font dependencies.

**Acceptance Criteria:**
- **Given** the `p4lottery` monorepo root (`AD-1`)
- **When** the `web/` workspace is initialized with `node >= 22.12.0` (`npm`), `vite@8.4.0`, `react@19.3.1`, `react-dom@19.3.1`, `typescript@5.x` (strict mode), `vitest@4.x`, `react-i18next@18.0.3`, `i18next@27.2.10`, `dexie@4.4.7`, and `vite-plugin-pwa@2.0.0` (zero `comlink`, zero Pyodide in default bundle per `AD-9`)
- **Then** `web/scripts/export-draw-rules.py` exports valid `DrawRulesV1` JSON for all 10 existing BR/US/EU adapters covering all 6 archetypes (including `br/lotomania` `00–99` $N=100$, `us/powerball` `5/69+1/26`, `br/dupla-sena` multi-draw, and `br/dia-de-sorte` categorical), and `web/src/contracts/` enforces `<cc>/<game>` as the sole canonical internal key while converting to/from `<cc>-<game>` URL segments and flat filenames exclusively via `toUrlSlug()` / `fromUrlSlug()` (matched against the registered adapter list, never blind regex)
- **And** `web/src/styles/tokens.css` and CSS Modules (`*.module.css`) implement all `DESIGN.md` Light (`#FAF4EA`) and Dark (`#15121F`) tokens, self-hosted `.woff2` `Space Grotesk` / `Hanken Grotesk` / `JetBrains Mono` fonts (`tabular-nums`, strictly zero external font CDNs per `AD-10`), and CSS Logical Properties (`margin-inline-start`, `border-inline-start`)
- **And** `web/` exposes no competing CLI utility, never embeds desktop Playwright dispatch, and passes `python3 scripts/check_no_pii.py`.

### Story 6.2: Responsive Observatory PWA Shell, Global Game Switcher & 5-Locale `Intl`/RTL Navigation

As a global lottery player on desktop, tablet, or mobile,
I want to switch seamlessly between any supported world lottery, language, tool view, and Light/Dark theme inside a responsive shell,
So that numbers, currencies, dates, and layouts adapt accurately to my region and device without theme flicker or broken deep links.

**Acceptance Criteria:**
- **Given** a user visits any `/<locale>/<game>/` route (where `<game>` is the `<cc>-<game>` URL slug mapped via `fromUrlSlug()` to canonical `<cc>/<game>`)
- **When** the Observatory shell renders across Desktop (`>= 1024px`), Tablet (`768–1023px`), and Mobile (`< 768px`)
- **Then** `{components.pwa-topbar}` displays the Global Game Switcher (all 10 adapters grouped by country/vendor), 5-locale switcher (`en-US`, `pt-BR`, `es`, `fr`, `de` with `<html dir="ltr|rtl" lang="...">` plumbing), `{components.freshness-pill}`, and persisted Light/Dark toggle (`prefers-color-scheme` default, mirrored by `web/src/storage/` to `localStorage['p4_theme']` and read once by an inline pre-paint `<script>` in the SSG shell to prevent FOUC per `AD-7`)
- **And** Desktop shows the `220px` sidebar, Tablet collapses it into a drawer, and Mobile shows `{components.pwa-bottom-nav}` (`Dashboard | X-Ray | Wheels | Vault`); all tool views (`dashboard` default, `xray`, `wheels`, `ever-won`, `odds`, `vault`, `settings`) route strictly via `?view=<tool>` query parameters (e.g., `/<locale>/<game>/?view=xray`), resolving all internal links and static asset fetches relative to `import.meta.env.BASE_URL` and reserving `window.location.hash` exclusively for `#v1=` `UrlPackPayloadV1` (`AD-5`)
- **And** pre-rendered HTML hydrates deterministically on the default `dashboard` shell before activating non-default `?view=` or `#v1=` overlays inside a client-only boundary (`AD-5`), and all numbers, currencies, and dates format via native `Intl.NumberFormat`/`Intl.DateTimeFormat` while isolating specimen numerals in `dir="ltr"` spans, meeting WCAG 2.2 AA+ contrast and keyboard `Tab`/`Esc` focus rules.

### Story 6.3: Pre-Lock Live Feed Probe, Monotonic Draw Archive & First-Class CSV/JSON Import

As an analytical player relying on up-to-date draw histories,
I want transparent draw freshness indicators and first-class manual CSV/JSON draw import backed by probe-verified feeds,
So that upstream lottery WAF blocks, 60-day Actions cron-rot, or stale scrapers never prevent me from analyzing my games.

**Acceptance Criteria:**
- **Given** candidate official draw endpoints across the 10 launch adapters
- **When** the pre-lock GitHub Actions probe script runs (`FeedProbeReportV1`, `AD-6`)
- **Then** it records HTTP status, WAF/timeout failures, and freshness per jurisdiction so only non-WAF-blocked feeds are enabled for automated sync, and the sync workflow persists incremental snapshots exclusively to a **single-commit force-pushed orphan `data` branch** (ingested into `web/public/data/` at Pages build time, never browser-fetched directly from GitHub Releases) with a `workflow_dispatch` manual sync trigger countering GitHub's 60-day cron auto-disable
- **And** `web/src/storage/` is the sole loader of draw snapshots and CSV/JSON overrides, encapsulating Dexie 4 (`games`, `cache`, `metadata` stores) with transparent in-memory `Map` fallback, `navigator.storage?.persist?.()` on initialization (`AD-7`), and a monotonic `contestId` guard that rejects stale regressions unless explicitly overridden by user CSV/JSON import
- **And** every game header displays `Last Synced: Draw #N (YYYY-MM-DD)` in `{components.freshness-pill}`, surfaces `{components.status-banner-stale}` via cadence-derived stale-feed alerts, and lets the user import a schema- and size-validated custom CSV/JSON draw file in `/<locale>/<game>/?view=settings` with clear validation feedback.

### Story 6.4: Build-Time 56-Route Vite 8 SSG Pre-Rendering & Zero-Bloat GitHub Pages CI/CD

As a user discovering the app via search or sharing a localized game link,
I want every localized hub and game URL to return HTTP 200 with localized metadata, tiered offline caching, and zero-bloat GitHub Pages deployment,
So that deep links work reliably on root or `/<repo>/` paths, search engines index every locale, and daily data updates never bloat the repository.

**Acceptance Criteria:**
- **Given** the 5 launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`) and 10 launch adapters
- **When** `npm run build` executes in `web/`
- **Then** a zero-extra-framework Vite 8 SSR (`vite build --ssr`) + `react-dom/server` prerender script in `web/src/ssg/` emits **56** real pre-rendered `index.html` files — `/` (site root locale chooser/redirect), 5 `/<locale>/` locale hubs, and 50 `/<locale>/<game>/index.html` routes (using `<cc>-<game>` slugs via `toUrlSlug()`) — with localized `<title>`, `<meta name="description">`, `hreflang` alternates, `<html lang="..." dir="ltr|rtl">`, `import.meta.env.BASE_URL` resolution for root and `/<repo>/` project-site paths, `?view=<tool>` query routing (reserving `window.location.hash` exclusively for `#v1=`), and deterministic `dashboard` hydration before client-only `?view=`/`#v1=` activation (zero `404.html` redirect hacks and zero `HashRouter` URLs per `AD-5`)
- **And** `vite-plugin-pwa@2.0.0` enforces tiered caching (`AD-6`): `Precache` only the shared JS/CSS app shell, self-hosted `.woff2` fonts, and `DrawRulesV1`; `NetworkFirst` (falling back to cache/Dexie) for mutable draw snapshots; `CacheFirst` for immutable versioned `CoveringDesignV1` tables; plus a non-disruptive SW update prompt
- **And** the GitHub Actions workflow deploys via `actions/configure-pages` → `actions/upload-pages-artifact` (`retention-days: 1`) → `actions/deploy-pages`, ingesting snapshots at CI build time from the locked **single-commit force-pushed orphan `data` branch** into `web/public/data/` (never browser-fetched from GitHub Releases) with `workflow_dispatch` support, initial artifact `< 50 MB`, and total published site size `< 1 GB`.

---

## Epic 7: Off-Main-Thread Statistical Diagnostics, Bet-Slip X-Ray & Smart Filter Studio

### Story 7.1: Zero-Dependency Typed `postMessage` Worker RPC, `MainThreadChunkedExecutor` & Universal Bitmask Engine

As an analytical player switching rapidly between world lotteries,
I want all heavy computations to run off the UI thread with live progress, instant cancellation, revision fencing, and automatic fallback,
So that the interface never freezes and stale results from a previous game or dataset revision never overwrite the active view.

**Acceptance Criteria:**
- **Given** a compute request dispatched from the UI via `web/src/worker/client.ts` (`AD-2`)
- **When** the dedicated TypeScript Web Worker runs (`INIT`, `ANALYZE`, `GENERATE`, `RANK`, `EVER_WON`, `BACKTEST`, `MONTE_CARLO`, `WHEEL`, `CANCEL`)
- **Then** it communicates via zero-dependency discriminated envelopes (`PROGRESS`, `RESULT`, `ERROR`, `CANCELLED`) carrying `(jobId, gameSlug, datasetRevision)` (`gameSlug` in canonical `<cc>/<game>` format), discarding any response whose `gameSlug` or `datasetRevision` mismatches the active dataset
- **And** `web/src/storage/` acts as the sole draw loader, transferring draws to the Worker once per `(gameSlug, datasetRevision)` via `INIT` (compact typed arrays / Transferables) without re-sending them on subsequent compute messages
- **And** long loops yield to the macrotask queue (`setTimeout(resolve, 0)` or `MessageChannel`) every `~40 ms` so `Esc` or the `Cancel` button on `{components.worker-progress-bar}` aborts cleanly; interactive requests (`RANK`, `GENERATE`) use latest-wins superseding per operation type while long jobs (`BACKTEST`, `MONTE_CARLO`, `WHEEL`) cancel by `jobId` or `gameSlug` change, and `trimAnalysis()` strips raw draw arrays before `postMessage` (`AD-2`, `AD-7`)
- **And** when `Worker` construction fails, `MainThreadChunkedExecutor` loads `web/src/engine/` via lazy dynamic `import()` so heavy math never bloats the initial UI chunk (and UI components never import `web/src/engine/` directly); canonical contest records use single monotonic `contestId` with `draws: DrawOutcome[]`, ordered `pools: number[][]` + optional `attributes`, and hot-path `BigInt` / multi-word `Uint32Array` bitsets index by 0-based pool offset (`value - pool.minNumber`), passing unit tests for $N = 25, 60, 69, 80, 100$ (including zero-indexed `00–99` per `AD-3`).

### Story 7.2: Exact Statistical Diagnostics, Regional Slices & Python-vs-TS Golden-Master Parity CI

As a data-minded user comparing web results against `./p4lottery` CLI/Desktop,
I want mathematically exact uniformity tests, delay Z-scores, cycle tracking, co-occurrence tables, and regional slices that match Python outputs,
So that I can trust every metric across any lottery archetype without silent numerical drift.

**Acceptance Criteria:**
- **Given** a loaded draw archive (`DrawOutcome[]`/`pools[][]`) and `DrawRulesV1` for any supported game
- **When** `ANALYZE` runs in the Worker (cached in Dexie's `analyses` store keyed by `(gameSlug, datasetRevision)` and invalidated on revision bumps per `AD-7`)
- **Then** it computes exact upper-tail $\chi^2$ p-values (Lanczos `lnGamma` + regularized incomplete gamma), per-number delay/gap Z-scores, p10–p90 bands, 5-bucket cycle-stage fresh-share, depth-capped co-occurrence tables (pairs/triples/quads), and regional slices (US `matrixEras[]` cutoff defaulting to `eraScope: 'active'`, EU day-of-week splits & `20/50/100/All` rolling windows, Asia AC value/span/digit-root sums)
- **And** `vitest` and `web/scripts/run-parity-ci.ts` assert `<= 1e-9` golden-master parity against Python `parity-fixture.v1.json` across `br/mega-sena`, `br/lotofacil`, `us/powerball`, and `br/lotomania` for deterministic pipelines (`ANALYZE`, `RANK`, `EVER_WON`, deterministic `BACKTEST`, and `BigInt`/log-gamma hypergeometric odds), while stochastic pipelines (`GENERATE`, `MONTE_CARLO`) validate parity via a shared deterministic `SplitMix64` PRNG or bounded statistical convergence tolerances (`AD-3`).

### Story 7.3: Observatory Dashboard with Zero-Dependency Inline SVG Charts & Accessible Data Tables

As a player exploring a lottery's historical behavior,
I want crisp, theme-aware visual charts and a 2D spatial heatmap with keyboard-accessible data tables,
So that I can inspect distributions at a glance on desktop or mobile without heavy charting bundles or accessibility barriers.

**Acceptance Criteria:**
- **Given** completed `ANALYZE` output on `/<locale>/<game>/` (default `?view=dashboard`)
- **When** the Dashboard renders in Light or Dark mode (`AD-11`)
- **Then** it displays zero-dependency inline `<svg>` charts styled exclusively with `DESIGN.md` CSS custom properties and `tabular-nums` for frequency, 2D spatial board heatmap (`heatmap-low/mid/high`), sum histogram, cycle-stage progress, and co-occurrence matrix, plus interactive controls for Matrix-Era date cutoff (`eraScope: 'active'` default), weekday split, and rolling window (`20/50/100/All`)
- **And** chart primitives accept raw typed data series plus locale/unit metadata so `<svg>` ticks and the keyboard-accessible **`View Data Table`** toggle share a single `Intl` formatting path, with `role="img"`, `<title>`, `<desc>`, and colorblind-safe text/icon pairings.

### Story 7.4: Interactive 3-State Bet-Slip X-Ray, Histogram-Overlaid Filter Sliders & 4-Pillar Adherence Scorer

As a player shaping a ticket set transparently,
I want a 3-state pick grid (`Variable / Fixed / Excluded`), empirical histogram filter sliders with a 1-click Recommended band, and a 4-pillar ticket X-Ray with inline equal-probability honesty,
So that I can explore play styles and inspect per-ticket rationales without ever being misled about winning odds.

**Acceptance Criteria:**
- **Given** a user navigates to `/<locale>/<game>/?view=xray` (`AD-5`)
- **When** they tap or press `Space`/`Enter` on balls in the roving-`tabindex` pick grid (with arrow-key navigation)
- **Then** each ball cycles `{components.pick-cell-variable}` (`VAR`) → `{components.pick-cell-fixed}` (`FIX`) → `{components.pick-cell-excluded}` (`EXC`) across main and bonus pools (`{components.pick-cell-bonus}`), supporting `00–99` Lotomania (+ mirror-ticket hook) and Dia de Sorte categorical chips
- **And** dual-thumb `{components.filter-histogram-slider}` controls overlay empirical `AD-11` SVG histograms (Sum, Odd/Even, AC Value, Consecutives, Prior-Draw Repeats) with a 1-click **`Recommended`** (`r` shortcut) button snapping to `{colors.chart-band-p10-p90}`
- **And** generating/scoring (`GENERATE`/`RANK` with latest-wins superseding per `AD-2`) outputs `{components.ticket-xray-card}` with `{components.specimen-ball}` (`ODD`/`EVN`), 4-pillar adherence score (`cycle 30%`, `repetition 25%`, `delay 20%`, `structure 25%`), per-ticket `reasons[]`/`warnings[]`, a calm empty-state recovery action if strict filters prune all candidates, and a non-dismissible inline `{components.honesty-badge}` inside the interactive control surface stating that every combination has identical draw probability (`AD-8`)
- **And** the `RANK` flow scores a candidate batch, deduplicates identical combinations, and applies Jaccard diversity / maximum-overlap pruning (aligned with `p4lottery`'s `same_number_reduction`) to return a diverse Top-N ticket set.

---

## Epic 8: Verified Covering Wheel Lab, Full-History Checker & Monte Carlo Simulator

### Story 8.1: Verified Covering Design Build-Time Compiler & $C(v,k,t,m)$ Wheel Engine

As a combinatorial player building lottery wheels,
I want mathematically verified covering designs compiled at build time with exhaustive verification rather than unverified random closures,
So that every wheel's ticket count, cost savings, secondary-pool attachments, and $t$-if-$m$ guarantee are provably accurate.

**Acceptance Criteria:**
- **Given** the build-time compiler `web/scripts/build-covering-designs.mjs` and optional local `COVERING_RECORDS_DIR` (MIT `WynandVStaden/covering-design-records` `data/*.tsv` record-size tables and component files when supplied, `AD-4`)
- **When** `web/scripts/build-covering-designs.mjs` runs at build time
- **Then** it emits compact, exhaustively verified `CoveringDesignV1` JSON files (`web/public/data/covering/index.json` + `<id>.json`) matching `web/src/contracts/index.ts`, storing **0-based block indices (`0..v-1`)** mapping into the sorted user selection of the primary pool, `verified: true`, `source: 'mit-records' | 'generated-verified'` (ingesting verified component files when `COVERING_RECORDS_DIR` is supplied, annotating `recordSize` from MIT `data/*.tsv` when known, and otherwise constructing exhaustively verified greedy covers with redundancy removal), staying well within GitHub Pages' 1 GB site limit
- **And** the `WHEEL` worker handler supports `full`, `abbreviated` (verified $C(v,k,t,m)$ lookup), `key` (fixed anchors), and `budget`-constrained wheel modes across supported archetypes, attaching secondary/categorical picks for multi-pool or categorical games via an explicit user-selected strategy (`fixed`, `round-robin`, or `cartesian`), calculating exact ticket counts and cost savings vs. a full wheel, and returning a recoverable `RpcError` (`code: 'WHEEL_DESIGN_UNAVAILABLE'`) whenever no verified design exists for a requested `(v, k, t, m)` tuple rather than substituting an unverified random closure (`AD-4`).

### Story 8.2: 3-Step Interactive Covering Wheel Lab & Live Conditional-Guarantee Simulator

As a syndicate organizer evaluating a covering wheel,
I want a guided `Pick → Generate → Check` walkthrough with a live `"Draw another simulated result"` proof button,
So that I can see the exact conditional win guarantee demonstrated on my chosen numbers before spending money.

**Acceptance Criteria:**
- **Given** a user navigates to `/<locale>/<game>/?view=wheels` (directly or via `"Wheel These Numbers"` from `?view=xray`, `AD-5`)
- **When** they complete Step 1 (`Pick` pool + optional Fixed/Excluded anchors + explicit secondary/categorical attachment strategy `fixed` / `round-robin` / `cartesian` on multi-pool or categorical games per `AD-4`) and Step 2 (`Generate` verified covering design)
- **Then** the UI disables unsupported `(v, k, t, m)` presets, handles recoverable `WHEEL_DESIGN_UNAVAILABLE` responses gracefully, and displays ticket count, total cost in localized currency, exact cost savings vs. a full wheel, plain-language conditional guarantee copy, and a non-dismissible inline `{components.honesty-badge}` (`AD-8`)
- **And** in Step 3 (`Check`), clicking **`Draw another simulated result`** samples a winning subset from the user's pool and highlights the exact matching wheel ticket(s) in Botanical Teal (`{colors.pass}`) with a text/icon badge proving the $t$-hit guarantee live.

### Story 8.3: 1-Click *"Have My Numbers Ever Won?"* Full-History Checker

As a player curious how my ticket or multi-pick combination would have fared historically,
I want a 1-click scan against every past draw since Draw #1,
So that I can see exact historical prize-tier hits alongside calm baseline expectation context.

**Acceptance Criteria:**
- **Given** any valid single or multi-pick ticket on `/<locale>/<game>/?view=ever-won` (or via `"Check History"` from `?view=xray`, `AD-5`)
- **When** `EVER_WON` executes in the Web Worker fenced by `(jobId, gameSlug, datasetRevision)` (`AD-2`) against canonical `DrawOutcome[]` / `pools[][]` records (`AD-3`)
- **Then** it evaluates every historical draw since Draw #1 using **per-draw `matrixEra` ruleset lookup** (`AD-3`)—handling bonus balls (`us/powerball`, `eu/euro-millions`), zero-match prize tiers (`br/lotomania`), categorical attributes (`br/dia-de-sorte`), and multi-draw sub-draws (`br/dupla-sena`)—and returns exact tier-by-tier hit counts and draw dates matching Python golden-master fixtures (`<= 1e-9`)
- **And** results render inside `{components.odds-reality-card}` with a calm Observatory note clarifying that past draws never change future draw probabilities (`AD-8`).

### Story 8.4: Historical Strategy Backtester & Jetsam-Safe Monte Carlo EV Simulator

As an analytical player testing filter presets or understanding long-run expected value,
I want historical backtesting and cancellable 100,000-trial Monte Carlo EV simulations that never crash mobile browsers,
So that I can observe true probability convergence safely on desktop or mobile.

**Acceptance Criteria:**
- **Given** a selected strategy/filter preset or ticket set
- **When** `BACKTEST` (using per-draw `matrixEra` lookup per `AD-3`) or `MONTE_CARLO` executes in the Web Worker fenced by `(jobId, gameSlug, datasetRevision)`
- **Then** `{components.worker-progress-bar}` streams live progress (`processed` / `total`) with immediate `Cancel` (`Esc`) support via macrotask `~40 ms` yields (`setTimeout(resolve, 0)` / `MessageChannel`, cancelling by `jobId` or `gameSlug` change per `AD-2`)
- **And** `MONTE_CARLO` uses `SplitMix64` (for deterministic parity validation per `AD-3`) and bounded streaming chunk sizes with `O(1)` running accumulators so **100,000 trials** complete safely within mobile iOS Safari Jetsam limits (capping above-100k stress runs on constrained devices with a transparent inline stability notice per `AD-7`)
- **And** completed runs render zero-dependency `AD-11` inline `<svg>` EV convergence and prize-tier distribution charts accepting raw typed data series + locale/unit metadata so `<svg>` ticks and the keyboard-accessible **`View Data Table`** toggle share a single `Intl` formatting path (`role="img"`, `<title>`, `<desc>`).

---

## Epic 9: Hypergeometric Odds/Tax Calculators, Offline Paper-Trade Vault & A4 Printable Slips

### Story 9.1: Interactive Hypergeometric Multi-Pick Odds/Cost Table, Formula Explainer & Jackpot Tax Calculator

As an informed player evaluating ticket costs and payouts across global lotteries,
I want an exact multi-pick odds/cost table with a mathematical explainer and a Cash-vs-Annuity tax calculator,
So that I understand the exact combinatorial odds and realistic net payout before spending money.

**Acceptance Criteria:**
- **Given** a user navigates to `/<locale>/<game>/?view=odds` (`AD-5`)
- **When** they vary the pick count from `minPick` to `maxPick` in `DrawRulesV1`
- **Then** the table displays exact hypergeometric odds per prize tier computed via `BigInt`/log-gamma combinatorics (preventing `Number.MAX_SAFE_INTEGER` overflow and matching `p4lottery` Python golden-master fixtures within `<= 1e-9` across main + bonus pools per `AD-3`) and total cost in localized currency via `Intl.NumberFormat` (`tabular-nums`)
- **And** an expandable *"How it's calculated"* panel renders the combinatorial formula breakdown cleanly
- **And** the Cash-vs-Annuity + configurable Federal/State jurisdiction tax calculator computes verified net lump-sum and annuity payout schedules inside `{components.odds-reality-card}`.

### Story 9.2: Zero-Money Paper-Trading Ledger & PII-Free Syndicate Split Sheet

As a weekend syndicate organizer or analytical tester,
I want to track virtual paper-traded tickets across future draws and split syndicate shares without accounts or personal data,
So that I can evaluate strategies risk-free and coordinate group pools privately in my browser.

**Acceptance Criteria:**
- **Given** a user saves tickets or wheels to `/<locale>/<game>/?view=vault` (`AD-5`)
- **When** records are persisted through the single `web/src/storage/` repository facade (`AD-7`)
- **Then** Dexie 4's `presets` store (keyed by record type for ticket packs, filter presets, paper-trades, and syndicates) and `settings` store save all user-authored state with transparent in-memory `Map` fallback, invoking `navigator.storage?.persist?.()` on initialization and synchronizing open tabs via `BroadcastChannel` (graceful no-op fallback)
- **And** paper-traded tickets automatically re-evaluate prize-tier hits (and `analyses` `(gameSlug, datasetRevision)` cache entries invalidate) whenever newer draws sync or are imported via CSV/JSON
- **And** the Syndicate Split Sheet computes cost per share and proportional prize splits using short non-PII alias labels only (e.g., `Seat 1`, `Member A`) paired with an inline no-PII reminder, enforcing a strict schema allowlist that rejects/strips PII fields (`fullName`, `email`, `phone`, `birthDate`, government IDs per `AD-8`).

### Story 9.3: Offline PWA Resilience, Safari 7-Day ITP Vault Portability & Plain-Paper A4 Cut-Out Printable Slips

As a mobile Safari or offline commuter user,
I want full offline access, portable Vault JSON and URL-hash backups, and clean plain-paper A4 printable bet slips,
So that Safari's 7-day storage wipe never loses my saved tickets and I can print slips on any home printer.

**Acceptance Criteria:**
- **Given** a user disconnects from the network or opens `/<locale>/<game>/?view=vault` in non-installed Safari/WebKit (`AD-5`, `AD-6`, `AD-7`)
- **When** the app runs offline
- **Then** the `vite-plugin-pwa@2.0.0` Service Worker serves the `Precache` app shell, self-hosted `.woff2` fonts, and `DrawRulesV1`, `NetworkFirst` draw snapshots (falling back to cache/Dexie), and `CacheFirst` `CoveringDesignV1` wheel tables alongside `{components.status-banner-offline}` (`Offline · Cached Archive Active`) and a non-disruptive SW update prompt when online, keeping X-Ray, Wheel Lab, *"Ever Won?"*, and Odds 100% functional
- **And** `web/src/storage/` invokes `navigator.storage?.persist?.()` and non-installed Safari/WebKit sessions with saved Vault data display the dismissible Safari 7-Day ITP Portability Banner with 1-click **`Export Vault JSON`** (`VaultExportV1` serializing `presets` + `settings` only, importing with non-destructive `merge` default via UUID upsert / `updatedAt` LWW, explicit user-confirmed `replace` mode, and `BroadcastChannel` multi-tab sync), **`Copy Shareable URL Hash`** (`UrlPackPayloadV1` via `#v1=<base64url>`, decoded globally on any route via a non-destructive import banner, enforcing a `<= 4 KB` cap that prompts Vault JSON download when exceeded and strict PII allowlist stripping per `AD-7`/`AD-8`), and **`Add to Home Screen`** PWA guidance
- **And** triggering print (`Ctrl/Cmd + P`) from `?view=wheels` or `?view=vault` renders isolated `@media print` ink-efficient plain-paper A4/Letter cut-out bet slips with crisp hairline boxes, `tabular-nums`, and zero PII (`AD-10`).

### Story 9.4: Cross-Archetype E2E Validation (Elena's Flow 3), WCAG 2.2 AA+ & Regulatory Compliance Gate

As a maintainer releasing the multi-language Web PWA to GitHub Pages,
I want automated end-to-end, accessibility, and compliance verification covering Elena's complete journey,
So that every release meets WCAG 2.2 AA+, multi-archetype accuracy, RTL parity, and regulatory/No-PII guardrails.

**Acceptance Criteria:**
- **Given** a built `web/dist/` 56-route SSG bundle (`AD-5`)
- **When** the Playwright E2E and accessibility suite runs in CI
- **Then** it executes Elena's Flow 3 end-to-end (`/pt-BR/br-mega-sena/` → `/en-US/us-powerball/` matrix-era → `?view=xray` 3-state grid + `Recommended` slider → `?view=wheels` live guarantee proof → `?view=ever-won` → A4 print CSS → `?view=vault` `VaultExportV1` JSON / `#v1=` URL-hash round-trip & offline reload) across Desktop and Mobile viewports
- **And** automated checks verify Light & Dark WCAG 2.2 AA+ contrast, LTR & RTL logical-property mirroring, responsible-play disclaimers resolved by `(game.jurisdiction, active locale)` with universal baseline (including Brazil Law 14,790/2023 SPA/MF & UKGC/ASA), strictly zero ads, zero affiliate/operator links, zero wager/payment facilitation, zero external telemetry or external font CDNs, zero user accounts, and `python3 scripts/check_no_pii.py` exit `0` (`AD-8`, `AD-10`).

---

## Epic 10: CLI Internationalization & Multilingual Repository Documentation

**Goal:** Enable international users to operate the `./p4lottery` CLI in English, Portuguese (`pt_br`), Simplified Chinese (`zh_cn`), Spanish (`es`), French (`fr`), and German (`de`) via a global `--locale` / `P4_LOCALE` mechanism backed by parity-tested YAML catalogs, and provide a Simplified Chinese `README.zh-CN.md` with a GitHub-standard language switcher.
**Source:** Operator CLI internationalization & multilingual documentation scope (commit `44f828a`), grounded in `engine/i18n/` and `AGENTS.md` (Single Canonical CLI & Documentation Language Policy).

### Story 10.1: Expand `engine/i18n` Locale Catalogs (`zh_cn`, `es`, `fr`, `de`) & Parity Test Suite

As an international CLI user,
I want `engine/i18n` to ship complete, validated translation catalogs for `zh_cn`, `es`, `fr`, and `de` alongside `en` and `pt_br`,
So that localized CLI output and reports work reliably in my language without missing keys or broken placeholders.

**Acceptance Criteria:**
- **Given** `engine/i18n/__init__.py` and `engine/i18n/locales/`
- **When** `normalize_locale()` receives BCP-47 or short tags (e.g., `zh`, `zh-CN`, `zh-Hans`, `pt-BR`, `es-ES`, `fr-FR`, `de-DE`, `en-US`)
- **Then** `SUPPORTED_LOCALES` includes `("en", "pt_br", "zh_cn", "es", "fr", "de")` and maps each variant to its canonical locale key (falling back to `"en"` for unknown tags)
- **And** `engine/i18n/locales/{zh_cn,es,fr,de}.yaml` define every key present in `en.yaml` with matching `{placeholder}` variables and zero orphan keys
- **And** an automated `pytest` test suite asserts key parity, placeholder parity, non-empty values, and fallback behavior across all 6 locales.

### Story 10.2: Global `--locale` / `-l` Flag & `P4_LOCALE` Environment Fallback on `./p4lottery`

As a CLI operator,
I want to pass `--locale` / `-l` once at the root `./p4lottery` command or set `P4_LOCALE` in my shell,
So that every subcommand respects my preferred language without repeating flags on every invocation.

**Acceptance Criteria:**
- **Given** the root Typer CLI app in `engine/cli/main.py`
- **When** a user runs `./p4lottery --locale zh-CN <command>` or sets `P4_LOCALE=zh_cn`
- **Then** the root callback resolves and activates the locale via `set_locale(resolve_locale(...))` before command execution
- **And** existing per-command `--locale` / `-l` options (e.g., `detect-patterns`, `materialize`) remain backward-compatible and take precedence over the global option and `P4_LOCALE`
- **And** no new CLI entrypoint is created (`./p4lottery` remains the sole CLI) and existing CLI tests pass unchanged.

### Story 10.3: Core CLI Output, Tables & Report Translation Rollout

As a non-English CLI user,
I want core CLI commands, Rich tables, and generated report headings to render in my active locale while keeping machine-readable JSON output stable,
So that daily workflows (diagnostics, prediction, filtering, wheels, backtesting, reports) are readable in my language without breaking scripts.

**Acceptance Criteria:**
- **Given** core CLI commands and shared Rich formatting helpers under `engine/cli/`
- **When** a user runs core commands with `--locale zh_cn`, `--locale pt_br`, or `--locale en`
- **Then** human-facing headings, table column labels, status banners, and report titles render via `engine.i18n.t()` in the active locale
- **And** machine-readable `--json` output keys remain stable in English across all locales
- **And** automated tests verify localized output across at least 3 game types (e.g., `br/mega-sena`, `br/lotofacil`, `us/powerball`) and `python3 scripts/check_no_pii.py` and `python3 scripts/check_popperian_governance.py` pass.

### Story 10.4: Simplified Chinese `README.zh-CN.md` & Language Switcher

As a Chinese-speaking developer or researcher discovering the repository on GitHub,
I want a Simplified Chinese `README.zh-CN.md` linked from the top of `README.md`,
So that I can understand the project's scientific evidence status, architecture, CLI, Web Edition, and orphan `data`-branch policy in Chinese.

**Acceptance Criteria:**
- **Given** the repository root containing `README.md`
- **When** a user opens the repository on GitHub
- **Then** `README.md` displays a top language switcher (`English | [简体中文](README.zh-CN.md)`) and `README.zh-CN.md` displays the reciprocal switcher (`[English](README.md) | 简体中文`)
- **And** `README.zh-CN.md` accurately covers the project overview, empirical evidence status, system architecture, quick install/start, CLI i18n usage (`--locale` / `P4_LOCALE`), Web Edition + orphan `data` branch policy, and links to full English documentation
- **And** `vale README.md`, `python3 scripts/check_no_pii.py`, and `python3 scripts/check_popperian_governance.py` all exit `0`.

## Epic 11: Shared-Core Remediation from the Epic 1 & Epic 2 Retrospectives

**Goal:** Close the live shared-core defects that the Epic 2 retrospective (`_bmad-output/implementation-artifacts/epic-2-retro-2026-12-05.md`, verdict `rejected`) and Epic 1 retrospective (`_bmad-output/implementation-artifacts/epic-1-retro-2026-12-05.md`, verdict `accepted-with-open-items`) marked **Fix now**: raw PII in strategy metadata and sovereign-hash length, the gateway WebSocket/cache-auth/rotation path, unconditional muon/Kp side effects, multi-archetype API contract gaps, `data/` hygiene, and `QuantumSidecar`/`EnvironmentalService` resilience & CI coverage. Each story adds boundary tests that exercise the real call path (no stubs at the boundary under test), so the fix cannot regress silently.
**Source:** Epic 2 retrospective action items 2, 3, 4 and 5 (findings F-01, F-03, F-04, F-07, F-11), plus Epic 1 retrospective action items 1, 2, 3, 4, 5, 6 (partial: `gateway/gateway-bin`), and 8 (findings F-01, F-03, F-04, F-06, F-07, F-08, F-09). Story 11.5 adds the `data/` hygiene that makes loop runs, worktrees, and tests reproducible (operator decision, 2026-12-05). Epic 2 action item 1 is done (`de79f8e`). Epic 2 action items 6–7 and Epic 1 action item 7 (spec reconciliation / story header cleanup) remain process decisions outside this epic.
**Cross-cutting requirements:** No-PII policy (`AGENTS.md`, `docs/agents/pii-policy.md`) and game compatibility policy (`docs/agents/game-compatibility.md`): validate every change across at least 3 archetypes (`br/mega-sena` 6/60, `br/lotofacil` 15/25, `us/powerball` 5/69+1/26), plus `br/lotomania` (zero-indexed pool) where the story touches pool indexing.

### Story 11.1: Redact PII in Strategy Suggestion Metadata & Stop Raw PII Transmission

As a user who enters a name and birth date for esoteric strategies,
I want the engine and the API to never echo or transmit my raw personal data,
So that suggestion results, exports, and logs comply with the project No-PII policy.

**Acceptance Criteria:**
- **Given** `BaseStrategy.suggest()` in `engine/strategies/__init__.py`, which copies `__init__` attributes into `result.metadata["parameters"]`
- **When** a strategy is constructed with `full_name` and `birth_date` (for example `"JANE DOE"` and `"1990-01-01"`)
- **Then** `metadata["parameters"]` contains `"[REDACTED PII]"` for every PII field through one central redaction denylist, and never the raw values
- **And** an API contract test posts to the suggest endpoint for `br/mega-sena`, `br/lotofacil`, and `us/powerball`, and asserts that the raw input values appear nowhere in the serialized `SuggestionResponse`
- **And** `app/App.tsx` sends the local BLAKE2b fingerprint (`intentional_hash`) instead of raw `full_name`/`birth_date`, `generateIntentionalHash()` in `app/utils/sovereign-hash.ts` passes `outlen=32` (`blake2bHex(rawInput, undefined, 32)`) so it returns a 64-character hex fingerprint matching AC 1.4.4 and `app/utils/__tests__/sovereign-hash.test.ts`, `SuggestionRequest` in `engine/api/models.py` accepts `intentional_hash`, and strategies that need numerology inputs derive them without returning raw values
- **And** the unapproved fallback name `'Operator X'` in `app/App.tsx` is replaced with `"GEMINI ENGINE"`
- **And** `python3 scripts/check_no_pii.py` exits `0`.

### Story 11.2: Gateway WebSocket `/telemetry` Through the Real Router Stack

As a user of the Distillation Waterfall telemetry view,
I want `GET /telemetry` to upgrade to a WebSocket through the production gateway router,
So that live telemetry works instead of failing with HTTP 501.

**Acceptance Criteria:**
- **Given** `gateway/main.go`, where `CacheMiddleware` and `middleware.Timeout(60s)` wrap every route
- **When** a client sends a WebSocket upgrade request (`Upgrade: websocket`) to `/telemetry` through the full router built by `main.go`
- **Then** the handshake succeeds (HTTP 101) and messages flow, because `/telemetry` and all upgrade requests bypass `CacheMiddleware` and the 60 s timeout (or the response recorder implements `http.Hijacker` and `Unwrap()`)
- **And** the package-level `cache` map is guarded by a `sync.RWMutex`, `CacheMiddleware` is mounted inside the authenticated route group (or keyed/bypassed on auth) so unauthenticated `GET` requests cannot hit cached protected responses, and `globalRegistry.LastRotated` in `gateway/main.go` is read under `RLock()`
- **And** `KeyPair` in `gateway/pqc_middleware.go` records `RotatedAt` on rotation so the 5-second grace window is measured from rotation time rather than `CreatedAt`, covered by a regression test rotating a key older than 5 seconds
- **And** the tracked 10 MB compiled binary `gateway/gateway-bin` is removed from the index (`git rm --cached`) and ignored in `.gitignore`
- **And** a router-level test builds the same router and middleware stack as `main.go` (not a bare `httptest.NewServer` around `hub.Subscribe`), verifies both WebSocket `/telemetry` upgrade and that an unauthenticated `GET` returns HTTP 401 even after an authenticated `GET` populates the cache, and passes under `go test -race ./...` in `gateway/`
- **And** `.github/workflows/ci.yml` runs `go test -race ./...` for changes under `gateway/`.

### Story 11.3: Gate Muon Strikes & Live Solar Kp Behind an Explicit Opt-In

As an analyst running deterministic strategies and historical backtests,
I want muon-strike mutation and live Solar Kp fetches to run only when I opt in,
So that deterministic results stay reproducible and the API event loop never blocks on hidden network I/O.

**Acceptance Criteria:**
- **Given** `BaseStrategy.suggest()` in `engine/strategies/__init__.py`, which calls `simulate_muon_strike_detailed` and `get_solar_kp()` on every unseeded call
- **When** a strategy runs without an explicit opt-in (for example `chaos=False`, the default)
- **Then** no muon strike mutates tickets and no live Kp request is made, so two runs with the same seed and inputs return identical tickets
- **And** with the opt-in enabled (for example `chaos=True` or `enable_muon=True`), muon strikes apply within the game's allowed pool and protected keys, and `KabbalisticStrategy` no longer pins `solar_kp = 3.0` through its forced seed
- **And** new tests in `tests/test_cosmic.py` call `BaseStrategy.suggest()` without stubbing `simulate_muon_strike_detailed` (Kp fetch replaced by a local fake, no network), for `br/mega-sena`, `br/lotofacil`, and `us/powerball`, covering both the off and on paths
- **And** `tests/test_kabbalistic.py` calls `suggest()` and runs in the CI core test suite
- **And** `python3 scripts/check_popperian_governance.py` exits `0`.

### Story 11.4: Multi-Archetype Suggest API Contract (Lotomania 500, Bonus Tickets, Slug & Full-Pool Guard)

As a user of games with zero-indexed pools, bonus pools, or full-pool picks,
I want the suggest API and the muon client utility to handle every archetype correctly,
So that Lotomania, Powerball, and EuroMillions requests return complete, valid results instead of errors or silent data loss.

**Acceptance Criteria:**
- **Given** `POST /games/br/lotomania/suggest`, which fails with HTTP 500 (`index 20 is out of bounds for axis 1 with size 20`)
- **When** the endpoint is called for `br/lotomania`
- **Then** it returns HTTP 200 with tickets that respect the 00–99 zero-indexed pool and the game's pick count
- **And** `SuggestionResponse` in `engine/api/models.py` exposes `bonus_tickets`, so `us/powerball` and `eu/euro-millions` responses include their secondary-pool numbers
- **And** `app/utils/muon-strike.ts` uses the registry slug `'eu/euro-millions'` (not `'eu/euromillions'`) and skips the strike when the pick equals the full pool, with unit tests for both cases
- **And** an API contract test runs suggest for `br/mega-sena`, `br/lotofacil`, `br/lotomania`, and `us/powerball`, and checks pool bounds, pick count, uniqueness, and bonus presence against each game's `DrawRules`.

### Story 11.5: Move Generated Data Out of `main` and Isolate Tests from `data/`

As a maintainer running the bmad-loop and the test suite,
I want generated datasets published only through the orphan `data` branch, and personal runtime state kept local,
So that tests and loop runs stop dirtying `main`, story commits stop carrying data churn, and no personal state reaches the public repository.

**Acceptance Criteria:**
- **Given** about 470 tracked files under `data/` (for example `data/drawings/`, `data/inspections/`, `data/lottery.db`, `data/draw_log.jsonl`, `data/ticket_log.jsonl`, weather and seismic caches) and the orphan `data` branch that `.github/workflows/web-data-sync.yml` already force-pushes as one commit
- **When** the story classifies every tracked `data/` path into exactly one of three classes, recorded in a table in `docs/agents/` or an ADR:
  - **Source** (stays tracked on `main`): hand-maintained configuration such as `data/registry.yaml` and `data/pricing_and_multiple_bets.yaml`
  - **Published dataset** (public draw history the engine or the web build consumes): generated on CI and published to the `data` branch
  - **Local runtime state** (never published): for example `ticket_log.jsonl`, `watchlist.json`, `daemon_state.json`, `report_state.json`, `.last_fetch_*`, and location-keyed caches such as `weather_<lat>_<lon>.json` and `seismic_<lat>_<lon>.json`
- **Then** published-dataset and local-runtime paths are removed from the `main` index (`git rm --cached`, no history rewrite) and added to `.gitignore`, and source paths stay tracked
- **And** the data-sync workflow (or a new CI job) generates every published-dataset path the engine needs and adds it to the single-commit orphan `data` branch, next to the existing `draws/` and `feed-probe-report.json`
- **And** a local publish path exists for feeds that GitHub-hosted runners cannot reach (the CAIXA API returns HTTP 403 to runner IPs, verdict `MANUAL_IMPORT_ONLY` in `feed-probe-report.json`): a `./p4lottery` subcommand (no new CLI entrypoint) fetches those feeds from the operator's machine, applies the same schema and monotonic `contestId` guard as `web/scripts/sync-draws.mjs`, writes the result into a dedicated git worktree of the `data` branch (never into the `main` checkout), and pushes a single-commit orphan update only on change
- **And** the local publish and the CI sync never erase each other: CI keeps carrying the previous `data` branch snapshot forward for `MANUAL_IMPORT_ONLY` feeds, a CI run after a local publish keeps the newer local `br/*` contest ids, and a test covers this round trip with fixture snapshots
- **And** the local publish runs unattended on a schedule the operator chooses (for example a documented cron or systemd timer entry), refuses to push when the worktree has unexpected files, and leaves the `main` checkout and any bmad-loop worktree untouched
- **And** a documented `./p4lottery` command or flag hydrates a fresh checkout's `data/` from the `data` branch (no new CLI entrypoint), so a clean clone and a bmad-loop worktree can run the engine and the test suite
- **And** no local-runtime file and no file whose name or content holds coordinates, names, or birth dates reaches the `data` branch; `python3 scripts/check_no_pii.py` covers the publish step
- **And** the test suite writes only to a temporary directory (for example through a `tmp_path` fixture or a data-directory override), and needs no network for the default run: after the full `pytest` run, `git status --short data/` prints nothing
- **And** the engine reads the hydrated data correctly for `br/mega-sena`, `br/lotofacil`, and `us/powerball`.

### Story 11.6: Harden `QuantumSidecar` Fallback, `EnvironmentalService` Client Lifecycle & Epic 1 CI Tests

As a maintainer running the core test suite and CI quality gate,
I want `QuantumSidecar` to fall back cleanly when optional quantum libraries are absent, `EnvironmentalService` to close its HTTP client without deprecated UTC calls, and Epic 1's Python tests to run in CI,
So that optional dependencies never break core tests, sockets do not leak, and Epic 1 regressions cannot land silently.

**Acceptance Criteria:**
- **Given** `QuantumSidecar.distill_entropy()` in `engine/modules/cosmic.py`, which calls `self._lazy_load()` before checking `force_fallback` and outside `try/except`, and hardcodes `wires=4`
- **When** `distill_entropy()` is called with `force_fallback=True` or when `pennylane`/`amazon-braket-sdk` are not installed
- **Then** it returns `_vae_fallback(qubits, ...)` cleanly without raising `ModuleNotFoundError`, creates the local device dynamically for `wires=qubits` when PennyLane is present, and all 3 tests in `tests/test_cosmic_quantum.py` pass without tautological assertions
- **And** `EnvironmentalService` in `engine/modules/environment.py` supports context-manager lifecycle (`__enter__`/`__exit__`/`close()`), `get_current_cosmic_context()` and `calculate_environmental_jitter()` close the underlying `httpx.Client`, and `datetime.utcnow()` is replaced with `datetime.now(timezone.utc)`
- **And** `tests/test_environment_mcp.py` exercises `get_planetary_resonance` and `get_current_cosmic_context` (with mocked OSINT feeds, no network) in addition to tool/resource registration
- **And** `.github/workflows/ci.yml` runs `tests/test_environment_mcp.py` and `tests/test_cosmic_quantum.py` in the core test suite.

---

## Epic 12: Epics 3–6 Retrospective Remediation

**Goal:** Close the remaining open defects, PII/architecture guardrails, CI coverage gaps, and documentation drifts surfaced by the Epic 3, Epic 4, Epic 5, and Epic 6 retrospectives (`epic-3-retro-2026-12-05.md` through `epic-6-retro-2026-12-05.md`).
**Source:** Action items 16–39 in `_bmad-output/implementation-artifacts/sprint-status.yaml` (plus remaining spec reconciliation items 6 and 14 from Epics 1–2). Stale v10 story files previously listed in items 24, 32, and 39 were removed on `2026-12-05` (`e5f0da5`) and summarized in the archived v10.0 Historical Baseline.
**Reference Companions:** `_bmad-output/specs/spec-epic-5-remediation/` (technical reference for Stories `12.3`, `12.4`, `12.6`) and `_bmad-output/specs/spec-epic-6-remediation/` (technical reference for Stories `12.5`, `12.6`). Epic 12 is the sole active tracking unit.
**Cross-cutting requirements:** Comply with the No-PII policy (`AGENTS.md`, `docs/agents/pii-policy.md`) and validate engine/strategy/desktop/web changes across at least 3 distinct game archetypes (`br/mega-sena` 6/60, `br/lotofacil` 15/25, `us/powerball` 5/69+1/26).

### Story 12.1: Swarm Hibernation Lifecycle, Distillation Fallback & Store Guards

As a maintainer operating the MARL swarm and Expo state store,
I want hibernated agents excluded from evolution and logged to the forensic ledger, distillation to fall back cleanly locally, and swarm tests wired into CI,
So that hibernated slots never corrupt evolution or leak Ray actors and Epic 3 regressions cannot land silently.

**Source:** `epic-3-retro-item-16`, `epic-3-retro-item-17`, `epic-3-retro-item-18`, `epic-3-retro-item-19`, `epic-3-retro-item-20`.

**Acceptance Criteria:**
- **Given** `SwarmCluster` in `engine/swarm/cluster.py` and `HibernationMonitor` in `engine/swarm/hibernation.py`
- **When** an agent enters hibernation during `record_lifts()` or cluster scaling occurs via `scale_to()`
- **Then** `SwarmCluster.evolve()` filters out hibernated `agent_ids`, `record_lifts()` terminates hibernated Ray actors, and `scale_to()` downscaling evicts hibernated slots first, verified by a cross-story regression test
- **And** `HibernationMonitor` bridges `agent_hibernated` events into `ForensicLedger` (`engine/modules/ledger.py`) so emitted events pass `ForensicLedger.verify()`
- **And** `pyproject.toml` declares `cryptography`, and `engine/swarm/distillation.py` provides a local-simulator fallback plus a default-teacher contract test in `tests/test_swarm_distillation.py`
- **And** `app/stores/useResonanceStore.ts` guards `setManifoldState` against stale/out-of-order UDP epochs and uses `!Number.isFinite(value)` in `rebalanceWeights`/`setEqualizerWeight`, alongside `_pulse`/`_valid_lift` deduplication in `engine/swarm/`
- **And** `.github/workflows/ci.yml` runs `tests/test_swarm_cluster.py`, `tests/test_swarm_manifold.py`, `tests/test_swarm_hibernation.py`, `tests/test_swarm_distillation.py`, and a Python-to-TS `MANIFOLD_STATE` contract test.

### Story 12.2: Forensic Obsidian PII Guard, Deferred Ledger Restore & Epic 4 CI Parity

As a user exporting forensic narratives to Markdown and a maintainer tracking deferred work,
I want `export_to_obsidian()` to redact PII before writing to disk, Story 4.2's lost deferred items restored, and Epic 4 tests wired into CI,
So that exported notes never leak personal data and forensic contracts stay verified across Python and TypeScript.

**Source:** `epic-4-retro-item-22`, `epic-4-retro-item-23`, `epic-4-retro-item-24`.

**Acceptance Criteria:**
- **Given** `export_to_obsidian()` in `engine/modules/obsidian_export.py`
- **When** a forensic entry containing PII fields or metadata is exported to Markdown
- **Then** the PII redaction guard strips raw PII before writing to disk, reads `source-strategy` from ledger entry metadata when present, and passes `python3 scripts/check_no_pii.py`
- **And** Story 4.2's deleted deferred items (replay payload delivery to `useResonanceStore` and `SpatialRetina` render coverage lost in `50a8655`) are restored into `_bmad-output/implementation-artifacts/deferred-work.md`
- **And** `.github/workflows/ci.yml` runs `tests/test_forensic_ledger.py`, `tests/test_forensic_replay.py`, `tests/test_swarm_kelly.py`, `tests/test_obsidian_export.py`, and a Python-to-TS contract test covering `build_replay`, `export_to_obsidian`, and `confidence_leverage` parity.

### Story 12.3: ML & Statistical Strategy Multi-Archetype Fixes (`ExpectedValue`, `LSTM-CRF`, `RegressorHub`)

As an analyst evaluating strategies across global lottery games,
I want `ExpectedValueStrategy` to score all configured distributions and `feature_engineering` / ML models to respect `rules.number_range` and isolated cache paths,
So that strategies behave accurately across sparse, high-density, and bonus-ball archetypes without polluting the workspace.

**Source:** `epic-5-retro-item-34`, `epic-5-retro-item-35`.

**Acceptance Criteria:**
- **Given** `ExpectedValueStrategy.score()` in `engine/strategies/statistical/expected_value.py`
- **When** scoring candidate tickets against historical draws or an empty `DataFrame`
- **Then** `value_dist` (`even_odd_ratio`, `high_low_ratio`, `sum_range`, `span_range`, `sequence_pattern`) measurably influences `score()`, empty `df` is guarded cleanly, and perturbation unit tests assert sensitivity
- **And** `engine/modules/feature_engineering.py` accepts `rules.number_range`, off-by-one inference windows in `RegressorHubStrategy` and `LSTMCRFStrategy` are fixed, and model cache paths resolve under `engine._paths.DATA_DIR`
- **And** tests run isolated under `tmp_path` across at least 3 archetypes (`br/mega-sena`, `br/lotofacil`, `us/powerball`).

### Story 12.4: Desktop Studio Odds Honesty, Opt-In Telemetry Client & Offscreen Test Stability

As a desktop studio user and CI maintainer,
I want `ExpectedValueTab` to display exact rule-derived odds, the telemetry client to be opt-in and thread-safe, and desktop tests to run cleanly in CI without offscreen segfaults,
So that desktop analytics are mathematically honest and Epic 5 desktop/telemetry tests protect regressions.

**Source:** `epic-5-retro-item-36`, `epic-5-retro-item-37`, `epic-5-retro-item-38`.

**Acceptance Criteria:**
- **Given** `desktop/src/tabs/ev.py`
- **When** the Expected Value tab calculates or renders odds and payouts for any registered game
- **Then** the hardcoded `1,000,000x` multiplier and `10,000,000` divisor are removed, odds bind directly to `rules.jackpot_odds` / `discrete_math`, and the view either invokes `ExpectedValueStrategy` or labels the co-occurrence view honestly
- **And** `TelemetryClient` in `desktop/src/main.py` is opt-in, `desktop/src/telemetry/client.py` uses `threading.Event` instead of `asyncio.Event`, `desktop/src/tabs/telemetry.py` escapes HTML and defines `DECOHERENCE`/`SUCCESS` styles, `test_desktop_telemetry.py` cleans up in `finally`, and `gateway/telemetry_hub.go` copies `buf[:n]` and calls `c.CloseRead(ctx)`
- **And** `tests/test_desktop_logic.py` runs without offscreen `QThread` segfaults, `test_desktop_gateway.py` replaces tautological assertions with real checks, and `.github/workflows/ci.yml` executes Epic 5 strategy/telemetry tests and `go test -race`.

### Story 12.5: Web PWA Pages Sync Guard, User Import Preservation, i18n Parity & Boundary Check

As a Web PWA user and maintainer,
I want GitHub Pages sync to pin `refs/heads/data`, explicit user CSV/JSON imports to survive reloads, all 5 locales to stay in parity, and build verification to enforce UI/engine boundaries,
So that user-imported histories are never overwritten and static bundle invariants are enforced automatically.

**Source:** `epic-6-retro-item-28`, `epic-6-retro-item-29`, `epic-6-retro-item-30`, `epic-6-retro-item-31`.

**Acceptance Criteria:**
- **Given** `.github/workflows/web-pages.yml:44-50`
- **When** the workflow checks the `data` branch before building Pages
- **Then** it pins `refs/heads/data` in `git ls-remote`, fails on non-2 exit codes (matching `web-data-sync.yml:53-67`), and removes the redundant `web/scripts/export-draw-rules.py` path filter
- **And** `P4Storage.loadGame()` in `web/src/storage/index.ts` preserves explicit user CSV/JSON imports (`source=import`) even when `lastContestId < bundledLast`, Settings displays an active-import indicator with a "Reset to official archive" control that restores official draws and invalidates cached analyses, `parseJson` strips leading UTF-8 BOM bytes cleanly, and regression tests in `web/tests/storage.test.ts` cover all three behaviors
- **And** missing Epic 6 Settings, Storage, Game, and Month keys in `web/src/i18n/locales/{pt-BR,es,fr,de}.json` are translated and `web/tests/site.test.tsx` fails on untranslated `en-US.json` key drift
- **And** `web/scripts/verify-dist.mjs` (or Vitest) automatically enforces zero runtime `web/src/ui` -> `web/src/engine` imports and engine-free entry chunks (`DW-22`).

### Story 12.6: As-Built Spec & Architecture Reconciliation (Epics 1–6)

As a product manager and agent operator maintaining project planning artifacts,
I want `epics.md`, story status headers, and Web PWA architecture/contract docs reconciled against as-built reality and explicit scope decisions recorded,
So that planning documents, story headers, and retro boundaries stay consistent across the repository.

**Source:** `epic-1-retro-item-14`, `epic-2-retro-item-6`, `epic-3-retro-item-21`, `epic-4-retro-item-25`, `epic-4-retro-item-26`, `epic-5-retro-item-39`, `epic-6-retro-item-32`.

**Acceptance Criteria:**
- **Given** `_bmad-output/planning-artifacts/epics.md`, `web-pwa-architecture.md`, `web-pwa-contracts.md`, `epic-4-context.md`, and completed story files (`1-1`..`1-3`, `2-1`, `3-1`)
- **When** reconciliation completes
- **Then** Story 1.1–1.3, 2.1–2.4, 3.1–3.5, 4.1–4.4, and 5.1–5.5 ACs reflect as-built Phase 1 / library-primitive / local-only `desktop/src/` boundaries (including `FR18` SHA-256 ledger scope, legacy Expo/TUI vs. Epics 6–9 Web PWA scoping, and explicit integration decisions for Epics 3 & 4)
- **And** completed story headers (`1-1`..`1-3`, `2-1`, `3-1`) match `sprint-status.yaml` (`done`)
- **And** `web-pwa-architecture.md` and `web-pwa-contracts.md` match Epic 6 as-built contracts (`56` routes with `?view=`, `web/scripts/`, `6` Dexie stores, `draws[].pools[][]`, `latestContestId: 0` for empty snapshots).

---

## Epic 13: Empirical Lottery Bias Remediation, Anti-Crowd Scorer & Validation Stack

**Goal:** Repair finite-population uniformity math, crowd-avoidance / lag-1 behavioral inversions, and multi-strategy backtest data-snooping controls in place across `engine/` and `./p4lottery`.
**Source:** `_bmad-output/specs/spec-empirical-bias-and-validation-upgrades/SPEC.md` (`CAP-1`–`CAP-6`) and `stories.yaml` (companion: `brownfield-remediation.md`, `docs/research/empirical-lottery-bias-and-validation-studies.md`).
**Cross-cutting requirements:** Repair in place (no parallel v2 shadow modules), single canonical `./p4lottery` CLI, pari-mutuel honesty gate, zero PII (`scripts/check_no_pii.py`), and verification across at least 3 distinct archetypes (`br/mega-sena` 6/60, `br/lotofacil` 15/25, `us/powerball` 5/69+1/26).

### Story 13.1: Add `payout_structure` Metadata Across `DrawRules` & All Adapters

As an analytical player using anti-crowd expected-value features,
I want every registered lottery adapter to declare its payout structure (`parimutuel`, `hybrid`, or `fixed`),
So that fixed-odds games suppress EV crowd multipliers and hybrid games scope anti-crowd claims to pari-mutuel tiers only (`CAP-1`).

**Acceptance Criteria:**
- **Given** `DrawRules` and all registered BR, US, and EU adapters under `engine/adapters/`
- **When** payout metadata is loaded for any game
- **Then** every adapter exposes a valid `payout_structure` (`parimutuel`, `hybrid`, or `fixed`) and optional `parimutuel_tiers`
- **And** fixed-odds games suppress or warn on EV claims, while hybrid games explicitly scope anti-crowd protection to pari-mutuel prize tiers.

### Story 13.2: Repair Per-Ball Popularity/Lag-1 Weights & Isolate Opt-In Regional Priors

As a player using anti-crowd scoring across global games,
I want research-grounded per-ball popularity and recency weights with unverified cultural priors isolated behind an opt-in adapter hook,
So that default scoring avoids contradictory heuristics and clearly labels regional priors (`CAP-2`, `CAP-3`).

**Acceptance Criteria:**
- **Given** `crowd_avoidance.py` and `nash_equilibrium.py` in `engine/strategies/`
- **When** per-ball anti-crowd weights are computed
- **Then** `crowd_avoidance.py` applies adaptive calendar bias (`1–31` only when pool ceiling $> 31$, plus `1–12` month tier), normalized bet-slip row decay, a mild contrarian boost strictly for individual `lag-1` numbers, a penalty for multi-week hot streaks, and zero trailing-`0` penalty, while `nash_equilibrium.py` delegates directly to `crowd_avoidance`
- **And** unverified regional cultural priors live strictly inside opt-in jurisdiction adapter hooks carrying an `unverified empirical prior` provenance label
- **And** unit tests verify behavior across `br/mega-sena` (6/60), `br/lotofacil` (15/25), and `us/powerball` (5/69+1/26).

### Story 13.3: Build Ticket-Level Anti-Crowd Post-Scorer & Wire Into CLI

As a `./p4lottery` user generating or ranking candidate tickets,
I want a ticket-level anti-crowd post-scorer and `--regional-priors` opt-in wired into core CLI commands,
So that geometrically crowded slips and exact historical winners are penalized across any grid layout (`CAP-3`, `CAP-4`).

**Acceptance Criteria:**
- **Given** a candidate ticket and game layout (`board_cols`)
- **When** the ticket-level anti-crowd post-scorer evaluates candidates in `./p4lottery suggest`, `combo-rank`, `wheel`, and `observatory`
- **Then** it computes multiplicative unpopularity ($\prod F_i$), flags/penalizes geometric diagonal, vertical, and full-row patterns, and blocks or heavily penalizes exact historical winning combinations
- **And** `--regional-priors` activates opt-in jurisdiction priors with provenance labeling, verified across at least 3 grid layouts (`10-col`, `5-col`, `7-col`) and passing `python3 scripts/check_no_pii.py`.

### Story 13.4: Upgrade Uniformity Chi-Squared/ACF Diagnostics & Backtest Significance/FDR

As an analyst auditing drum fairness and multi-strategy backtests,
I want finite-population-calibrated uniformity statistics and Benjamini–Hochberg FDR correction on backtests,
So that high-density games and multi-strategy comparisons distinguish genuine signal from chance variance (`CAP-5`, `CAP-6`).

**Acceptance Criteria:**
- **Given** `frequency.py` and `backtest.py` in `engine/`
- **When** uniformity diagnostics and walk-forward backtests execute
- **Then** `frequency.py` applies Joe (1993) $\frac{N-1}{N-k}$ $\chi^2$ scaling (exactly $2.4\times$ on `15/25` Lotofácil), finite-population ball $z$-scores, exact `chi2.sf` $p$-values, Wilson–Hilferty cross-game $Z$-score (with pure-Python fallback), lag-1 ACF ($\pm 1.96/\sqrt{N}$), and Ljung–Box $Q$
- **And** `backtest.py` reports exact hypergeometric hit $z$-scores/$p$-values (with FPC $\frac{N-k}{N-1}$), computes Benjamini–Hochberg FDR $q$-values automatically whenever $>1$ strategy runs, and supports an optional chronological train/test holdout split with zero test-draw leakage.

---

## Epic 14: Exploratory Global Lottery Observatory (Waves 1–3)

**Goal:** Evolve `p4lottery` into a transparent, 3-altitude (*Ritual / Explorer / Lab*) multi-disciplinary global lottery observatory uniting lens blending, orthodox combinatorial hygiene, 3-second Ticket X-Ray, Popperian falsification, responsible-play guardrails, and an extensible 30-line Hypothesis Plugin SDK.
**Source:** `_bmad-output/specs/spec-lottery-observatory/SPEC.md` (`CAP-1`–`CAP-8`), `stories.yaml` (1:1 story numbering `14.1`–`14.14`), `DESIGN.md`, `EXPERIENCE.md`, `ADR-0004`, and `ADR-0005`.
**Cross-cutting requirements:** Single canonical `./p4lottery` CLI, universal `DrawRules` compatibility across $\ge 3$ archetypes (`br/mega-sena`, `br/lotofacil`, `us/powerball`), Popperian tier isolation (`ADR-0005`), offline-first default, zero win-hype, and passing `python3 scripts/check_no_pii.py`.

### Story 14.1: Thin-Slice Pilot Prototype: End-to-End Observatory CLI/TUI Flow

As a Strategic Gambler testing the Observatory concept,
I want a working interactive `./p4lottery` CLI/TUI prototype exercising 3-Altitude Patchbay, Ticket X-Ray, Spaghetti Comparison, Blind Taste Test, Streak Cool-Down A/B variants, and offline CSV correlation,
So that the 6-participant pilot protocol can validate core UX assumptions before Wave 1 polish (`CAP-1`–`CAP-8`; **landed in `126db41`**).

**Acceptance Criteria:**
- **Given** `./p4lottery` CLI/TUI with `br/mega-sena`, `br/lotofacil`, and `us/powerball`
- **When** a pilot user walks through Ritual, Explorer, and Lab flows offline
- **Then** Ritual generates rule-valid tickets in one step with zero Lab clutter, Explorer/Lab render Ticket X-Ray, Spaghetti Comparison vs. Pure Random, Blind Taste Test reveal, Streak Cool-Down Variant A/B, and stubbed offline CSV correlation with `NO_COLOR`/`--plain` fallback and zero PII.

### Story 14.2: Wave 1: 3-Altitude Progressive Disclosure & Bookmarked Game Collections

As an Observatory player switching between quick draw-night play and deep analysis,
I want non-destructive `Ritual / Explorer / Lab` mode switching and Bookmarked Atlas collections grouped by Individual, Country, or Vendor/Party,
So that active game, lens blend, and budget persist across altitudes without clutter (`CAP-1`, `CAP-2`).

**Acceptance Criteria:**
- **Given** CLI/TUI, Desktop, and Web Observatory surfaces
- **When** the user switches between Altitudes `1/2/3` or toggles collection grouping (`Individual`, `Country`, `Vendor/Party`)
- **Then** active game, lens weights, and fun budget persist non-destructively, Altitude 1 hides Lab controls, and single/multi-game workflows execute cleanly across `br/mega-sena`, `br/lotofacil`, and `us/powerball`.

### Story 14.3: Wave 1: Modular Lens Patchbay & Selectable Entropy Flavors

As a player blending multiple analytical and random approaches,
I want a game-agnostic Modular Lens Patchbay covering all 8 lens categories and $\ge 4$ offline Pure Random entropy flavors with deterministic auto-normalization,
So that I can weight and combine lenses transparently under `ADR-0005` tier isolation (`CAP-3`).

**Acceptance Criteria:**
- **Given** the Modular Lens Patchbay in `engine/` exposed via `./p4lottery`
- **When** a user selects and adjusts weights across Pure Random (OS hardware, Lorenz chaos, local quantum sim, fractal noise), Weighted, Analytical, Algorithmic, Heuristic, Statistical, Scientific-Paper, and Esoteric lenses
- **Then** unlocked weights auto-normalize to 100% deterministically, speculative/esoteric lenses remain isolated from production auto-ensembles per `ADR-0005`, and all 8 categories execute offline across $\ge 3$ archetypes.

### Story 14.4: Wave 1: Dual-Layer Orthodox Combinatorial Hygiene & Contrarian Filtering

As a player guarding against structurally extreme or crowded slips,
I want an adjustable post-scoring Hygiene guardrail (`Off / Balanced / Strict`) and optional anti-crowding filter with prune telemetry,
So that tickets are filtered cleanly without mutating the underlying scorer weight vector (`CAP-4`).

**Acceptance Criteria:**
- **Given** any scorer weight vector and `DrawRules`
- **When** Hygiene toggles between `Off`, `Balanced`, and `Strict`
- **Then** out-of-band tickets (sum, parity, AC complexity, crowding) are pruned with exact prune counts, top prune reasons, and a recovery prompt when all candidates are pruned, while leaving the scorer weight vector byte-for-byte unchanged across $\ge 3$ archetypes.

### Story 14.5: Wave 1: Spaghetti Comparison Matrix & Multi-Lens Budget Wheel Builder

As a Strategic Gambler comparing approaches on the same upcoming draw,
I want a side-by-side Spaghetti Comparison Matrix pinning Pure Random (OS Hardware) as a peer baseline alongside a fun-budget-bounded Multi-Lens Wheel Builder,
So that I can compare lenses reproducibly and allocate tickets without exceeding my budget cap (`CAP-3`).

**Acceptance Criteria:**
- **Given** $\ge 2$ distinct lens categories on a target draw
- **When** the comparison and wheel builder run via `./p4lottery`
- **Then** Pure Random (OS Hardware) appears pinned as an explicit peer reference row, and the budget wheel enforces ticket cost and fun-budget limits dynamically from `GameDefinition`/`LotteryAdapter` across $\ge 3$ archetypes.

### Story 14.6: Wave 1: 3-Second Ticket X-Ray & Mobile Draw-Day Handoff Relay

As a player reviewing tickets before draw night,
I want a 3-Second Ticket X-Ray nutrition label across CLI/TUI, Desktop, Web, and Mobile plus a PII-free local payload/QR Mobile Handoff Relay,
So that lens blend, hygiene, contrarian score, and exact hypergeometric odds are legible at a glance (`CAP-5`).

**Acceptance Criteria:**
- **Given** any generated ticket across CLI/TUI and App surfaces
- **When** the Ticket X-Ray renders or relays via local payload/QR (`Send to Mobile`)
- **Then** it displays Game/Vendor, Specimen Balls (`ODD`/`EVN`, distinct bonus styling), Lens Blend, Hygiene strip, Contrarian score, and exact rational odds with zero PII and preserved Blind lock state across $\ge 3$ archetypes.

### Story 14.7: Wave 1: Friendly Science-Fair Syndicate PII-Free Export Cards

As a syndicate participant sharing draw-night explorations,
I want shareable Experiment Cards exported in Markdown, PNG, and TUI ANSI formats with automatic PII redaction,
So that friends can inspect Ticket X-Rays and comparisons safely (`CAP-5`, `CAP-8`).

**Acceptance Criteria:**
- **Given** an Observatory ticket or Spaghetti Comparison session
- **When** exported via `./p4lottery` to Markdown, PNG, or TUI ANSI (with `NO_COLOR`/`--plain` ASCII fallback)
- **Then** all runtime personal inputs are redacted to `[REDACTED PII]`, saved reports follow `reports/<country_code>/<game_slug>/` taxonomy, and `python3 scripts/check_no_pii.py` exits `0`.

### Story 14.8: Wave 2: Devil's Advocate Monte Carlo Falsifier & Pattern-in-Randomness Visualizer

As an analytical player stress-testing a favorite lens,
I want an offline Devil's Advocate Monte Carlo falsifier with Bonferroni-corrected $H_0$ $p$-values and a Pattern-in-Randomness visualizer,
So that I can see whether a lens beats pure randomness and inspect natural streaks in fair noise (`CAP-6`).

**Acceptance Criteria:**
- **Given** any lens or blend in `./p4lottery`
- **When** Devil's Advocate and Pattern-in-Randomness run offline
- **Then** reproducible Monte Carlo trials report Bonferroni-corrected $p$-values and a warm Popperian verdict (`ADR-0005`), and the visualizer renders emergent clusters/streaks from OS hardware randomness across $\ge 3$ archetypes.

### Story 14.9: Wave 2: Blind Taste Test & Zero-Money Lens Paper League

As a player avoiding confirmation bias,
I want a Blind Taste Test (`SPECIMEN ALPHA` / `SPECIMEN BETA`) with post-draw reveal and a multi-draw zero-money Lens Paper League standings ledger,
So that lenses compete fairly offline without real-money wagers (`CAP-6`).

**Acceptance Criteria:**
- **Given** the `CAP-6` persistence decision (SQLite vs. JSON/TOML recorded before implementation)
- **When** a user generates Blind Taste Test specimens and tracks multi-draw Paper League standings
- **Then** hygiene-matched unlabeled tickets preserve lock state across handoffs until reveal, and Paper League tracks virtual standings across $\ge 2$ lenses plus Pure Random offline across $\ge 3$ archetypes.

### Story 14.10: Wave 2: Honest Odds Transparency, Fun-Budget Meter, Time-Machine Regret Shield & Streak Cool-Down

As a player who wants calm responsible-play guardrails,
I want exact hypergeometric odds, voluntary fun-budget tracking, a 100-draw historical variance replay, and a Dome Shutter Streak Cool-Down mirror during lucky streaks,
So that play stays grounded with zero win-percentage hype (`CAP-7`).

**Acceptance Criteria:**
- **Given** active Observatory play across CLI/TUI, Desktop, Web, and Mobile
- **When** odds, 100-draw variance replay, budget cap, or a simulated 4/6 hot streak trigger
- **Then** exact `DrawRules`-derived odds and calm Dome Shutter Cool-Down render without predatory badges, and hitting the voluntary fun-budget cap locks real-ticket generation while keeping zero-money Paper League open across $\ge 3$ archetypes.

### Story 14.11: Wave 3: Global Lottery Atlas, Universal Lens Teleport & Draw-Fairness Observatory

As a player exploring world lotteries,
I want a Global Lottery Atlas with rules, exact odds, and Draw-Fairness diagnostics plus one-click Universal Lens Teleport,
So that any saved lens recipe runs across jurisdictions without manual reconfiguration (`CAP-1`, `CAP-8`).

**Acceptance Criteria:**
- **Given** a saved lens recipe in `./p4lottery`
- **When** inspected in the Global Atlas and teleported across `br/mega-sena`, `br/lotofacil`, and `us/powerball`
- **Then** the Atlas renders rules, exact hypergeometric odds, and entropy/fairness diagnostics, teleportation produces rule-valid tickets with zero hardcoded pool assumptions, and assisted Caixa dispatch stays strictly scoped to `br/*`.

### Story 14.12: Wave 3: Paper-to-Strategy Recipe Book with Explicit Null Hypotheses

As an Altitude 3 (Lab) user exploring published lottery studies,
I want cited scientific-paper recipes packaged as Paper Cards with explicit Null Hypotheses ($H_0$) and Bonferroni thresholds,
So that I can launch and falsify peer-reviewed hypotheses offline (`CAP-8`).

**Acceptance Criteria:**
- **Given** Altitude 3 (Lab) in `./p4lottery`
- **When** a Paper Card is inspected and launched into Patchbay / Devil's Advocate
- **Then** it renders citation, explicit $H_0$, methodology summary, and Bonferroni threshold (hidden in Altitude 1 Ritual), executes offline against `DrawRules` across $\ge 3$ archetypes, and passes `check_no_pii.py`.

### Story 14.13: Wave 3: External World-Correlation Sandbox with Bundled Offline CSVs & Opt-In Fetcher Plugins

As a curious researcher testing external time-series hypotheses,
I want a World-Correlation Sandbox running lag-correlation and permutation significance tests on bundled offline CSVs and opt-in fetcher plugins,
So that external claims (lunar, geomagnetic, weather, seismic) can be tested rigorously offline (`CAP-8`).

**Acceptance Criteria:**
- **Given** bundled offline sample CSVs and optional isolated fetcher plugins
- **When** lag-correlation and permutation significance tests run against historical draws
- **Then** both bundled CSVs and opt-in plugins produce permutation $p$-values under `ADR-0005` isolation, invalid CSVs surface plain-English column errors with 1-click bundled fallback, and $\ge 3$ archetypes pass without mandatory network API keys.

### Story 14.14: Wave 3: 30-Line Game-Agnostic Hypothesis Plugin SDK

As an advanced user authoring custom lottery hypotheses,
I want a universal $\le 30$-line `DrawRules`-to-weight-vector Hypothesis Plugin SDK inside `./p4lottery`,
So that custom hypotheses integrate with Hygiene, Ticket X-Ray, and Devil's Advocate without touching core engine code (`CAP-1`, `CAP-8`).

**Acceptance Criteria:**
- **Given** a $\le 30$-line custom plugin implementing the universal scorer contract
- **When** loaded and executed via `./p4lottery`
- **Then** it runs cleanly across `br/mega-sena`, `br/lotofacil`, and `us/powerball`, stays isolated from production auto-ensembles per `ADR-0005`, integrates with Hygiene / X-Ray / Devil's Advocate, and fails gracefully with clear diagnostics on non-conforming plugins.

---

## Epic 15: Pattern Flow Dashboard, Hypothesis Chat Workbench & Local MCP Server

**Goal:** Extend the existing Web PWA Dashboard with locked structural slices and FDR-corrected conditional pairs, launch the dedicated `/<locale>/<game>/flow` Longitudinal Cycle & Flow Matrix + Hypothesis Chat Workbench (session-memory BYOK tool-calling + Chrome Built-in AI read-only Q&A), and ship Phase 2 local `./p4lottery mcp` with shared `flow_tools.v1.json` parity and compiled interactive SVG MCP UI App resources.
**Source:** `_bmad-output/specs/spec-pattern-flow-dashboard-and-chat/SPEC.md` (`CAP-1`–`CAP-5`), `flow-tool-contract-and-runtime.md`, and `stories.yaml`.
**Cross-cutting requirements:** Epistemic falsifier posture ($1/\binom{N}{k}$ win-odds invariance), mandatory Benjamini–Hochberg FDR $q$-values on every pair/flow finding, `DESIGN.md` 3-step archival ramp (no rainbow tables), static GitHub Pages PWA with strictly session-memory-only BYOK keys, single canonical `./p4lottery` CLI, and `python3 scripts/check_no_pii.py` passing.

### Story 15.1: Fold Structural Slices & FDR Conditional Pairs Into Dashboard

As a Web PWA player inspecting a game's historical distributions,
I want structural number-class slices (primes, Fibonacci, multiples of 3, conditional 2D grid frame/center) and same-draw conditional pair $P(j \mid i)$ tables with Benjamini–Hochberg FDR $q$-values folded into the existing Dashboard,
So that I can explore common structural slices honestly without a duplicate dashboard (`CAP-1`, `CAP-4`).

**Acceptance Criteria:**
- **Given** `/<locale>/<game>/` Dashboard and Worker `ANALYZE` pipeline across `br/lotofacil`, `br/mega-sena`, and `us/powerball`
- **When** diagnostics run
- **Then** all applicable structural slices render (omitting 2D frame/center when `DrawRules` has no 2D grid) alongside conditional pair $P(j \mid i)$ with exact Benjamini–Hochberg FDR $q$-values matching Python golden-master fixtures.

### Story 15.2: Define `flow_tools.v1.json` Contract & Web Worker Flow Tools

As a developer building both the PWA workbench and local MCP server,
I want one canonical `flow_tools.v1.json` tool contract implemented by typed Web Worker handlers with cooperative cancellation and parity fixtures,
So that web and CLI MCP analytical semantics never drift (`CAP-2`–`CAP-5`).

**Acceptance Criteria:**
- **Given** `flow_tools.v1.json` specifying mandatory FDR $q$-values, invariant-odds notes, and restricted anti-crowd/hygiene/wheel optimization scope
- **When** typed TypeScript Worker tool handlers execute
- **Then** all tools honor `(jobId, gameSlug, datasetRevision)` fencing and cooperative `~40 ms` cancellation, and pass Python-vs-TypeScript golden-master parity fixtures across $\ge 3$ archetypes.

### Story 15.3: Build Universal Longitudinal Cycle & Flow Matrix on `/flow` Route

As a player studying draw-by-draw number flow, repeats, and active cycles on desktop or mobile,
I want a pre-rendered `/<locale>/<game>/flow` route deriving bands dynamically from `DrawRules` with adaptive pagination and colorblind-safe archival styling,
So that flow exploration scales across any pool size without rainbow clutter (`CAP-2`).

**Acceptance Criteria:**
- **Given** build-time Vite 8 SSG across all 5 launch locales and 10 adapters (extending `AD-5`'s initial 56-route baseline with 50 `/<locale>/<game>/flow` routes)
- **When** `/<locale>/<game>/flow` renders across Mega-Sena, Lotofácil, and Powerball
- **Then** bands derive from `DrawRules` (2D grid rows if defined, else 10-ball decades; bonus pools in a collapsible tray), support `10/20/30` windows plus adaptive-cap paginated Active Cycle (`30` draws/page for $N > 40$, `60` for $N \le 40$), collapse to tap-to-expand sparkbars below `768px`, and encode hit (`●`), $t-1$ repeat (`◎`), and missing (`○`) using only `DESIGN.md`'s 3-step archival ramp.

### Story 15.4: Build Hypothesis Chat Workbench & Compiled Inline SVG Widgets

As a Web PWA user interrogating flow patterns interactively,
I want a Hypothesis Chat Workbench on `/<locale>/<game>/flow` with compiled inline SVG widgets, session-memory BYOK tool-calling, and read-only Chrome Built-in AI Q&A,
So that I can falsify hypotheses and shape anti-crowd or wheel tickets with zero backend servers or persisted API keys (`CAP-3`, `CAP-4`).

**Acceptance Criteria:**
- **Given** `/<locale>/<game>/flow` in the static GitHub Pages PWA
- **When** a user supplies a session-memory BYOK key for an allowlisted CORS-safe provider (OpenRouter, OpenAI, Anthropic direct CORS, Google Gemini) or uses Chrome Built-in AI (`LanguageModel`)
- **Then** BYOK runs full tool-calling against local Worker tools with reusable compiled inline SVG widgets and strictly zero `localStorage`/IndexedDB key persistence, Chrome Built-in AI stays degraded to read-only plain-text Q&A over pre-computed summary JSON with zero tool execution, and prompts asking for higher win odds or "overdue guarantees" are reframed around $1/\binom{N}{k}$ invariance.

### Story 15.5: Implement Local `./p4lottery mcp` Server & MCP UI App Host

As a developer using external MCP-capable chat clients,
I want a Phase 2 `./p4lottery mcp` subcommand implementing `flow_tools.v1.json` and serving the pre-compiled `web/` interactive SVG widgets as static HTML MCP UI App resources,
So that external MCP clients share identical analytical semantics, FDR guardrails, and visuals with the Web PWA (`CAP-4`, `CAP-5`).

**Acceptance Criteria:**
- **Given** the single canonical `./p4lottery` CLI in `engine/` (zero standalone CLI binaries)
- **When** `./p4lottery mcp` runs
- **Then** it exposes every tool defined in `flow_tools.v1.json`, passes Python-vs-TypeScript parity CI against `web/` Worker outputs on golden-master fixtures, serves the pre-compiled `web/` interactive SVG widgets as static HTML MCP UI App resources, and enforces identical epistemic, FDR, and Zero-PII guardrails.
