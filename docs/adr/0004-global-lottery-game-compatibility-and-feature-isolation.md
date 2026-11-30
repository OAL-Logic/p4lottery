# ADR-0004: Global Lottery Game Compatibility & Feature Isolation

## Status
**ACCEPTED** (2026-10-25)

## Context & Problem Statement
Brazilian Caixa Econômica Federal lotteries (`Mega-Sena`, `Lotofácil`, `Quina`) shaped the engine's initial implementations. Although Caixa lotteries offer real-world complexity, single-game or single-jurisdiction assumptions create architectural debt. Those assumptions also block expansion to global lotteries. Target global games include US Powerball, Mega Millions, EuroMillions, EuroJackpot, UK National Lottery, Japanese Loto 6/7, and Australian Oz Lotto.

Furthermore, even within Caixa Loterias, mechanics vary considerably:
- `Lotomania`: 50 numbers selected from a 100-number pool with zero-based indexing (`00-99`), 20 winning numbers drawn per draw, and mirror betting mechanics.
- `Lotofácil`: 15 numbers picked from 25 ($60\%$ pool occupancy). Traditional low-density combinatorial filters (such as maximum consecutive numbers or skip intervals) cause false rejections when configured for 6/60 games.
- `Dupla Sena`: Two distinct winning number sets drawn per draw event using the same ticket selection.
- `Dia de Sorte`: 7 numbers from 31 combined with an independent categorical variable ("Mês da Sorte", 1–12).
- `+Milionária`: 6 numbers from 50 plus 2 clover/bonus numbers from a separate pool of 6.

Without a strict architectural rule, new features could hardcode Brazilian Caixa constants. This risk affects filters, strategies, wheeling algorithms, backtesters, CLI commands, and UI views. Hardcoded constants make the engine brittle and difficult to extend to other world lotteries.

---

## Decision Drivers
1. **Universal Core Architecture**: Mathematical, statistical, and combinatorial algorithms must operate against abstract rules (`DrawRules` and `GameDefinition`) rather than concrete game assumptions.
2. **Pluggable Game & Jurisdiction Rule Overrides**: Place game-specific handling, workarounds, and custom parameter profiles in pluggable extension points. Do not add monolithic conditional branches to core modules.
3. **Open/Closed Principle**: The engine must be open to new lottery games across the world without requiring modifications to core analytical pipelines.
4. **Resilient Defaults (Graceful Fallback)**: A new world lottery might not define specialized feature rules. In that case, the core engine must compute valid operational boundaries from analytical hypergeometric and probabilistic foundations.

---

## Architectural Specification

```mermaid
flowchart TD
    subgraph CoreEngine["Universal Core Engine (Game Agnostic)"]
        DR["DrawRules & GameDefinition Contract"]
        Filters["121 Vectorized Filters (Hypergeometric Bounds)"]
        Wheels["Combinatorial Wheels & Covering Optimization"]
        Strategies["Multi-Model Stacking & Statistical Forecasters"]
        CLI["CLI Commands & Desktop Cockpit"]
    end

    subgraph AdaptersLayer["Jurisdiction & Game Adapters (Isolated)"]
        direction TB
        BR["engine/adapters/br/ (Caixa Base, Mega-Sena, Lotofácil, Lotomania, etc.)"]
        US["engine/adapters/us/ (Powerball, Mega Millions)"]
        EU["engine/adapters/eu/ (EuroMillions, EuroJackpot)"]
        Global["engine/adapters/<country_code>/ (Future Jurisdictions)"]
    end

    subgraph FeatureHooks["Feature Rule Overrides & Extensions"]
        Hooks["Feature Hook Registry / Parameter Resolvers"]
    end

    DR --> Filters
    DR --> Wheels
    DR --> Strategies
    DR --> CLI

    AdaptersLayer -->|Registers Game Definitions & Adapters| DR
    AdaptersLayer -.->|Optional Custom Overrides| Hooks
    Hooks -.->|Injected Parameters| Filters
    Hooks -.->|Injected Parameters| Strategies
```

### 1. Zero-Hardcoding Mandate
- Core logic must derive pool minimum, pool maximum, and pick size strictly from `rules.number_range` (`tuple[int, int]`) and `rules.pick_count`.
- Do not assume 1-based indexing. Respect `rules.number_range[0]` (0 or 1) across all arrays, ticket validations, and string formatters.
- Decouple bonus pools using `rules.bonus_count` and `rules.bonus_range`. Process main balls and bonus balls through independent rule scopes.

### 2. Jurisdiction & Adapter Isolation
- All jurisdiction-specific network scraping, API schemas, syndicate/bolão rules, and official draw schedules must reside in `engine/adapters/<country_code>/`.
- Shared jurisdictional behaviors (such as Caixa API session handling or community mirrors) reside in `<jurisdiction>_base.py`.
- Individual game adapters inherit from `LotteryAdapter` and conform strictly to the canonical DataFrame schema:
  `[draw_id (int), date (datetime UTC), numbers (list[int]), bonus (list[int])]`

### 3. Pluggable Feature Overrides (Hook Pattern)
When a feature requires specialized behavior for a game family:
- The feature defines dynamic parameter resolution based on `(N, k)` as default.
- Games can provide specialized parameter mappings or rule delegates via adapter metadata or dedicated feature override hooks.
- Code smells such as `if game_name == "lotomania":` inside universal modules (`engine/modules/filters/`, `engine/wheels/`, `engine/strategies/`) are forbidden.

---

## Consequences & Compliance

### Positive
- **Instant World Game Onboarding**: Register a global lottery matrix in `data/registry.yaml` and supply historical draws. The new game immediately inherits all 121 vectorized filters, wheels, and prediction strategies.
- **Robustness Against Intra-Jurisdiction Divergence**: Caixa games with non-standard rules (Lotomania, Lotofácil, Dupla Sena, Dia de Sorte) run cleanly without compromising code clarity.
- **Maintainability**: Clear separation between mathematical theory (core) and commercial lottery regulations (adapters).

### Verification & Testing Bar
All new features, filters, and strategies must pass automated validation against at least three divergent lottery archetypes:
1. **Sparse Single-Pool**: Mega-Sena (6/60) or Quina (5/80).
2. **Dense Single-Pool**: Lotofácil (15/25).
3. **Multi-Pool / Bonus Ball**: US Powerball (5/69 + 1/26) or +Milionária (6/50 + 2/6).
