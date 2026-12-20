from pathlib import Path

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from PyQt6.QtWidgets import QDialog, QFrame, QHBoxLayout, QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget

from vehicle_gui.renderers.RendererRegistry import RendererRegistry
from vehicle_gui.theme.stylesheet import clear_layout, mono_font


class CustomRenderersDialog(QDialog):
    """
    The user's own renderers, a row per file they are defined in, then a
    row per file that couldn't be loaded, with why. Each file can be
    deleted, which moves it to the trash, or shown in its folder.
    """

    def __init__(self, registry: RendererRegistry, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("CustomRenderersDialog")
        self.setWindowTitle("Custom renderers")
        self.resize(560, 420)
        self._registry = registry

        title = QLabel("Custom renderers")
        title.setObjectName("DialogTitle")
        self._rows = QVBoxLayout()
        self._rows.setSpacing(8)
        open_folder = _button("Open folder", lambda: _open(registry.folder))
        open_folder.setEnabled(registry.folder is not None)
        close = _button("Close", self.accept)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(10)
        layout.addWidget(title)
        if registry.folder is not None:
            layout.addWidget(_hint(f"Your own renderers, from the Python files in {registry.folder}."))
        layout.addLayout(self._rows)
        layout.addStretch(1)
        buttons = QHBoxLayout()
        buttons.addWidget(open_folder)
        buttons.addStretch(1)
        buttons.addWidget(close)
        layout.addLayout(buttons)

        self._show_files()

    def _show_files(self) -> None:
        clear_layout(self._rows)
        files = self._registry.custom_files()
        errors = self._registry.load_errors
        if not files and not errors:
            self._rows.addWidget(_hint(
                "You don't have any custom renderers yet. Create one with “Create a renderer…” "
                "in a renderer menu."
            ))
        for file, names in files.items():
            self._rows.addWidget(self._row(file, names, _file_label(file)))
        for error in errors:
            reason = _hint(f"Couldn't be loaded: {error.reason}")
            reason.setProperty("problem", True)
            self._rows.addWidget(self._row(error.file, [], reason))

    def _row(self, file: Path, names: list[str], detail: QLabel) -> QWidget:
        """A file, headed by the renderers it defines, or by its name if it defines none."""
        row = QFrame()
        row.setObjectName("CustomRendererRow")
        name_label = QLabel(", ".join(names) or file.name)
        name_label.setObjectName("CustomRendererName")
        text = QVBoxLayout()
        text.setSpacing(2)
        text.addWidget(name_label)
        text.addWidget(detail)

        delete = _button("Delete…", lambda: self._delete(file, names), "danger")
        layout = QHBoxLayout(row)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.addLayout(text, 1)
        layout.addWidget(_button("Show in folder", lambda: _open(file.parent)))
        layout.addWidget(delete)
        return row

    def _delete(self, file: Path, names: list[str]) -> None:
        if not self.confirm_delete(file, names):
            return
        try:
            self._registry.remove_file(file)
        except OSError as error:
            QMessageBox.warning(self, "Couldn't delete the renderer", str(error))
        self._show_files()

    def confirm_delete(self, file: Path, names: list[str]) -> bool:
        """Whether the user is sure, having been told what will go."""
        if not names:
            question = f"Delete {file.name}?"
            detail = "It couldn't be loaded. It will be moved to the trash."
        elif len(names) == 1:
            question = f"Delete the renderer “{names[0]}”?"
            detail = f"Its file, {file.name}, will be moved to the trash."
        else:
            question = f"Delete the {len(names)} renderers in {file.name}?"
            detail = f"{', '.join(names)} are all defined in it. The file will be moved to the trash."
        answer = QMessageBox.question(
            self, "Delete renderer", f"{question}\n\n{detail}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Cancel,
        )
        return answer == QMessageBox.StandardButton.Yes


def _file_label(file: Path) -> QLabel:
    label = QLabel(file.name)
    label.setObjectName("SettingsHint")
    label.setFont(mono_font(12))
    label.setToolTip(str(file))
    return label


def _open(folder: Path | None) -> None:
    if folder is not None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(folder)))


def _button(text: str, clicked, variant: str = "secondary") -> QPushButton:
    button = QPushButton(text)
    button.setProperty("variant", variant)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.clicked.connect(clicked)
    return button


def _hint(text: str) -> QLabel:
    label = QLabel(text)
    label.setObjectName("SettingsHint")
    label.setWordWrap(True)
    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    return label
