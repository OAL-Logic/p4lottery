---
id: 1
type: story
title: "Redact PII in Strategy Suggestion Metadata & Stop Raw PII Transmission"
parent: epic-shared-core-remediation-from-the-epic
covers: [R5]
okrs: []
invariants: []
context: ["engine/strategies/__init__.py", "engine/api/models.py", "engine/api/main.py", "app/App.tsx", "tests/test_api_suggest_gap.py"]
after: []
refined: false
hitl: false
risk: high
---

<!-- Refined Story: source is the Epic 2 retrospective, finding F-03. Requirement IDs cite epic R5. Refinement stays open until the Open question below has an answer. -->

# Redact PII in Strategy Suggestion Metadata & Stop Raw PII Transmission

## Description

`BaseStrategy.suggest` copies every constructor attribute into `metadata["parameters"]`, including `full_name` and `birth_date`. The API returns that metadata and the mobile app shows it. This story redacts PII fields in one place and stops the app from sending raw PII when the hash is enough.

## Requirements

- **R5-a — Redaction:** WHEN `BaseStrategy.suggest` builds `metadata["parameters"]`, it shall replace each denylisted field value with `"[REDACTED PII]"`.
- **R5-b — One denylist:** The engine shall hold the PII field names in one constant, which `full_name` and `birth_date` belong to.
- **R5-c — Other fields kept:** WHEN a parameter is not on the denylist, `suggest` shall keep its value in `metadata["parameters"]`.
- **R5-d — API response:** WHEN a client posts `full_name` and `birth_date` to `POST /games/{slug}/suggest`, the response shall hold no raw value of either field.
- **R5-e — Other outputs:** WHEN a JSON or Markdown export prints suggestion metadata, it shall print the redacted values.
- **R5-f — Strategy result kept:** WHEN PII is redacted in metadata, `suggest` shall still compute tickets from the raw values.
- **R5-g — Client:** The app shall send no raw `full_name` or `birth_date`. See the Open question.

## Invariants & Boundaries

- Must not change: tickets for a fixed seed and fixed name and birth date. Only metadata changes.
- Must not change: the `[REDACTED PII]` token that `scripts/check_no_pii.py` and the reports already use.
- Must not assume a game. The denylist applies to every strategy and every game.
- Must not add real PII to a test. Use `JANE DOE` and `1990-01-01` (`AGENTS.md`, Privacy policy).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R5-a, R5-b | `NumerologyStrategy` with `JANE DOE`, `1990-01-01` | `metadata["parameters"]` holds `[REDACTED PII]` for both fields | Automated test |
| R5-c | strategy with a non-PII parameter such as `window` | value unchanged | Automated test |
| R5-d | API post for `br/mega-sena`, `br/lotofacil`, `us/powerball` | no raw name or date in the JSON body | API contract test |
| R5-e | `--export-md` and JSON export of a suggestion | redacted values only | Automated test |
| R5-f | same seed with and without redaction code | identical tickets | Automated test |

Verify: Post a suggestion with `JANE DOE` and `1990-01-01` to the local API. Search the response body for both values. Neither appears.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-shared-core-remediation-from-the-epic/epic-shared-core-remediation-from-the-epic.md, section Requirements
- evidence — _bmad-output/initiative-lottery-engine/tickets/epic-the-oracles-retina/epic-the-oracles-retina-retrospective.md, finding F-03
- policy — AGENTS.md, section Privacy & No-PII Policy

## Notes

- Risk: `high`. A leak here exposes personal data in every response and export. Check beyond the criteria: grep the full API response and a `--export-md` file for the test name and date.
- Open question: Which client behavior does the user want? The engine runs numerology and similar strategies from the raw name and birth date, so a hash alone cannot feed them. Option A: the app sends the hash only and hides the strategies that need raw values. Option B: the app keeps sending raw values to the local sidecar, and only the response is redacted. R5 says "on the local device". Product decision. Requirement R5-g stays open until the user answers.
- Assumption: The denylist holds `full_name` and `birth_date`. The builder adds other fields that `AGENTS.md` names (address, CPF, phone) only if a strategy exposes them as constructor attributes.
