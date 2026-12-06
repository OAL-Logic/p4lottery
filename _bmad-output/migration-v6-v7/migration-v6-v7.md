---
type: migration
title: BMad method v6 to v7 migration plan (lottery-engine)
status: done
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

## Decisions recorded

- Approved by the user on 2026-12-06; epics 2, 7 and 14 migrated as `in-progress`.
- Two architecture documents merged: the v6 v11.1 document is now a companion of the web spine (`architecture-v11-1-prophet-synthesis.md`).
- The six v6 spec folders (SPEC.md + stories.yaml) already matched epics 12-15 and the web initiative. They were attached to those epics as sources and companions, not rendered into new epics.
- Retired v6 skills were removed (43). `bmad-loop` v6 flows that used them no longer run.
- Paths outside the store (`AGENTS.md`, `DESIGN.md`, `EXPERIENCE.md`, one research note) were rewritten at the user's request. `file:///` links were replaced by relative links.

## Verification (2026-12-06)

1. Files accounted for: `planning-artifacts/`, `specs/` and `implementation-artifacts/` are gone; every file is under the initiative, `archive-v6/`, or left in place (`party-mode/`, `forge/`, `test-artifacts/`, `project-context.md`, `design-thinking-2026-11-26.md`). PASS.
2. Document folders keep v6 names with a main file or router; `backlog/` and `archive/` exist with `.gitkeep`. PASS.
3. Dated versions all present; the two architecture versions were merged by user choice. PASS.
4. `tickets.py status` exit 0, 78 entries (32 done, 46 planned) matching sprint-status story counts. PASS.
5. 78 entries, 32 plans (31 records and one minimal plan for 14.1, whose record is missing); no epic story files. PASS.
6. All plans `done` with a build type; retrospectives sit in their epics. PASS.
7. Requirements chain: every epic cover is an initiative requirement, every entry cover is an epic requirement, 39 of 39 FR covered; `tickets.py trace` exit 0. PASS.
8. No pre-release `spec-<slug>.md` folder exists. The SPEC.md folders keep their CAP ids as companions, a deviation from rendering and archiving. N/A, disclosed.
9. Live paths resolve. Three already-dead v6 stub paths (`1-1-automated-briefing-engine`, `3-1-`, `4-1-`, `5-1-`) and prose mentions in the sprint-change-proposal are listed apart. PASS.
10. `active_initiative = "initiative-lottery-engine"` in `_bmad/custom/config.user.toml`; `core.output_folder` resolves to `_bmad-output`. PASS.
11. No module key points inside the renamed folder except `planning_artifacts` and `implementation_artifacts`, left alone by rule. PASS.
12. Store is in this repository only; `bmad` setup status is current. PASS.
13. Backup `.v6-v7-migration-backup-20261206-0216/` verified identical at creation; git-ignored and never committed. PASS.
14. This plan records answers, backup and results. PASS.
