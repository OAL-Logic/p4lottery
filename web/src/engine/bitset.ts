/** Dynamically sized bitset indexed by 0-based pool offset (`value - pool.min`). */
export class Bitset {
  readonly words: Uint32Array;
  constructor(readonly size: number) {
    this.words = new Uint32Array(Math.ceil(size / 32));
  }
  static fromValues(values: ArrayLike<number>, min: number, size: number): Bitset {
    const b = new Bitset(size);
    for (let i = 0; i < values.length; i++) {
      const off = values[i]! - min;
      if (off >= 0 && off < size) b.set(off);
    }
    return b;
  }
  set(i: number): void {
    this.words[i >>> 5]! |= 1 << (i & 31);
  }
  has(i: number): boolean {
    return (this.words[i >>> 5]! & (1 << (i & 31))) !== 0;
  }
  count(): number {
    let c = 0;
    for (let i = 0; i < this.words.length; i++) c += popcount32(this.words[i]!);
    return c;
  }
  andCount(o: Bitset): number {
    let c = 0;
    const n = Math.min(this.words.length, o.words.length);
    for (let i = 0; i < n; i++) c += popcount32(this.words[i]! & o.words[i]!);
    return c;
  }
}

export function popcount32(x: number): number {
  x = x - ((x >>> 1) & 0x55555555);
  x = (x & 0x33333333) + ((x >>> 2) & 0x33333333);
  x = (x + (x >>> 4)) & 0x0f0f0f0f;
  return Math.imul(x, 0x01010101) >>> 24;
}
