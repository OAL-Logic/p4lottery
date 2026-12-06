import { describe, test, expect } from 'bun:test';
import {
  MUON_SHOCKWAVE_DURATION_S,
  buildSimulatedMuonStrike,
  formatMuonStrikeBanner,
  getGameTicketRules,
  muonStrikeOrigin,
  parseMuonStrikeFromSuggestResponse,
  stepMuonShockwave,
} from '../muon-strike';

describe('buildSimulatedMuonStrike (AC 2.4.5)', () => {
  test('never generates out-of-range ball 0 even on 4^4, 8^8, or 16^16', () => {
    const base = [4, 8, 15, 16, 23, 42];
    // Test every index x bit position (0..5)
    for (let idx = 0; idx < base.length; idx++) {
      for (let bit = 0; bit <= 5; bit++) {
        let step = 0;
        const rng = () => (step++ === 0 ? idx / base.length : bit / 6);
        const strike = buildSimulatedMuonStrike('br/mega-sena', rng, '2026-12-05T00:00:00Z', base);

        expect(strike.mutatedTicket).toHaveLength(6);
        expect(new Set(strike.mutatedTicket).size).toBe(6);
        expect(strike.mutatedTicket.every((n) => n >= 1 && n <= 60)).toBe(true);
        expect(strike.mutatedTicket[strike.mutatedIndex]).toBe(strike.mutatedValue);
        expect(strike.originalValue).toBe(base[idx]);
        expect(strike.bitFlipValue).toBe(1 << bit);
      }
    }
  });

  test('respects active game rules across sparse, dense, bonus, and zero-indexed archetypes', () => {
    const cases = [
      { game: 'br/mega-sena', pick: 6, lo: 1, hi: 60 },
      { game: 'br/lotofacil', pick: 15, lo: 1, hi: 25 },
      { game: 'us/powerball', pick: 5, lo: 1, hi: 69 },
      { game: 'br/lotomania', pick: 50, lo: 0, hi: 99 },
    ];
    for (const c of cases) {
      const strike = buildSimulatedMuonStrike(c.game, () => 0.25, '2026-12-05T00:00:00Z');
      expect(strike.originalTicket).toHaveLength(c.pick);
      expect(strike.mutatedTicket).toHaveLength(c.pick);
      expect(new Set(strike.mutatedTicket).size).toBe(c.pick);
      expect(strike.mutatedTicket.every((n) => n >= c.lo && n <= c.hi)).toBe(true);
      expect(strike.mutatedTicket[strike.mutatedIndex]).toBe(strike.mutatedValue);
    }
  });

  test('S4-f: reports no strike when the ticket fills the whole pool (15-of-15)', () => {
    const rules = { pickCount: 15, lo: 1, hi: 15 };
    const base = Array.from({ length: 15 }, (_, i) => i + 1);
    for (const r of [0, 0.25, 0.5, 0.99]) {
      const strike = buildSimulatedMuonStrike(rules, () => r, '2026-12-05T00:00:00Z', base);
      expect(strike.originalTicket).toEqual(base);
      expect(strike.mutatedTicket).toEqual(base);
      expect(strike.bitFlipValue).toBe(0);
      expect(strike.mutatedValue).toBe(strike.originalValue);
      expect(strike.mutatedIndex).toBe(base.indexOf(strike.originalValue!));
    }
  });

  test('S4-f: out-of-range base values do not count toward a full pool', () => {
    const rules = { pickCount: 15, lo: 1, hi: 15 };
    const base = Array.from({ length: 15 }, (_, i) => i); // 0..14, so 15 is still free
    const strike = buildSimulatedMuonStrike(rules, () => 0, '2026-12-05T00:00:00Z', base);
    expect(strike.bitFlipValue).toBeGreaterThan(0);
    expect(strike.mutatedValue).toBeGreaterThanOrEqual(1);
    expect(strike.mutatedValue).toBeLessThanOrEqual(15);
    expect(strike.mutatedTicket[strike.mutatedIndex]).toBe(strike.mutatedValue);
  });

  test('accepts explicit rules instead of a slug for a non-full pool', () => {
    const rules = { pickCount: 15, lo: 1, hi: 25 };
    const strike = buildSimulatedMuonStrike(rules, () => 0.25, '2026-12-05T00:00:00Z');
    expect(strike.mutatedTicket).toHaveLength(15);
    expect(new Set(strike.mutatedTicket).size).toBe(15);
    expect(strike.mutatedTicket.every((n) => n >= 1 && n <= 25)).toBe(true);
    expect(strike.bitFlipValue).toBeGreaterThan(0);
  });
});

describe('getGameTicketRules (S4-e)', () => {
  test('resolves the registry slug eu/euro-millions to its exact rules', () => {
    expect(getGameTicketRules('eu/euro-millions')).toEqual({ pickCount: 5, lo: 1, hi: 50 });
  });

  test('treats the old eu/euromillions key as unknown and falls back to default rules', () => {
    expect(getGameTicketRules('eu/euromillions')).toEqual(getGameTicketRules('xx/unknown'));
    expect(getGameTicketRules('eu/euromillions')).not.toEqual({ pickCount: 5, lo: 1, hi: 50 });
  });
});

