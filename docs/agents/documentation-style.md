# Documentation Style Guide (ASD-STE100 + Scientific Rigor)

This document defines the writing standard for repository documentation. It combines **ASD-STE100 Simplified Technical English** for clarity with **scientific rigor** for mathematical and empirical accuracy.

## 1. Scope

Apply this standard to all primary English documentation. This list is the source of truth for `.vale.ini` and the CI workflow:

- Root documentation: `README.md`, `AGENTS.md`, `CONTEXT.md`, `CHANGELOG.md`
- Architecture and governance: `docs/adr/`, `docs/agents/`, `.agents/rules/`, `docs/architecture/`
- Reference manuals, filters, TUI, and guides: `docs/reference/`, `docs/filters/`, `docs/tui/`, `docs/user_guides/`, `docs/wiki/`
- Code documentation: docstrings, CLI `--help` text, and error messages

### Exceptions

These archival or working sources are exempt from strict ASD-STE100 and Vale enforcement:

- Localized or narrative reports in `reports/<country_code>/` (`reports/**`)
- Historical transcripts and raw clippings in `docs/sessions/`, `docs/gemini-session/`, and `docs/raw/`
- Working and archival directories: `docs/wayfinder/`, `docs/research/`, `docs/versions/`, and `docs/memory/`
- Verbatim quotes from external papers or standards

## 2. ASD-STE100 Core Writing Rules

Follow these rules in all explanatory and procedural prose:

1. **Use active voice.** Name the actor that performs the action.
   - *Write:* `The engine calculates the hypergeometric probability.`
   - *Avoid:* `The hypergeometric probability is calculated by the engine.`
2. **Use simple tenses.**
   - Use **imperative mood** for instructions: `Run pytest to verify the adapter.`
   - Use **simple present** for facts and descriptions: `The filter removes tickets outside the sum range.`
   - Use **simple past** for completed events: `The backtest evaluated 500 draws.`
3. **Limit sentence length.**
   - Keep **procedural sentences to 20 words or fewer** (one instruction per sentence).
   - Keep **descriptive sentences to 25 words or fewer**.
   - Keep paragraphs focused on one topic (at most 6 sentences).
4. **Use one word for one meaning.**
   - Select one term for each concept. Use that term consistently across the document.
   - Example: use `draw` instead of mixing `draw`, `contest`, and `round`.
   - Remove filler phrases (`in order to`, `it should be noted that`, `leveraging`, `seamlessly`).
5. **Use vertical lists for complexity.**
   - Format 3 or more items, conditions, or steps as a bulleted or numbered list.

## 3. Technical Names (TN) and Technical Verbs (TV) Exemption

ASD-STE100 permits domain **Technical Names (TN)** and **Technical Verbs (TV)**. Never replace precise scientific terms with vague plain-English substitutes. Apply ASD-STE100 rules to the surrounding prose.

| Category | Approved Technical Names and Verbs (Examples) |
| --- | --- |
| **Probability & Statistics** | `hypergeometric distribution`, `chi-square test`, `p-value`, `null hypothesis`, `confidence interval`, `Bayesian posterior`, `Markov chain`, `Shannon entropy`, `z-score`, `variance`, `Monte Carlo simulation`, `expected value (EV)`, `ROI`, `binomial distribution`, `Poisson distribution`, `goodness-of-fit` |
| **Combinatorics & Optimization** | `covering design`, `wheel`, `t-design`, `Steiner system`, `combinatorial reduction`, `Pareto front`, `objective function`, `cardinality` |
| **Technical Verbs (TV)** | `backtest`, `simulate`, `resample`, `normalize`, `calibrate`, `ingest`, `parse`, `serialize`, `dispatch`, `validate` |
| **Software & Engineering** | `CLI`, `API`, `adapter`, `hook`, `schema`, `SQLite`, `pytest`, `Playwright`, `ADR`, `PII`, `exit code`, `p4lottery` |
| **Domain Proper Nouns** | `Mega-Sena`, `Lotofácil`, `Quina`, `Lotomania`, `Dupla Sena`, `Dia de Sorte`, `Powerball`, `EuroMillions`, `Teimosinha`, `Caixa Econômica Federal` |

