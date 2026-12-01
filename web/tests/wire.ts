import type { DrawRecord } from '../src/contracts';
export { packDraws } from '../src/contracts';
import { wireToRecords, type DrawWireV1 } from '../src/storage/importers';

export const wireToRecordsCompat = (w: unknown) => wireToRecords(w as DrawWireV1[]) as DrawRecord[];
