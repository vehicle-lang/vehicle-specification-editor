from typing import Optional

from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget
from vehicle_lang.list import SpecificationSummary

from vehicle_gui.specification.code_editor import CodeEditor


class EditorPane(QFrame):
    """The editor in a card, under a heading that says what the specification declares."""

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

        layout = QVBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.setSpacing(0)
        layout.addWidget(header)
        layout.addWidget(editor, 1)

    def show_summary(self, summary: Optional[SpecificationSummary]) -> None:
        if summary is None:
            self._details.setText("")
            return
        count = len(summary.properties)
        self._details.setText(f"·  {count} propert{'y' if count == 1 else 'ies'}")
