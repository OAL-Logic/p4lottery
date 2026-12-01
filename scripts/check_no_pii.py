#!/usr/bin/env python3
"""
No-PII Repository Guardrail Scanner (`scripts/check_no_pii.py`)
===============================================================
Enforces the project rule that NO Personal Identifiable Information (PII) is
persisted or committed in tracked repository files. Whenever examples, defaults,
or test fixtures are needed, only approved generic mocks may be used.

Usage:
    python3 scripts/check_no_pii.py                 # scan tracked files and the git index
    python3 scripts/check_no_pii.py --message FILE  # scan a commit message file
    python3 scripts/check_no_pii.py --range A..B    # scan commit metadata and added lines

Local blocklist (real names, emails, and other identifiers):
    The blocklist holds one term per line. Blank lines and lines that start
    with "#" are ignored. Matching is case-insensitive and whole-word. The
    scanner never prints a term or a matching line. It prints only the file,
    the line number, and the term number. The blocklist comes from these
    sources, and the scanner merges them:
    - `.pii-blocklist.local` at the repository root (git-ignored by `*.local*`)
    - `~/.config/lottery/pii-blocklist` (outside the repository)
    - The `PII_BLOCKLIST` environment variable (terms separated by newlines or `;`)
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

# Canonical whitelist of allowed generic mock names and dates in repo examples/tests
ALLOWED_MOCK_NAMES = {
    "",
    "JOHN DOE",
    "JANE DOE",
    "TEST USER",
    "LUCKY ONE",
    "GEMINI ENGINE",
    "GEMINI USER",
    "TREVO DA SORTE",
    "LOTTERY",
    "[REDACTED PII]",
}

ALLOWED_MOCK_BIRTH_DATES = {
    "1970-01-01",
    "1980-01-01",
    "1985-05-15",
    "1990-01-01",
    "1990-05-01",
    "1990-06-15",
    "1995-05-15",
    "2000-01-01",
    "2000-04-16",
}

FORBIDDEN_TRACKED_PATTERNS = (
    re.compile(r"\.local\.ya?ml$"),
    re.compile(r"lottery_personal\.toml$"),
    re.compile(r"\.personal\."),
    re.compile(r"browser_session"),
    re.compile(r"(?:^|/)comprovantes(?:/|$)"),
    re.compile(r"(?:^|/)\.pii-blocklist"),
)

BLOCKLIST_FILENAME = ".pii-blocklist.local"
# Public lottery data holds official draw cities and draw dates. A real birthplace or
# birth date can match them by chance. The blocklist scan skips these paths only.
# Commit authors and messages are still scanned for every commit.
PUBLIC_DATA_PATHS = ("data/inspections/", "data/drawings/")
BLOCKLIST_ENV_VAR = "PII_BLOCKLIST"
USER_BLOCKLIST_PATH = Path("~/.config/lottery/pii-blocklist")

YAML_FULL_NAME_RE = re.compile(r"""^\s*full_name\s*:\s*['"]?([^'"#\n]+?)['"]?\s*(?:#.*)?$""", re.MULTILINE)
YAML_BIRTH_DATE_RE = re.compile(r"""^\s*birth_date\s*:\s*['"]?(\d{4}-\d{2}-\d{2})['"]?\s*(?:#.*)?$""", re.MULTILINE)
PY_BIRTH_DATE_DEFAULT_RE = re.compile(r"""birth_date\s*(?::[^=\n]+)?=\s*['"](\d{4}-\d{2}-\d{2})['"]""")
PY_FULL_NAME_DEFAULT_RE = re.compile(r"""full_name\s*(?::\s*(?:str|Optional\[str\]|Annotated\[[^\n]+\]))?\s*=\s*['"]([^'"]+)['"]""")
MD_CALIBRATION_RE = re.compile(r"""(?:\*\*Player Calibration:\*\*|Calibrated to player)\s+([A-Za-zÀ-ÿ ]+?)\s*\((?:born|Birth date:)\s*(\d{4}-\d{2}-\d{2})\)""")


def get_candidate_files(repo_root: Path) -> list[Path]:
    """Return project code, config, test, report, and rule files to scan (excluding 3rd-party skill bundles)."""
    files: list[Path] = []
    for extra_dir in ("engine", "tests", "cockpit", "desktop", "docs/agents", ".agents/rules", "reports", "scripts"):
        base = repo_root / extra_dir
        if base.exists():
            files.extend(
                p
                for p in base.rglob("*")
                if p.is_file() and "__pycache__" not in p.parts
            )

    for ext in ("*.yaml", "*.yml", "*.toml", "*.md", "*.py"):
        files.extend(p for p in repo_root.glob(ext) if p.is_file())

    seen = set()
    unique: list[Path] = []
    for f in files:
        if f.exists() and str(f) not in seen:
            seen.add(str(f))
            unique.append(f)
    return unique


def scan_repository(repo_root: Path | None = None) -> list[str]:
    root = (repo_root or Path(__file__).resolve().parent.parent).resolve()
    violations: list[str] = []

    # 1. Check git-tracked files for forbidden local/personal files
    try:
        tracked = subprocess.check_output(
            ["git", "ls-files"], cwd=root, text=True, stderr=subprocess.DEVNULL
        ).splitlines()
        for rel in tracked:
            for pat in FORBIDDEN_TRACKED_PATTERNS:
                if pat.search(rel):
                    violations.append(f"Forbidden local/PII file is tracked by git: {rel}")
    except Exception:
        pass

    # 2. Scan code, configs, tests, and reports for non-mock full_name / birth_date literals
    for file_path in get_candidate_files(root):
        rel_path = file_path.relative_to(root).as_posix()
        if any(part in {".git", "__pycache__", "node_modules", ".venv", "venv"} for part in file_path.parts):
            continue
        if file_path.suffix.lower() not in {".py", ".yaml", ".yml", ".toml", ".md"}:
            continue
        if ".local." in file_path.name:
            continue

        try:
            content = file_path.read_text(encoding="utf-8")
        except Exception:
            continue

        if file_path.suffix.lower() in {".yaml", ".yml"}:
            for m in YAML_FULL_NAME_RE.finditer(content):
                val = m.group(1).strip().upper()
                if val not in ALLOWED_MOCK_NAMES:
                    violations.append(
                        f"{rel_path}: Non-mock YAML full_name='{m.group(1).strip()}' (use generic mock like 'JANE DOE' or 'JOHN DOE')"
                    )
            for m in YAML_BIRTH_DATE_RE.finditer(content):
                val = m.group(1).strip()
                if val not in ALLOWED_MOCK_BIRTH_DATES:
                    violations.append(
                        f"{rel_path}: Non-mock YAML birth_date='{val}' (use generic mock like '1990-01-01')"
                    )

        if file_path.suffix.lower() == ".md":
            for m in MD_CALIBRATION_RE.finditer(content):
                p_name = m.group(1).strip().upper()
                p_date = m.group(2).strip()
                if p_name not in ALLOWED_MOCK_NAMES or p_date not in ALLOWED_MOCK_BIRTH_DATES:
                    violations.append(
                        f"{rel_path}: Non-mock Markdown player calibration ({m.group(1).strip()}, {p_date})"
                    )

        if file_path.suffix.lower() == ".py" and rel_path != "scripts/check_no_pii.py" and "jota_silva" not in rel_path:
            for m in PY_BIRTH_DATE_DEFAULT_RE.finditer(content):
                val = m.group(1).strip()
                if val not in ALLOWED_MOCK_BIRTH_DATES:
                    violations.append(
                        f"{rel_path}: Non-mock Python birth_date='{val}' (allowed mocks: {sorted(ALLOWED_MOCK_BIRTH_DATES)})"
                    )
            for m in PY_FULL_NAME_DEFAULT_RE.finditer(content):
                val = m.group(1).strip().upper()
                if val not in ALLOWED_MOCK_NAMES and not val.startswith("{"):
                    violations.append(
                        f"{rel_path}: Non-mock Python full_name='{m.group(1).strip()}' (allowed mocks: {sorted(ALLOWED_MOCK_NAMES)})"
                    )

        # 3. Check for leaked absolute local paths / local user directories (environment PII)
        if rel_path != "scripts/check_no_pii.py":
            for m in re.finditer(r"""(?:file:///?)?(?:/mnt/c/Users/[^/\s'\"\)\]]+|/home/(?!runner\b|app\b)[^/\s'\"\)\]]+)""", content):
                match_text = m.group(0)
                violations.append(
                    f"{rel_path}: Forbidden local absolute user path/environment leaked: '{match_text}'. Use relative paths in repository files."
                )

    return violations


def load_blocklist(repo_root: Path) -> list[str]:
    """Return blocklist terms from the local file, the user file, and the environment."""
    raw: list[str] = []
    for path in (repo_root / BLOCKLIST_FILENAME, USER_BLOCKLIST_PATH.expanduser()):
        try:
            raw.extend(path.read_text(encoding="utf-8").splitlines())
        except OSError:
            continue
    raw.extend(re.split(r"[\n;]", os.environ.get(BLOCKLIST_ENV_VAR, "")))
    terms: list[str] = []
    seen: set[str] = set()
    for line in raw:
        term = line.strip()
        if not term or term.startswith("#") or term.casefold() in seen:
            continue
        seen.add(term.casefold())
        terms.append(term)
    return terms


def _term_regexes(terms: list[str]) -> list[re.Pattern[str]]:
    return [re.compile(rf"(?<!\w){re.escape(t)}(?!\w)", re.IGNORECASE) for t in terms]


def scan_blocklist_index(repo_root: Path, terms: list[str]) -> list[str]:
    """Scan the git index (the content that a commit would record) for blocklist terms."""
    if not terms:
        return []
    violations: list[str] = []
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as handle:
        handle.write("\n".join(terms) + "\n")
        pattern_file = handle.name
    try:
        result = subprocess.run(
            [
                "git", "grep", "--cached", "-I", "-i", "-w", "-F", "-n", "-f", pattern_file,
                "--", ".", *(f":(exclude){p}" for p in PUBLIC_DATA_PATHS),
            ],
            cwd=repo_root,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
        )
    finally:
        os.unlink(pattern_file)
    regexes = _term_regexes(terms)
    for hit in result.stdout.splitlines():
        parts = hit.split(":", 2)
        if len(parts) < 3:
            continue
        path, line_no, content = parts
        numbers = [str(i + 1) for i, rx in enumerate(regexes) if rx.search(content)] or ["?"]
        violations.append(f"{path}:{line_no}: blocklist term #{','.join(numbers)} (content hidden)")
    return violations


def scan_blocklist_text(text: str, terms: list[str], label: str) -> list[str]:
    """Scan free text, such as a commit message, for blocklist terms."""
    violations: list[str] = []
    for index, rx in enumerate(_term_regexes(terms), start=1):
        if rx.search(text):
            violations.append(f"{label}: blocklist term #{index} (content hidden)")
    return violations


def scan_blocklist_range(repo_root: Path, rev_range: list[str], terms: list[str]) -> list[str]:
    """Scan author data, messages, and added lines of every commit in a revision range."""
    if not terms:
        return []
    log = subprocess.run(
        ["git", "log", "-p", "--format=@@@%H%n%an%n%ae%n%cn%n%ce%n%B", *rev_range],
        cwd=repo_root,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=True,
    )
    if log.returncode != 0:
        return [f"git log failed for range {' '.join(rev_range)}"]
    regexes = _term_regexes(terms)
    found: dict[tuple[str, int], int] = {}
    commit = "unknown"
    current_path = ""  # file of the diff block in progress; empty in author and message lines
    in_diff = False
    for line in log.stdout.splitlines():
        if line.startswith("@@@"):
            commit = line[3:10]
            current_path = ""
            in_diff = False
            continue
        if line.startswith("diff --git "):
            # The header holds the file name, so it is scanned like content.
            current_path = line.split(" b/", 1)[-1]
            in_diff = True
        elif in_diff and (not line.startswith("+") or line.startswith("+++")):
            # Removed and context lines were already in history. Only added lines can add PII.
            continue
        if current_path.startswith(PUBLIC_DATA_PATHS):
            continue
        for index, rx in enumerate(regexes, start=1):
            if rx.search(line):
                found[(commit, index)] = found.get((commit, index), 0) + 1
    return [
        f"commit {sha}: blocklist term #{index} in {count} line(s) of metadata, message, or added content (content hidden)"
        for (sha, index), count in sorted(found.items())
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="No-PII repository guardrail.")
    parser.add_argument("--message", metavar="FILE", help="Scan a commit message file only.")
    parser.add_argument("--range", metavar="REV", nargs=argparse.REMAINDER, dest="rev_range", help="Scan commits in a revision range only.")
    args = parser.parse_args(argv)

    root = Path(__file__).resolve().parent.parent
    terms = load_blocklist(root)
    if not terms:
        print(
            f"⚠️  No PII blocklist found. Create {BLOCKLIST_FILENAME} (git-ignored) or set {BLOCKLIST_ENV_VAR} "
            "to block real names and emails.",
            file=sys.stderr,
        )

    if args.message:
        text = Path(args.message).read_text(encoding="utf-8", errors="replace")
        violations = scan_blocklist_text(text, terms, "commit message")
    elif args.rev_range:
        violations = scan_blocklist_range(root, args.rev_range, terms)
    else:
        violations = scan_repository(root) + scan_blocklist_index(root, terms)

    if violations:
        print("❌ PII Guardrail Check FAILED — found non-mock PII or forbidden tracked files:", file=sys.stderr)
        for v in violations:
            print(f"  - {v}", file=sys.stderr)
        return 1
    print("✅ PII Guardrail Check PASSED — only generic mock examples are present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
