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
   - Historical chat transcripts (`docs/sessions/`, `docs/gemini-session/`) and raw external clippings (`docs/raw/`) are exempt from retroactive translation.
   - Historical Portuguese reports in `docs/wiki/04-reports-and-forecasts/` remain tolerated as migration debt until moved to `reports/<country_code>/`.
   - The file `README.zh-CN.md` is a Simplified Chinese translation of `README.md`. The language switcher line on the first line of `README.md` links to it.
4. **No Mixed-Language Sections in Core Docs**: Never add non-English sections to `README.md` or core English reference docs. The switcher line and `README.zh-CN.md` are permitted exceptions. Write Mermaid diagram labels in English docs in English. See `docs/agents/documentation-language.md`.
