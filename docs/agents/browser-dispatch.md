# Browser Dispatch & Playwright Automation Policy

This document defines the rules and operational boundaries for browser-based bet dispatching and automation within the project.

## 1. Canonical Caixa Browser Dispatcher (`engine/modules/caixa_dispatch.py`)

For Caixa Loterias (`br/*` in registry: Mega-Sena, Lotofácil, Quina, Dupla Sena, Dia de Sorte, Lotomania, etc.), the repository provides `./p4lottery dispatch` (module `engine/modules/caixa_dispatch.py`) as the canonical browser automation tool.

When a user requests browser-based bet injection or Playwright automation for Caixa games:
- Use `./p4lottery dispatch`.
- Feed generated bets either by preparing an `apostas.json` file (`--file apostas.json`) or using built-in presets (`--interactive`, `--preset`).

## 2. Assisted (Human-in-the-Loop) Architecture

The script is strictly **assisted** and human-supervised, not an autonomous bot:
- **Visible Browser (`headless=False`)**: Always runs visibly so the user has full oversight.
- **Persistent Session (`.scratch/browser_session`)**: Default `--profile-dir` path is `.scratch/browser_session`. It preserves browser session state locally without storing raw credentials in tracked source or config files.
- **Interactive Authentication & Check-Out**: The script pauses (`input()`) so the user can complete login, 2FA, and CAPTCHAs in the browser UI. It pauses again before final payment confirmation.
- **Zero Bypasses**: The script does not crack CAPTCHAs, bypass security gates, or execute payments autonomously. Its role is mechanical: accurately clicking the chosen numbers on the digital lottery slip to prevent human marking errors.

## 3. Jurisdiction Scoping

`engine/modules/caixa_dispatch.py` operates only against Caixa Econômica Federal's portal (`loteriasonline.caixa.gov.br`). Never use it for other jurisdictions (`us/*`, `eu/*`). Build a dedicated jurisdiction-specific dispatcher with the same human-in-the-loop safeguards before dispatching non-Caixa bets.

## 4. CLI Entry Point (`p4lottery dispatch`)

`./p4lottery dispatch` runs the module. It accepts `--file`, `--preset`, `--budget`, `--target-date`, `--time`, `--dry-run`, `--materialize`, `--dump-json`, `--profile-dir`, and `--locale`. `scripts/playwright_caixa_universal.py` stays as a compatibility shim. All safeguards in section 2 still apply.

Example: `./p4lottery dispatch --file apostas.json --dry-run`
