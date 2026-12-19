from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QStackedWidget, QWidget
from vehicle_lang.verification import PropertyAddress

from vehicle_gui.verification.result.FailsCard import FailsCard
from vehicle_gui.verification.result.GroupCard import GroupCard
from vehicle_gui.verification.result.HoldsCard import HoldsCard
from vehicle_gui.verification.result.NotCheckedCard import NotCheckedCard
from vehicle_gui.verification.result.RunningCard import RunningCard
from vehicle_gui.verification.result.UndecidedCard import UndecidedCard
from vehicle_gui.theme.stylesheet import code
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.VerificationResults import VerificationResults, display_name
from vehicle_gui.verification.WitnessRendering import WitnessRendering


class ResultView(QStackedWidget):
    """The Result tab: the card for the chosen property's state. Never mentions queries."""

    verify_requested = pyqtSignal(str)  # The property's name.
    longer_limit_requested = pyqtSignal(str)
    stop_requested = pyqtSignal()
    address_chosen = pyqtSignal(object)  # PropertyAddress

    def __init__(self, results: VerificationResults, rendering: WitnessRendering, parent: QWidget | None = None):
        super().__init__(parent)
        self._results = results
        self._network_count = 1
        self._name = ""

        self._not_checked = NotCheckedCard()
        self._running = RunningCard()
        self._holds = HoldsCard(rendering)
        self._fails = FailsCard(rendering)
        self._undecided = UndecidedCard()
        self._group = GroupCard()
        self._cards = (self._not_checked, self._running, self._holds, self._fails, self._undecided, self._group)
        for card in self._cards:
            self.addWidget(card)

        self._not_checked.verify_requested.connect(lambda: self.verify_requested.emit(self._name))
        self._undecided.verify_requested.connect(lambda: self.verify_requested.emit(self._name))
        self._undecided.longer_limit_requested.connect(lambda: self.longer_limit_requested.emit(self._name))
        self._group.longer_limit_requested.connect(lambda: self.longer_limit_requested.emit(self._name))
        self._group.address_chosen.connect(self.address_chosen)
        self._running.stop_requested.connect(self.stop_requested)

    def set_can_verify(self, can_verify: bool) -> None:
        for card in self._cards:
            card.set_can_verify(can_verify)

    def set_network_count(self, count: int) -> None:
        self._network_count = count

    def show_address(self, address: PropertyAddress) -> None:
        self._name = address.propertyName
        if self._results.is_group_address(address):
            self._group.show_group(self._results, address.propertyName)
            self.setCurrentWidget(self._group)
            return

        name = code(display_name(address))  # Rich text: the cards' labels show it as code.
        result = self._results.result(address)
        match result.status:
            case Status.NOT_CHECKED:
                self._not_checked.show_property(name)
                self.setCurrentWidget(self._not_checked)
            case Status.QUEUED | Status.VERIFYING:
                self._running.show_result(name, result)
                self.setCurrentWidget(self._running)
            case Status.HOLDS:
                self._holds.show_result(name, address.propertyName, result, self._network_count)
                self.setCurrentWidget(self._holds)
            case Status.FAILS:
                self._fails.show_result(name, address.propertyName, result)
                self.setCurrentWidget(self._fails)
            case Status.UNDECIDED:
                self._undecided.show_result(name, result)
                self.setCurrentWidget(self._undecided)
