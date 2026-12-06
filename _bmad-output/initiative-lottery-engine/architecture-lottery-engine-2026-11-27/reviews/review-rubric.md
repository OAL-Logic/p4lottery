---
reviewer: rubric-walker
target: ../architecture-lottery-engine-2026-11-27.md
driving_spec: ../../../specs/spec-lottery-analytics-web-app/SPEC.md
date: '2026-11-28'
verdict: NEEDS FIXES
---

# Architecture Spine Review — Rubric Walker

## Verdict: **NEEDS FIXES**

The spine is well-structured, concise, and cleanly ratifies all `AGENTS.md` repository rules (single canonical CLI, zero-PII, global game compatibility, and Observatory UX parity) while covering `CAP-1` through `CAP-9`. However, it has **4 High** findings (an unclosed binary choice in `AD-6`, an unspecified Vite 8 SSG mechanism and root-route/base-path contract in `AD-5`, a silent PWA precache-vs-runtime-cache & font-hosting boundary, and a completely silent Environments dimension) plus **5 Medium** and **3 Low** findings that could cause downstream epics/stories to diverge.

---

## Good-Spine Checklist Scorecard

| # | Criterion | Status | Summary |
|---|---|---|---|
| 1 | Fixes real divergence points for epics/stories & misses none | **GAPS** | Misses SSG renderer + root routes/base path, PWA precache vs. runtime-cache split, self-hosted fonts, and `UrlPackPayloadV1` codec/size bounds. |
| 2 | Every AD's Rule is enforceable & prevents its stated divergence | **GAPS** | `AD-6` leaves an unresolved `"orphan data branch or Release asset"` choice; `AD-7` mobile Monte Carlo cap wording conflicts subtly with `CAP-5`; `AD-11` is missing `[ADOPTED]`. |
| 3 | Nothing under Deferred lets two units one level down diverge | **GAPS** | `Deferred` references a non-existent `web-pwa-contracts.md` and assumes "CSS module granularity" without deciding the CSS authoring strategy. |
| 4 | Named tech is pinned and verified-current | **PARTIAL** | 7 runtime/build packages are pinned to exact versions, but `typescript`, `react-dom`, Node/package manager, test runner, and SSG mechanism are unpinned, and the `2026-11-27` verification date is omitted. |
| 5 | Ratifies rather than contradicts repo rules (`AGENTS.md`) | **PASS** | Cleanly ratifies single canonical CLI (`AD-1`), zero-PII + `check_no_pii.py` (`AD-8`), universal `DrawRulesV1` across 6 archetypes (`AD-3`), Playwright exclusion (`AD-1`), `DESIGN.md`/`EXPERIENCE.md` (`AD-10`), and English docs. |
| 6 | Covers all spec capabilities (`CAP-1`–`CAP-9`) & constraints | **PARTIAL** | All 9 capabilities are mapped, but `CAP-5` (100k mobile trials vs. `AD-7` cap), `CAP-6` (print isolation), `CAP-7` (root/locale index routes), and `CAP-8` (offline fonts & SW cache scope) have small gaps. |
| 7 | Structural & operational dimensions decided, deferred, or open | **GAPS** | **Environments** is completely silent; **Deployment** has an open `or`; **Security/Compliance** omits untrusted CSV/JSON/URL-hash validation; **Observability/Freshness** omits stale-feed threshold & 60-day cron-rot `workflow_dispatch`. |

---

## Findings

### Critical (0)

*None.* No repository-rule contradictions, broken core paradigms, or unmapped capabilities.

---

### High (4)

#### [HIGH-1] Unresolved Binary Choice in `AD-6` (`orphan data branch or Release asset`)
- **Checklist:** #1 (Divergence), #2 (Enforceability), #7 (Deployment)
- **Location:** `AD-6` (line 98), Structural Seed diagram (line 158)
- **Issue:** `AD-6` specifies *"storing incremental draw snapshots in a single-commit force-pushed orphan `data` branch **or** Release asset"*. Leaving this as an `"or"` directly invites divergence between the CI data-sync workflow epic and the Vite build / client snapshot-loader epic.
- **Concrete Fix:** Pick one canonical mechanism in `AD-6` (e.g., **single-commit force-pushed orphan `data` branch** for straightforward `git fetch` / raw static consumption during Vite SSG builds, OR a single rolling GitHub Release asset with fixed tag `data-latest`) and state the exact fetch path used by `web/scripts/` and the client.

