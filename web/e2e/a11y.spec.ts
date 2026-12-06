import { readFileSync } from 'node:fs';
import { test, expect, type Page } from '@playwright/test';
import { GAMES, VIEWS, axePath, generateTickets, goView, isMobile, mainGrid, openDrawer, openGame, tr, type View } from './helpers';

/**
 * E2E-8: axe-core over every view, Light and Dark, three game archetypes (plus the no-draws state of a fourth).
 * No rule is disabled and no element is excluded. Themes use `prefers-color-scheme` emulation, which the token CSS honors
 * when no theme is stored, and motion is reduced so contrast is never measured mid-transition.
 */

const TAGS = ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'];

const ARCHETYPES = [
  { label: 'Mega-Sena 6/60 (sparse single pool)', game: GAMES.megaSena, empty: false },
  { label: 'Powerball 5/69+1/26 (multi-pool with bonus)', game: GAMES.powerball, empty: false },
  { label: 'Lotofacil 15/25 (high-density single pool)', game: { slug: 'br-lotofacil', id: 'br/lotofacil', locale: 'pt-BR' }, empty: false },
  { label: 'Lotomania 00-99 without bundled draws (zero-indexed pool, import state)', game: GAMES.lotomania, empty: true },
] as const;

interface AxeNode {
  target: unknown[];
  failureSummary?: string;
}
interface AxeViolation {
  id: string;
  impact?: string | null;
  help: string;
  nodes: AxeNode[];
}

const axeSource = readFileSync(axePath, 'utf8');

async function scan(page: Page): Promise<string[]> {
  // scan from the top of the page: the fixed bottom bar would otherwise cover whatever happens to be scrolled under it (axe reports that as an obscured target)
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.evaluate(() => document.fonts.ready);
  if (!(await page.evaluate(() => 'axe' in window))) await page.addScriptTag({ content: axeSource });
  const violations = await page.evaluate(
    async (tags) => {
      const axe = (window as unknown as { axe: { run: (ctx: Document, o: unknown) => Promise<{ violations: unknown[] }> } }).axe;
      return (await axe.run(document, { runOnly: { type: 'tag', values: tags } })).violations;
    },
    TAGS,
  );
  return (violations as AxeViolation[]).map(
    (v) => `${v.id} (${v.impact}): ${v.help}\n${v.nodes.slice(0, 4).map((n) => `    ${JSON.stringify(n.target)}\n      ${(n.failureSummary ?? '').replace(/\n/g, ' ')}`).join('\n')}`,
  );
}

/**
 * WCAG 1.4.10 reflow: no horizontal scrolling of the page at the mobile width. axe does not check it.
 * Content inside its own scroll container (a chart region, a table wrapper) is allowed to be wider.
 */
async function overflow(page: Page): Promise<string[]> {
  return page.evaluate(() => {
    const w = document.documentElement.clientWidth;
    if (document.documentElement.scrollWidth <= w) return [];
    const clipped = (e: Element) => {
      for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) {
        const o = getComputedStyle(p).overflowX;
        if (o !== 'visible') return true;
      }
      return false;
    };
    const out = [...document.body.querySelectorAll('*')]
      .filter((e) => e.getClientRects().length > 0 && e.getBoundingClientRect().right > w + 0.5 && !clipped(e))
      .map((e) => `${e.tagName.toLowerCase()}.${String(e.getAttribute('class') ?? '')} right=${Math.round(e.getBoundingClientRect().right)} > ${w}`);
    return out.length ? out.slice(-6) : [`document is ${document.documentElement.scrollWidth}px wide at ${w}px`];
  });
}

/** Wait for a view's loaded state, so a loading card is never the thing scanned. */
async function settled(page: Page, view: View, empty: boolean): Promise<void> {
  await expect(page.locator('main#main h2').first()).toBeVisible();
  if (empty) return;
  await expect(page.locator('main#main [role="progressbar"]')).toHaveCount(0);
  if (view === 'dashboard') await expect(page.locator('main#main svg[role="img"]').first()).toBeVisible();
  if (view === 'odds') await expect(page.locator('main#main table').first()).toBeVisible();
}

/** DESIGN.md `surface-base` (Light) and `surface-base-dark` (Dark) as computed `rgb()` values. */
const SURFACE = { light: 'rgb(250, 244, 234)', dark: 'rgb(21, 18, 31)' } as const;

