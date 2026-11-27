---
id: SPEC-lottery-observatory
companions:
  - observatory-concepts.md
  - validation-protocol.md
  - ../../planning-artifacts/ux-designs/ux-lottery-engine-2026-11-26/DESIGN.md
  - ../../planning-artifacts/ux-designs/ux-lottery-engine-2026-11-26/EXPERIENCE.md
  - ../../../docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md
  - ../../../docs/adr/0005-fringe-crazy-theories-and-popperian-falsification.md
sources:
  - ../../design-thinking-2026-11-26.md
---

> **Canonical contract.** This SPEC and the files in `companions:` are the complete, preservation-validated contract for what to build, test, and validate. Source documents listed in frontmatter are for traceability — consult them only if you need narrative rationale or prose color this contract intentionally omits.

# p4lottery Exploratory Global Lottery Observatory

## Why

Informed Strategic Gamblers—players who understand the true odds and risk-reward math of games of chance—currently face a false choice between predatory "guaranteed-win" lottery apps and rigid, region-locked legacy spreadsheets. This spec captures the opportunity to evolve `p4lottery` (CLI and App) into a transparent, multi-disciplinary global lottery observatory where players intentionally choose, blend, and compare Random, Statistical, Scientific-Paper, and Esoteric lenses across worldwide games while keeping responsible-play honesty and intellectual wonder intact.

## Capabilities

- **CAP-1**
  - **intent:** User can browse global lottery games with their rules, odds, and entropy profiles and teleport any saved lens recipe across jurisdictions without manual reconfiguration.
  - **success:** A single saved lens recipe executes cleanly and generates rule-valid tickets across at least 3 distinct global game archetypes (`br/mega-sena` 6/60, `br/lotofacil` 15/25, `us/powerball` 5/69+1/26) with zero hardcoded pool or pick-count assumptions.

- **CAP-2**
  - **intent:** User can switch seamlessly between three progressive-disclosure altitudes—Ritual (fast draw-night play), Explorer (side-by-side lens comparison and filtering), and Lab (full parameter tuning, null hypotheses, and statistical metrics)—matching their current mood.
  - **success:** Usability pilot demonstrates Ritual users generate a ticket in a single step without encountering Lab controls, while Explorer and Lab users access comparative views, Paper Cards, and raw parameters on demand (see `observatory-concepts.md`).

- **CAP-3**
  - **intent:** User can select, weight, and blend multiple lenses—spanning Pure Random (with selectable entropy flavors), Weighted, Analytical, Algorithmic, Heuristic, Statistical, Scientific-Paper, and Esoteric scorers—compare them side-by-side on the same upcoming draw, and allocate a fixed fun budget across lenses into a covering wheel.
  - **success:** System renders a side-by-side comparison ("Spaghetti Comparison") of at least 2 distinct lens categories (including Pure Random) on the same target draw with reproducible weights and budget-bounded wheel output.

- **CAP-4**
  - **intent:** User can pair any speculative, scientific, or random scorer with an adjustable combinatorial hygiene guardrail (`Off` / `Balanced` / `Strict`) and optional anti-crowding (contrarian) filtering while inspecting which candidate tickets were pruned and why.
  - **success:** Toggling hygiene levels measurably filters out tickets violating sum, parity, complexity (AC), or crowding rules and reports prune counts and reasons without mutating the underlying scorer weight vector.

- **CAP-5**
  - **intent:** User can inspect a concise, 3-second "Ticket X-Ray" summary on every generated ticket showing its lens blend, combinatorial hygiene status, contrarian score, and exact mathematical odds.
  - **success:** Every generated ticket renders the X-Ray summary across CLI/TUI and App outputs (layout in `observatory-concepts.md`), and ≥ 85% of usability pilot participants accurately recall lens blend, hygiene status, and odds reality after a 3-second glance.

- **CAP-6**
  - **intent:** User can stress-test any strategy against a Random Baseline via Monte Carlo falsification ("Devil's Advocate"), play unlabeled tickets whose originating lenses are revealed only after the official draw ("Blind Taste Test"), inspect emergent clusters/streaks in pure randomness, and compete lenses in a zero-money virtual Paper League.
  - **success:** System executes Monte Carlo baseline falsification, post-draw Blind Taste Test reveals, Pattern-in-Randomness visualization, and multi-draw virtual Paper League standings without requiring real-money wagers.