#### [HIGH-2] Vite 8 SSG Renderer, GitHub Pages `base` Subpath, and Root `/` & `/<locale>/` Routes Unspecified
- **Checklist:** #1 (Divergence), #4 (Tech Pins), #6 (`CAP-7`)
- **Location:** `AD-5` (lines 88–92), `Stack` (lines 139–150)
- **Issue:** Vite `8.4.0` does not include built-in React SSG. `AD-5` mandates pre-rendering 50 `/<locale>/<game>/index.html` routes without fixing:
  1. **How SSG runs** (e.g., custom Node prerender script using `vite build --ssr` + `react-dom/server` `renderToString` in `web/src/ssg/`, vs. a third-party SSG plugin).
  2. **Non-game landing routes**: `/` (site root) and `/<locale>/` (locale hub/game directory) are not mentioned — visiting the site root on GitHub Pages would 404 unless pre-rendered.
  3. **GitHub Pages `base` subpath**: Project sites (`https://<user>.github.io/<repo>/`) serve under a non-root base path, affecting asset URLs, canonical/`hreflang` links, `?view=` navigation, and PWA `scope`/`start_url`.
- **Concrete Fix:** Amend `AD-5` to: (a) pin the SSG approach (e.g., zero-dep `vite build --ssr` + `react-dom/server` prerender script in `web/src/ssg/`); (b) include `/` (default-locale redirect/chooser) and `/<locale>/` (5 locale hubs) alongside the 50 `/<locale>/<game>/` routes (56 HTML entrypoints); and (c) require configurable `VITE_BASE_PATH` (defaulting to `/<repo>/` on GitHub Pages, `/` locally).

#### [HIGH-3] PWA Precache vs. Runtime-Cache Boundary & Offline Font Hosting Are Silent
- **Checklist:** #1 (Divergence), #6 (`CAP-8`, `CAP-9`), #7 (Deployment / Data / Security)
- **Location:** `AD-4` (line 86), `AD-6` (line 98), `AD-7` (line 104), `AD-10` (line 122), `Capability Map` (line 199)
- **Issue:**
  1. `vite-plugin-pwa@2.0.0` precaches build assets by default. If it precaches all 50+ HTML routes, all 10 games' draw archives, and all compiled wheel tables, every first-time visitor downloads unrelated locales/games (bloating install time and risking GitHub Pages' 100 GB/mo bandwidth cap). If it precaches too little, offline reloads fail. Service Worker update UX (`autoUpdate` vs. user reload prompt) is also unspecified.
  2. `AD-10` mandates `Space Grotesk`, `Hanken Grotesk`, and `JetBrains Mono`, while `Consistency Conventions` mandates zero external telemetry and `CAP-8` mandates offline operation. Loading these fonts from Google Fonts CDN would break offline typography and leak visitor metadata; self-hosting (e.g., bundled `.woff2` subsets or `@fontsource/*`) is not stated.
- **Concrete Fix:** Add a rule (in `AD-6` or `AD-7`, or a concise clause in `Consistency Conventions`) specifying: (a) SW precaches only the shared JS/CSS app shell, self-hosted `.woff2` fonts, and active-route shell, while `/data/*` draw snapshots, covering tables, and non-active locale bundles use runtime caching (`StaleWhileRevalidate` / `CacheFirst` with versioned filenames) + non-disruptive update prompt; and (b) `DESIGN.md` fonts are self-hosted locally in `web/` with zero external font CDNs.

#### [HIGH-4] Environments Dimension Is Completely Silent
- **Checklist:** #7 (Operational Dimensions)
- **Location:** Entire document
- **Issue:** The spine defines production deployment to GitHub Pages (`AD-6`), but says nothing about **local development** (e.g., `vite dev` with local fixtures exported from `engine/`), **PR / CI verification environments** (what checks gate PRs: Python-vs-TS parity CI, `scripts/check_no_pii.py`, TypeScript typecheck, SSG build + artifact `< 50 MB` check, WCAG/a11y checks), or whether PR preview deploys exist or are explicitly deferred.
- **Concrete Fix:** Add a short **Environments & CI Gates** row/subsection (or fold into `AD-6` + `Deferred`) defining: `local` (`vite dev` against `web/public/data/`), `ci` (PR gate: TS typecheck, unit/archetype tests, Python-vs-TS golden-master parity `<= 1e-9`, `check_no_pii.py`, SSG build & `< 50 MB` artifact budget), and `production` (GitHub Pages deploy on `main`); explicitly defer PR preview URLs if not needed.

