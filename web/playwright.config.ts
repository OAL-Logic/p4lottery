import { defineConfig, devices } from '@playwright/test';

/**
 * End-to-end suite (Story 9.4). It serves the production `dist` (service worker and the `:has()` print CSS only exist there),
 * so run `npm run build` first. `PW_CHANNEL=chrome` uses the system Chrome instead of the Playwright Chromium download.
 * The Mobile project is Chromium with iPhone emulation: it is not real Safari/WebKit coverage.
 */
const PORT = 4173;
const channel = process.env.PW_CHANNEL || undefined;
// Same rule as `vite.config.ts`: `VITE_BASE` supports root sites ("/") and project sites ("/<repo>/").
const base = (process.env.VITE_BASE ?? '/').replace(/\/?$/, '/');
const origin = `http://localhost:${PORT}`;

export default defineConfig({
  testDir: 'e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: process.env.CI ? 2 : undefined,
  timeout: 90_000,
  expect: { timeout: 15_000 },
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : [['list']],
  use: {
    // the trailing slash keeps relative `goto('pt-BR/...')` calls under the base path
    baseURL: `${origin}${base}`,
    trace: 'retain-on-failure',
    serviceWorkers: 'allow',
  },
  webServer: {
    command: `npx vite preview --port ${PORT} --strictPort`,
    url: `${origin}${base}`,
    reuseExistingServer: !process.env.CI,
    timeout: 60_000,
  },
  projects: [
    {
      name: 'desktop',
      use: { ...devices['Desktop Chrome'], channel, viewport: { width: 1280, height: 800 } },
    },
    {
      name: 'mobile',
      use: { ...devices['iPhone 13'], defaultBrowserType: 'chromium', channel },
    },
  ],
});
