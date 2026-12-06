import { readFileSync } from 'node:fs';
import { test, expect, type Page } from '@playwright/test';
import { scanPii } from '../src/storage/pii';
import type { VaultExportV1 } from '../src/contracts';
import { GAMES, generateTickets, goView, openGame, tr, waitReady } from './helpers';

/** Print layout, offline reload and the Vault round trip (E2E-5..7). */

/** Pages of a Chromium PDF: the `/Type /Page` dictionaries and the first MediaBox in points. */
function readPdf(buf: Buffer): { pages: number; width: number; height: number } {
  const raw = buf.toString('latin1');
  const pages = (raw.match(/\/Type\s*\/Page(?![s\w])/g) ?? []).length;
  const box = raw.match(/\/MediaBox\s*\[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*\]/);
  if (!box) throw new Error('no MediaBox in the PDF');
  return { pages, width: Number(box[3]) - Number(box[1]), height: Number(box[4]) - Number(box[2]) };
}

/** Elements that still render in print and are neither a slip nor an ancestor of one. */
const strayElements = (page: Page) =>
  page.evaluate(() =>
    [...document.body.querySelectorAll('*')]
      .filter((el) => !el.closest('.print-only') && !el.querySelector('.print-only') && el.getClientRects().length > 0)
      .map((el) => `${el.tagName.toLowerCase()}.${String(el.getAttribute('class') ?? '')}`),
  );

const CASES = [
  { name: 'Mega-Sena pt-BR on A4', game: GAMES.megaSena, paper: { width: 595.28, height: 841.89 } },
  { name: 'Powerball en-US on Letter', game: GAMES.powerball, paper: { width: 612, height: 792 } },
] as const;

test.describe('E2E-5 print', () => {
  for (const c of CASES) {
    test(`${c.name}: only slips display and the PDF matches the paper`, async ({ page }, info) => {
      const { locale, slug } = c.game;
      await openGame(page, locale, slug, 'xray');
      await generateTickets(page, 1, locale);
      await goView(page, 'vault', info);

      await page.emulateMedia({ media: 'print' });
      const slips = page.getByTestId('print-slip');
      await expect(slips).toHaveCount(1);
      await expect(slips.first()).toBeVisible();
      expect(await strayElements(page), 'nothing but slips renders in print').toEqual([]);
      await expect(page.getByTestId('print-slips')).toHaveAttribute('data-paper', locale === 'en-US' ? 'letter' : 'a4');

      const pdf = readPdf(await page.pdf({ preferCSSPageSize: true }));
      expect(Math.abs(pdf.width - c.paper.width)).toBeLessThan(1.5);
      expect(Math.abs(pdf.height - c.paper.height)).toBeLessThan(1.5);
      // one slip fits one page: a second page would be the blank trailing page
      expect(pdf.pages).toBe(1);
    });
  }
});

test.describe('E2E-7 offline', () => {
  test('a reload without network renders from cache and shows the offline banner', async ({ page, context }) => {
    await openGame(page, GAMES.megaSena.locale, GAMES.megaSena.slug);
    // wait until the worker controls the page and the page URL sits in the pages cache (no request routing involved)
    // (`waitForFunction` does not await an async predicate, so poll an evaluated promise instead)
    await expect
      .poll(
        () =>
          page.evaluate(async () => {
            // an activated controller: a worker that still installs or activates cannot answer the offline navigation yet
            if (navigator.serviceWorker.controller?.state !== 'activated') return false;
            const cache = await caches.open('p4-pages');
            return !!(await cache.match(location.origin + location.pathname, { ignoreSearch: true }));
          }),
        { timeout: 30_000 },
      )
      .toBe(true);
    await context.setOffline(true);
    await page.reload();
    const banner = page.getByTestId('offline-banner');
    await expect(banner).toBeVisible();
    await expect(banner).toHaveText(tr(GAMES.megaSena.locale, 'app.offline'));
    await expect(page.locator('main#main h1')).toBeVisible();
    await context.setOffline(false);
  });
});

