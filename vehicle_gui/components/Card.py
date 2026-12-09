from typing import Optional

from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout, QWidget

from vehicle_gui.components.HelpMark import HelpMark


class Card(QFrame):
    """
    A white panel with a rounded border and a heading, with an optional
    help mark beside the title and hint on the right of the heading. Add its
    contents to `body`.
    """

    def __init__(
        self,
        title: str,
        hint: Optional[str] = None,
        help_text: Optional[str] = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setObjectName("Card")

        self.heading = QHBoxLayout()
        self.heading.setSpacing(8)
        self.title = QLabel(title)
        self.title.setObjectName("CardTitle")
        self.heading.addWidget(self.title)
        if help_text:
            self.heading.addWidget(HelpMark(help_text, self))
        self.heading.addStretch()
        if hint:
            hint_label = QLabel(hint)
            hint_label.setObjectName("CardHint")
            self.heading.addWidget(hint_label)

        self.subtitle = QLabel()
        self.subtitle.setObjectName("CardSubtitle")
        self.subtitle.setWordWrap(True)
        self.subtitle.hide()

        self.body = QVBoxLayout()
        self.body.setSpacing(8)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(10)
        layout.addLayout(self.heading)
        layout.addWidget(self.subtitle)
        layout.addLayout(self.body)

    def set_subtitle(self, text: str) -> None:
        """A line under the heading; hidden when empty."""
        self.subtitle.setText(text)
        self.subtitle.setVisible(bool(text))
