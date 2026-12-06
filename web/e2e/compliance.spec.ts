import { test, expect, type Page } from '@playwright/test';
import { LAUNCH_LOCALES } from '../src/contracts';
import { GAMES, VIEWS, openGame, tr, routePath } from './helpers';

/**
 * E2E-9: the regulatory and honesty floor of EXPERIENCE.md on every route the suite visits.
 * Per page: the jurisdiction disclaimers, no link that leaves the origin, no hype copy.
 * Per test: every network request of the context (page, service worker, workers) stays on the origin.
 */

/** Copy of the "Don't" column of EXPERIENCE.md (Voice and Tone) and its close relatives. "guarantee" stays allowed: the conditional wheel guarantee is exact math. */
const HYPE = [
  /ai locked/i,
  /hot win/i,
  /statistically guaranteed/i,
  /zero-delusion/i,
  /double down/i,
  /boosts? your odds/i,
  /guaranteed \d-hit/i,
  /never lose/i,
  /overdue combination/i,
  /primed to hit/i,
  /sign up now/i,
  /cloud-sync your/i,
  /on a streak/i,
  /bet again/i,
  /sure win/i,
  /winning (numbers|system)/i,
  /deposit|affiliate|promo code|free bet|bonus offer/i,
];

const region = (slug: string | null) => (slug ? slug.split('-')[0]! : '');

/** Watch all requests of the context. Call `done()` at the end of the test. */
function watchRequests(page: Page) {
  const seen: string[] = [];
  page.context().on('request', (r) => seen.push(r.url()));
  return () => {
    const origin = new URL(page.url()).origin;
    const foreign = seen.filter((u) => {
      if (u.startsWith('data:') || u.startsWith('about:')) return false;
      return new URL(u).origin !== origin;
    });
    expect(foreign, 'every request stays on the origin').toEqual([]);
    expect(seen.length, 'requests were observed').toBeGreaterThan(0);
  };
}

async function audit(page: Page, locale: string, slug: string | null, what: string): Promise<void> {
  // disclaimers: always the base text, plus the jurisdiction text of a game page
  const footer = page.getByTestId('disclaimers');
  await expect(footer, `${what}: footer`).toBeVisible();
  await expect(footer).toContainText(tr(locale, 'disclaimers.base'));
  const r = region(slug);
  if (r === 'br' || r === 'us' || r === 'eu') await expect(footer).toContainText(tr(locale, `disclaimers.${r}`));

  // no element may point off the origin (anchors, forms, frames, scripts, stylesheets)
  const external = await page.evaluate(() => {
    const here = location.origin;
    return [...document.querySelectorAll('[href],[src],[action]')]
      .flatMap((e) => ['href', 'src', 'action'].map((a) => e.getAttribute(a)))
      .filter((v): v is string => !!v && !v.startsWith('#') && !v.startsWith('data:'))
      .filter((v) => new URL(v, document.baseURI).origin !== here);
  });
  expect(external, `${what}: no external links`).toEqual([]);

  const text = await page.evaluate(() => document.body.innerText);
  for (const re of HYPE) expect(text, `${what}: no hype copy (${re})`).not.toMatch(re);
}

test.describe('E2E-9 compliance floor', () => {
  test('root and language hubs', async ({ page }) => {
    const done = watchRequests(page);
    await page.goto('');
    await expect(page.locator('main h1')).toBeVisible();
    await audit(page, 'en-US', null, 'root');
    for (const l of LAUNCH_LOCALES) {
      await page.goto(`${l}/`);
      await expect(page.locator('main h1')).toBeVisible();
      await audit(page, l, null, `hub ${l}`);
      // the hub carries the equal-probability notice before any game is chosen
      await expect(page.getByTestId('honesty-equal')).toBeVisible();
    }
    done();
  });

  test('every catalog game, dashboard, in two locales', async ({ page }) => {
    const done = watchRequests(page);
    await page.goto('en-US/');
    const slugs = await page.locator('main nav ul a').evaluateAll((as) => as.map((a) => new URL((a as HTMLAnchorElement).href).pathname.split('/').filter(Boolean).pop()!));
    expect(slugs.length, 'the hub lists the catalog').toBeGreaterThanOrEqual(3);
    for (const locale of ['en-US', 'pt-BR']) {
      for (const slug of slugs) {
        await page.goto(routePath(locale, slug));
        await expect(page.locator('main#main h1')).toBeVisible();
        await audit(page, locale, slug, `${locale}/${slug}`);
      }
    }
    done();
  });

  test('every launch locale on the game page', async ({ page }) => {
    const done = watchRequests(page);
    for (const l of LAUNCH_LOCALES) {
      await openGame(page, l, GAMES.megaSena.slug);
      await audit(page, l, GAMES.megaSena.slug, `${l}/${GAMES.megaSena.slug}`);
    }
    done();
  });

  for (const g of Object.values(GAMES)) {
    test(`${g.slug}: every view`, async ({ page }) => {
      const done = watchRequests(page);
      for (const view of VIEWS) {
        await page.goto(routePath(g.locale, g.slug, view));
        await expect(page.locator('main#main h2').first()).toBeVisible();
        await audit(page, g.locale, g.slug, `${g.slug} ${view}`);
      }
      done();
    });
  }

  test('the generator and the wheel cards carry the equal-probability notice', async ({ page }) => {
    const done = watchRequests(page);
    await openGame(page, 'en-US', GAMES.megaSena.slug, 'xray');
    // interpretation of EXPERIENCE.md: the X-Ray generator card shows the equal-probability notice, the wheel cards the wheel notice
    const generator = page.locator('section', { has: page.getByRole('button', { name: tr('en-US', 'xray.generate'), exact: true }) });
    await expect(generator.getByTestId('honesty-equal')).toBeVisible();
    await expect(generator.getByTestId('honesty-equal')).toContainText(tr('en-US', 'honesty.equal'));
    await expect(generator.getByTestId('honesty-equal')).toContainText(tr('en-US', 'honesty.noPrediction'));

    await page.goto(routePath('en-US', GAMES.megaSena.slug, 'wheels'));
    const cards = page.locator('main#main section').filter({ has: page.getByTestId('honesty-wheel') });
    await expect(cards).toHaveCount(2);
    for (const card of await cards.all()) await expect(card.getByTestId('honesty-wheel')).toContainText(tr('en-US', 'honesty.wheel'));
    done();
  });
});
