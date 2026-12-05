/**
 * Dynamically sized bitset for one number pool.
 *
 * Bit `i` is the 0-based offset `value - pool.min`. A pool that starts at 1 (Mega-Sena 1-60) and a pool
 * that starts at 0 (Lotomania 00-99) use the same code: the caller passes `min`, never a fixed base.
 * Offsets that are not integers in `[0, size)` are ignored by every method, so a value outside the pool cannot corrupt a
 * neighbouring bit.
 */
export class Bitset {
  readonly words: Uint32Array;
  constructor(readonly size: number) {
    this.words = new Uint32Array(Math.ceil(size / 32));
  }
  static fromValues(values: ArrayLike<number>, min: number, size: number): Bitset {
    const b = new Bitset(size);
    b.setValues(values, min);
    return b;
  }
  /** Set the bit for every integer value whose offset `value - min` is inside the pool. */
  setValues(values: ArrayLike<number>, min: number): void {
    for (let i = 0; i < values.length; i++) {
      this.set(values[i]! - min);
    }
  }
  /** Reset every bit. Lets a hot loop reuse one scratch mask. */
  clear(): void {
    this.words.fill(0);
  }
  private inRange(i: number): boolean {
    return (i | 0) === i && i >= 0 && i < this.size;
  }
  set(i: number): void {
    if (this.inRange(i)) this.words[i >>> 5]! |= 1 << (i & 31);
  }
  has(i: number): boolean {
    return this.inRange(i) && (this.words[i >>> 5]! & (1 << (i & 31))) !== 0;
  }
  /** Membership of a pool value: tests offset `value - min`. */
  hasValue(value: number, min: number): boolean {
    return this.has(value - min);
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
