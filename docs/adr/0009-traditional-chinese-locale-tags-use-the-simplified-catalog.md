# ADR-0009: Traditional Chinese Locale Tags Use the Simplified Catalog

| Field         | Value                    |
| ------------- | ------------------------ |
| Status        | **Accepted**             |
| Date          | 2026-12-06               |
| Deciders      | Operator D (sole author) |
| Supersedes    | —                        |
| Superseded by | —                        |

---

## Context

The CLI ships six catalogs: `en`, `pt_br`, `zh_cn`, `es`, `fr` and `de`. The function `normalize_locale` in `engine/i18n/__init__.py` maps a locale tag to a catalog. It matches the language prefix only (`_LOCALE_PREFIX_MAP`).

A Traditional Chinese tag such as `zh-TW`, `zh-HK` or `zh_Hant` starts with `zh`. It therefore selects `zh_cn`, the Simplified Chinese catalog. The epic review of story 10.5 found this and no test covered it.

The project has no Traditional Chinese catalog. A new catalog needs a native-speaker review that the project cannot do now.

## Options Considered

### Option A — Map every `zh` tag to `zh_cn` (chosen)

- A Traditional Chinese reader gets Chinese text in a different script variant.
- Most Traditional Chinese readers can read Simplified Chinese. They cannot read English text more easily.
- No code change. The behavior is documented and tested.

### Option B — Send Traditional Chinese tags to `en`

- The text is in a language that the user may not choose.
- It needs a script check in `normalize_locale`, which adds a second rule to one function.

### Option C — Add a `zh_tw` catalog now

- It gives the best result for the reader.
- It adds 650 lines of YAML for each new catalog and needs a native-speaker review.

## Decision

Option A. The tags `zh-TW`, `zh-HK` and `zh_Hant` select `zh_cn`. Tests cover the three tags (`tests/test_i18n.py`). The guide `docs/user_guides/i18n.md` states this behavior.

## Consequences

- A Traditional Chinese user reads Simplified Chinese text and receives no warning.
- Add a `zh_tw` catalog and a prefix rule for `zh-TW`, `zh-HK` and `zh_Hant` when a native-speaker review is available. That change supersedes this ADR.
- The mapping does not depend on any lottery game. It applies to every game.
- Source: story 10.5 (commit `c517a7b`). Requirement R1 of epic 10.