test.describe('E2E-6 Vault round trip', () => {
  test('export, import into a fresh profile, PII rejection and the #v1= link', async ({ page, browser, context }, info) => {
    const locale = 'en-US';
    const { slug } = GAMES.megaSena;
    const { baseURL, viewport, userAgent, isMobile, hasTouch, deviceScaleFactor } = info.project.use;
    const fresh = () => browser.newContext({ baseURL, viewport, userAgent, isMobile, hasTouch, deviceScaleFactor });
    await context.grantPermissions(['clipboard-read', 'clipboard-write']);

    await openGame(page, locale, slug, 'xray');
    await generateTickets(page, 3, locale);
    const ticketCount = await page.locator('main#main article').count();
    await page.getByRole('button', { name: tr(locale, 'xray.save'), exact: true }).click();
    await goView(page, 'vault', info);
    await page.getByRole('button', { name: tr(locale, 'vault.saveTickets'), exact: true }).click();
    await page.getByRole('button', { name: tr(locale, 'vault.saveSheet'), exact: true }).click();
    const rows = page.getByTestId('ledger-row');
    await expect(rows).toHaveCount(3);
    const ledger = async (p: Page) => p.getByTestId('ledger-row').evaluateAll((els) => els.map((e) => `${(e as HTMLElement).dataset.kind}|${e.querySelector('strong')?.textContent}`).sort());
    const before = await ledger(page);

    // export
    const [download] = await Promise.all([page.waitForEvent('download'), page.getByRole('button', { name: tr(locale, 'vault.export'), exact: true }).click()]);
    const exported = JSON.parse(readFileSync(await download.path(), 'utf8')) as VaultExportV1;
    expect(exported.schema).toBe('p4lottery.vault');
    expect(exported.version).toBe(1);
    expect(exported.presets).toHaveLength(3);
    expect(exported.presets.map((p) => p.kind).sort()).toEqual(['paper-trade', 'syndicate', 'ticket']);
    expect(scanPii(exported), 'the export holds no PII keys or values').toEqual([]);
    const members = exported.presets.find((p) => p.kind === 'syndicate')!.data.members as { alias: string }[];
    expect(members.map((m) => m.alias)).toEqual(['Seat 1', 'Seat 2']);

    // import into an empty browser profile
    const second = await fresh();
    const other = await second.newPage();
    await openGame(other, locale, slug, 'vault');
    await expect(other.getByTestId('ledger-row')).toHaveCount(0);
    await other.locator('input[type="file"]').setInputFiles(await download.path());
    await expect(other.getByTestId('ledger-row')).toHaveCount(3);
    expect(await ledger(other)).toEqual(before);

    // a file with a personal-data field is rejected as a whole
    const polluted = structuredClone(exported) as unknown as { presets: Record<string, unknown>[] };
    polluted.presets[0]!.full_name = 'JANE DOE';
    const third = await fresh();
    const clean = await third.newPage();
    await openGame(clean, locale, slug, 'vault');
    await clean.locator('input[type="file"]').setInputFiles({ name: 'p4lottery-vault.json', mimeType: 'application/json', buffer: Buffer.from(JSON.stringify(polluted)) });
    await expect(clean.getByRole('status').filter({ hasText: /File rejected/ })).toBeVisible();
    await expect(clean.getByTestId('ledger-row')).toHaveCount(0);

    // the shareable link: copy, then open it in a profile of its own
    await page.getByRole('button', { name: tr(locale, 'xray.share'), exact: true }).click();
    await expect(page.getByRole('status').filter({ hasText: tr(locale, 'xray.copied') })).toBeVisible();
    let link = await page.evaluate(() => navigator.clipboard.readText()).catch(() => '');
    if (!link.includes('#v1=')) link = page.url();
    expect(link).toContain('#v1=');
    const fourth = await fresh();
    const viaLink = await fourth.newPage();
    await viaLink.goto(link);
    await waitReady(viaLink);
    const banner = viaLink.getByRole('status').filter({ hasText: /ticket pack/ });
    await expect(banner).toBeVisible();
    expect(Number((await banner.textContent())!.match(/link: (\d+)/)![1])).toBe(ticketCount);

    await Promise.all([second, third, fourth].map((c) => c.close()));
  });
});
