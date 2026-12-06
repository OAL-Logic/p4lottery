# BMAD.md — BMAD Customization Register

This file lists every change that this repository makes to the BMAD method and to `bmad-loop`.
Read it before you change a BMAD file. Update it in the same commit when you add, move or remove a customization.

`AGENTS.md` holds agent rules. `BMAD.md` holds the register of BMAD adaptations. Agents and people find it by this fixed name at the repository root.

## Rules

1. Never edit installed skill directories or the installer-owned `_bmad/config.toml`. The installer overwrites them.
2. Put team overrides in committed files under `_bmad/custom/`. Put personal overrides in `*.user.toml` files. Git ignores those.
3. Put machine-specific values in git-ignored files. Examples: model IDs, local paths, quotas, tokens.
4. Never write PII in these files. See `docs/agents/pii-policy.md`.
5. Add one row to the register below for each new customization.

## Register

| Surface | Path | Tracked | Purpose |
|---|---|---|---|
| Team config overrides | `_bmad/custom/config.toml` | yes | Central settings that apply to every developer |
| Personal config overrides | `_bmad/custom/config.user.toml` | no | Personal central settings |
| Per-skill override | `_bmad/custom/<skill>.toml` | yes | Behavior of one skill. Example: `bmad-retrospective.toml` sets the UTC timestamp policy |
| Personal per-skill override | `_bmad/custom/<skill>.user.toml` | no | Personal behavior of one skill |
| Agent skills | `.agents/skills/<skill>/` | yes | BMAD and `bmad-loop` skills that agents load |
| Loop policy | `.bmad-loop/policy.toml` | no | Limits, gates and per-stage adapters for `bmad-loop` |
| Loop router config | `.bmad-loop/router.local.toml` | no | Your tiers for the dev-model router |
| Loop router example | `scripts/bmad_loop_router.example.toml` | yes | Template for the router config |
| Loop router script | `scripts/bmad_loop_router.py` | yes | Chooses the dev model for each ticket |
| Ticket tree | `_bmad-output/initiative-lottery-engine/tickets/` | yes | Epics and stories that `bmad-loop` runs |

Use the `bmad-customize` skill to author the `_bmad/custom/` files. Use `bmad-toolsmith` to build a new skill.

## Local patches to BMAD scripts

A BMAD reinstall can revert a patch to an installed script. Record each patch here and check it after an update.

| Script | Patch | Check after reinstall |
|---|---|---|
| Sprint-planning and retrospective scripts under `_bmad/` | Write `last_updated` as an ISO UTC timestamp | Run the script and read the `last_updated` field |

## bmad-loop dev-model router

`scripts/bmad_loop_router.py` chooses the dev model for each ticket. `bmad-loop` reads only one fixed `[adapter.dev]` table. The router rewrites that table for one run and restores the file afterwards.

### Requirements

- `bmad-loop` is installed. Run `bmad-loop adapters` to list the adapters.
- `[stories] source = "tickets"` is set in `.bmad-loop/policy.toml`.
- The git worktree is clean. `bmad-loop` refuses to start on a dirty tree.

### Set up

```bash
cp scripts/bmad_loop_router.example.toml .bmad-loop/router.local.toml
# Edit the copy: tiers, thresholds, keywords, adapter flags.
python3 scripts/bmad_loop_router.py --dry-run --max 5
```

### Run

```bash
python3 scripts/bmad_loop_router.py --max 3 --epic 10
python3 scripts/bmad_loop_router.py --force 11.2=3
python3 scripts/bmad_loop_router.py --config path/to/other.toml
```

| Flag | Meaning |
|---|---|
| `--dry-run` | Print the plan. Change nothing. |
| `--max N` | Run at most N tickets. The default is 1. |
| `--epic N` | Use only tickets of epic N. |
| `--force REF=TIER` | Use tier index TIER for ticket REF. |
| `--config PATH` | Use this config file. |

Config lookup order: `--config`, `.bmad-loop/router.local.toml`, then the example file.

### How the router scores a ticket

