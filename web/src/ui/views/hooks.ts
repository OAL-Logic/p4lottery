import { useEffect, useState } from 'react';
import type { OddsRow } from '../../engine/odds';
import { useGame } from '../GameContext';

/** Exact odds table from the worker (BigInt-safe strings). */
export function useOdds(): OddsRow[] | null {
  const { rpc, workerRev } = useGame();
  const [rows, setRows] = useState<OddsRow[] | null>(null);
  useEffect(() => {
    if (!rpc || !workerRev) return;
    let alive = true;
    rpc
      .call('ODDS', {})
      .promise.then((r) => alive && setRows(r))
      .catch(() => undefined);
    return () => {
      alive = false;
    };
  }, [rpc, workerRev]);
  return rows;
}
