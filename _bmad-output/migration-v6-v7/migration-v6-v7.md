---
type: migration
title: BMad method v6 to v7 migration plan (lottery-engine)
status: draft
created: 2026-12-06
---

# Plan

Branch: `chore/bmad-v7-migrate`. Backup: `.v6-v7-migration-backup-20261206-0216/` (`_bmad/` + `_bmad-output/`, verified identical, git-ignored, never committed).

## Answers

| Question | Answer |
|---|---|
| Source folders | planning: `_bmad-output/planning-artifacts` (58 files); implementation: `_bmad-output/implementation-artifacts` (44 files). Nothing elsewhere. |
| Workspace / separate repo | No. Store stays in this repository at `_bmad-output/`. |
| Stories in progress | epic-2, epic-7, epic-14 are `in-progress` in `sprint-status.yaml`. Default: finish in v6 first. **Decision needed at approval.** |
| Fold unstarted stories' files | Yes (default). 53 backlog keys have no build record to keep. |

## Inventory (summary)

- Epics in `epics.md`: 1-15 (95 epic/story headings). `sprint-status.yaml`: 56 done, 53 backlog, 3 epics in-progress, 6 retros, 38 open action items.
- Planning: `prd.md`, `architecture.md`, `architecture/{architecture-lottery-engine-2026-11-27, arch-lottery-observatory-2026-11-27, web-pwa-*.md}`, `ux-design-specification.md`, `ux-designs/ux-lottery-engine-2026-11-26/` (DESIGN.md, EXPERIENCE.md), `research/` (3), `epics.md`, readiness report, sprint-change-proposal, `spec-lottery-analytics-web-app.md`, `web-edition-handoff.md`.
- Implementation: 31 story/spec records (`N-M-slug.md`, `spec-N-M-slug.md`), 6 epic retros, 3 `epic-N-context.md`, `deferred-work.md`, legacy golden-master report, `sprint-status.yaml`.
- Elsewhere in output folder: `specs/` (6 spec folders with `.memlog.md`), `forge/` (2), `party-mode/`, `test-artifacts/`, `project-context.md`, `design-thinking-2026-11-26.md`.

## Moves (all `git mv`)

1. `planning-artifacts/` -> `initiative-lottery-engine/`, documents moved whole under it with v6 names kept, main file renamed to match its folder.
2. `epics.md` -> ticket tree: `initiative-lottery-engine/tickets/tickets.toml` (15 `[[epic]]`), one `epic-<slug>/` per epic with `tickets.toml` entries per story. Originals to `archive-v6/`.
3. Build records (done/in-progress stories) -> `story-<slug>-plan.md` in the epic's `tickets/`; unstarted ones folded into entries and archived.
4. `sprint-status.yaml` -> `archive-v6/`; 38 open action items -> initiative Notes `Action item:` lines.
5. Retros -> `epic-<slug>-retrospective.md`; `deferred-work.md` -> initiative folder.
6. `specs/spec-*/` with `.memlog.md` -> folded per "Pre-release spec folders" via `migrate_v6.py --fold-specs`.

## Left in place

`party-mode/`, `project-context.md`, `forge/`, `test-artifacts/` (TEA), `design-thinking-2026-11-26.md`, `legacy-v10-golden-master-report` (moves to initiative if referenced).

## Config

- `_bmad/custom/config.user.toml`: `active_initiative = "initiative-lottery-engine"`.
- `bmm/config.yaml` and other module YAML: left (still read by non-migrated skills: cis, tea, wds, bmb).
- No `core.output_folder` change.

## Known impact (not migrated by this plan)

- `bmad-loop` and v6 skills (`bmad-sprint-planning`, `bmad-create-story`, `bmad-dev-story`, `bmad-sprint-status`) read `sprint-status.yaml` / `epics.md`; they stop working against the moved layout. v7 replacements: `bmad-agent-po`, `bmad-build`.
- Project files referencing the old paths (AGENTS.md, DESIGN.md/EXPERIENCE.md pointers, `.agents/`, docs) are listed after the path search and left for you to update.
- `.hermes/skills/` appeared untracked from the `npx skills add` run; not part of this migration.

## Verification

All 14 checklist items of `migration-1.toml`, results recorded below after execution.
