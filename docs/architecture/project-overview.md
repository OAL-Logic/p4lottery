# Project Overview: Lottery Engine v11.1 (Singularity)

## 🏛️ Strategic Vision
The Lottery Engine (Synapse) combines statistical analysis, machine learning, and exploratory heuristics in one platform. v11.1 integrates the analytical modules of the LottoProphet project with the v11.0 Astro-Cartography and local quantum-simulation modules. The platform bridges classical statistical methods and deep learning models. It serves users through CLI, desktop, mobile, and gateway interfaces.

## 📐 The Four Interface Pillars (Quad Architecture)
1.  **Terminal (`./p4lottery` + experimental OpenTUI)**: Rich CLI (`engine/tui/fringe_inspector.py`) and an experimental TypeScript OpenTUI prototype (`tui/`).
2.  **Mobile (Expo Dashboard)**: Cross-platform client (`app/`) for on-the-go ticket generation and reporting.
3.  **Desktop (PySide6 Client)**: Persistent desktop studio (`desktop/`, `lottery-desktop`) for analysis and audits.
4.  **Gateway (Go Proxy)**: High-concurrency proxy (`gateway/`) with rate limiting and timeout propagation.

## 🧠 The Expanded Intelligence Tiers
1.  **Statistical**: Pure mathematical analysis (Frequency, Gaps, Z-Scores).
2.  **Machine Learning**: Automated pruning and meta-learning (Stacking AI).
3.  **Deep Learning**: Sequential modeling (Transformers, LSTM/GRU).
4.  **Environmental OSINT**: Real-time external feeds (NOAA solar flux, USGS seismic activity, simulated muon flux).
5.  **Esoteric**: Exploratory symbolic strategies (Kabbalistic, Numerology, I Ching).
6.  **Quantum-Astro**: Astropy ecliptic cartography combined with local PennyLane `default.qubit` simulation (`engine/modules/cosmic.py`) and classical fallback.
7.  **Prophetic ML**: Game-theoretic Expected Value models and gradient-boosted ensembles (XGBoost, LightGBM, CatBoost).
8.  **Sequence Brain**: Deep sequence labeling using LSTM-CRF (`engine/strategies/deep/lstm_crf.py`) to model inter-number dependencies.

## 🚀 Key v11.1 Deliverables
- **Audit-Logged Tickets**: Ticket vectors recorded with state vectors, strategy weights, and simulated fidelity metadata.
- **Forensic Audit Ledger**: Append-only, SHA-256 hash-chained DuckDB log (`engine/modules/ledger.py`, `forensic_ledger.duckdb`).
- **Prophet Dashboard**: Multi-tab PySide6 desktop dashboard with model training telemetry. [View User Guide](../user_guides/PROPHET_DESKTOP.md)
- **Local-First Privacy**: Local-only processing of optional personal inputs via git-ignored `*.local.yaml` files.

---
_Formalized: 2026-05-20_
