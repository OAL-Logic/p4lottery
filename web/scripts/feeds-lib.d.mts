export function classifyProbe(x: { slug: string; url: string; status: number; body?: string }): {
  slug: string;
  url: string;
  status: number;
  ok: boolean;
  wafBlocked: boolean;
};
export function sodaRow(adapter: string, row: Record<string, string>): { date: string; pools: number[][] } | null;
export function mergeDraws(
  snapshot: { draws: [number, string, number[][][]][]; [k: string]: unknown },
  adapter: string,
  rows: Record<string, string>[],
): { snapshot: { draws: [number, string, number[][][]][]; [k: string]: unknown }; added: number };
export function isStale(lastDate: string | null, cadenceDays: number, now?: number): boolean;
