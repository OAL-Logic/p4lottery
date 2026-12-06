---
tracker_id: ""
type: epic
title: "CLI Internationalization & Multilingual Repository Documentation"
parent: initiative-lottery-engine
covers: ["R40", "R41"]
sources: []
companions: []
after: []
refined: true
risk: low
---

# CLI Internationalization & Multilingual Repository Documentation

## Description

Enable international users to operate the `./p4lottery` CLI in English, Portuguese (`pt_br`), Simplified Chinese (`zh_cn`), Spanish (`es`), French (`fr`), and German (`de`) via a global `--locale` / `P4_LOCALE` mechanism backed by parity-tested YAML catalogs, and provide a Simplified Chinese `README.zh-CN.md` with a GitHub-standard language switcher.

## Outcome

The `./p4lottery` CLI runs in six locales, and the repository has a Simplified Chinese README.

## Requirements

- R1 (parent R40): The CLI shall render its output in English, Portuguese, Simplified Chinese, Spanish, French or German, selected by `--locale` or `P4_LOCALE`.
- R2 (parent R41): The repository shall provide a Simplified Chinese README with a language switcher.

## Done when

- Every story of this epic is done.
- Every catalog has the same keys, and the parity test passes.
- `--locale` overrides `P4_LOCALE`.
- JSON output is identical in every locale.
- `README.md` and `README.zh-CN.md` link to each other.

## Boundaries

- Translation of documents other than `README.zh-CN.md` is out of scope.

## References

- parent - _bmad-output/initiative-lottery-engine/initiative-lottery-engine.md

## Notes

- Decision: Migrated from v6 `epics.md` Epic 10 on 2026-12-06.
- Source: Operator CLI internationalization & multilingual documentation scope (commit `44f828a`), grounded in `engine/i18n/` and `AGENTS.md` (Single Canonical CLI & Documentation Language Policy).
- Decision: 2026-12-06, user. Review depth: raise `risk` on selected tickets so the thorough review runs. Policy `thorough_review = "high-risk"` stays. Stories 10.1 and 10.2 ran with `review: quick` because all tickets were `risk: low`. Story 10.5 has `risk: medium` as the first application. Open question: the policy name suggests only `risk: high` triggers the thorough review. Check the 10.5 run journal. If it shows `review-not-recommended`, raise 10.5 to `high` or change the policy value. Raise `risk` on a new ticket when a bug would reach every CLI start or change stored data.
- Decision: 2026-12-06, user. Follow-ups from stories 10.1 and 10.2 became stories 10.5 and 10.6. The router quality signal is a standalone backlog story, outside this epic, because it is loop tooling.
- Decision: 2026-12-06 Refined with the user (Sofia). Parent lines and existing specs settle the scope, so no epic PRD is needed.
