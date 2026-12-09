from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from PyQt6.QtGui import QTextDocument

from vehicle_gui.specification.SpecResources import SpecResources
from vehicle_gui.verification.RunInputs import RunInputs


class CurrentInputs(QObject):
    """
    The inputs a verification started now would use: the text in the editor,
    saved or not, and the resources chosen. Announces when they change, a
    moment after typing stops.
    """

    changed = pyqtSignal(RunInputs)

    DELAY = 300  # milliseconds

    def __init__(self, document: QTextDocument, resources: SpecResources, parent: QObject | None = None):
        super().__init__(parent)
        self._document = document
        self._resources = resources
        self._last = self.current()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(self.DELAY)
        self._timer.timeout.connect(self._check)
        document.contentsChanged.connect(self._timer.start)
        resources.changed.connect(self._check)

    def current(self) -> RunInputs:
        return RunInputs.of(self._document.toPlainText(), self._resources.choices())

    def _check(self) -> None:
        self._timer.stop()
        inputs = self.current()
        if inputs != self._last:
            self._last = inputs
            self.changed.emit(inputs)
