# Documentation Language Policy

Canonical language standard for repository documentation, technical guides, and generated reports.

## 1. Core Documentation (English Primary)

Write all primary repository documentation in **English**:

- Root documentation: `README.md`, `AGENTS.md`, `CONTEXT.md`, `CHANGELOG.md`
- Architecture & governance: `docs/adr/`, `docs/agents/`, `.agents/rules/`
- Reference manuals & guides: `docs/reference/`, `docs/filters/`, `docs/user_guides/`, `docs/wiki/`
- Code comments, docstrings, CLI help text, and commit messages

**Domain Proper Nouns**: Keep official regional lottery names and mechanics in their original language while writing surrounding prose in English. Examples include *Lotofácil*, *Mega-Sena*, *Teimosinha*, and *Caixa Econômica Federal*.

## 2. Permitted Non-English Exceptions

The repository permits non-English content in four cases:

1. **Localized Reports (`reports/`)**: Draw forecasts, syndicate summaries, and narrative reports under `reports/<country_code>/` may use the target audience's language. For example, `reports/br/` may use Portuguese.
2. **Explicit Language Parameter / User Request**: Commands, templates, and agent workflows may generate localized output when a user requests another language. They may also localize output via a language parameter.
3. **Archived Transcripts & Clippings**: Historical session logs (`docs/sessions/`, `docs/gemini-session/`) and raw external clippings (`docs/raw/`, `docs/research/clippings/`) do not need retroactive translation.
4. **Legacy Wiki Reports (Migration Debt)**: Historical Portuguese reports in `docs/wiki/04-reports-and-forecasts/` remain tolerated until a contributor migrates them to `reports/<country_code>/`. Do not add new non-English files there.

## 3. Maintenance Guidelines

- Write every new section in `README.md` and other English docs in English. Never mix languages in the same document.
- Write all Mermaid diagram labels in English docs in English.
- When translating or updating legacy non-English reference docs in `docs/reference/` or `docs/`, preserve mathematical formulas, CLI commands, and official proper nouns accurately.
