# Lane map for epics 11 to 15

Date: 2026-12-06. Source: the `context:` lists of the refined stories (11.1–11.6, 12.1–12.6, 13.1–13.4, 14.1–14.14, 15.1–15.5).
Method: two epics overlap when stories of both list the same non-doc file. The router refuses a second lane on an overlapping epic (`--lane-add`).

## Shared files between epics

| File | Epic and stories | Epic and stories | Risk of conflict |
| --- | --- | --- | --- |
| `engine/cli/commands/observatory.py` | 13 (13.3) | 14 (14.6–14.10, 14.12–14.14) | High. Almost every 14 story edits it. |
| `engine/adapters/__init__.py` | 13 (13.1–13.3) | 14 (14.11, 14.14) | Medium. |
| `engine/adapters/registry.py` | 13 (13.1) | 14 (14.11) | Medium. |
| `engine/services/backtest.py` | 13 (13.4) | 14 (14.8, 14.12) | Medium. 14.8 reuses the corrected p-value of 13.4. |
| `engine/modules/cosmic.py` | 11 (11.3, 11.6) | 14 (14.13) | Low. 14.13 only reads it. |
| `data/registry.yaml` | 11 (11.5) | 14 (14.11) | Low. 14.11 only reads it. |
| `scripts/check_no_pii.py` | 11 (11.5) | 14 (14.7) | Low. 14.7 only runs it. |
| `gateway/telemetry_hub.go` and its test | 11 (11.2) | 12 (12.4) | High. Both edit it. |
| `web/src/ui/GameContext.tsx`, `web/src/storage/index.ts`, `web/tests/site.test.tsx`, `web/tests/storage.test.ts` | 12 (12.5) | 15 (15.3, 15.4) | High. Both edit them. |
| `pyproject.toml` | 12 (12.1) | 15 (15.5) | Low. Different sections. |

## Recommended lanes

| Lane | Epics | Why |
| --- | --- | --- |
| `core` | 11, then 12 | 11.2 and 12.4 edit the same gateway file. Run 11 first. |
| `stats` | 13, then 14 | 13.3 and 14.x share the observatory CLI file. 14.8 reuses 13.4. |
| `web` | 15 | Starts after 12.5 is merged, or accepts a manual merge of four web files. |

Lanes `core` and `stats` can run at the same time. Their shared files are low risk (`cosmic.py`, `registry.yaml`, `check_no_pii.py`).
Lane `web` waits for story 12.5 of lane `core`. That wait is the only cross-lane order.

## Dependencies inside epics

- 14: 14.6 after 14.3 and 14.4. 14.9 after 14.4 and 14.6. 14.10 after 14.2 and 14.9. 14.12 after 14.3 and 14.8. 14.14 after 14.3, 14.4, 14.6 and 14.8.
- 15: 15.4 after 15.2 and 15.3. 15.5 after 15.2 and 15.4.
- 13: 13.2 and 13.3 after 13.1.

## Checkpoints that stop a loop

Stories with `plan_checkpoint` or `done_checkpoint` in epic 14 stop the loop for a person: 14.2, 14.3, 14.6, 14.7 (done), 14.8, 14.9, 14.10 (both), 14.13, 14.14 (both).
Plan for a human at those points before a lane runs unattended.

## Limits of this map

- It uses the `context:` lists only. A story can touch a file that its list does not name.
- It does not judge the size of a story. Run `--lane-add` for the exact check.
