---
title: 'Simplified Chinese README.zh-CN.md & Language Switcher'
type: feature
ticket: '4'
created: '2026-12-06'
status: done
baseline_revision: '88cf361e78f555cfc7b7a4a9b0eee1bf8094e9b0'
route: full
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: false
context:
  - docs/agents/documentation-language.md
  - AGENTS.md
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Traces:** R2

**Problem:** The repository has no Simplified Chinese README. A Chinese-speaking reader on GitHub cannot find one, and the language policy lists no exception for a translated README.

**Approach:** Add `README.zh-CN.md`, a faithful Simplified Chinese translation of `README.md`. Link the two files with reciprocal language switchers on their first line. Record the translated README as a permitted exception in the language policy.

## Boundaries & Constraints

**Always:** Keep commands, code blocks, file paths, URLs, badge URLs, CLI flags, numbers, formulas, and official lottery names (*Lotofácil*, *Mega-Sena*, *Teimosinha*, *Caixa Econômica Federal*) identical to `README.md`. Use no real PII. Keep LF line endings.

**Never:** Translate any document except `README.zh-CN.md` (epic boundary). Change the English prose of `README.md` other than the switcher line. Add Vale or ASD-STE100 rules for the Chinese file. Add new factual claims to the translation.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| R2-01 | English switcher | First line of `README.md` | Exactly `English \| [简体中文](README.zh-CN.md)` followed by a blank line | Test fails if absent |
| R2-02 | Chinese switcher | First line of `README.zh-CN.md` | Exactly `[English](README.md) \| 简体中文` followed by a blank line | Test fails if absent |
| R2-03 | Link targets | Both switchers | Each link resolves to an existing file in the repository root | Test fails on a missing file |
| R2-04 | Section parity | `##` headings of both files | Same number of `##` headings, same fenced-block count | Test fails on a mismatch |
| R2-05 | Code preserved | Every non-`mermaid` fenced block | Byte-identical between the two files, in order. `#` comments inside bash blocks and the directory tree stay English | Test fails on the first differing block |
| R2-06 | Anchors | Every `](#...)` link in `README.zh-CN.md` | Matches the GitHub slug of a heading in the same file (lowercase, drop characters outside `\w`, `-` and space, spaces become `-`). The translator rewrites English anchors to the Chinese slugs | Test fails on a dangling anchor |
| R2-07 | File links | Every relative link target in `README.zh-CN.md` | Exists on disk | Test fails on a missing target |

</intent-contract>

## Code Map

- `README.md` -- English source, 660 lines; line 1 is the `#` title. Add the switcher above it. Do not renumber or edit anything else.
- `docs/agents/documentation-language.md` -- section 2 lists permitted non-English cases ("four cases"); section 3 forbids mixed-language sections in `README.md`.
- `.agents/rules/documentation-language.md` -- rule mirror; item 3 lists exceptions, item 4 forbids non-English sections in `README.md`.
- `AGENTS.md:88` -- "Permitted Exceptions" line of the Documentation Language Policy.
- `.vale.ini` -- the `[README.md]` section matches that file name only. `README.zh-CN.md` gets no ASD-STE100 style. No change needed.
- `tests/test_docs_up_to_date.py` -- style reference for a docs test; new test goes in `tests/test_readme_language_switcher.py`.

## Tasks & Acceptance

**Execution:**
- [x] `README.md` -- insert the switcher line and a blank line before line 1 -- R2 entry point
- [x] `README.zh-CN.md` -- translate the whole of `README.md` into Simplified Chinese, keep section order, emoji, tables, code, links (relative links stay relative to the root), and translate Mermaid node labels while keeping Mermaid syntax valid -- R2
- [x] `tests/test_readme_language_switcher.py` -- test R2-01..R2-07 with `pathlib` and `re` only -- guards the contract
- [x] `docs/agents/documentation-language.md`, `.agents/rules/documentation-language.md`, `AGENTS.md` -- add `README.zh-CN.md` and the switcher line in `README.md` as permitted exceptions; change "four cases" to "five" in the docs file; keep English ASD-STE100 prose -- policy stays true
- [x] `CHANGELOG.md` -- add one `Added` entry under `[Unreleased]` -- release note

