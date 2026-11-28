# Flow Tool Contract, Dual-Host Runtime & Phased Delivery

> Companion to `SPEC.md` (`SPEC-pattern-flow-dashboard-and-chat`). Holds the dual-host tool contract, browser AI capability matrix, visual state encoding, and phased rollout rules.

## 1. Canonical Tool Contract (`flow_tools.v1.json`)

One canonical JSON schema (`flow_tools.v1.json`) defines tool names, input schemas, output schemas, and mandatory epistemic metadata across both runtimes:

- **Web PWA Host (`web/`):** Executed locally inside the client-side TypeScript Web Worker over the existing zero-dependency typed `postMessage` wrapper (cooperative cancellation + progress).
- **Local MCP Host (`./p4lottery mcp`):** Executed in Python inside the canonical `./p4lottery` CLI (`engine/`).
- **Parity Gate:** Golden-master CI tests verify that `web/` TypeScript Worker outputs and Python `./p4lottery mcp` outputs match within defined numerical tolerance (same pattern as `DrawRulesV1` parity CI).

Every pair-correlation or flow-anomaly tool response MUST include:
- `fdr_method: "benjamini-hochberg"` and per-finding `q_value` alongside raw `p_value`.
- `invariant_odds_note`: explicit single-ticket probability invariance ($1/\binom{N}{k}$).
- `optimization_scope`: restricted enum `["anti-crowd-ev", "play-style-hygiene", "covering-wheel"]` (never single-ticket win probability).

## 2. Single-Source Interactive Widget Compilation

- Interactive SVG widgets (row-segmented flow strips, conditional pair matrices, FDR falsification cards, anti-crowd/wheel comparison strips) are authored and compiled once in `web/`.
- **PWA Chat (Phase 1):** Rendered inline inside chat message turns from typed local Worker tool results.
- **MCP UI Apps (Phase 2):** The same compiled widget bundles are packaged as static HTML resources served by `./p4lottery mcp` to MCP UI App-capable desktop/CLI hosts.

## 3. Browser LLM Runtime Matrix (PWA `/<locale>/<game>/flow`)

| Runtime Mode | Key Handling & Network | Allowed Capabilities | Hard Restrictions |
| --- | --- | --- | --- |
| **BYOK (Primary)** | Allowlisted CORS-safe providers only (**OpenRouter**, **OpenAI**, **Anthropic direct CORS**, **Google Gemini**); key held strictly in **session memory only** (`localStorage`/IndexedDB persistence forbidden; never sent to any `p4lottery` server). | Full multi-step tool-calling against local Worker `flow_tools.v1.json` tools; inline compiled SVG widgets; iterative hypothesis testing and anti-crowd/wheel refinement. | Hard-coded system/tool guardrails block single-ticket win-odds claims; Zero-PII redaction on any exported transcript. |
| **Chrome Built-in AI (`LanguageModel`)** | On-device local browser model; zero API key required. | **Strictly degraded read-only plain-text Q&A** over pre-computed summary JSON of the active game and flow window. | Zero tool-calling, zero widget invocation, zero multi-step agent loops; clearly labeled as read-only summary Q&A. |
| **No AI Configured** | 100% offline / zero LLM calls. | Full Longitudinal Cycle & Row-Segmented Flow Matrix and Dashboard structural slices remain 100% interactive without chat. | Chat panel shows calm setup prompt (BYOK session key or Chrome Built-in AI availability status). |

## 4. Universal Flow Matrix Scaling & Visual Tokens

| Dimension | Rule |
| --- | --- |
| **Band Derivation** | Derived from `DrawRules`: 2D grid rows when `DrawRules` defines a 2D board layout (e.g., Lotofácil `5×5`, Mega-Sena `6×10`), otherwise 10-ball decades (`01–10`, `11–20`, …). |
| **Bonus Pool** | Rendered in a separate collapsible tray below the main pool bands (never interleaved into main grid rows). |
| **Draw Window** | Fixed default window selector (`10`, `20`, `30` draws) plus an **adaptive-cap paginated Active Cycle** toggle (`30` draws/page when $N > 40$, `60` draws/page when $N \le 40$) to prevent cell explosion on sparse games (e.g., Mega-Sena, Powerball, Lotomania). |
| **Responsive Mobile (`< 768px`)** | Bands collapse into compact tap-to-expand sparkbars showing band hit density, repeat count, and missing count. |
| **Palette & Markers** | Strictly `DESIGN.md` 3-step archival ramp (`heatmap-low`, `heatmap-mid`, `heatmap-high` / dark equivalents) + colorblind-safe state markers: `●` hit, `◎` $t-1$ consecutive repeat, `○` cycle-missing. Zero rainbow tables. |

## 5. Phased Delivery

- **Phase 1 (Web PWA):**
  - Fold structural slices (Primes, Fibonacci, Multiples of 3, conditional Grid Frame/Center, conditional pair $P(j \mid i)$ + Benjamini-Hochberg FDR) into existing Story 7.2/7.3 Dashboard (`/<locale>/<game>/`).
  - Ship `/<locale>/<game>/flow` with Universal Flow Matrix, `flow_tools.v1.json` Worker implementation, compiled inline SVG widgets, BYOK full tool-calling chat, and Chrome Built-in AI degraded read-only Q&A.
- **Phase 2 (Local CLI MCP Server):**
  - Ship `./p4lottery mcp` subcommand in `engine/` implementing `flow_tools.v1.json` in Python with golden-master parity CI against `web/`.
  - Bundle and serve the pre-compiled `web/` SVG widgets as static HTML MCP UI App resources.
