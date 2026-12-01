# Privacy & No-PII Policy

How agents and contributors must handle Personal Identifiable Information (PII) across the Lottery Prediction Engine repository.

## 1. Scope of Prohibited PII

This project includes numerological, kabbalistic, biorhythm, and esoteric strategies that accept personal parameters (`birth_date`, `full_name`, and geographic coordinates). Agents must **never** persist real user PII in any tracked or exported file.

Prohibited PII includes:
- **Real Birth Dates**: Any real person's date of birth (e.g., `YYYY-MM-DD` or `YYYYMMDD` integer seeds derived from it) supplied during a prompt or interactive session.
- **Personal Names**: Real first, middle, or full names supplied for Kabbalistic/Gematria strategies.
- **Identifiers & Credentials**: CPF, RG, SSN, email addresses, phone numbers, API keys, or account numbers.
- **Exact Personal Locations**: Home addresses or residential GPS coordinates (use official lottery draw city coordinates such as Caixa Espaço da Sorte in São Paulo `-23.5505, -46.6333` when testing `--weather-seed`).

## 2. Canonical Synthetic Defaults

In source code (`engine/`, `desktop/`, `cockpit/`, `tui/`), documentation (`docs/`, including ADR `Deciders` and `Author` metadata), docstrings, CLI option defaults, and test suites (`tests/`):
- **Default `birth_date`**: Always use `"1990-01-01"` / `date(1990, 1, 1)` (or `None` resolving via `load_local_config()` to `"1990-01-01"`).
- **Default `full_name`**: Always use `"JOHN DOE"` or `"TREVO DA SORTE"`.
- **Unit Test Fixtures**: Use explicitly named synthetic constants (e.g., `SYNTHETIC_DEFAULT_DATE = "1990-01-01"` or `SYNTHETIC_BIRTH_DATE_LUCKY_7 = "2000-04-16"`).

## 3. Where Users Store Personal Config Locally

Users may store their own parameters locally in git-ignored files:
- `personal.local.yaml` or `*.local.yaml` (loaded automatically by `engine.cli.utils.load_local_config()`)
- `lottery_personal.toml`

These files are excluded via `.gitignore` (`*.local*`, `lottery_personal.toml`, `.scratch/`) and must **never** be staged or force-added to Git.

## 4. Redaction in Exported Reports, Logs, and Scratch Artifacts

When a CLI command or agent writes output to disk (`--export-md`, JSON/CSV exports, `data/*.jsonl` logs such as `ticket_log.jsonl`, `.scratch/`, or `reports/`):
- **Never write the raw `birth_date` or `full_name` string to disk.**
- Replace the raw PII field with `[REDACTED PII]`. Record only non-reversible reduced numerological attributes (for example, `Lucky Number: 7`, `Life Path: 5`, `Sacred Day: Saturday`).

## 5. Automated Scanner Coverage (`scripts/check_no_pii.py`)

`python3 scripts/check_no_pii.py` enforces parts of this policy automatically:
- **Covered today**:
  - Tracked forbidden filenames (`.local.yaml`, `lottery_personal.toml`, `.personal.`, `browser_session`, `comprovantes`).
  - Non-mock `full_name` and `birth_date` literals in `.py`, `.yaml`, `.yml`, `.toml`, and `.md` files under `engine/`, `tests/`, `cockpit/`, `desktop/`, `docs/agents/`, `.agents/rules/`, `reports/`, `scripts/`, and root-level files.
  - Leaked absolute local user home paths (WSL user paths and Linux home directories).
- **Known scanner gaps (enforce manually during review)**:
  - `tui/` and most of `docs/` outside `docs/agents/` (including `docs/adr/` `Deciders` and `Author` metadata).
  - JSON, CSV, and JSONL files (`.json`, `.csv`, `.jsonl`), including `data/*.jsonl` logs and exported JSON/CSV files.

## 6. Local PII Blocklist and Git Hooks

The scanner cannot know real names unless a list tells it. Use a local blocklist for this purpose.

- **Create the list**: Copy `pii-blocklist.example.txt` to `.pii-blocklist.local`. Add one real name, email, or ID on each line.
- **Keep the list private**: `*.local*` in `.gitignore` excludes the file. The scanner fails if Git tracks any `.pii-blocklist*` file.
- **Other sources**: The scanner also reads `~/.config/lottery/pii-blocklist` and the `PII_BLOCKLIST` environment variable. CI reads the `PII_BLOCKLIST` repository secret.
- **Matching**: The match is case-insensitive and whole-word. The scanner prints only the file, the line number, and the term number. It never prints the term.
- **Public data exception**: The blocklist scan skips `data/inspections/` and `data/drawings/`. These folders hold official draw cities and draw dates. A real birthplace or birth date can match them by chance. The scan still checks commit authors and commit messages for every commit. The scan does not check these two folders for names, emails, or IDs.
- **What the scan reads**: The scan reads the Git index, not the working tree. Stage a change before you scan it. To test a change without staging, set `GIT_INDEX_FILE` to a temporary index and run `git read-tree HEAD && git add -u`.

The `.githooks/` directory holds the hooks. Run `git config core.hooksPath .githooks` once in each clone.

- `pre-commit`: scans the Git index and runs the other guardrails.
- `commit-msg`: scans the commit message.
- `pre-push`: scans author data, messages, and added lines of every outgoing commit.

If a blocklisted term reaches a commit, rewrite the history. Do not add a follow-up commit. A follow-up commit leaves the term in the old commits.

## 7. Blocklist Maintenance (Mandatory for Agents)

A new real identifier can enter a session at any time. The agent updates the blocklist in the same turn.

- **Trigger**: A user gives a real name, birth date, birthplace, address, email, CPF, phone number, or account number. This includes data about a third party and data in a handoff argument.
- **Add the terms**: Append each term to `.pii-blocklist.local`. Add three forms of each date: `YYYY-MM-DD`, `DD/MM/YYYY`, and `YYYYMMDD`. Add the city of birth or residence.
- **Skip generic words**: Do not add a common surname or a common word without the user's approval. Such a term causes false alarms.
- **Never print the list**: Check for a term with `grep -qiF`. Do not show the file or a term in a report, a log, or a commit message.
- **Run the scanner**: Run `python3 scripts/check_no_pii.py`. Sort each hit into one of two groups:
  - **Real leak**: A term tied to a person in source, docs, tests, or reports. Replace it with a synthetic value.
  - **Public data**: A draw city or a draw date in `data/`. The scanner already skips `data/inspections/` and `data/drawings/`. Ask the user before you add another exception.
- **Report**: Tell the user which terms you added, how many hits the scan found, and which files hold them.
- **Other sources**: If the user keeps the list in `~/.config/lottery/pii-blocklist` or in `PII_BLOCKLIST`, update that source. The agent cannot update the CI secret `PII_BLOCKLIST`. Tell the user.
- **Never**: Bypass a hook with `--no-verify`, rewrite history, or edit the scanner without the user's approval.
- **Temporary handoff files**: The user may allow personal data in a handoff file outside the repository. The blocklist update still applies.