**Acceptance Criteria:**
- R2: WHEN a reader opens `README.md`, the first line shall read `English | [简体中文](README.zh-CN.md)`.
- R2: WHEN a reader opens `README.zh-CN.md`, the first line shall read `[English](README.md) | 简体中文`.
- R2: WHILE the file is rendered, the Chinese README shall keep every command, path, URL, and number of the English README unchanged.
- R2: The language policy documents shall list the translated README as a permitted exception.
- R2: `python3 scripts/check_no_pii.py` shall report no hit for the new file.

## Implementation Notes

- Route full: one subagent wrote the translation and the test; the main session verified the diff, the tests, and the PII check.
- `README.zh-CN.md` (662 lines) copies the 12 non-mermaid code blocks byte for byte. Three Mermaid diagrams have translated labels. Three in-page anchors use the Chinese heading slugs.
- Policy docs: added a fifth permitted-exception case, and allowed the switcher line in `README.md`.
- The tests wrote `data/.last_fetch_*` files. They were removed before commit.
- The full test suite did not finish in the subagent run (timeout). Only the targeted tests ran here.

## Plan Change Log

## Review Triage Log

### 2026-12-06 — Review pass
- verdicts: 3 findings — high 0, medium 0, low 3, false 0, maybe-false 0
- findings:
  - `[low]` `[reject]` "2D" translated to "二维" on four lines — ordinary translation of a dimension word, not a changed fact; the fix has no value.
  - `[low]` `[reject]` Tests do not compare inline-code spans or prose numbers with `README.md` — a verification gap with no drift found in the current file; a stricter test adds fragile complexity.
  - `[low]` `[reject]` Item 1 of the policy in `AGENTS.md` and section 1 of `docs/agents/documentation-language.md` do not mention the exception — the exception sits in the adjacent exceptions item and section; a fix edits agent-context files.

## Verification

**Commands:**
- `python3 -m pytest tests/test_readme_language_switcher.py tests/test_docs_up_to_date.py -q` -- expected: all pass
- `python3 -m pytest -q -x` -- expected: no new failure (run once at the end; known flaky desktop GUI tests may fail)
- `python3 scripts/check_no_pii.py` -- expected: exit 0
- `vale README.md docs/agents/documentation-language.md .agents/rules/documentation-language.md` -- expected: no error-level alert (skip when `vale` is absent)

## Auto Run Result

Status: built

- Summary: Added `README.zh-CN.md`, a Simplified Chinese translation of `README.md`, with reciprocal language switchers on the first line of each README. Recorded the translation as a permitted exception in the language policy.
- Files changed:
  - `README.md` — switcher line added at the top.
  - `README.zh-CN.md` — new translation (662 lines).
  - `tests/test_readme_language_switcher.py` — guards switchers, section and fence parity, code-block identity, anchors, and links.
  - `docs/agents/documentation-language.md`, `.agents/rules/documentation-language.md`, `AGENTS.md` — exception text.
  - `CHANGELOG.md` — Added entry.
- Review findings: patches applied 0, deferred 0, rejected 3 (all low; reasons in the triage log).
- Follow-up review recommendation: false.
- Verification: `pytest tests/test_readme_language_switcher.py tests/test_docs_up_to_date.py tests/test_pii_blocklist.py` passed (21 tests); `scripts/check_no_pii.py` passed; subagent ran vale at error level on the edited English docs with 0 errors.
- Residual risks: full test suite not run to completion (timeout in the subagent run; unrelated collection errors for `websockets` in desktop tests). The Chinese wording of scientific terms is not checked by a native reviewer.

Repair pass: the earlier verification failure was `npm --prefix web run -s typecheck` failing with TS2307 (`@playwright/test` not found) in `web/e2e` and `web/playwright.config.ts`. This story changes no file under `web/`. The worktree's `web/node_modules` lacked the `@playwright/test` package that `web/package.json` already declares. `npm --prefix web ci --ignore-scripts` installed it from the lockfile (git-ignored directory, no tracked change), and the typecheck now exits 0. The story files needed no repair; the 21 story tests and `scripts/check_no_pii.py` still pass.

Environment fault: `web/node_modules` was missing `@playwright/test` (declared in `web/package.json`); the main checkout's `web/node_modules` lacks it too, so a fresh worktree typecheck fails until `npm --prefix web ci` runs.
