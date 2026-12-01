/// <reference lib="webworker" />
import { createHost } from './host';
import type { Request, Response } from './protocol';

const host = createHost((r: Response) => (self as unknown as Worker).postMessage(r));
self.onmessage = (e: MessageEvent<Request>) => host.handle(e.data);
