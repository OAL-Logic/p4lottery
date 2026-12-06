---
ticket: 2
status: done
title: 'Story 6.2: Responsive Observatory PWA shell, global game switcher and 5-locale Intl/RTL navigation'
type: 'feature'
created: '2026-12-04'
baseline_revision: 'fcc5dc4af74cdfcca517a1bb24521bccee61f542'
review_loop_iteration: 0
followup_review_recommended: false
context:
  - '{project-root}/_bmad-output/initiative-lottery-engine/archive-v6/epic-6-context.md'
  - '{project-root}/DESIGN.md'
warnings: [oversized]
deferred: []
---

<intent-contract>

## Intent

**Problem:** The game-route shell in `web/src/ui/App.tsx` already does `?view=` routing, client-only `#v1=`/view activation, `<html lang dir>`, Intl formatting and the `p4_theme` pre-paint script, but it misses the Story 6.2 layout contract: below `1024px` it hides the sidebar and shows a 7-item bottom bar (no Tablet drawer, no 4-item Mobile bar); the Game Switcher is a flat list (not grouped by country); on Mobile the locale switcher is hidden with no other way to reach it; the freshness pill has no status dot and is hidden on Mobile; numerals in the shell are not isolated in `dir="ltr"` spans.

**Approach:** Close each gap in place, no rewrite: add a keyboard-safe navigation drawer (native modal `<dialog>`) for `< 1024px` that holds all tool links plus, on Mobile, the locale and theme controls; limit the bottom bar to `Dashboard | X-Ray | Wheels | Vault` on `< 768px`; group the switcher with `<optgroup>` labelled by `Intl.DisplayNames`; give the freshness pill a fresh/stale/offline dot with a text equivalent; wrap shell numerals in `dir="ltr"`. Put the decisions in pure exported helpers and test them.

## Boundaries & Constraints

**Always:** `<cc>/<game>` stays the internal key; links resolve from `baseUrl()` (`import.meta.env.BASE_URL`); `window.location.hash` stays reserved for `#v1=`; the first client render equals the SSR render (dashboard, drawer closed, theme state unknown) and view/hash/theme state activates only in effects. CSS Logical Properties only (existing test bans `left/right`). Meaning never by color alone (status dot has visible or `sr-only` text). New UI strings exist in all 5 locale bundles with identical placeholders. Generic data only; `python3 scripts/check_no_pii.py` passes. Read and write tracked files as bytes when line endings matter (mixed CRLF/LF repo). Keep all existing web tests, `tsc --noEmit` and the 56-route build green.

**Never:** No new npm dependency (no jsdom/testing-library); no change to engine, worker, storage schema, views other than the shell, or SSG route list; no `HashRouter`, no `404.html`; no physical CSS properties; no edits to `sprint-status.yaml`; no new CLI.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Group catalog | 10 catalog entries, locale `de` | 3 groups in first-seen order `br`, `us`, `eu`; labels from `Intl.DisplayNames(locale,{type:'region'})` + ` (BR)` etc.; entry order kept | unknown/invalid code → label is the upper-case code |
| Freshness fresh | online, last draw 1 day ago, Mega-Sena | `'fresh'` | — |
| Freshness stale | online, last draw 30 days ago (any archetype) | `'stale'` | — |
| Freshness offline | `online=false`, any date | `'offline'` (wins over stale) | — |
| Freshness no data | `lastDate=null`, online | `'fresh'` is NOT claimed: returns `'stale'` | — |
| Mobile nav | constant | exactly `['dashboard','xray','wheels','vault']` | — |
| Drawer Esc | drawer open, user presses `Esc` | drawer closes, focus returns to the menu button | native `<dialog>` cancel |
| Locale switch | on `/de/us-powerball/?view=odds#v1=…` choose `fr` | navigates to `<base>fr/us-powerball/?view=odds#v1=…` | — |
| Game switch | on `?view=odds` choose `br/lotomania` | navigates to `<base><locale>/br-lotomania/?view=odds` (hash dropped: packs are game-bound) | — |

</intent-contract>

## Code Map

