from PyQt6.QtWidgets import QPlainTextEdit, QWidget

from vehicle_gui.components.NumberedTextEdit import NumberedTextEdit
from vehicle_gui.theme.stylesheet import CODE_FONT_SIZE, mono_font
from vehicle_gui.training.PythonHighlighter import PythonHighlighter


class PythonView(NumberedTextEdit):
    """Python source, coloured and with its lines numbered, to read and copy but not to edit."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("CodeEditor")  # Looks like the specification's editor.
        self.setReadOnly(True)
        self.setFont(mono_font(CODE_FONT_SIZE))
        self.setFrameShape(QPlainTextEdit.Shape.NoFrame)
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self._highlighter = PythonHighlighter(self.document())

    def show_source(self, source: str) -> None:
        """Shows the source, staying where it was scrolled to, e.g. after the specification is saved again."""
        scroll = self.verticalScrollBar().value()
        self.setPlainText(source)
        self.verticalScrollBar().setValue(scroll)
