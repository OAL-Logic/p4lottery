import { useEffect, useRef, useState, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import {
  LAUNCH_LOCALES,
  TOOL_VIEWS,
  type DrawRulesV1,
  type Ticket,
  type ToolView,
  type UrlPackPayloadV1,
} from '../contracts';
import { LOCALE_META, disclaimerKeys, type Formatter } from '../i18n';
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
import { MOBILE_NAV, drawerControls, freshnessState, gameSwitchHref, groupCatalog, localeSwitchHref, routeHref, type Freshness } from './shell';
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

const href = (locale: string, slug?: string) => routeHref(baseUrl(), locale, slug);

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

const MARK = '\u0000';

/**
 * Freshness pill: status dot + `sr-only` state text (meaning never by color alone)
 * and draw metadata with numerals isolated in `dir="ltr"`.
 */
export function FreshnessPill({ state, id, date, fmt }: { state: Freshness; id: number | string; date: string | null; fmt: Formatter }) {
  const { t } = useTranslation();
  const parts = t('fresh.lastSynced', { id: `${MARK}id${MARK}`, date: `${MARK}date${MARK}` }).split(MARK);
  const dotClass = state === 'fresh' ? css.dotFresh : state === 'offline' ? css.dotOffline : css.dotStale;
  return (
    <span className={css.pill} data-testid="freshness" data-state={state}>
      <span className={`${css.dot} ${dotClass}`} aria-hidden="true" />
      <span className="sr-only">{t(`fresh.state.${state}`)}</span>
      {parts.map((p, i) => {
        if (i % 2 === 0) return p ? <span key={i} className={css.pillProse}>{p}</span> : null;
        if (p === 'id')
          return (
            <span key={i} dir="ltr" className={`${css.num} ${css.pillProse}`}>
              {id}
            </span>
          );
        return date ? (
          <time key={i} dir="ltr" className={css.num} dateTime={date} title={fmt.date(date)}>
            {date}
          </time>
        ) : null;
      })}
    </span>
  );
}

function currentDark(): boolean {
  const ds = document.documentElement.dataset.theme;
  if (ds === 'dark') return true;
  if (ds === 'light') return false;
  return typeof window.matchMedia === 'function' && window.matchMedia('(prefers-color-scheme: dark)').matches;
}

/** `Offline · Cached Archive Active` while the browser is offline. */
export function OfflineBanner({ online }: { online: boolean }) {
  const { t } = useTranslation();
  if (online) return null;
  return (
    <div className={`${css.banner} ${css.bannerOffline}`} role="status" data-testid="offline-banner">
      {t('app.offline')}
    </div>
  );
}

/** Reload prompt for a waiting service worker. It never reloads by itself. */
export function UpdateBanner({ onReload }: { onReload: () => void }) {
  const { t } = useTranslation();
  return (
    <div className={css.banner} role="status" data-testid="update-banner">
      {t('app.updateReady')}{' '}
      <button type="button" className={css.btn} onClick={onReload}>
        {t('app.reload')}
      </button>
    </div>
  );
}

function Shell({ boot }: { boot: Boot }) {
  const { t, i18n } = useTranslation();
  const g = useGame();
  const { rules, fmt, locale } = g;
  const [swUpdate, setSwUpdate] = useState(false);
  const [pack, setPack] = useState<{ ok: true; value: UrlPackPayloadV1 } | { ok: false; message: string } | null>(null);
  const [drawerOpen, setDrawerOpen] = useState(false);
  // unknown on the server and the first client render; resolved in an effect
  const [dark, setDark] = useState<boolean | undefined>(undefined);
  const drawerRef = useRef<HTMLDialogElement>(null);
  const menuRef = useRef<HTMLButtonElement>(null);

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

  useEffect(() => {
    setDark(currentDark());
  }, [g.settings.theme]);

  const drawer = drawerControls(() => drawerRef.current, () => menuRef.current, setDrawerOpen);
  const openDrawer = () => drawer.open();
  const closeDrawer = () => drawer.close();
  // fires for close() and Esc (native cancel -> close)
  const onDrawerClose = () => drawer.onClose();

  const toggleTheme = () => {
    const next = currentDark() ? 'light' : 'dark';
    void g.setSettings({ theme: next }).then(() => setDark(currentDark()));
  };
  const switchLocale = (l: string) =>
    window.location.assign(localeSwitchHref(baseUrl(), l, rules.slug, window.location.search, window.location.hash));

  const freshness = g.status === 'ready' && g.game ? freshnessState(rules, g.game.lastDate, g.online) : null;
  // the stale banner follows draw cadence only (offline has its own banner)
  const stale = g.status === 'ready' && g.game ? freshnessState(rules, g.game.lastDate, true) === 'stale' : false;
  const nav = (v: ToolView) => `?view=${v}`;
  const sig = poolSignature(rules);
  const groups = groupCatalog(boot.catalog, locale);

  const navLinks = (views: readonly ToolView[], extra: string, label: string, onPick?: () => void) => (
    <nav className={`${css.nav} ${extra}`} aria-label={label}>
      {views.map((v) => (
        <a
          key={v}
          href={v === 'dashboard' ? '?' : nav(v)}
          className={`${css.navLink} ${g.view === v ? css.navLinkActive : ''}`}
          aria-current={g.view === v ? 'page' : undefined}
          onClick={(e) => {
            onPick?.();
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

  const themeButton = (extra = '') => (
    <button
      type="button"
      className={`${css.btn} ${extra}`}
      style={{ minInlineSize: 36, padding: '0 8px' }}
      aria-label={t('top.theme')}
      aria-pressed={dark}
      onClick={toggleTheme}
    >
      ◐
    </button>
  );

  const localeOptions = LAUNCH_LOCALES.map((l) => (
    <option key={l} value={l} lang={l}>
      {LOCALE_META[l]!.label}
    </option>
  ));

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
        <button
          ref={menuRef}
          type="button"
          className={`${css.btn} ${css.menuBtn}`}
          aria-label={t('top.menu')}
          aria-haspopup="dialog"
          aria-controls="nav-drawer"
          aria-expanded={drawerOpen}
          onClick={openDrawer}
        >
          <span aria-hidden="true">☰</span>
        </button>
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
            onChange={(e) => window.location.assign(gameSwitchHref(baseUrl(), locale, e.target.value, window.location.search))}
          >
            {groups.map((grp) => (
              <optgroup key={grp.code} label={grp.label}>
                {grp.entries.map((c) => (
                  <option key={c.slug} value={c.slug}>
                    {c.name} · {c.signature}
                  </option>
                ))}
              </optgroup>
            ))}
          </select>
          <label className="sr-only" htmlFor="locale-switcher">
            {t('top.language')}
          </label>
          <select
            id="locale-switcher"
            className={`${css.select} ${css.hideSm}`}
            value={locale}
            onChange={(e) => switchLocale(e.target.value)}
          >
            {localeOptions}
          </select>
          {freshness && g.game ? <FreshnessPill state={freshness} id={g.game.lastContestId} date={g.game.lastDate} fmt={fmt} /> : null}
          {themeButton(css.hideSm)}
        </div>
      </header>

      <dialog
        ref={drawerRef}
        id="nav-drawer"
        className={css.drawer}
        aria-labelledby="nav-drawer-title"
        onClose={onDrawerClose}
        onClick={(e) => {
          // a backdrop click targets the dialog itself, outside its box
          if (e.target !== e.currentTarget) return;
          const r = e.currentTarget.getBoundingClientRect();
          if (e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom) closeDrawer();
        }}
      >
        <div className={css.drawerHead}>
          <h2 id="nav-drawer-title" className={css.h2}>
            {t('top.menu')}
          </h2>
          <button type="button" className={css.btn} onClick={closeDrawer}>
            {t('top.close')}
          </button>
        </div>
        {navLinks(TOOL_VIEWS, '', t('nav.label'), closeDrawer)}
        <section className={css.drawerPrefs} aria-labelledby="nav-drawer-prefs">
          <h3 id="nav-drawer-prefs" className={css.h3}>
            {t('top.preferences')}
          </h3>
          <label htmlFor="locale-switcher-drawer">{t('top.language')}</label>
          <select id="locale-switcher-drawer" className={css.select} value={locale} onChange={(e) => switchLocale(e.target.value)}>
            {localeOptions}
          </select>
          <div className={css.drawerTheme}>
            <span>{t('top.theme')}</span>
            {themeButton()}
          </div>
        </section>
      </dialog>

      <div className={css.body}>
        <aside className={css.sidebar}>{navLinks(TOOL_VIEWS, '', t('nav.label'))}</aside>
        <main id="main" className={css.main} lang={locale}>
          <header>
            <h1 className={css.h1}>{rules.displayName}</h1>
            <p className={`${css.muted} ${css.num}`} data-testid="signature">
              <span dir="ltr">{sig}</span> · <span dir="ltr">{fmt.cur(rules.ticketCost)}</span>
            </p>
          </header>
          <OfflineBanner online={g.online} />
          {swUpdate ? <UpdateBanner onReload={() => (window as unknown as { __p4UpdateSW?: (r: boolean) => void }).__p4UpdateSW?.(true)} /> : null}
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
      {navLinks(MOBILE_NAV, css.bottomNav, t('nav.label'))}
      <Footer jurisdiction={rules.jurisdiction} />
      <span className="sr-only">{i18n.language}</span>
    </div>
  );
}

export { parseView };
