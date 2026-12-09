from collections import Counter
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from vehicle_gui.components.ElidedLabel import ElidedLabel
from vehicle_gui.theme.icons import icon
from vehicle_gui.theme.stylesheet import mono_font
from vehicle_gui.verification.LastResults import LastResults
from vehicle_gui.verification.Status import Status


class RecentSpecButton(QPushButton):
    """
    A recent specification: its file name, with its folder underneath, and
    its last results if it has any. In a menu it is ticked if it is the open
    one; on the start screen it is a card with a file icon, a dot for each
    property, and an × that asks for it to be removed.
    """

    remove_requested = pyqtSignal()

    def __init__(
        self,
        path: Path,
        current: bool = False,
        card: bool = False,
        last_results: Optional[Counter[Status]] = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.path = path
        self.setProperty("current", current)
        self.setProperty("card", card)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(str(path))

        name = QLabel(path.name)
        name.setObjectName("RecentSpecName")
        folder = ElidedLabel(mode=Qt.TextElideMode.ElideMiddle)
        folder.set_full_text(display_folder(path.parent))
        folder.setObjectName("RecentSpecFolder")
        folder.setFont(mono_font(base=folder.font()))

        text = QVBoxLayout()
        text.setSpacing(1)
        text.addWidget(name)
        text.addWidget(folder)

        layout = QHBoxLayout(self)
        if card:
            layout.setContentsMargins(12, 10, 12, 10)
            layout.setSpacing(12)
            file_icon = QLabel()
            file_icon.setPixmap(icon("document").pixmap(QSize(20, 20)))
            layout.addWidget(file_icon)
        else:
            layout.setContentsMargins(10, 7, 10, 7)
            layout.setSpacing(10)
            tick = QLabel("✓" if current else "")
            tick.setObjectName("RecentSpecTick")
            tick.setFixedWidth(14)
            layout.addWidget(tick)
        layout.addLayout(text, 1)
        if last_results is not None:
            layout.addSpacing(12)
            layout.addWidget(LastResults(last_results, with_dots=card))

        # Clicks go to the button, except on the ×.
        for label in self.findChildren(QWidget):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        if card:
            remove = QPushButton("×")
            remove.setObjectName("RecentSpecRemove")
            remove.setCursor(Qt.CursorShape.PointingHandCursor)
            remove.setToolTip("Remove from this list, with its saved settings and results")
            remove.clicked.connect(self.remove_requested)
            layout.addWidget(remove)
        self.setMinimumHeight(layout.sizeHint().height())


def display_folder(folder: Path) -> str:
    """The folder, starting with ~ if it is in the user's home folder."""
    try:
        return str(Path("~") / folder.relative_to(Path.home()))
    except ValueError:
        return str(folder)
