---
id: SPEC-pattern-flow-dashboard-and-chat
companions:
  - flow-tool-contract-and-runtime.md
  - ../../../spec-lottery-analytics-web-app/SPEC.md
  - ../../../DESIGN.md
  - ../../../EXPERIENCE.md
sources:
  - ../../../forge-pattern-flow-dashboard-and-chat/forged-idea.md
---

> **Canonical contract.** This SPEC and the files in `companions:` are the complete, preservation-validated contract for what to build, test, and validate. Source documents listed in frontmatter are for traceability — consult them only if you need narrative rationale or prose color this contract intentionally omits.

# Pattern Flow Dashboard & Hypothesis Chat Workbench

## Why

Lottery players attracted to visual cycle matrices, row-segmented number-flow charts, and pair co-occurrence spreadsheets currently have no mathematically honest tool to explore those patterns or test hypotheses interactively: existing spreadsheet/video workflows hardcode single games, rely on unreadable rainbow tables, and imply predictive signal in independent random draws, while `p4lottery`'s Web PWA lacks both a longitudinal draw-by-draw flow view and a conversational hypothesis workbench. This spec extends the existing `p4lottery` Web PWA Dashboard with net-new structural slices and introduces a dedicated Pattern Flow & Hypothesis Chat Workbench—paired with a Phase 2 local `./p4lottery mcp` server—that acts strictly as an epistemic falsifier and non-predictive play-style/anti-crowd explorer across all global lottery archetypes.

## Capabilities

- **CAP-1**
  - **intent:** Users can inspect structural number-class slices (primes, Fibonacci, multiples of 3, and 2D grid frame/center when defined by game rules) alongside same-draw conditional pair probabilities with multiple-testing correction directly within the existing game Dashboard.
  - **success:** Opening `/<locale>/<game>/` across at least three distinct game archetypes (e.g., Lotofácil 15/25 with 2D grid, Mega-Sena 6/60 with 2D grid, Powerball 5/69+1/26 without a required 2D grid) renders all applicable structural slices (omitting frame/center when `DrawRules` has no 2D grid) and displays conditional pair $P(j \mid i)$ results with exact Benjamini-Hochberg FDR $q$-values matching Python golden-master fixtures.

- **CAP-2**
  - **intent:** Users can explore draw-by-draw number flow, consecutive-draw repeats, and cycle-missing gaps across any global lottery archetype on a dedicated flow view that scales cleanly across pool sizes and mobile viewports.
  - **success:** Rendering `/<locale>/<game>/flow` across Mega-Sena, Lotofácil, and Powerball derives bands from `DrawRules` (2D grid rows if defined, else 10-ball decades, with bonus pools in a separate collapsible tray), defaults to a selectable `10/20/30` draw window plus an adaptive-cap paginated Active Cycle toggle (`30` draws/page for $N > 40$, `60` draws/page for $N \le 40$), collapses bands to tap-to-expand sparkbars below `768px`, and encodes hit (`●`), $t-1$ repeat (`◎`), and cycle-missing (`○`) states using only the `DESIGN.md` 3-step archival ramp and colorblind-safe markers.

- **CAP-3**
  - **intent:** Users can interrogate dashboard and flow findings, test play-style hypotheses, and iteratively shape anti-crowd or covering-wheel ticket candidates through an interactive hypothesis chat workbench with inline visual artifacts.
  - **success:** On `/<locale>/<game>/flow`, supplying a session-memory BYOK key for an allowlisted CORS-safe provider (OpenRouter, OpenAI, Anthropic direct CORS, or Google Gemini) enables full tool-calling against local Worker tools with inline interactive SVG widgets and zero `localStorage` key persistence, while Chrome Built-in AI (`LanguageModel`) operates strictly in degraded read-only plain-text Q&A mode over pre-computed summary JSON with zero tool execution.

- **CAP-4**
  - **intent:** Users receive mathematically honest falsification feedback on every observed pattern and can optimize candidate plays strictly for anti-crowd parimutuel expected value, play-style hygiene, or covering-wheel coverage.
  - **success:** Prompts requesting "higher single-ticket win odds" or "overdue guaranteed numbers" are refused or reframed around the $1/\binom{N}{k}$ invariance across both PWA chat and `./p4lottery mcp`, every pair or flow finding carries its Benjamini-Hochberg FDR $q$-value, and ticket suggestions cite only anti-crowd parimutuel EV, play-style hygiene, or conditional covering-wheel coverage.

- **CAP-5**
  - **intent:** Users can invoke the same flow-analysis, hypothesis-testing, and interactive visualization workbench from external MCP-capable chat clients via the local `p4lottery` CLI with identical analytical semantics to the web app.
  - **success:** In Phase 2, running `./p4lottery mcp` exposes tools conforming to `flow_tools.v1.json`, passes Python-vs-TypeScript parity tests against the `web/` Worker outputs on golden-master fixtures, serves the pre-compiled `web/` interactive SVG widgets as static HTML MCP UI App resources, and enforces identical epistemic and FDR guardrails.

