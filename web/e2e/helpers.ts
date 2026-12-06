import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { expect, type Locator, type Page, type TestInfo } from '@playwright/test';

/** Archetypes under test: sparse single pool, multi-pool with bonus, zero-indexed high-density pool. */
export const GAMES = {
  megaSena: { slug: 'br-mega-sena', id: 'br/mega-sena', locale: 'pt-BR' },
  powerball: { slug: 'us-powerball', id: 'us/powerball', locale: 'en-US' },
  lotomania: { slug: 'br-lotomania', id: 'br/lotomania', locale: 'pt-BR' },
} as const;

export const VIEWS = ['dashboard', 'xray', 'wheels', 'ever-won', 'odds', 'vault', 'settings'] as const;
export type View = (typeof VIEWS)[number];

export const isMobile = (info: TestInfo) => info.project.name === 'mobile';

/** Relative to `baseURL`, so the suite also works for a build with a project-site base path. */
export const routePath = (locale: string, slug: string, view?: View) =>
  `${locale}/${slug}/${view && view !== 'dashboard' ? `?view=${view}` : ''}`;

/** Open a game route and wait until draws are loaded (the freshness pill only renders in the `ready` state). */
export async function openGame(page: Page, locale: string, slug: string, view?: View, opts?: { empty?: boolean }): Promise<void> {
  await page.goto(routePath(locale, slug, view));
  await waitReady(page, opts);
}

/** A game with bundled draws shows the freshness pill once loaded. A game without bundled draws shows the import prompt instead. */
export async function waitReady(page: Page, opts?: { empty?: boolean }): Promise<void> {
  await expect(page.locator('main#main')).toBeVisible();
  if (opts?.empty) await expect(page.locator('main#main [role="status"]').first()).toBeVisible();
  else await expect(page.getByTestId('freshness')).toBeVisible();
}

/** Visible `<a>` for a tool view. The sidebar, drawer and bottom bar all carry the same links; only one set is visible. */
export function viewLink(page: Page, view: View): Locator {
  const href = view === 'dashboard' ? '?' : `?view=${view}`;
  return page.locator(`nav a[href="${href}"]:visible`).first();
}

export async function openDrawer(page: Page): Promise<void> {
  await page.locator('button[aria-controls="nav-drawer"]').click();
  await expect(page.locator('dialog#nav-drawer')).toBeVisible();
}

/** Client-side view switch (keeps in-memory tickets). Mobile reaches views outside the bottom bar through the drawer. */
export async function goView(page: Page, view: View, info: TestInfo): Promise<void> {
  const bottom = ['dashboard', 'xray', 'wheels', 'vault'];
  if (isMobile(info) && !bottom.includes(view)) {
    await openDrawer(page);
    await page.locator(`dialog#nav-drawer a[href="?view=${view}"]`).click();
    await expect(page.locator('dialog#nav-drawer')).toBeHidden();
  } else {
    await viewLink(page, view).click();
  }
  await expect.poll(() => new URL(page.url()).searchParams.get('view') ?? 'dashboard').toBe(view);
}

/** Switch locale through the visible control (the header select is hidden on small screens). */
export async function switchLocale(page: Page, locale: string, info: TestInfo): Promise<void> {
  if (isMobile(info)) {
    await openDrawer(page);
    await page.locator('#locale-switcher-drawer').selectOption(locale);
  } else {
    await page.locator('#locale-switcher').selectOption(locale);
  }
  await page.waitForURL(new RegExp(`/${locale}/`));
  await waitReady(page);
}

/** Switch game through the global game switcher; the locale stays. */
export async function switchGame(page: Page, id: string, slug: string): Promise<void> {
  await page.locator('#game-switcher').selectOption(id);
  await page.waitForURL(new RegExp(`/${slug}/`));
  await waitReady(page);
}

const bundles = new Map<string, unknown>();

function lookup(locale: string, key: string): string | undefined {
  let bundle = bundles.get(locale);
  if (!bundle) {
    bundle = JSON.parse(readFileSync(new URL(`../src/i18n/locales/${locale}.json`, import.meta.url), 'utf8')) as unknown;
    bundles.set(locale, bundle);
  }
  const value = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown> | undefined)?.[k], bundle);
  return typeof value === 'string' ? value : undefined;
}

/**
 * Look up a UI string in the shipped locale file (`xray.generate`), with the same en-US fallback the app uses for keys
 * a locale has not translated. Specs stay independent of copy changes and locale.
 */
export function tr(locale: string, key: string): string {
  const value = lookup(locale, key) ?? lookup('en-US', key);
  if (value === undefined) throw new Error(`missing i18n key ${locale}:${key}`);
  return value;
}

/** Pick cells of the main pool. */
export const mainGrid = (page: Page, locale = 'en-US'): Locator => page.getByRole('group', { name: tr(locale, 'xray.mainPool') }).getByRole('button');

/** Set the ticket count, press Generate and wait for the ranked tickets. The button is enabled once the worker holds the draws. */
export async function generateTickets(page: Page, count: number, locale = 'en-US'): Promise<void> {
  await page.getByLabel(tr(locale, 'xray.count'), { exact: true }).fill(String(count));
  const gen = page.getByRole('button', { name: tr(locale, 'xray.generate'), exact: true });
  await expect(gen).toBeEnabled();
  await gen.click();
  await expect(page.locator('main#main article')).toHaveCount(count);
}

/** Resolve the axe-core bundle path under ESM. */
export const axePath = createRequire(import.meta.url).resolve('axe-core/axe.min.js');
