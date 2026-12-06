---
id: 5
type: story
title: "Web PWA Pages Sync Guard, User Import Preservation, i18n Parity & Boundary Check"
parent: epic-epics-3-6-retrospective-remediation
covers: [R9, R10, R11]
okrs: []
invariants: []
context: [".github/workflows/web-pages.yml", ".github/workflows/web-data-sync.yml", "web/src/storage/index.ts", "web/src/storage/importers.ts", "web/src/ui/GameContext.tsx", "web/src/ui/views/Settings.tsx", "web/src/i18n/locales/en-US.json", "web/src/i18n/locales/pt-BR.json", "web/src/i18n/locales/es.json", "web/src/i18n/locales/fr.json", "web/src/i18n/locales/de.json", "web/scripts/verify-dist.mjs", "web/tests/site.test.tsx", "web/tests/storage.test.ts"]
after: []
refined: true
hitl: false
risk: medium
---

<!-- Refined Story: source is the Epic 6 remediation spec, capabilities CAP-1 to CAP-4 (companion `remediation-scope.md`). Requirement IDs cite epic R9, R10 and R11. -->

# Web PWA Pages Sync Guard, User Import Preservation, i18n Parity & Boundary Check

## Description

The Pages workflow can publish when the `data` branch check fails for another reason than "missing". An explicit user CSV or JSON import can be replaced by the official snapshot at reload. Four locales lack 121 keys, and the build does not check that the UI avoids the compute engine. This story closes the four gaps.

## Requirements

- **R9-a — Branch pin:** WHEN the Pages workflow checks the `data` branch, it shall ask for `refs/heads/data` with `git ls-remote --exit-code`.
- **R9-b — Fetch on 0:** WHEN the check returns 0, the workflow shall fetch the data.
- **R9-g — Fallback on 2:** WHEN the check returns 2, the workflow shall use the bundled snapshot.
- **R9-h — Fail otherwise:** WHEN the check returns another code, the workflow shall fail.
- **R9-c — Path filter:** The workflow shall not list `web/scripts/export-draw-rules.py`, which `web/**` already covers.
- **R11-a — Sticky import:** WHEN the stored snapshot source is `import`, the app shall keep it at reload, whatever the official snapshot holds.
- **R11-b — Indicator:** WHILE an import is active, the Settings view shall show an active-import indicator.
- **R11-c — Reset:** WHEN the user presses "Reset to official archive", the app shall delete the import and load the official snapshot.
- **R11-d — Cache:** WHEN the app resets to the official archive, it shall invalidate the cached analyses.
- **R11-e — BOM:** IF a JSON import starts with a byte order mark, THEN the parser shall strip it.
- **R10-a — Key parity:** The five locale files shall hold identical key sets, with no missing and no orphan key.
- **R10-b — Placeholders:** The five locale files shall hold identical `{{placeholder}}` sets for each key.
- **R10-c — Boundary:** WHEN `verify-dist.mjs` runs, it shall fail if the main client entry bundle holds a compute-engine symbol.
- **R10-d — Source scan:** WHEN `site.test.tsx` runs, it shall fail on any non-type import from the UI layer to the engine layer, including dynamic `import()`.

## Invariants & Boundaries

- Must not change: the 56 pre-rendered routes and the `?view=` routing.
- Must not store PII. An import holds draw data only.
- Must not assume a game. Test the import and reset with `br/mega-sena`, `br/lotofacil` and `us/powerball` snapshots.
- Must not add hype copy to any locale (the site test already checks it).

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| R9-a, R9-b, R9-c | the workflow file | pinned ref; three exit paths; filter removed | Static assertion in `site.test.tsx` |
| R11-a | stored import, newer official snapshot, reload | import kept | Unit test |
| R11-b, R11-c, R11-d | press reset | import deleted, official data shown, caches cleared | Unit and view test |
| R11-e | JSON with `﻿` start | parsed | Unit test |
| R10-a, R10-b | five locale files | zero missing, zero orphan, equal placeholders | `vitest` |
| R10-c | entry bundle after `npm run build` | no engine symbol; `executor-*.js` stays lazy | Build check |
| R10-d | a test file that imports the engine from the UI | the test fails | Negative test |

Verify: Run `cd web && npx tsc --noEmit -p tsconfig.json && npx vitest run && npm run build && npm run build:project-site`, then `python3 -m pytest tests/test_web_export_draw_rules.py -q`. All pass.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/epic-epics-3-6-retrospective-remediation.md, section Requirements
- evidence — _bmad-output/initiative-lottery-engine/tickets/epic-epics-3-6-retrospective-remediation/spec-epic-6-remediation/remediation-scope.md, rows CAP-1 to CAP-4

## Notes

- Risk: `medium`. The change deletes a stored user import on reset and touches the publish workflow. The router tier rises. The thorough review does not start.
- Assumption: The translations for 121 keys in four locales come from the builder. A native-speaker review is not part of this story. The same residual risk applies as in epic 10.
- Assumption: Locale files are in `web/src/i18n/locales/`. Epic 14 and epic 15 also add keys there. Merge conflicts in those files are likely across lanes. Keep both sides.
