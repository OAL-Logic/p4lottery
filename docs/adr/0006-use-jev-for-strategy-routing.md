# ADR-0006: Use TypeSafe AI (Jev) for Dynamic Strategy Routing

Date: 2026-09-21

## Status

Proposed (no `engine/` integration exists yet; only the standalone mock script `scripts/test_jev_routing.py` exists).

## Context

The lottery prediction engine includes statistical, machine learning, deep learning, and exploratory (`fun`-tier) strategies. The engine must route or combine approved strategies into an ensemble based on current diagnostic conditions. Relevant conditions include statistical stability, distribution drift, and clustering metrics.

Traditional LLMs can reason over these metrics, but they suffer from hallucinations, multi-second latency, and costly prompt generation. Because the strategy set is static, the router must map diagnostic metrics to a strict probability distribution over valid strategy identifiers.

## Decision

We propose **Jev** (a System One Model by TypeSafe AI) as an optional dynamic strategy router. No `engine/` integration exists today.

We select Jev for this proposal because it:
1. Replaces autoregressive string generation with **parallel sampling**, keeping response times under 500 ms.
2. Accepts **structured program state** (JSON) directly instead of casting numerical metrics into natural language.
3. Outputs **strict, typed probabilistic decisions** with calibrated confidence scores via RLCD (Reinforcement Learning for Calibrated Decisions).
4. Guarantees **zero type errors**, so the router never returns a strategy name outside the allowed enum.

### Governance and Offline Fallback

- **Production Tier Isolation (ADR-0005)**: The production routing enum must exclude esoteric and `fun`-tier strategies unless they pass [ADR-0005](./0005-fringe-crazy-theories-and-popperian-falsification.md) promotion criteria.
- **Offline / Timeout Fallback**: If the Jev API is unreachable, unconfigured, or exceeds its timeout budget, the engine falls back immediately to local calibrated ensemble weights.

## Architecture

We defined a prototype schema bridging `p4lottery scan` diagnostics to Jev's input format:

**Input State Schema (`DiagnosticState`)**:
Contains real-time diagnostic metrics including `fairness_p`, `stability`, `js_divergence`, and `regime` (`STABLE`, `DRIFT`, `SHIFT`).

**Output Decision Enum (`PredictionStrategy`)**:
A strict enum containing approved production strategies (`markov`, `bayesian`, `gradient_boost`, and other non-`fun` models).

**Proposed Execution Flow**:
1. The `scan` command runs the 6-layer diagnostic and compiles the `DiagnosticState` payload.
2. The engine sends the payload, `PredictionStrategy` enum, and routing instructions to Jev.
3. Jev returns a type-safe probability distribution over the allowed strategies (or the engine falls back to local calibrated weights on timeout or offline mode).
4. The engine builds a weighted ensemble from that distribution to generate candidate tickets.

We added a standalone prototype script with mocked API responses in `scripts/test_jev_routing.py`.

## Consequences

**Positive:**
- Strategy routing stays type-safe and calibrated without LLM string-parsing failures.
- Local fallback preserves offline operation and low latency when the external service is unavailable.
- ADR-0005 tier isolation prevents unverified esoteric strategies from entering production ensembles.

**Negative:**
- Adds an optional external dependency on TypeSafe AI's infrastructure when remote routing is enabled.
