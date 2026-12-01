import Dexie from 'dexie';

export const STORE_NAMES = ['games', 'presets', 'analyses', 'settings', 'cache', 'metadata'] as const;
export type StoreName = (typeof STORE_NAMES)[number];

export interface Row {
  k: string;
  [field: string]: unknown;
}

export interface Table {
  get(k: string): Promise<Row | undefined>;
  put(row: Row): Promise<void>;
  delete(k: string): Promise<void>;
  all(): Promise<Row[]>;
  clear(): Promise<void>;
}

export interface Backend {
  kind: 'dexie' | 'memory';
  table(name: StoreName): Table;
}

class MapTable implements Table {
  private m = new Map<string, Row>();
  async get(k: string) {
    return this.m.get(k);
  }
  async put(row: Row) {
    this.m.set(row.k, row);
  }
  async delete(k: string) {
    this.m.delete(k);
  }
  async all() {
    return [...this.m.values()];
  }
  async clear() {
    this.m.clear();
  }
}

export function memoryBackend(): Backend {
  const tables = new Map<StoreName, Table>(STORE_NAMES.map((n) => [n, new MapTable()]));
  return { kind: 'memory', table: (n) => tables.get(n)! };
}

export async function openBackend(dbName = 'p4lottery'): Promise<Backend> {
  try {
    if (typeof indexedDB === 'undefined') return memoryBackend();
    const db = new Dexie(dbName);
    db.version(1).stores({
      games: 'k',
      presets: 'k,gameSlug,kind',
      analyses: 'k,gameSlug',
      settings: 'k',
      cache: 'k',
      metadata: 'k',
    });
    await db.open();
    const wrap = (name: StoreName): Table => {
      const t = db.table<Row, string>(name);
      return {
        get: (k) => t.get(k),
        put: async (row) => {
          await t.put(row);
        },
        delete: (k) => t.delete(k),
        all: () => t.toArray(),
        clear: () => t.clear(),
      };
    };
    return { kind: 'dexie', table: wrap };
  } catch {
    return memoryBackend();
  }
}
