import { renderToString } from 'react-dom/server';
import { I18nextProvider } from 'react-i18next';
import { createI18n, LOCALE_META } from '../i18n';
import { AppRoot, poolSignature, type Boot, type CatalogEntry } from '../ui/App';
import { toUrlSlug, type DrawRulesV1 } from '../contracts';
import { listRoutes, type Route } from './routes';

export { listRoutes, toUrlSlug };

export function buildCatalog(rules: DrawRulesV1[]): CatalogEntry[] {
  return rules.map((r) => ({ slug: r.slug, name: r.displayName, jurisdiction: r.jurisdiction, signature: poolSignature(r) }));
}

export interface Rendered {
  html: string;
  boot: Boot;
  lang: string;
  dir: 'ltr' | 'rtl';
  title: string;
  description: string;
}

export function render(route: Route, rulesBySlug: Record<string, DrawRulesV1>): Rendered {
  const locale = route.locale ?? 'en-US';
  const catalog = buildCatalog(Object.values(rulesBySlug));
  const boot: Boot = {
    kind: route.kind,
    locale,
    slug: route.slug,
    rules: route.slug ? rulesBySlug[route.slug] : undefined,
    catalog,
  };
  const i18n = createI18n(locale);
  const html = renderToString(
    <I18nextProvider i18n={i18n}>
      <AppRoot boot={boot} />
    </I18nextProvider>,
  );
  const t = i18n.t.bind(i18n);
  const name = boot.rules?.displayName;
  return {
    html,
    boot,
    lang: locale,
    dir: LOCALE_META[locale]?.dir ?? 'ltr',
    title: name ? `${name} · ${t('app.title')}` : t('app.title'),
    description: name ? `${name}: ${t('app.tagline')}` : t('app.tagline'),
  };
}
