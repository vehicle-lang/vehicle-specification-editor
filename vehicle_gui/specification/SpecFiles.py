from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QFileDialog, QMessageBox, QWidget

from vehicle_gui.error_handling import show_user_error
from vehicle_gui.project.RecentSpecs import RecentSpecs
from vehicle_gui.specification.code_editor import CodeEditor
from vehicle_gui.specification.SpecificationModel import SpecificationModel

_FILE_FILTER = "Vehicle specifications (*.vcl);;All Files (*)"


class SpecFiles(QObject):
    """
    Makes, opens and saves the specification in the editor, asking first
    before unsaved changes are lost.
    """

    spec_opened = pyqtSignal()
    """A specification, new or existing, is now in the editor."""

    def __init__(self, window: QWidget, editor: CodeEditor, model: SpecificationModel, recent: RecentSpecs):
        super().__init__(window)
        self._window = window
        self._editor = editor
        self._model = model
        self._recent = recent

    @property
    def document(self):
        return self._editor.document()

    def new(self) -> None:
        if not self.confirm_discard():
            return
        self._show("", path=None)

    def open(self, path: Optional[Path] = None) -> bool:
        """Opens the specification, asking which one if no path is given."""
        if not self.confirm_discard():
            return False
        if path is None:
            chosen, _ = QFileDialog.getOpenFileName(self._window, "Open specification", "", _FILE_FILTER)
            if not chosen:
                return False
            path = Path(chosen)
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as error:
            self._report(f"Could not open {path.name}: {error}", "Open specification")
            return False
        self._show(text, path)
        return True

    def save(self) -> bool:
        path = self._model.get_specification_path()
        if path is None:
            return self.save_as()
        return self._write(path)

    def save_as(self) -> bool:
        """Saves under a new name. The cache and settings go with it."""
        chosen, _ = QFileDialog.getSaveFileName(self._window, "Save specification as", "", _FILE_FILTER)
        if not chosen:
            return False
        path = Path(chosen)
        if not self._write(path):
            return False
        old_project = self._model.get_project()
        if old_project is not None:
            old_project.copy_to(path)
        self._model.set_specification_path(path)
        self._recent.add(path)
        self._model.type_check()
        return True

    def ensure_saved(self) -> bool:
        """Before an operation that reads the file: saves it, after asking, if needed."""
        path = self._model.get_specification_path()
        if path is not None and not self.document.isModified():
            return True
        message = (
            "The specification needs to be saved first. Save it now?"
            if path is None
            else "The specification has unsaved changes. Save them first?"
        )
        reply = QMessageBox.question(
            self._window, "Save specification", message,
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save,
        )
        return reply == QMessageBox.StandardButton.Save and self.save()

    def confirm_discard(self) -> bool:
        """Before the editor's text is replaced: True unless the user wants to keep their changes."""
        if not self.document.isModified():
            return True
        reply = QMessageBox.question(
            self._window, "Unsaved changes", "Save the changes to the current specification?",
            QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save,
        )
        if reply == QMessageBox.StandardButton.Save:
            return self.save()
        return reply == QMessageBox.StandardButton.Discard

    def _show(self, text: str, path: Optional[Path]) -> None:
        self._editor.setPlainText(text)
        self.document.setModified(False)
        self._model.set_specification_path(path)
        if path is None:
            self._model.set_specification_typing_result(None)
        else:
            self._recent.add(path)
            self._model.type_check()
        self.spec_opened.emit()

    def _write(self, path: Path) -> bool:
        try:
            path.write_text(self._editor.toPlainText(), encoding="utf-8")
        except OSError as error:
            self._report(f"Could not save {path.name}: {error}", "Save specification")
            return False
        self.document.setModified(False)
        if path == self._model.get_specification_path():
            self._model.type_check()
        return True

    def _report(self, message: str, title: str) -> None:
        show_user_error(message, title=title, parent=self._window)
