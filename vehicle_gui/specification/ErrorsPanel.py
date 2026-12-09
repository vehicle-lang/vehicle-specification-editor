from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QMouseEvent
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget
from vehicle_lang import VehicleUserError

from vehicle_gui.components.Card import Card
from vehicle_gui.theme.stylesheet import mono_font


class ErrorsPanel(QScrollArea):
    """
    The right of the Spec page when the specification doesn't type-check:
    its errors, each linking to where it is in the editor.
    """

    error_chosen = pyqtSignal(object)  # The VehicleUserError

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("SidePanel")
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._card: Card | None = None

    def show_errors(self, errors: list[VehicleUserError]) -> None:
        card = Card(f"{len(errors)} error{'s' if len(errors) != 1 else ''} to fix")
        badge = QLabel("!")
        badge.setObjectName("ErrorBadge")
        badge.setFixedSize(22, 22)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card.heading.insertWidget(0, badge)
        card.title.setObjectName("ReadinessTitle")

        for error in errors:
            error_card = ErrorCard(error)
            error_card.chosen.connect(lambda error=error: self.error_chosen.emit(error))
            card.body.addWidget(error_card)

        note = QLabel("Networks, renderers and other inputs come back here once the specification type-checks.")
        note.setObjectName("CardNote")
        note.setWordWrap(True)
        card.body.addWidget(note)

        content = QWidget()
        content.setObjectName("SidePanelContent")
        column = QVBoxLayout(content)
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(card)
        column.addStretch()
        self.setWidget(content)  # Deletes the previous content.


class ErrorCard(QFrame):
    """One error: where it is, what is wrong and, if Vehicle suggests one, how to fix it."""

    chosen = pyqtSignal()

    def __init__(self, error: VehicleUserError, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("ErrorCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        kind = QLabel("Error")
        kind.setObjectName("ErrorKind")
        heading = QHBoxLayout()
        heading.addWidget(kind)
        heading.addStretch()
        if error.provenance is not None:
            location = QPushButton(_location(error))
            location.setObjectName("LinkButton")
            location.clicked.connect(self.chosen)
            heading.addWidget(location)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(6)
        layout.addLayout(heading)

        # Vehicle puts a one-line summary first, then details such as the
        # types that would have been accepted, which are best read aligned.
        summary, _, details = error.problem.partition("\n")
        layout.addWidget(_wrapped(summary))
        if details:
            details_label = _wrapped(details)
            details_label.setFont(mono_font(12))
            layout.addWidget(details_label)
        if error.fix:
            fix = _wrapped(f"Suggested fix: {error.fix}")
            fix.setObjectName("ErrorFix")
            layout.addWidget(fix)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.chosen.emit()
        super().mouseReleaseEvent(event)


def _location(error: VehicleUserError) -> str:
    provenance = error.provenance
    return f"Line {provenance.lineno}, column {provenance.col_offset}"


def _wrapped(text: str) -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.PlainText)
    return label
