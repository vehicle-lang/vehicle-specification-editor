from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget
from vehicle_lang.verification import PropertyAddress

from vehicle_gui.components.ElidedLabel import ElidedLabel
from vehicle_gui.components.StopButton import StopButton
from vehicle_gui.theme.stylesheet import link, mono_font, set_style_property
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.VerificationResults import VerificationResults, display_name
from vehicle_gui.verification.wording import group_subtitle, subtitle


class PropertyHeader(QFrame):
    """
    The top of the chosen property: its name, status and what was found,
    its actions, and its definition with a link to it in the editor.
    """

    verify_requested = pyqtSignal(str)  # The property's name.
    stop_requested = pyqtSignal()
    line_requested = pyqtSignal(int)  # Counted from 1.

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("PropertyHeader")
        self._name = QLabel()
        self._name.setObjectName("PropertyName")
        self._name.setFont(mono_font(18))
        self._pill = QLabel()
        self._pill.setObjectName("StatusPill")
        self._subtitle = QLabel()
        self._subtitle.setObjectName("PropertySubtitle")
        self._verify = QPushButton()
        self._verify.setProperty("variant", "secondary")
        self._verify.clicked.connect(lambda: self.verify_requested.emit(self._property_name))
        self._stop = StopButton()
        self._stop.clicked.connect(self.stop_requested)

        self._source = ElidedLabel()
        self._source.setObjectName("PropertySource")
        self._source.setFont(mono_font(13))
        self._line = QLabel()
        self._line.setObjectName("PropertyLine")
        self._line.linkActivated.connect(lambda line: self.line_requested.emit(int(line)))
        self._source_row = QFrame()
        self._source_row.setObjectName("PropertySourceRow")
        source_layout = QHBoxLayout(self._source_row)
        source_layout.setContentsMargins(10, 7, 10, 7)
        source_layout.setSpacing(10)
        source_layout.addWidget(self._source, 1)
        source_layout.addWidget(self._line)

        title = QHBoxLayout()
        title.setSpacing(10)
        title.addWidget(self._name)
        title.addWidget(self._pill, alignment=Qt.AlignmentFlag.AlignVCenter)
        title.addWidget(self._subtitle)
        title.addStretch()
        title.addWidget(self._stop)
        title.addWidget(self._verify)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addLayout(title)
        layout.addWidget(self._source_row)
        self._property_name = ""

    def show_address(
        self,
        results: VerificationResults,
        address: PropertyAddress,
        source: Optional[str],
        line: Optional[int],
        can_verify: bool,
    ) -> None:
        self._property_name = address.propertyName
        is_group = results.is_group_address(address)
        status = results.status(address)
        self._name.setText(display_name(address))
        self._pill.setText(status.label)
        set_style_property(self._pill, "status", status.name)
        if is_group:
            self._subtitle.setText(group_subtitle(results.group_counts(address.propertyName), status))
        else:
            self._subtitle.setText(subtitle(results.result(address)))
        self._subtitle.setVisible(bool(self._subtitle.text()))

        self._verify.setText(_verify_label(results, address, status))
        self._verify.setEnabled(can_verify)
        self._stop.setVisible(status.is_active)

        self._source.set_full_text(source or "")
        self._line.setText(link(str(line), f"Line {line} ↗") if line is not None else "")
        self._source_row.setVisible(bool(source))


def _verify_label(results: VerificationResults, address: PropertyAddress, status: Status) -> str:
    verb = "Verify" if status is Status.NOT_CHECKED else "Re-verify"
    if address.propertyIndices:
        # Sub-properties are verified together.
        return f"{verb} {address.propertyName}"
    if results.is_group(address.propertyName):
        count = len(results.sub_properties(address.propertyName))
        return f"{verb} all {count}" if count else verb
    return verb