### Vale Vocabulary Synchronization

The repository enforces these style rules with Vale. Update `.vale/styles/config/vocabularies/TechnicalNames/accept.txt` when you introduce new Technical Names or Technical Verbs. Define each uncommon Technical Name on first use in a document.

## 4. Scientific Rigor Rules

Clarity must never distort scientific truth:

1. **State scope and assumptions.** Report sample size ($N$), date or draw range, significance threshold ($\alpha$), and distribution assumptions.
2. **Separate claim types clearly:**
   - **Mathematical property:** Exact identity from probability theory or combinatorics. Example: `Lotofácil has C(25, 15) = 3,268,760 combinations.`
   - **Empirical result:** Measured outcome from historical data or out-of-sample backtests. Example: `Across N = 500 draws, the chi-square test gave p = 0.42.`
   - **Heuristic or exploratory method:** Non-predictive or experimental scoring, such as numerology or pattern heuristics. Never imply a statistical edge without significant out-of-sample evidence.
3. **Preserve exact notation.** Keep mathematical equations, symbols, units, and citations accurate.
4. **Distinguish correlation from causation.** Report observed associations clearly. Do not claim causal mechanisms without proof.

## 5. Before / After Examples

<!-- vale off -->
**Before (verbose, passive, ambiguous):**
> It is worth noting that in order to leverage our advanced statistical pipeline, historical draws are ingested and subsequently analyzed via various tests so that users can potentially identify significant anomalies in the distribution.
<!-- vale on -->

**After (ASD-STE100 + Scientific Rigor):**
> The pipeline ingests historical draws and runs a chi-square goodness-of-fit test ($p < 0.05$). It flags frequency deviations from the uniform null hypothesis.

<!-- vale off -->
**Before (over-simplified, loses scientific precision):**
> The tool checks if the numbers look random enough using a math score.
<!-- vale on -->

**After (ASD-STE100 + Technical Names preserved):**
> The analyzer computes Shannon entropy and a chi-square p-value to test each draw set against a uniform distribution.

## 6. Vale Linting Setup and Usage

The repository uses **Vale** to check core English documentation against ASD-STE100 and Scientific Rigor rules. All bundled rules run offline with zero network calls.

### 6.1 What Vale Enforces

`.vale.ini` configures Vale for core Markdown files:

- Root docs: `README.md`, `AGENTS.md`, `CONTEXT.md`, `CHANGELOG.md`
- Architecture and governance: `docs/adr/`, `docs/agents/`, `.agents/rules/`, `docs/architecture/`
- Guides, filters, TUI, and manuals: `docs/reference/`, `docs/filters/`, `docs/tui/`, `docs/user_guides/`, `docs/wiki/`

`.vale.ini` explicitly excludes exempt archival and working paths:

- `reports/**`
- `docs/sessions/**`
- `docs/gemini-session/**`
- `docs/raw/**`
- `docs/wayfinder/**`
- `docs/research/**`
- `docs/versions/**`
- `docs/memory/**`

`.vale.ini` skips code scopes and LaTeX math expressions (`$...$` and `$$...$$`).

Vale enforces five offline rules in `.vale/styles/ASD-STE100/` plus one vocabulary rejection check. CI fails only on `error`-level alerts:

| Rule | Severity | What It Checks |
| --- | --- | --- |
| `ASD-STE100.ScientificHype` | error | Blocks unsubstantiated lottery-edge or profit claims. |
| `Vale.Avoid` | error | Rejects unapproved jargon and spelling variants in `TechnicalNames/reject.txt`. |
| `ASD-STE100.LLMSlop` | warning | Flags vague filler and AI-slop phrases. |
| `ASD-STE100.SentenceLength` | warning | Flags sentences that exceed 25 words. |
| `ASD-STE100.PassiveVoice` | suggestion | Flags common passive-voice verbs in technical prose. |
| `ASD-STE100.VerbosePhrases` | suggestion | Suggests concise ASD-STE100 word replacements. |

