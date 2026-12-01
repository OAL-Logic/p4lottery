"""Tests for the local PII blocklist in scripts/check_no_pii.py."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from scripts import check_no_pii

TERM = "Zebra Testname"


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


@pytest.fixture()
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.delenv(check_no_pii.BLOCKLIST_ENV_VAR, raising=False)
    monkeypatch.setattr(check_no_pii, "USER_BLOCKLIST_PATH", tmp_path / "missing-user-blocklist")
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.name", "TEST USER")
    _git(tmp_path, "config", "user.email", "test@example.com")
    return tmp_path


def test_load_blocklist_merges_sources(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (repo / check_no_pii.BLOCKLIST_FILENAME).write_text("# comment\n\nAlpha Name\n", encoding="utf-8")
    monkeypatch.setenv(check_no_pii.BLOCKLIST_ENV_VAR, "beta@example.com;alpha name")
    assert check_no_pii.load_blocklist(repo) == ["Alpha Name", "beta@example.com"]


def test_index_scan_flags_staged_term_and_hides_content(repo: Path) -> None:
    (repo / "notes.md").write_text(f"Owner: {TERM.upper()}\n", encoding="utf-8")
    _git(repo, "add", "notes.md")
    violations = check_no_pii.scan_blocklist_index(repo, [TERM])
    assert violations == ["notes.md:1: blocklist term #1 (content hidden)"]
    assert all(TERM.casefold() not in v.casefold() for v in violations)


def test_index_scan_is_whole_word(repo: Path) -> None:
    (repo / "link.md").write_text("https://example.com/zebra-testnames-repo\nZebra Testnamesake\n", encoding="utf-8")
    _git(repo, "add", "link.md")
    assert check_no_pii.scan_blocklist_index(repo, [TERM]) == []


def test_index_scan_without_terms_passes(repo: Path) -> None:
    (repo / "a.md").write_text("anything\n", encoding="utf-8")
    _git(repo, "add", "a.md")
    assert check_no_pii.scan_blocklist_index(repo, []) == []


def test_message_scan(repo: Path) -> None:
    assert check_no_pii.scan_blocklist_text(f"fix: thanks {TERM}", [TERM], "commit message")
    assert not check_no_pii.scan_blocklist_text("fix: generic message", [TERM], "commit message")


def test_range_scan_flags_added_lines_and_author(repo: Path) -> None:
    (repo / "a.md").write_text("clean\n", encoding="utf-8")
    _git(repo, "add", "a.md")
    _git(repo, "commit", "-q", "-m", "clean commit")
    (repo / "a.md").write_text(f"clean\n{TERM}\n", encoding="utf-8")
    _git(repo, "commit", "-q", "-am", "leaky commit")
    violations = check_no_pii.scan_blocklist_range(repo, ["HEAD"], [TERM])
    assert len(violations) == 1
    assert "term #1" in violations[0] and TERM.casefold() not in violations[0].casefold()
    assert check_no_pii.scan_blocklist_range(repo, ["HEAD~1"], [TERM]) == []


def test_index_scan_skips_public_draw_data_only(repo: Path) -> None:
    for rel in ("data/inspections/br_mega-sena/2001.json", "data/drawings/draws.txt"):
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"draw city: {TERM}\n", encoding="utf-8")
        _git(repo, "add", rel)
    assert check_no_pii.scan_blocklist_index(repo, [TERM]) == []
    (repo / "data" / "notes.md").write_text(f"{TERM}\n", encoding="utf-8")
    _git(repo, "add", "data/notes.md")
    assert check_no_pii.scan_blocklist_index(repo, [TERM]) == [
        "data/notes.md:1: blocklist term #1 (content hidden)"
    ]


def test_range_scan_skips_public_draw_data_but_not_messages(repo: Path) -> None:
    (repo / "a.md").write_text("clean\n", encoding="utf-8")
    _git(repo, "add", "a.md")
    _git(repo, "commit", "-q", "-m", "clean commit")
    draws = repo / "data" / "drawings"
    draws.mkdir(parents=True)
    (draws / "draws.txt").write_text(f"draw city: {TERM}\n", encoding="utf-8")
    _git(repo, "add", "data/drawings/draws.txt")
    _git(repo, "commit", "-q", "-m", "add public draw data")
    assert check_no_pii.scan_blocklist_range(repo, ["HEAD~1..HEAD"], [TERM]) == []
    (draws / "draws.txt").write_text(f"draw city: {TERM}\nmore\n", encoding="utf-8")
    _git(repo, "commit", "-q", "-am", f"mention {TERM} in message")
    violations = check_no_pii.scan_blocklist_range(repo, ["HEAD~1..HEAD"], [TERM])
    assert len(violations) == 1 and "term #1" in violations[0]


def test_range_scan_counts_added_lines_only(repo: Path) -> None:
    (repo / "a.md").write_text("clean\n", encoding="utf-8")
    _git(repo, "add", "a.md")
    _git(repo, "commit", "-q", "-m", "clean commit")
    (repo / "a.md").write_text(f"clean\n{TERM}\nkeep\n", encoding="utf-8")
    _git(repo, "commit", "-q", "-am", "leaky commit")
    (repo / "a.md").write_text("clean\nkeep\n", encoding="utf-8")
    _git(repo, "commit", "-q", "-am", "cleanup commit")
    # The cleanup commit only removes the term. It adds nothing, so it can be pushed.
    assert check_no_pii.scan_blocklist_range(repo, ["HEAD~1..HEAD"], [TERM]) == []
    # The commit that added the term stays flagged.
    assert len(check_no_pii.scan_blocklist_range(repo, ["HEAD~2..HEAD~1"], [TERM])) == 1


def test_range_scan_ignores_context_lines(repo: Path) -> None:
    (repo / "a.md").write_text(f"one\n{TERM}\nthree\nfour\n", encoding="utf-8")
    _git(repo, "add", "a.md")
    _git(repo, "commit", "-q", "-m", "first commit")
    (repo / "a.md").write_text(f"one\n{TERM}\nthree\nfour changed\n", encoding="utf-8")
    _git(repo, "commit", "-q", "-am", "edit a nearby line")
    assert check_no_pii.scan_blocklist_range(repo, ["HEAD~1..HEAD"], [TERM]) == []


def test_range_scan_flags_a_term_in_a_new_file_name(repo: Path) -> None:
    (repo / "seed.md").write_text("clean\n", encoding="utf-8")
    _git(repo, "add", "seed.md")
    _git(repo, "commit", "-q", "-m", "clean commit")
    (repo / "secretname.md").write_text("harmless\n", encoding="utf-8")
    _git(repo, "add", "secretname.md")
    _git(repo, "commit", "-q", "-m", "add a file")
    assert len(check_no_pii.scan_blocklist_range(repo, ["HEAD~1..HEAD"], ["secretname"])) == 1


def test_blocklist_file_cannot_be_tracked() -> None:
    assert any(p.search(".pii-blocklist.local") for p in check_no_pii.FORBIDDEN_TRACKED_PATTERNS)
