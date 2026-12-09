import json
import os
from pathlib import Path
from typing import Callable

import pytest
from lsprotocol import types

from vehicle_gui.language_server.errors import user_error
from vehicle_gui.language_server.messages import MessageReader
from vehicle_gui.language_server.tokens import SemanticToken, decode_tokens

FIXTURES = Path(__file__).parent / "fixtures"


def _frame(message: dict) -> bytes:
    body = json.dumps(message).encode()
    return b"Content-Length: %d\r\n\r\n" % len(body) + body


# Framing


def test_reads_messages_split_across_reads() -> None:
    data = _frame({"id": 1}) + _frame({"id": 2})
    reader = MessageReader()
    bodies = reader.feed(data[:10]) + reader.feed(data[10:30]) + reader.feed(data[30:])
    assert [json.loads(body) for body in bodies] == [{"id": 1}, {"id": 2}]


def test_reads_headers_in_any_case_and_order() -> None:
    body = b'{"id": 3}'
    data = b"Content-Type: application/vscode-jsonrpc\r\ncontent-length: %d\r\n\r\n" % len(body) + body
    assert MessageReader().feed(data) == [body]


# Tokens


def test_decodes_relative_positions() -> None:
    types_ = ["type", "keyword", "comment"]
    data = [
        0, 0, 4, 1, 0,  # "type" at 0:0
        0, 5, 5, 0, 0,  # "Image" at 0:5, relative to the previous token
        2, 2, 10, 2, 0,  # a comment at 2:2, columns restart on a new line
    ]
    assert decode_tokens(data, types_) == [
        SemanticToken(0, 0, 4, "keyword"),
        SemanticToken(0, 5, 5, "type"),
        SemanticToken(2, 2, 10, "comment"),
    ]


# Errors


def _diagnostic(message: str, start: tuple[int, int], end: tuple[int, int]) -> types.Diagnostic:
    return types.Diagnostic(
        message=message,
        range=types.Range(
            start=types.Position(line=start[0], character=start[1]),
            end=types.Position(line=end[0], character=end[1]),
        ),
    )


def test_splits_problem_and_fix_and_converts_the_range() -> None:
    error = user_error(_diagnostic(
        "Error in file 'spec.vcl' at Line 4, Columns 1-4: the name 'foo' is not in scope.\nFix: did you mean 'fooo'?",
        start=(3, 0), end=(3, 3),
    ))
    assert error.problem == "the name 'foo' is not in scope."
    assert error.fix == "did you mean 'fooo'?"
    p = error.provenance
    assert (p.lineno, p.col_offset, p.end_lineno, p.end_col_offset) == (4, 1, 4, 4)


def test_an_error_without_a_location_has_no_provenance() -> None:
    error = user_error(_diagnostic("Error: syntax error at line 13, column 17 before `;'", (0, 0), (0, 0)))
    assert error.provenance is None
    assert error.problem == "syntax error at line 13, column 17 before `;'"
    assert error.fix is None


# With the real server


@pytest.fixture(scope="module")
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _wait_until(app, condition: Callable[[], bool], timeout: float = 20.0) -> bool:
    from PyQt6.QtCore import QDeadlineTimer, QEventLoop
    deadline = QDeadlineTimer(int(timeout * 1000))
    while not condition() and not deadline.hasExpired():
        app.processEvents(QEventLoop.ProcessEventsFlag.AllEvents, 50)
    return condition()


def test_errors_and_tokens_follow_the_text(app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from PyQt6.QtGui import QTextDocument

    from vehicle_gui.language_server.LanguageClient import LanguageClient
    from vehicle_gui.project.SpecProject import SpecProject
    from vehicle_gui.specification.ServerDocument import ServerDocument
    from vehicle_gui.specification.SpecificationModel import SpecificationModel

    monkeypatch.setattr(SpecProject.__init__, "__defaults__", (tmp_path / "specs",))
    spec = tmp_path / "acasXu.vcl"
    spec.write_text((FIXTURES / "acasXu.vcl").read_text())

    model = SpecificationModel()
    document = QTextDocument(spec.read_text())
    model.set_specification_path(spec)
    client = LanguageClient()
    server_document = ServerDocument(client, document, model)
    tokens: list[list[SemanticToken]] = []
    server_document.tokens_changed.connect(tokens.append)
    errors_seen: list[list] = []
    model.signals.errors_changed.connect(errors_seen.append)
    client.start()
    try:
        assert _wait_until(app, lambda: bool(tokens) and bool(errors_seen))
        assert model.errors == []
        assert any(token.type == "type" for token in tokens[-1])

        # An edit that isn't saved: the server checks the text, not the file.
        document.setPlainText(document.toPlainText() + "\nfoo : Nat\nfoo = True\n")
        assert _wait_until(app, lambda: bool(model.errors))
        [error] = model.errors
        assert "does not have the expected type" in error.problem
        assert error.provenance.lineno == document.blockCount() - 1
    finally:
        client.stop()