describe('parseMuonStrikeFromSuggestResponse (AC 2.4.4)', () => {
  test('reads structured _last_muon_strike payload emitted by Python engine', () => {
    const apiResponse = {
      tickets: [[10, 14, 20, 30, 40, 50]],
      confidence: 0.72,
      metadata: {
        muon_strike: true,
        cosmic_ray_detected: true,
        original_ticket: [10, 20, 30, 40, 50, 42],
        _last_muon_strike: {
          original_ticket: [10, 20, 30, 40, 42, 50],
          mutated_ticket: [10, 14, 20, 30, 40, 50],
          original_index: 4,
          mutated_index: 1,
          original_value: 42,
          mutated_value: 14,
          bit_flip_value: 32,
          ticket_index: 0,
        },
      },
    };

    const parsed = parseMuonStrikeFromSuggestResponse(apiResponse, '2026-12-05T12:00:00Z');
    expect(parsed).not.toBeNull();
    expect(parsed!.mutatedIndex).toBe(1);
    expect(parsed!.originalValue).toBe(42);
    expect(parsed!.mutatedValue).toBe(14);
    expect(parsed!.bitFlipValue).toBe(32);
    expect(parsed!.mutatedTicket).toEqual([10, 14, 20, 30, 40, 50]);
  });

  test('falls back to multiset diff when only original_ticket is provided and sorting shifted indices', () => {
    // 42 ^ 32 = 10 moves from index 5 to index 1 after sorting
    const apiResponse = {
      tickets: [[4, 10, 15, 16, 23, 50]],
      metadata: {
        muon_strike: true,
        original_ticket: [4, 15, 16, 23, 42, 50],
      },
    };

    const parsed = parseMuonStrikeFromSuggestResponse(apiResponse, '2026-12-05T12:00:00Z');
    expect(parsed).not.toBeNull();
    expect(parsed!.originalValue).toBe(42);
    expect(parsed!.mutatedValue).toBe(10);
    expect(parsed!.mutatedIndex).toBe(1);
    expect(parsed!.bitFlipValue).toBe(42 ^ 10);
  });

  test('returns null on non-strike responses or malformed empty tickets', () => {
    expect(parseMuonStrikeFromSuggestResponse({ tickets: [[1, 2, 3, 4, 5, 6]], metadata: {} })).toBeNull();
    expect(parseMuonStrikeFromSuggestResponse({ tickets: [], metadata: { muon_strike: true } })).toBeNull();
    expect(parseMuonStrikeFromSuggestResponse(null)).toBeNull();
  });
});

describe('formatMuonStrikeBanner (AC 2.4.3)', () => {
  test('formats exact AC 2.4.3 monospaced alert text with VAL ^ Y', () => {
    const banner = formatMuonStrikeBanner({
      originalTicket: [4, 8, 15, 16, 23, 42],
      mutatedTicket: [4, 8, 10, 15, 16, 23],
      mutatedIndex: 2,
      bitFlipValue: 32,
      originalValue: 42,
      mutatedValue: 10,
      timestamp: '2026-12-05T12:00:00Z',
    });

    expect(banner.headline).toBe('⚡ COSMIC RAY DETECTED: SINGLE-EVENT UPSET (BIT FLIP)');
    expect(banner.detail).toBe('MUTATED TICKET AT INDEX 2 [42 ^ 32]');
    expect(banner.fullText).toBe(
      '⚡ COSMIC RAY DETECTED: SINGLE-EVENT UPSET (BIT FLIP) MUTATED TICKET AT INDEX 2 [42 ^ 32]',
    );
  });
});

describe('muonStrikeOrigin and stepMuonShockwave (AC 2.4.2)', () => {
  test('distributes origins across sphere radius 7 instead of collapsing to South Pole', () => {
    const origins = [0, 1, 2, 3, 4, 5].map((i) => muonStrikeOrigin(i, i * 10 + 1, 100000, 7.0));
    for (const [x, y, z] of origins) {
      expect(Number.isFinite(x) && Number.isFinite(y) && Number.isFinite(z)).toBe(true);
      const radius = Math.hypot(x, y, z);
      expect(radius).toBeCloseTo(7.0, 5);
    }
    const zValues = origins.map((o) => o[2]);
    const zSpread = Math.max(...zValues) - Math.min(...zValues);
    expect(zSpread).toBeGreaterThan(4.0);
  });

  test('guards zero particleCount and negative mutatedIndex without NaN', () => {
    const zeroOrigin = muonStrikeOrigin(0, 10, 0);
    expect(zeroOrigin.every(Number.isFinite)).toBe(true);
    const negOrigin = muonStrikeOrigin(-3, -12, 100000);
    expect(negOrigin.every(Number.isFinite)).toBe(true);
  });

  test('steps shockwave timer cleanly with clamped delta and ends after 1.5s', () => {
    expect(stepMuonShockwave(0, 0.016)).toBe(0);
    let t = 0.001;
    // Giant tab-switch delta clamps to 0.1s
    t = stepMuonShockwave(t, 5.0);
    expect(t).toBeCloseTo(0.101, 5);
    // NaN or undefined delta does not poison timer
    t = stepMuonShockwave(t, Number.NaN);
    expect(t).toBeCloseTo(0.101, 5);
    // Advancing past 1.5s resets to 0
    for (let i = 0; i < 20; i++) {
      t = stepMuonShockwave(t, 0.1);
    }
    expect(t).toBe(0);
    expect(MUON_SHOCKWAVE_DURATION_S).toBe(1.5);
  });
});