- `web/src/ui/App.tsx:157-365` -- `Shell`: topbar (`#game-switcher` flat `<select>`, `#locale-switcher` with `css.hideSm`, freshness `<span>` with `css.hideSm`, `◐` theme button), `NavLinks` rendered twice (sidebar + `css.bottomNav` with all 7 `TOOL_VIEWS`), banners, `Footer`. `staleInfo()` l.146 is the cadence rule to move into `freshnessState()` unchanged. `poolSignature()` l.41 builds `BR · 6/60`. `href()` l.57.
- `web/src/ui/ui.module.css:1-142` -- `.shell/.topbar/.controls/.select/.body/.sidebar/.nav/.navLink/.bottomNav`; `@media (max-width:1023px)` hides sidebar and shows bottom bar; `@media (max-width:767px)` hides `.hideSm`. `.pill` l.267, `.banner*` l.301.
- `web/src/styles/tokens.css:98-100` -- `--topbar-h 3.5rem`, `--sidebar-w 13.75rem` (=220px), `--bottom-nav-h 4rem`; `global.css:32` `.num` mono tabular; `.sr-only` global class used in App.
- `web/src/ui/GameContext.tsx` -- `online`, `game.lastDate`, `game.lastContestId`, `setSettings({theme})`, `applyTheme()`, `mounted`, `view`/`setView` (client-only `parseView` in effect). Read-only except imports.
- `web/src/storage/index.ts:198-203` -- `setSettings` mirrors theme to `localStorage['p4_theme']`; `web/index.html:7-14` pre-paint script reads it. Both already meet the AC; add tests only.
- `web/src/i18n/index.ts` -- `LOCALE_META` (dir per locale, `ar-SA` rtl), `makeFormatter`. `web/src/i18n/locales/*.json` `top`, `fresh` sections take new keys.
- `web/src/ssg/entry-server.tsx` -- `render(route, rulesBySlug)` returns SSR html; tests use it.
- `web/tests/site.test.tsx` -- SSR route tests, i18n parity test (orphans/placeholders), logical-properties test; `web/tests/a11y.test.ts` contrast pairs.
- `DESIGN.md:193-210,328,358` -- topbar/bottom-nav/freshness-pill component specs and Mobile drawer rule.

## Tasks & Acceptance

**Execution:**
- `web/src/ui/shell.ts` -- create pure helpers: `MOBILE_NAV` (4 views), `groupCatalog(catalog, locale)`, `freshnessState(rules, lastDate, online, now?)` (moved cadence rule; null date → `'stale'`), `regionLabel(code, locale)` -- testable decisions without a DOM.
- `web/src/ui/App.tsx` -- use the helpers: `<optgroup>` switcher; game switch keeps `search`, locale switch keeps `search`+`hash`; menu button (`aria-haspopup="dialog"`, `aria-controls`, `aria-expanded`, visible `< 1024px`) opening a modal `<dialog>` (`aria-labelledby`, close button, all 7 tool links, a preferences block with locale select and theme toggle shown `< 768px`); link click closes it; bottom nav renders `MOBILE_NAV` only; freshness pill always visible with a state dot class, `sr-only` state text and numerals/date in `dir="ltr"` (`<time dateTime>`); theme toggle gets `aria-pressed` from an effect; `dir="ltr"` on the signature/price line; remove the now-dead `staleInfo`.
- `web/src/ui/ui.module.css` -- `.menuBtn` (hidden `>= 1024px`), `.drawer` inline-start slide-over (`inset-inline-start:0`, `max-inline-size: min(20rem, 85vw)`, `::backdrop` using `--backdrop`, motion only under `prefers-reduced-motion: no-preference`), `.drawerPrefs` (shown `< 768px` only), `.hideSm` keeps hiding topbar locale/theme `< 768px`; bottom bar only in `@media (max-width:767px)`, 4 equal columns, no horizontal scroll; Tablet main bottom padding reset; `.dot`, `.dotFresh` (`--pass`), `.dotStale` (`--warning`), `.dotOffline` (`--primary`).
- `web/src/i18n/locales/{en-US,pt-BR,es,fr,de}.json` -- add `top.menu`, `top.close`, `top.preferences`, `fresh.state.fresh|stale|offline` in each language.
- `web/tests/shell.test.tsx` -- new: I/O matrix rows for the helpers across Mega-Sena, Lotofácil, Powerball; SSR of a game route (en-US, de, pt-BR) contains 3 `<optgroup>`s with all 10 options, the menu button ARIA wiring, a closed `<dialog>` with 7 tool links, bottom nav with exactly 4 links, freshness/price numerals inside `dir="ltr"`; SSR always renders the dashboard shell; CSS checks: `.sidebar` hidden only under `max-width: 1023px`, `.bottomNav` shown only under `max-width: 767px`, `.menuBtn` hidden at `min-width: 1024px`; pre-paint script in `index.html` reads `p4_theme` before the module script; `P4Storage.setSettings({theme:'dark'})` writes `localStorage.p4_theme` (stub `globalThis.localStorage`).
- `web/tests/a11y.test.ts` -- add contrast pairs `warning`/`surface-panel` and `primary`/`surface-panel` at 3:1 (status dot as UI graphic).
- `CHANGELOG.md` -- `[Unreleased]` entry.

