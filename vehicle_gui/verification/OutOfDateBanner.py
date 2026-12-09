from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QWidget

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.theme.icons import pixmap


class OutOfDateBanner(QFrame):
    """
    Says what has changed since the results were found, e.g. the
    specification, and offers to re-verify or to clear the results.
    """

    reverify_requested = pyqtSignal()
    clear_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("OutOfDateBanner")
        warning = QLabel()
        warning.setPixmap(pixmap("warning", 18, Colors.WARNING_TEXT, 2.0))
        self._text = QLabel()
        self._text.setObjectName("OutOfDateText")
        self._text.setWordWrap(True)
        self._clear = QPushButton("Clear results")
        self._clear.setProperty("variant", "secondary")
        self._clear.setToolTip("Forget every result, as if nothing had been verified")
        self._clear.clicked.connect(self.clear_requested)
        self._reverify = QPushButton("Re-verify all")
        self._reverify.setProperty("variant", "secondary")
        self._reverify.clicked.connect(self.reverify_requested)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 8, 14, 8)
        layout.setSpacing(12)
        layout.addWidget(warning)
        layout.addWidget(self._text, 1)
        layout.addWidget(self._clear)
        layout.addWidget(self._reverify)

    def set_can_verify(self, can_verify: bool) -> None:
        """Whether a verification could be started now, i.e. none is running, so neither button is."""
        self._clear.setEnabled(can_verify)
        self._reverify.setEnabled(can_verify)

    def show_changes(self, changes: list[str]) -> None:
        """What has changed, e.g. ["the specification", "the networks"]; hidden if nothing has."""
        self.setVisible(bool(changes))
        if not changes:
            return
        verb = "has" if changes == ["the specification"] else "have"
        self._text.setText(
            f"<b>{_sentence(_joined(changes))} {verb} changed since these results were found.</b> "
            f'<span style="color:{Colors.WARNING_TEXT_SECONDARY}">They may be out of date.</span>'
        )


def _joined(parts: list[str]) -> str:
    """E.g. "the specification, the networks and the parameters"."""
    return parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + " and " + parts[-1]


def _sentence(text: str) -> str:
    return text[:1].upper() + text[1:]
