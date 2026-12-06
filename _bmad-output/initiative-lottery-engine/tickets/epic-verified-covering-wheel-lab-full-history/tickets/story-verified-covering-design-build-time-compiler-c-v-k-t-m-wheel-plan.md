---
title: 'Verified covering design build-time compiler tests'
type: chore
ticket: '1'
created: '2026-12-06'
status: done
baseline_revision: '7c2fde176d05dbba60a2e4ac3129a1ca9bd51eeb'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context: []
warnings: []
deferred:
  - summary: >-
      Two component files for the same (v,k,t,m) with different b would both be emitted, giving duplicate tuples in index.json.
    evidence: |-
      ingestComponents pushes every valid file while `seen` is keyed on the tuple only. Pre-existing; no real records dir is available to show it occurs.
    location: >-
      web/scripts/build-covering-designs.mjs:ingestComponents
    severity: low
---

<intent-contract>

## Intent

**Traces:** R1

**Problem:** `web/scripts/build-covering-designs.mjs` already emits verified `CoveringDesignV1` tables (`index.json` + `k<k>.json`), but nothing tests the compiler itself: the `COVERING_RECORDS_DIR` ingest path (`mit-records`, `recordSize`, sha1 and invalid-component rejection), the 0-based/verified contract, determinism, and the size budget. The script also writes only to the fixed public dir, so it cannot be run against a fixture.

**Approach:** Add an optional `COVERING_OUT_DIR` override to the script (default unchanged) and a vitest file that runs the script as a subprocess against a temp output dir and a synthetic records dir. Fix the stale doc comment path (`derived/components`).

</intent-contract>

## Implementation Notes

- Files: `web/scripts/build-covering-designs.mjs` (`COVERING_OUT_DIR` override, doc comment path fix), `web/tests/covering-compiler.test.ts` (new).
- The compiler, its `k<k>.json` tables, loader, PWA caching and worker consumers pre-existed. The ticket's `<id>.json` wording maps to the existing per-`k` files; renaming would break the loader, the PWA cache pattern and the hash versioning.
- Verified against `br/mega-sena` (k=6), `us/powerball` primary pool (k=5) and `br/lotofacil` (k=15) tuples.

Oneshot: the compiler is already implemented and its output is committed and reproducible; this change closes the verification gap for R1 only. Python engine untouched.

## Verification

**Commands:**
- `cd web && npx vitest run tests/covering-compiler.test.ts tests/engine.test.ts` -- expected: all pass
- `cd web && node scripts/build-covering-designs.mjs && git status --short public` -- expected: no diff (deterministic)

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 6 findings — high 0, medium 0, low 5, false 1, maybe-false 0
- findings:
  - `[low]` `[patch]` determinism test also compared with shipped files, mixing two claims — split into two tests with distinct names.
  - `[low]` `[patch]` ingest test wrote output into the records fixture dir — compile outputs now go under `scratch/out/<name>`.
  - `[low]` `[patch]` `search_plain.tsv` and `derived.tsv` recordSize branches untested — fixture rows and assertions added. `v > 31` skip and duplicate-b tuples left untested.
  - `[low]` `[reject]` duplicate blocks not rejected by `verify()` on the ingest path — only bloats; coverage stays correct, and the fix adds a branch to pre-existing code.
  - `[false]` `[reject]` `<id>.json` naming mismatch — consumers (`loader.ts`, `pwa-caching.mjs`, engine tests) fix the `k<k>.json` layout; the ticket gives no other id scheme.
  - `[low]` `[reject]` size-budget test covers only shipped files — an ingested set cannot be measured without real records; the shipped bound is 68 KB against 1 GB.
  - Deferred (grouped from finding 3): duplicate-tuple ingest, see `deferred`.

## Auto Run Result

Status: built

- Summary: closed the verification gap for the existing covering-design compiler. It gains a `COVERING_OUT_DIR` override and a test suite for the 0-based verified contract, determinism, shipped-table freshness, size budget, MIT-records ingest, `recordSize` annotation and bad-component rejection.
- Files changed: `web/scripts/build-covering-designs.mjs` (output override, doc path fix), `web/tests/covering-compiler.test.ts` (new, 6 tests), this plan.
- Review: 3 patches applied (low), 1 deferred (low), 3 rejected with reasons above.
- Follow-up review recommendation: false.
- Verification: `npx vitest run tests/covering-compiler.test.ts tests/engine.test.ts tests/loader.test.ts tests/pwa.test.ts` passed; `tsc --noEmit` clean; rerunning the compiler leaves `public/` unchanged; `scripts/check_no_pii.py` passed.
- Residual risks: the MIT `data/*.tsv` column layouts are assumed by the script and the fixtures, not checked against real records.