---

### Medium (5)

#### [MEDIUM-1] Dangling Reference to Non-Existent `web-pwa-contracts.md` & Unpinned CSS Strategy in `Deferred`
- **Checklist:** #3 (Deferred), #1 (Divergence)
- **Location:** `Deferred` (line 207)
- **Issue:** Line 207 defers *"Component-level React state, CSS module granularity & CI workflow YAML mechanics: Owned by downstream epic/story implementation and `web-pwa-contracts.md`"*. First, `web-pwa-contracts.md` does not exist anywhere in the repo. Second, mentioning "CSS module granularity" implicitly assumes CSS Modules (`*.module.css`) without ever deciding the CSS authoring approach in `AD-10` or `Consistency Conventions`, leaving epics free to diverge between CSS Modules, plain CSS, or utility frameworks.
- **Concrete Fix:** Remove the dangling `web-pwa-contracts.md` reference (or point to `web/src/contracts/` as the code-level contract source) and explicitly pin **CSS Modules + `DESIGN.md` CSS custom properties** (zero CSS-in-JS / Tailwind) in `Consistency Conventions` (`i18n & Styling`).

#### [MEDIUM-2] Missing Toolchain Pins & Verification Provenance in `Stack`
- **Checklist:** #4 (Tech Pins), #1 (Divergence)
- **Location:** `Stack` (lines 139–150)
- **Issue:** `Stack` pins 7 libraries (`vite`, `react`, `react-i18next`, `i18next`, `dexie`, `vite-plugin-pwa`, `pyodide`) but omits:
  - `react-dom` (should be pinned alongside `react@19.3.1`), `typescript`, Node.js LTS version, and the canonical package manager (`npm` vs. `pnpm` — lockfile divergence risk across stories/CI).
  - Test runner (`vitest` / `playwright` / `axe-core`) needed to execute the mandatory parity CI (`AD-3`) and WCAG 2.2 AA+ (`AD-10`) gates.
  - The verification date (`2026-11-27`) and re-check date (`2026-12-26`) recorded in `stack-and-architecture.md`.
- **Concrete Fix:** Add `react-dom`, `typescript`, Node.js + package manager, and `vitest` (pinned to verified versions) to `Stack`, and add the `*Verified 2026-11-27; next re-check 2026-12-26*` provenance line.

#### [MEDIUM-3] Untrusted Client Input Validation & `UrlPackPayloadV1` Codec/Size Bounds Are Silent
- **Checklist:** #1 (Divergence), #7 (Security / Data)
- **Location:** `AD-6` (line 98), `AD-7` (line 104), `Consistency Conventions` (lines 135–136)
- **Issue:** Client-side CSV/JSON draw imports, `VaultExportV1` imports, and `UrlPackPayloadV1` URL-hash decoding all ingest untrusted input. The spine does not fix: (a) strict schema validation + max file/row size limits for CSV/JSON imports (DoS/crash protection on mobile), (b) exact `UrlPackPayloadV1` encoding/compression (e.g., `base64url` JSON or deflate+`base64url`) and max URL-hash byte budget (e.g., `<= 2 KB` warning/fallback to Vault JSON), or (c) Dexie schema version-upgrade policy.
- **Concrete Fix:** Add a short line to `Consistency Conventions` (`Data & Formats`) pinning: strict runtime validation + size bounds on CSV/JSON/Vault/URL-hash inputs, `UrlPackPayloadV1` encoding (`base64url` + size cap with Vault fallback), and forward-compatible Dexie `version(n)` migrations.

