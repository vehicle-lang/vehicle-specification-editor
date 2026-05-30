from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QCheckBox, QFrame
from PyQt6.QtCore import Qt, pyqtSignal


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


