import shlex
from typing import Optional

from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLineEdit,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from vehicle_gui.error_handling import show_user_error
from vehicle_gui.project.VerifySettings import VerifySettings
from vehicle_gui.verification.VerifierSelectionWidget import VerifierSelectionWidget

# The longest time limit that can be entered, in seconds.
_MAX_TIMEOUT = 7 * 24 * 60 * 60


class VerifySettingsDialog(QDialog):
    """
    Asks for the settings to verify with, starting from the specification's
    saved settings. It stands in for the settings popover of the redesign.
    """

    def __init__(self, parent: QWidget, settings: VerifySettings, accept_text: str = "Verify"):
        super().__init__(parent)
        self.setWindowTitle("Verification settings")
        self.setModal(True)

        self._verifier = VerifierSelectionWidget(self)
        self._verifier.set_selected_verifier(settings.solver)

        self._timeout = QSpinBox(self)
        self._timeout.setRange(0, _MAX_TIMEOUT)
        self._timeout.setSuffix(" s")
        self._timeout.setSpecialValueText("No limit")
        self._timeout.setValue(settings.timeout or 0)
        self._timeout.setToolTip(
            "For each solver call. A property the solver can't finish in time is marked undecided."
        )

        self._solver_args = QLineEdit(shlex.join(settings.solver_args), self)
        self._solver_args.setPlaceholderText("Passed to the solver as written")

        form = QFormLayout()
        form.addRow("Solver", self._verifier)
        form.addRow("Time limit", self._timeout)
        form.addRow("Extra arguments", self._solver_args)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText(accept_text)
        buttons.accepted.connect(self._accept_if_valid)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

        self._settings: Optional[VerifySettings] = None

    def edit(self) -> Optional[VerifySettings]:
        """Shows the dialog. Returns the chosen settings, or None if cancelled."""
        if self.exec() != int(QDialog.DialogCode.Accepted):
            return None
        return self._settings

    def _accept_if_valid(self) -> None:
        settings = self._read_settings()
        if settings is not None:
            self._settings = settings
            self.accept()

    def _read_settings(self) -> Optional[VerifySettings]:
        """The settings entered, or None after telling the user what is wrong."""
        solver = self._verifier.selected_verifier()
        if solver is None:
            return self._invalid("Please choose a solver.")
        if not solver.is_file():
            return self._invalid(f"Solver not found: {solver}")

        try:
            solver_args = tuple(shlex.split(self._solver_args.text()))
        except ValueError as error:
            return self._invalid(f"The extra arguments can't be read: {error}")

        return VerifySettings(
            solver=solver,
            timeout=self._timeout.value() or None,
            solver_args=solver_args,
        )

    def _invalid(self, message: str) -> None:
        show_user_error(message, title="Verify", parent=self)
        return None
