import json
import logging

from PyQt6.QtCore import QObject, QProcess, pyqtSignal
from pygls.protocol import JsonRPCProtocol

from vehicle_gui.language_server.messages import MessageReader

_logger = logging.getLogger(__name__)


class ServerProcess(QObject):
    """
    Runs a language server as a child process, and carries a pygls
    protocol's messages to and from it over the process's standard input and
    output. Qt tells it when the server has written something, so nothing
    waits for the server and no thread or asyncio loop is needed.
    """

    finished = pyqtSignal()  # The process stopped, or never started.

    def __init__(self, command: list[str], protocol: JsonRPCProtocol, parent: QObject | None = None):
        super().__init__(parent)
        self._protocol = protocol
        self._reader = MessageReader()

        self._process = QProcess(self)
        self._process.setProgram(command[0])
        self._process.setArguments(command[1:])
        self._process.setStandardErrorFile(QProcess.nullDevice())
        self._process.readyReadStandardOutput.connect(self._read)
        self._process.finished.connect(lambda _code, _status: self.finished.emit())
        self._process.errorOccurred.connect(self._on_error)
        protocol.set_writer(self)

    def start(self) -> None:
        self._process.start()

    def stop(self, timeout_ms: int = 1000) -> None:
        """Stops the process, waiting up to `timeout_ms` for it to exit by itself first."""
        if self._process.state() == QProcess.ProcessState.NotRunning:
            return
        self._process.closeWriteChannel()
        if not self._process.waitForFinished(timeout_ms):
            self._process.kill()
            self._process.waitForFinished(timeout_ms)

    # The writer that pygls sends messages with.

    def write(self, data: bytes) -> None:
        if self._process.state() != QProcess.ProcessState.NotRunning:
            self._process.write(data)

    def close(self) -> None:
        self._process.closeWriteChannel()

    # Messages from the server

    def _read(self) -> None:
        for body in self._reader.feed(bytes(self._process.readAllStandardOutput())):
            try:
                self._protocol.handle_message(json.loads(body, object_hook=self._protocol.structure_message))
            except Exception:
                _logger.exception("Couldn't handle a message from the language server")

    def _on_error(self, error: QProcess.ProcessError) -> None:
        if error == QProcess.ProcessError.FailedToStart:
            self.finished.emit()
