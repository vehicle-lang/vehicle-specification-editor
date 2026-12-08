from pathlib import Path

from PyQt6.QtCore import QSize, Qt
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from vehicle_gui.theme.icons import icon
from vehicle_gui.theme.stylesheet import MONO_FONTS


class RecentSpecButton(QPushButton):
    """
    A recent specification: its file name, with its folder underneath.
    In a menu it is ticked if it is the open one; on the start screen it is
    a card with a file icon.
    """

    def __init__(self, path: Path, current: bool = False, card: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self.path = path
        self.setProperty("current", current)
        self.setProperty("card", card)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip(str(path))

        name = QLabel(path.name)
        name.setObjectName("RecentSpecName")
        folder = QLabel(display_folder(path.parent))
        folder.setObjectName("RecentSpecFolder")
        mono = folder.font()
        mono.setFamilies(MONO_FONTS)
        folder.setFont(mono)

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

        for label in self.findChildren(QLabel):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setMinimumHeight(layout.sizeHint().height())


def display_folder(folder: Path) -> str:
    """The folder, starting with ~ if it is in the user's home folder."""
    try:
        return str(Path("~") / folder.relative_to(Path.home()))
    except ValueError:
        return str(folder)