The score is a heuristic. Nobody has validated it against real outcomes.

1. Risk: points for the ticket `risk` value.
2. Length: one point for each word-count breakpoint that the title, description and verify text reach.
3. Links: one point for each covered requirement and each dependency after the first.
4. Keywords: hard words add points. Easy words subtract points. Both have caps.
5. Tier: the first `thresholds[i]` at or above the score selects tier `i`.

### Config file

| Table | Content |
|---|---|
| `[settings]` | Thresholds, risk points, length breakpoints, keyword caps |
| `[adapters.<name>]` | How to pass flags to one harness: `base_args`, `effort_args`, `effort_key`, `settings_args` |
| `[[tiers]]` | Tiers from cheapest to strongest: `name`, `adapter`, `model`, `effort`, `settings`, `options` |
| `[keywords.hard]`, `[keywords.easy]` | Words and their points |

The number of tiers must be the number of thresholds plus one. The router stops with an error when a tier sets `effort` for an adapter that has no `effort_args` or `effort_key`.

### Add a harness

1. Run `bmad-loop adapters` and confirm that the adapter exists. For a new harness, add `.bmad-loop/profiles/<name>.toml`.
2. Add an `[adapters.<name>]` table. Copy the permission flags from the harness profile into `base_args`.
3. Add one or more `[[tiers]]` that use the adapter.
4. Run the router with `--dry-run`.

### Self-evaluation

The router records one line per ticket in `.bmad-loop/router-history.local.jsonl`. Git ignores this file. Each line holds the score, the tier, the outcome, retries, review cycles, failed verify commands, weighted tokens and seconds.

```bash
python3 scripts/bmad_loop_router.py --backfill   # import past runs (score and effort unknown)
python3 scripts/bmad_loop_router.py --report     # outcome statistics per tier
python3 scripts/bmad_loop_router.py --suggest    # hints for the thresholds
python3 scripts/bmad_loop_router.py --adaptive --max 3
```

- `--adaptive` (or `[adaptive] enabled = true`) raises a ticket by one tier when the recent rework rate of its tier reaches `max_rework_rate`. It never lowers a tier.
- `--suggest` only prints hints. It never edits the config.
- A backfilled record matches a tier only when one tier uses that adapter and model. Effort is not in the journal.
- Runs that are still active are not imported.

Known limits of the signal:

- Each tier gets different tickets, so tier rates are confounded by ticket difficulty.
- Small samples give noisy rates. The router reports `n` and ignores tiers below `min_samples`.
- In the current runs the separate review session is skipped (`review-skipped`, `review: quick`). Rework therefore reflects retries and failed verify commands, not review findings.

### Usage limits

The router can keep runs inside the quota of each harness. Add `[[limits]]` tables to the router config. See the example file.

```bash
python3 scripts/bmad_loop_router.py --usage      # usage against each limit
python3 scripts/bmad_loop_router.py --dry-run    # plan, with limits applied
python3 scripts/bmad_loop_router.py --no-limits  # ignore limits for one run
```

- The router sums the weighted tokens of every finished `bmad-loop` session in `.bmad-loop/runs`. It does this per adapter and model, over a rolling window (`5h`, `7d`).
- Before each ticket it checks the chosen tier. A blocked tier gives way to the nearest free tier. The search goes `prefer` first. The other direction needs `allow_cheaper = true`.
- When all tiers are blocked, `when_all_blocked` selects `stop` (exit code 4) or `wait`. With `wait`, the router sleeps until a tier frees up, up to `max_wait_hours`.
- A forced tier (`--force`) ignores the limits.
- A run that a harness usage limit paused makes that adapter and model blocked until the reset time.

### Real quota probes

A probe reads the remaining quota from the harness itself. It sees all use of the account, which `[[limits]]` cannot.

| Probe type | Source | Status |
|---|---|---|
| `agy-usage` | `agy usage --json` | Verified on a real account |
| `claude-statusline-cache` | `rate_limits` in the status line input, cached by `scripts/claude_statusline_usage.py` | Tested with synthetic input. Needs a Pro or Max plan |
| `codex-sessions` | `rate_limits` in `~/.codex/sessions/**/rollout-*.jsonl` | Tested with a synthetic file only |

