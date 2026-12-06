---
tracker_id: ""
type: epic
title: "Hypergeometric Odds/Tax Calculators, Offline Paper-Trade Vault & A4 Printable Slips"
parent: initiative-lottery-engine
covers: ["R35", "R36", "R37", "R39"]
sources: []
companions: []
after: []
refined: true
risk: low
status: done
---

# Hypergeometric Odds/Tax Calculators, Offline Paper-Trade Vault & A4 Printable Slips

## Description

Hypergeometric Odds/Tax Calculators, Offline Paper-Trade Vault & A4 Printable Slips

## Outcome

Players see exact odds and tax for each pick size, keep paper trades offline, and print plain-paper bet slips.

## Requirements

- R1 (parent R35): The web app shall render exact hypergeometric odds and localized costs for each pick size, with formula explainers and a tax calculator.
- R2 (parent R36): The web app shall store paper-trading ticket packs and syndicate split sheets that use non-PII seat aliases only.
- R3 (parent R37): The web app shall generate ink-efficient A4/Letter cut-out bet slips for print with exact grid marks and game metadata.
- R4 (parent R39): The web app shall operate cached games and tools fully offline, with portable PII-free Vault backup export and import.

## Done when

- Every story of this epic is done.
- Odds match the Python golden master within 1e-9.
- A Vault export and import round-trip carries no PII.
- The cached app works offline.
- `python3 scripts/check_no_pii.py` exits 0.

## Boundaries

- Money handling, accounts, ads and operator links are out of scope.

## References

- parent - _bmad-output/initiative-lottery-engine/initiative-lottery-engine.md

## Notes

- Decision: Migrated from v6 `epics.md` Epic 9 on 2026-12-06.
- Decision: 2026-12-06 Refined with the user (Sofia). Parent lines and existing specs settle the scope, so no epic PRD is needed. Story 9.4 traces to no requirement. It is the epic's closing end-to-end, WCAG and compliance check.
