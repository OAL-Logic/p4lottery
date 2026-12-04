# Epic 6 Context: Global Lottery Observatory Shell, Multi-Language SSG & Resilient Draw Archive

<!-- Generated from planning artifacts. Regenerate with compile-epic-context if planning docs change. -->

## Goal

Epic 6 builds the foundation for the v1.0.0 `p4lottery` Web Edition. This is a zero-backend static PWA under `web/` on GitHub Pages. Users open any of 56 pre-rendered routes in 5 launch locales (`en-US`, `pt-BR`, `es`, `fr`, `de`, RTL-ready) for the 10 existing BR/US/EU adapters, which cover all 6 archetypes. They switch games, locales, tool views and Light/Dark themes with no theme flash (FOUC). They see how fresh each game's draw data is and can import their own CSV/JSON draw history. The site gets probe-verified draw updates without growing repository history. Epics 7–9 build their tools on this shell, contract layer, storage facade and data pipeline.

## Stories

- Story 6.1: Monorepo `web/` Starter, `DrawRulesV1` Contract Export & Adaptive Observatory Tokens
- Story 6.2: Responsive Observatory PWA Shell, Global Game Switcher & 5-Locale `Intl`/RTL Navigation
- Story 6.3: Pre-Lock Live Feed Probe, Monotonic Draw Archive & First-Class CSV/JSON Import
- Story 6.4: Build-Time 56-Route Vite 8 SSG Pre-Rendering & Zero-Bloat GitHub Pages CI/CD

## Requirements & Constraints

- **Universal game selection:** All 10 launch adapters work: `br/mega-sena`, `br/lotofacil`, `br/quina`, `br/lotomania` (`00–99`), `br/dupla-sena` (2 draws per event), `br/dia-de-sorte` (categorical month), `br/mais-milionaria`, `us/powerball`, `us/mega-millions` and `eu/euro-millions`. No hardcoded $N=60$, $k=6$, 1-based indexing, single-draw or no-bonus assumptions. $N > 64$ must work.
- **Resilient draw ingestion:** Static snapshots are loaded with a visible `Last Synced: Draw #N (YYYY-MM-DD)` badge and a stale-feed alert based on draw cadence. A monotonic `contestId` guard rejects regressions. Only an explicit user CSV/JSON import can override it. Client-side import validates schema and size and gives clear feedback.
- **Routing/i18n:** 56 routes return HTTP 200: `/`, 5 `/<locale>/` hubs and 50 `/<locale>/<game>/`. Each route has a localized `<title>`, a meta description, `hreflang` alternates and `<html lang dir>`. All numbers, currencies and dates use native `Intl`. Locale-specific prize tiers and disclaimers are localized.
- **Hosting envelope:** Initial artifact `< 50 MB`, total site `< 1 GB`. No servers, no custom HTTP headers, no `SharedArrayBuffer`/`coi-serviceworker`.
- **Accessibility:** WCAG 2.2 AA+ in both themes (`>= 4.5:1` body text, `>= 3:1` UI boundaries). Keyboard `Tab`/`Esc` focus rules, `prefers-reduced-motion`, and no meaning carried by color alone.
- **Compliance:** No ads, affiliate or operator links, external telemetry, external font CDNs or user accounts. Every route shows responsible-play and non-affiliation notices resolved by `(game.jurisdiction, active locale)`, with a universal baseline.
- **Repo policy:** `web/` has no `bin` entry and no competing CLI. It never embeds Playwright dispatch. It contains no PII, and `python3 scripts/check_no_pii.py` must pass.

## Technical Decisions

