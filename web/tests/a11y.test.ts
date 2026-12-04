import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';

const styles = join(dirname(fileURLToPath(import.meta.url)), '..', 'src', 'styles');
// tokens.css (palette + fonts) first, then global.css (base styles), in import order.
const css = ['tokens.css', 'global.css'].map((f) => readFileSync(join(styles, f), 'utf-8')).join('\n');

/** Extract `--token: #hex;` declarations of a block that starts at `marker`. */
function tokens(marker: string): Record<string, string> {
  const start = css.indexOf(marker);
  const open = css.indexOf('{', start);
  let depth = 0;
  let end = open;
  for (let i = open; i < css.length; i++) {
    if (css[i] === '{') depth++;
    if (css[i] === '}' && --depth === 0) {
      end = i;
      break;
    }
  }
  const out: Record<string, string> = {};
  for (const m of css.slice(open, end).matchAll(/--([a-z0-9-]+):\s*(#[0-9a-f]{6})/gi)) out[m[1]!] = m[2]!;
  return out;
}

const lin = (c: number) => {
  const s = c / 255;
  return s <= 0.03928 ? s / 12.92 : ((s + 0.055) / 1.055) ** 2.4;
};
const lum = (hex: string) => {
  const n = parseInt(hex.slice(1), 16);
  return 0.2126 * lin((n >> 16) & 255) + 0.7152 * lin((n >> 8) & 255) + 0.0722 * lin(n & 255);
};
export const ratio = (a: string, b: string) => {
  const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p);
  return (x! + 0.05) / (y! + 0.05);
};

const light = tokens(':root {');
const dark = tokens(":root[data-theme='dark']");
// the prefers-color-scheme block must define the same dark values
const darkMedia = tokens(':root:not([data-theme=\'light\'])');

/** [foreground, background, minimum ratio, what it protects] */
const PAIRS: [string, string, number, string][] = [
  ['ink-primary', 'surface-base', 4.5, 'body text'],
  ['ink-primary', 'surface-card', 4.5, 'card text'],
  ['ink-primary', 'surface-panel', 4.5, 'panel text'],
  ['ink-muted', 'surface-base', 4.5, 'secondary text'],
  ['ink-muted', 'surface-card', 4.5, 'secondary text on cards'],
  ['ink-muted', 'surface-panel', 4.5, 'secondary text on panels'],
  ['primary', 'surface-card', 4.5, 'links and active labels'],
  ['primary', 'surface-base', 4.5, 'links on canvas'],
  ['primary', 'primary-tint', 4.5, 'active nav'],
  ['on-primary', 'primary', 4.5, 'primary buttons and fixed cells'],
  ['accent-text', 'accent-tint', 4.5, 'bonus balls'],
  ['on-accent', 'accent-text', 4.5, 'fixed bonus cells'],
  ['pass', 'pass-tint', 4.5, 'hygiene badge'],
  ['ink-primary', 'warning-tint', 4.5, 'stale banner'],
  ['ink-primary', 'error-tint', 4.5, 'error banner'],
  ['ink-primary', 'primary-tint', 4.5, 'offline banner'],
  ['ink-primary', 'heatmap-low', 4.5, 'heat cell low'],
  ['ink-primary', 'heatmap-mid', 4.5, 'heat cell mid'],
  ['ink-primary', 'heatmap-high', 4.5, 'heat cell high'],
  ['ink-muted', 'primary-tint', 4.5, 'tinted secondary'],
  // non-text UI boundaries and focus
  ['control-border', 'surface-card', 3, 'form control boundary'],
  ['control-border', 'surface-panel', 3, 'form control boundary on panel'],
  ['primary', 'surface-base', 3, 'focus ring'],
  ['primary', 'surface-panel', 3, 'focus ring on panel'],
  ['error', 'surface-panel', 3, 'excluded cell border'],
  ['pass', 'surface-panel', 3, 'honesty rail'],
  // freshness status dots (UI graphics)
  ['warning', 'surface-panel', 3, 'stale status dot'],
  ['primary', 'surface-panel', 3, 'offline status dot'],
];

describe.each([
  ['light', light],
  ['dark', dark],
] as const)('WCAG 2.2 AA contrast, %s theme', (_name, tk) => {
  it.each(PAIRS)('%s on %s >= %s (%s)', (fg, bg, min) => {
    expect(tk[fg], `token ${fg}`).toBeDefined();
    expect(tk[bg], `token ${bg}`).toBeDefined();
    expect(ratio(tk[fg]!, tk[bg]!)).toBeGreaterThanOrEqual(min);
  });
});

describe('theme definitions', () => {
  it('uses DESIGN.md canvas colors', () => {
    expect(light['surface-base']).toBe('#faf4ea');
    expect(dark['surface-base']).toBe('#15121f');
  });
  it('the system dark block mirrors the manual dark block', () => {
    for (const k of Object.keys(dark)) if (k in darkMedia) expect(darkMedia[k]).toBe(dark[k]);
  });
  it('numbers use tabular monospace and fonts are self-hosted', () => {
    expect(css).toMatch(/font-variant-numeric:\s*tabular-nums/);
    expect(css).not.toMatch(/fonts\.googleapis|fonts\.gstatic|https?:\/\//);
    expect(css.match(/\.woff2/g)!.length).toBeGreaterThanOrEqual(6);
  });
  it('print stylesheet isolates bet slips', () => {
    expect(css).toMatch(/@media print[\s\S]*print-only/);
  });
});
