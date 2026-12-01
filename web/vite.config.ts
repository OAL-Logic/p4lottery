import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { VitePWA } from 'vite-plugin-pwa';

// `VITE_BASE` supports root sites ("/") and project sites ("/<repo>/").
const base = (process.env.VITE_BASE ?? '/').replace(/\/?$/, '/');

export default defineConfig(({ isSsrBuild }) => ({
  base,
  plugins: [
    react(),
    ...(isSsrBuild ? [] : [VitePWA({
      registerType: 'prompt',
      injectRegister: false,
      manifest: {
        name: 'p4lottery Observatory',
        short_name: 'p4lottery',
        description: 'Open-source lottery math: exact odds, honest statistics, verified covering wheels.',
        start_url: base,
        scope: base,
        display: 'standalone',
        background_color: '#faf4ea',
        theme_color: '#3730a3',
        icons: [
          { src: 'icon-192.png', sizes: '192x192', type: 'image/png' },
          { src: 'icon-512.png', sizes: '512x512', type: 'image/png' },
          { src: 'icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' },
        ],
      },
      workbox: {
        // Tier 1: precache only the shared app shell (JS, CSS), self-hosted fonts and DrawRulesV1.
        globPatterns: ['assets/**/*.{js,css,woff2}', 'data/rules/*.json'],
        navigateFallback: null,
        cleanupOutdatedCaches: true,
        runtimeCaching: [
          // Tier 2: mutable draw snapshots. Network first, then cache.
          {
            urlPattern: ({ url }) => url.pathname.includes('/data/draws/'),
            handler: 'NetworkFirst',
            options: { cacheName: 'p4-draws', networkTimeoutSeconds: 4 },
          },
          // Tier 3: immutable covering-design tables. Cache first.
          {
            urlPattern: ({ url }) => url.pathname.includes('/data/covering/'),
            handler: 'CacheFirst',
            options: { cacheName: 'p4-covering', expiration: { maxEntries: 24 } },
          },
          // Prerendered routes keep working offline after the first visit.
          {
            urlPattern: ({ request }) => request.mode === 'navigate',
            handler: 'NetworkFirst',
            options: { cacheName: 'p4-pages', networkTimeoutSeconds: 3, expiration: { maxEntries: 60 }, matchOptions: { ignoreSearch: true } },
          },
        ],
      },
    })]),
  ],
  build: {
    outDir: process.env.DIST_DIR ?? 'dist',
    sourcemap: false,
    target: 'es2022',
    chunkSizeWarningLimit: 700,
  },
  worker: { format: 'es' },
}));
