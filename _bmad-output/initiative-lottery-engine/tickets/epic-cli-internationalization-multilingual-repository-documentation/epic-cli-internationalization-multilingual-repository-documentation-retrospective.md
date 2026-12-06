---
epic: epic-cli-internationalization-multilingual-repository-documentation
date: 2026-12-06
verdict: accepted-with-open-items
criteria: declared
headless: true
---

# Retrospective — Epic 10: CLI Internationalization & Multilingual Repository Documentation

## Epic summary

- **Epic:** `epic-cli-internationalization-multilingual-repository-documentation` ([epic-cli-internationalization-multilingual-repository-documentation.md](epic-cli-internationalization-multilingual-repository-documentation.md))
- **Tickets:** 6 total, 6 `done`, 0 `built`, 0 unfinished (`pending_tickets` is empty).

| Ref | Title | Status / State | Covers | Plan | Diff range |
|-----|-------|----------------|--------|------|------------|
| 10.1 | Expand `engine/i18n` Locale Catalogs (`zh_cn`, `es`, `fr`, `de`) & Parity Test Suite | `done` / `done` | R1 | [story-10.1-plan](tickets/story-expand-engine-i18n-locale-catalogs-zh-cn-es-fr-de-parity-tes-plan.md) | `2aa5398..d8b8bd2` (commit `d8b8bd2`, merge `fd221b6`) |
| 10.2 | Global `--locale` / `-l` Flag & `P4_LOCALE` Environment Fallback on `./p4lottery` | `done` / `done` | R1 | [story-10.2-plan](tickets/story-global-locale-l-flag-p4-locale-environment-fallback-on-p4lot-plan.md) | `fd221b6..c24418f` (commit `c24418f`, merge `8b5e4ce`) |
| 10.3 | Core CLI Output, Tables & Report Translation Rollout | `done` / `done` | R1 | [story-10.3-plan](tickets/story-core-cli-output-tables-report-translation-rollout-plan.md) | `8b5e4ce..10d1ade` (commit `10d1ade`, merge `136968e`) |
| 10.4 | Simplified Chinese `README.zh-CN.md` & Language Switcher | `done` / `done` | R2 | [story-10.4-plan](tickets/story-simplified-chinese-readme-zh-cn-md-language-switcher-plan.md) | `88cf361..c201838` (commit `c201838`, merge `9ac1a6a`) |
| 10.5 | Locale normalization: one code path for `--locale` and `P4_LOCALE`, Traditional Chinese documented | `done` / `done` | R1 | [story-10.5-plan](tickets/story-locale-normalization-one-code-path-for-locale-and-p4-locale-plan.md) | `9ac1a6a..c517a7b` (commit `c517a7b`, merge `90dc9ff`) |
| 10.6 | Translate untranslated `pt_br` strings and add a parity check for English text in translated catalogs | `done` / `done` | R1 | [story-10.6-plan](tickets/story-translate-untranslated-pt-br-strings-and-add-a-parity-check-plan.md) | `90dc9ff..fbaae27` (commit `fbaae27`, merge `a7b23f5`) |

- **Whole-epic commits:** 6 implementation commits (`d8b8bd2`, `c24418f`, `10d1ade`, `c201838`, `c517a7b`, `fbaae27`) and 6 merge commits (`fd221b6`, `8b5e4ce`, `136968e`, `9ac1a6a`, `90dc9ff`, `a7b23f5`); `binary_revisions = 0`; `merge_count = 0` within the isolated story ranges (`<baseline>..<merge>^2`, excluding interleaved `scripts/` and Epic 9 commits on `main`).
- **`tickets.py trace` summary:** `clean: true`. Declared IDs `R1` and `R2` are covered (`uncovered_ids: []`, `dangling_covers: []`, `covers_drift: []`). All 6 plans are linked with `missing_ids: []` and `missing_context: []`. No `OKR` or `INV` declarations in this epic.
- **Evidence inventory:**
  - **Available:** Epic file, `tickets.toml` entries (`tickets.py status` / `trace`), story files for 10.5 and 10.6, all 6 story plans with Review Triage Logs and Auto Run Results, full git history and `git_evidence.py` metrics for all 6 ranges, previous retrospective ([epic-hypergeometric-odds-tax-calculators-offline-paper-retrospective.md](../epic-hypergeometric-odds-tax-calculators-offline-paper/epic-hypergeometric-odds-tax-calculators-offline-paper-retrospective.md)), and live `pytest`, `check_no_pii.py`, and `./p4lottery` CLI runs against `HEAD` (`a7b23f5`).
  - **Missing / narrowed:**
    - No separate story files for 10.1–10.4 (`story_file: null`; requirements live in `tickets.toml` and the epic file).
    - No run folders (`<type>-*/`) or companions listed in the epic file.
    - No session logs available; process-lesson analysis from session transcripts is skipped.
    - `bmad-review` was not invoked as a separate sub-agent pass; diff-scope review lenses (adversarial, edge-case, verification-gap) were run inline over the 6 epic commits and consolidated with the per-story Review Triage Logs.

