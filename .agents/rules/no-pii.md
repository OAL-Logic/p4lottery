# No-PII Rule (Zero Personal Identifiable Information)

You MUST NOT include, hardcode, or persist Personal Identifiable Information (PII) anywhere in the repository:

1. **Source Code, Docs, and CLI Defaults**: Never put a real `birth_date`, `full_name`, or personal seed in `engine/`, `desktop/`, `cockpit/`, `tui/`, or `docs/`. This includes defaults, docstrings, and ADR `Deciders`/`Author` metadata. Always use `None` (resolved via `load_local_config()`) or the synthetic placeholder `"1990-01-01"` / `"JOHN DOE"`.
2. **Tests**: Never use a user's real birth date or name from conversation prompts inside `tests/`. Use synthetic constants such as `1990-01-01` or `2000-04-16`.
3. **Exported Reports, Logs, and `.scratch/`**: Always redact raw birth dates and full names as `[REDACTED PII]` when writing Markdown, JSON, CSV, or `data/*.jsonl` logs (such as `ticket_log.jsonl`) to disk. Only log non-identifying derived mathematical reductions (e.g., Lucky Number `1-9`, Life Path `1-9`).
4. **Local Configs**: Keep user-specific config inside git-ignored `*.local.yaml` or `lottery_personal.toml`. See `docs/agents/pii-policy.md` for `scripts/check_no_pii.py` coverage and known scanner gaps.
5. **Blocklist Maintenance**: When a user shares a real name, date, place, or ID in a session, add the terms to `.pii-blocklist.local` in the same turn. Add the `YYYY-MM-DD`, `DD/MM/YYYY`, and `YYYYMMDD` forms of each date. Run `python3 scripts/check_no_pii.py`. Report the hits without printing any term. Do not add a common surname or other generic word without the user's approval. See section 7 of `docs/agents/pii-policy.md`.
