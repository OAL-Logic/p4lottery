# Technology & Version Reality-Check Review

- **Target Spine:** [ARCHITECTURE-SPINE.md](file:///mnt/c/ws/lottery/_bmad-output/planning-artifacts/architecture/architecture-lottery-engine-2026-11-27/ARCHITECTURE-SPINE.md)
- **Memlog:** [.memlog.md](file:///mnt/c/ws/lottery/_bmad-output/planning-artifacts/architecture/architecture-lottery-engine-2026-11-27/.memlog.md)
- **Reviewer Role:** Technology & Version Reality-Check Reviewer (BMad Architecture Reviewer Gate)
- **Verification Date:** 2026-11-28 (live web verification)
- **Verdict:** **PASS WITH NOTES** (0 Critical, 0 High, 3 Medium, 3 Low)

---

## Executive Summary

All seven pinned npm package versions in the `Stack` table (`vite@8.4.0`, `react@19.3.1`, `react-i18next@18.0.3`, `i18next@27.2.10`, `dexie@4.4.7`, `vite-plugin-pwa@2.0.0`, `pyodide@314.0.8`) were live-verified against npm and release records as of **2026-11-28**. Every version is real, current, and peer-dependency compatible across the stack. All external dependencies and platform constraints (`WynandVStaden/covering-design-records` MIT license, `comlink@4.4.2`, GitHub Pages 1 GB / 100 GB limits, `actions/upload-pages-artifact` `retention-days: 1`, Safari WebKit ITP 7-day eviction) were also verified as accurate.

No Critical or High blockers were found. Three Medium operational/specification gaps and three Low precision notes are documented below for downstream epic/story hardening.

---

## Live Verification Matrix

### 1. Pinned Stack & Peer Compatibility

| Package | Pinned Version | Live Status (2026-11-28) | Compatibility & Runtime Notes | Verdict |
|---|---|---|---|---|
| `vite` | `8.4.0` | Verified latest on npm | Unified **Rolldown** bundler (replaces Rollup/esbuild); ESM-only; requires **Node.js `20.19+` or `22.12+`**. | PASS |
| `react` | `19.3.1` | Verified latest on npm (published 2026-10-14) | Pair with `react-dom@19.3.1`. | PASS |
| `react-i18next` | `18.0.3` | Verified latest on npm | `peerDependencies`: `react >= 18.0.0`, `i18next >= 27.0.0`. Compatible with `react@19.3.1` & `i18next@27.2.10`. | PASS |
| `i18next` | `27.2.10` | Verified latest on npm | Requires **Node.js `>= 22`**; supports TypeScript 5, 6, and 7. | PASS (note Node 22+ floor) |
| `dexie` | `4.4.7` | Verified latest on npm | Includes Safari missing-`indexedDB` hardening & unminified prod exports. | PASS |
| `vite-plugin-pwa` | `2.0.0` | Verified latest major on npm | `peerDependencies` explicitly declares `vite: "^3.1.0 || ... || ^8.0.0"`. Requires Node.js `>= 20.19.0`. | PASS |
| `pyodide` | `314.0.8` | Verified on npm | Aligns with CPython 3.14 WebAssembly (`314.x` scheme). Deferred to Phase 2 lazy worker (`AD-9`). | PASS |

### 2. External Dependencies & Platform Constraints

| Claim in Spine / Memlog | Live Verification Result (2026-11-28) | Verdict |
|---|---|---|
| `comlink@4.4.2` cited as stale dependency avoided by `AD-2` | Verified `4.4.2` remains the latest npm release of `comlink`. | PASS |
| `WynandVStaden/covering-design-records` exists, MIT-licensed, has $C(v,k,t)$ & $C(v,k,t,m)$ | Verified repository exists on GitHub under **MIT License**; contains code, verifiers, recursive construction recipes, and hundreds of record designs for $C(v,k,t)$ and lottery coverings $C(v,k,t,m)$. | PASS WITH NOTE (see M-2) |
| GitHub Pages limits: 1 GB site, 100 GB/month soft bandwidth, no custom HTTP headers | Verified: 1 GB recommended published site limit (10 GB hard tarball cap, 10-min deploy timeout), 100 GB/month soft bandwidth limit, no custom COOP/COEP headers. | PASS |
| `actions/upload-pages-artifact` with `retention-days: 1` | Verified: `action.yml` supports `retention-days` (optional, defaults to `1` day). Live site persists after artifact expiry. | PASS WITH NOTE (see L-1) |
| Safari/iOS ITP 7-day script-writable storage eviction & Home Screen PWA exemption (`AD-7`) | Verified: WebKit still wipes `IndexedDB`, `Cache API`, `localStorage`, and SW registrations after 7 days of browser use without site interaction in Safari tabs; Home Screen PWAs run in an isolated storage container exempt from tab ITP eviction. | PASS WITH NOTE (see L-2) |

---

## Findings by Severity

### Critical
*None.*

### High
*None.*

---

### Medium

#### [M-1] Unpinned Node.js runtime floor (`>= 22.12.0` required by `i18next@27` + `vite@8`)
- **Location:** `ARCHITECTURE-SPINE.md` (`## Stack`, lines 139–149)
- **Evidence:** Live verification shows `i18next@27.2.10` requires **Node.js `>= 22`**, while `vite@8.4.0` and `vite-plugin-pwa@2.0.0` require **Node.js `20.19+` or `22.12+`**. The intersection minimum across the stack is **Node.js `>= 22.12.0`**.
- **Risk:** The spine does not declare a Node.js version constraint. A CI workflow or developer environment defaulting to Node 20.x will satisfy Vite 8 / `vite-plugin-pwa` yet fail or misbehave under `i18next@27`.
- **Recommendation:** Pin `node >= 22.12.0` (e.g., Node 22 LTS or 24 LTS) in `## Stack` / `web/package.json` `engines` and GitHub Actions workflows.

#### [M-2] `WynandVStaden/covering-design-records` is a record-design & recipe repository, not an exhaustive $(v,k,t,m)$ catalog
- **Location:** `ARCHITECTURE-SPINE.md` (`AD-4`, lines 82–86)
- **Evidence:** `WynandVStaden/covering-design-records` contains hundreds of combinatorial record designs plus recursive construction recipes and verifiers for $C(v,k,t)$ and $C(v,k,t,m)$ — not an exhaustive precomputed table for every $(v,k,t,m)$ combination across all 10 launch lotteries (especially high-density games like Lotofácil $k=15$ or Lotomania $k=50$).
- **Risk:** `AD-4` correctly forbids substituting unverified random closures for claimed guarantees, but does not state how missing $(v,k,t,m)$ tuples are handled. Downstream implementers could mistakenly assume arbitrary $(v,k,t,m)$ lookups exist in the ~960 KB source.
- **Recommendation:** Explicitly note in `AD-4` (or downstream `CoveringDesignV1` contract) that the build-time compiler emits a **bounded catalog of verified `(v,k,t,m)` templates** (direct records + recipe-derived and verified constructions), and the wheel UI constrains guaranteed-wheel presets to verified entries in that catalog (clearly labeling any non-guaranteed heuristic/reduced sets separately).

#### [M-3] Vite 8 (Rolldown) SSG mechanism and `vite-plugin-pwa@2.0.0` precache scope are unspecified
- **Location:** `ARCHITECTURE-SPINE.md` (`AD-5`, lines 88–92; `## Stack`, lines 139–149)
- **Evidence:** Vite 8 is a low-level **Rolldown**-based bundler, not an SSG framework. Generating 50 localized `/<locale>/<game>/index.html` files requires either a custom Node prerender script (`react-dom/server` over a Vite 8 SSR build) or a Vite 8–compatible SSG plugin. Additionally, `vite-plugin-pwa@2.0.0`'s Workbox `globPatterns` must be scoped carefully when 50 HTML files and 10 games' static JSON datasets live in `dist/`, otherwise the service worker will precache all 50 localized routes and all game datasets on first visit.
- **Risk:** Unexpected Rolldown plugin incompatibilities (if an unverified third-party `vite-ssg` plugin is pulled in later) or multi-megabyte first-visit precache bloat breaking fast offline startup.
- **Recommendation:** Specify in downstream `web-pwa-contracts.md` / epic setup that `web/src/ssg/` uses a zero-extra-framework Vite 8 SSR + `react-dom/server` prerender script, and configure `vite-plugin-pwa` to precache only the shared app shell while caching `/data/<game>/*` and non-active locale routes at runtime (stale-while-revalidate / cache-first).

---

### Low

#### [L-1] `actions/upload-pages-artifact` `retention-days: 1` is already the action default; 500 MB Actions storage cap applies to private repos
- **Location:** `ARCHITECTURE-SPINE.md` (`AD-6`, line 98) and `.memlog.md` (line 19)
- **Evidence:** `actions/upload-pages-artifact` already defaults `retention-days` to `1` (explicitly setting it is harmless and good defensive hygiene). The `500 MB` GitHub Free Actions artifact storage quota applies to **private** repositories; public repositories do not count standard runner artifacts against that 500 MB cap.
- **Recommendation:** No change required to `AD-6`; keep `retention-days: 1` explicit as defensive hygiene.

#### [L-2] Safari/iOS ITP 7-day eviction nuance & `navigator.storage.persist()`
- **Location:** `ARCHITECTURE-SPINE.md` (`AD-7`, lines 100–104)
- **Evidence:** WebKit's 7-day cap counts **7 days of Safari browser use** (not strictly 7 calendar days) without interaction on the origin. Modern WebKit also supports `navigator.storage.persist()`, which is heuristically granted more readily once added to the Home Screen.
- **Recommendation:** Have `web/src/storage/` invoke `navigator.storage?.persist?.()` on initialization alongside the contextual "Add to Home Screen" guidance and Vault export.

#### [L-3] Companion build packages omitted from `## Stack`
- **Location:** `ARCHITECTURE-SPINE.md` (`## Stack`, lines 139–149)
- **Evidence:** `react-dom@19.3.1`, `@vitejs/plugin-react`, and `typescript` are implied by React 19 + Vite 8 + pure TS workers but not listed in the `Stack` table.
- **Recommendation:** Add companion versions when scaffolding `web/package.json` (no spine blocker).
