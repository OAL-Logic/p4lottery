import { describe, test, expect, mock } from 'bun:test';

// zustand is not declared in package.json and its install can be incomplete in this
// checkout. Fall back to a minimal API-compatible `create` so the real store logic
// is still exercised.
try {
  await import('zustand');
} catch {
  mock.module('zustand', () => ({
    create: (init: any) => {
      let state: any;
      const listeners = new Set<() => void>();
      const setState = (p: any) => {
        const patch = typeof p === 'function' ? p(state) : p;
        state = { ...state, ...patch };
        listeners.forEach((l) => l());
      };
      const getState = () => state;
      state = init(setState, getState);
      const hook: any = (sel: any) => (sel ? sel(state) : state);
      hook.setState = setState;
      hook.getState = getState;
      hook.subscribe = (l: () => void) => (listeners.add(l), () => listeners.delete(l));
      return hook;
    },
  }));
}
const { useResonanceStore } = await import('../../stores/useResonanceStore');

describe('store muon strike slice (AC 2.4.1)', () => {
  const reset = () =>
    useResonanceStore.setState({ lastMuonStrike: null, muonStrikeCount: 0 });

  test('starts with null lastMuonStrike and 0 muonStrikeCount', () => {
    reset();
    expect(useResonanceStore.getState().lastMuonStrike).toBeNull();
    expect(useResonanceStore.getState().muonStrikeCount).toBe(0);
  });

  test('triggerMuonStrike stores strike details and increments muonStrikeCount', () => {
    reset();
    const first = {
      originalTicket: [4, 8, 15, 16, 23, 42],
      mutatedTicket: [4, 8, 15, 20, 23, 42],
      mutatedIndex: 3,
      bitFlipValue: 4,
      originalValue: 16,
      mutatedValue: 20,
      timestamp: '2026-12-05T18:00:00.000Z',
    };
    const second = {
      ...first,
      mutatedTicket: [4, 8, 14, 16, 23, 42],
      mutatedIndex: 2,
      bitFlipValue: 1,
      originalValue: 15,
      mutatedValue: 14,
      timestamp: '2026-12-05T18:00:00.000Z', // identical ms timestamp
    };

    useResonanceStore.getState().triggerMuonStrike(first);
    expect(useResonanceStore.getState().lastMuonStrike).toEqual(first);
    expect(useResonanceStore.getState().muonStrikeCount).toBe(1);

    useResonanceStore.getState().triggerMuonStrike(second);
    expect(useResonanceStore.getState().lastMuonStrike).toEqual(second);
    expect(useResonanceStore.getState().muonStrikeCount).toBe(2);
  });

  test('resetMuonStrike clears lastMuonStrike without resetting session count', () => {
    reset();
    useResonanceStore.getState().triggerMuonStrike({
      originalTicket: [1, 2, 3, 4, 5, 6],
      mutatedTicket: [1, 2, 3, 4, 5, 7],
      mutatedIndex: 5,
      bitFlipValue: 1,
      timestamp: '2026-12-05T18:00:01.000Z',
    });

    useResonanceStore.getState().resetMuonStrike();
    expect(useResonanceStore.getState().lastMuonStrike).toBeNull();
    expect(useResonanceStore.getState().muonStrikeCount).toBe(1);
  });
});