## Findings

### Aggregate views

1. **Architecture delta — Clean leaf dependency in `engine/i18n`; no circular imports introduced**
   - **Source:** `engine/i18n/__init__.py` (commits `d8b8bd2`, `c24418f`, `c517a7b`); `engine/cli/main.py` (commits `c24418f`, `10d1ade`, `c517a7b`); `engine/cli/commands/*.py` and `engine/modules/*.py` (commit `10d1ade`).
   - **Observation:** `engine/i18n/__init__.py` imports only standard library modules, `yaml`, and `engine._paths.PROJECT_ROOT`. CLI commands and statistical modules depend on `engine.i18n` one-way via `t()`, `resolve_locale()`, `set_locale()`, and `set_cli_locale_override()`. No layering violations or circular imports were introduced.
   - **Disposition:** Accept as-is. **Upstream lesson:** None.

2. **Size growth — Six YAML catalogs tripled in line count (217 -> 650 lines each); `suggest.py` stands at 1,183 lines**
   - **Source:** `git_evidence.py` + `wc -l`:
     - `engine/i18n/locales/{en,pt_br,zh_cn,es,fr,de}.yaml`: **650 lines** each (+433 lines in `10d1ade`, 0 net in `fbaae27`).
     - `tests/test_i18n.py`: **751 lines** (+138 in `d8b8bd2`, +64 in `c24418f`, +164 in `10d1ade`, +84 in `c517a7b`, +104 in `fbaae27`; 89 tests).
     - `engine/cli/commands/suggest.py`: **1,183 lines** (+27 net in `10d1ade`).
     - `README.md` / `README.zh-CN.md`: **662 lines** each (+2 in `README.md`, +662 in `README.zh-CN.md` in `c201838`).
   - **Observation:** The 650-line YAML catalogs are structurally flat and parity-guarded; `tests/test_i18n.py` is well-organized by concern. `engine/cli/commands/suggest.py` was already over 1,100 lines prior to this epic and grew by 27 net lines during 10.3.
   - **Disposition:** Accept as-is for catalogs and `tests/test_i18n.py`; Defer splitting `suggest.py` to a dedicated CLI refactor. **Upstream lesson:** None.

3. **Duplication map — `P4_LOCALE` prefix-loop duplication introduced in 10.2 and remediated in 10.5**
   - **Source:** `engine/i18n/__init__.py` (introduced in `c24418f`, unified via `normalize_locale(..., default=None)` in `c517a7b`).
   - **Observation:** Story 10.2 duplicated the prefix-matching loop inside `resolve_locale()` for `P4_LOCALE`. Story 10.5 eliminated the duplication by adding an optional `default` parameter to `normalize_locale()` so both `--locale` and `P4_LOCALE` share one code path.
   - **Disposition:** Accept as-is (resolved within the epic). **Upstream lesson:** None.

