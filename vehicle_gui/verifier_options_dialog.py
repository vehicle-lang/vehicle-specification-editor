import os

from PyQt6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)
from vehicle_lang.list import Property

from vehicle_gui.error_handling import show_user_error
from vehicle_gui.resource_view.property_view import PropertyView
from vehicle_gui.util import which_all


class VerifierOptionsDialog(QDialog):
    """Dialog used to select verifier binary and properties for a verify run."""

    NO_VERIFIER = "No Verifier Set"
    LOAD_FROM_PATH = "Load from Path..."

    def __init__(
        self,
        current_verifier: str | None,
        properties: list[Property],
        selected_properties: list[str] | None = None,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._updating_dropdown = False
        self._selected_verifier_path: str | None = None
        self._selected_properties_state: list[str] = list(selected_properties or [])
        self.verifier_paths: set[str] = set()

        self.setWindowTitle("Verification Options")
        self.setModal(True)

        layout = QVBoxLayout(self)

        verifier_row = QHBoxLayout()
        verifier_row.addWidget(QLabel("Verifier:"))

        self.verifier_dropdown = QComboBox(self)
        self.verifier_dropdown.currentTextChanged.connect(self._handle_verifier_changed)
        self._populate_verifier_dropdown(current_verifier)
        verifier_row.addWidget(self.verifier_dropdown, 1)
        layout.addLayout(verifier_row)

        layout.addWidget(QLabel("Choose the properties to verify."))
        self.property_view = PropertyView(self)
        self.set_properties(properties)
        layout.addWidget(self.property_view)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Verify")
        buttons.accepted.connect(self._accept_if_valid)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.resize(int(self.sizeHint().width() * 1.5), self.sizeHint().height())

    def selected_properties(self) -> list[str]:
        return list(self._selected_properties_state)

    def selected_verifier_path(self) -> str | None:
        return self._selected_verifier_path

    def reset_selected_properties_state(self) -> None:
        self._selected_properties_state = []

    def set_properties(self, properties: list[Property]) -> None:
        self.property_view.load_properties(properties)
        self._selected_properties_state = self.regenerate_properties(properties, self._selected_properties_state)
        self._apply_property_selection(self.property_view, self._selected_properties_state)

    def sync_state(self, current_verifier: str | None, properties: list[Property]) -> None:
        self._populate_verifier_dropdown(current_verifier)
        self.set_properties(properties)

    @staticmethod
    def regenerate_properties(properties: list[Property], selected_properties: list[str]) -> list[str]:
        """Reconcile selected properties against currently available properties."""
        available_names = [prop.summary.sharedData.name for prop in properties]
        if selected_properties:
            available_lookup = set(available_names)
            return [name for name in selected_properties if name in available_lookup]
        return available_names

    def _set_verifier_options(self, options: list[str], current: str | None) -> None:
        self._updating_dropdown = True
        self.verifier_dropdown.clear()
        self.verifier_dropdown.addItems(options)
        if current:
            self.verifier_dropdown.setCurrentText(current)
        elif self.verifier_dropdown.count() > 0:
            self.verifier_dropdown.setCurrentIndex(0)
        self._updating_dropdown = False

    def load_verifier_from_file(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Marabou Verifier",
            "",
            "Marabou Verifier (Marabou*);;All Files (*)",
        )
        if not file_path:
            return

        if file_path not in self.verifier_paths:
            insert_index = self.verifier_dropdown.count() - 1
            self.verifier_dropdown.insertItem(insert_index, file_path)

        self.verifier_paths.add(file_path)
        self.verifier_dropdown.setCurrentText(file_path)

    def _populate_verifier_dropdown(self, current_verifier: str | None) -> None:
        self.verifier_paths.clear()
        verifier_name = "Marabou"
        options: list[str] = []

        for path in which_all(verifier_name):
            options.append(path)
            self.verifier_paths.add(path)

        if current_verifier and current_verifier not in self.verifier_paths:
            options.append(current_verifier)
            self.verifier_paths.add(current_verifier)

        options.append(self.NO_VERIFIER)
        options.append(self.LOAD_FROM_PATH)

        default_verifier = current_verifier
        if not default_verifier and self.verifier_paths:
            default_verifier = next(iter(self.verifier_paths))
        if default_verifier == self.LOAD_FROM_PATH:
            default_verifier = self.NO_VERIFIER

        self._set_verifier_options(options, default_verifier)

    def _handle_verifier_changed(self, text: str) -> None:
        if self._updating_dropdown:
            return
        if text == self.LOAD_FROM_PATH:
            self.load_verifier_from_file()
            return
        if text not in self.verifier_paths and text != self.NO_VERIFIER:
            self.verifier_dropdown.setCurrentText(self.NO_VERIFIER)

    def _accept_if_valid(self) -> None:
        current = self.verifier_dropdown.currentText()
        if current in {self.NO_VERIFIER, self.LOAD_FROM_PATH}:
            show_user_error(
                "Please set the verifier path first.",
                title="Verification Error",
                parent=self,
            )
            return
        if not os.path.isfile(current):
            show_user_error(
                f"Verifier binary not found: {current}",
                title="Verification Error",
                parent=self,
            )
            return

        self._selected_verifier_path = current
        self._selected_properties_state = self.property_view.selected_properties()
        self.accept()

    @staticmethod
    def _apply_property_selection(property_view: PropertyView, selected_properties: list[str]) -> None:
        for prop_name, prop_widget in property_view.property_items:
            prop_widget.set_checked(prop_name in selected_properties)
