/**
 * Pure shell decisions (Story 6.2): navigation sets, switcher grouping,
 * freshness state and switch URLs. No DOM, so tests run under SSR/node.
 */
import { toUrlSlug, type DrawRulesV1, type ToolView } from '../contracts';

/** Mobile (`< 768px`) bottom bar: exactly four tools. */
export const MOBILE_NAV: readonly ToolView[] = ['dashboard', 'xray', 'wheels', 'vault'];

export type Freshness = 'fresh' | 'stale' | 'offline';

export interface CatalogLike {
  slug: string;
  jurisdiction: string;
}

export interface CatalogGroup<T extends CatalogLike> {
  code: string;
  label: string;
  entries: T[];
}

/** `Intl.DisplayNames` region label plus the code, e.g. `Brasilien (BR)`; unknown or invalid codes give the upper-case code. */
export function regionLabel(code: string, locale: string): string {
  const up = code.toUpperCase();
  try {
    if (up === 'ZZ') return up;
    const name = new Intl.DisplayNames([locale], { type: 'region', fallback: 'none' }).of(up);
    return name && name !== up ? `${name} (${up})` : up;
  } catch {
    return up;
  }
}

/** Groups catalog entries by jurisdiction in first-seen order; entry order is kept. */
export function groupCatalog<T extends CatalogLike>(catalog: readonly T[], locale: string): CatalogGroup<T>[] {
  const groups = new Map<string, CatalogGroup<T>>();
  for (const c of catalog) {
    const code = c.jurisdiction.toLowerCase();
    let g = groups.get(code);
    if (!g) {
      g = { code, label: regionLabel(code, locale), entries: [] };
      groups.set(code, g);
    }
    g.entries.push(c);
  }
  return [...groups.values()];
}

const DAY_MS = 86400000;

/**
 * Freshness by draw cadence: stale when the last draw is older than
 * `max(7 days, 3 draw gaps)`. Offline wins; a missing date never claims fresh.
 */
export function freshnessState(
  rules: Pick<DrawRulesV1, 'drawDays'>,
  lastDate: string | null,
  online: boolean,
  now: number = Date.now(),
): Freshness {
  if (!online) return 'offline';
  if (!lastDate) return 'stale';
  const t = Date.parse(`${lastDate}T00:00:00Z`);
  if (Number.isNaN(t)) return 'stale';
  const perWeek = Math.max(1, rules.drawDays?.length ?? 1);
  const gapDays = 7 / perWeek;
  const age = (now - t) / DAY_MS;
  return age > Math.max(7, gapDays * 3) ? 'stale' : 'fresh';
}

/** Route URL `<base><locale>/<cc-game>/`. */
export const routeHref = (base: string, locale: string, slug?: string): string =>
  `${base}${locale}/${slug ? `${toUrlSlug(slug)}/` : ''}`;

/** Game switch keeps `?view=` and drops the hash (URL packs are game-bound). */
export const gameSwitchHref = (base: string, locale: string, slug: string, search: string): string =>
  `${routeHref(base, locale, slug)}${search}`;

/** Locale switch keeps `?view=` and the `#v1=` pack. */
export const localeSwitchHref = (base: string, locale: string, slug: string, search: string, hash: string): string =>
  `${routeHref(base, locale, slug)}${search}${hash}`;

/** Minimal `<dialog>` surface the drawer needs (so the controller runs without a DOM). */
export interface DialogLike {
  open: boolean;
  showModal?: () => void;
  close?: () => void;
  setAttribute(name: string, value: string): void;
  removeAttribute(name: string): void;
}

/**
 * Drawer controller over a native modal `<dialog>`. The browser handles `Esc`
 * (it fires `cancel`, then `close`) and keeps `Tab` inside; `onClose` runs for
 * every dismissal and returns focus to the trigger.
 */
export function drawerControls(
  dialog: () => DialogLike | null,
  trigger: () => { focus(): void } | null,
  setOpen: (open: boolean) => void,
) {
  const onClose = () => {
    setOpen(false);
    trigger()?.focus();
  };
  return {
    open() {
      const d = dialog();
      if (!d || d.open) return;
      if (typeof d.showModal === 'function') d.showModal();
      else d.setAttribute('open', '');
      setOpen(true);
    },
    close() {
      const d = dialog();
      if (!d?.open) return;
      if (typeof d.close === 'function') d.close();
      else {
        d.removeAttribute('open');
        onClose();
      }
    },
    onClose,
  };
}
