from typing import Optional

from PyQt6.QtCore import QRectF, QSize
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget
from vehicle_lang.common.compiler.list import SpecificationSummary

from vehicle_gui.specification.code_editor import CodeEditor
from vehicle_gui.specification.LineMarker import LineMarker, MarkerShape, paint_marker
from vehicle_gui.theme.Colors import Colors
from vehicle_gui.theme.stylesheet import clear_layout


class EditorPane(QFrame):
    """
    The editor in a card, under a heading that says what the specification
    declares and, if the margin has markers, what they mean.
    """

    def __init__(self, editor: CodeEditor, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("EditorPane")

        title = QLabel("Editor")
        title.setObjectName("EditorTitle")
        self._details = QLabel()
        self._details.setObjectName("EditorDetails")

        header = QFrame()
        header.setObjectName("EditorHeader")
        header.setFixedHeight(36)
        row = QHBoxLayout(header)
        row.setContentsMargins(12, 0, 12, 0)
        row.setSpacing(8)
        row.addWidget(title)
        row.addWidget(self._details)
        row.addStretch()
        self._legend = QHBoxLayout()
        self._legend.setSpacing(12)
        row.addLayout(self._legend)
        self._legend_kinds: list = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)
        layout.addWidget(header)
        layout.addWidget(editor, 1)

    def show_legend(self, markers: list[LineMarker]) -> None:
        """
        A key to the markers' kinds, e.g. "● holds  ■ fails", in the order
        they are first given, and then, if any are stale, what a faded
        marker means.
        """
        seen = []
        for marker in markers:
            kind = (marker.shape, marker.colour, marker.kind, False)
            if kind not in seen:
                seen.append(kind)
        if any(marker.stale for marker in markers):
            seen.append((MarkerShape.CIRCLE, Colors.TEXT_SECONDARY, "may be out of date", True))
        if seen == self._legend_kinds:
            return
        self._legend_kinds = seen
        clear_layout(self._legend)
        for shape, colour, text, stale in seen:
            entry = QHBoxLayout()
            entry.setSpacing(6)
            entry.addWidget(_LegendMark(shape, colour, stale))
            name = QLabel(text)
            name.setObjectName("EditorDetails")
            entry.addWidget(name)
            self._legend.addLayout(entry)

    def show_summary(self, summary: Optional[SpecificationSummary]) -> None:
        if summary is None:
            self._details.setText("")
            return
        count = len(summary.properties)
        self._details.setText(f"·  {count} propert{'y' if count == 1 else 'ies'}")


class _LegendMark(QWidget):
    SIZE = 8

    def __init__(self, shape: MarkerShape, colour: str, stale: bool = False):
        super().__init__()
        self._shape, self._colour, self._stale = shape, colour, stale
        self.setFixedSize(QSize(self.SIZE, self.SIZE))

    def paintEvent(self, event) -> None:
        paint_marker(QPainter(self), QRectF(0, 0, self.SIZE, self.SIZE), self._shape, self._colour, self._stale)
