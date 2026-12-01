# Browser Dispatch & Playwright Automation Policy

## Rule Summary

**For browser-assisted bet placement in Caixa Loterias (`br/*`), use `./p4lottery dispatch`.**

1. **Canonical Assisted Dispatcher**:
   - For Playwright or browser automation on Caixa Loterias (`br/*`), run `./p4lottery dispatch` with `--file <path>`, interactive mode, or presets.
2. **Human-in-the-Loop Safeguards (Assisted, Never Autonomous)**:
   - The dispatcher runs visibly (`headless=False`) with persistent profile default `--profile-dir .scratch/browser_session` and pauses for user login and payment confirmation.
   - It never cracks CAPTCHAs, bypasses anti-bot protections, or persists payment credentials.
   - Its primary role is mechanical accuracy: filling the bet slip and injecting chosen combinations into the cart.
3. **Jurisdiction Isolation**:
   - `./p4lottery dispatch` applies only to Brazilian Caixa games (`br/*`). Never use it for non-Caixa lotteries (`us/*`, `eu/*`).
