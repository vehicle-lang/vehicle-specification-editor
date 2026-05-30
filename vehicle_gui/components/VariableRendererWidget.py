from vehicle_gui.counter_example_view.variable_renderer import QLabel, QWidget, Qt, Type, VariableRenderer, load_renderer_classes


from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QSizePolicy, QVBoxLayout, QWidget


from typing import Dict


class VariableRendererWidget(QWidget):
    """Widget for variable renderer selection"""
    renderer_changed = pyqtSignal(str, object)  # variable_name, renderer_instance

    def __init__(self, var_name, variable_type="unknown", parent=None):
        super().__init__(parent)
        self.variable_name = var_name
        self.variable_type = variable_type
        self.renderer: VariableRenderer | None = None
        self.renderer_map: Dict[str, VariableRenderer] = {}  # Maps dropdown text to renderer instance

        layout = QVBoxLayout()
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)

        # Variable name row with inline type.
        name_row = QHBoxLayout()
        name_row.setContentsMargins(0, 0, 0, 0)

        name_title_label = QLabel("Name:")
        name_title_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        name_row.addWidget(name_title_label, 0)

        name_label = QLabel(f"{var_name}")
        name_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        name_row.addWidget(name_label, 1)

        type_title_label = QLabel("Type:")
        type_title_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        name_row.addWidget(type_title_label, 0)

        type_label = QLabel(str(variable_type))
        type_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        type_label.setStyleSheet("color: #666666;")
        name_row.addWidget(type_label, 0)
        layout.addLayout(name_row)

        # Renderer selection dropdown
        self.renderer_combo = QComboBox()
        self.renderer_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._populate_renderer_dropdown()
        self.renderer_combo.currentTextChanged.connect(self._on_renderer_changed)
        layout.addWidget(self.renderer_combo)

        self.setLayout(layout)

    def _populate_renderer_dropdown(self):
        """Populate the renderer dropdown with built-in and cached renderers."""
        # Create an option for each available renderer
        renderer_classes = load_renderer_classes()
        for renderer_class in renderer_classes:
            display_name = renderer_class.name()
            self.renderer_combo.addItem(display_name)
            self.renderer_map[display_name] = renderer_class

        # Set the selection to the first item.
        if self.renderer_combo.count() > 0:
            first_item = self.renderer_combo.itemText(0)
            self.renderer_combo.setCurrentText(first_item)
            self._on_renderer_changed(first_item)

    def _on_renderer_changed(self, selection):
        """Set renderer from the pre-loaded renderer map."""
        renderer_class = self.renderer_map[selection]
        try:
            self._set_renderer(renderer_class)
        except Exception as e:
            self._set_renderer_error(str(e))
            print(f"Error setting renderer {selection}: {e}")

    def _set_renderer(self, renderer_class: Type[VariableRenderer]):
        """Common method to set a renderer class and update UI."""
        self.renderer = renderer_class
        self.renderer_combo.setCurrentText(renderer_class.name())
        self.renderer_changed.emit(self.variable_name, renderer_class)

    def _set_renderer_error(self, error_message):
        """Common method to handle renderer loading errors."""
        self.renderer_combo.setToolTip(error_message)