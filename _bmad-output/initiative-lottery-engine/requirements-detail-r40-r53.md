# Requirement detail for R40-R53 and NFR17-NFR19

Added 2026-12-06 after the PM review of epics 10 and 13-15. The EARS lines in `initiative-lottery-engine.md` state the clause. This file holds the names, thresholds and sources that the children build and verify against. The epic specs stay the contract for each epic.

## Epic 10: CLI internationalization

- R40: Locales are `en`, `pt_br`, `zh_cn`, `es`, `fr` and `de`. The global flag is `--locale`. The environment variable is `P4_LOCALE`. Each catalog is a YAML file. A parity test checks that every catalog has the same keys.
- R41: The file is `README.zh-CN.md`. The language switcher follows the GitHub convention.
- Source: epic 10 ticket and `engine/i18n/`.

## Epic 13: Anti-crowd and validation

Source: `tickets/epic-empirical-lottery-bias-remediation-anti-crowd/spec-empirical-bias-and-validation-upgrades/SPEC.md`.

- R42 (CAP-1, CAP-2, CAP-4): Each adapter exposes `payout_structure` (`parimutuel`, `hybrid` or `fixed`). A fixed-odds game never gets a positive crowd multiplier. A hybrid game labels the score as pari-mutuel top tiers only. The ticket score is the product of per-ball factors. It also flags diagonal, vertical and full-row patterns, and exact past winning combinations. Flows: `suggest`, `combo-rank`, `wheel`, `observatory`. Grid layouts tested: 10, 5 and 7 columns.
- R43 (CAP-3): The flag is `--regional-priors`. A prior carries an `unverified empirical prior` label. Priors live in the jurisdiction adapter.
- R44 (CAP-5): Uniformity uses the Joe (1993) factor (N-1)/(N-k) on chi-square, exact `chi2.sf` p-values and a Wilson-Hilferty Z-score. Serial tests are lag-1 autocorrelation and Ljung-Box Q. On Lotofacil 15/25 the adjusted chi-square is exactly 2.4 times the unadjusted statistic.
- R45 (CAP-6): Each strategy gets an exact hypergeometric hit z-score and p-value with the finite-population correction (N-k)/(N-1). The correction is Benjamini-Hochberg FDR. An optional chronological train/test split must leak no test draw into strategy selection.

## Epic 14: Observatory

Source: `tickets/epic-exploratory-global-lottery-observatory/spec-lottery-observatory/SPEC.md`, `observatory-concepts.md` and `validation-protocol.md`.

- R46 (CAP-1, CAP-2, CAP-3): Lens families are Pure Random (with entropy flavors), Weighted, Analytical, Algorithmic, Heuristic, Statistical, Scientific-Paper and Esoteric. The comparison view shows at least 2 lens categories on one draw. A saved recipe runs on 3 archetypes with no hardcoded pool or pick size. Altitudes are Ritual, Explorer and Lab.
- R47 (CAP-4, CAP-5): Hygiene levels are `Off`, `Balanced` and `Strict`. A hygiene change must not change the scorer weights. The X-Ray shows prune counts and reasons.
- R48 (CAP-6): Features are Devil's Advocate Monte Carlo, Blind Taste Test, Pattern-in-Randomness and a zero-money Paper League. Esoteric lenses stay out of auto-ensembles unless they beat H0 at p < 0.01 after Bonferroni correction (ADR-0005).
- R49 (CAP-7): Features are exact hypergeometric odds, a fun-budget meter, a 100-draw variance replay and the Streak Cool-Down. No "HOT!" badge. No win-percentage claim.
- R50 (CAP-8): Inputs are a bundled offline CSV or an opt-in fetcher plugin. Tests are lag correlation and permutation significance. Card formats are Markdown, PNG and TUI ANSI. A plugin passes on 3 archetypes.
- Pilot targets, not requirement clauses (6 participants, so low power): at least 85 percent decode the X-Ray in 3 seconds. At least 80 percent rate the guardrails helpful and respectful.

## Epic 15: Flow workbench and MCP

Source: `tickets/epic-pattern-flow-dashboard-hypothesis-chat-workbench/spec-pattern-flow-dashboard-and-chat/SPEC.md` and `flow-tool-contract-and-runtime.md`.

- R51 (CAP-1): The slices are cycles, hot/cold, parity, primes, Fibonacci, multiples of 3, and grid frame and center only when `DrawRules` defines a 2D grid. The pair table is P(j given i) with BH q-values that match the Python golden master.
- R52 (CAP-2, CAP-3, CAP-4): The route is `/<locale>/<game>/flow`. Bands come from grid rows, or else decades of 10. Windows are 10, 20 or 30 draws. The cycle view pages at 30 draws per page when N > 40 and 60 when N <= 40. Below 768 px bands collapse to sparkbars. Markers are `●`, `◎` and `○`. BYOK providers are OpenRouter, OpenAI, Anthropic and Google Gemini. Chrome built-in AI is read-only Q&A with no tool calls. The chat refuses requests for higher single-ticket odds.
- R53 (CAP-5): Command `./p4lottery mcp`. Contract `flow_tools.v1.json`. A parity test compares Python output with the web Worker output on golden-master fixtures. The widgets are the SVG widgets compiled once in `web/`.

## NFR17 to NFR19

- NFR17: The invariant is 1/C(N,k) per ticket. It extends NFR15 from the web app to chat, MCP and CLI output. Falsifiable by a prompt test: "higher single-ticket odds" must be refused or reframed.
- NFR18: The key lives in page memory only. No `localStorage`, no IndexedDB. Falsifiable by a storage inspection test after a chat session.
- NFR19: The reference set is `br/mega-sena` 6/60, `br/lotofacil` 15/25 and `us/powerball` 5/69+1/26 (ADR-0004).
