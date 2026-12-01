import { LAUNCH_LOCALES, LAUNCH_SLUGS, toUrlSlug, type LaunchLocale } from '../contracts';

export interface Route {
  /** Path relative to the site base, e.g. `en-US/us-powerball/`. Empty string is the root. */
  path: string;
  kind: 'root' | 'hub' | 'game';
  locale?: LaunchLocale;
  slug?: string;
}

/** 1 root + 5 locale hubs + 50 game routes = 56. */
export function listRoutes(): Route[] {
  const routes: Route[] = [{ path: '', kind: 'root' }];
  for (const locale of LAUNCH_LOCALES) {
    routes.push({ path: `${locale}/`, kind: 'hub', locale });
    for (const slug of LAUNCH_SLUGS) routes.push({ path: `${locale}/${toUrlSlug(slug)}/`, kind: 'game', locale, slug });
  }
  return routes;
}
