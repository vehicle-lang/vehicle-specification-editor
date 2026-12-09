"""
Development aids. Set VEHICLE_GUI_WATCHDOG=1 to print every thread's Python
stack whenever the GUI's event loop stops responding, to find what is
freezing the window.
"""

import faulthandler
import sys
import time

from PyQt6.QtCore import QObject, QTimer


class StallWatchdog(QObject):
    """
    Notices when the GUI thread stops processing events for longer than
    `threshold` seconds, and prints what every thread is doing, every
    `threshold` seconds until it recovers.

    The stacks are printed by `faulthandler` from a thread of its own that
    doesn't need Python's global interpreter lock, so they are printed even
    if native code is holding it.
    """

    def __init__(self, threshold: float = 2.0, parent: QObject | None = None):
        super().__init__(parent)
        self._threshold = threshold
        self._last_beat = time.monotonic()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._beat)
        self._timer.start(100)
        self._arm()

    def _arm(self) -> None:
        faulthandler.cancel_dump_traceback_later()
        faulthandler.dump_traceback_later(self._threshold, repeat=True, file=sys.stderr)

    def _beat(self) -> None:
        now = time.monotonic()
        stalled = now - self._last_beat
        if stalled > self._threshold:
            print(f"[watchdog] GUI thread recovered after {stalled:.1f}s", file=sys.stderr)
        self._last_beat = now
        self._arm()
