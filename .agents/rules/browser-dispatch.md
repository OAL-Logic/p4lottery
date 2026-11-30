# Browser Dispatch & Playwright Automation Policy

## Rule Summary

**For browser-assisted bet placement in Caixa Loterias (`br/*`), use `scripts/playwright_caixa_universal.py`.**

1. **Canonical Assisted Dispatcher**:
   - For Playwright or browser automation on Caixa Loterias (`br/*`), run `scripts/playwright_caixa_universal.py` with `--file <path>`, interactive mode, or presets.
2. **Human-in-the-Loop Safeguards (Assisted, Never Autonomous)**:
   - The dispatcher runs visibly (`headless=False`) with persistent profile default `--profile-dir .scratch/browser_session` and pauses for user login and payment confirmation.
   - It never cracks CAPTCHAs, bypasses anti-bot protections, or persists payment credentials.
   - Its primary role is mechanical accuracy: filling the bet slip and injecting chosen combinations into the cart.
3. **Jurisdiction Isolation**:
   - `scripts/playwright_caixa_universal.py` applies only to Brazilian Caixa games (`br/*`). Never use it for non-Caixa lotteries (`us/*`, `eu/*`).
