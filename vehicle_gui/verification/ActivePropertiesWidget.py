from PyQt6.QtCore import QTimer, Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QScrollArea, QSizePolicy, QStyle, QVBoxLayout, QWidget
import vehicle_lang


def _address_key(property_address: vehicle_lang.PropertyAddress) -> tuple[str, tuple[int, ...]]:
    return (
        property_address.propertyName,
        tuple(property_address.propertyIndices),
    )


def _address_label(property_address: vehicle_lang.PropertyAddress) -> str:
    if not property_address.propertyIndices:
        return property_address.propertyName
    indices = ",".join(str(i) for i in property_address.propertyIndices)
    return f"{property_address.propertyName}[{indices}]"


class _PropertyRow(QFrame):
    """Single clickable row for a property name."""

    clicked = pyqtSignal(object)

    def __init__(self, property_address: vehicle_lang.PropertyAddress, parent: QWidget | None = None):
        super().__init__(parent)
        self.property_address = property_address
        self._running = False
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

        self._status_label = QLabel("")
        self._status_label.setFixedWidth(16)
        self._status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._status_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(self._status_label, 0)

        self.set_selected(False)

    def mousePressEvent(self, event):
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
        self._running = False
        self._status_label.clear()

    def set_running(self, frame: str) -> None:
        self._running = True
        self._status_label.clear()
        self._status_label.setText(frame)

    def set_result(self, verified: bool) -> None:
        self._running = False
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


class ActivePropertiesWidget(QScrollArea):
    """Scrollable single-selection property list for the Verification tab."""

    property_activated = pyqtSignal(object)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._rows: dict[tuple[str, tuple[int, ...]], _PropertyRow] = {}
        self._addresses: dict[tuple[str, tuple[int, ...]], vehicle_lang.PropertyAddress] = {}
        self._selected_property_key: tuple[str, tuple[int, ...]] | None = None
        self._running_property_keys: set[tuple[str, tuple[int, ...]]] = set()
        self._spinner_frames = ["|", "/", "-", "\\"]
        self._spinner_index = 0

        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        self._spinner_timer = QTimer(self)
        self._spinner_timer.setInterval(120)
        self._spinner_timer.timeout.connect(self._advance_spinner)

        self._content = QWidget(self)
        self._layout = QVBoxLayout(self._content)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(6)
        self._layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.setWidget(self._content)

    def load_properties(
        self,
        property_addresses: list[vehicle_lang.PropertyAddress],
        selected: vehicle_lang.PropertyAddress | None = None,
    ) -> None:
        self._rows.clear()
        self._addresses.clear()
        self._selected_property_key = None
        self._running_property_keys.clear()
        self._spinner_timer.stop()
        self._spinner_index = 0

        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for property_address in property_addresses:
            key = _address_key(property_address)
            row = _PropertyRow(property_address, self._content)
            row.clicked.connect(self._on_row_clicked)
            self._layout.addWidget(row)
            self._rows[key] = row
            self._addresses[key] = property_address

        if selected and _address_key(selected) in self._rows:
            self.set_selected_property(selected)
        elif property_addresses:
            self.set_selected_property(property_addresses[0])

    def set_selected_property(self, property_address: vehicle_lang.PropertyAddress | None) -> None:
        key = _address_key(property_address) if property_address is not None else None
        self._selected_property_key = key if key in self._rows else None
        for row_key, row in self._rows.items():
            row.set_selected(row_key == self._selected_property_key)

    def selected_property(self) -> vehicle_lang.PropertyAddress | None:
        if self._selected_property_key is None:
            return None
        return self._addresses.get(self._selected_property_key)

    def has_property(self, property_address: vehicle_lang.PropertyAddress) -> bool:
        return _address_key(property_address) in self._rows

    def reset_statuses(self) -> None:
        self._running_property_keys.clear()
        self._spinner_timer.stop()
        self._spinner_index = 0
        for row in self._rows.values():
            row.clear_status()

    def set_property_running(self, property_address: vehicle_lang.PropertyAddress) -> None:
        key = _address_key(property_address)
        row = self._rows.get(key)
        if row is None:
            return

        self._running_property_keys.add(key)
        row.set_running(self._spinner_frames[self._spinner_index])
        if not self._spinner_timer.isActive():
            self._spinner_timer.start()

    def set_property_result(self, property_address: vehicle_lang.PropertyAddress, verified: bool) -> None:
        key = _address_key(property_address)
        row = self._rows.get(key)
        if row is None:
            return

        self._running_property_keys.discard(key)
        row.set_result(verified)
        if not self._running_property_keys:
            self._spinner_timer.stop()

    def _advance_spinner(self) -> None:
        if not self._running_property_keys:
            self._spinner_timer.stop()
            return

        self._spinner_index = (self._spinner_index + 1) % len(self._spinner_frames)
        frame = self._spinner_frames[self._spinner_index]
        for key in self._running_property_keys:
            row = self._rows.get(key)
            if row is not None:
                row.set_running(frame)

    def _on_row_clicked(self, property_address: vehicle_lang.PropertyAddress) -> None:
        self.set_selected_property(property_address)
        self.property_activated.emit(property_address)