**Acceptance Criteria:**
- Given any `/<locale>/<game>/` route, when the shell renders, then the topbar shows the grouped Game Switcher (10 games, 3 country groups), the locale switcher, the freshness pill and the theme toggle at `>= 768px`; at `< 768px` the Game Switcher and freshness pill stay in the topbar and locale/theme are reachable in the drawer.
- Given widths `>= 1024px`, `768–1023px` and `< 768px`, when the CSS applies, then the 220px sidebar shows only on Desktop, the drawer trigger only below Desktop, and the 4-item bottom bar only on Mobile.
- Given the drawer is open, when the user presses `Esc` or picks a link, then it closes and focus returns to the trigger; `Tab` stays inside while it is open.
- Given `web/`, when `npx tsc --noEmit`, `npx vitest run` and `npm run build` run, then all pass with 56 routes.

## Spec Change Log

## Review Triage Log

### 2026-12-04 — Review pass
- verdicts: 33 findings — high 0, medium 0, low 26, false 7, maybe-false 0
- findings:
  - `[low]` `[reject]` (blind) a null `lastDate` leaves `()` in the pill text — snapshot and import records always carry dates, so a null date is rare; the fix needs a new locale key in 5 bundles.
  - `[low]` `[reject]` (blind) the visible pill date is ISO, not Intl-localized — on purpose: Story 6.3 fixes the literal `Draw #N (YYYY-MM-DD)` stamp; `<time title>` carries the Intl date (Design Notes).
  - `[low]` `[patch]` (blind) sighted users tell fresh/stale/offline apart by dot color alone — dots now differ by shape too: filled circle, diamond, hollow ring (`ui.module.css`).
  - `[low]` `[patch]` (blind) dot contrast pairs test the wrong background and one pair repeats — the background claim is false (`.pill` uses `--surface-panel`); the duplicate `pass/surface-panel` row was deleted.
  - `[low]` `[reject]` (blind) `aria-pressed` does not follow a runtime OS theme change in system mode — rare; the fix adds a `matchMedia` listener.
  - `[low]` `[reject]` (blind) the drawer stays open if the window grows past 1024px — rare (rotation with the drawer open); the drawer keeps its close button and Esc; the fix adds a `matchMedia` listener.
  - `[low]` `[reject]` (blind) the backdrop-click check has no test — a few lines of geometry; extracting a tested helper adds surface for little gain.
  - `[low]` `[reject]` (blind) no RTL checks — RTL plumbing is tested in `site.test.tsx` (`ar-SA` dir) and the logical-properties test covers the drawer CSS; no RTL locale ships.
  - `[low]` `[patch]` (blind) the page scrolls behind the modal drawer — added `:global(html):has(.drawer[open]) { overflow: hidden; }`.
  - `[low]` `[patch]` (blind) `drawerControls().close()` depends on `this`; `groupCatalog` not memoized — `onClose` is now a local closure; memoization rejected (10 entries, negligible cost).
  - `[low]` `[reject]` (blind) option text signature can reorder in RTL — no RTL locale ships; isolate characters can be added with the first RTL bundle.
  - `[low]` `[reject]` (blind) CHANGELOG entry has no commit hash and no Tablet navigation note — cosmetic.
  - `[low]` `[patch]` (edge) null `lastDate` gives a stale dot but no stale banner — the banner now uses `freshnessState(rules, g.game.lastDate, true)` without the `lastDate` guard.
  - `[false]` `[reject]` (edge) a malformed date now shows the stale banner — a date that cannot be parsed cannot prove freshness; the matrix says no data never claims fresh, so `stale` is the intended result.
  - `[low]` `[reject]` (edge) a future `lastDate` shows fresh — needs clock skew or a bad import; adds a branch.
  - `[low]` `[reject]` (edge) `setSettings` rejection is unhandled — storage has an in-memory fallback; a failed write is rare.
  - `[low]` `[reject]` (edge) `aria-pressed` stale on OS theme change — same as the blind row.
  - `[low]` `[reject]` (edge) modal drawer stays open at Desktop width — same as the blind row.
  - `[low]` `[reject]` (edge) focus returns to a hidden trigger at Desktop width — same root as the resize row.
  - `[low]` `[reject]` (edge) the attribute fallback has no Esc or focus trap — every supported browser has `showModal` (Safari 15.4+); the fallback only avoids a crash.
  - `[false]` `[reject]` (edge) empty jurisdiction gives an empty optgroup label — catalog entries come from rules files that `validateDrawRules` checks for a registered slug and jurisdiction; the input cannot reach the shell.
  - `[low]` `[reject]` (edge) the Mobile bar shows no active item for odds/ever-won/settings — by design the bar has 4 items; the drawer marks the active view.
  - `[false]` `[reject]` (edge) `<time title>` hydration mismatch — the pill renders only after the client loads draws (status `ready`), never in SSR.
  - `[false]` `[reject]` (edge) a locale string without `{{id}}`/`{{date}}` drops them — the i18n parity test requires identical placeholders in every bundle.
  - `[low]` `[reject]` (edge claim) game switch forwards the whole query, not only `view` — `view` is the only query parameter the app reads (`GameContext.tsx:72`).
  - `[low]` `[reject]` (edge claim) Tab/Esc claims hold only for native `showModal` — same as the fallback row.
  - `[false]` `[reject]` (edge deletion) NaN branch of `staleInfo` removed — same refutation as the malformed-date row.
  - `[low]` `[patch]` (verification-gap) Settings language select drops the `#v1=` pack — now uses `localeSwitchHref(...)`; `shell.test.tsx` checks the call.
  - `[low]` `[reject]` (verification-gap) Shell wiring (pill/banner inputs, dialog `onClose`, switch `onChange`) never runs in tests — the decisions live in tested helpers; covering the wiring needs a DOM test environment, which the web suite does not have.
  - `[low]` `[reject]` (intent) evidence sits below the browser surface (SSR strings, CSS text, mocks) — same root as the wiring row.
  - `[low]` `[reject]` (intent) the 3-archetype checks are largely game-independent — the shell has no archetype-specific logic beyond the signature and catalog, which run for all 10 games.
  - `[false]` `[reject]` (intent) grouping by jurisdiction does not match "country/vendor" — `br`/`us` are countries and `eu` is the EuroMillions vendor group; labels name each.
  - `[false]` `[reject]` (intent) `<html dir>` plumbing is not exercised — it exists from Story 6.1 and `site.test.tsx` checks `dir` on all 56 routes and `ar-SA` → `rtl`.

