from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QTimer, pyqtSignal
from PyQt6.QtWidgets import QVBoxLayout, QWidget
from vehicle_lang.list import SpecificationSummary
from vehicle_lang.verify import PropertyAddress

from vehicle_gui.verification.OutOfDateBanner import OutOfDateBanner
from vehicle_gui.verification.property_source import property_source
from vehicle_gui.verification.PropertyHeader import PropertyHeader
from vehicle_gui.verification.result.ResultView import ResultView
from vehicle_gui.verification.VerificationResults import VerificationResults
from vehicle_gui.verification.WitnessRendering import WitnessRendering


class PropertyPanel(QWidget):
    """
    The right of the Verify page: the chosen property's header and its
    result, and a banner if the results may be out of date.
    """

    verify_requested = pyqtSignal(str)  # A property's name.
    reverify_all_requested = pyqtSignal()
    longer_limit_requested = pyqtSignal(str)
    stop_requested = pyqtSignal()
    line_requested = pyqtSignal(int)
    address_chosen = pyqtSignal(object)  # PropertyAddress

    def __init__(self, results: VerificationResults, rendering: WitnessRendering, parent: QWidget | None = None):
        super().__init__(parent)
        self._results = results
        self._address: Optional[PropertyAddress] = None
        self._specification_text = ""
        self._file_name = ""
        self._can_verify = True

        self._banner = OutOfDateBanner()
        self._banner.reverify_requested.connect(self.reverify_all_requested)
        self._header = PropertyHeader()
        self._header.verify_requested.connect(self.verify_requested)
        self._header.stop_requested.connect(self.stop_requested)
        self._header.line_requested.connect(self.line_requested)
        self._rendering = rendering
        self._result = ResultView(results, rendering)
        self._result.verify_requested.connect(self.verify_requested)
        self._result.longer_limit_requested.connect(self.longer_limit_requested)
        self._result.address_chosen.connect(self.address_chosen)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        layout.addWidget(self._banner)
        layout.addWidget(self._header)
        layout.addWidget(self._result, 1)

        # Updates elapsed times while the chosen property is being verified.
        self._ticker = QTimer(self)
        self._ticker.setInterval(1000)
        self._ticker.timeout.connect(self._refresh)
        results.changed.connect(self._refresh)
        rendering.changed.connect(self._refresh)
        self._refresh()

    def show_specification(self, path: Optional[Path], summary: Optional[SpecificationSummary]) -> None:
        """The specification the results are for, to show properties' definitions from."""
        self._file_name = path.name if path is not None else ""
        try:
            self._specification_text = path.read_text(encoding="utf-8") if path is not None else ""
        except OSError:
            self._specification_text = ""
        self._result.set_network_count(len(summary.networks) if summary is not None else 0)
        self._rendering.show_specification(self._specification_text, summary)

    def set_can_verify(self, can_verify: bool) -> None:
        """Whether a verification could be started now, i.e. none is running."""
        self._can_verify = can_verify
        self._banner.set_can_verify(can_verify)
        self._result.set_can_verify(can_verify)
        self._refresh()

    def show_address(self, address: PropertyAddress) -> None:
        self._address = address
        self._refresh()

    def _refresh(self) -> None:
        self._banner.show_specification(self._file_name)
        self._banner.setVisible(self._results.out_of_date)
        address = self._address
        if address is None or self._results.summary(address.propertyName) is None:
            return
        summary = self._results.summary(address.propertyName)
        line = summary.provenance.lineno
        source = property_source(self._specification_text, address.propertyName, line)
        self._header.show_address(self._results, address, source, line, self._can_verify)
        self._result.show_address(address)
        if self._results.status(address).is_active:
            self._ticker.start()
        else:
            self._ticker.stop()
