from typing import Optional

import numpy as np
from PyQt6.QtWidgets import QFrame, QPlainTextEdit, QWidget

from vehicle_gui.renderers.values import array_text
from vehicle_gui.renderers.VariableRenderer import VariableRenderer
from vehicle_gui.theme.stylesheet import mono_font


class TextRenderer(VariableRenderer):
    """The values as an array of decimals, a row per line. Draws any type."""

    # Taller values scroll.
    MAX_LINES = 16

    @staticmethod
    def name() -> str:
        return "Text"

    @staticmethod
    def supports_variable_type(variable_type: str) -> Optional[str]:
        return None

    def __init__(self):
        self._text = QPlainTextEdit()
        self._text.setObjectName("VariableValues")
        self._text.setFont(mono_font(13))
        self._text.setReadOnly(True)
        self._text.setFrameShape(QFrame.Shape.NoFrame)
        self._text.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self._text.document().setDocumentMargin(0)

    @property
    def widget(self) -> QWidget:
        return self._text

    def render(self, data: np.ndarray) -> None:
        text = array_text(data, line_width=100_000)
        self._text.setPlainText(text)
        lines = min(text.count("\n") + 1, self.MAX_LINES)
        scroll_bar = self._text.horizontalScrollBar().sizeHint().height()
        self._text.setFixedHeight(lines * self._text.fontMetrics().lineSpacing() + scroll_bar + 4)
