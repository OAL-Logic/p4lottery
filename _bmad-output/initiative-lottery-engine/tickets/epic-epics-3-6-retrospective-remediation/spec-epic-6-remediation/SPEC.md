---
id: SPEC-epic-6-remediation
status: consolidated-into-epic-12
consolidated_into: ../../../archive-v6/epics.md#epic-12-epics-36-retrospective-remediation
companions:
  - remediation-scope.md
  - ../../../archive-v6/epic-6-context.md
  - ../../project-context.md
sources:
  - ../../epic-global-lottery-observatory-shell-multi-language/epic-global-lottery-observatory-shell-multi-language-retrospective.md
---

> **Consolidated into Epic 12 (`2026-12-05`, SCP-2026-12-05).** **Epic 12** (`Stories 12.5` and `12.6` in `_bmad-output/initiative-lottery-engine/archive-v6/epics.md` and `sprint-status.yaml`) is the sole active tracking and scheduling unit for these fixes. This SPEC and `remediation-scope.md` remain as technical reference companions. Note: the four obsolete v10 `6-1..6-4` stubs mentioned in `CAP-5` were already removed in commit `e5f0da5`.

# Epic 6 Web PWA Remediation & Hardening

## Why

Epic 6 delivered the 56-route Web Observatory PWA with `accepted-with-open-items`, but its retrospective surfaced five cross-story defects that degrade reliability, user trust, and agent velocity heading into Epics 7–9: a fail-open data-branch lookup in the Pages workflow, silent overwrite of older explicit user draw imports on reload, 121 untranslated keys across four launch locales, an unguarded UI-to-engine layering boundary, and drifted planning docs alongside obsolete v10 stubs. Closing this bounded remediation batch now locks the Epic 6 foundation before Epic 8 builds on it.

## Capabilities

- **CAP-1**
  - **intent:** The GitHub Pages build workflow resolves only the exact `data` branch and fails loudly on transient remote lookup errors instead of silently deploying stale bundled snapshots.
  - **success:** Remote lookup matches `refs/heads/data` exclusively, falls back to bundled snapshots only when the branch is absent (exit code `2`), fails the build job on any other non-zero exit code, and carries no redundant workflow path filters.
- **CAP-2**
  - **intent:** Users who explicitly import a custom CSV or JSON draw archive keep that dataset active across reloads regardless of contest ID, and can explicitly return to the official archive from Settings.
  - **success:** Importing a draw file with a lower (or higher) `lastContestId` than the bundled snapshot survives reloads without silent overwrite; Settings displays an active-import indicator and a "Reset to official archive" control that restores official draws and invalidates cached analyses; UTF-8 BOM-prefixed JSON files parse cleanly.
- **CAP-3**
  - **intent:** Users in all five launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`) see localized text across every Observatory view and control, and CI blocks untranslated keys from merging.
  - **success:** Every non-English locale bundle matches `en-US` with zero missing keys (closing all 121 existing gaps plus new Settings reset strings), identical interpolation placeholders, and no hype copy, enforced by automated full-key parity tests.
- **CAP-4**
  - **intent:** Automated verification blocks any runtime dependency from UI modules to the compute engine and prevents engine code from leaking into the initial UI entry bundle.
  - **success:** Verification fails if any UI module introduces a non-type import of the compute engine or if the main client entry bundle contains engine symbols, while both `/` and `/p4lottery/` 56-route builds remain green.
- **CAP-5**
  - **intent:** Planning architecture/contract documents and implementation artifacts accurately reflect the shipped Epic 6 Web PWA contracts without conflicting legacy stubs.
  - **success:** Architecture and contract planning docs carry a reconciliation header and match shipped Epic 6 contracts (56 routes with `?view=`, `web/scripts/`, 6 Dexie stores, `draws[].pools[][]`, `latestContestId >= 0` for empty bundled snapshots); the four obsolete v10 `6-1..6-4` stubs are removed; existing Story 6.4 spec references remain valid.

## Constraints

- Preserve Epic 6's `accepted-with-open-items` verdict and existing Web PWA invariants: zero new npm dependencies, TypeScript 5.x strict mode, Vitest 4.x, 56-route SSG at `/` and `/p4lottery/`, CSS Logical Properties, zero external font CDNs, and `python3 scripts/check_no_pii.py` passing.
- Do not change the Dexie schema version or 6-store list (`games`, `presets`, `analyses`, `settings`, `cache`, `metadata`).
- Never silently overwrite an active `source === 'import'` dataset on reload, even when a newer official snapshot is available.
- Keep `spec-6-4-build-time-50-route-ssg-and-github-pages-ci.md`'s existing filename intact so git history and retrospective links stay valid.
- Retire completed Epic 6 retrospective action items in `sprint-status.yaml` exclusively via `sprint_status.py update --set-action-status` (never hand-edit `sprint-status.yaml`).
- For Epics 7–9 `bmad-loop` runs: split specs that combine CI/data scripts with UI/storage facades to avoid `warnings: [oversized]`, and run any `followup_review_recommended: true` pass immediately after `bmad-loop confirm` before starting the next epic.

## Non-goals

- Resolving deferred low-severity items `DW-15` (exporter override cross-checks), `DW-16` (per-row localized error codes), `DW-18` (duplicate contest-id deduplication), or `DW-19` (separating `fetchDraws` vs `acceptSnapshot` error handling).
- Adding a live browser Playwright E2E harness for `web/` (scheduled in Epic 9 Story 9.4).
- Promoting Caixa or EuroMillions feeds to `lock: true` or populating the four empty bundled BR snapshots (`br/dia-de-sorte`, `br/dupla-sena`, `br/lotomania`, `br/mais-milionaria`).
- Reopening Epic 6's retrospective verdict to `rejected` or implementing Epic 7 Story 7.4.

## Success signal

- All five capabilities pass automated verification (`tsc --noEmit`, `vitest run` with full 5-locale key parity, `pytest tests/test_web_export_draw_rules.py`, dual 56-route SSG builds with `verify-dist`, and `check_no_pii.py`), the four obsolete v10 stubs are gone, planning docs match as-built Epic 6 contracts, and the corresponding Epic 6 action items in `sprint-status.yaml` are transitioned to `done` via `sprint_status.py`.
