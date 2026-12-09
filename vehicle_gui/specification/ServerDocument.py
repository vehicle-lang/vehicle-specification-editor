import tempfile
from pathlib import Path
from typing import Optional

from lsprotocol import types
from PyQt6.QtCore import QObject, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QTextDocument

from vehicle_gui.language_server.errors import user_error
from vehicle_gui.language_server.LanguageClient import LanguageClient
from vehicle_gui.language_server.tokens import SemanticToken
from vehicle_gui.specification.SpecificationModel import SpecificationModel


class ServerDocument(QObject):
    """
    The specification being edited, as the language server sees it. Sends
    the server the text whenever it stops changing for a moment, and passes
    on what the server finds in it: its errors, to the model, and how to
    colour it.

    The server is asked one thing at a time. Run from Vehicle's Python
    package, it deadlocks if it checks the same file twice at once (both
    checks wait on the lock guarding the file's cache, and its Haskell
    runtime can't run one while the other waits). So once the text is sent,
    this waits for the errors in it, then asks how to colour it, and only
    then sends any newer text.
    """

    tokens_changed = pyqtSignal(list)  # list[SemanticToken]

    # How long the text must stay unchanged before it is sent, in milliseconds.
    DELAY = 250

    def __init__(
        self,
        client: LanguageClient,
        document: QTextDocument,
        model: SpecificationModel,
        parent: QObject | None = None,
    ):
        super().__init__(parent)
        self._client = client
        self._document = document
        self._model = model

        self._open_uri: Optional[str] = None  # The document the server has open.
        self._sent_text = ""
        self._version = 0
        self._busy = False  # Waiting for the server to finish with the latest version.
        self._revision = document.revision()

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(self.DELAY)
        self._timer.timeout.connect(self._sync)

        document.contentsChanged.connect(self._on_contents_changed)
        model.signals.specification_path_changed.connect(lambda _path: self._sync())
        client.ready.connect(self._on_server_ready)
        client.diagnostics_published.connect(self._on_diagnostics)
        if client.is_ready:
            self._on_server_ready()

    def _on_server_ready(self) -> None:
        # A new server has nothing open.
        self._open_uri = None
        self._busy = False
        self._sync()

    def _on_contents_changed(self) -> None:
        # Colouring the text changes its formats, not its text, and doesn't need sending.
        if self._document.revision() != self._revision:
            self._revision = self._document.revision()
            self._timer.start()

    def _sync(self) -> None:
        """Sends the server the document as it is now, unless it is busy or already has it."""
        if self._busy or not self._client.is_ready:
            return
        uri = _uri_for(self._model.get_specification_path())
        text = self._document.toPlainText()
        if uri != self._open_uri:
            if self._open_uri is not None:
                self._client.close(self._open_uri)
            self._open_uri = uri
            self._version += 1
            self._client.open(uri, self._version, text)
        elif text != self._sent_text:
            self._version += 1
            self._client.change(uri, self._version, text)
        else:
            return
        self._sent_text = text
        self._busy = True

    def _on_diagnostics(self, uri: str, version: Optional[int], diagnostics: list[types.Diagnostic]) -> None:
        if self._open_uri is None or not _same_file(uri, self._open_uri) or version != self._version:
            return
        self._model.set_errors([user_error(diagnostic) for diagnostic in diagnostics])
        self._client.semantic_tokens(self._open_uri, lambda tokens: self._on_tokens(version, tokens))

    def _on_tokens(self, version: int, tokens: Optional[list[SemanticToken]]) -> None:
        if version != self._version:
            return
        self._busy = False
        if tokens is not None:
            self.tokens_changed.emit(tokens)
        self._sync()


def _uri_for(path: Optional[Path]) -> str:
    """
    The document's URI. An untitled specification is given a file in a
    temporary folder that exists, because type-checking writes a cache
    beside the file it checks.
    """
    if path is None:
        folder = Path(tempfile.gettempdir()) / "vehicle-gui" / "untitled"
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "Untitled.vcl"
    return path.resolve().as_uri()


def _same_file(uri: str, other: str) -> bool:
    """Whether two URIs name the same file; the server may encode a URI differently from how it was sent."""
    return QUrl(uri).toLocalFile() == QUrl(other).toLocalFile()
