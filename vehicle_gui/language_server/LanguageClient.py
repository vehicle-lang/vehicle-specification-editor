import os
import sys
from concurrent.futures import Future
from typing import Callable, Optional

from lsprotocol import types
from pygls.lsp.client import LanguageClient as PyglsClient
from PyQt6.QtCore import QObject, pyqtSignal

from vehicle_gui.language_server.ServerProcess import ServerProcess
from vehicle_gui.language_server.tokens import SemanticToken, decode_tokens

_SERVER_COMMAND = [sys.executable, "-m", "vehicle_lang", "lsp"]


class LanguageClient(QObject):
    """
    Vehicle's language server, run as a child process so that checking a
    specification never holds up the window. Starts it and introduces this
    client to it, passes documents to it, and passes on what it finds.

    Documents sent before the server is ready are ignored: whoever owns a
    document opens it when `ready` is emitted, which happens again if the
    server has to be restarted.
    """

    ready = pyqtSignal()
    diagnostics_published = pyqtSignal(str, object, list)  # uri, version or None, list[types.Diagnostic]
    unavailable = pyqtSignal(str)  # Why the server can't be used.

    # How many times the server is restarted if it stops unexpectedly.
    MAX_RESTARTS = 3

    def __init__(self, command: Optional[list[str]] = None, parent: QObject | None = None):
        super().__init__(parent)
        self._command = command or _SERVER_COMMAND
        self._client: Optional[PyglsClient] = None
        self._process: Optional[ServerProcess] = None
        self._token_types: list[str] = []
        self._is_ready = False
        self._stopping = False
        self._restarts = 0

    @property
    def is_ready(self) -> bool:
        return self._is_ready

    def start(self) -> None:
        client = PyglsClient("vehicle-gui", "1")

        @client.feature(types.TEXT_DOCUMENT_PUBLISH_DIAGNOSTICS)
        def on_diagnostics(params: types.PublishDiagnosticsParams) -> None:
            self._on_diagnostics(params)

        @client.feature(types.WINDOW_LOG_MESSAGE)
        def on_log_message(_params: types.LogMessageParams) -> None:
            pass  # The server's own log, which isn't for users.

        process = ServerProcess(self._command, client.protocol, self)
        process.finished.connect(self._on_finished)
        self._client, self._process = client, process
        process.start()
        client.initialize(_initialize_params(), callback=self._on_initialized)

    def stop(self) -> None:
        self._stopping = True
        self._is_ready = False
        if self._client is not None and self._process is not None:
            self._client.exit(None)
            self._process.stop()

    # Documents

    def open(self, uri: str, version: int, text: str) -> None:
        if self._client is not None and self._is_ready:
            self._client.text_document_did_open(types.DidOpenTextDocumentParams(
                text_document=types.TextDocumentItem(uri=uri, language_id="vehicle", version=version, text=text),
            ))

    def change(self, uri: str, version: int, text: str) -> None:
        if self._client is not None and self._is_ready:
            # The server takes the whole text each time.
            self._client.text_document_did_change(types.DidChangeTextDocumentParams(
                text_document=types.VersionedTextDocumentIdentifier(uri=uri, version=version),
                content_changes=[types.TextDocumentContentChangeWholeDocument(text=text)],
            ))

    def close(self, uri: str) -> None:
        if self._client is not None and self._is_ready:
            self._client.text_document_did_close(types.DidCloseTextDocumentParams(
                text_document=types.TextDocumentIdentifier(uri=uri),
            ))

    def semantic_tokens(self, uri: str, on_tokens: Callable[[Optional[list[SemanticToken]]], None]) -> None:
        """
        Asks how to colour the document's text. `on_tokens` gets the answer,
        or None if the server couldn't give one.
        """
        if self._client is None or not self._is_ready:
            return

        def on_done(done: Future[Optional[types.SemanticTokens]]) -> None:
            result = done.result() if done.exception() is None else None
            on_tokens(decode_tokens(result.data, self._token_types) if result is not None else None)

        # Not the request's `callback`: that raises if the server answers with an error.
        self._client.text_document_semantic_tokens_full(
            types.SemanticTokensParams(text_document=types.TextDocumentIdentifier(uri=uri)),
        ).add_done_callback(on_done)

    # The server

    def _on_initialized(self, result: types.InitializeResult) -> None:
        provider = result.capabilities.semantic_tokens_provider
        self._token_types = list(provider.legend.token_types) if provider is not None else []
        assert self._client is not None
        self._client.initialized(types.InitializedParams())
        self._is_ready = True
        self.ready.emit()

    def _on_diagnostics(self, params: types.PublishDiagnosticsParams) -> None:
        self.diagnostics_published.emit(params.uri, params.version, list(params.diagnostics))

    def _on_finished(self) -> None:
        self._is_ready = False
        if self._stopping:
            return
        if self._process is not None:
            self._process.deleteLater()
        self._client = self._process = None
        if self._restarts < self.MAX_RESTARTS:
            self._restarts += 1
            self.start()
        else:
            self.unavailable.emit("Vehicle's language server keeps stopping, so errors aren't shown as you type.")


def _initialize_params() -> types.InitializeParams:
    return types.InitializeParams(
        process_id=os.getpid(),
        root_uri=None,
        capabilities=types.ClientCapabilities(
            text_document=types.TextDocumentClientCapabilities(
                publish_diagnostics=types.PublishDiagnosticsClientCapabilities(version_support=True),
                semantic_tokens=types.SemanticTokensClientCapabilities(
                    requests=types.ClientSemanticTokensRequestOptions(full=True),
                    token_types=[],
                    token_modifiers=[],
                    formats=[types.TokenFormat.Relative],
                ),
            ),
        ),
    )
