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
from vehicle_gui.verification.VerifierSelectionWidget import KNOWN_VERIFIERS, VerifierSelectionWidget, which_all


@dataclass
class VerificationOptions:
    """Stored verifier selection and selected property names."""
    verifier_path: str
    selected_properties: List[str]


class VerificationOptionsDialog(QDialog):
    """Dialog used to select verifier binary and properties for a verify run."""

    def __init__(
        self,
        parent: QWidget,
    ):
        super().__init__(parent)
        self.setWindowTitle("Verification Options")
        self.setModal(True)

        self._options: Optional[VerificationOptions] = None
        self.verifier_paths: set[str] = set()

        self.verifier_selection = VerifierSelectionWidget(self)
        self.property_view = PropertyChoiceWidget(self)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Verify")
        buttons.accepted.connect(self._accept_if_valid)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(self.verifier_selection)
        layout.addWidget(QLabel("Choose the properties to verify."))
        layout.addWidget(self.property_view)
        layout.addWidget(buttons)

        self.resize(int(self.sizeHint().width()), self.sizeHint().height())

    def _current_options_are_valid(self) -> bool:
        verifier_path = self.verifier_selection.selected_verifier()
        if not verifier_path:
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

    def _accept_if_valid(self) -> None:
        if not self._current_options_are_valid():
            return

        self._options = VerificationOptions(
            verifier_path=self.verifier_selection.selected_verifier(),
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
        