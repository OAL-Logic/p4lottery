import i18next, { type i18n } from 'i18next';
import { initReactI18next } from 'react-i18next';
import { DEFAULT_LOCALE, LAUNCH_LOCALES, type LaunchLocale } from '../contracts';
import enUS from './locales/en-US.json';
import ptBR from './locales/pt-BR.json';
import es from './locales/es.json';
import fr from './locales/fr.json';
import de from './locales/de.json';

export const RESOURCES = {
  'en-US': { translation: enUS },
  'pt-BR': { translation: ptBR },
  es: { translation: es },
  fr: { translation: fr },
  de: { translation: de },
} as const;

export interface LocaleMeta {
  tag: string;
  label: string;
  dir: 'ltr' | 'rtl';
  /** Hreflang tag. */
  hreflang: string;
}

/** `ar-SA` is plumbed for RTL but ships no bundle yet (falls back to en-US). */
export const LOCALE_META: Record<string, LocaleMeta> = {
  'en-US': { tag: 'en-US', label: 'English (US)', dir: 'ltr', hreflang: 'en-US' },
  'pt-BR': { tag: 'pt-BR', label: 'Português (Brasil)', dir: 'ltr', hreflang: 'pt-BR' },
  es: { tag: 'es', label: 'Español', dir: 'ltr', hreflang: 'es' },
  fr: { tag: 'fr', label: 'Français', dir: 'ltr', hreflang: 'fr' },
  de: { tag: 'de', label: 'Deutsch', dir: 'ltr', hreflang: 'de' },
  'ar-SA': { tag: 'ar-SA', label: 'العربية', dir: 'rtl', hreflang: 'ar-SA' },
};

export const localeDir = (tag: string): 'ltr' | 'rtl' => LOCALE_META[tag]?.dir ?? 'ltr';

export function createI18n(locale: string): i18n {
  const inst = i18next.createInstance();
  void inst.use(initReactI18next).init({
    resources: RESOURCES,
    lng: locale,
    fallbackLng: DEFAULT_LOCALE,
    initAsync: false,
    interpolation: { escapeValue: false },
    returnNull: false,
  });
  return inst;
}

export function resolveLocale(tag: string | undefined): LaunchLocale {
  if (!tag) return DEFAULT_LOCALE;
  const exact = LAUNCH_LOCALES.find((l) => l.toLowerCase() === tag.toLowerCase());
  if (exact) return exact;
  const base = tag.split('-')[0]!.toLowerCase();
  if (base === 'pt') return 'pt-BR';
  return LAUNCH_LOCALES.find((l) => l.toLowerCase() === base) ?? DEFAULT_LOCALE;
}

/** Responsible-play disclaimer key by `(jurisdiction, locale)`; the locale resolves through i18next. */
export function disclaimerKeys(jurisdiction: string): string[] {
  const region = jurisdiction === 'br' ? 'br' : jurisdiction === 'us' ? 'us' : jurisdiction === 'eu' ? 'eu' : null;
  return region ? ['disclaimers.base', `disclaimers.${region}`] : ['disclaimers.base'];
}

// ---- one Intl formatting path (charts, tables, odds, currency, dates) ----

export interface Formatter {
  locale: string;
  n(x: number, opts?: Intl.NumberFormatOptions): string;
  int(x: number | bigint | string): string;
  pct(x: number, digits?: number): string;
  cur(x: number): string;
  date(iso: string): string;
  p(x: number): string;
  pad(x: number, width?: number): string;
}

export function makeFormatter(locale: string, currency = 'USD'): Formatter {
  const safe = (fn: () => string, fallback: string) => {
    try {
      return fn();
    } catch {
      return fallback;
    }
  };
  return {
    locale,
    n: (x, opts) => safe(() => new Intl.NumberFormat(locale, opts).format(x), String(x)),
    int: (x) => safe(() => new Intl.NumberFormat(locale, { maximumFractionDigits: 0 }).format(typeof x === 'string' ? BigInt(x) : x), String(x)),
    pct: (x, digits = 0) => safe(() => new Intl.NumberFormat(locale, { style: 'percent', maximumFractionDigits: digits }).format(x), `${x * 100}%`),
    cur: (x) => safe(() => new Intl.NumberFormat(locale, { style: 'currency', currency }).format(x), `${x} ${currency}`),
    date: (iso) => safe(() => new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeZone: 'UTC' }).format(new Date(`${iso}T00:00:00Z`)), iso),
    p: (x) => safe(() => new Intl.NumberFormat(locale, { maximumSignificantDigits: 3 }).format(x), String(x)),
    pad: (x, width = 0) => String(x).padStart(width, '0'),
  };
}
