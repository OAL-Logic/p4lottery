---
tracker_id: ""
type: epic
title: "Hypergeometric Odds/Tax Calculators, Offline Paper-Trade Vault & A4 Printable Slips"
parent: initiative-lottery-engine
covers: ["R35", "R36", "R37", "R39"]
sources: []
companions: []
after: []
refined: false
risk: low
---

# Hypergeometric Odds/Tax Calculators, Offline Paper-Trade Vault & A4 Printable Slips

## Description

Hypergeometric Odds/Tax Calculators, Offline Paper-Trade Vault & A4 Printable Slips

## Outcome

Hypergeometric Odds/Tax Calculators, Offline Paper-Trade Vault & A4 Printable Slips

## Requirements

- R1 (parent R35): Interactive Hypergeometric Odds/Cost Table & Tax Calculator: Render multi-pick (`minPick` to `maxPick`) exact `BigInt`/log-gamma hypergeometric odds and localized costs with expandable *"How it's calculated"* formula explainers, plus a Cash-vs-Annuity + Federal/State tax calculator.
- R2 (parent R36): Paper-Trading Ledger & Syndicate Split Sheet: Store virtual paper-traded ticket packs (auto-evaluated when new draws load) and multi-member syndicate share/prize split sheets using short non-PII seat aliases (e.g., `Seat 1`, `Member A`) with strict PII allowlist enforcement.
- R3 (parent R37): Plain-Paper A4 Cut-Out Printable Slips: Generate ink-efficient isolated `@media print` A4/Letter cut-out bet slips with exact grid marks, tabular numerals, and game/contest metadata.
- R4 (parent R39): Offline PWA & Portable Vault Backup: Operate cached games and tools 100% offline via tiered `vite-plugin-pwa@2.0.0` caching (`Precache` shell/fonts/rules, `NetworkFirst` draws, `CacheFirst` wheels) + Dexie 4 (6 stores + `Map` fallback + `navigator.storage?.persist?.()`), and export/import merge-default `VaultExportV1` JSON (with `BroadcastChannel` multi-tab sync) and PII-free compressed `#v1=` URL-hash ticket packs (`UrlPackPayloadV1`, `<= 4 KB` cap).

## Done when

- Every story of this epic is done.
- The goal above holds on the code (drafted by the migration; unconfirmed).

## Boundaries

- Stories of sibling epics are out of scope.

## References

- parent - _bmad-output/initiative-lottery-engine/initiative-lottery-engine.md

## Notes

- Decision: Migrated from v6 `epics.md` Epic 9 on 2026-12-06.
