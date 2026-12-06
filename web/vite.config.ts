import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import { VitePWA } from 'vite-plugin-pwa';
import { PRECACHE_GLOBS, runtimeCaching } from './scripts/pwa-caching.mjs';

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
      // Precache only the app shell, fonts and DrawRulesV1 (no manifest icons).
      includeManifestIcons: false,
      workbox: {
        globPatterns: PRECACHE_GLOBS,
        navigateFallback: null,
        cleanupOutdatedCaches: true,
        // Claim open pages when the worker activates, so the first session is cached too. The worker still waits for the user, so the update prompt stays.
        clientsClaim: true,
        runtimeCaching,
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
