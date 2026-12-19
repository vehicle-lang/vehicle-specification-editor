from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QTimer, pyqtSignal
from PyQt6.QtWidgets import QVBoxLayout, QWidget
from vehicle_lang.common.compiler.list import SpecificationSummary
from vehicle_lang.verification import PropertyAddress

from vehicle_gui.verification.details.DetailsView import DetailsView
from vehicle_gui.verification.OutOfDateBanner import OutOfDateBanner
from vehicle_gui.verification.property_source import property_source
from vehicle_gui.verification.PropertyBody import PropertyBody
from vehicle_gui.verification.PropertyHeader import PropertyHeader
from vehicle_gui.verification.result.ResultView import ResultView
from vehicle_gui.verification.VerificationResults import VerificationResults
from vehicle_gui.verification.WitnessRendering import WitnessRendering


class PropertyPanel(QWidget):
    """
    The right of the Verify page: the chosen property's header, its Result
    and Details, and a banner if the results may be out of date.
    """

    verify_requested = pyqtSignal(str)  # A property's name.
    longer_limit_requested = pyqtSignal(str)
    stop_requested = pyqtSignal()
    line_requested = pyqtSignal(int)
    address_chosen = pyqtSignal(object)  # PropertyAddress

    def __init__(self, results: VerificationResults, rendering: WitnessRendering, parent: QWidget | None = None):
        super().__init__(parent)
        self._results = results
        self._address: Optional[PropertyAddress] = None
        self._specification_text = ""
        self._can_verify = True

        self._banner = OutOfDateBanner()
        self._banner.clear_requested.connect(results.reset)
        self._header = PropertyHeader()
        self._header.verify_requested.connect(self.verify_requested)
        self._header.stop_requested.connect(self.stop_requested)
        self._header.line_requested.connect(self.line_requested)
        self._result = ResultView(results, rendering)
        self._result.verify_requested.connect(self.verify_requested)
        self._result.longer_limit_requested.connect(self.longer_limit_requested)
        self._result.address_chosen.connect(self.address_chosen)
        self._result.stop_requested.connect(self.stop_requested)
        self._details = DetailsView(results)
        # Details replaces the result, rather than squeezing it aside.
        self._body = PropertyBody(self._result, self._details)
        self._body.tab_changed.connect(lambda _tab: self._refresh())
        self._details.result_requested.connect(lambda: self._body.show_tab(PropertyBody.RESULT_TAB))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        layout.addWidget(self._banner)
        layout.addWidget(self._header)
        layout.addWidget(self._body, 1)

        # Updates elapsed times while the chosen property is being verified.
        self._ticker = QTimer(self)
        self._ticker.setInterval(1000)
        self._ticker.timeout.connect(self._refresh)
        results.changed.connect(self._refresh)
        rendering.changed.connect(self._refresh)
        self._refresh()

    def show_specification(self, path: Optional[Path], summary: Optional[SpecificationSummary]) -> None:
        """The specification the results are for, to show properties' definitions from."""
        try:
            self._specification_text = path.read_text(encoding="utf-8") if path is not None else ""
        except OSError:
            self._specification_text = ""
        self._result.set_network_count(len(summary.networks) if summary is not None else 0)

    def set_can_verify(self, can_verify: bool) -> None:
        """Whether a verification could be started now, i.e. none is running."""
        self._can_verify = can_verify
        self._banner.set_can_verify(can_verify)
        self._result.set_can_verify(can_verify)
        self._refresh()

    def set_cache(self, cache: Optional[Path]) -> None:
        """The specification's verification cache, which holds the plans the Details tab draws."""
        self._details.set_cache(cache)
        self._refresh()

    def show_address(self, address: PropertyAddress) -> None:
        self._address = address
        self._refresh()

    def _refresh(self) -> None:
        address = self._address
        name = address.propertyName if address is not None else None
        self._banner.show_changes(
            name,
            self._results.changes(name) if name is not None else [],
            [other for other in self._results.out_of_date() if other != name],
        )
        if address is None or self._results.summary(address.propertyName) is None:
            return
        summary = self._results.summary(address.propertyName)
        line = summary.provenance.lineno
        source = property_source(self._specification_text, address.propertyName, line)
        self._header.show_address(self._results, address, source, line, self._can_verify)
        self._body.set_details_enabled(not self._results.is_group_address(address))
        if self._body.tab == PropertyBody.DETAILS_TAB:
            self._details.show_address(address)
        else:
            self._result.show_address(address)
        if self._results.status(address).is_active:
            self._ticker.start()
        else:
            self._ticker.stop()