- **Stack (pinned):** `node >= 22.12.0` (`npm`), `vite@8.4.0`, `react`/`react-dom@19.3.1`, `typescript@5.x` strict, `vitest@4.x`, `react-i18next@18.0.3`, `i18next@27.2.10`, `dexie@4.4.7`, `vite-plugin-pwa@2.0.0`. Do not use `comlink`. Do not put Pyodide in the default bundle. Style with CSS Modules and `DESIGN.md` custom properties only (no Tailwind, no CSS-in-JS).
- **Layering:** `web/src/` holds `contracts/`, `engine/`, `worker/`, `storage/`, `i18n/`, `ssg/` and `ui/`. UI never imports `engine/` directly. Only `storage/` touches IndexedDB/Dexie. Build-time generators live in `web/scripts/` and use the Python adapter registry as the single source of truth.
- **Slug convention:** `<cc>/<game>` is the only canonical internal key (rules, RPC `gameSlug`, Dexie, Vault, URL packs). `<cc>-<game>` appears only in URL segments and flat filenames under `web/public/data/`. Convert with `toUrlSlug()`/`fromUrlSlug()` in `contracts/` by lookup against the registered adapter list, never by blind regex.
- **Contract export:** `web/scripts/export-draw-rules.py` emits `DrawRulesV1` JSON for all 10 adapters. Canonical contest records have one monotonic `contestId`, `draws: DrawOutcome[]` (length >= 2 for multi-draw), ordered `pools: number[][]` and optional `attributes`. Bitsets index by 0-based offset (`value - pool.minNumber`).
- **Routing (SSG):** `vite build --ssr` plus a `react-dom/server` prerender script in `web/src/ssg/`, with no extra framework. Tool views (`dashboard` default, `xray`, `wheels`, `ever-won`, `odds`, `vault`, `settings`) route only through `?view=<tool>`. `window.location.hash` is reserved for `#v1=` `UrlPackPayloadV1`. HTML always hydrates the `dashboard` shell first, then activates `?view=`/`#v1=` inside a client-only boundary. No `404.html` hacks and no `HashRouter`. Links, canonical/`hreflang` URLs, PWA `start_url`/`scope` and data fetches resolve from `import.meta.env.BASE_URL`, so the site works at root and at `/<repo>/` (`VITE_BASE_PATH`). RTL comes from locale metadata (`isRtl`). Layout uses CSS Logical Properties only, and numerals sit in `dir="ltr"` spans.
- **Storage facade:** Dexie 4 with 6 stores (`games`, `presets`, `analyses`, `settings`, `cache`, `metadata`) and a transparent in-memory `Map` fallback. It calls `navigator.storage?.persist?.()` on init and uses forward-compatible `version(n)` migrations. It is the only loader of snapshots and CSV/JSON overrides. The resolved theme is mirrored to `localStorage['p4_theme']`, and an inline pre-paint `<script>` in the SSG shell reads it once.
- **Data pipeline:** A pre-lock probe on GitHub Actions emits `FeedProbeReportV1`, with a per-endpoint verdict of `LOCKED_AUTOMATED`, `MANUAL_IMPORT_ONLY` or `DEGRADED` covering HTTP status, WAF signature and freshness. Only non-WAF-blocked feeds get automated sync. Snapshots are force-pushed as a single commit to an orphan `data` branch and copied into `web/public/data/` at CI build time. The browser never fetches them from GitHub Releases. Sync supports `workflow_dispatch` to work around the 60-day cron auto-disable. Snapshots carry freshness and integrity metadata (`lastSyncedAt`, `latestContestId`, SHA-256, monotonic check).
- **PWA caching tiers:** Precache only the JS/CSS shell, self-hosted `.woff2` fonts and `DrawRulesV1`. Use `NetworkFirst` (falling back to cache/Dexie) for draw snapshots and `CacheFirst` for versioned `CoveringDesignV1`. Show a non-disruptive prompt when a new service worker is ready.
- **Deploy:** `actions/configure-pages` → `actions/upload-pages-artifact` (`retention-days: 1`) → `actions/deploy-pages`. No `gh-pages` branch.
- **CI gates:** `tsc --noEmit`, `vitest`, `check_no_pii.py`, the 56-route build and the artifact-size budget.
- **Doc drift warning:** The older `web-pwa-architecture.md` and `web-pwa-contracts.md` describe 350 path-based sub-view routes, root-level `scripts/` generators, a 7-store Dexie schema and a `subDraws`/`bonus` draw record. The newer spine and the epics supersede them: 56 routes with `?view=`, `web/scripts/`, 6 stores and `draws[].pools[][]`. Use the contracts file only for field-level detail that does not conflict.

## UX & Interaction Patterns

- **Breakpoints:**
  - Desktop (`>= 1024px`): `220px` collapsible sidebar, `1280px` max width.
  - Tablet (`768–1023px`): the sidebar becomes an inline-start slide-over drawer.
  - Mobile (`< 768px`): sticky `{components.pwa-bottom-nav}` (`Dashboard | X-Ray | Wheels | Vault`, `64px` plus safe-area inset).
- **Sticky topbar:** `{components.pwa-topbar}` is `56px` high. It holds the Game Switcher, the Locale Switcher, `{components.freshness-pill}` and the Theme toggle. The Game Switcher groups games by country/vendor and its chip shows the jurisdiction and pool signature, for example `BR · 6/60` or `US · 5/69+1/26`. On mobile, secondary switchers move into a drawer, and the Game Switcher and freshness pill stay visible.
- **Freshness pill:** A status dot plus tabular draw metadata in `{typography.mono-xs}`. The dot uses `{colors.pass}` for fresh, `{colors.warning}` for stale and `{colors.primary}` for offline-cached.
- **Status banners:** `{components.status-banner-stale}` is an amber `warning-tint` card with a direct "Import CSV/JSON" button that links to `?view=settings`. `{components.status-banner-offline}` is calm `primary-tint` text ("Offline · Cached Archive Active").
- **Themes:** Light `#FAF4EA` and Dark `#15121F`. Default to `prefers-color-scheme` and persist the user's choice. Use `Space Grotesk`, `Hanken Grotesk` and `JetBrains Mono` with `tabular-nums` for all numbers. Printmaker offset shadows. Calm Observatory voice: no casino hype, no scolding.

## Cross-Story Dependencies

- 6.1 (scaffold, contracts, slug helpers, tokens) comes before all other stories. 6.2's switcher and routes depend on `DrawRulesV1` and `toUrlSlug()`/`fromUrlSlug()`.
- 6.3's `storage/` facade and freshness data feed 6.2's freshness pill and stale banner. 6.3's orphan `data` branch is the ingest source for 6.4's build.
- 6.4 pre-renders the shell from 6.2 (hydration contract, `BASE_URL`, `p4_theme` pre-paint script).
- Epics 7–9 depend on these Epic 6 parts: the `?view=` routing, the `storage/` facade (sole draw loader for Worker `INIT`, `analyses` cache, Vault), the `contracts/` types and the PWA caching tiers. `web/` already exists in the repo, so check its current state before you scaffold.
