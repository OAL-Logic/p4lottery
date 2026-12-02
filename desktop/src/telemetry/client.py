import asyncio
import json
from PySide6.QtCore import QThread, Signal, QObject

# `websockets` is an optional extra (`lottery-engine[desktop]`). Import it here, on
# the thread that imports this module, and not inside `run()`. PySide6 hooks every
# import, and an import from a QThread can corrupt the heap while the main thread
# works with Qt. A missing package must not stop the main window from importing this
# class, so keep None and report the problem when the thread starts.
try:
    import websockets
except ImportError:  # pragma: no cover - depends on the installed extras
    websockets = None

class TelemetryClient(QThread):
    """
    WebSocket client for the Desktop Client.
    Subscribes to the Go Gateway telemetry stream and emits PySide6 signals.
    """
    new_log = Signal(str, str) # message, level

    def __init__(self, url: str = "ws://127.0.0.1:8080/telemetry"):
        super().__init__()
        self.url = url
        self._stop_event = asyncio.Event()

    def stop(self):
        self._stop_event.set()

    def run(self):
        asyncio.run(self._listen())

    async def _listen(self):
        if websockets is None:
            self.new_log.emit(
                "Telemetry disabled: install the 'websockets' package (pip install 'lottery-engine[desktop]').",
                "ERROR",
            )
            return

        while not self._stop_event.is_set():
            try:
                async with websockets.connect(self.url) as websocket:
                    self.new_log.emit("Connected to Telemetry Hub.", "SUCCESS")
                    while not self._stop_event.is_set():
                        try:
                            # Use wait_for to check stop_event periodically
                            message = await asyncio.wait_for(websocket.recv(), timeout=1.0)
                            data = json.loads(message)
                            self.new_log.emit(data.get("message", ""), data.get("level", "INFO"))
                        except asyncio.TimeoutError:
                            continue
                        except websockets.ConnectionClosed:
                            self.new_log.emit("Connection to Telemetry Hub lost. Retrying...", "WARN")
                            break
            except Exception as e:
                self.new_log.emit(f"Telemetry Hub unreachable: {str(e)}. Retrying in 5s...", "ERROR")
                await self._sleep_unless_stopped(5.0)

    async def _sleep_unless_stopped(self, seconds: float) -> None:
        """Wait up to `seconds`, but return at once when `stop()` is called.

        A plain `asyncio.sleep(5)` kept the thread alive for up to 5 seconds
        after `stop()`. The window waits for the thread when it closes, and Qt
        aborts the process when it destroys a thread that still runs.
        """
        waited = 0.0
        while waited < seconds and not self._stop_event.is_set():
            await asyncio.sleep(0.1)
            waited += 0.1
