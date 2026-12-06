import { test, expect } from '@playwright/test';
import { GAMES, goView, isMobile, mainGrid, openGame, generateTickets, switchGame, switchLocale, tr, viewLink } from './helpers';

/** Elena's Flow 3 (EXPERIENCE.md): game switcher, X-Ray, wheel proof, Ever Won. Draw ids and counts come from the page. */

const lastDrawId = async (page: import('@playwright/test').Page, slug: string): Promise<number> => {
  const res = await page.request.get(`data/draws/${slug}.json`);
  expect(res.ok()).toBe(true);
  const feed = (await res.json()) as { draws: [number, ...unknown[]][] };
  return Number(feed.draws[feed.draws.length - 1]![0]);
};

test.describe('Flow 3 steps 1-2: dashboard, game switcher, era', () => {
  test('E2E-1 freshness pill, localized currency and era select', async ({ page }, info) => {
    await openGame(page, GAMES.megaSena.locale, GAMES.megaSena.slug);
    // the pill shows the draw id the page loaded (the bundled feed this page fetched)
    const pill = page.getByTestId('freshness');
    const expected = await lastDrawId(page, GAMES.megaSena.slug);
    await expect(pill).toContainText(String(expected));
    await expect(page.getByTestId('signature')).toContainText('R$');

    // locale first (the game switcher keeps the locale), then the game
    await switchLocale(page, GAMES.powerball.locale, info);
    await expect(page.locator('html')).toHaveAttribute('lang', 'en-US');
    await switchGame(page, GAMES.powerball.id, GAMES.powerball.slug);
    const sig = page.getByTestId('signature');
    await expect(sig).toContainText('$');
    await expect(sig).not.toContainText('R$');
    await expect(page.getByTestId('freshness')).toContainText(String(await lastDrawId(page, GAMES.powerball.slug)));

    // era select: the observation count changes between All eras and Active matrix era
    const era = page.locator('main#main select').first();
    const obs = page.locator('main#main span[class*="pill"]').filter({ hasText: /Draws analyzed/ });
    await expect(obs).toBeVisible();
    await era.selectOption('active');
    await expect(era).toHaveValue('active');
    const active = ((await obs.textContent()) ?? '').trim();
    await era.selectOption('all');
    await expect(obs).not.toHaveText(active);
    const all = ((await obs.textContent()) ?? '').trim();
    expect(all).not.toBe(active);
    await era.selectOption('active');
    await expect(obs).toHaveText(active);
  });
});

