import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import type { DrawRecord, DrawRulesV1 } from '../src/contracts';
import { packDraws, wireToRecordsCompat } from './wire';
import { buildDataset } from '../src/engine';

const here = dirname(fileURLToPath(import.meta.url));

export interface Fixture {
  rules: DrawRulesV1;
  source: string;
  draws: [number, string, number[][][]][];
  golden: any;
}

export const ARCHETYPES = ['br-mega-sena', 'br-lotofacil', 'us-powerball', 'br-lotomania'] as const;

export function loadFixture(name: string): Fixture {
  return JSON.parse(readFileSync(join(here, 'fixtures', `${name}.json`), 'utf-8'));
}

export function fixtureRecords(f: Fixture): DrawRecord[] {
  return wireToRecordsCompat(f.draws);
}

export function fixtureDataset(f: Fixture) {
  return buildDataset(f.rules, packDraws(f.rules, fixtureRecords(f)));
}

export function publicJson<T>(rel: string): T {
  return JSON.parse(readFileSync(join(here, '..', 'public', 'data', rel), 'utf-8'));
}
