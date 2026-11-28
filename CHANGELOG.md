# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

Public Semantic Versioning restarted at `0.1.0` on `2026-11-27`.
Pre-public internal releases (`1.0.0` through `11.13.0`) live in [docs/CHANGELOG-legacy.md](docs/CHANGELOG-legacy.md).

## [Unreleased]

### Added

- **ASD-STE100 style policy and offline Vale linting (`e8d5538`)**:
  - Added the ASD-STE100 and Scientific Rigor guide (`docs/agents/documentation-style.md`) and agent rule (`.agents/rules/documentation-style.md`).
  - Linked the style policy from `AGENTS.md` and `README.md`.
  - Added `.vale.ini`, five offline rules under `.vale/styles/ASD-STE100/`, and the `TechnicalNames` vocabulary (`accept.txt`, `reject.txt`).
  - Added `.github/workflows/docs-style.yml` to lint core documentation on pushes, pull requests, and manual runs.
- **`asd-ste100` agent skill (`f0313e0`)**: Installed `.agents/skills/asd-ste100/` with `.claude/skills/asd-ste100` and `.hermes/skills/asd-ste100` symlinks and updated `skills-lock.json`.
- **Empirical lottery bias research and remediation spec (`faeb585`, `bdd9111`)**: Added an empirical bias literature review, BibTeX bibliography, remediation specification, and validation story breakdown.
- **Web PWA architecture and specifications (`cf225b1`, `c8c148e`, `4129a8f`, `c0bbd62`, `f00504e`)**: Added deep-recon research, UX extensions, hardened architecture spine (`AD-1`–`AD-11`), Pattern-Flow Dashboard and Hypothesis Chat Workbench specs, and Epics 6–9 stories.

### Changed

- **Canonical CLI standardization (`36297b2`)**: Standardized `pyproject.toml`, `engine/cli/main.py`, `packaging/install.sh`, `README.md`, and installer tests on `p4lottery`.
- **Dependency lockfile and metadata (`7126cc7`)**: Updated `uv.lock` and `lottery_engine.egg-info` metadata.

### Removed

- **Redundant `lottery` CLI alias (`36297b2`)**: Removed the root `lottery` wrapper script, `lottery` console entrypoint in `pyproject.toml`, and `lottery` symlink logic in `packaging/install.sh`.

### Fixed

- **Windows PowerShell 5.1 installer extraction (`f73ed61`)**: Replaced `Expand-Archive` in `packaging/install.ps1` with `tar.exe` and `.NET ZipFile` fallback. Shortened the temporary extraction path to avoid Windows path-length errors.

## [0.1.0] - 2026-11-27

### Added

- **First public cross-platform release (`v0.1.0`)**: Restarted public Semantic Versioning at `0.1.0` for the inaugural public release. Ships standalone `p4lottery` CLI binaries (Linux, macOS, Windows), Python wheel (`lottery_engine-0.1.0-py3-none-any.whl`), and Desktop Studio bundles.
- **Installers and portable runtime**: Added one-line installers (`packaging/install.sh`, `packaging/install.ps1`), SHA-256 verification, and portable data-directory support via frozen-aware path resolution (`engine/_paths.py`).
- **Universal lottery analysis CLI (`p4lottery`)**: Baseline includes 100+ CLI commands, 80+ strategies across statistical, ML, deep, foundation (`timesfm`, `tabfm`), and exploratory tiers, plus 100+ structural filters. Also includes combinatorial wheels, backtesting, calibration, and strategy-roster selection.
- **Multi-jurisdiction adapters and storage**: Baseline includes DuckDB analytical storage, YAML game registry, and adapters for Brazilian Caixa games (`br/*`), US games (`us/powerball`, `us/mega-millions`), and `eu/euro-millions`.
- **Desktop Studio and API sidecar**: Baseline includes the PySide6 Desktop Studio cockpit, FastAPI sidecar, and MCP server integration. Desktop tools include 15 statistics views, Filter Assistant Wizard, Position Tickets, WRG reduction, Predict Center, and Verification Desk.

### Fixed

- **Desktop optional dependencies (`81894f4`)**: Added missing `pyqtgraph>=0.13` to the `desktop` and `all` optional dependency extras in `pyproject.toml`.
- **Windows CLI UTF-8 stdio and Linux desktop bundle (`fe0229a`)**: Configured UTF-8 stdio handling in `engine/cli/main.py` with tests (`tests/test_cli_encoding.py`). Trimmed `packaging/lottery-desktop.spec` and `.github/workflows/build-desktop.yml` for a leaner Linux desktop bundle.

[unreleased]: https://github.com/OAL-Logic/p4lottery/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/OAL-Logic/p4lottery/releases/tag/v0.1.0