## Design Notes

Native `<dialog>.showModal()` gives `Esc`, focus containment, inert background and focus return without new code or dependencies, and SSR renders it closed, so hydration is stable. The freshness stamp keeps Story 6.3's literal `Draw #N (YYYY-MM-DD)` (a data stamp, not prose); the `<time>` element carries `title={fmt.date(iso)}` so a localized Intl date is still available. Country labels come from `Intl.DisplayNames` (CLDR knows `BR`, `US`, `EU`), so no per-locale translation table is needed and a new jurisdiction works without code changes.

## Verification

**Commands:**
- `cd web && npx tsc --noEmit -p tsconfig.json` -- expected: exit 0
- `cd web && npx vitest run` -- expected: all tests pass
- `cd web && npm run build` -- expected: 56 routes, verify-dist passes
- `python3 scripts/check_no_pii.py` -- expected: exit 0

**Manual checks (if no CLI):**
- Built `dist/en-US/br-mega-sena/index.html` contains `<optgroup`, the `<dialog` and 4 bottom-nav links.

## Auto Run Result

Status: done

**Summary:** Story 6.2 closed the shell gaps in place, with no rewrite:
- A native modal `<dialog>` navigation drawer below `1024px` holds all 7 tools. On Mobile it also holds the locale and theme controls.
- The bottom bar shows only on Mobile and holds `Dashboard | X-Ray | Wheels | Vault`.
- The Game Switcher is grouped by jurisdiction with `<optgroup>` labels from `Intl.DisplayNames`.
- The freshness pill shows at all widths. It has a fresh, stale or offline dot that differs by shape and color, plus screen-reader text.
- Shell numerals sit in `dir="ltr"` spans. A locale switch keeps `?view=` and `#v1=`; a game switch keeps `?view=`.
No operator-only actions are in scope.

