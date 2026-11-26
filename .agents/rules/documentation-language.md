# Documentation Language Policy (English Primary)

**STRICT RULE — ENGLISH IS THE PRIMARY LANGUAGE FOR REPOSITORY DOCUMENTATION**:

1. **Primary English Standard**: `README.md`, `AGENTS.md`, `CONTEXT.md`, ADRs (`docs/adr/`), architecture guides, reference manuals (`docs/reference/`), user guides, agent rules (`.agents/rules/`, `docs/agents/`), and code documentation/docstrings must be written primarily in **English**.
2. **Jurisdiction-Specific Proper Nouns**: Official local lottery names and domain terms (e.g., *Lotofácil*, *Mega-Sena*, *Caixa Econômica Federal*, *Teimosinha*, *Quina*, *Quadra*, *EuroMillions*) may be preserved in their original language with English context where helpful.
3. **Permitted Exceptions (Reports & Language Parameters)**:
   - Analytical/draw reports under `reports/<country_code>/` may be written in a local/regional language (e.g., Portuguese for `reports/br/`) when intended for local players or regional distribution.
   - Any generated output, narrative, or exported report may use a non-English language when explicitly requested by the user or controlled via a language parameter (e.g., `--lang` / language config).
   - Historical chat transcripts or raw external clippings in `docs/sessions/` or `docs/gemini-session/` are exempt from retroactive translation.
4. **No Mixed-Language Sections in Core Docs**: Never introduce non-English sections into `README.md` or core English reference docs. See `docs/agents/documentation-language.md`.
