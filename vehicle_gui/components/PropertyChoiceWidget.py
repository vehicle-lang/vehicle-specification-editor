from typing import List

from vehicle_gui.components.PropertySelectionWidget import SelectionBox


from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget
from vehicle_lang.list import PropertySummary


class PropertyChoiceWidget(QWidget):
    """
    A widget for choosing properties from a list.
    """
    
    selection_changed = pyqtSignal(list)  # list of selected property ids

    def __init__(self, parent=None):
        super().__init__(parent)
        self._property_widgets: List[SelectionBox] = []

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
        btn_all.clicked.connect(self._select_all)
        btn_none.clicked.connect(self._select_none)

        btn_row = QHBoxLayout()
        btn_row.addWidget(self.status_label)
        btn_row.addStretch()
        btn_row.addWidget(btn_all)
        btn_row.addWidget(btn_none)

        layout = QVBoxLayout(self)
        layout.addLayout(btn_row)
        layout.addWidget(self.scroll_area)

    def set_properties(self, properties: List[PropertySummary]) -> None:
        old_widgets = self._property_widgets
        for box in old_widgets:
            self.content_layout.removeWidget(box)

        new_widgets = []
        for property in properties:
            property_widget = self._find_matching_box(old_widgets, property)
            if property_widget is None:
                property_widget = SelectionBox(property.name, property.typeText)
                property_widget.userData = property
                property_widget.item_toggled.connect(self._on_item_toggled)
            else:
                old_widgets.remove(property_widget)
            
            self.content_layout.addWidget(property_widget)
            new_widgets.append(property_widget)

        self._property_widgets = new_widgets

        self._update_status()
        
    def _find_matching_box(self, boxes: List[SelectionBox], property: PropertySummary) -> SelectionBox | None:
        """Find an existing input box matching the given resource definition."""
        for box in boxes:
            if box.item_name == property.name:
                return box
        return None

    def _on_item_toggled(self, item_name, checked):
        del item_name, checked
        self._update_status()

    def _select_all(self):
        self._set_all(True)

    def _select_none(self):
        self._set_all(False)

    def _set_all(self, checked):
        for widget in self._property_widgets:
            widget.set_checked(checked)
        self._update_status()

    def _update_status(self):
        total = len(self._property_widgets)
        selected = len(self.selected_properties())
        self.status_label.setText(f"{selected} / {total} selected")

    def selected_properties(self):
        return [widget.userData for widget in self._property_widgets if widget.is_checked()]
