# Documentation Style Policy (ASD-STE100 + Scientific Rigor)

**STRICT RULE — WRITE ASD-STE100 PROSE WITH SCIENTIFIC ACCURACY**:

## 1. Scope and Exceptions

Apply this rule to all primary English documentation:

- Root files: `README.md`, `AGENTS.md`, `CONTEXT.md`, `CHANGELOG.md`
- Architecture and governance: `docs/adr/`, `docs/agents/`, `.agents/rules/`, `docs/architecture/`
- Guides, filters, TUI, and manuals: `docs/reference/`, `docs/filters/`, `docs/tui/`, `docs/user_guides/`, `docs/wiki/`
- Code help: docstrings, CLI `--help` text, and error messages

These archival or working sources are exempt from strict ASD-STE100 and Vale enforcement:

- Localized or narrative reports in `reports/<country_code>/`
- Archived transcripts and raw clippings in `docs/sessions/`, `docs/gemini-session/`, and `docs/raw/`
- Working and archival directories: `docs/wayfinder/`, `docs/research/`, `docs/versions/`, and `docs/memory/`
- Verbatim quotes from external papers or standards

CI fails only on `error`-level alerts (`ASD-STE100.ScientificHype` and `Vale.Avoid`). All other Vale rules report warnings or suggestions.

## 2. ASD-STE100 Prose Rules

Follow these rules in all explanatory and procedural text:

- Use **active voice**. Name the actor that performs the action.
- Use **simple tenses** (imperative for procedures, simple present for facts, simple past for completed events).
- Limit **procedural sentences to 20 words** (one instruction per sentence).
- Limit **descriptive sentences to 25 words**.
- Use **one word for one meaning**. Keep terminology consistent across each document.
- Remove filler phrases, idioms, and vague qualifiers.
- Use **vertical lists** for 3 or more items, conditions, or steps.

## 3. Technical Names (TN) and Technical Verbs (TV) Exemption

Keep exact mathematical, statistical, combinatorial, software, and lottery terms as approved **Technical Names (TN)** and **Technical Verbs (TV)**. Never replace precise scientific terms with vague plain-English substitutes. Apply ASD-STE100 to the surrounding prose.

Approved domain categories include:

- **Probability and Statistics**: `hypergeometric distribution`, `chi-square test`, `p-value`, `null hypothesis`, `confidence interval`, `Bayesian posterior`, `Markov chain`, `Shannon entropy`, `z-score`, `variance`, `Monte Carlo simulation`, `expected value (EV)`, `ROI`, `binomial distribution`, `Poisson distribution`, `goodness-of-fit`
- **Combinatorics and Optimization**: `covering design`, `wheel`, `t-design`, `Steiner system`, `combinatorial reduction`, `Pareto front`, `objective function`, `cardinality`
- **Technical Verbs (TV)**: `backtest`, `simulate`, `resample`, `normalize`, `calibrate`, `ingest`, `parse`, `serialize`, `dispatch`, `validate`
- **Software and Engineering**: `CLI`, `API`, `adapter`, `hook`, `schema`, `SQLite`, `pytest`, `Playwright`, `ADR`, `PII`, `exit code`, `p4lottery`
- **Domain Proper Nouns**: `Mega-Sena`, `Lotofácil`, `Quina`, `Lotomania`, `Dupla Sena`, `Dia de Sorte`, `Powerball`, `EuroMillions`, `Teimosinha`, `Caixa Econômica Federal`

Update `.vale/styles/config/vocabularies/TechnicalNames/accept.txt` when you add new approved terms.

## 4. Scientific Rigor

- State sample sizes ($N$), date or draw ranges, confidence levels, assumptions, and known limits.
- Separate **mathematical properties** (exact identities), **empirical results** (out-of-sample backtests), and **heuristic methods** (exploratory scoring).
- Never claim or imply a statistical edge without significant out-of-sample evidence.
- Keep formulas, symbols, units, notation, and citations exact.
- Distinguish correlation from causation.

See `docs/agents/documentation-style.md` for full guidance and before/after examples.
