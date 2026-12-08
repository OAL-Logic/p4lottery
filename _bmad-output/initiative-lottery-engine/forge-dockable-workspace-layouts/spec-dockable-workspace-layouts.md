---
title: "Dockable workspace layouts: rebuild spec and implementation plan"
status: draft-for-review
date: 2026-12-08
source: forge-dockable-workspace-layouts.md (locked decisions) + repo grounding
scope: one React UI (`web/`) serving the web PWA and the desktop bundle
---

# Dockable workspace layouts: rebuild spec and implementation plan

## 0. Basis

Decisions this spec builds on (all locked in the forge session):

| Decision | Consequence for this spec |
| --- | --- |
| One UI codebase: TypeScript/React (`web/`) for desktop and web. Python engine stays behind FastAPI. Qt Cockpit is rebuilt in React, then retired. | One layout model, one JSON format, one docking integration. |
| PWA is isolated and works with no backend. Python-engine features are on by default in the desktop bundle and opt-in in the PWA. | Panels have capability requirements. Missing capability gives a placeholder tab, never a removal. |
| Panels have a `kind`: `workspace` or `tool`. | Registry and drop rules depend on `kind`. |
| Docking is opt-in and applies at desktop widths only (>= 1024 px). | A "simple mode" (today's one-view-at-a-time behaviour) stays the default. |
| Express, Studio and Lab are **modes**. "Perspective" means a user-saved named layout. | Naming in UI copy and code. |
| Personas: Jimmy (visual, mobile) and Ky (CLI-first, automation-driven). | Automation delivers declarative **view specs** to an inbox. No step commands in v1. |
| Docking library: adopt dockview, gated by a Phase 0 spike. | Section 7. |

**Reality check from the repo (this changes the "retrofit" estimate):**

- The web app has no panels today. `web/src/ui/App.tsx` renders one of seven views through a `switch(view)` on `?view=`. Static pre-rendered routes exist per `/<locale>/<game>/`.
- The Qt Cockpit has `DockingManager` and `PerspectiveManager`, but only `telemetry` is registered as a dock (`desktop/src/shell/main_window.py`). The other nine IDs in `PerspectiveManager` (`ticket_store`, `quick_diagnostics`, `pool_builder`, `filter_builder`, `fault_tolerance`, `wheeling_studio`, `database_hub`, `trend_analytics`, `ticket_auditor`) are named but not registered. Studio and Lab lay out their sections in fixed `QSplitter` widgets. The "panels" that exist are the sections inside the three mode views.

---

## 1. Panel inventory

Classes: **W** = primary workspace area, **T** = dockable tool panel, **M** = transient or modal, **C** = chrome that never moves.

### 1.1 Web views (today)

| Panel ID | Today | Class | Needs engine | Fixed position or size assumption (rebuild cost) |
| --- | --- | --- | --- | --- |
| `dashboard` | `views/Dashboard.tsx` (495 lines) | W | no (Worker) | Heatmap and chart SVGs size to the full main column. `.body` caps width at `max-inline-size: 1280px`. |
| `xray` | `views/XRay.tsx` (395) | W | no | Pick grid uses `repeat(var(--cols,10), …)` and assumes a wide column. Histogram sliders are fixed-height SVG. |
| `wheels` | `views/Wheels.tsx` (360) | W | no | 3-step wizard assumes full width. A4 print CSS (`6.5mm` cells) assumes the page is this view. |
| `ever-won` | `views/EverWon.tsx` (206) | W | no | Low risk. |
| `odds` | `views/Odds.tsx` (145) | W | no | Low risk. |
| `vault` | `views/Vault.tsx` (305) | W | no | A4 print CSS. Safari portability banner is view-level. |
| `settings` | `views/Settings.tsx` (157) | W (non-default-dockable) | no | Low risk. Hosts "Reset layout" so it must stay reachable. |

### 1.2 Cockpit sections to rebuild (from `desktop/src`, baseline pending open question 2)

| Panel ID | Today (Qt) | Class | Needs engine | Fixed assumption |
| --- | --- | --- | --- | --- |
| `mode.express` | `perspectives/express/view.py` (strategy archetypes, diagnostic scanner, verdict badge) | W | yes | Fixed layout inside one view. |
| `mode.studio` | `perspectives/studio/view.py` | W | yes | Horizontal `QSplitter`. |
| `mode.lab` | `perspectives/lab/view.py` | W | yes | Horizontal `QSplitter`. |
| `filter-graph` | Studio group "Combinatorial filter graph" (`filter_builder`) | T | yes | Section of a fixed splitter. |
| `fault-tolerance` | Studio group | T | yes | Same. |
| `wheeling-studio` | Studio group (`wheeling_studio`, `tabs/wheeling.py`) | T | yes | Same. |
| `pipeline-telemetry` | Studio "Streaming engine" group + the one registered dock `telemetry` | T | yes | Only panel already a dock (bottom). |
| `database-hub` | Lab group (`database_hub`) | T | yes | Section of splitter. |
| `trend-analytics` | Lab chart tabs (skips, gap histogram, prize distribution) | T | yes | Tabs inside one widget. |
| `ticket-store` | declared in `PerspectiveManager` only | T | yes | Not built as a dock. |
| `ticket-auditor` | declared only (`tabs/verification.py` is the nearest) | T | yes | Not built. |
| `quick-diagnostics`, `pool-builder` | declared only | T | yes | Not built. |

Per-panel engine fallbacks (a Worker version) are decided panel by panel when each is rebuilt. Until then they require the engine.

### 1.3 Transient, modal, chrome

| Item | Class | Notes |
| --- | --- | --- |
| Nav drawer (`<dialog>`, `drawerControls` in `ui/shell.ts`) | M | Stays the narrow-viewport navigation. Never docked. |
| Cockpit dialogs: filter assistant wizard, position tickets, number dossier, pattern search, quick calculator, backtest dialog | M | One-level modal only (EXPERIENCE bans deeper stacks). |
| CSV/JSON import, export, Vault export | M | Same rule. |
| Top bar: brand, game switcher, locale, theme, freshness pill, offline banner | C | Sticky. Offsets the sidebar through `--topbar-h`. |
| Left navigation (`.sidebar`, `navLinks`) | C | Becomes "open or focus this panel" in dock mode. |
| Equal-probability honesty notice and disclaimers footer | C | Non-dismissible. The notice is part of the generator panel and cannot be removed from it. |
| Inbox button (rail) and **Panels** menu button | C | Always visible. Reachability guarantee depends on them. |
| Mobile bottom bar (4 tools) | C | Narrow viewports only. Not part of docking. |

### 1.4 Rebuild-cost flags (the real work)

1. `switch(view)` in `App.tsx` and `?view=` routing assume exactly one view. Dock mode needs a `PanelHost`. Simple mode keeps the switch.
2. `.body` has `max-inline-size: 1280px` and a sticky sidebar. Dock mode removes the cap.
3. SSG pre-render (`web/src/ssg/`) emits the default layout. The dock host mounts after hydration (client only). The pre-rendered HTML must stay unchanged with the flag off.
4. `GameContext` is global. All panels share one game in v1.
5. Worker jobs (`PROGRESS` and `CANCEL`) belong to a view today. They must belong to a panel instance (section 4).
6. Print CSS in Wheels and Vault assumes it is the page. Print is allowed in simple mode, and in dock mode it prints the focused panel only.
7. Charts re-measure on container size. Resize needs a throttled strategy (section 8).
8. Naming collision: EXPERIENCE "altitudes" (Ritual, Explorer, Lab) and Cockpit modes (Express, Studio, Lab) overlap in the word "Lab". Resolve in copy before shipping Studio and Lab panels.

---

## 2. Layout model

### 2.1 Principles

- We own the schema. dockview is a renderer behind an adapter (`toDockview` and `fromDockview`). The adapter keeps the in-house fallback cheap and gives us migrations.
- Regions use logical names `start` and `end` (physical left and right in LTR) so RTL mirrors without a second schema. The UI shows "left" and "right" in LTR.
- Sizes are ratios of the parent, with minimum pixels coming from the registry.
- Invariant **I1**: every registry panel ID is in exactly one place: a tab, a rail, `parked.closed`, `parked.unavailable`, `parked.new`, or `orphans`.
- Invariant **I2**: `center` holds at least one workspace panel.

### 2.2 Panel registry entry (code, not stored)

```jsonc
// Annotated: comments are not valid JSON. One entry per panel.
{
  "id": "xray",                    // stable forever. Rename needs an alias (section 5.4)
  "kind": "workspace",             // "workspace" | "tool"
  "titleKey": "panel.xray.title",  // i18n key
  "descriptionKey": "panel.xray.desc", // one sentence. Used by add-panel list and placeholders
  "icon": "grid",
  "requires": [],                  // capability names: [] | ["engine"] | ["engine:wheel-solver"]
  "allowedRegions": ["center"],    // workspace: ["center"]. tool: any of start|end|top|bottom|center
  "defaultRegion": "center",
  "min": { "w": 480, "h": 320 },   // px, CSS pixels
  "singleton": true,               // one instance per layout in v1
  "railPriority": 0,               // lower collapses to a rail first when space runs out
  "paramsSchemaRef": "panel.xray.params.v1", // JSON Schema for tab params
  "aliases": [],                   // previous IDs
  "retired": null                  // or { "since": "0.9.0", "replacement": "id|null", "reason": "…" }
}
```

### 2.3 Layout document (stored)

```jsonc
// Annotated schema (comments are not valid JSON).
{
  "schema": 1,                      // integer. Migrations are pure functions n -> n+1
  "id": "live:main",                // "live:<workspace>" | "persp:<uuid>" | "builtin.<slug>"
  "name": "Observatory",
  "origin": "live",                 // "live" | "user" | "builtin" | "inbox" (temporary)
  "base": { "id": "builtin.observatory", "rev": 3 }, // perspective this live layout was loaded from (for drift)
  "manifest": {
    "registryRev": 1,               // bumped by every release that changes the registry
    "panels": ["dashboard", "xray"] // all IDs known when this layout was last saved
  },
  "regions": {                      // center is required. Others are optional
    "center": { "root": "<Node>" },
    "start":  { "size": { "px": 320 }, "collapsed": false, "root": "<Node|null>" },
    "end":    { "size": { "px": 360 }, "collapsed": false, "root": "<Node|null>" },
    "top":    { "size": { "px": 120 }, "collapsed": false, "root": "<Node|null>" },
    "bottom": { "size": { "px": 240 }, "collapsed": false, "root": "<Node|null>" }
  },
  "rails": {                        // parked panels per edge: icon on the rail, drawer on click
    "start": [], "end": [], "top": [], "bottom": []   // ordered arrays of { "panel", "lastPlacement" }
  },
  "parked": {
    "closed": [],                   // closed by the user: listed in the Panels menu
    "unavailable": [],              // capability missing: placeholder tab when placed, listed disabled otherwise
    "new": []                       // added by a release: not placed, shown with a "new" badge
  },
  "orphans": [],                    // retired panels: { "panel", "lastPlacement", "params", "since" }. Never dropped silently
  "floating": [],                   // RESERVED. Not rendered in v1 (section 2.5)
  "activePanel": "dashboard",
  "history": []                     // last 20 migration and repair events, shown in "Layout history"
}

// Node = Split | Group
// Split: { "type": "split", "dir": "row"|"col", "sizes": [0.5, 0.5],  // ratios, sum 1, length = children
//          "children": [ "<Node>", "<Node>" ] }                       // >= 2 children. A single child is normalized away
// Group: { "type": "group", "id": "g-1",
//          "tabs":   [ { "panel": "xray", "params": { } } ],          // params validated against paramsSchemaRef
//          "active": "xray",
//          "pinned": ["xray"] }                                       // pinned tabs never collapse into the overflow menu
// Rules: tool panels may sit in any allowedRegions. Workspace panels only in center.
//        Group.tabs is never empty. An empty group is removed during normalization.
```

Anchor points a panel can attach to:

| Anchor | Meaning |
| --- | --- |
| `region:<name>` | Dock into a region edge (`start`, `end`, `top`, `bottom`). Creates the region root if empty. |
| `group:<id>:center` | Add as a tab in that group. |
| `group:<id>:<edge>` | Split that group on `top`, `bottom`, `start` or `end`. |
| `rail:<edge>` | Park on an edge rail. |

### 2.4 Default layout (`builtin.observatory`, same as today's single-view behaviour)

```json
{
  "schema": 1,
  "id": "builtin.observatory",
  "name": "Observatory",
  "origin": "builtin",
  "manifest": {
    "registryRev": 1,
    "panels": ["dashboard", "xray", "wheels", "ever-won", "odds", "vault", "settings",
               "pipeline-telemetry", "ticket-store"]
  },
  "regions": {
    "center": {
      "root": {
        "type": "group", "id": "g-main",
        "tabs": [{ "panel": "dashboard" }],
        "active": "dashboard",
        "pinned": []
      }
    },
    "bottom": { "size": { "px": 240 }, "collapsed": true, "root": null },
    "end":    { "size": { "px": 360 }, "collapsed": true, "root": null }
  },
  "rails": {
    "start": [], "top": [],
    "end":    [{ "panel": "ticket-store",       "lastPlacement": "region:end" }],
    "bottom": [{ "panel": "pipeline-telemetry", "lastPlacement": "region:bottom" }]
  },
  "parked": { "closed": [], "unavailable": [], "new": [] },
  "orphans": [],
  "floating": [],
  "activePanel": "dashboard",
  "history": []
}
```

Other views (`xray`, `wheels`, and the rest) are not placed. They are reached from the sidebar. In dock mode a sidebar click opens or focuses the panel as a tab in the last active workspace group. `ticket-store` and `pipeline-telemetry` need the engine, so on a PWA without an engine their rail icons open a placeholder drawer.

Second built-in, shown as a structural fragment (`builtin.side-by-side`):

```json
{
  "regions": {
    "center": {
      "root": {
        "type": "split", "dir": "row", "sizes": [0.5, 0.5],
        "children": [
          { "type": "group", "id": "g-a", "tabs": [{ "panel": "dashboard" }], "active": "dashboard", "pinned": [] },
          { "type": "group", "id": "g-b", "tabs": [{ "panel": "xray" }, { "panel": "wheels" }], "active": "xray", "pinned": [] }
        ]
      }
    }
  }
}
```

### 2.5 Floating windows

Not in v1. The schema reserves `floating[]` (group, bounds, z-order) so later support needs no migration, and a v1 app that reads one parks its panels in the rail instead of dropping them.

Reasons:

- Dragging off-screen is the most common way for a panel to become unreachable (section 4).
- Pop-out OS windows are weak in the pywebview shell and untested on Safari.
- The v1 user value (Jimmy side by side, Ky inbox views) needs splits and tabs, not floats.

---

## 3. Direct manipulation

### 3.1 Drag source and handle

- Every tab is a drag handle (whole tab surface, 5 px threshold, so click still selects).
- The empty strip of a group's tab bar drags the whole group.
- Each panel header shows a grip icon (`⋮⋮`) for discoverability. It has `aria-label="Move panel"`.
- Drag is pointer-based (mouse, pen). Touch does not drag. Narrow viewports have no dock mode.
- A **single-pointer alternative** exists for every drag: "Move panel…" command (section 8.2). This meets WCAG 2.2 criterion 2.5.7.

### 3.2 Drop targets

While a drag is active, the pointer is hit-tested against the group under it.

| Target | Hit area | Result | Label chip (text, not colour only) |
| --- | --- | --- | --- |
| Group centre | inner area, beyond the edge bands | Add as tab (at tab-bar index if over the tab strip) | "Add to tabs" |
| Group edge top, bottom, start, end | band = 25% of that dimension, clamped 40 to 160 px | Split the group on that edge | "Split right", "Split below", … |
| Region edge | 24 px strip at the window edge | Dock into that region | "Dock left" (LTR), "Dock bottom", … |
| Rail | the rail strip | Park on rail | "Park to rail" |
| Corner overlap | two edge bands overlap | Nearest edge wins. Tie goes to the vertical axis. | as per edge |

### 3.3 Hover and drag feedback (build values)

| Element | State | Visual |
| --- | --- | --- |
| Tab | hover | Background `--surface-hover`, grip icon visible. |
| Tab | focus | 2 px `--primary` ring (EXPERIENCE focus-ring rule). |
| Tab | dragging | Source tab drawn with dashed outline and 40% opacity in place. |
| Drag ghost | dragging | Chip with icon and title, 90% opacity, offset (12, 12) px from the pointer, no shadow stack. |
| Drop overlay | valid target | Filled rect: `--primary` at 18% alpha, 2 px `--primary` border, 4 px radius, covering exactly the area the panel will occupy. Fades in over 120 ms. Instant when `prefers-reduced-motion`. |
| Label chip | valid target | Centered in the overlay, `text-xs uppercase`, `--primary` text on `--surface-card`. |
| Drop overlay | invalid target | Neutral grey dashed border, no fill, chip reads "Not allowed: <reason>" (for example "Workspace panels stay in the centre"). Pointer cursor `not-allowed`. |
| Tab strip | tab insert point | 2 px vertical `--primary` caret between tabs. |
| Divider | hover | 6 px hit area, 2 px `--primary` line, cursor `col-resize` or `row-resize`. |
| Divider | dragging | Snap guide: 1 px `--primary` line across the aligned span, with a small label of the snap kind ("aligned", "1/2", "1/3"). |
| Rail icon | drag over | Icon scales to 1.15, label chip "Park to rail". |
| Whole app | drag active | `pointer-events: none` on panel content so charts never swallow the drag. `user-select: none`. |

The overlay and every label also go to a polite `aria-live` region (section 8.2).

### 3.4 Magnetic edges and sizes

Goal: dividers align and no panel ends up 3 px off.

- Sizes are stored as ratios and rendered as whole device pixels (rounded after layout, remainder given to the last child).
- While a divider drags, candidate snap lines come from:
  1. every other divider on the same axis in the same region root (alignment across nested splits),
  2. ratios 1/4, 1/3, 1/2, 2/3, 3/4 of the parent,
  3. equal sizes among siblings,
  4. the minimum-size clamp.
- Snap threshold is 8 CSS px. The nearest candidate inside the threshold wins. Release inside the threshold commits exactly the snap value.
- Hold `Alt` to disable snapping. Release outside any threshold commits the free value, rounded to a whole pixel.
- Region sizes (px) snap to multiples of 8.

### 3.5 Minimum sizes

- Each registry entry has `min {w,h}`. A divider **clamps** at the minimum. It never collapses a panel by dragging.
- If every child cannot meet its minimum (window shrank), the overflow policy runs (section 4.2) instead of violating minimums.
- Defaults: workspace 480 x 320, tool 240 x 160, tab bar group at least 120 px wide.

### 3.6 Ambiguous or invalid drops

| Situation | Behaviour |
| --- | --- |
| Pointer in a gap between zones | Keep the previous target while the new candidate wins by less than 8 px (hysteresis). |
| No valid target for 150 ms | Overlay disappears. Release cancels. Panel returns to its origin. No toast. |
| Workspace panel onto a tool region | Invalid, with a reason chip. |
| Last workspace panel out of the centre | Invalid ("Centre needs one workspace panel"). I2. |
| Drop would create a child smaller than its minimum | The overlay shows the closest valid size, or invalid if none. |
| Drop onto a placeholder tab group | Valid. Placeholders are real panels. |
| `Esc` during drag | Cancel, restore everything. |
| Release outside the window | Cancel. |

---

## 4. Overflow and reachability

### 4.1 Tab bar overflow

1. The tab bar measures its tabs on every size change (ResizeObserver, one rAF).
2. When tabs do not fit, unpinned tabs collapse into a `⋯` button at the end of the strip, last tab first.
3. **Pinned tabs never collapse.** The active tab never collapses.
4. If pinned tabs alone do not fit, they switch to icon-only (32 px). If they still do not fit, the group parks to the rail (4.2).
5. The `⋯` menu lists hidden tabs with icon and title, supports type-ahead, and shows a marker for hidden tabs with unread state. Selecting one swaps it with the least recently used visible unpinned tab, so the selected tab becomes visible.

### 4.2 Rails and drawers

- Each edge has a 28 px rail. It shows when that edge has parked panels, and always while dock mode is on and a drag is active.
- A parked panel is an icon with a tooltip, a badge (job running, unread, unavailable), and a keyboard stop in the rail's roving tabindex.
- Click opens a **drawer** over the content (it does not resize the layout). Width is the last drawer width (240 to 480 px), stored in the layout.
- A drawer auto-hides on blur, `Esc`, or a click outside, after a 400 ms grace time. A pin button in the drawer header re-docks the panel at `lastPlacement`.
- Collapsing a group (header chevron) parks all of its tabs on the nearest edge rail.
- When the window shrinks and minimums cannot be met, tool regions park to rails in this order: lowest `railPriority` first, then bottom, end, start, top. **Workspace panels never collapse.**
- Worker jobs keep running for parked panels. The rail icon shows a progress badge. Closing a panel (✕) cancels its jobs. A parked panel keeps them.

### 4.3 "No panel can become unreachable"

The **Panels** menu (a chrome button that cannot be hidden) lists every registry panel with its state. It is the single recovery surface. The same list is in the command palette and the add-panel menu.

| Way a panel disappears | Recovery |
| --- | --- |
| Closed with ✕ | Listed under `parked.closed`. Panels menu, "Reopen closed panel" (undo for 10 s via toast), command palette. |
| Hidden by tab overflow | `⋯` menu. Panels menu. |
| Group or region collapsed | Rail icon. Panels menu. |
| Window too small for minimums | Parks to rail automatically. Panels menu. |
| Capability missing (no engine) | Stays in layout as a placeholder tab: title, one sentence of what it needs, "Connect engine" action. Panels menu shows it disabled with reason. |
| Panel crashes (render error) | Error boundary placeholder: "Panel failed. Reload panel / Reset this panel's settings". Other panels keep working. |
| Removed or renamed in a release | Alias redirect, or tombstone tab from `orphans` (section 5.4). |
| Layout file corrupt, wrong schema, or violates I1 | Repair first (unknown IDs go to `parked`). If unreadable, load last good checkpoint, then the built-in. The bad document is kept as a `.corrupt` backup and a notice appears. |
| Panel placed outside the visible window | Cannot occur in v1 (no floats). On load, region sizes clamp to the window. |
| Whole UI unusable | `Reset layout` in Panels menu, command palette, Settings view, and URL `?layout=reset`. Reset takes a checkpoint first, so it is undoable. |

Verification: a property test generates random edit sequences and checks I1 and I2 after every step. An e2e test runs each row above.

---

## 5. Persistence

### 5.1 Two layers

| Layer | What | Key | Write rule |
| --- | --- | --- | --- |
| **Checkpoint memory** (live layout) | The current layout, restored exactly on reopen | `live:<workspace>` | Autosave 500 ms after the last change. Flush on `visibilitychange` and `pagehide`. Atomic: write the new record, then move the pointer. Ring of the last 5 checkpoints. |
| **Stage marks** (perspectives) | Named layouts the user saves | `persp:<uuid>` | Written only by an explicit user action. |

**Scope key (decision, flagged as open question 1):** one live layout per local profile and workspace (`main`). Not per game. The selected game is panel state, not layout. Reason: ten games would mean ten arrangements to maintain. There are no accounts. "Per user" means the local profile, which keeps layouts out of any PII path.

### 5.2 Storage location

`LayoutStore` is an interface with two adapters (two adapters make the seam real):

| Mode | Adapter | Location |
| --- | --- | --- |
| Web PWA, no engine | IndexedDB (Dexie, existing `web/src/storage`) | New `layouts` table. Records are small (under 20 KB). |
| Desktop bundle (engine present) | Engine file store | JSON files in the user data directory, through `PUT /ui/layouts/<id>`. Git-ignored. Avoids webview storage clearing. |

Safari can clear PWA storage after 7 days of inactivity. The existing Vault portability banner pattern applies. Perspectives export to JSON.

Privacy: layouts hold panel IDs, sizes and registered params only, no ticket data and no personal data. Exported layouts and view specs run through the PII redactor before writing, per the project policy.

### 5.3 Schema versioning and migration

- `schema` is an integer. Each change adds `migrate(n -> n+1)`, a pure function with fixture tests (one stored sample per past version).
- Migration never mutates in place. It writes the migrated copy and keeps the original as `backup:v<n>` for the last 3 migrations.
- Unknown fields are preserved (pass-through).
- A stored `schema` newer than the app (downgrade): open read-only, use the built-in layout, and never overwrite the stored record.

### 5.4 Registry change rule (never drop a layout silently)

On every load, compare `manifest.panels` with the current registry:

| Change | Handling |
| --- | --- |
| Panel **added** | Goes to `parked.new` (not placed). The Panels menu shows a "new" badge and a one-time notice "N new panels". Built-in layouts may place it (`autoPlace` in the release's built-in definition). User layouts never auto-place. |
| Panel **renamed** | The registry entry carries `aliases: ["old-id"]`. IDs in layouts and perspectives are rewritten. |
| Panel **removed** | CI fails unless the registry has `retired: {since, replacement?, reason}`. The panel moves to `orphans` with its last placement and params. If it was placed, a **tombstone tab** stays in its slot: "<title> was removed in v<X>. [Dismiss] [Learn more]". Only the user dismisses it. |
| Panel params schema changed | Params migrate with the panel schema version. On failure the params reset to defaults and the event is logged in `history`. |
| Group or split becomes empty | Normalize the tree (remove empty groups, merge single-child splits). Log in `history`. |

Every automatic change appends to `history` (last 20 entries), shown under "Layout history".

### 5.5 Stage marks (perspectives)

- Operations: **save** (new from live), **save changes** (overwrite), **duplicate**, **rename**, **delete**, **restore** (apply to live), **export** and **import** (JSON, redacted).
- Restore takes a checkpoint first, so one undo returns to the previous live layout.
- Delete is soft: a 10 s undo toast, then moved to a Trash kept 30 days.
- **Built-ins** ship inside the app, read-only, versioned with the release: `builtin.observatory` (default, today's behaviour), `builtin.side-by-side`, `builtin.analyst` (centre plus bottom telemetry and end-side ticket store). They can be duplicated and can never be deleted. "Reset to default" applies a fresh copy of `builtin.observatory`.
- **Drift:** compare the live layout with `base` after normalization. Ratios are quantized to 1% and `activePanel`, active tabs and drawer widths are ignored. Any structural or placement difference, or a size difference beyond 2%, counts as drift.

---

## 6. Perspective management UI ("tide chart")

### 6.1 Surface

A chip in the top bar, shown only in dock mode: `◐ Analyst` (name) with `•` when drifted.

Popover (keyboard-first, one level, no modal):

```
┌────────────────────────────────────────────┐
│ Perspectives                               │
│ BUILT-IN                                   │
│  ○ Observatory         (default)           │
│  ○ Side by side                            │
│  ○ Analyst                                 │
│ MINE                                       │
│  ● Draw night   • modified   ⋯             │
│  ○ Wheel study                ⋯            │
│ ────────────────────────────────────────── │
│ [Save changes] [Revert]   (when drifted)   │
│ [Save as new…] [Reset to default]          │
└────────────────────────────────────────────┘
```

Row menu `⋯`: duplicate, rename, delete (not on built-ins), export.

### 6.2 States

| State | Chip | Popover |
| --- | --- | --- |
| **Clean** | Name | No drift controls. |
| **Drifted** | Name + `•`, tooltip "modified since saved" | Save changes and Revert enabled. |
| **Detached** (live layout has no base perspective) | "Unsaved layout" | Save as new emphasized. |
| **Temporary** (an inbox view spec is open) | Title + "from <source>" | Top banner: "Viewing <title>. [Back to my layout] [Save as perspective]". Normal drift controls apply to it. |
| **Applying** | Name | 150 ms transition. Panel params and scroll are kept. |
| **Needs repair** (stored record invalid) | Warning icon on the row | Row actions: Repair, Delete. |

### 6.3 Transitions

```mermaid
stateDiagram-v2
    [*] --> Clean
    Clean --> Drifted: user edits layout
    Drifted --> Clean: Save changes
    Drifted --> Clean: Revert (checkpoint taken first)
    Drifted --> Drifted: further edits
    Clean --> Applying: pick another perspective
    Drifted --> Applying: pick another perspective (checkpoint first)
    Applying --> Clean: applied
    Clean --> Detached: Reset to default / delete base
    Detached --> Clean: Save as new
    Clean --> Temporary: open inbox spec
    Drifted --> Temporary: open inbox spec (checkpoint first)
    Temporary --> Clean: Back to my layout
    Temporary --> Clean: Save as perspective
```

Rules: Revert, Reset to default, Restore, and "open inbox spec" all take a checkpoint first. They show an undo toast (10 s) instead of a confirm dialog, because modal stacks are banned.

### 6.4 Automation view specs and the inbox (locked in the forge)

Declarative only. The UI decides how to render.

```jsonc
// ViewSpecV1 (annotated; comments are not valid JSON)
{
  "schema": 1,
  "id": "vs-2026-12-08T03:00Z-flow-scan",    // idempotency key: same id replaces the entry
  "title": "Overnight cycle scan, br/mega-sena",
  "source": "schedule",                       // "cli" | "mcp" | "webhook" | "sse" | "schedule"
  "summary": "Delay Z-scores and co-occurrence for the last 30 draws.",
  "game": "br/mega-sena",
  "layout": { "ref": "builtin.side-by-side" },// or an inline Layout document. Validated like any layout
  "panels": {                                 // params per panel, validated against paramsSchemaRef
    "dashboard": { "window": 30 },
    "xray": { "pickState": { "fixed": [7, 14] } }
  }
}
```

- A spec never changes the live layout. It lands in the **inbox** (edge-rail button with a badge). Each entry shows title, source, time and summary.
- Opening an entry renders a **Temporary** perspective (6.2). "Back" restores the live layout exactly. "Save as perspective" keeps it.
- The inbox holds the last N entries and merges repeats of the same `id`. The engine keeps the last N and replays them when a UI reconnects.
- Auto-open is a per-source opt-in and is off by default.
- Delivery: `POST /ui/views` on the engine, SSE fan-out. The CLI (`./p4lottery show`), an MCP tool, a webhook and a schedule post the same spec. Specs are untrusted: schema-validated, panel allowlist, localhost bind and token.
- Hard lines for automation: it never places, pays or dispatches a bet. The Math-Honesty Floor applies to everything it shows. The static PWA has no inbound channel without an engine, so the inbox is engine-connected only.

---

## 7. Implementation plan

### 7.1 Library decision

**Recommendation: adopt dockview, gated by a Phase 0 spike.** Build the layout model, persistence, migration, drift, rails, placeholders and inbox ourselves, and use dockview only for tab groups, splits, tab drag and drop, and resize.

Why: the repo has no docking code on the web side. The drag state machine, drop overlay and tab strip are the large part of a docking UI. dockview is MIT, has no runtime dependencies, supports React, and has `toJSON` and `fromJSON`. (From its public docs; to be confirmed against the repository `LICENSE` and the installed version in the spike. It also sells a separate "Enterprise" tier, and v1 must not use any feature from it.)

Fallback if the spike fails: a minimal in-house split tree (split, group, tabs, divider drag) with the same schema. The adapter boundary keeps that swap local.

**Single strongest reason against my own recommendation:** the parts you care about most (drop-target rules, magnetic divider snapping, edge-rail drawers) are the parts a library is least likely to expose hooks for. dockview owns the DOM and the drag state machine, so you would build rails and snapping *around* it and, if a needed hook is missing, you would fork or patch a dependency maintained by one author. The spike must test exactly this before any other check.

### 7.2 Phases

Each phase is shippable. Docking stays behind the `docking` flag until Phase 4 finishes. With the flag off, the app is unchanged.

| Phase | Scope | Files and modules likely touched | Done when |
| --- | --- | --- | --- |
| **0. Spike** (one short session) | dockview: license from the repo `LICENSE` and the Enterprise boundary; React 19 and hydration with the SSG default; gzip bundle cost against the PWA budget; can we customize drop-target rules and snap from hooks; keyboard drag support; 7-view drag test. Draft the ADR. | `web/package.json` (spike branch), `docs/adr/` (new ADR), `THIRD_PARTY_NOTICES.md` | Written go or no-go with evidence. ADR and notice entry drafted. If no-go: choose the in-house split tree. |
| **1. Model and persistence** (flag) | Registry, layout schema, `normalize`, `migrate`, drift hash, `LayoutStore` interface with the IndexedDB adapter, autosave and checkpoint ring, invariants I1 and I2 validators. No visible UI. | New `web/src/layout/` (`schema.ts`, `registry.ts`, `normalize.ts`, `migrate.ts`, `drift.ts`, `store.ts`); `web/src/storage/` (`types.ts`, `backends.ts`: new `layouts` table); `web/src/contracts/index.ts` (`ToolView` to panel IDs); `web/tests/layout/` | Property tests keep I1 and I2 over random edit sequences. Round trip save and load is exact. A fixture migrates v1 to a dummy v2 without loss. With the flag off, all existing web tests and all 56 pre-rendered routes are byte-identical. |
| **2. Drag, drop and snapping** | `DockHost` over dockview, adapter to and from our schema, drop zones and overlays (3.2, 3.3), snapping and minimums (3.4, 3.5), invalid and ambiguous drops (3.6), "Move panel…" keyboard command, `PanelHost` replaces `switch(view)` in dock mode, sidebar nav becomes "open or focus". Remove the `1280px` cap in dock mode. | New `web/src/ui/dock/` (`DockHost.tsx`, `adapter.ts`, `snap.ts`, `overlay.css`); `web/src/ui/App.tsx`; `web/src/ui/ui.module.css`; `web/src/ui/GameContext.tsx`; `web/e2e/` | Playwright: dragging a tab to an edge splits; to the centre adds a tab; after a divider release the aligned dividers have identical bounding-box coordinates; minimum clamp holds; `Esc` cancels; reload restores the exact layout; below 1024 px the app is in simple mode. Drag frame time budget in 8.1 is met. |
| **3. Overflow and drawers** | Tab overflow menu and pinned tabs, rails and drawers, Panels menu, placeholder tabs (capability missing), error-boundary placeholder, reset paths, tombstones. `EngineClient` capability flags feed placeholders. | `web/src/ui/dock/` (`TabOverflow.tsx`, `Rail.tsx`, `Drawer.tsx`, `PanelsMenu.tsx`, `Placeholder.tsx`); `web/src/ui/components.tsx`; `web/src/worker/client.ts` (job ownership per panel); i18n locales | One e2e test per row in section 4.3 passes. Window resize from 1024 to 1920 and back never loses a panel (I1 holds). axe reports zero serious violations. |
| **4. Perspectives and switcher** | Tide chart chip and popover, built-ins, save, save changes, duplicate, rename, delete with Trash, export and import with PII redaction, drift, Revert, Reset, "Layout history", release-change notices. | `web/src/ui/dock/PerspectiveSwitcher.tsx`, `web/src/layout/` (`perspectives.ts`, `builtins.ts`), `web/src/storage/` | Scenario tests for every state and transition in 6.2 and 6.3. A simulated release that removes a panel produces a tombstone and loses nothing. Export passes `scripts/check_no_pii.py`. Docking flag can default to on for opt-in users. |
| **5. Engine link and inbox** (needs engine services interface) | `POST /ui/views`, SSE `/ui/events`, `./p4lottery show`, MCP `show_view`, inbox UI, per-source auto-open, engine file `LayoutStore` adapter, bounded replay. | `engine/api/main.py` (+ new `engine/api/ui_views.py`), `engine/cli/` (new `show` subcommand of `p4lottery`), `web/src/ui/dock/Inbox.tsx`, `web/src/worker` or new `EngineClient` HTTP adapter | A spec posted by the CLI appears in the inbox and leaves the live layout untouched. Replay after reconnect works. An invalid spec gets 422. A spec naming an unregistered panel is rejected. |
| **Track B** (outside layout scope, gates Qt retirement) | Rebuild the Cockpit modes and tool panels in React one at a time, desktop shell spike (PyInstaller plus pywebview), parity inventory decision. | `desktop/src/**`, `cockpit/src/**` (reference), `packaging/lottery-desktop.spec` | Each Qt panel has a React panel with an equivalence test, then the Qt tree is deleted. |

Dependencies from the architecture review that this plan assumes: the engine services interface (candidate 1) and the `EngineClient` interface with Worker and HTTP adapters (candidate 3). Phase 3 needs the capability part of `EngineClient`. Phase 5 needs the HTTP adapter.

---

## 8. Risks and non-goals

### 8.1 Performance under drag

- Panel content (SVG heatmaps, histogram sliders, the pick grid) must not re-render on every pointer move. During a drag, panels get `contain: layout paint` and `pointer-events: none`. Only the overlay and ghost update.
- Resize: charts re-measure through one `ResizeObserver` callback per animation frame. While a divider is dragging, content is CSS-scaled and the real re-layout happens on release.
- Budget: p95 frame time under 20 ms during drag and resize with 3 panels open on a mid-range laptop. Measure in Phase 2. Fail the phase if missed.
- Worker jobs are unaffected by drag, because they run off the main thread.
- Bundle: add the dockview cost to the PWA budget. Load the dock host lazily. Simple mode never downloads it.

### 8.2 Accessibility

- Drag has a keyboard alternative: **Move panel…** command. The user selects a panel, then arrow keys cycle through targets (tab into group X, split edge, dock region, park to rail). A polite live region reads the target ("Split right of Wheels group"). `Enter` confirms, `Esc` cancels. Focus follows the moved panel.
- Tab strips: `role="tablist"`, arrow keys, `Home` and `End`. Overflow menu is a standard menu button.
- Dividers: `role="separator"` with `aria-valuenow`, `aria-valuemin`, `aria-valuemax`. Arrows resize by 8 px, `Shift` by 32 px, `Home` and `End` jump to minimum and maximum.
- Focus order follows reading order (start to end, top to bottom), not DOM insertion order. Drawers are `aria-expanded` and return focus to their rail icon.
- Every colour cue has a text or shape cue. `prefers-reduced-motion` removes the overlay fade and drawer slide.
- RTL: regions are `start` and `end`. Numerals, odds and formulas keep their `dir="ltr"` spans.

### 8.3 Narrow viewports and mobile

- Below 1024 px: simple mode only, the bottom bar stays, no drag. Stored layouts are kept and not applied. Crossing the breakpoint never edits a layout.
- Mobile never receives docking, but it can read the inbox if it connects to an engine (later).

### 8.4 Other risks

| Risk | Mitigation |
| --- | --- |
| SSG and hydration mismatch (client-only dock host) | Pre-render the simple-mode default. Mount the dock host after hydration. Test with the flag off and on. |
| dockview hooks are insufficient (7.1) | Phase 0 test first. Fallback is an in-house tree behind the same adapter. |
| Layout data grows more complex than users value | Keep v1 features minimal. Three built-ins, tab groups, splits, rails. |
| Corrupt storage or a bad migration | Checkpoint ring, backup copies, repair then fallback chain, `?layout=reset`. |
| Untrusted view specs | Schema validation, panel allowlist, localhost and token, no inline scripts, size cap. |
| Auto-open steals attention | Off by default, per source, and rate-limited. |
| Safari storage clearing | Export and import. Portability banner pattern. |
| Local naming collision (altitude "Lab" and mode "Lab") | Decide copy before shipping those panels. |

### 8.5 Explicit non-goals for v1

- Floating windows and OS pop-outs (schema slot only).
- Cross-device layout sync and share URLs.
- Per-game layouts and per-Vault-ledger layouts.
- Sub-view panels on the web (pick grid, sliders as separate panels).
- Docking on narrow or touch viewports.
- User-authored panels or plugins.
- Imperative LLM step commands and "teach me" tours (parked in the forge).
- Different games open side by side (one `GameContext` in v1).
- Any automation path that places, pays or dispatches a bet.

---

## Open questions for you (ranked by how much they block Phase 1)

1. **Layout scope key.** I assumed one live layout per local profile and workspace `main`, not per game. Confirm, or say if a Vault ledger or game should have its own. This sets the storage key and the schema `id`.
2. **Parity baseline.** `desktop/src` or `cockpit/src` as the Cockpit rebuild baseline, and keep, port or drop for Esoteric, Printer, the backtest dialog and OpenGL 3D. This fixes the panel registry list (section 1.2). I defaulted to `desktop/src`.
3. **Desktop layout storage.** Engine-side JSON files (my default) or the webview's own IndexedDB? This decides the second `LayoutStore` adapter.
4. **Docking threshold.** Is 1024 px the right minimum width for dock mode, matching the existing CSS breakpoint, or do you want a larger minimum such as 1280 px?
5. **Inbox size and spec content.** What is "recent N" (my suggestion: 20), and may a view spec carry a full inline layout, or only a built-in or saved perspective reference plus panel params? This only blocks Phase 5.
