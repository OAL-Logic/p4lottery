# Pattern Flow Dashboard & Hypothesis Chat Workbench

## Decisions
- **Posture (A + B):** Epistemic falsifier + non-predictive play-style/anti-crowd explorer. Both PWA chat and `./p4lottery mcp` are hard-coded to never claim higher single-ticket win odds; they optimize only anti-crowd parimutuel EV, play-style hygiene, and covering-wheel coverage, with mandatory Benjamini-Hochberg FDR $q$-values on every pair/flow finding.
- **Placement & Scope:** Fold net-new structural slices (Primes, Fibonacci, Multiples of 3, Grid Frame/Center when `DrawRules` has a 2D grid, conditional pair $P(j \mid i)$ + FDR) into existing Story 7.2/7.3 Dashboard. Add one new PWA route (`/<locale>/<game>/flow`) housing the Longitudinal Cycle & Row-Segmented Flow Matrix + Interactive Hypothesis Chat Workbench.
- **Universal Scaling & Visuals:** Derive bands from `DrawRules` (2D grid rows if defined, else 10-ball decades; bonus pool in a separate collapsible tray). Default fixed draw window (`10/20/30` draws + adaptive-cap paginated Active Cycle toggle: `30` draws/page for $N > 40$, `60` draws/page for $N \le 40$). Mobile (`< 768px`) collapses bands to tap-to-expand sparkbars. Use `DESIGN.md` 3-step archival ramp + colorblind-safe state markers (`●` hit, `◎` $t-1$ repeat, `○` cycle-missing).
- **Dual-Host & Runtime (Phased):** One canonical JSON tool contract (`flow_tools.v1.json`) shared across `web/` Worker and Python `./p4lottery mcp` (parity-tested like `DrawRulesV1`). Compile interactive SVG widgets once in `web/` — rendered inline in PWA chat and bundled as static HTML resources for `./p4lottery mcp` MCP UI Apps. In the PWA, BYOK (allowlisted CORS-safe providers: OpenRouter, OpenAI, Anthropic direct CORS, Google Gemini; strictly session-memory-only keys, `localStorage` forbidden) drives full tool-calling; Chrome Built-in AI (`LanguageModel`) is strictly degraded to read-only plain-text Q&A over pre-computed summary JSON. Phase 1: PWA `/flow` (inheriting SSG/5-locale routing from `spec-lottery-analytics-web-app`); Phase 2: `./p4lottery mcp`.

## Rejected & Why
- **Predictive anomaly hunting (C) / "higher win probability" claims:** Mathematically invalid for single tickets ($1/\binom{N}{k}$ invariant) and fails multiple-testing FDR across $\binom{N}{2}$ pairs on fair lotteries; contradicts `EXPERIENCE.md`.
- **Standalone "video features" dashboard duplicating Story 7.3:** Creates two competing dashboards over identical metrics (frequency, delay Z, 2D heatmap, co-occurrence, wheels).
- **Unbounded full-pool cycle grid & rainbow color tables:** Explodes to 2,400–4,800+ cells on Mega-Sena/Lotomania/Powerball, breaks mobile `< 768px`, and violates `DESIGN.md` accessibility/palette rules.
- **MCP server inside static GitHub Pages PWA / persisted BYOK keys / Chrome Nano as full tool-caller:** Static PWA has no backend server; `localStorage` key persistence creates unnecessary secret exposure; Chrome Built-in AI is desktop-Chrome-only with tiny context and brittle multi-step tool calling.

## Resolved Watch-Items
- Structural slice list locked as complete (cycles, hot/cold, parity, primes, Fibonacci, multiples of 3, 2D grid frame/center, row/line flow, conditional pair $P(j \mid i)$ + FDR); no further `3wjtwTAc2P0` video audit required.
- BYOK allowlist locked to OpenRouter, OpenAI, Anthropic (direct CORS), and Google Gemini with strictly session-memory-only key handling.
- Active Cycle pagination cap locked to `30` draws/page ($N > 40$) and `60` draws/page ($N \le 40$).
