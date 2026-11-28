# Documentation Language Policy (English Primary)

**STRICT RULE — ENGLISH IS THE PRIMARY LANGUAGE FOR REPOSITORY DOCUMENTATION**:

1. **Primary English Standard**: Write all core repository documentation primarily in **English**:
   - Root docs: `README.md`, `AGENTS.md`, `CONTEXT.md`
   - Governance and guides: ADRs (`docs/adr/`), architecture guides, reference manuals (`docs/reference/`), user guides, and agent rules (`.agents/rules/`, `docs/agents/`)
   - Code documentation and docstrings
2. **Jurisdiction-Specific Proper Nouns**: Keep official local lottery names and domain terms in their original language, with English context when helpful. Examples include *Lotofácil*, *Mega-Sena*, *Caixa Econômica Federal*, *Teimosinha*, *Quina*, *Quadra*, and *EuroMillions*.
3. **Permitted Exceptions (Reports & Language Parameters)**:
   - Analytical and draw reports under `reports/<country_code>/` may use a local or regional language for local players (for example, Portuguese for `reports/br/`).
   - Generated outputs, narratives, and exported reports may use a non-English language when the user requests it.
   - Commands and workflows may also select another language via a language parameter (for example, `--lang` or language config).
   - Historical chat transcripts and raw external clippings in `docs/sessions/` or `docs/gemini-session/` are exempt from retroactive translation.
4. **No Mixed-Language Sections in Core Docs**: Never add non-English sections to `README.md` or core English reference docs. See `docs/agents/documentation-language.md`.
