from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QLabel, QScrollArea, QVBoxLayout, QWidget


class _PropertyRow(QFrame):
    """Single clickable row for a property name."""

    clicked = pyqtSignal(str)

    def __init__(self, property_name: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.property_name = property_name
        # self.setFrameStyle(QFrame.Shape.Box)
        # self.setLineWidth(1)

        self.setObjectName("propertyRow")

        layout = QVBoxLayout(self)
        label = QLabel(property_name)
        label.setWordWrap(True)
        label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(label)

        self.set_selected(False)

    def mousePressEvent(self, event):
        self.clicked.emit(self.property_name)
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


class VerificationPropertyListView(QScrollArea):
    """Scrollable single-selection property list for the Verification tab."""

    property_activated = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._rows: dict[str, _PropertyRow] = {}
        self._selected_property: str | None = None

        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._content = QWidget(self)
        self._layout = QVBoxLayout(self._content)
        self._layout.setContentsMargins(0, 0, 0, 0)
        self._layout.setSpacing(6)
        self._layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.setWidget(self._content)

    def load_properties(self, property_names: list[str], selected: str | None = None) -> None:
        self._rows.clear()
        self._selected_property = None

        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for property_name in property_names:
            row = _PropertyRow(property_name, self._content)
            row.clicked.connect(self._on_row_clicked)
            self._layout.addWidget(row)
            self._rows[property_name] = row

        if selected and selected in self._rows:
            self.set_selected_property(selected)
        elif property_names:
            self.set_selected_property(property_names[0])

    def set_selected_property(self, property_name: str | None) -> None:
        self._selected_property = property_name if property_name in self._rows else None
        for name, row in self._rows.items():
            row.set_selected(name == self._selected_property)

    def selected_property(self) -> str | None:
        return self._selected_property

    def _on_row_clicked(self, property_name: str) -> None:
        self.set_selected_property(property_name)
        self.property_activated.emit(property_name)
