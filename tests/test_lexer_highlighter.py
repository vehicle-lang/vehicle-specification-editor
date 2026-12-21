import os

import pytest

from vehicle_gui.itp.ItpTarget import ITP_TARGETS


@pytest.fixture(scope="module", autouse=True)
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _kinds(view, line: int) -> dict[str, str]:
    """Each coloured piece of the line, and its colour."""
    block = view.document().findBlockByNumber(line)
    return {
        block.text()[r.start:r.start + r.length]: r.format.foreground().color().name()
        for r in block.layout().formats()
    }


def test_tokens_are_coloured_on_the_lines_they_are_on() -> None:
    from vehicle_gui.generated.CodeView import CodeView
    from vehicle_gui.theme.Colors import Colors

    view = CodeView("python")
    view.show_source("\n\n# A comment\ndef f():\n    return 'x'\n")  # Leading blank lines aren't dropped.
    assert _kinds(view, 2) == {"# A comment": Colors.CODE_COMMENT.lower()}
    assert _kinds(view, 3)["def"] == Colors.CODE_KEYWORD.lower()
    assert _kinds(view, 4)["'x'"] == Colors.CODE_STRING.lower()


def test_a_comment_spanning_lines_is_coloured_on_each() -> None:
    from vehicle_gui.generated.CodeView import CodeView
    from vehicle_gui.theme.Colors import Colors

    view = CodeView("rocq")
    view.show_source("(* one\n   two *)\nDefinition x := 1.\n")
    assert set(_kinds(view, 1).values()) == {Colors.CODE_COMMENT.lower()}
    assert _kinds(view, 2)["Definition"] == Colors.CODE_KEYWORD.lower()

    view.set_language(None)
    assert _kinds(view, 2) == {}


def test_every_targets_language_has_a_lexer() -> None:
    from pygments.lexers import get_lexer_by_name

    for target in ITP_TARGETS:
        get_lexer_by_name(target.language)
