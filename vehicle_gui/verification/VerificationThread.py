import asyncio
import threading
from typing import Any

from PyQt6.QtCore import QThread, pyqtSignal
from vehicle_lang.verification import verify_async


class VerificationThread(QThread):
    """
    Runs `verify_async` on an asyncio event loop of its own, so that the GUI
    thread never blocks on compilation or the solver. Events are emitted as
    signals, which Qt queues onto the GUI thread.
    """

    progress = pyqtSignal(object)  # ProgressEvent
    failed = pyqtSignal(object)   # Exception raised before or during verification

    def __init__(self, **verify_kwargs: Any):
        super().__init__()
        self._verify_kwargs = verify_kwargs
        self._lock = threading.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._task: asyncio.Task | None = None
        self._cancel_requested = False

    def run(self) -> None:
        try:
            asyncio.run(self._verify())
        except asyncio.CancelledError:
            pass

    async def _verify(self) -> None:
        with self._lock:
            if self._cancel_requested:
                return
            self._loop = asyncio.get_running_loop()
            self._task = asyncio.current_task()
        try:
            async for event in verify_async(**self._verify_kwargs):
                self.progress.emit(event)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            self.failed.emit(e)
        finally:
            with self._lock:
                self._loop = None
                self._task = None

    def cancel(self) -> None:
        """Stop verifying, killing the solver if it is running. Thread-safe."""
        with self._lock:
            self._cancel_requested = True
            if self._loop is not None and self._task is not None:
                self._loop.call_soon_threadsafe(self._task.cancel)
