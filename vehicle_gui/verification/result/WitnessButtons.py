import json
from pathlib import Path

from PyQt6.QtWidgets import QApplication, QFileDialog, QHBoxLayout, QPushButton, QWidget

from vehicle_gui.error_handling import show_user_error
from vehicle_gui.renderers.values import witness_json, witness_text
from vehicle_gui.verification.evidence import Witness


class WitnessButtons(QWidget):
    """Copy values and Save as…, for the witness shown beside them."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._witness: Witness = {}
        self._file_name = "values.json"
        copy = QPushButton("Copy values")
        copy.setProperty("variant", "secondary")
        copy.clicked.connect(self._copy)
        save = QPushButton("Save as…")
        save.setProperty("variant", "secondary")
        save.clicked.connect(self._save)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addWidget(copy)
        layout.addWidget(save)
        layout.addStretch()

    def show_witness(self, witness: Witness, file_name: str) -> None:
        self._witness = witness
        self._file_name = file_name

    def _copy(self) -> None:
        QApplication.clipboard().setText(witness_text(self._witness))

    def _save(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save values", self._file_name, "JSON (*.json)")
        if not path:
            return
        try:
            Path(path).write_text(json.dumps(witness_json(self._witness), indent=2) + "\n")
        except OSError as error:
            show_user_error(f"Couldn't save the values: {error.strerror}", title="Not saved", parent=self)
