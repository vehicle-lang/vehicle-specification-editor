from PyQt6.QtWidgets import QWidget

from vehicle_gui.verification.evidence import has_values
from vehicle_gui.verification.PropertyResult import PropertyResult
from vehicle_gui.verification.result.EvidenceView import EvidenceView
from vehicle_gui.verification.result.ResultCard import CentredMessage, ResultCard
from vehicle_gui.verification.WitnessRendering import WitnessRendering
from vehicle_gui.verification.Status import Status


class HoldsCard(ResultCard):
    """A property that holds. For an `exists` property, the values that make it true, for each `exists` if several."""

    def __init__(self, rendering: WitnessRendering, parent: QWidget | None = None):
        super().__init__(parent=parent)
        self._message = CentredMessage()
        self._message.show_badge(Status.HOLDS)
        self._evidence = EvidenceView(rendering)
        self._message.extra.addWidget(self._evidence)
        self.body.addWidget(self._message)

    def show_result(self, name: str, property_name: str, result: PropertyResult, network_count: int) -> None:
        """`name` is the property's (or sub-property's) name as rich text; `property_name` the property's."""
        self._message.heading.setText(f"{name} holds")
        evidence = result.evidence
        if not has_values(evidence):
            networks = "this network" if network_count == 1 else "these networks"
            self._message.text.setText(f"{result.solver} proved that no counter-example exists for {networks}.")
        elif len(evidence) == 1:
            self._message.text.setText(f"{result.solver} found values that make {name} true.")
        else:
            self._message.text.setText(f"{result.solver} needed all of these together to show that {name} holds.")
        self._evidence.show_evidence(evidence, property_name)
        self._evidence.setVisible(has_values(evidence))
