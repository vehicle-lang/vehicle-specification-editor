from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel, QCheckBox, QFrame, QScrollArea
from PyQt6.QtCore import Qt, pyqtSignal
from vehicle_lang.list import Property, QuantifiedVariableSummary


class SelectionBox(QFrame):
    """Widget representing a single selectable item."""
    
    item_toggled = pyqtSignal(str, bool)
    item_clicked = pyqtSignal(str)
    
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
        
        display_type = item_type if item_type else ""
        label_text = f"{item_name} : {display_type}" if display_type else item_name
        item_label = QLabel(label_text)
        item_label.setWordWrap(True)
        # Let row clicks hit the frame so activation can be handled uniformly.
        item_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        item_layout.addWidget(self.item_checkbox)
        item_layout.addWidget(item_label, 1)
        item_layout.addStretch()
        layout.addLayout(item_layout)

        self.setLayout(layout)
    
    def _on_item_toggled(self, state):
        checked = state == Qt.CheckState.Checked
        self.item_toggled.emit(self.item_name, checked)

    def mousePressEvent(self, event):
        self.item_clicked.emit(self.item_name)
        super().mousePressEvent(event)
    
    def is_checked(self):
        return self.item_checkbox.isChecked()
    
    def set_checked(self, checked):
        self.item_checkbox.setChecked(checked)


class SelectionView(QWidget):
    selection_changed = pyqtSignal(list)
    item_activated = pyqtSignal(str)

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
        btn_row.addWidget(self.status_label)
        btn_row.addStretch()
        btn_row.addWidget(btn_all)
        btn_row.addWidget(btn_none)

        layout = QVBoxLayout(self)
        layout.addLayout(btn_row)
        layout.addWidget(self.scroll_area)

    def load_items(self, items: list[tuple[str, str]]) -> None:
        self.item_widgets = {}

        while self.content_layout.count():
            item = self.content_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for item_name, item_type in items:
            item_widget = SelectionBox(item_name, item_type)
            item_widget.item_toggled.connect(self._on_item_toggled)
            item_widget.item_clicked.connect(self._on_item_clicked)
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

    def _on_item_clicked(self, item_name: str):
        self.item_activated.emit(item_name)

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
    item_activated = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._properties: list[Property] = []

    def load_properties(self, props: list[Property]) -> None:
        self._properties = props
        self.load_items([
            (prop.summary.sharedData.name, prop.summary.sharedData.typeText)
            for prop in props
        ])

    def load_property_names(self, property_names: list[str]) -> None:
        self._properties = []
        self.load_items([(name, "") for name in property_names])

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