from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QCheckBox, QFrame, QScrollArea
from PyQt6.QtCore import Qt, pyqtSignal
from vehicle_lang.list import Property, QuantifiedVariableSummary


class SelectionBox(QFrame):
    """Widget representing a single selectable item."""
    
    item_toggled = pyqtSignal(str, bool)
    
    def __init__(self, item_name: str, item_type: str, parent: QWidget | None = None):
        super().__init__(parent)
        self.item_name = item_name
        self.setFrameStyle(QFrame.Shape.Box)
        self.setLineWidth(1)
        
        layout = QVBoxLayout()
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        
        item_layout = QHBoxLayout()
        self.item_checkbox = QCheckBox()
        self.item_checkbox.setChecked(True)
        self.item_checkbox.stateChanged.connect(self._on_item_toggled)
        
        item_label = QLabel(f"{item_name} : {item_type}")
        item_label.setWordWrap(True)
        item_layout.addWidget(self.item_checkbox)
        item_layout.addWidget(item_label, 1)
        item_layout.addStretch()
        layout.addLayout(item_layout)

        self.setLayout(layout)
    
    def _on_item_toggled(self, state):
        checked = state == Qt.CheckState.Checked
        self.item_toggled.emit(self.item_name, checked)
    
    def is_checked(self):
        return self.item_checkbox.isChecked()
    
    def set_checked(self, checked):
        self.item_checkbox.setChecked(checked)


class SelectionView(QWidget):
    selection_changed = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.item_widgets: dict[str, SelectionBox] = {}
        
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll_area.setWidget(self.content_widget)
        
        self.status_label = QLabel("0 / 0 selected")

        btn_all = QPushButton("All")
        btn_none = QPushButton("None")
        btn_all.clicked.connect(self.select_all)
        btn_none.clicked.connect(self.select_none)

        btn_row = QHBoxLayout()
        btn_row.addWidget(btn_all)
        btn_row.addWidget(btn_none)
        btn_row.addStretch()

        layout = QVBoxLayout(self)
        layout.addWidget(self.status_label)
        layout.addLayout(btn_row)
        layout.addWidget(self.scroll_area)

    def load_items(self, items: list[tuple[str, str]]) -> None:
        self.item_widgets = {}

        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for item_name, item_type in items:
            item_widget = SelectionBox(item_name, item_type, self)
            item_widget.item_toggled.connect(self._on_item_toggled)
            self.content_layout.addWidget(item_widget)
            self.item_widgets[item_name] = item_widget

        self._update_status()
        self._emit_selection()

    def selected_items(self):
        return [name for name, widget in self.item_widgets.items() if widget.is_checked()]

    def clear_items(self):
        self.load_items([])

    def _on_item_toggled(self, item_name, checked):
        del item_name, checked
        self._update_status()
        self._emit_selection()

    def select_all(self):
        self._set_all(True)

    def select_none(self):
        self._set_all(False)

    def _set_all(self, checked):
        for widget in self.item_widgets.values():
            widget.set_checked(checked)
        self._update_status()
        self._emit_selection()

    def _emit_selection(self):
        self._update_status()
        self.selection_changed.emit(self.selected_items())

    def _update_status(self):
        total = len(self.item_widgets)
        selected = len(self.selected_items())
        self.status_label.setText(f"{selected} / {total} selected")

    @property
    def item_entries(self):
        return [(name, widget) for name, widget in self.item_widgets.items()]


class PropertyView(SelectionView):
    selection_changed = pyqtSignal(list)  # list of selected property ids

    def __init__(self, parent=None):
        super().__init__(parent)
        self._properties: list[Property] = []

    def load_properties(self, props: list[Property]) -> None:
        self._properties = props
        self.load_items([
            (prop.summary.sharedData.name, prop.summary.sharedData.typeText)
            for prop in props
        ])

    def selected_properties(self):
        return self.selected_items()

    @property
    def properties(self) -> list[Property]:
        return list(self._properties)
    
    @property
    def property_items(self):
        return self.item_entries


class VariableView(SelectionView):
    selection_changed = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._variables: list[QuantifiedVariableSummary] = []

    def load_variables(self, variables: list[QuantifiedVariableSummary]) -> None:
        self._variables = variables
        self.load_items([
            (variable.sharedData.name, variable.sharedData.typeText)
            for variable in variables
        ])

    def selected_variables(self):
        return self.selected_items()

    @property
    def variable_items(self):
        return self.item_entries