- A tier is blocked when the remaining fraction is below `[probe_policy]` `min_remaining_5h` or `min_remaining_7d`. The blocked tier gives way to a free tier, as with `[[limits]]`.
- A missing, stale or failed probe means "unknown". The router never blocks on unknown. A failed probe prints one line and the router goes on.
- `--usage` prints every probe bucket.
- No probe reads a stored login token or calls a private endpoint.
- `agy-usage` runs the `agy` command, which contacts the vendor's account service. It is off unless you enable it, and the router calls it at most once per `min_interval_s` (default 1800, never below 300). The other two probes only read files that the harness writes.
- Reports say Antigravity enforces its terms with account actions. They also say that running the unmodified `agy` CLI is allowed, and that using its login token outside the official runtime is not. These are secondary sources. Read the current official terms. If you are unsure, leave the probe off and use `[[limits]]`, which make no call.
- To feed the Claude probe, set `statusLine` in your own Claude Code settings to `python3 scripts/claude_statusline_usage.py`. Add it to the `--settings` file of the dev tier for sessions that `bmad-loop` starts. The repo does not edit your settings.

### Use quota before it resets (burn)

Quota that is unused when its window resets is lost. With `[burn] enabled = true`, the router spends it:

- **Upgrade:** when a reset is near (`hours_before_reset_5h`, `hours_before_reset_7d`) and every quota bucket of the tier has at least `min_remaining` left, the tier runs its stronger variant. The variant comes from `burn_effort` (same model, higher effort), `burn_model` (another model id) or `burn_tier` (another tier by name). The ticket must score at least `min_score`, so trivial work keeps its normal tier.
- **Reorder:** with `reorder = true`, the router starts the hardest ready ticket that can use the burning quota first. All ready tickets have their dependencies met, so only the order inside the ready set changes.
- **Needs a reset time:** a probe gives the reset time and the remaining fraction. Without a probe, add `resets_at = "2026-12-06T22:00"` (local time) to a `[[limits]]` entry that has a `budget_tokens`. The window then becomes fixed: usage counts only since the last reset, and the window repeats every `window`. A limit without `resets_at` never triggers a burn.
- **Dry run:** `--dry-run` prints the probe buckets first, then the plan with burns and reorders applied.
- **Records:** a burned ticket is recorded under the variant name, for example `neon-high+burn`.

### Antigravity effort

`agy` takes effort in the model id (`gemini-4-neon-high`) or as a flag (`--model gemini-4-neon --effort high`). A tier uses one way. `agy` rejects both together: tested `--model gemini-4-hydrogen-low --effort high` fails with a conflict, and `--model gemini-4-hydrogen --effort low` works. `model_effort_suffixes` in `[adapters.antigravity]` makes the router stop with a clear error when a tier mixes them. Flag style was tested with `agy -p`, not yet in a full `bmad-loop` run.

Known limits:

- A budget is your own estimate. Providers do not publish exact token quotas.
- Only usage that `bmad-loop` journals counts. Interactive chats and other tools on the same quota are invisible.
- The check uses the mean cost of the tier's recent tickets. One expensive ticket can still pass the limit.
- The reset-time format of a paused run is not verified. Test it on the first real limit pause.

### Limits

- The router changes only the dev stage. Review, triage and retro keep their own tables.
- The router does not work with sprint-status or stories mode.
- The router does not retry a failed ticket on a stronger model. It stops on a failure or a stop request.
- `bmad-loop` does not mark a ticket as taken until it is built. A second run with no story filter, such as a resumed run, can pick the same ticket as a running run. This happened with ticket 10.3.
- The router refuses to start while another `bmad-loop` run of the project is live (exit code 5). It also refuses to start while another router is live. `--allow-concurrent` skips the run check.
- Resume or start other runs with `--story` or `--epic` while the router works, or stop the router first.