async function check(page: Page, what: string, info: Parameters<typeof isMobile>[0], scheme: keyof typeof SURFACE): Promise<void> {
  // prove the scan runs in the intended theme, so a broken emulation cannot turn the Dark run into a second Light run
  expect(await page.evaluate(() => getComputedStyle(document.body).backgroundColor), `${what}: ${scheme} surface`).toBe(SURFACE[scheme]);
  const problems = await scan(page);
  expect(problems, `axe violations on ${what}:\n${problems.join('\n')}`).toEqual([]);
  if (isMobile(info)) expect(await overflow(page), `horizontal overflow on ${what}`).toEqual([]);
}

for (const scheme of ['light', 'dark'] as const) {
  test.describe(`E2E-8 axe, ${scheme}`, () => {
    test.beforeEach(async ({ page }) => {
      await page.emulateMedia({ colorScheme: scheme, reducedMotion: 'reduce' });
    });

    for (const a of ARCHETYPES) {
      test(`${a.label}: every view`, async ({ page }, info) => {
        for (const view of VIEWS) {
          await openGame(page, a.game.locale, a.game.slug, view, { empty: a.empty });
          await settled(page, view, a.empty);
          await check(page, `${a.game.slug} ${view} ${scheme}`, info, scheme);
        }
        if (isMobile(info)) {
          // the slide-over drawer is a modal dialog: scan it open
          await openDrawer(page);
          await check(page, `${a.game.slug} drawer ${scheme}`, info, scheme);
        }
      });
    }

    for (const a of ARCHETYPES.filter((x) => !x.empty)) {
      test(`${a.label}: populated X-Ray, Ever Won, wheel and Vault`, async ({ page }, info) => {
        const { locale, slug } = a.game;
        await openGame(page, locale, slug, 'xray');
        await generateTickets(page, 3, locale);
        await check(page, `${slug} xray with tickets ${scheme}`, info, scheme);

        await goView(page, 'ever-won', info);
        await page.getByRole('button', { name: tr(locale, 'everWon.runSaved') }).click();
        await expect(page.getByTestId('honesty-odds')).toBeVisible();
        await check(page, `${slug} ever-won result ${scheme}`, info, scheme);

        await goView(page, 'wheels', info);
        const cells = mainGrid(page, locale);
        const k = Number((await page.getByTestId('signature').textContent())!.match(/(\d+)\//)?.[1]);
        const idx = (await (await page.request.get('data/covering/index.json')).json()) as { designs: { v: number; k: number }[] };
        const v = [...new Set(idx.designs.filter((d) => d.k === k).map((d) => d.v))].sort((x, y) => x - y).find((s) => s > k + 2);
        expect(v, 'a bundled design exists for this game').toBeTruthy();
        // "Wheel these numbers" seeds the pool from the tickets: set exactly the first v numbers to Fixed
        const fixedWord = tr(locale, 'xray.stateLong.fixed');
        const total = await cells.count();
        for (let i = 0; i < total; i++) {
          const isFixed = ((await cells.nth(i).getAttribute('aria-label')) ?? '').endsWith(fixedWord);
          if (isFixed !== i < v!) await cells.nth(i).click();
        }
        const design = page.getByLabel(tr(locale, 'wheels.design'));
        const value = await design.locator('option:not([disabled])').evaluateAll((os) => (os as HTMLOptionElement[]).map((o) => o.value).find((x) => x));
        expect(value, 'an enabled design preset exists').toBeTruthy();
        await design.selectOption(value!);
        await page.getByRole('button', { name: tr(locale, 'xray.generate'), exact: true }).click();
        await page.getByRole('button', { name: tr(locale, 'wheels.simulate') }).click();
        await expect(page.locator('main#main [role="status"]').filter({ hasText: tr(locale, 'wheels.simResult').split('{{')[0]! })).toBeVisible();
        await check(page, `${slug} wheel result ${scheme}`, info, scheme);

        await goView(page, 'vault', info);
        await page.getByRole('button', { name: tr(locale, 'vault.saveTickets'), exact: true }).click();
        await expect(page.getByTestId('ledger-row')).toHaveCount(1);
        await check(page, `${slug} vault with ledger ${scheme}`, info, scheme);
      });
    }
  });
}

test.describe('E2E-8 reflow', () => {
  test('no horizontal page scroll from 320 to 390px', async ({ page }, info) => {
    test.skip(!isMobile(info), 'mobile project only');
    for (const width of [320, 360, 375, 390]) {
      await page.setViewportSize({ width, height: 700 });
      for (const locale of ['pt-BR', 'en-US', 'de']) {
        for (const view of ['dashboard', 'xray', 'vault'] as const) {
          await openGame(page, locale, GAMES.megaSena.slug, view);
          await expect(page.locator('main#main h2').first()).toBeVisible();
          await page.evaluate(() => document.fonts.ready);
          expect(await overflow(page), `${locale} ${view} at ${width}px`).toEqual([]);
        }
      }
    }
  });
});
