export function globToRegExp(glob: string): RegExp;
/** Problems found in a generated `sw.js`; an empty list means the worker is sound. */
export function checkServiceWorker(sw: string, globs: readonly string[]): string[];
