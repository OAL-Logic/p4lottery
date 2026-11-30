# Issue tracker: Local Markdown

Issues and specs (you may know a spec as a PRD) for this repo live as markdown files in `.scratch/`.

## Conventions

- One feature per directory: `.scratch/<feature-slug>/`
- The spec is `.scratch/<feature-slug>/spec.md`
- Implementation issues are one file per ticket at `.scratch/<feature-slug>/issues/<NN>-<slug>.md`, numbered from `01` — never a single combined tickets file
- Separate workflow state from triage labels near the top of each issue file:
  - `Status:` records workflow progress (`open` | `claimed` | `resolved`).
  - `Triage:` records the triage role from `triage-labels.md` (`needs-triage` | `needs-info` | `ready-for-agent` | `ready-for-human` | `wontfix`).
- Comments and conversation history append to the bottom of the file under a `## Comments` heading

## When a skill says "publish to the issue tracker"

Create a new file under `.scratch/<feature-slug>/` (creating the directory if needed).

## When a skill says "fetch the relevant ticket"

Read the file at the referenced path. The user will normally pass the path or the issue number directly.

## Wayfinding operations

Used by `/wayfinder`. The **map** is a file with one **child** file per ticket.

- **Map**: `.scratch/<effort>/map.md` — the Notes / Decisions-so-far / Fog body.
- **Child ticket**: `.scratch/<effort>/issues/NN-<slug>.md`, numbered from `01`, with the question in the body. A `Type:` line records the ticket type (`research`/`prototype`/`grilling`/`task`). `Status:` records workflow state (`open`/`claimed`/`resolved`), separate from `Triage:`.
- **Blocking**: a `Blocked by: NN, NN` line near the top. A ticket is unblocked when every ticket it lists has `Status: resolved`.
  - **Cycles**: If `Blocked by:` references form a cycle, treat every ticket in the cycle as blocked, stop the scan, and report the cycle to the user.
  - **Missing ticket IDs**: If `Blocked by:` names an ID with no matching file, treat that ticket as blocked and report the broken reference.
- **Frontier**: scan `.scratch/<effort>/issues/` for files that are `open`, unblocked, and unclaimed; first by number wins.
  - **Termination**: The frontier scan ends when no ticket is `open` and unblocked. This happens when all tickets are `resolved` (effort complete) or when every remaining `open` ticket is blocked (report the blocker or cycle and stop).
- **Claim**: set `Status: claimed` and save before any work.
- **Resolve**: append the answer under an `## Answer` heading, set `Status: resolved`, then append a context pointer (gist + link) to the map's Decisions-so-far in `map.md`.

## Promoting wayfinder artifacts to `docs/wayfinder/`

Keep active drafts and ephemeral feature issues in git-ignored `.scratch/<effort>/`. Promote a completed map, its closed tickets, and its decision records into tracked `docs/wayfinder/` (`<slug>-map.md`, `tickets/`, `decisions/`). Do this when an effort produces lasting product or architectural decisions for Git.
