## Agent skills

### Issue tracker

Issues live as local markdown files under `.scratch/<feature-slug>/`, matching the existing convention. See `docs/agents/issue-tracker.md`.

### Triage labels

Default canonical label vocabulary (`needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`). See `docs/agents/triage-labels.md`.

### Domain docs

Single-context — one `CONTEXT.md` + `docs/adr/` at the repo root. See `docs/agents/domain.md`.

### UX & Design contracts

Two-file living UX contract at the repo root — `DESIGN.md` (visual identity, adaptive Light/Dark tokens, CLI/TUI parity) and `EXPERIENCE.md` (IA, Jimmy's journeys, voice/tone, states, accessibility). No separate `UX.md`. Visual archives live in `_bmad-output/initiative-lottery-engine/ux-lottery-engine-2026-11-26/`.

### BMAD Customization Register

Every change to the BMAD method or to `bmad-loop` is listed in `BMAD.md` at the repo root. Read it before you edit `_bmad/custom/`, `.agents/skills/`, `.bmad-loop/`, or the dev-model router in `scripts/bmad_loop_router.py`. Add or update its register row in the same commit as the change. Keep machine-specific values in git-ignored files (`*.user.toml`, `.bmad-loop/*.local.toml`).

### Privacy & No-PII Policy (Zero Personal Identifiable Information)

**STRICT RULE — NEVER PERSIST OR COMMIT PII IN REPOSITORY FILES**:
1. **No Real PII in Tracked Files**: Never write, persist, or commit real user Personal Identifiable Information (PII) in tracked files.
   - Forbidden PII:
     - Real birth dates (`YYYY-MM-DD`), full names, and government IDs (CPF/SSN)
     - Personal addresses, exact home GPS coordinates, emails, and phone numbers
     - Personal bankroll or account identifiers
   - Covered paths:
     - Source code (`engine/`, `desktop/`, `cockpit/`, `tui/`) and unit tests (`tests/`)
     - YAML configs (`*.yaml`), documentation (`docs/`), and committed reports (`reports/`)
2. **Use Generic Mock Examples Only**: Use approved generic mocks whenever examples require personal numerology or esoteric inputs. This covers example configs (`personal.example.yaml`, `*_backtest.yaml`), fallback defaults, docstring examples, report examples, and unit test fixtures:
   - Generic mock names: `"JANE DOE"`, `"JOHN DOE"`, `"TEST USER"`, `"GEMINI ENGINE"`, `"TREVO DA SORTE"`
   - Generic mock birth dates: `"1990-01-01"` (canonical default) or synthetic test fixtures (`"2000-04-16"`, `"1990-05-01"`, `"1985-05-15"`)
3. **Runtime & Local-Only PII Input**: Pass real user parameters only at runtime via CLI flags (`--birth-date`, `--full-name`). Otherwise, store them in git-ignored local files (`personal.local.yaml`, `*.local.yaml`, `lottery_personal.toml`).
4. **Redact PII in Exported Reports, Logs, and Guardrail**: Any file written to disk via `--export-md`, JSON/CSV exports, `data/*.jsonl` logs (such as `ticket_log.jsonl`), `.scratch/`, or `reports/` must redact raw PII (`[REDACTED PII]`). The repository runs `python3 scripts/check_no_pii.py` in `.git/hooks/pre-commit` and `pytest`. See `docs/agents/pii-policy.md`, `.agents/rules/no-pii.md`, and `personal.example.yaml`.
5. **Blocklist Maintenance (Mandatory for Agents)**: A user can share a real name, birth date, birthplace, address, or ID in a session. Add the terms to `.pii-blocklist.local` in the same turn. Add the `YYYY-MM-DD`, `DD/MM/YYYY`, and `YYYYMMDD` forms of each date. Then run `python3 scripts/check_no_pii.py` and report the hits without printing any term. This applies to third-party data and to data in a handoff file. Never bypass a hook, rewrite history, or edit the scanner without the user's approval. See section 7 of `docs/agents/pii-policy.md`.

### Global Game Compatibility & Jurisdiction Isolation

**STRICT RULE — UNIVERSAL LOTTERY COMPATIBILITY & JURISDICTION ISOLATION**:
1. **Universal Core Architecture (Zero Hardcoded Assumptions)**: Keep every feature game-agnostic and bind it to abstract contracts (`DrawRules`, `GameDefinition`, `LotteryAdapter`).
   - Scope: filters, generators, analyzers, wheel algorithms, UI dashboards, export tools, CLI commands, and strategies.
   - Forbidden core assumptions: pool size $N=60$, pick count $k=6$, 1-based indexing, single-draw events, fixed ticket costs, or absent bonus balls.
2. **Modular Jurisdiction & Game Structuring**: Isolate jurisdiction-specific rules, APIs, and syndicate mechanics under `engine/adapters/<country_code>/` (e.g., `engine/adapters/br/` for Caixa Loterias, `engine/adapters/us/`, `engine/adapters/eu/`). Shared national rules belong in `<jurisdiction>_base.py` (e.g., `caixa_base.py`), while game-specific rules live in `<game_slug>.py`.
3. **Pluggable Feature Overrides (Hook Pattern)**: Provide pluggable hook or parameter overrides with analytical fallbacks instead of scattered inline conditionals. Use hooks for game-specific behavior:
   - Lotomania 00-99 mirroring and Lotofácil high-density clustering
   - Dupla Sena dual draws, Dia de Sorte Month of Luck, and Powerball bonus pool
4. **Multi-Archetype Support & Verification Bar**: Support all global lottery archetypes:
   - Sparse single-pool, high-density single-pool, and multi-pool or bonus ball
   - Zero-indexed pools, multi-draw games, categorical attributes, and multiple bets
   Validate every new or modified feature across at least 3 distinct game archetypes. Example set: Mega-Sena 6/60, Lotofácil 15/25, and Powerball 5/69+1/26. See `docs/agents/game-compatibility.md`, `.agents/rules/game-compatibility.md`, and `docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md`.

### Reports Organization & Naming Rules

**STRICT RULE — JURISDICTION HIERARCHY & TAXONOMY**:
1. **Directory Structure**: Reports must be structured by jurisdiction and game under `reports/<country_code>/<game_slug>/` (or `reports/<country_code>/studies/`, `reports/<country_code>/teimosinha/`). Never write loose, unorganized reports directly to `reports/`.
2. **Standard File Taxonomy**:
   - Target draw reports: `draw-<ID>-<type>.md` (e.g. `draw-3690-resonance.md`, `draw-3027-cycle.md`, `draw-7117-unfolded-bets.md`)
   - Strategy presets: `strategy-<name>.md` (e.g. `strategy-random-forest.md`, `strategy-bayesian.md`)
   - Narrative examples: `story.example.md`
   - Empirical studies: `reports/<country_code>/studies/<topic>.md`
   - Recurring syndicate runs: `YYYY-MM-DD_<subtype>.md`
3. **Zero Redundant Prefixes**: Never prefix files with `<game_slug>_` when already residing within `<game_slug>/`.
4. **Git Maintenance & PII Bar**: Curated markdown reports are tracked in version control. Ephemeral local drafts (`*.local.*`, `*.tmp.*`, `.scratch/`) are git-ignored. All committed reports must strictly comply with the No-PII policy (`python3 scripts/check_no_pii.py`). See `docs/agents/reports.md` and `.agents/rules/reports.md`.

### Single Canonical CLI Policy (`p4lottery` / `lottery`)

**STRICT RULE — `p4lottery` IS THE ONLY CLI UTILITY IN THIS PROJECT**:
1. **No Standalone or Parallel CLIs**: Never create separate CLI utilities, standalone root-level entrypoints (e.g., `cli.py`, `lottery-omni-generator`), or shadow top-level packages (`core/`, `combinatorics/`, `db/`) outside `engine/`. `./p4lottery` (and its Python package entrypoint alias `lottery` in `engine/cli/main.py`) is the single canonical CLI utility for the entire repository.
2. **Embed Engine Features into `p4lottery`**: Integrate every new engine capability directly into `engine/` (`engine/cli/`, `engine/modules/`, `engine/strategies/`, `engine/wheels/`) and expose it through `./p4lottery` (`lottery`). This includes prediction strategies, statistical or contextual scorers, combinatorial wheel algorithms, budget reduction modes, and data ingestion modules.
3. **Targeted Scripts vs. CLI Engine**: Put targeted tasks outside the core CLI engine in isolated scripts under `scripts/` (or `.scratch/` for ephemeral experiments). Examples include repository guardrails and one-off benchmarks. Browser dispatchers live in `engine/modules/dispatch/` and run through `./p4lottery dispatch`. Never create a competing CLI.
4. **Skills Orchestrate `p4lottery`**: Implement agent workflows and multi-step pipelines as Agent Skills under `.agents/skills/` that invoke `./p4lottery` (`lottery`). Examples include `.agents/skills/lottery-omni-generator/SKILL.md`, `lottery-suggest`, `lottery-wheel`, `lottery-backtest`, `lottery-analyze`, and `lottery-scan`. See `docs/agents/cli-policy.md` and `.agents/rules/cli-policy.md`.

### Browser Dispatch & Playwright Automation Policy

**STRICT RULE — ASSISTED BROWSER DISPATCH FOR CAIXA LOTERIAS**:
1. **Canonical Browser Dispatchers**: Use `./p4lottery dispatch --game <id>` (registry in `engine/modules/dispatch/`) to automate, dispatch, or inject generated bets via Playwright. Today the only dispatcher is Caixa Loterias (`br/*`); run `./p4lottery dispatch --list` for games and options. Pass `--file <path_to_bets.json>` or dynamic presets for `br/*` registry games (such as `br/mega-sena`, `br/lotofacil`, and `br/quina`).
2. **Human-in-the-Loop Architecture (Assisted, Never Autonomous)**: The script runs interactively with a visible browser (`headless=False`) and persistent profile default `--profile-dir .scratch/browser_session`. It pauses for the user to authenticate (CPF/password) and confirm payment. It does NOT bypass credentials, solve CAPTCHAs, or execute financial transactions autonomously; it merely automates mechanical number-filling on the bet slip.
3. **Jurisdiction Scoping**: Each dispatcher serves one jurisdiction and keeps its URLs, selectors, prices, and options inside its own module. `engine/modules/dispatch/caixa.py` targets Caixa Econômica Federal (Brazil) only. Add a new `Dispatcher` subclass for each other jurisdiction. It must keep the safeguards above. Use manual mark sheets when no dispatcher exists. See `docs/agents/browser-dispatch.md` and `.agents/rules/browser-dispatch.md`.

### Documentation Language Policy (English Primary)

**STRICT RULE — ENGLISH PRIMARY FOR `README.md` & CORE DOCS**:
1. **Primary English Standard**: Write core documentation primarily in **English**. This covers `README.md`, `AGENTS.md`, `CONTEXT.md`, ADRs (`docs/adr/`), reference manuals (`docs/reference/`), guides, and agent rules. Keep official regional lottery names (*Lotofácil*, *Mega-Sena*, *Teimosinha*) as proper nouns. Never mix non-English sections into `README.md` or core English docs.
2. **Permitted Exceptions**: Reports under `reports/<country_code>/` may use a regional language when appropriate. Generated outputs and reports may also use another language when a language parameter or user preference requests it. Historical session transcripts (`docs/sessions/`, `docs/gemini-session/`) and raw external clippings (`docs/raw/`) are exempt from retroactive translation. Historical Portuguese reports in `docs/wiki/04-reports-and-forecasts/` remain tolerated until migrated to `reports/<country_code>/`. The file `README.zh-CN.md` is a Simplified Chinese translation of `README.md`. The first line of `README.md` holds the language switcher that links to it. Write Mermaid diagram labels in English docs in English. See `docs/agents/documentation-language.md` and `.agents/rules/documentation-language.md`.

### Documentation Style Policy (ASD-STE100 + Scientific Rigor)

**STRICT RULE — ASD-STE100 PROSE WITH SCIENTIFIC ACCURACY**:

1. **ASD-STE100 Prose**: Write core English documentation in **ASD-STE100 Simplified Technical English**:
   - Use active voice and simple tenses.
   - Limit procedural sentences to 20 words (one instruction per sentence).
   - Limit descriptive sentences to 25 words.
   - Use one word for one meaning.
   - Use vertical lists for 3 or more items.
2. **Technical Names Exemption (TN/TV)**: Keep exact mathematical, statistical, combinatorial, software, and lottery terms as approved Technical Names (TN) and Technical Verbs (TV). Apply ASD-STE100 to the surrounding prose. Update `.vale/styles/config/vocabularies/TechnicalNames/accept.txt` when you add new approved terms.
3. **Scientific Rigor**:
   - State sample sizes ($N$), assumptions, confidence levels, and known limits.
   - Separate mathematical properties, empirical results, and heuristic methods.
   - Keep formulas, units, notation, and citations exact.
   - Distinguish correlation from causation.
   - Never claim a statistical edge without significant out-of-sample evidence.
4. **Scope and Exceptions**: Apply this rule to core Markdown docs (`README.md`, `AGENTS.md`, `CONTEXT.md`, `CHANGELOG.md`, `docs/adr/`, `docs/agents/`, `.agents/rules/`, `docs/architecture/`, `docs/reference/`, `docs/filters/`, `docs/tui/`, `docs/user_guides/`, `docs/wiki/`), CLI help, and docstrings. CI fails only on `error`-level Vale alerts (`ASD-STE100.ScientificHype` and `Vale.Avoid`). These sources are exempt:
   - Localized or narrative reports in `reports/<country_code>/`
   - Archived transcripts and raw clippings in `docs/sessions/`, `docs/gemini-session/`, and `docs/raw/`
   - Working and archival directories: `docs/wayfinder/`, `docs/research/`, `docs/versions/`, and `docs/memory/`
   - Verbatim external quotes

See `docs/agents/documentation-style.md` and `.agents/rules/documentation-style.md` for full rules and Technical Names.

### Third-Party Content & Licensing Policy

**STRICT RULE — DO NOT COMMIT WORKS THAT THE PROJECT CANNOT REDISTRIBUTE**:
1. **No full-text copies**: Never commit a full-text copy of a third-party web page, article, vendor manual, or forum post. Write an own-words note in `docs/research/discovery/`. Keep the original in a private vault.
2. **No copy by paraphrase**: Do not rewrite a vendor manual sentence by sentence. State facts and ideas in your own structure. Compare a new document with its sources by 8-word overlap. Investigate any document above 15%.
3. **Check the license first**: Before you add a skill, a dataset, or a vendored file, read its `LICENSE` file or its `license:` field. Do not add material that forbids redistribution. The Anthropic `docx`, `pdf`, `pptx`, and `xlsx` skills are an example.
4. **Record the source**: When you add a data file, record its source and its terms of use in `THIRD_PARTY_NOTICES.md`.
5. **Ship the notices**: Each release archive holds `LICENSE` and `THIRD_PARTY_NOTICES.md`.

See `.agents/rules/third-party-content.md` and `THIRD_PARTY_NOTICES.md`.
