import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)
from vehicle_lang.list import PropertySummary, SpecificationSummary

from vehicle_gui.error_handling import show_user_error
from vehicle_gui.components.PropertyChoiceWidget import PropertyChoiceWidget
from vehicle_gui.verification.VerifierSearch import KNOWN_VERIFIERS, which_all


@dataclass
class VerificationOptions:
    """Stored verifier selection and selected property names."""
    verifier_path: str
    selected_properties: List[str]


class VerificationOptionsDialog(QDialog):
    """Dialog used to select verifier binary and properties for a verify run."""

    LOAD_FROM_PATH = "Load from Path..."

    def __init__(
        self,
        parent: QWidget,
    ):
        super().__init__(parent)
        self.setWindowTitle("Verification Options")
        self.setModal(True)

        self._options: Optional[VerificationOptions] = None
        self.verifier_paths: set[str] = set()

        self.verifier_dropdown = QComboBox(self)
        self.verifier_dropdown.currentTextChanged.connect(self._handle_verifier_changed)

        self.find_verifier_button = QPushButton("Find Verifier", self)
        self.find_verifier_button.clicked.connect(self._on_load_verifier_clicked)

        verifier_row = QHBoxLayout()
        verifier_row.addWidget(QLabel("Verifier:"))
        verifier_row.addWidget(self.verifier_dropdown, 1)
        verifier_row.addWidget(self.find_verifier_button)

        self.property_view = PropertyChoiceWidget(self)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Verify")
        buttons.accepted.connect(self._accept_if_valid)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(verifier_row)
        layout.addWidget(QLabel("Choose the properties to verify."))
        layout.addWidget(self.property_view)
        layout.addWidget(buttons)

        self.resize(int(self.sizeHint().width() * 2), self.sizeHint().height())

        for (name, paths) in KNOWN_VERIFIERS:
            for path in paths:
                self._add_verifier_entry(name, path)

    def _on_load_verifier_clicked(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Marabou Verifier",
            "",
            "Marabou Verifier (Marabou*);;All Files (*)",
        )
        if not file_path:
            return

        if file_path not in self.verifier_paths:
            insert_index = max(self.verifier_dropdown.count() - 1, 0)
            self.verifier_dropdown.insertItem(insert_index, file_path, user_data=file_path)

        self.verifier_dropdown.setCurrentText(file_path)

    def _add_verifier_entry(self, verifier_name: str, verifier_path:Path) -> None:
        self.verifier_dropdown.addItem(f"{verifier_name}: {verifier_path}", userData=verifier_path)

    def _selected_verifier_path(self) -> str:
        selected_path = self.verifier_dropdown.currentData()
        if isinstance(selected_path, str):
            return selected_path
        return self.verifier_dropdown.currentText()

    def _current_options_are_valid(self) -> bool:
        verifier_path = self._selected_verifier_path()
        if verifier_path in {"", self.LOAD_FROM_PATH}:
            show_user_error(
                "Please set the verifier path first.",
                title="Verification Error",
                parent=self,
            )
            return False
        if not os.path.isfile(verifier_path):
            show_user_error(
                f"Verifier binary not found: {verifier_path}",
                title="Verification Error",
                parent=self,
            )
            return False
        return True

    def _handle_verifier_changed(self, current_text: str) -> None:
        if current_text != self.LOAD_FROM_PATH:
            return
        self._on_load_verifier_clicked()
        if self.verifier_dropdown.currentText() == self.LOAD_FROM_PATH:
            self.verifier_dropdown.setCurrentIndex(0)

    def _accept_if_valid(self) -> None:
        if not self._current_options_are_valid():
            return

        self._options = VerificationOptions(
            verifier_path=self._selected_verifier_path(),
            selected_properties=self.property_view.selected_properties(),
        )
        self.accept()

    def get_verification_options(self, summary: SpecificationSummary) -> Optional[VerificationOptions]:
        """Open the verifier picker popup and return verifier path and selected properties."""
        self.property_view.set_properties(summary.properties)
        result = self.exec()
        if result != int(QDialog.DialogCode.Accepted):
            return None

        return self._options
        