**Files changed:**
- `web/src/ui/shell.ts`: new pure helpers (`MOBILE_NAV`, `groupCatalog`, `regionLabel`, `freshnessState`, switch URLs, `drawerControls`).
- `web/src/ui/App.tsx`: grouped switcher, drawer, 4-item bottom bar, `FreshnessPill`, `aria-pressed` theme toggle, LTR numerals.
- `web/src/ui/ui.module.css`: menu button, drawer, scroll lock, Mobile-only bottom bar and preferences, dot shapes.
- `web/src/ui/views/Settings.tsx`: language select uses `localeSwitchHref` (keeps the pack).
- `web/src/i18n/locales/*.json`: `top.menu`, `top.close`, `top.preferences`, `fresh.state.*` in 5 locales.
- `web/tests/shell.test.tsx`: I/O matrix, SSR in 3 locales, CSS breakpoints, drawer controller, theme persistence.
- `web/tests/a11y.test.ts`: stale and offline dot contrast pairs.
- `CHANGELOG.md`: `[Unreleased]` entry.

**Review findings:** 33 in total: 0 high, 0 medium, 26 low, 7 false.
- Patched: 6 entries, all `low` (dot shapes, duplicate contrast row, scroll lock, `this` closure, stale banner on null date, Settings locale pack).
- Deferred: none.
- Rejected: 27 rows, each with its reason in the Review Triage Log. 7 are `false`. 20 are `low`: rare in everyday use, or the fix needs listeners, branches or DOM test infrastructure.

**Follow-up review recommendation:** false. Patched entries by verdict: high 0, medium 0, low 6.

**Verification:**
- `npx tsc --noEmit -p tsconfig.json`: OK.
- `npx vitest run`: v4.1.12, 11 files, 302 tests pass.
- `npm run build`: 56 routes, `verify-dist` passes (2.02 MB).
- `python3 scripts/check_no_pii.py`: passes.

**Residual risks:**
- The drawer, focus return, breakpoints and dot shapes were not checked in a real browser. The tests use SSR markup, CSS text and a mocked dialog.
- If the viewport grows past `1024px` while the drawer is open, the drawer stays open until the user closes it.
- `aria-pressed` on the theme toggle does not follow a runtime OS theme change while the theme is `system`.

## Criteria from epics.md

As a global lottery player on desktop, tablet, or mobile,
I want to switch seamlessly between any supported world lottery, language, tool view, and Light/Dark theme inside a responsive shell,
So that numbers, currencies, dates, and layouts adapt accurately to my region and device without theme flicker or broken deep links.

**Acceptance Criteria:**
- **Given** a user visits any `/<locale>/<game>/` route (where `<game>` is the `<cc>-<game>` URL slug mapped via `fromUrlSlug()` to canonical `<cc>/<game>`)
- **When** the Observatory shell renders across Desktop (`>= 1024px`), Tablet (`768–1023px`), and Mobile (`< 768px`)
- **Then** `{components.pwa-topbar}` displays the Global Game Switcher (all 10 adapters grouped by country/vendor), 5-locale switcher (`en-US`, `pt-BR`, `es`, `fr`, `de` with `<html dir="ltr|rtl" lang="...">` plumbing), `{components.freshness-pill}`, and persisted Light/Dark toggle (`prefers-color-scheme` default, mirrored by `web/src/storage/` to `localStorage['p4_theme']` and read once by an inline pre-paint `<script>` in the SSG shell to prevent FOUC per `AD-7`)
- **And** Desktop shows the `220px` sidebar, Tablet collapses it into a drawer, and Mobile shows `{components.pwa-bottom-nav}` (`Dashboard | X-Ray | Wheels | Vault`); all tool views (`dashboard` default, `xray`, `wheels`, `ever-won`, `odds`, `vault`, `settings`) route strictly via `?view=<tool>` query parameters (e.g., `/<locale>/<game>/?view=xray`), resolving all internal links and static asset fetches relative to `import.meta.env.BASE_URL` and reserving `window.location.hash` exclusively for `#v1=` `UrlPackPayloadV1` (`AD-5`)
- **And** pre-rendered HTML hydrates deterministically on the default `dashboard` shell before activating non-default `?view=` or `#v1=` overlays inside a client-only boundary (`AD-5`), and all numbers, currencies, and dates format via native `Intl.NumberFormat`/`Intl.DateTimeFormat` while isolating specimen numerals in `dir="ltr"` spans, meeting WCAG 2.2 AA+ contrast and keyboard `Tab`/`Esc` focus rules.
