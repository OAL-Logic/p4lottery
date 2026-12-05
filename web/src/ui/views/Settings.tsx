import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import type { TFunction } from 'i18next';
import { LAUNCH_LOCALES } from '../../contracts';
import { LOCALE_META, type Formatter } from '../../i18n';
import { MAX_IMPORT_BYTES, MAX_IMPORT_ROWS, type ImportOutcome } from '../../storage';
import { baseUrl } from '../../storage/loader';
import { useGame } from '../GameContext';
import { localeSwitchHref } from '../shell';
import { Card } from '../components';
import { isIosSafari } from './Vault';
import css from '../ui.module.css';

/** Row errors shown under the import: the first `limit`, plus how many more exist. */
export function errorPreview(errors: readonly string[], limit = 5): { shown: string[]; more: number } {
  return { shown: errors.slice(0, limit), more: Math.max(0, errors.length - limit) };
}

/** True when the file must be refused before it is read (`File.size` bound). */
export const exceedsImportBytes = (size: number): boolean => size > MAX_IMPORT_BYTES;

export interface ImportFeedback {
  msg: string;
  failure: string;
  rejected: number;
  errors: string[];
}

/** Map an `ImportOutcome` to the visible Settings feedback (localized message, rejected count, row errors). */
export function importFeedback(r: ImportOutcome, t: TFunction, fmt: Formatter): ImportFeedback {
  if (r.ok) return { msg: t('settings.importOk', { n: fmt.n(r.n), id: r.lastId }), failure: '', rejected: r.rejected, errors: r.errors };
  const max = r.code === 'TOO_LARGE' ? fmt.n(MAX_IMPORT_BYTES / (1024 * 1024)) : fmt.n(MAX_IMPORT_ROWS);
  return {
    msg: '',
    failure: t(`settings.importError.${r.code}`, { max }),
    rejected: r.code === 'NO_DRAWS' ? (r.rows ?? 0) : 0,
    errors: r.errors,
  };
}

/** Read-guarded file import: refuses an over-size file before `text()` is ever called. */
export async function importSelectedFile(
  f: { size: number; name: string; text: () => Promise<string> },
  importText: (text: string, filename: string, byteSize?: number) => Promise<ImportOutcome>,
): Promise<ImportOutcome> {
  if (exceedsImportBytes(f.size)) return { ok: false, code: 'TOO_LARGE', errors: [], bytes: f.size };
  return importText(await f.text(), f.name, f.size);
}

export default function Settings() {
  const { t } = useTranslation();
  const g = useGame();
  const { rules, fmt, locale } = g;
  const [msg, setMsg] = useState('');
  const [failure, setFailure] = useState('');
  const [rejected, setRejected] = useState(0);
  const [errors, setErrors] = useState<string[]>([]);

  const show = (r: ImportOutcome) => {
    const fb = importFeedback(r, t, fmt);
    setMsg(fb.msg);
    setFailure(fb.failure);
    setRejected(fb.rejected);
    setErrors(fb.errors);
  };

  const onFile = async (f: File | undefined) => {
    if (!f) return;
    try {
      show(await importSelectedFile(f, g.importText));
    } catch (e) {
      setMsg('');
      setRejected(0);
      setErrors([]);
      setFailure(e instanceof Error ? e.message : String(e));
    }
  };

  const preview = errorPreview(errors);

  return (
    <>
      <Card title={t('settings.title')}>
        <div className={css.row}>
          <label className={css.field}>
            <span className={css.label}>{t('settings.language')}</span>
            <select className={css.select} value={locale} onChange={(e) => window.location.assign(localeSwitchHref(baseUrl(), e.target.value, rules.slug, window.location.search, window.location.hash))}>
              {LAUNCH_LOCALES.map((l) => (
                <option key={l} value={l} lang={l}>
                  {LOCALE_META[l]!.label}
                </option>
              ))}
            </select>
          </label>
          <label className={css.field}>
            <span className={css.label}>{t('settings.theme')}</span>
            <select className={css.select} value={g.settings.theme ?? 'system'} onChange={(e) => void g.setSettings({ theme: e.target.value as 'light' | 'dark' | 'system' })}>
              <option value="system">{t('top.system')}</option>
              <option value="light">{t('top.light')}</option>
              <option value="dark">{t('top.dark')}</option>
            </select>
          </label>
          <label className={css.field}>
            <span className={css.label}>{t('settings.eraScope')}</span>
            <select className={css.select} value={g.params.eraScope} onChange={(e) => void g.setSettings({ eraScope: e.target.value as 'active' | 'all' })}>
              <option value="active">{t('dash.scopeActive')}</option>
              <option value="all">{t('dash.scopeAll')}</option>
            </select>
          </label>
        </div>
        <label className={css.row}>
          <input type="checkbox" checked={g.trialCap !== null} onChange={(e) => void g.setSettings({ mobileCap: e.target.checked })} />
          {t('settings.mobileCap')}
        </label>
      </Card>

      <Card title={t('settings.importTitle')}>
        <p className={css.small}>{t('settings.importHelp')}</p>
        <p className={`${css.small} ${css.muted}`}>{t('settings.importOverride')}</p>
        <label className={css.btn} style={{ inlineSize: 'fit-content' }}>
          {t('settings.importFile')}
          <input
            type="file"
            accept=".csv,.json,text/csv,application/json"
            className="sr-only"
            onChange={(e) => {
              const f = e.currentTarget.files?.[0];
              e.currentTarget.value = '';
              void onFile(f);
            }}
          />
        </label>
        {msg ? <p role="status">{msg}</p> : null}
        {failure ? <p role="alert">{failure}</p> : null}
        {errors.length ? (
          <div data-testid="import-errors" role={failure ? undefined : 'status'}>
            {rejected ? <p className={css.small}>{t('settings.importRejected', { n: fmt.n(rejected) })}</p> : null}
            <ul className={`${css.small} ${css.muted}`}>
              {preview.shown.map((e, i) => (
                <li key={i}>{e}</li>
              ))}
              {preview.more ? <li>{t('settings.importMore', { n: fmt.n(preview.more) })}</li> : null}
            </ul>
          </div>
        ) : null}
      </Card>

      <Card title={t('settings.storage')}>
        <p className={css.num}>
          {g.storage ? (g.storage.backend.kind === 'dexie' ? t('settings.storageDexie') : t('settings.storageMemory')) : '…'} ·{' '}
          {g.storage?.persisted ? t('settings.persisted') : t('settings.notPersisted')}
        </p>
        {isIosSafari() ? <p className={css.small}>{t('app.installIos')}</p> : null}
      </Card>
    </>
  );
}
