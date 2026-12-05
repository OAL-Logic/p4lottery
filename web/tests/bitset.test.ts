import { describe, expect, it } from 'vitest';
import { Bitset, everWon, poolDef, poolMaxAt, outcomeValues } from '../src/engine';
import { fixtureDataset, loadFixture } from './helpers';

/** Pool shapes: [size, min]. Covers 25 (dense), 60, 69, 80 and 100 (00-99, zero-indexed). */
const SHAPES: [number, number][] = [
  [25, 1],
  [60, 1],
  [69, 1],
  [80, 1],
  [100, 0],
  [100, 1],
];

const edgeOffsets = (n: number) => [...new Set([0, 31, 32, 63, 64, n - 1].filter((o) => o >= 0 && o < n))];

/** Independent reference: a BigInt with bit `offset` set per member. */
const toBig = (offsets: Iterable<number>) => {
  let b = 0n;
  for (const o of offsets) b |= 1n << BigInt(o);
  return b;
};
const popBig = (b: bigint) => {
  let c = 0;
  for (; b; b >>= 1n) if (b & 1n) c++;
  return c;
};

describe('Bitset (0-based pool offsets)', () => {
  for (const [n, min] of SHAPES) {
    describe(`N=${n}, min=${min}`, () => {
      it('set/has/count match a Set at word-boundary offsets', () => {
        const b = new Bitset(n);
        const ref = new Set<number>();
        for (const o of edgeOffsets(n)) {
          b.set(o);
          ref.add(o);
          expect(b.has(o)).toBe(true);
        }
        for (let o = 0; o < n; o++) expect(b.has(o)).toBe(ref.has(o));
        expect(b.count()).toBe(ref.size);
      });

      it('fromValues maps value - min and handles min/max values', () => {
        const values = [min, min + n - 1, min + 31 < min + n ? min + 31 : min];
        const b = Bitset.fromValues(values, min, n);
        expect(b.has(0)).toBe(true);
        expect(b.has(n - 1)).toBe(true);
        expect(b.hasValue(min, min)).toBe(true);
        expect(b.hasValue(min + n - 1, min)).toBe(true);
        expect(b.count()).toBe(new Set(values).size);
      });

      it('ignores out-of-range offsets and values', () => {
        const b = new Bitset(n);
        b.set(-1);
        b.set(n);
        b.set(n + 40);
        b.set(1000);
        expect(b.count()).toBe(0);
        b.setValues([min - 1, min + n, min + n + 7, 1.5 + min], min);
        expect(b.count()).toBe(0);
        expect(b.has(-1)).toBe(false);
        expect(b.has(n)).toBe(false);
        expect(b.hasValue(min - 1, min)).toBe(false);
        expect(b.hasValue(min + n, min)).toBe(false);
        // padding bits of the last word stay clear so count() cannot over-report
        if (n % 32) expect(b.words[b.words.length - 1]! >>> (n % 32)).toBe(0);
      });

      it('count/andCount equal the Set and BigInt references', () => {
        const a = edgeOffsets(n);
        const c = edgeOffsets(n).filter((_, i) => i % 2 === 0).concat([Math.floor(n / 2), 1 % n]);
        const ba = new Bitset(n);
        const bc = new Bitset(n);
        for (const o of a) ba.set(o);
        for (const o of c) bc.set(o);
        const inter = [...new Set(a)].filter((o) => new Set(c).has(o));
        expect(ba.andCount(bc)).toBe(inter.length);
        expect(ba.andCount(bc)).toBe(popBig(toBig(a) & toBig(c)));
        expect(ba.count()).toBe(popBig(toBig(a)));
        expect(bc.andCount(ba)).toBe(ba.andCount(bc));
      });

      it('clear resets a reusable scratch mask', () => {
        const b = Bitset.fromValues(Array.from({ length: n }, (_, i) => i + min), min, n);
        expect(b.count()).toBe(n);
        b.clear();
        expect(b.count()).toBe(0);
        b.setValues([min], min);
        expect(b.count()).toBe(1);
      });
    });
  }

  it('random masks equal the BigInt reference across sizes', () => {
    let seed = 12345;
    const rnd = (m: number) => ((seed = (Math.imul(seed, 1103515245) + 12345) >>> 0) % m);
    for (const [n] of SHAPES) {
      for (let t = 0; t < 50; t++) {
        const a = Array.from({ length: rnd(n) }, () => rnd(n));
        const c = Array.from({ length: rnd(n) }, () => rnd(n));
        const ba = new Bitset(n);
        const bc = new Bitset(n);
        a.forEach((o) => ba.set(o));
        c.forEach((o) => bc.set(o));
        expect(ba.count()).toBe(new Set(a).size);
        expect(ba.andCount(bc)).toBe(popBig(toBig(a) & toBig(c)));
      }
    }
  });

  it('ignores non-integer offsets', () => {
    const b = new Bitset(25);
    b.set(1.5);
    b.set(NaN);
    expect(b.count()).toBe(0);
    b.set(1);
    expect(b.has(0.5)).toBe(false);
    expect(b.has(1.5)).toBe(false);
    expect(b.has(1)).toBe(true);
    expect(b.count()).toBe(1);
  });

  it('andCount across different sizes counts only shared offsets', () => {
    const small = Bitset.fromValues([1, 2, 25], 0, 26);
    const big = Bitset.fromValues([2, 25, 70], 0, 100);
    expect(small.andCount(big)).toBe(2);
    expect(big.andCount(small)).toBe(2);
  });
});

