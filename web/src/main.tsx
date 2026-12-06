import { StrictMode } from 'react';
import { hydrateRoot, createRoot } from 'react-dom/client';
import { I18nextProvider } from 'react-i18next';
import { createI18n } from './i18n';
import { AppRoot, type Boot } from './ui/App';
import { registerPwa } from './pwa';
import './styles/tokens.css';
import './styles/global.css';

const el = document.getElementById('root')!;
const bootEl = document.getElementById('p4-boot');
const boot = JSON.parse(bootEl?.textContent || '{}') as Boot;
const i18n = createI18n(boot.locale || 'en-US');
const tree = (
  <StrictMode>
    <I18nextProvider i18n={i18n}>
      <AppRoot boot={boot} />
    </I18nextProvider>
  </StrictMode>
);
if (el.hasChildNodes()) hydrateRoot(el, tree);
else createRoot(el).render(tree);

// service worker registration (prompt-based update) and first-page cache warm-up
void registerPwa();
