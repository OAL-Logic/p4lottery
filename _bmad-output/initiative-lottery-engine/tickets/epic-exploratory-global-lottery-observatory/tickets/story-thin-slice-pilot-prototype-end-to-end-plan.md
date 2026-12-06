---
ticket: 1
status: done
type: feature
---

# Thin-Slice Pilot Prototype: End-to-End Observatory CLI/TUI Flow

The v6 build record is missing. Status `done` comes from `sprint-status.yaml` (key `14-1-thin-slice-pilot-prototype-end-to-end-observatory-cli-tui-fl`).


## Criteria from epics.md

As a Strategic Gambler testing the Observatory concept,
I want a working interactive `./p4lottery` CLI/TUI prototype exercising 3-Altitude Patchbay, Ticket X-Ray, Spaghetti Comparison, Blind Taste Test, Streak Cool-Down A/B variants, and offline CSV correlation,
So that the 6-participant pilot protocol can validate core UX assumptions before Wave 1 polish (`CAP-1`–`CAP-8`; **landed in `126db41`**).

**Acceptance Criteria:**
- **Given** `./p4lottery` CLI/TUI with `br/mega-sena`, `br/lotofacil`, and `us/powerball`
- **When** a pilot user walks through Ritual, Explorer, and Lab flows offline
- **Then** Ritual generates rule-valid tickets in one step with zero Lab clutter, Explorer/Lab render Ticket X-Ray, Spaghetti Comparison vs. Pure Random, Blind Taste Test reveal, Streak Cool-Down Variant A/B, and stubbed offline CSV correlation with `NO_COLOR`/`--plain` fallback and zero PII.