/** Reference tier counts with a plain `Set`, mirroring the era-eligibility rule of `everWon`. */
function referenceCombined(name: string, ticket: number[][]) {
  const ds = fixtureDataset(loadFixture(name));
  const rules = ds.rules;
  const nPools = 1 + rules.bonusPools.length;
  const byOutcome: Record<string, number>[] = Array.from({ length: rules.drawsPerEvent }, () => ({}));
  const combined: Record<string, number> = {};
  let eligible = 0;
  let skipped = 0;
  const sets = ticket.map((p) => new Set(p));
  for (let i = 0; i < ds.n; i++) {
    const e = ds.eraIdx[i]!;
    let ok = true;
    for (let p = 0; p < nPools; p++) for (const v of ticket[p] ?? []) if (v > poolMaxAt(ds, e, p) || v < poolDef(rules, p).min) ok = false;
    if (!ok) {
      skipped++;
      continue;
    }
    eligible++;
    for (let o = 0; o < rules.drawsPerEvent; o++) {
      let main = 0;
      let bonus = 0;
      for (let p = 0; p < nPools; p++) {
        let h = 0;
        for (const v of outcomeValues(ds, i, o, p)) if (sets[p]?.has(v)) h++;
        if (p === 0) main = h;
        else bonus += h;
      }
      const key = `${main}+${bonus}`;
      byOutcome[o]![key] = (byOutcome[o]![key] ?? 0) + 1;
      combined[key] = (combined[key] ?? 0) + 1;
    }
  }
  return { ds, byOutcome, combined, eligible, skipped };
}

describe('everWon via Bitset equals a Set reference', () => {
  const cases: [string, string, (ds: ReturnType<typeof fixtureDataset>) => number[][]][] = [
    // sparse single pool 6/60: ticket from the most recent draw plus filler
    ['br-mega-sena', 'br-mega-sena', (ds) => [[...outcomeValues(ds, ds.n - 1, 0, 0)].slice(0, 4).concat([1, 60])]],
    // high-density 15/25: a 15-number ticket spanning the pool
    ['br-lotofacil', 'br-lotofacil', () => [Array.from({ length: 15 }, (_, i) => 1 + i + (i > 7 ? 10 : 0))]],
    // zero-indexed 00-99 pool: a wide 50-number ticket
    ['br-lotomania', 'br-lotomania', () => [Array.from({ length: 50 }, (_, i) => i * 2)]],
    // main pool plus bonus pool, active era
    ['us-powerball (active era)', 'us-powerball', (ds) => [[...outcomeValues(ds, ds.n - 1, 0, 0)], [...outcomeValues(ds, ds.n - 1, 0, 1)]]],
    // pre-shrink historical matrix era: bonus > 26 (requires poolCapacity, not activePoolSize)
    ['us-powerball (pre-shrink bonus > 26)', 'us-powerball', () => [[3, 16, 18, 20, 37], [30]]],
  ];
  for (const [label, name, mk] of cases) {
    it(label, () => {
      const ds = fixtureDataset(loadFixture(name));
      const ticket = mk(ds);
      const ref = referenceCombined(name, ticket);
      const got = everWon(ds, { ticket: { pools: ticket } });
      expect(got.eligibleDraws).toBe(ref.eligible);
      expect(got.skippedByEra).toBe(ref.skipped);
      expect(got.byOutcome).toEqual(ref.byOutcome);
      expect(got.combined).toEqual(ref.combined);
      expect(ref.eligible).toBeGreaterThan(0);
      if (label.includes('pre-shrink')) {
        expect(got.skippedByEra).toBeGreaterThan(0);
        expect(got.combined['5+1']).toBeGreaterThanOrEqual(1);
      }
    });
  }
});
