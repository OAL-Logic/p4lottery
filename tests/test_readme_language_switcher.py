"""Guard the English and Simplified Chinese README pair (language switcher contract)."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EN_PATH = ROOT / "README.md"
ZH_PATH = ROOT / "README.zh-CN.md"

EN_SWITCHER = "English | [简体中文](README.zh-CN.md)"
ZH_SWITCHER = "[English](README.md) | 简体中文"


def _lines(path: Path) -> list[str]:
    return path.read_text(encoding="utf-8").split("\n")


def _split_fences(lines: list[str]) -> tuple[list[str], list[tuple[str, list[str]]]]:
    """Return the lines outside fenced blocks and the (info, body) of each block."""
    outside: list[str] = []
    blocks: list[tuple[str, list[str]]] = []
    current: list[str] | None = None
    info = ""
    for line in lines:
        if line.startswith("```"):
            if current is None:
                current = []
                info = line[3:].strip()
            else:
                blocks.append((info, current))
                current = None
            continue
        if current is None:
            outside.append(line)
        else:
            current.append(line)
    assert current is None, "unterminated fenced block"
    return outside, blocks


def _headings(outside: list[str], prefix: str) -> list[str]:
    return [line for line in outside if line.startswith(prefix)]


def _slug(heading: str) -> str:
    text = heading.lstrip("#").strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def test_english_switcher_first_line():
    lines = _lines(EN_PATH)
    assert lines[0] == EN_SWITCHER
    assert lines[1] == ""


def test_chinese_switcher_first_line():
    lines = _lines(ZH_PATH)
    assert lines[0] == ZH_SWITCHER
    assert lines[1] == ""


def test_switcher_targets_exist():
    for line in (EN_SWITCHER, ZH_SWITCHER):
        for target in re.findall(r"\]\(([^)#]+)\)", line):
            assert (ROOT / target).is_file(), f"missing switcher target: {target}"


def test_chinese_readme_uses_lf_line_endings():
    assert b"\r" not in ZH_PATH.read_bytes()


def test_section_and_fence_parity():
    en_out, en_blocks = _split_fences(_lines(EN_PATH))
    zh_out, zh_blocks = _split_fences(_lines(ZH_PATH))
    assert len(_headings(zh_out, "## ")) == len(_headings(en_out, "## "))
    assert len(zh_blocks) == len(en_blocks)
    assert [info for info, _ in zh_blocks] == [info for info, _ in en_blocks]


def test_non_mermaid_code_blocks_identical():
    _, en_blocks = _split_fences(_lines(EN_PATH))
    _, zh_blocks = _split_fences(_lines(ZH_PATH))
    en_code = [(i, b) for i, b in en_blocks if i != "mermaid"]
    zh_code = [(i, b) for i, b in zh_blocks if i != "mermaid"]
    assert len(zh_code) == len(en_code)
    for index, (en_block, zh_block) in enumerate(zip(en_code, zh_code)):
        assert zh_block == en_block, f"code block {index + 1} differs"


def test_chinese_anchors_resolve():
    zh_out, _ = _split_fences(_lines(ZH_PATH))
    slugs = {_slug(line) for line in zh_out if re.match(r"#{1,6} ", line)}
    anchors = re.findall(r"\]\(#([^)]*)\)", "\n".join(zh_out))
    assert anchors, "expected at least one in-page anchor"
    for anchor in anchors:
        assert anchor in slugs, f"dangling anchor: #{anchor}"


def test_chinese_file_links_exist():
    zh_out, _ = _split_fences(_lines(ZH_PATH))
    text = "\n".join(zh_out)
    targets = re.findall(r"\]\(([^)\s]+)\)", text)
    for target in targets:
        if target.startswith("#") or re.match(r"[a-z][a-z0-9+.-]*:", target):
            continue
        path = target.split("#", 1)[0]
        assert (ROOT / path).exists(), f"missing link target: {target}"
