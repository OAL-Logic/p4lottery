# Single Canonical CLI Policy (`p4lottery` / `lottery`)

## Rule Summary

**`./p4lottery` (and its Python package alias `lottery` in `engine/cli/main.py`) is the ONLY CLI utility in this project.**

1. **Zero Parallel CLIs or Shadow Packages**:
   - Never create standalone CLI entrypoints at the repository root (such as `cli.py` or custom bash wrappers like `lottery-omni-generator`).
   - Never create shadow top-level packages (`core/`, `combinatorics/`, `db/`) that duplicate `engine/modules/`, `engine/strategies/`, `engine/wheels/`, or `engine/adapters/`.
2. **Embed CLI Engine Features into `p4lottery`**:
   - Register new strategies in `engine/strategies/` via `STRATEGY_REGISTRY`.
   - Place new wheel algorithms and budget reduction modes (`reduce-coverage`, `reduce-pool`) in `engine/wheels/`, and expose them via `./p4lottery wheel`.
   - Place new data ingestion formats (`.csv`, `.json`, `.txt`) in `engine/modules/storage.py`, and expose them via `./p4lottery import-drawings` or `./p4lottery fetch`.
3. **Isolated Evaluation Scripts (`scripts/`)**:
   - Place standalone evaluation or automation scripts outside the `p4lottery` CLI engine under `scripts/` (or `.scratch/` if ephemeral).
   - Examples include PII checks, Playwright automation, and one-off mathematical verifications.
4. **Agent Skills Interact with `p4lottery` (`.agents/skills/`)**:
   - Implement high-level workflows (`lottery-omni-generator`, `lottery-suggest`, `lottery-wheel`, `lottery-backtest`, `lottery-analyze`, `lottery-scan`) as skills under `.agents/skills/<skill-name>/SKILL.md`.
   - These skills must orchestrate `./p4lottery` commands instead of spawning separate CLI binaries.
