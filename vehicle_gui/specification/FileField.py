from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import QFileDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QWidget

from vehicle_gui.theme.icons import icon
from vehicle_gui.theme.stylesheet import set_style_property


class FileField(QFrame):
    """
    A chosen file's name, or a prompt to choose one, with a button to choose
    or change it and, once one is chosen, a button to clear it.
    """

    file_chosen = pyqtSignal(Path)
    cleared = pyqtSignal()

    def __init__(self, dialog_title: str, file_filter: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("FileField")
        self._dialog_title = dialog_title
        self._file_filter = file_filter

        file_icon = QLabel()
        file_icon.setPixmap(icon("document", 16).pixmap(QSize(16, 16)))
        self._name = QLabel()
        self._name.setObjectName("FileFieldName")
        self._button = QPushButton()
        self._button.setObjectName("FieldButton")
        self._button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._button.clicked.connect(self._choose)
        self._clear = QPushButton("×")
        self._clear.setObjectName("FieldClearButton")
        self._clear.setToolTip("Clear the chosen file")
        self._clear.setCursor(Qt.CursorShape.PointingHandCursor)
        self._clear.clicked.connect(self.cleared)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 5, 5, 5)
        layout.setSpacing(8)
        layout.addWidget(file_icon)
        layout.addWidget(self._name, 1)
        layout.addWidget(self._button)
        layout.addWidget(self._clear)
        self.show_file(None)

    def show_file(self, path: Optional[Path]) -> None:
        self._path = path
        if path is None:
            self._name.setText("No file chosen")
            self._name.setToolTip("")
            self._button.setText("Choose…")
        else:
            self._name.setText(path.name)
            self._name.setToolTip(str(path))
            self._button.setText("Change")
        self._clear.setVisible(path is not None)
        # Set on the name too: Qt doesn't re-apply a child's style when its parent's property changes.
        for widget in (self, self._name):
            set_style_property(widget, "missing", path is None)

    def _choose(self) -> None:
        chosen, _ = QFileDialog.getOpenFileName(self, self._dialog_title, self._start_at(), self._file_filter)
        if chosen:
            self.file_chosen.emit(Path(chosen))

    def _start_at(self) -> str:
        """The file chosen now, so the dialog opens in its folder with it selected; else the dialog's default."""
        if self._path is None:
            return ""
        if self._path.is_file():
            return str(self._path)
        return str(self._path.parent) if self._path.parent.is_dir() else ""
