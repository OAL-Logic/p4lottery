---
type: story
title: "Router records an independent review quality signal"
context: ["scripts/bmad_loop_router.py", "BMAD.md"]
after: []
refined: true
hitl: false
risk: low
---

<!-- Refined Story: standalone backlog story, so requirement IDs are local REQ-xx. Refinement stays open until the user approves Requirements and Verification. -->

# Router records an independent review quality signal

## Description

The router's rework signal counts retries and failed verify commands only. It cannot see work that is wrong but passes its tests. This story adds a second signal: a thorough review on a sample of finished stories, with the findings count stored in the router history.

## Requirements

- **REQ-01 — Sample:** WHEN a developer runs the router sample command, the router shall select finished stories without a review record, up to a stated sample size.
- **REQ-02 — Findings record:** WHEN a thorough review of a sampled story ends, the router shall append one record with story key, findings count and severity counts to `.bmad-loop/router-history.local.jsonl`.
- **REQ-03 — Report:** WHEN a developer runs `--report`, the router shall show the findings rate beside the rework rate for each route.
- **REQ-04 — Suggest:** WHEN `--suggest` or `--adaptive` runs, the router shall treat a route with a high findings rate as a weaker route.
- **REQ-05 — No data:** IF a route has no review records, THEN the router shall show "no review data" and keep its current suggestion.
- **REQ-06 — Cost cap:** The sample command shall start no review above the sample size.
- **REQ-07 — No PII:** The history record shall hold story keys and counts only, with no review text.
- **REQ-08 — Register:** `BMAD.md` shall describe the sample command and the new record.

## Invariants & Boundaries

- Must not change: the existing history records and the retry and verify signals.
- Must not change: `.bmad-loop/policy.toml` and `.bmad-loop/router.local.toml`. They stay local and untouched by the tests.
- The router stays a helper script under `scripts/`. It is not a CLI and adds no entrypoint (`AGENTS.md`, Single Canonical CLI Policy).
- Must not change: `engine/`.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| REQ-01, REQ-06 | 10 finished stories, sample size 3 | 3 selected | Automated test |
| REQ-02, REQ-07 | one finished review with 2 findings | one record, counts only | Automated test |
| REQ-03 | history with review records | findings rate shown per route | Automated test |
| REQ-04 | route with a high findings rate | suggestion changes to a stronger route | Automated test |
| REQ-05 | route without records | "no review data"; suggestion unchanged | Negative test |

Verify: Run the sample command on a copy of the history. Then run `--report`. The report shows a findings rate for each sampled route.

## References

- doc — BMAD.md, router section
- evidence — .bmad-loop run journals: `review-not-recommended` and `review-skipped` for stories 10.1, 10.2 and the 9.x run

## Notes

- Decision: 2026-12-06, Sofia. This is a standalone backlog story. It is tooling for `bmad-loop`, so it does not fit the lottery epics. `bmad-loop` does NOT pick backlog stories. A person starts it with a fresh build chat.
- Assumption: The thorough review runs through the existing review skill, started by a person or by the sample command. Confirm the mechanism at pickup.
- Assumption: A sample of finished stories gives a trend, not a proof. With few stories the rate has a wide margin. The report should show the sample size beside each rate.
- Open question: Which sample size fits the token budget? A person sets the default at pickup.