test.describe('Flow 3 steps 2-4 on en-US copy', () => {
  test.beforeEach(async ({ page }) => {
    await openGame(page, 'en-US', GAMES.megaSena.slug, 'xray');
  });

  test('E2E-2 X-Ray: 3-state grid, equal-probability notice, generation honours Fixed and Excluded', async ({ page }) => {
    const cells = mainGrid(page);
    const labelOf = async (i: number) => ((await cells.nth(i).getAttribute('aria-label')) ?? '').split(',')[0]!.trim();
    const fixed = [0, 1];
    const excluded = [2, 3, 4, 5];
    for (const i of fixed) await cells.nth(i).click();
    for (const i of excluded) {
      await cells.nth(i).click();
      await cells.nth(i).click();
    }
    for (const i of fixed) await expect(cells.nth(i)).toContainText('FIX');
    for (const i of excluded) await expect(cells.nth(i)).toContainText('EXC');
    const fixedLabels = await Promise.all(fixed.map(labelOf));
    const excludedLabels = await Promise.all(excluded.map(labelOf));

    // equal-probability notice sits in the generator card (the one that holds Generate)
    const generatorCard = page.locator('section', { has: page.getByRole('button', { name: 'Generate', exact: true }) });
    await expect(generatorCard.getByTestId('honesty-equal')).toBeVisible();

    const recommended = page.getByRole('button', { name: 'Recommended' });
    await expect(recommended).toBeEnabled();
    await recommended.click();
    await expect(page.locator('main#main input[type="checkbox"]:checked').first()).toBeVisible();

    await generateTickets(page, 3);
    const tickets = page.locator('main#main article');
    const n = await tickets.count();
    expect(n).toBeGreaterThan(0);
    for (let i = 0; i < n; i++) {
      const balls = await tickets.nth(i).getByTestId('ball').evaluateAll((els) => els.map((e) => (e as HTMLElement).dataset.value));
      for (const f of fixedLabels) expect(balls, `ticket ${i + 1} holds fixed ${f}`).toContain(String(Number(f)));
      for (const x of excludedLabels) expect(balls, `ticket ${i + 1} omits excluded ${x}`).not.toContain(String(Number(x)));
    }
  });

  test('E2E-3 wheel proof: build, three simulations, guarantee text, fewer tickets than the full wheel', async ({ page }, info) => {
    await goView(page, 'wheels', info);
    // read the bundled design index: pick a pool size that has a design for the game's ticket size
    const idx = (await (await page.request.get('data/covering/index.json')).json()) as { designs: { v: number; k: number }[] };
    const k = Number(((await page.getByTestId('signature').textContent()) ?? '').match(/(\d+)\//)?.[1]);
    const sizes = [...new Set(idx.designs.filter((d) => d.k === k).map((d) => d.v))].sort((a, b) => a - b);
    const v = sizes.find((s) => s > k + 2) ?? sizes[sizes.length - 1]!;
    expect(v, 'a bundled design exists for this game').toBeGreaterThan(k);

    const cells = mainGrid(page);
    for (let i = 0; i < v; i++) await cells.nth(i).click();
    await expect(page.getByText(`Selected: ${v}`)).toBeVisible();

    const design = page.getByLabel('Design C(v,k,t,m)');
    const value = await design.locator('option:not([disabled])').evaluateAll((os) => (os as HTMLOptionElement[]).map((o) => o.value).find((x) => x));
    expect(value, 'an enabled design preset exists').toBeTruthy();
    await design.selectOption(value!);
    const build = page.getByRole('button', { name: 'Generate', exact: true });
    await expect(build).toBeEnabled();
    await build.click();

    const step3 = page.locator('section', { has: page.getByRole('heading', { name: '3. Check' }) });
    await expect(step3).toBeVisible();
    await expect(page.getByText(tr('en-US', 'wheels.unavailable'))).toHaveCount(0);
    await expect(page.getByText(tr('en-US', 'wheels.buildFailed'))).toHaveCount(0);
    await expect(step3.getByText(/Conditional guarantee|Key numbers/)).toBeVisible();
    await expect(step3.getByTestId('honesty-wheel')).toBeVisible();

    const num = (s: string | null) => Number((s ?? '').replace(/[^\d]/g, ''));
    const tickets = num(await step3.getByRole('row', { name: /^Tickets/ }).locator('td').textContent());
    const fullRow = (await step3.getByRole('row', { name: /^Full wheel/ }).locator('td').textContent()) ?? '';
    const full = num(fullRow.split('·')[0]!);
    expect(tickets).toBeGreaterThan(0);
    expect(tickets).toBeLessThan(full);

    const again = page.getByRole('button', { name: 'Draw another simulated result' });
    for (let i = 0; i < 3; i++) {
      await again.click();
      const line = step3.getByText(/^Simulated draw:/);
      await expect(line).toBeVisible();
      await expect(line).toContainText('Best ticket #');
    }
  });

  test('E2E-4 Ever Won: tier table and the past-draws note', async ({ page }) => {
    await generateTickets(page, 1);
    await page.getByRole('button', { name: 'Check History' }).click();
    await expect.poll(() => new URL(page.url()).searchParams.get('view')).toBe('ever-won');
    await page.getByRole('button', { name: 'Scan my saved ticket' }).click();
    const table = page.locator('main#main table').first();
    await expect(table).toBeVisible();
    await expect(table.locator('tbody tr')).not.toHaveCount(0);
    await expect(page.getByText(/Past draws do not change the next draw/).first()).toBeVisible();
    await expect(page.getByTestId('honesty-odds')).toBeVisible();
  });
});

test.describe('Mobile navigation', () => {
  test('E2E-10 bottom bar reaches four tools, Ever Won through the drawer', async ({ page }, info) => {
    test.skip(!isMobile(info), 'mobile project only');
    await openGame(page, GAMES.megaSena.locale, GAMES.megaSena.slug);
    const bottom = page.locator('nav[class*="bottomNav"]');
    await expect(bottom).toBeVisible();
    const links = bottom.locator('a');
    await expect(links).toHaveCount(4);
    const hrefs = await links.evaluateAll((as) => as.map((a) => a.getAttribute('href')));
    expect(hrefs).toEqual(['?', '?view=xray', '?view=wheels', '?view=vault']);
    for (const view of ['xray', 'wheels', 'vault', 'dashboard'] as const) {
      await viewLink(page, view).click();
      await expect.poll(() => new URL(page.url()).searchParams.get('view') ?? 'dashboard').toBe(view);
      await expect(page.locator(`nav[class*="bottomNav"] a[aria-current="page"]`)).toHaveAttribute('href', view === 'dashboard' ? '?' : `?view=${view}`);
    }
    await expect(bottom.locator('a[href="?view=ever-won"]')).toHaveCount(0);
    await goView(page, 'ever-won', info);
    await expect(page.locator('main#main h2').first()).toBeVisible();
  });
});

