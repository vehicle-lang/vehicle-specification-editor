from pathlib import Path
from typing import Optional

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QWidget
from vehicle_lang.common.compiler.list import SpecificationSummary

from vehicle_gui.components.Card import Card
from vehicle_gui.generated.CodeView import CodeView
from vehicle_gui.generated.GeneratedSourcePage import GeneratedSourcePage, SourceWording
from vehicle_gui.generated.SourceKey import SourceKey
from vehicle_gui.logics.LogicSelector import LogicSelector
from vehicle_gui.project.LogicChoice import LogicChoice
from vehicle_gui.training.ReadOnlyBanner import ReadOnlyBanner

GENERATE_LOSS = "vehicle_gui.training.generate_loss"

_WORDING = SourceWording(
    nothing="No loss function to show",
    nothing_text="The loss function appears here once the specification is saved and type-checks.",
    loading="Generating the loss function",
    loading_text="Vehicle is compiling the specification's properties into a loss function.",
    failure="Vehicle couldn't generate the loss function",
    card_title="Generated loss function",
)


class TrainingPage(GeneratedSourcePage):
    """
    The Training page: the Python loss function Vehicle generates from the
    saved specification, to read, under a warning that training happens in
    Python, not here.

    The logic, and values for its parameters, are chosen beside it; values
    left out become arguments of the loss function.
    """

    logic_choice_changed = pyqtSignal(object)  # LogicChoice

    def __init__(self, parent: QWidget | None = None):
        self._logic = LogicSelector(required=False, if_empty="An argument of the loss function if left empty")
        side = Card("Logic", help_text=_LOGIC_HELP)
        side.body.addWidget(self._logic)
        super().__init__(_WORDING, CodeView("python"), side, banner=ReadOnlyBanner(), parent=parent)
        self.setObjectName("TrainingPage")
        self._logic.choice_changed.connect(self._on_logic_chosen)

    def show_specification(self, path: Optional[Path], summary: Optional[SpecificationSummary]) -> None:
        self._logic.show_logics(summary.logics if summary is not None else [])
        super().show_specification(path, summary)

    def show_logic_choice(self, choice: LogicChoice) -> None:
        """The logic and values chosen for the specification before, e.g. as saved with it."""
        self._logic.show_choice(choice)
        self._refresh()

    def _key(self, path: Path, summary: SpecificationSummary) -> Optional[SourceKey]:
        logic = self._logic.logic()
        if logic is None:
            return None
        values = sorted(self._logic.choice.values_for(logic).items())
        return SourceKey.of(GENERATE_LOSS, path, [logic.name, *(f"{name}={value}" for name, value in values)])

    def _on_logic_chosen(self, choice: LogicChoice) -> None:
        self.logic_choice_changed.emit(choice)
        self._refresh()


_LOGIC_HELP = (
    "The differentiable logic that turns the properties into a loss: Vehicle's built-in logics and any "
    "declared in the specification. In Python, pass the same one to load_specification, e.g. "
    "logic=CustomDifferentiableLogic(\"QLLAdditive\", qllTemperature=1).\n\n"
    "A parameter given a value here is fixed in the loss function. One left empty becomes an argument "
    "of the loss function, so its value can change during training."
)