- **CAP-7**
  - **intent:** System embeds non-preachy responsible-play guardrails—exact hypergeometric odds transparency, fun-budget tracking, 100-draw historical variance replay ("Time-Machine Regret Shield"), and a grounded Hot-Hand Reality Check ("Streak Cool-Down") during lucky hits.
  - **success:** Simulated 4/6 hot-streak and 100-draw budget replay trigger the Streak Cool-Down and fun-budget meter with zero win-percentage hype, achieving ≥ 80% "helpful and respectful" rating in pilot testing (protocol in `validation-protocol.md`).

- **CAP-8**
  - **intent:** User can execute cited peer-reviewed scientific-paper recipes with explicit Null Hypotheses ($H_0$), test external or custom real-world time-series CSVs (bundled offline samples or opt-in fetcher plugins for lunar, geomagnetic, weather, seismic data) for lag-correlation and permutation significance against historical draws, export PII-free syndicate comparison cards (Markdown, PNG, and TUI ANSI), and author custom game-agnostic hypothesis plugins.
  - **success:** A bundled offline CSV and an opt-in fetcher plugin both run permutation significance tests against historical draws, PII-free Experiment Cards export cleanly to Markdown, PNG, and TUI ANSI formats, and a custom plugin implementing the universal scorer contract executes across ≥ 3 distinct game archetypes.

## Constraints

- **Single Canonical CLI:** All engine capabilities must integrate into `engine/` and expose through `./p4lottery` (`lottery`); no parallel or standalone CLI entrypoints.
- **Universal Game Agnosticism:** All lenses, filters, wheels, and UI views must operate against abstract contracts (`DrawRules`, `GameDefinition`, `LotteryAdapter`) per `docs/adr/0004-global-lottery-game-compatibility-and-feature-isolation.md` and pass validation across ≥ 3 distinct global game archetypes.
- **Zero-PII Policy:** No real Personal Identifiable Information in tracked files, exported Experiment Cards, or tests (`python3 scripts/check_no_pii.py` must pass); personal numerology/esoteric parameters stay runtime-only or in git-ignored `.local.yaml` files.
- **Zero-Hype Responsible Play:** Outputs must never claim guaranteed wins, display predatory "HOT!" streak-chasing badges, or obscure exact hypergeometric odds.
- **Popperian Tier Isolation & Offline Default:** Speculative/esoteric lenses remain isolated from production auto-ensembles per `docs/adr/0005-fringe-crazy-theories-and-popperian-falsification.md` unless statistically falsified against $H_0$ ($p < 0.01$ Bonferroni-corrected), and core simulations run offline without mandatory external API dependencies.
- **Assisted-Only Dispatch:** Browser bet-slip filling remains human-in-the-loop via `scripts/playwright_caixa_universal.py` scoped exclusively to `br/*`; never autonomous purchasing or CAPTCHA bypass.

## Non-goals

- Guaranteeing lottery wins, claiming positive expected financial return, or predicting truly random physical draws with certainty.
- Autonomous real-money wagering, payment execution, or credential/CAPTCHA automation for any lottery operator.
- Requiring live external API keys or network connectivity to run core mathematical, quantum, chaos, or esoteric simulations.
- Creating a separate standalone CLI utility outside `./p4lottery`.

## Success signal

Across the 6-participant stratified Strategic Gambler pilot (`validation-protocol.md`), ≥ 85% decode a Ticket X-Ray within 3 seconds, ≥ 80% rate the *Devil's Advocate* and *Streak Cool-Down* guardrails as helpful and respectful without chasing simulated hot streaks, average sessions compare ≥ 2 distinct lens categories, and all core lenses plus a custom plugin execute cleanly across `br/mega-sena`, `br/lotofacil`, and `us/powerball` with zero PII violations.

## Assumptions

- Assumed users value honest Random Baseline comparisons even when speculative theories tie pure chance (to be validated in pilot).
- Assumed 3-Altitude progressive disclosure (*Ritual / Explorer / Lab*) prevents cognitive overload across user moods without fragmenting navigation (to be validated in pilot).
- Assumed phased implementation follows Wave 1 (Concept A) → Wave 2 (Concept B) → Wave 3 (Concept C) after thin-slice pilot validation (`observatory-concepts.md`).

## Open Questions

- **Storage Spike (`CAP-6`):** Evaluate both local SQLite (alongside draw history) and lightweight JSON/TOML session files for *Lens Paper League* persistence during thin-slice/architecture evaluation before locking the final backend.