### 6.2 Install Vale

Install the `vale` binary for your operating system. See the [official Vale installation guide](https://vale.sh/docs/install/) for full platform options.

- **Linux (user tarball into `~/.local/bin/vale`):**
  ```bash
  VALE_VER="3.29.0"
  curl -fsSL "https://github.com/errata-ai/vale/releases/download/v${VALE_VER}/vale_${VALE_VER}_Linux_64-bit.tar.gz" -o /tmp/vale.tar.gz
  tar -xzf /tmp/vale.tar.gz -C /tmp vale
  mkdir -p ~/.local/bin && install -m 755 /tmp/vale ~/.local/bin/vale
  rm -f /tmp/vale /tmp/vale.tar.gz
  export PATH="$HOME/.local/bin:$PATH"
  vale --version
  ```
- **macOS (Homebrew):**
  ```bash
  brew install vale
  ```
- **Windows (`winget` or Chocolatey):**
  ```powershell
  winget install errata-ai.Vale
  # Or with Chocolatey:
  choco install vale
  ```

### 6.3 Run Vale Locally

Run `vale` from the repository root on any core documentation file or directory:

```bash
# Lint this style guide (target: 0 errors, 0 warnings, 0 suggestions)
vale docs/agents/documentation-style.md

# Lint README.md
vale README.md

# Inspect active Vale configuration, styles, and path globs
vale ls-config
```

### 6.4 TechnicalNames Vocabulary (`accept.txt` and `reject.txt`)

The `TechnicalNames` vocabulary lives under `.vale/styles/config/vocabularies/TechnicalNames/`. It separates approved domain terms from rejected variants:

- **`accept.txt`**: Preserves exact scientific, mathematical, software, and lottery terms (for example, `hypergeometric`, `p-value`, `covering design`, `Lotofácil`, `p4lottery`). Add new Technical Names here in alphabetical order.
- **`reject.txt`**: Feeds `Vale.Avoid` to reject unapproved jargon and non-standard spellings (for example, `MegaSena`, `back-test`, `p4-lottery`, `py-test`). Add forbidden variants here to enforce one word for one meaning.

### 6.5 Automated Enforcement (Pre-Commit Hook and CI)

Two automated gates run Vale on documentation changes:

- **Local pre-commit hook (`.git/hooks/pre-commit`)**: Runs `scripts/check_no_pii.py`, `scripts/check_popperian_governance.py`, and `vale` on staged core documentation files. It skips exempt directories. If `vale` is absent locally, the hook prints a warning and install link without blocking the commit.
- **GitHub Actions CI (`.github/workflows/docs-style.yml`)**: Runs `errata-ai/vale-action@v2` with `fail_on_error: true` on pushes and pull requests to `main`. CI fails only on `error`-level alerts (`ASD-STE100.ScientificHype` and `Vale.Avoid`); all other rules emit warnings or suggestions. It triggers on changes to core docs or Vale configuration, and it supports manual `workflow_dispatch` runs.

### 6.6 Optional External Packages and Inline Suppression

- **Optional `Syntaf/vale-llm-slop` sync**: `.vale.ini` includes a commented `Packages` line for `Syntaf/vale-llm-slop`. Uncomment that line in `.vale.ini`. Then run `vale sync` to download and enable those external rules.
- **Inline suppression (`<!-- vale off -->` / `<!-- vale on -->`)**: Wrap intentional anti-pattern examples in `<!-- vale off -->` and `<!-- vale on -->` HTML comments. See Section 5 for an example. Never disable Vale on normal prose. Rewrite the prose to satisfy ASD-STE100 instead.