## Constraints

- **Epistemic Falsifier Posture & Mandatory FDR:** Both PWA chat and `./p4lottery mcp` are hard-coded to never claim higher single-ticket win probability ($1/\binom{N}{k}$ invariant), optimize only anti-crowd parimutuel EV, play-style hygiene, and covering-wheel coverage, and attach Benjamini-Hochberg FDR $q$-values to every pair/flow finding.
- **Locked Dashboard Scope & Single New Route:** The structural slice set is locked (cycles, hot/cold, parity, primes, Fibonacci, multiples of 3, 2D grid frame/center when defined, row/line flow, conditional pair $P(j \mid i)$ + FDR). Net-new structural slices fold into the existing Story 7.2/7.3 Dashboard (`/<locale>/<game>/`); only the Longitudinal Cycle & Row-Segmented Flow Matrix and Interactive Hypothesis Chat Workbench live on `/<locale>/<game>/flow`, which inherits SSG pre-rendering, 5-locale routing, offline cache, and Worker progress/cancellation from `../../../spec-lottery-analytics-web-app/SPEC.md`.
- **Universal `DrawRules` Scaling & Visual Compliance:** Flow bands derive dynamically from `DrawRules` (2D grid rows if defined, else 10-ball decades; bonus pool in a separate collapsible tray), bound rendered draw depth (`10/20/30` default + adaptive-cap paginated Active Cycle: `30` draws/page for $N > 40$, `60` draws/page for $N \le 40$), collapse to tap-to-expand sparkbars below `768px`, and use only `DESIGN.md`'s 3-step archival ramp with colorblind-safe state markers (`●`, `◎`, `○`)—never rainbow tables.
- **Single Canonical Tool Contract & Compiled Widget Reuse:** One canonical JSON tool contract (`flow_tools.v1.json`) governs both the `web/` Worker and Python `./p4lottery mcp` (parity-tested like `DrawRulesV1`), and interactive SVG widgets are compiled once in `web/` for both inline PWA chat rendering and static HTML MCP UI App resources (see `flow-tool-contract-and-runtime.md`).
- **Static PWA Browser-AI & Session-Memory-Only Key Handling:** The GitHub Pages PWA remains 100% static with no backend server; Phase 1 BYOK is restricted to OpenRouter, OpenAI, Anthropic (direct CORS), and Google Gemini with strictly session-memory-only key handling (`localStorage` persistence forbidden), and Chrome Built-in AI (`LanguageModel`) is strictly degraded to read-only plain-text Q&A over pre-computed summary JSON (see `flow-tool-contract-and-runtime.md`).
- **Phased Delivery, Canonical CLI & Zero-PII Policy:** Phase 1 delivers the Dashboard structural slices and PWA `/<locale>/<game>/flow`; Phase 2 delivers `./p4lottery mcp` inside the single canonical `./p4lottery` CLI (no standalone CLI binaries). All tracked files and exported chat/flow artifacts must pass Zero-PII checks (`scripts/check_no_pii.py`).

## Non-goals

- **Predictive Anomaly Hunting or Win-Odds Claims:** Neither the dashboard nor any chat/MCP host will claim a predictive edge or higher single-ticket win probability over fair IID draws.
- **Standalone "Video Features" Dashboard:** No separate dashboard duplicating Story 7.2/7.3 Dashboard metrics (frequency, delay Z-scores, 2D heatmap, co-occurrence, wheels).
- **Unbounded Full-Pool Cycle Grids & Rainbow Color Tables:** Full unpaginated cycle matrices across large pools (2,400–4,800+ cells) and rainbow/non-colorblind color encodings are explicitly excluded.
- **In-PWA MCP Server, Persisted API Keys, or Chrome Nano Tool-Calling:** Hosting an MCP server inside the static GitHub Pages PWA, persisting BYOK API keys to `localStorage`/IndexedDB, or using Chrome Built-in AI (Gemini Nano) as a multi-step tool-calling agent is out of scope.

## Success signal

- A user opens `/<locale>/<game>/` to inspect locked structural slices and FDR-corrected conditional pairs, navigates to `/<locale>/<game>/flow` on desktop or mobile (`< 768px`) across Mega-Sena, Lotofácil, and Powerball to explore banded draw-by-draw flow with adaptive Active Cycle pagination and colorblind-safe markers, and uses the Hypothesis Chat Workbench (session-memory BYOK tool-calling with inline SVG widgets or Chrome Built-in AI read-only Q&A) to falsify a pattern claim and refine an anti-crowd or covering-wheel ticket—with Phase 2 reproducing the exact same tool outputs and HTML widgets over `./p4lottery mcp` and passing Python-vs-TypeScript parity CI.
