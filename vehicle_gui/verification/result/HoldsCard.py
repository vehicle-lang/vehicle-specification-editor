from PyQt6.QtWidgets import QWidget

from vehicle_gui.verification.PropertyResult import PropertyResult
from vehicle_gui.verification.result.ResultCard import CentredMessage, ResultCard
from vehicle_gui.verification.result.WitnessButtons import WitnessButtons
from vehicle_gui.verification.result.WitnessView import WitnessView
from vehicle_gui.verification.WitnessRendering import WitnessRendering
from vehicle_gui.verification.Status import Status


class HoldsCard(ResultCard):
    """A property that holds. For an `exists` property, the values that make it true."""

    def __init__(self, rendering: WitnessRendering, parent: QWidget | None = None):
        super().__init__(parent=parent)
        self._message = CentredMessage()
        self._message.show_badge(Status.HOLDS)
        self._witness = WitnessView(rendering)
        self._buttons = WitnessButtons()
        self._message.extra.addWidget(self._witness)
        self._message.extra.addWidget(self._buttons)
        self.body.addWidget(self._message)

    def show_result(self, name: str, property_name: str, result: PropertyResult, network_count: int) -> None:
        """`name` is the property's (or sub-property's) name as rich text; `property_name` the property's."""
        self._message.heading.setText(f"{name} holds")
        if result.witness:
            self._message.text.setText(f"{result.solver} found values that make {name} true.")
            self._witness.show_witness(property_name, result.witness)
            self._buttons.show_witness(result.witness, f"{property_name}-witness.json")
            self._witness.show()
            self._buttons.show()
        else:
            networks = "this network" if network_count == 1 else "these networks"
            self._message.text.setText(f"{result.solver} proved that no counter-example exists for {networks}.")
            self._witness.hide()
            self._buttons.hide()
