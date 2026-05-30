
from PyQt6.QtCore import pyqtSignal, Qt, QTimer, pyqtSlot

_SPINNER_FRAMES = ["|", "/", "-", "\\"]

class QuerySpinner:

    def __init__(self, parent=None):
        super(parent)
        self._query_spinner_timer = QTimer(self)
        self._query_spinner_timer.setInterval(120)
        self._query_spinner_timer.timeout.connect(self._advance_query_spinner)
        self.query_spinner_index: int = 0