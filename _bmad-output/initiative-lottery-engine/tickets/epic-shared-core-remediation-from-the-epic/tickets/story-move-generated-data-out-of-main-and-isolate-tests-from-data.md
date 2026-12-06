---
id: 5
type: story
title: "Move Generated Data Out of `main` and Isolate Tests from `data/`"
parent: epic-shared-core-remediation-from-the-epic
covers: []
okrs: []
invariants: []
context: [".gitignore", "data/registry.yaml", "data/pricing_and_multiple_bets.yaml", "tests/test_pii_blocklist.py", "scripts/check_no_pii.py"]
after: []
refined: true
hitl: false
risk: high
---

<!-- Refined Story: operator decision of 2026-12-05 (epic Notes). The story traces to no epic requirement. Requirement IDs are local (S5-). -->

# Move Generated Data Out of `main` and Isolate Tests from `data/`

## Description

`main` tracks generated datasets and personal runtime state under `data/` (about 300 draw files, inspection reports, `ticket_log.jsonl`, `daemon_state.json`, `lottery.db`). Loop runs and tests dirty the tree and can write personal state to tracked files. This story publishes datasets only through the orphan `data` branch, keeps runtime state local and makes tests use a temporary data directory.

## Requirements

- **S5-a — Index:** WHEN the story is done, `git ls-files data` shall list only source files: the registry and the pricing file.
- **S5-b — Local state ignored:** WHEN a command writes runtime state under `data/` (`ticket_log.jsonl`, `draw_log.jsonl`, `daemon_state.json`, `report_state.json`, `watchlist.json`, `lottery.db`), `git status` shall show no change.
- **S5-c — Data branch kept:** The orphan `data` branch shall hold the removed dataset files before the story removes them from `main`.
- **S5-d — History kept:** The story shall not rewrite history.
- **S5-e — Test isolation:** WHEN a test writes engine data, it shall write to a temporary directory and leave `data/` unchanged.
- **S5-f — Clean tree check:** WHEN the full test suite ends, `git status --porcelain` shall print nothing.
- **S5-g — Missing data:** IF a command lacks its dataset in the working tree, THEN it shall print how to fetch the `data` branch.
- **S5-h — Guardrail:** WHEN `scripts/check_no_pii.py` runs, it shall still scan the data paths that the PII blocklist test covers.

## Invariants & Boundaries

- Must not change: `data/registry.yaml` and `data/pricing_and_multiple_bets.yaml`. They are source and stay tracked.
- Must not change: the content of the `data` branch history.
- Must not delete a file from disk. `git rm --cached` removes it from the index only.
- Must not assume a game. The rule applies to every `data/<game>` path.

## Verification

| Case / ID | Input / Condition | Expected Observable Output | Check Method |
| --- | --- | --- | --- |
| S5-a | `git ls-files data` after the change | only the two source files and `.gitkeep` | Command check |
| S5-b | run `./p4lottery suggest` and the daemon once | `git status --porcelain` empty | Command check |
| S5-c | `git ls-tree origin/data` before the removal | holds every removed dataset path | Command check |
| S5-e, S5-f | full `pytest` run | `data/` unchanged, tree clean | Automated test |
| S5-g | remove `data/drawings`, run a backtest | message names the `data` branch | Negative test |
| S5-h | `pytest tests/test_pii_blocklist.py` | passes | Automated test |

Verify: Run the full test suite on a fresh clone of `main`. Then run `git status --porcelain`. It prints nothing.

## References

- parent — _bmad-output/initiative-lottery-engine/tickets/epic-shared-core-remediation-from-the-epic/epic-shared-core-remediation-from-the-epic.md, section Notes
- evidence — .gitignore (lines for `data/`), `git ls-tree origin/data`

## Notes

- Risk: `high`. The story changes what the repository tracks and touches personal runtime files. Check beyond the criteria: compare `git ls-files data` before and after, and confirm that every removed path exists on `origin/data`.
- Assumption: The files to remove from the index are `data/drawings/`, `data/inspections/`, `data/cache/`, the generated reports and HTML (`data/relatorio_*`, `data/*3d*.html`, `data/suggestion_*.md`, `data/maxwell_test_export.csv`) and the runtime state files listed in S5-b. The builder lists the exact paths in the plan and the user confirms them at pickup, because the split of "dataset" and "source" is an owner call.
- Assumption: No note on the `data` branch exists in `docs/agents/`. The builder adds a short one on how to fetch it (ASD-STE100 style) and adds its path to `context`.
- Assumption: `data/br_lotofacil.json`, `data/strategy_roster.json` and the solar and weather JSON files are generated caches. They leave the index with the rest.
