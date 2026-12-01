#!/usr/bin/env node
/** Copy self-hosted Latin / Latin-ext variable .woff2 fonts (SIL OFL 1.1) into src/assets/fonts. */
import { copyFileSync, mkdirSync, existsSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const out = join(root, 'src', 'assets', 'fonts');
mkdirSync(out, { recursive: true });
let licenses = 'Fonts are licensed under the SIL Open Font License 1.1.\n\n';
for (const pkg of ['space-grotesk', 'hanken-grotesk', 'jetbrains-mono']) {
  const base = join(root, 'node_modules', '@fontsource-variable', pkg);
  for (const subset of ['latin', 'latin-ext']) {
    const f = `${pkg}-${subset}-wght-normal.woff2`;
    copyFileSync(join(base, 'files', f), join(out, f));
  }
  if (existsSync(join(base, 'LICENSE'))) licenses += `== ${pkg} ==\n${readFileSync(join(base, 'LICENSE'), 'utf-8').split('\n').slice(0, 3).join('\n')}\n\n`;
}
writeFileSync(join(out, 'LICENSES.txt'), licenses);
console.log('fonts copied');
