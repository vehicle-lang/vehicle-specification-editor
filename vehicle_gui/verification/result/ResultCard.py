from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QPainter, QPixmap
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.StatusStyle import paint_status_icon


class ResultCard(QFrame):
    """The Result tab's content, under a title bar if it has a title; add its contents to `body`."""

    def __init__(self, title: str | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("ResultCard")
        self.title = QLabel(title or "")
        self.title.setObjectName("ResultCardTitle")
        self.count = QLabel()
        self.count.setObjectName("ResultCardCount")
        self.count.hide()

        title_bar = QFrame()
        title_bar.setObjectName("ResultCardTitleBar")
        title_bar.setFixedHeight(44)
        heading = QHBoxLayout(title_bar)
        heading.setContentsMargins(16, 0, 16, 0)
        heading.setSpacing(6)
        heading.addWidget(self.title)
        heading.addWidget(self.count)
        heading.addStretch()

        self.body = QVBoxLayout()
        self.body.setContentsMargins(16, 16, 16, 16)
        self.body.setSpacing(12)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(title_bar)
        title_bar.setVisible(title is not None)
        layout.addLayout(self.body, 1)
        # The card's buttons that start a verification, disabled while one runs.
        self.verify_buttons: list[QPushButton] = []

    def set_can_verify(self, can_verify: bool) -> None:
        for button in self.verify_buttons:
            button.setEnabled(can_verify)

    def set_count(self, count: int | None) -> None:
        self.count.setText("" if count is None else str(count))
        self.count.setVisible(count is not None)


class CentredMessage(QWidget):
    """A status badge, a heading and text, centred: the content of most result cards."""

    BADGE = 40

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._badge = QLabel()
        self.heading = QLabel()
        self.heading.setObjectName("ResultHeading")
        self.heading.setTextFormat(Qt.TextFormat.RichText)
        self.heading.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.text = QLabel()
        self.text.setObjectName("ResultText")
        self.text.setTextFormat(Qt.TextFormat.RichText)
        self.text.setWordWrap(True)
        self.text.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.text.setMaximumWidth(460)
        self.buttons = QHBoxLayout()
        self.buttons.setSpacing(8)
        self.buttons.addStretch()

        self.layout_ = QVBoxLayout(self)
        self.layout_.setSpacing(10)
        self.layout_.addStretch()
        self.layout_.addWidget(self._badge, alignment=Qt.AlignmentFlag.AlignHCenter)
        self.layout_.addWidget(self.heading, alignment=Qt.AlignmentFlag.AlignHCenter)
        # Not added with an alignment, which would stop a wrapped label growing to fit its lines.
        text_row = QHBoxLayout()
        text_row.addStretch()
        text_row.addWidget(self.text, 1)
        text_row.addStretch()
        self.layout_.addLayout(text_row)
        self.extra = QVBoxLayout()
        self.extra.setSpacing(8)
        self.layout_.addLayout(self.extra)
        self.layout_.addSpacing(4)
        self.layout_.addLayout(self.buttons)
        self.layout_.addStretch()

    def show_badge(self, status: Status) -> None:
        ratio = self.devicePixelRatioF() or 1.0
        pixmap = QPixmap(int(self.BADGE * ratio), int(self.BADGE * ratio))
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        paint_status_icon(painter, QRectF(1, 1, self.BADGE - 2, self.BADGE - 2), status)
        painter.end()
        self._badge.setPixmap(pixmap)

    def add_button(self, text: str, primary: bool = False) -> QPushButton:
        button = QPushButton(text)
        button.setProperty("variant", "primary" if primary else "secondary")
        self.buttons.insertWidget(self.buttons.count(), button)
        return button

    def finish_buttons(self) -> None:
        """Centres the buttons; call after adding them."""
        self.buttons.addStretch()
