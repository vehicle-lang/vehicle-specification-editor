from itertools import product

from PyQt6.QtCore import QTimer, Qt, pyqtSignal
from PyQt6.QtGui import QPainter, QPen
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSizePolicy, QStyle, QVBoxLayout, QWidget
from vehicle_gui.verification.VerificationModel import VerificationModel
from vehicle_gui.verification.VerifySettingsDialog import VerifySettingsDialog
from vehicle_lang.list import PropertySummary
from vehicle_lang.verify import MultiPropertyFinish, MultiPropertyStart, PropertyAddress, PropertyFinish, PropertyStart, QueryError


def _verify_properties(model: VerificationModel, parent: QWidget, properties: list[str]) -> None:
    settings = VerifySettingsDialog(parent, model.project.load_verify_settings()).edit()
    if settings is not None:
        model.project.save_verify_settings(settings)
        model.run_verification(properties, settings)


def _address_key(property_address: PropertyAddress) -> tuple[str, tuple[int, ...]]:
    return (
        property_address.propertyName,
        tuple(property_address.propertyIndices),
    )


def _address_label(property_address: PropertyAddress) -> str:
    if not property_address.propertyIndices:
        return property_address.propertyName
    indices = ",".join(str(i) for i in property_address.propertyIndices)
    return f"{property_address.propertyName}[{indices}]"


