/**
 * SplitMix64 with 32-bit limb arithmetic (no BigInt in the hot path).
 * Seed is an integer below 2^53. Python reference: `scripts/export_web_data.py`.
 */

function mulhi32(a: number, b: number): number {
  const a0 = a & 0xffff;
  const a1 = a >>> 16;
  const b0 = b & 0xffff;
  const b1 = b >>> 16;
  const p00 = a0 * b0;
  const p01 = a0 * b1;
  const p10 = a1 * b0;
  const p11 = a1 * b1;
  const mid = (p00 >>> 16) + (p01 & 0xffff) + (p10 & 0xffff);
  return (p11 + Math.floor(p01 / 65536) + Math.floor(p10 / 65536) + (mid >>> 16)) >>> 0;
}

export class SplitMix64 {
  private hi: number;
  private lo: number;
  /** Last output limbs. */
  outHi = 0;
  outLo = 0;

  constructor(seed: number) {
    this.hi = Math.floor(seed / 4294967296) >>> 0;
    this.lo = seed >>> 0;
  }

  /** Advance and store the 64-bit output in `outHi`/`outLo`. */
  step(): void {
    // state += 0x9E3779B97F4A7C15
    const lo = (this.lo + 0x7f4a7c15) >>> 0;
    const carry = lo < this.lo ? 1 : 0;
    this.hi = (this.hi + 0x9e3779b9 + carry) >>> 0;
    this.lo = lo;
    let zh = this.hi;
    let zl = this.lo;
    // z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9
    let sl = ((zl >>> 30) | (zh << 2)) >>> 0;
    let sh = zh >>> 30;
    zl = (zl ^ sl) >>> 0;
    zh = (zh ^ sh) >>> 0;
    let nh = (mulhi32(zl, 0x1ce4e5b9) + Math.imul(zh, 0x1ce4e5b9) + Math.imul(zl, 0xbf58476d)) >>> 0;
    let nl = Math.imul(zl, 0x1ce4e5b9) >>> 0;
    zh = nh;
    zl = nl;
    // z = (z ^ (z >> 27)) * 0x94D049BB133111EB
    sl = ((zl >>> 27) | (zh << 5)) >>> 0;
    sh = zh >>> 27;
    zl = (zl ^ sl) >>> 0;
    zh = (zh ^ sh) >>> 0;
    nh = (mulhi32(zl, 0x133111eb) + Math.imul(zh, 0x133111eb) + Math.imul(zl, 0x94d049bb)) >>> 0;
    nl = Math.imul(zl, 0x133111eb) >>> 0;
    zh = nh;
    zl = nl;
    // z ^ (z >> 31)
    sl = ((zl >>> 31) | (zh << 1)) >>> 0;
    sh = zh >>> 31;
    this.outLo = (zl ^ sl) >>> 0;
    this.outHi = (zh ^ sh) >>> 0;
  }

  /** Next 64-bit value as BigInt (tests and parity only). */
  nextBig(): bigint {
    this.step();
    return (BigInt(this.outHi) << 32n) | BigInt(this.outLo);
  }

  /** Uniform float in [0, 1): (x >> 11) * 2^-53. */
  float(): number {
    this.step();
    return (this.outHi * 2097152 + (this.outLo >>> 11)) / 9007199254740992;
  }

  /** Uniform integer in [0, bound). */
  int(bound: number): number {
    return Math.floor(this.float() * bound);
  }
}

/** Partial Fisher-Yates: k distinct items from `items` (not mutated), in draw order. */
export function sampleK(rng: SplitMix64, items: readonly number[], k: number): number[] {
  const a = items.slice();
  const n = a.length;
  const kk = Math.min(k, n);
  for (let i = 0; i < kk; i++) {
    const j = i + rng.int(n - i);
    const t = a[i]!;
    a[i] = a[j]!;
    a[j] = t;
  }
  return a.slice(0, kk);
}
