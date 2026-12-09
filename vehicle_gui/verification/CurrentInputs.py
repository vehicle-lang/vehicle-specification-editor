from PyQt6.QtCore import QFileSystemWatcher, QObject, QTimer, pyqtSignal
from PyQt6.QtGui import QTextDocument

from vehicle_gui.specification.SpecResources import SpecResources
from vehicle_gui.verification.RunInputs import RunInputs


class CurrentInputs(QObject):
    """
    The inputs a verification started now would use: the text in the editor,
    saved or not, the resources chosen, and the chosen files as they are on
    disk. Announces when they change, a moment after typing stops or a file
    is written.
    """

    changed = pyqtSignal(RunInputs)

    DELAY = 300  # milliseconds

    def __init__(self, document: QTextDocument, resources: SpecResources, parent: QObject | None = None):
        super().__init__(parent)
        self._document = document
        self._resources = resources
        self._watcher = QFileSystemWatcher(self)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(self.DELAY)
        self._timer.timeout.connect(self._check)
        document.contentsChanged.connect(self._timer.start)
        # A file being written fires several times; wait until it settles.
        self._watcher.fileChanged.connect(lambda _path: self._timer.start())
        resources.changed.connect(self._check)
        self._last = self.current()
        self._watch()

    def current(self) -> RunInputs:
        return RunInputs.of(self._document.toPlainText(), self._resources.choices())

    def _check(self) -> None:
        self._timer.stop()
        self._watch()
        inputs = self.current()
        if inputs != self._last:
            self._last = inputs
            self.changed.emit(inputs)

    def _watch(self) -> None:
        """Watches the chosen files; again each time, as a file replaced by another stops being watched."""
        choices = self._resources.choices()
        paths = {str(path) for path in [*choices.networks.values(), *choices.datasets.values()] if path.exists()}
        watched = set(self._watcher.files())
        if watched - paths:
            self._watcher.removePaths(list(watched - paths))
        if paths - watched:
            self._watcher.addPaths(list(paths - watched))
