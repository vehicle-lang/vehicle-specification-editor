from html import escape
from typing import Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QWidget

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.theme.icons import pixmap
from vehicle_gui.verification.InputChange import InputChange, joined


class OutOfDateBanner(QFrame):
    """
    Says what has changed since the open property's results were found, of
    what they depend on, e.g. "the parameter epsilon", and whether other
    properties' results may be out of date too; offers to clear the results.
    """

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

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 8, 14, 8)
        layout.setSpacing(12)
        layout.addWidget(warning)
        layout.addWidget(self._text, 1)
        layout.addWidget(self._clear)

    def set_can_verify(self, can_verify: bool) -> None:
        """Whether a verification could be started now, i.e. none is running; results can't be cleared during one."""
        self._clear.setEnabled(can_verify)

    def show_changes(self, name: Optional[str], own: list[InputChange], others: list[str]) -> None:
        """
        What has changed of what the named property's results depend on, and
        which other properties have results that may be out of date; hidden
        if none have.
        """
        self.setVisible(bool(own or others))
        if own:
            verb = "has" if len(own) == 1 else "have"
            heading = f"{_sentence(joined(own))} {verb} changed since {name} was verified."
            note = "Its results may be out of date."
            if others:
                note += f" So may those of {_properties(others)}."
        elif others:
            heading = f"The results of {_properties(others)} may be out of date."
            note = f"{name}'s are up to date." if name else ""
        else:
            return
        self._text.setText(
            f"<b>{escape(heading)}</b> "
            f'<span style="color:{Colors.WARNING_TEXT_SECONDARY}">{escape(note)}</span>'
        )


def _properties(names: list[str]) -> str:
    """E.g. "property2", or "3 other properties" when there are several."""
    return names[0] if len(names) == 1 else f"{len(names)} other properties"


def _sentence(text: str) -> str:
    return text[:1].upper() + text[1:]
