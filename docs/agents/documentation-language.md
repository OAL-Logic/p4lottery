# Documentation Language Policy

Canonical language standard for repository documentation, technical guides, and generated reports.

## 1. Core Documentation (English Primary)

All primary repository documentation must be written in **English**:

- Root documentation: `README.md`, `AGENTS.md`, `CONTEXT.md`, `CHANGELOG.md`
- Architecture & governance: `docs/adr/`, `docs/agents/`, `.agents/rules/`
- Reference manuals & guides: `docs/reference/`, `docs/filters/`, `docs/user_guides/`, `docs/wiki/`
- Code comments, docstrings, CLI help text, and commit messages

**Domain Proper Nouns**: Official regional lottery names and mechanics (e.g., *Lotofácil*, *Mega-Sena*, *Teimosinha*, *Caixa Econômica Federal*) should keep their official names while surrounding prose remains in English.

## 2. Permitted Non-English Exceptions

Non-English content is explicitly allowed in the following cases:

1. **Localized Reports (`reports/`)**: Draw forecasts, syndicate summaries, and narrative reports under `reports/<country_code>/` may be written in the target audience's language (for example, Portuguese for `reports/br/`).
2. **Explicit Language Parameter / User Request**: Commands, templates, or agent workflows that accept a language parameter (or when a user explicitly asks for output in another language) may generate localized output in that requested language.
3. **Archived Transcripts & Clippings**: Historical session logs (`docs/sessions/`, `docs/gemini-session/`) and raw external clippings (`docs/raw/`) do not need retroactive translation.

## 3. Maintenance Guidelines

- When adding new sections to `README.md` or existing English documentation, always write them in English—avoid mixing languages within the same document.
- When translating or updating legacy non-English reference docs in `docs/reference/` or `docs/`, preserve mathematical formulas, CLI commands, and official proper nouns accurately.