4. **Pattern divergence — Hardcoded English remains in `detect_patterns.py` views 3 and 4**
   - **Source:** `engine/cli/commands/detect_patterns.py:434-475`; [story-10.6-plan](tickets/story-translate-untranslated-pt-br-strings-and-add-a-parity-check-plan.md#L18-L25); `_bmad-output/initiative-lottery-engine/deferred-work.md`.
   - **Observation:** `detect_patterns.py` prints hardcoded English f-strings for views 3 and 4 (`VIEW 3: TARGET-MOMENT...`, `VIEW 4: TWIN ASTRONOMICAL MOMENTS REPLAY...`) and never calls `t()` for `detect_patterns.view3_title` through `view5_title`, even though those keys exist in all six YAML catalogs. This predates 10.6 and was logged in `deferred-work.md`.
   - **Disposition:** Defer (tracked in `deferred-work.md`). **Upstream lesson:** Add a catalog-key usage check or wire remaining views when translating a command's catalog keys.

5. **Spec-to-implementation reconciliation — `R1`, `R2`, and all `Done when` criteria met; `config_locale` has no CLI caller**
   - **Source:** `tickets.py trace` (`clean: true`); [story-10.5-plan](tickets/story-locale-normalization-one-code-path-for-locale-and-p4-locale-plan.md#L47); `docs/user_guides/i18n.md`.
   - **Observation:** All declared requirements (`R1`, `R2`) and `Done when` checks are satisfied. Story 10.5's review surfaced that `resolve_locale(config_locale=...)` has no caller in `engine/` (no CLI command reads a config key for locale), which is now accurately documented in `docs/user_guides/i18n.md`.
   - **Disposition:** Accept as-is. **Upstream lesson:** None.

### Diff-scope review lenses (inline) & carried-forward review items

6. **Process / review-depth gap — `risk: medium` on Story 10.5 did not trigger thorough review**
   - **Source:** [epic-cli-internationalization-multilingual-repository-documentation.md](epic-cli-internationalization-multilingual-repository-documentation.md#L49); [story-10.5-plan](tickets/story-locale-normalization-one-code-path-for-locale-and-p4-locale-plan.md#L10-L13) (`risk: medium`, `review: quick`, `review_source: pinned`, `lenses_ran: [quick]`).
   - **Observation:** The epic Notes explicitly asked whether setting `risk: medium` on Story 10.5 would trigger thorough review under `thorough_review = "high-risk"`. The 10.5 plan confirms the orchestrator pinned `review: quick` (one lens).
   - **Disposition:** Defer (process decision for the user: either use `risk: high` on tickets needing thorough review, or change `thorough_review` policy). **Upstream lesson:** Document the exact `risk` threshold that triggers `thorough_review` in `BMAD.md` / loop docs.

7. **Verification gap — Native-speaker review not performed on `README.zh-CN.md` and `pt_br` `detect_patterns` titles**
   - **Source:** [story-10.4-plan](tickets/story-simplified-chinese-readme-zh-cn-md-language-switcher-plan.md#L119); [story-10.6-plan](tickets/story-translate-untranslated-pt-br-strings-and-add-a-parity-check-plan.md#L70).
   - **Observation:** Automated parity, placeholder, link, anchor, and English-text checks all pass, but scientific terminology in `README.zh-CN.md` and the seven translated `pt_br` `detect_patterns` titles have not been reviewed by native speakers.
   - **Disposition:** Defer (accepted residual risk). **Upstream lesson:** None.

## Behavior verification

Verification executed against `HEAD` (`a7b23f5`):

- `uv run --frozen --no-sync pytest tests/test_i18n.py tests/test_readme_language_switcher.py tests/test_cli_suggest_kelly.py -q`: **98 passed** in 11.17s.
- `python3 scripts/check_no_pii.py`: **PASSED** (exit 0).
- Live CLI `--locale` overriding `P4_LOCALE`: `P4_LOCALE=fr ./p4lottery --locale de games` rendered the German table (`Globales Lotterie-Register`, `Preis`, `Verfügbar`).
- Live CLI `P4_LOCALE` fallback: `P4_LOCALE=zh_cn ./p4lottery games` rendered the Simplified Chinese table (`全球彩票注册表`, `名称`, `格式`, `价格`, `状态`, `可用`).
- Live CLI JSON stability across locales: `diff -u <(./p4lottery --locale en quick --game us/powerball --json --seed 42) <(./p4lottery --locale zh_cn quick --game us/powerball --json --seed 42)` exited 0 (`JSON IDENTICAL`).

## Previous-retro follow-through

From [epic-hypergeometric-odds-tax-calculators-offline-paper-retrospective.md](../epic-hypergeometric-odds-tax-calculators-offline-paper/epic-hypergeometric-odds-tax-calculators-offline-paper-retrospective.md):

1. **Extract `PrintSlips` / `GameSlips` out of `web/src/ui/components.tsx`** (Owner: Dev (`web/`)) — **No evidence found in Epic 10** (outside Epic 10 CLI/docs scope).
2. **Manual iOS Safari verification before public launch & update `en-US` `xray.print` copy** (Owner: QA / Maintainer) — **No evidence found in Epic 10** (outside Epic 10 CLI/docs scope).
3. **Carried-forward from Epic 8: Track existing deferred-work entries in `_bmad-output/initiative-lottery-engine/deferred-work.md`** (Owner: Dev (`web/`)) — **No evidence found of completion in Epic 10** (outside Epic 10 scope).

## Action items

No blocking `fix now` items were found. Proposed deferred / process items (awaiting human prioritization):

1. **Wire `detect_patterns.py` views 3–5 to `engine.i18n.t()`** — Owner: Dev (`engine/`). Replace hardcoded English f-strings at `engine/cli/commands/detect_patterns.py:434` and `:465` with the existing `detect_patterns.view3_title`–`view5_title` catalog keys (Finding #4; tracked in `deferred-work.md`).
2. **Clarify `thorough_review` policy vs `risk: medium`** — Owner: Maintainer / Loop Operator. Story 10.5 (`risk: medium`) ran with `review: quick` under `thorough_review = "high-risk"`; decide whether to use `risk: high` for CLI-startup/data-touching tickets or lower the policy threshold (Finding #6).

## Decision records

- **Proposed (not written — headless run):**
  1. **Map Traditional Chinese tags (`zh-TW`, `zh-HK`, `zh_Hant`) to the Simplified Chinese (`zh_cn`) catalog** — Source: [story-10.5-plan](tickets/story-locale-normalization-one-code-path-for-locale-and-p4-locale-plan.md#L61), commit `c517a7b`, governs `R1`. Documents the trade-off to serve Simplified Chinese rather than falling back to English until a dedicated Traditional Chinese catalog is added. Proposed for human approval; no ADR file was written.
  2. **Propagate root `--locale` via module-level `_cli_locale_override` restored on Click context close** — Source: [story-10.2-plan](tickets/story-global-locale-l-flag-p4-locale-environment-fallback-on-p4lot-plan.md#L36), commit `c24418f`, governs `R1`. Documents why `main_callback` uses `set_cli_locale_override()` paired with `ctx.call_on_close(_restore_locale)` instead of `click.get_current_context(silent=True)` (which returned `None` inside subcommands under Typer's `CliRunner`). Proposed for human approval; no ADR file was written.

## Acceptance verdict

- **Verdict:** `accepted-with-open-items`
- **Criteria:** `declared` (from [epic-cli-internationalization-multilingual-repository-documentation.md](epic-cli-internationalization-multilingual-repository-documentation.md))
- **Evidence:**
  - Every story of this epic is `done` (6/6; `pending_tickets` empty).
  - Every catalog has the same keys and placeholders, and the parity test passes (650 lines each across `en`, `pt_br`, `zh_cn`, `es`, `fr`, `de`; 98 tests pass).
  - `--locale` overrides `P4_LOCALE` (verified in `tests/test_i18n.py` and live `./p4lottery` execution).
  - JSON output is identical in every locale (verified in `tests/test_i18n.py` and live `diff -u` of `quick --json` in `en` vs `zh_cn`).
  - `README.md` and `README.zh-CN.md` link to each other with reciprocal switchers (`tests/test_readme_language_switcher.py` passes).
  - Boundaries honored: no documents other than `README.zh-CN.md` were translated; `python3 scripts/check_no_pii.py` exits 0.
  - Open items are non-blocking deferred/process items (`detect_patterns.py` views 3–4 hardcoded English, `thorough_review` policy threshold, native-speaker copy review, two proposed ADRs).

## Open questions

1. Should `thorough_review` in the loop configuration be changed to include `risk: medium`, or should tickets touching every CLI start be marked `risk: high`?
2. Should the two proposed ADRs (Traditional Chinese -> `zh_cn` mapping; `_cli_locale_override` + `ctx.call_on_close` propagation) be written to `docs/adr/`?

## Assumptions

- **Headless mode (`-H`):** Ran without interactive confirmations or team discussion.
- **Epic resolution:** Resolved `epic-cli-internationalization-multilingual-repository-documentation` directly from the invocation argument to `_bmad-output/initiative-lottery-engine/tickets/epic-cli-internationalization-multilingual-repository-documentation/`.
- **Diff ranges:** Isolated each story's diff range as `<baseline>..<merge>^2` to exclude unrelated `scripts/` and Epic 9 commits interleaved on `main`.
- **Machine verdict:** Rendered `accepted-with-open-items` on the evidence alone with no human override.
- **Proposed items and ADRs:** All action items and candidate ADRs are proposed only; no code, ticket, status, or ADR file was written.
