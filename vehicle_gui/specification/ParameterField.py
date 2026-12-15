from typing import Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QLineEdit, QWidget
from vehicle_lang.error import VehicleUserError

from vehicle_gui.project.ResourceChoices import ParameterValue
from vehicle_gui.specification.resource_problems import problems_text
from vehicle_gui.theme.stylesheet import set_style_property


class ParameterField(QLineEdit):
    """
    Enters a parameter's value, which is taken when editing finishes. Vehicle
    reads it, and if it isn't a value of the parameter's type, the field is
    marked and says why. A required parameter is marked while empty; an
    optional one says what leaving it empty means.
    """

    value_changed = pyqtSignal(object)  # The new value, or None if cleared.

    def __init__(
        self,
        type_text: str,
        required: bool,
        if_empty: str = "Inferred from the datasets if left empty",
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._required = required
        self.setPlaceholderText(f"A value of type {type_text}" if required else if_empty)
        self.editingFinished.connect(self._take_value)
        self.textChanged.connect(self._show_missing)
        self._show_missing()

    def show_value(self, value: Optional[ParameterValue]) -> None:
        self.setText(value or "")

    def show_problems(self, problems: tuple[VehicleUserError, ...]) -> None:
        """What Vehicle found wrong with the value, if anything."""
        self.setToolTip(problems_text(problems))
        set_style_property(self, "invalid", bool(problems))

    def _take_value(self) -> None:
        self.value_changed.emit(self.text().strip() or None)

    def _show_missing(self) -> None:
        set_style_property(self, "missing", self._required and not self.text().strip())