class _StatusLabel(QLabel):
    def __init__(self) -> None:
        super().__init__("")
        self._angle = 0
        self._timer = QTimer(self)
        self._timer.setInterval(80)
        self._timer.timeout.connect(self._advance)
        self.setFixedSize(16, 16)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)

    def start(self) -> None:
        self.clear()
        self.setToolTip("Verification in progress")
        self._angle = 0
        self._timer.start()
        self.update()

    def stop(self) -> None:
        self._timer.stop()
        self.update()

    def _advance(self) -> None:
        self._angle = (self._angle + 30) % 360
        self.update()

    def paintEvent(self, event) -> None:
        if not self._timer.isActive():
            super().paintEvent(event)
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(self.palette().color(self.foregroundRole()), 2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawArc(2, 2, 12, 12, self._angle * 16, 250 * 16)


class _PropertyRow(QFrame):
    """Single clickable row for a property name."""

    clicked = pyqtSignal(object)

    def __init__(
        self,
        model: VerificationModel,
        property_address: PropertyAddress,
        selectable: bool = True,
    ):
        super().__init__()
        self._model = model
        self.property_address = property_address
        self._selectable = selectable
        # self.setFrameStyle(QFrame.Shape.Box)
        # self.setLineWidth(1)

        self.setObjectName("propertyRow")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        label = QLabel(_address_label(property_address))
        label.setWordWrap(True)
        label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(label, 1)

        self._status_label = _StatusLabel()
        layout.addWidget(self._status_label, 0)

        if not property_address.propertyIndices:
            self.attack_button = QPushButton("Attack")
            self.attack_button.setDisabled(True)
            self.verify_button = QPushButton("Verify")
            self.verify_button.clicked.connect(self._on_verify_clicked)
            layout.addWidget(self.attack_button)
            layout.addWidget(self.verify_button)

        self.set_selected(False)

    def set_verify_enabled(self, enabled: bool) -> None:
        verify_button = getattr(self, "verify_button", None)
        if verify_button is not None:
            verify_button.setEnabled(enabled)

    def mousePressEvent(self, event):
        if self._selectable:
            self.clicked.emit(self.property_address)
        super().mousePressEvent(event)

    def set_selected(self, selected: bool) -> None:
        if selected:
            self.setStyleSheet(
                "QFrame#propertyRow {"
                "  border: 1px solid #6ea2ff;"
                "  border-radius: 4px;"
                "  background-color: #eaf1ff;"
                "}"
            )
        else:
            self.setStyleSheet(
                "QFrame#propertyRow {"
                "  border: 1px solid #cfcfcf;"
                "  border-radius: 4px;"
                "  background-color: #ffffff;"
                "}"
            )

    def clear_status(self) -> None:
        self._status_label.stop()
        self._status_label.clear()
        self._status_label.setToolTip("")

    def set_running(self) -> None:
        self._status_label.start()

    def set_incomplete(self) -> None:
        self._status_label.stop()
        self._status_label.clear()
        self._status_label.setText("?")
        self._status_label.setToolTip("Verification did not complete")

    def set_result(self, verified: bool) -> None:
        self._status_label.stop()
        self._status_label.setToolTip("")
        icon_kind = (
            QStyle.StandardPixmap.SP_DialogApplyButton
            if verified
            else QStyle.StandardPixmap.SP_DialogCancelButton
        )
        icon = self.style().standardIcon(icon_kind)
        if icon.isNull():
            self._status_label.clear()
            self._status_label.setText("v" if verified else "x")
        else:
            self._status_label.setText("")
            self._status_label.setPixmap(icon.pixmap(14, 14))

    def _on_verify_clicked(self) -> None:
        _verify_properties(self._model, self, [self.property_address.propertyName])

class ActivePropertiesWidget(QWidget):
    """Scrollable single-selection property list for the Verification tab."""

    property_activated = pyqtSignal(object)

    def __init__(self, model:VerificationModel, parent: QWidget | None = None):
        super().__init__(parent)
        self._model = model
        self._rows: dict[tuple[str, tuple[int, ...]], _PropertyRow] = {}
        self._group_rows: dict[str, _PropertyRow] = {}
        self._group_results: dict[str, dict[tuple[str, tuple[int, ...]], bool]] = {}
        self._addresses: dict[tuple[str, tuple[int, ...]], PropertyAddress] = {}
        self._selected_property_key: tuple[str, tuple[int, ...]] | None = None
        self._running_property_keys: set[tuple[str, tuple[int, ...]]] = set()

        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)

        self.attack_all_button = QPushButton("Attack all")
        self.attack_all_button.setDisabled(True)
        self.verify_all_button = QPushButton("Verify all")
        self.verify_all_button.clicked.connect(self._on_verify_all_clicked)
        buttons_layout = QHBoxLayout()
        buttons_layout.addWidget(self.attack_all_button)
        buttons_layout.addWidget(self.verify_all_button)

        self._content = QWidget()
        self._layout = QVBoxLayout(self._content)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(6)
        self._layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self._scroll_area = QScrollArea()
        self._scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll_area.setWidgetResizable(True)
        self._scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll_area.setWidget(self._content)

        container_layout = QVBoxLayout(self)
        container_layout.setContentsMargins(0, 0, 0, 0)
        container_layout.setSpacing(6)
        container_layout.addLayout(buttons_layout)
        container_layout.addWidget(self._scroll_area)

        addresses = []
        for summary in self._model.get_properties():
            summary_addresses = summary.addresses()
            if summary.dimensions:
                group_row = _PropertyRow(model, PropertyAddress(summary.name, ()), selectable=False)
                self._group_rows[summary.name] = group_row
                self._layout.addWidget(group_row)
            for address in summary_addresses:
                key = _address_key(address)
                row = _PropertyRow(model, address)
                row.clicked.connect(self._on_row_clicked)
                self._layout.addWidget(row)
                self._rows[key] = row
                self._addresses[key] = address
                addresses.append(address)

        self.set_selected_property(addresses[0] if addresses else None)

        self._model.signals.multiPropertyStart.connect(self._on_multi_property_start)
        self._model.signals.multiPropertyEnd.connect(self._on_multi_property_end)
        self._model.signals.propertyStart.connect(self._on_property_start)
        self._model.signals.propertyEnd.connect(self._on_property_end)
        self._model.signals.queryError.connect(self._on_query_error)
        self._model.signals.run_state_changed.connect(self._on_run_state_changed)

    def set_selected_property(self, property_address: PropertyAddress | None) -> None:
        key = _address_key(property_address) if property_address is not None else None
        self._selected_property_key = key if key in self._rows else None
        for row_key, row in self._rows.items():
            row.set_selected(row_key == self._selected_property_key)

    def selected_property(self) -> PropertyAddress | None:
        if self._selected_property_key is None:
            return None
        return self._addresses.get(self._selected_property_key)

    def has_property(self, property_address: PropertyAddress) -> bool:
        return _address_key(property_address) in self._rows

    def reset_statuses(self) -> None:
        self._running_property_keys.clear()
        self._group_results.clear()
        for row in (*self._rows.values(), *self._group_rows.values()):
            row.clear_status()

    def set_property_running(self, property_address: PropertyAddress) -> None:
        key = _address_key(property_address)
        row = self._rows.get(key)
        if row is None:
            return

        self._running_property_keys.add(key)
        row.set_running()

    def set_property_result(self, property_address: PropertyAddress, verified: bool) -> None:
        key = _address_key(property_address)
        row = self._rows.get(key)
        if row is None:
            return

        self._running_property_keys.discard(key)
        row.set_result(verified)
    def _on_multi_property_start(self, event: MultiPropertyStart) -> None:
        name = event.propertyName
        for key, row in self._rows.items():
            if key[0] == name:
                self._running_property_keys.discard(key)
                row.clear_status()
        group_row = self._group_rows.get(name)
        if group_row is not None:
            self._group_results[name] = {}
            group_row.set_running()

    def _on_property_start(self, event: PropertyStart) -> None:
        self.set_property_running(event.propertyAddress)

    def _on_property_end(self, event: PropertyFinish) -> None:
        address = event.propertyAddress
        key = _address_key(address)
        self.set_property_result(address, event.verified)
        if address.propertyName in self._group_results and key in self._rows:
            self._group_results[address.propertyName][key] = event.verified

    def _on_query_error(self, event: QueryError) -> None:
        # The property cannot be decided. Its group, if any, is then marked
        # incomplete at MultiPropertyFinish, as this property has no result.
        key = _address_key(event.queryAddress.property)
        row = self._rows.get(key)
        if row is not None:
            self._running_property_keys.discard(key)
            row.set_incomplete()
            row.setToolTip(event.errorMessage)

    def _on_run_state_changed(self, running: bool) -> None:
        self.verify_all_button.setEnabled(not running)
        for row in (*self._rows.values(), *self._group_rows.values()):
            row.set_verify_enabled(not running)
        if not running:
            # Anything still marked as running was interrupted, e.g. by Stop.
            for key in self._running_property_keys:
                self._rows[key].set_incomplete()
            self._running_property_keys.clear()
            for name in self._group_results:
                self._group_rows[name].set_incomplete()
            self._group_results.clear()

    def _on_multi_property_end(self, event: MultiPropertyFinish) -> None:
        name = event.propertyName
        group_row = self._group_rows.get(name)
        expected = {key for key in self._rows if key[0] == name}
        if group_row is not None and name in self._group_results:
            results = self._group_results.pop(name)
            if expected and results.keys() == expected:
                group_row.set_result(all(results.values()))
            else:
                group_row.set_incomplete()
        for key in expected & self._running_property_keys:
            self._running_property_keys.discard(key)
            self._rows[key].set_incomplete()

    def _on_verify_all_clicked(self):
        properties = [property.name for property in self._model.get_properties()]
        _verify_properties(self._model, self, properties)

    def _on_row_clicked(self, property_address: PropertyAddress) -> None:
        self.set_selected_property(property_address)
        self.property_activated.emit(property_address)
