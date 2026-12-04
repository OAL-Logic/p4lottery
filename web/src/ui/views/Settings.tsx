import { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { LAUNCH_LOCALES } from '../../contracts';
import { LOCALE_META } from '../../i18n';
import { baseUrl } from '../../storage/loader';
import { useGame } from '../GameContext';
import { localeSwitchHref } from '../shell';
import { Card } from '../components';
import { isIosSafari } from './Vault';
import css from '../ui.module.css';

export default function Settings() {
  const { t } = useTranslation();
  const g = useGame();
  const { rules, fmt, locale } = g;
  const [msg, setMsg] = useState('');
  const [errors, setErrors] = useState<string[]>([]);

  const onFile = async (f: File | undefined) => {
    if (!f) return;
    const r = await g.importText(await f.text(), f.name);
    if (r.ok) {
      setMsg(t('settings.importOk', { n: fmt.n(r.n ?? 0), id: r.lastId ?? 0 }));
      setErrors(r.errors ?? []);
    } else {
      setMsg('');
      setErrors(r.errors ?? []);
    }
  };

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
          <input type="file" accept=".csv,.json,text/csv,application/json" className="sr-only" onChange={(e) => void onFile(e.target.files?.[0])} />
        </label>
        {msg ? <p role="status">{msg}</p> : null}
        {errors.length ? (
          <p role="alert">{t('settings.importErrors', { n: errors.length, first: errors[0] })}</p>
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
