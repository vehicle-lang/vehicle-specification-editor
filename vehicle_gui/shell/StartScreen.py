from collections import Counter
from pathlib import Path
from typing import Callable, Iterable, Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from vehicle_gui.shell.RecentSpecButton import RecentSpecButton
from vehicle_gui.shell.Sidebar import AppMark
from vehicle_gui.theme.stylesheet import clear_layout
from vehicle_gui.verification.Status import Status


class StartScreen(QFrame):
    """Shown when no specification is open: make one, open one, or pick a recent one."""

    new_requested = pyqtSignal()
    open_requested = pyqtSignal()
    recent_spec_chosen = pyqtSignal(Path)
    recent_spec_removal_requested = pyqtSignal(Path)

    WIDTH = 620

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("StartScreen")

        content = QWidget()
        content.setFixedWidth(self.WIDTH)
        column = QVBoxLayout(content)
        column.setContentsMargins(0, 0, 0, 0)
        column.setSpacing(24)
        column.addLayout(self._title())
        column.addLayout(self._buttons())

        self._recent = QVBoxLayout()
        self._recent.setSpacing(8)
        column.addLayout(self._recent)

        note = QLabel("Each specification keeps its own settings and last results, which come back when you open it.")
        note.setObjectName("StartNote")
        note.setWordWrap(True)
        column.addWidget(note)

        layout = QVBoxLayout(self)
        layout.addStretch()
        layout.addWidget(content, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addStretch()

    def show_recent(self, paths: Iterable[Path], last_results: Callable[[Path], Optional[Counter[Status]]]) -> None:
        """The recent specifications, each with its last results."""
        clear_layout(self._recent)
        paths = list(paths)
        if not paths:
            return
        heading = QLabel("Recent")
        heading.setObjectName("SectionHeading")
        self._recent.addWidget(heading)
        for path in paths:
            button = RecentSpecButton(path, card=True, last_results=last_results(path) or Counter())
            button.clicked.connect(lambda _checked, path=path: self.recent_spec_chosen.emit(path))
            button.remove_requested.connect(lambda path=path: self.recent_spec_removal_requested.emit(path))
            self._recent.addWidget(button)

    def _title(self) -> QHBoxLayout:
        title = QLabel("Vehicle specification editor")
        title.setObjectName("StartTitle")
        subtitle = QLabel("Write, verify and search neural network specifications")
        subtitle.setObjectName("StartSubtitle")

        text = QVBoxLayout()
        text.setSpacing(2)
        text.addWidget(title)
        text.addWidget(subtitle)

        row = QHBoxLayout()
        row.setSpacing(14)
        row.addWidget(AppMark(44))
        row.addLayout(text, 1)
        return row

    def _buttons(self) -> QHBoxLayout:
        new = QPushButton("New specification")
        new.setProperty("variant", "primary")
        new.clicked.connect(self.new_requested)
        open_ = QPushButton("Open…")
        open_.setProperty("variant", "secondary")
        open_.clicked.connect(self.open_requested)

        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(new)
        row.addWidget(open_)
        row.addStretch()
        return row

