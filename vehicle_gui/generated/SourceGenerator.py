import os
import sys
from typing import Optional

from PyQt6.QtCore import QObject, QProcess, QProcessEnvironment, pyqtSignal

from vehicle_gui.generated.SourceCache import SourceResult
from vehicle_gui.generated.SourceKey import SourceKey


class SourceGenerator(QObject):
    """
    Generates source in another process, by running the key's script (see
    `run_generator`), one at a time: asking for another stops the one being
    generated.
    """

    finished = pyqtSignal(object, object)  # SourceKey, SourceResult

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._process: Optional[QProcess] = None
        self._key: Optional[SourceKey] = None

    @property
    def generating(self) -> Optional[SourceKey]:
        """The key of the source being generated, if any."""
        return self._key

    def generate(self, key: SourceKey) -> None:
        if key == self._key:
            return
        self.stop()
        process = QProcess(self)
        process.setProcessEnvironment(_environment())
        process.finished.connect(lambda code, _status, process=process: self._on_finished(process, key, code))
        process.errorOccurred.connect(lambda error, process=process: self._on_error(process, key, error))
        self._process = process
        self._key = key
        process.start(sys.executable, key.arguments())

    def stop(self) -> None:
        process, self._process, self._key = self._process, None, None
        if process is not None:
            process.kill()
            process.waitForFinished(1000)
            process.deleteLater()

    def _on_finished(self, process: QProcess, key: SourceKey, code: int) -> None:
        if process is not self._process:
            return  # Stopped.
        output = bytes(process.readAllStandardOutput().data()).decode("utf-8")
        errors = bytes(process.readAllStandardError().data()).decode("utf-8").strip()
        self._done(key, SourceResult(source=output) if code == 0 else SourceResult(error=errors or f"It exited with {code}."))

    def _on_error(self, process: QProcess, key: SourceKey, error: QProcess.ProcessError) -> None:
        # A crash also finishes the process, and is reported then, with what it wrote.
        if process is self._process and error is QProcess.ProcessError.FailedToStart:
            self._done(key, SourceResult(error=f"Couldn't start {sys.executable}: {process.errorString()}"))

    def _done(self, key: SourceKey, result: SourceResult) -> None:
        process, self._process, self._key = self._process, None, None
        if process is not None:
            process.deleteLater()
        self.finished.emit(key, result)


def _environment() -> QProcessEnvironment:
    """This process's, so that the generator imports Vehicle and this app from the same places."""
    environment = QProcessEnvironment.systemEnvironment()
    environment.insert("PYTHONPATH", os.pathsep.join(sys.path))
    environment.insert("PYTHONIOENCODING", "utf-8")
    return environment
