import re
from typing import Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QLineEdit, QWidget

from vehicle_gui.project.ResourceChoices import ParameterValue
from vehicle_gui.theme.stylesheet import set_style_property


class ParameterField(QLineEdit):
    """
    Enters a parameter's value. The value is read when editing finishes; if it
    isn't a value of the parameter's type, the field is marked and says why.
    A required parameter, one that can't be inferred, is marked while empty.
    """

    value_changed = pyqtSignal(object)  # The new value, or None if cleared.

    def __init__(self, type_text: str, required: bool, parent: QWidget | None = None):
        super().__init__(parent)
        self._type_text = type_text
        self._required = required
        self.setPlaceholderText(f"A value of type {type_text}" if required else "Inferred from the datasets if left empty")
        self.editingFinished.connect(self._read_value)
        self.textChanged.connect(self._show_missing)
        self._show_missing()

    def show_value(self, value: Optional[ParameterValue]) -> None:
        self.setText("" if value is None else _format(value))
        self._show_problem(None)

    def _read_value(self) -> None:
        text = self.text().strip()
        if not text:
            self._show_problem(None)
            self.value_changed.emit(None)
            return
        try:
            value = parse_parameter(text, self._type_text)
        except ValueError as error:
            self._show_problem(str(error))
            return
        self._show_problem(None)
        self.value_changed.emit(value)

    def _show_missing(self) -> None:
        set_style_property(self, "missing", self._required and not self.text().strip())

    def _show_problem(self, problem: Optional[str]) -> None:
        self.setToolTip(problem or "")
        set_style_property(self, "invalid", problem is not None)


def parse_parameter(text: str, type_text: str) -> ParameterValue:
    """
    Reads a value of a parameter's type.

    :raises ValueError: saying what was expected, if it isn't one.
    """
    type_text = type_text.strip()
    if type_text in ("Real", "Rat"):
        try:
            return float(text)
        except ValueError:
            raise ValueError("Expected a number, e.g. 0.1") from None
    if type_text == "Bool":
        if text.lower() not in ("true", "false"):
            raise ValueError("Expected True or False")
        return text.lower() == "true"
    if type_text in ("Nat", "Int"):
        value = _integer(text)
        if type_text == "Nat" and value < 0:
            raise ValueError("Expected a whole number that is 0 or more")
        return value
    index = re.fullmatch(r"Index (\d+)", type_text)
    if index:
        size = int(index.group(1))
        value = _integer(text)
        if not 0 <= value < size:
            raise ValueError(f"Expected a whole number from 0 to {size - 1}")
        return value
    raise ValueError(f"Parameters of type {type_text} can't be entered here yet")


def _integer(text: str) -> int:
    try:
        return int(text)
    except ValueError:
        raise ValueError("Expected a whole number") from None


def _format(value: ParameterValue) -> str:
    return str(value) if not isinstance(value, bool) else ("True" if value else "False")
