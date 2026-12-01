import { useEffect, useState, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import {
  LAUNCH_LOCALES,
  TOOL_VIEWS,
  toUrlSlug,
  type DrawRulesV1,
  type Ticket,
  type ToolView,
  type UrlPackPayloadV1,
} from '../contracts';
import { LOCALE_META, disclaimerKeys } from '../i18n';
import { decodeUrlPack, SchemaError } from '../storage';
import { baseUrl } from '../storage/loader';
import { GameProvider, useGame, parseView } from './GameContext';
import { Card, HonestyNotice } from './components';
import Dashboard from './views/Dashboard';
import XRay from './views/XRay';
import Wheels from './views/Wheels';
import EverWon from './views/EverWon';
import Odds from './views/Odds';
import Vault from './views/Vault';
import Settings from './views/Settings';
import css from './ui.module.css';

export interface CatalogEntry {
  slug: string;
  name: string;
  jurisdiction: string;
  signature: string;
}

export interface Boot {
  kind: 'root' | 'hub' | 'game';
  locale: string;
  slug?: string;
  rules?: DrawRulesV1;
  catalog: CatalogEntry[];
}

export function poolSignature(r: DrawRulesV1): string {
  const size = r.mainPool.max - r.mainPool.min + 1;
  const main = r.mainPool.min === 0 ? `${String(r.mainPool.min).padStart(2, '0')}–${r.mainPool.max}` : `${r.mainPool.drawCount}/${size}`;
  const bonus = r.bonusPools.map((b) => `${b.drawCount}/${b.max - b.min + 1}`).join('+');
  return `${r.jurisdiction.toUpperCase()} · ${r.mainPool.min === 0 ? `${r.mainPool.drawCount}/${size} (${main})` : main}${bonus ? `+${bonus}` : ''}`;
}

export function AppRoot({ boot }: { boot: Boot }) {
  if (boot.kind === 'game' && boot.rules) return <GamePage boot={boot} />;
  if (boot.kind === 'hub') return <Hub boot={boot} />;
  return <Root boot={boot} />;
}

const href = (locale: string, slug?: string) => `${baseUrl()}${locale}/${slug ? `${toUrlSlug(slug)}/` : ''}`;

function Root({ boot }: { boot: Boot }) {
  const { t } = useTranslation();
  return (
    <main className={css.hub}>
      <h1 className={css.h1}>{t('app.title')}</h1>
      <p>{t('app.tagline')}</p>
      <nav aria-label={t('app.chooseLocale')}>
        <h2 className={css.h2}>{t('app.chooseLocale')}</h2>
        <ul className={css.grid} style={{ listStyle: 'none', padding: 0 }}>
          {LAUNCH_LOCALES.map((l) => (
            <li key={l}>
              <a className={`${css.card} ${css.gameLink}`} href={href(l)} hrefLang={l} lang={l}>
                <strong>{LOCALE_META[l]!.label}</strong>
                <span className={css.muted}>{l}</span>
              </a>
            </li>
          ))}
        </ul>
      </nav>
      <p className={css.small}>{boot.catalog.length} games</p>
      <Footer jurisdiction="" />
    </main>
  );
}

function Hub({ boot }: { boot: Boot }) {
  const { t } = useTranslation();
  return (
    <main className={css.hub}>
      <h1 className={css.h1}>{t('app.title')}</h1>
      <p>{t('app.hubIntro')}</p>
      <HonestyNotice kind="equal" />
      <nav aria-label={t('app.chooseGame')}>
        <ul className={css.grid} style={{ listStyle: 'none', padding: 0 }}>
          {boot.catalog.map((c) => (
            <li key={c.slug}>
              <a className={`${css.card} ${css.gameLink}`} href={href(boot.locale, c.slug)}>
                <strong>{c.name}</strong>
                <span className={`${css.pill} ${css.num}`}>{c.signature}</span>
              </a>
            </li>
          ))}
        </ul>
      </nav>
      <Footer jurisdiction="" />
    </main>
  );
}

function Footer({ jurisdiction }: { jurisdiction: string }) {
  const { t } = useTranslation();
  return (
    <footer className={css.footer} data-testid="disclaimers">
      {disclaimerKeys(jurisdiction).map((k) => (
        <p key={k} style={{ margin: 0 }}>
          {t(k)}
        </p>
      ))}
      <p style={{ margin: 0 }}>{t('honesty.noPrediction')} · MIT</p>
    </footer>
  );
}

function GamePage({ boot }: { boot: Boot }) {
  return (
    <GameProvider rules={boot.rules!} locale={boot.locale}>
      <Shell boot={boot} />
    </GameProvider>
  );
}

const CADENCE_MS = 86400000;

function staleInfo(rules: DrawRulesV1, lastDate: string | null): boolean {
  if (!lastDate) return false;
  const perWeek = Math.max(1, rules.drawDays?.length ?? 1);
  const gapDays = 7 / perWeek;
  const age = (Date.now() - Date.parse(`${lastDate}T00:00:00Z`)) / CADENCE_MS;
  return age > Math.max(7, gapDays * 3);
}

function Shell({ boot }: { boot: Boot }) {
  const { t, i18n } = useTranslation();
  const g = useGame();
  const { rules, fmt, locale } = g;
  const [swUpdate, setSwUpdate] = useState(false);
  const [pack, setPack] = useState<{ ok: true; value: UrlPackPayloadV1 } | { ok: false; message: string } | null>(null);

  useEffect(() => {
    const on = () => setSwUpdate(true);
    window.addEventListener('p4:sw-update', on);
    return () => window.removeEventListener('p4:sw-update', on);
  }, []);

  // `#v1=` packs decode globally on any route through a non-destructive banner
  useEffect(() => {
    const read = () => {
      if (!window.location.hash.startsWith('#v1=')) return setPack(null);
      try {
        setPack({ ok: true, value: decodeUrlPack(window.location.hash) });
      } catch (e) {
        setPack({ ok: false, message: e instanceof SchemaError ? e.message : String(e) });
      }
    };
    read();
    window.addEventListener('hashchange', read);
    return () => window.removeEventListener('hashchange', read);
  }, []);

  useEffect(() => {
    if (typeof document !== 'undefined') {
      document.documentElement.lang = locale;
      document.documentElement.dir = LOCALE_META[locale]?.dir ?? 'ltr';
    }
  }, [locale]);

  const stale = g.status === 'ready' && g.game ? staleInfo(rules, g.game.lastDate) : false;
  const nav = (v: ToolView) => `?view=${v}`;
  const sig = poolSignature(rules);
  const NavLinks = ({ extra }: { extra?: string }) => (
    <nav className={`${css.nav} ${extra ?? ''}`} aria-label={t('nav.label')}>
      {TOOL_VIEWS.map((v) => (
        <a
          key={v}
          href={v === 'dashboard' ? '?' : nav(v)}
          className={`${css.navLink} ${g.view === v ? css.navLinkActive : ''}`}
          aria-current={g.view === v ? 'page' : undefined}
          onClick={(e) => {
            if (!g.mounted) return;
            e.preventDefault();
            g.setView(v);
          }}
        >
          {t(`nav.${v}`)}
        </a>
      ))}
    </nav>
  );

  let view: ReactNode;
  switch (g.view) {
    case 'xray':
      view = <XRay />;
      break;
    case 'wheels':
      view = <Wheels />;
      break;
    case 'ever-won':
      view = <EverWon />;
      break;
    case 'odds':
      view = <Odds />;
      break;
    case 'vault':
      view = <Vault />;
      break;
    case 'settings':
      view = <Settings />;
      break;
    default:
      view = <Dashboard />;
  }

  return (
    <div className={css.shell}>
      <a className="sr-only" href="#main" style={{ position: 'absolute', zIndex: 50 }}>
        {t('app.skip')}
      </a>
      <header className={css.topbar}>
        <a className={css.brand} href={href(locale)}>
          p4lottery
        </a>
        <div className={css.controls}>
          <label className="sr-only" htmlFor="game-switcher">
            {t('top.game')}
          </label>
          <select
            id="game-switcher"
            className={css.select}
            value={rules.slug}
            onChange={(e) => window.location.assign(href(locale, e.target.value))}
          >
            {boot.catalog.map((c) => (
              <option key={c.slug} value={c.slug}>
                {c.name} · {c.signature}
              </option>
            ))}
          </select>
          <label className="sr-only" htmlFor="locale-switcher">
            {t('top.language')}
          </label>
          <select
            id="locale-switcher"
            className={`${css.select} ${css.hideSm}`}
            value={locale}
            onChange={(e) => window.location.assign(`${href(e.target.value, rules.slug)}${window.location.search}`)}
          >
            {LAUNCH_LOCALES.map((l) => (
              <option key={l} value={l} lang={l}>
                {LOCALE_META[l]!.label}
              </option>
            ))}
          </select>
          {g.status === 'ready' && g.game ? (
            <span className={`${css.pill} ${css.hideSm}`} data-testid="freshness">
              {t('fresh.lastSynced', { id: g.game.lastContestId, date: g.game.lastDate ?? '' })}
            </span>
          ) : null}
          <button
            type="button"
            className={css.btn}
            style={{ minInlineSize: 36, padding: '0 8px' }}
            aria-label={t('top.theme')}
            onClick={() => {
              const dark = document.documentElement.dataset.theme === 'dark' || (!document.documentElement.dataset.theme && window.matchMedia('(prefers-color-scheme: dark)').matches);
              void g.setSettings({ theme: dark ? 'light' : 'dark' });
            }}
          >
            ◐
          </button>
        </div>
      </header>

      <div className={css.body}>
        <aside className={css.sidebar}>
          <NavLinks />
        </aside>
        <main id="main" className={css.main} lang={locale}>
          <header>
            <h1 className={css.h1}>{rules.displayName}</h1>
            <p className={`${css.muted} ${css.num}`}>
              {sig} · {fmt.cur(rules.ticketCost)}
            </p>
          </header>
          {!g.online ? <div className={css.banner} role="status">{t('app.offline')}</div> : null}
          {swUpdate ? (
            <div className={css.banner} role="status">
              {t('app.updateReady')}{' '}
              <button type="button" className={css.btn} onClick={() => (window as unknown as { __p4UpdateSW?: (r: boolean) => void }).__p4UpdateSW?.(true)}>
                {t('app.reload')}
              </button>
            </div>
          ) : null}
          {g.status === 'empty' ? (
            <div className={`${css.banner} ${css.bannerStale}`} role="status">
              {t('fresh.noDraws')}
              <button type="button" className={css.btn} onClick={() => g.setView('settings')}>
                {t('fresh.importCta')}
              </button>
            </div>
          ) : null}
          {stale ? (
            <div className={`${css.banner} ${css.bannerStale}`} role="status">
              {t('fresh.stale')}
              <button type="button" className={css.btn} onClick={() => g.setView('settings')}>
                {t('fresh.importCta')}
              </button>
            </div>
          ) : null}
          {g.syntheticSource ? <div className={css.banner} role="status">{t('fresh.synthetic')}</div> : null}
          {g.notices.map((n) => (
            <div key={n.id} className={`${css.banner} ${n.kind === 'error' ? css.bannerError : css.bannerStale}`} role="alert">
              {t(n.key, n.params ?? {})}
            </div>
          ))}
          {pack ? (
            <div className={`${css.banner} ${pack.ok ? '' : css.bannerError}`} role="status">
              {pack.ok ? (
                <>
                  {t('vault.packLoaded', { n: pack.value.tickets.length })}
                  {pack.value.slug === rules.slug ? (
                    <button
                      type="button"
                      className={css.btn}
                      onClick={() => {
                        g.setTickets(pack.value.tickets as Ticket[]);
                        g.setView('xray');
                      }}
                    >
                      {t('vault.packImport')}
                    </button>
                  ) : (
                    <a href={`${href(locale, pack.value.slug)}${window.location.hash}`}>{pack.value.slug}</a>
                  )}
                </>
              ) : (
                t('vault.packRejected', { message: pack.message })
              )}
            </div>
          ) : null}
          {g.status === 'error' ? <div className={`${css.banner} ${css.bannerError}`} role="alert">{t('app.error', { message: g.error ?? '' })}</div> : null}

          {g.status === 'loading' && g.view === 'dashboard' ? (
            <Card title={t('nav.dashboard')}>
              <p aria-live="polite">{t('app.loading')}</p>
              <HonestyNotice kind="equal" />
            </Card>
          ) : (
            view
          )}
        </main>
      </div>
      <NavLinks extra={css.bottomNav} />
      <Footer jurisdiction={rules.jurisdiction} />
      <span className="sr-only">{i18n.language}</span>
    </div>
  );
}

export { parseView };