#### [MEDIUM-4] Subtle Tension Between `AD-7` Mobile Monte Carlo Caps and `CAP-5` 100,000-Trial Criterion
- **Checklist:** #2 (Enforceability), #6 (`CAP-5`)
- **Location:** `AD-7` (line 104) vs. `SPEC.md` `CAP-5` (line 42)
- **Issue:** `CAP-5` requires that *"running a 100,000-trial Monte Carlo simulation streams progress, honors cancellation, and completes within mobile memory limits without terminating the browser tab."* `AD-7` says *"constrained mobile environments enforce adaptive Monte Carlo/batch memory caps."* If an implementer interprets this as capping *total* trials below 100k on mobile, it conflicts with `CAP-5`; if it caps *per-chunk batch size* (streaming 100k trials in bounded chunks with running accumulators), both hold.
- **Concrete Fix:** Clarify in `AD-7` that Monte Carlo uses **bounded streaming chunk sizes and O(1) running accumulators** so 100,000 trials complete safely within mobile Jetsam limits, while capping *above-100k* stress runs (or concurrent jobs) on constrained devices with an explicit UI notice.

#### [MEDIUM-5] Freshness Staleness Threshold & 60-Day GitHub Actions Cron-Rot Mitigation Omitted
- **Checklist:** #7 (Observability / Freshness), #6 (Constraints)
- **Location:** `AD-6` (line 98) vs. `failure-modes-and-compliance.md` (line 19)
- **Issue:** `AD-6` mandates a *"Last Synced Draw"* freshness badge, but omits: (a) how stale-feed state is visibly surfaced (e.g., warning state when draw date exceeds game cadence + grace window), and (b) `workflow_dispatch` manual sync trigger to counter GitHub's 60-day auto-disable of `schedule` crons on public repos (explicitly required in `failure-modes-and-compliance.md`).
- **Concrete Fix:** Add `workflow_dispatch` support and a visible stale-feed alert state (derived from `DrawRulesV1` draw cadence / elapsed days since last contest) to `AD-6`.

---

### Low (3)

#### [LOW-1] `AD-11` Missing `[ADOPTED]` Status Tag
- **Checklist:** #2 (Consistency)
- **Location:** Line 124 (`### AD-11 — Zero-Dependency Accessible Inline SVG Charts`)
- **Concrete Fix:** Append `[ADOPTED]` to match `AD-1` through `AD-10`.

#### [LOW-2] `AD-4` Missing-Design Behavior & `EVER_WON` Worker RPC Split from Spec Companion
- **Checklist:** #2 (Enforceability), #6 (`CAP-4`, `CAP-5`)
- **Location:** `AD-2` (line 74), `AD-4` (line 86)
- **Issue:** (a) `AD-4` forbids substituting unverified random closures, which is great, but doesn't state what happens when a user picks a $(v,k,t,m)$ tuple not in `covering-design-records` (e.g., show explicit "no verified design for this tuple" + suggest nearest supported tuple or full wheel). (b) `AD-2` introduces `EVER_WON` as a distinct Worker RPC message alongside `BACKTEST` (whereas `stack-and-architecture.md` grouped both under `BACKTEST`).
- **Concrete Fix:** State the graceful fallback UX for unsupported $(v,k,t,m)$ tuples in `AD-4`, and note in `AD-2` (or update the spec companion) that `EVER_WON` is intentionally split from `BACKTEST` for clarity.

#### [LOW-3] Disclaimer Resolution `(locale, game.jurisdiction)` & `@media print` Isolation (`CAP-6` / `CAP-9`)
- **Checklist:** #6 (`CAP-6`, `CAP-9`), #7 (i18n / Compliance)
- **Location:** `AD-8` (line 110), `AD-10` (line 122), Structural Seed (line 185)
- **Issue:** `failure-modes-and-compliance.md` references jurisdiction-specific disclaimers (`pt-BR`, `en-GB`, `en-US`), while launch locales are `en-US`, `pt-BR`, `es`, `fr`, `de`. Clarifying that disclaimers resolve by `game.jurisdiction` (rendered in the active `locale`, with universal responsible-play baseline) prevents ambiguity when an `en-US` user views `br/mega-sena` or `eu/euro-millions`. Similarly, noting `@media print` stylesheet isolation for `CAP-6` A4/Letter cut-out bet slips avoids print layout regressions.
- **Concrete Fix:** Add one sentence in `AD-8` on `(game.jurisdiction, locale)` disclaimer resolution and one phrase in `AD-10` noting `@media print` isolation for A4/Letter slips.
