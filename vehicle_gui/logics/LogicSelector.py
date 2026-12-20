from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QComboBox, QLabel, QVBoxLayout, QWidget
from vehicle_lang.common.compiler.list import LogicSummary

from vehicle_gui.components.declaration_field import DECLARATION_SPACING, declaration_field
from vehicle_gui.logics.logic_help import logic_description
from vehicle_gui.project.LogicChoice import LogicChoice
from vehicle_gui.specification.ParameterField import ParameterField
from vehicle_gui.theme.stylesheet import clear_layout, settle_layout


class LogicSelector(QWidget):
    """
    Chooses a differentiable logic, out of those the specification can use,
    and enters values for its parameters, a field for each as on the Spec
    page. Used wherever properties are turned into a loss: training and
    search.

    `required` says whether every parameter needs a value, as in search, or
    whether one can be left out, as in training, where it then becomes an
    argument of the loss function; `if_empty` says what leaving one empty
    means.
    """

    choice_changed = pyqtSignal(object)  # LogicChoice

    def __init__(self, required: bool, if_empty: str = "", parent: QWidget | None = None):
        super().__init__(parent)
        self._required = required
        self._if_empty = if_empty
        self._logics: list[LogicSummary] = []
        self._choice = LogicChoice()
        self._fields: dict[str, ParameterField] = {}
        self._fields_for: Optional[LogicSummary] = None

        self._picker = QComboBox()
        self._picker.setObjectName("LogicPicker")
        self._description = QLabel()
        self._description.setObjectName("CardNote")
        self._description.setWordWrap(True)
        self._parameters = QVBoxLayout()
        self._parameters.setSpacing(DECLARATION_SPACING)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addWidget(self._picker)
        layout.addWidget(self._description)
        layout.addSpacing(6)
        layout.addLayout(self._parameters)

        self._picker.activated.connect(self._on_logic_picked)

    @property
    def choice(self) -> LogicChoice:
        return self._choice

    def logic(self) -> Optional[LogicSummary]:
        """The logic in use: the one chosen if the specification has it, else the default."""
        return self._choice.resolve(self._logics)

    def show_logics(self, logics: list[LogicSummary]) -> None:
        """The logics the specification can use, built in or declared in it."""
        self._logics = list(logics)
        self._show()

    def show_choice(self, choice: LogicChoice) -> None:
        self._choice = choice
        self._show()

    def _show(self) -> None:
        logic = self.logic()
        self._picker.clear()
        for each in self._logics:
            self._picker.addItem(each.name, each.name)
            self._picker.setItemData(self._picker.count() - 1, logic_description(each), Qt.ItemDataRole.ToolTipRole)
        self._picker.setEnabled(bool(self._logics))
        if logic is not None:
            self._picker.setCurrentIndex(self._picker.findData(logic.name))
        self._description.setText(logic_description(logic) if logic is not None else "")
        self._description.setVisible(logic is not None)
        self._show_parameters(logic)
        # Else the new fields are drawn squeezed for a frame, leaving a smear above them.
        settle_layout(self.layout())

    def _show_parameters(self, logic: Optional[LogicSummary]) -> None:
        if logic != self._fields_for:
            self._build_fields(logic)
        for name, field in self._fields.items():
            if not field.hasFocus():  # Don't overwrite what is being typed.
                field.show_value(self._choice.value(name))

    def _build_fields(self, logic: Optional[LogicSummary]) -> None:
        clear_layout(self._parameters)
        self._fields = {}
        self._fields_for = logic
        parameters = logic.parameters if logic is not None else []
        for parameter in parameters:
            field = ParameterField(parameter.typeText, required=self._required, if_empty=self._if_empty)
            field.value_changed.connect(lambda value, name=parameter.name: self._on_value_entered(name, value))
            self._parameters.addLayout(declaration_field(parameter.name, parameter.typeText, field))
            self._fields[parameter.name] = field

    def _on_logic_picked(self, index: int) -> None:
        name = self._picker.itemData(index)
        if name is not None and name != self._choice.logic:
            self._change(self._choice.with_logic(name))

    def _on_value_entered(self, parameter: str, value: Optional[str]) -> None:
        if value != self._choice.value(parameter):
            self._change(self._choice.with_value(parameter, value))

    def _change(self, choice: LogicChoice) -> None:
        self._choice = choice
        self._show()
        self.choice_changed.emit(choice)

