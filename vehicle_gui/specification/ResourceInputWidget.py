import os
from collections.abc import Callable
from pathlib import Path
from typing import TypeAlias, cast

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QFontDatabase, QIcon
from PyQt6.QtWidgets import QComboBox, QFileDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QSizePolicy, QVBoxLayout
from vehicle_gui.VariableRenders import VariableRenderer, load_renderer_classes
from vehicle_lang.list import DatasetSummary, NetworkSummary, ParameterSummary, TypeSummary

from vehicle_gui.error_handling import show_user_error

ResourceSummary: TypeAlias = NetworkSummary | DatasetSummary | ParameterSummary | TypeSummary


def _renderer_name(renderer_class: type[VariableRenderer]) -> str:
    # Pylance treats the abstract static method as instance-bound on the class type.
    name = cast(Callable[[], str], renderer_class.name)
    return name()


class ResourceInputWidget(QFrame):
    """Base input widget shared by specific resource input boxes."""

    load_status_changed = pyqtSignal(bool)  # True when loaded, False when unloaded

    def __init__(self, name: str, type_: str, data_type: str | None = None):
        super().__init__()
        self.setObjectName("ResourceInputWidget")
        layout = QVBoxLayout()
        title = QLabel(f"{type_}: {name}")
        mono = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        mono.setPointSize(11)
        mono.setWeight(QFont.Weight.Bold)
        title.setFont(mono)
        layout.addWidget(title)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        self.is_loaded = False
        self.type = type_
        self.name = name
        self.data_type = data_type
        self.input_box: QLineEdit | None = None

        self._layout = layout
        self.setLayout(layout)


class NetworkInputBox(ResourceInputWidget):
    """Input widget for a network resource."""

    def __init__(self, summary: NetworkSummary):
        self.summary = summary
        super().__init__(summary.name, "Network", data_type=summary.typeText)

        input_layout = QHBoxLayout()
        self.input_box = QLineEdit()
        self.input_box.setPlaceholderText("No Network loaded")
        self.input_box.setReadOnly(True)
        self.path: Path | None = None
        input_layout.addWidget(self.input_box)

        self.load_btn = QPushButton()
        self.load_btn.setIcon(QIcon.fromTheme("folder"))
        self.load_btn.setFixedSize(32, 32)
        self.load_btn.clicked.connect(self.set_path)
        input_layout.addWidget(self.load_btn)
        input_layout.setSpacing(4)
        self._layout.addLayout(input_layout)

    def set_path(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Network",
            "",
            "ONNX Files (*.onnx);;All Files (*)",
        )
        if not file_path:
            return
        self.path = Path(file_path)
        assert self.input_box is not None
        self.input_box.setText(os.path.basename(file_path))
        self.input_box.setToolTip(file_path)
        self.is_loaded = True
        self.load_status_changed.emit(True)


class DatasetInputBox(ResourceInputWidget):
    """Input widget for a dataset resource."""

    def __init__(self, summary: DatasetSummary):
        self.summary = summary
        super().__init__(summary.name, "Dataset", data_type=summary.typeText)

        input_layout = QHBoxLayout()
        self.input_box = QLineEdit()
        self.input_box.setPlaceholderText("No Dataset loaded")
        self.input_box.setReadOnly(True)
        self.path: Path | None = None
        input_layout.addWidget(self.input_box)

        self.load_btn = QPushButton()
        self.load_btn.setIcon(QIcon.fromTheme("folder"))
        self.load_btn.setFixedSize(32, 32)
        self.load_btn.clicked.connect(self.set_path)
        input_layout.addWidget(self.load_btn)
        input_layout.setSpacing(4)
        self._layout.addLayout(input_layout)

    def set_path(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Dataset",
            "",
            "All Files (*)",
        )
        if not file_path:
            return
        self.path = Path(file_path)
        assert self.input_box is not None
        self.input_box.setText(os.path.basename(file_path))
        self.input_box.setToolTip(file_path)
        self.is_loaded = True
        self.load_status_changed.emit(True)


class ParameterInputBox(ResourceInputWidget):
    """Input widget for a parameter resource."""

    def __init__(self, summary: ParameterSummary):
        self.summary = summary
        super().__init__(summary.name, "Parameter", data_type=summary.typeText)
        self.value = None

        self.input_box = QLineEdit()
        self.input_box.textChanged.connect(self._on_parameter_text_changed)
        self.input_box.editingFinished.connect(self.set_value)
        self._layout.addWidget(self.input_box)

        self.data_type_label = QLabel(f"Data Type: {self.data_type}")
        label_font = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        label_font.setPointSize(10)
        self.data_type_label.setFont(label_font)
        self.data_type_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self._layout.addWidget(self.data_type_label)
        self.input_box.setPlaceholderText(f"Enter {self.data_type} value")

    def set_value(self):
        """Set the value of the parameter"""
        assert self.input_box is not None
        value = self.input_box.text()
        if self.data_type == "Real":
            try:
                value = float(value)
            except ValueError:
                show_user_error("Value must be a number.", title="Invalid Value", parent=self)
                return
        elif self.data_type == "Nat":
            try:
                value = int(value)
            except ValueError:
                show_user_error("Value must be a natural number.", title="Invalid Value", parent=self)
                return
        elif self.data_type == "Bool":
            if value.lower() not in ["true", "false"]:
                show_user_error("Value must be 'true' or 'false'.", title="Invalid Value", parent=self)
                return
            value = value.lower() == "true"
        else:
            raise ValueError(f"Unexpected data type: {self.data_type}")

        self.input_box.setText(str(value))
        self.is_loaded = True
        self.value = value
        self.load_status_changed.emit(True)
    
    def _on_parameter_text_changed(self, _: str):
        """Mark parameter as unloaded when its text is edited."""
        if self.type == "Parameter" and self.is_loaded:
            self.is_loaded = False
            self.load_status_changed.emit(False)


class TypeRendererWidget(ResourceInputWidget):
    """Widget for variable renderer selection"""
    renderer_changed = pyqtSignal(str, object)  # type_name, renderer_class

    def __init__(self, type_summary: TypeSummary):
        self.summary = type_summary
        super().__init__(type_summary.name, "Type", data_type=type_summary.typeText)
        self.renderer: type[VariableRenderer] | None = None
        self.renderer_map: dict[str, type[VariableRenderer]] = {}

        self._layout.setContentsMargins(4, 4, 4, 4)
        self._layout.setSpacing(2)
        data_type_label = QLabel(f"Data Type: {self.data_type}")
        data_type_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        data_type_label.setStyleSheet("color: #666666;")
        self._layout.addWidget(data_type_label)

        self.renderer_combo = QComboBox()
        self.renderer_combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._populate_renderer_dropdown()
        self.renderer_combo.currentTextChanged.connect(self._on_renderer_changed)
        self._layout.addWidget(self.renderer_combo)

    def _populate_renderer_dropdown(self):
        """Populate the renderer dropdown with built-in and cached renderers."""
        # Create an option for each available renderer
        renderer_classes = load_renderer_classes()
        for renderer_class in renderer_classes:
            display_name = _renderer_name(renderer_class)
            self.renderer_combo.addItem(display_name)
            self.renderer_map[display_name] = renderer_class

        # Set the selection to the first item.
        if self.renderer_combo.count() > 0:
            first_item = self.renderer_combo.itemText(0)
            self.renderer_combo.setCurrentText(first_item)
            self._on_renderer_changed(first_item)

    def _on_renderer_changed(self, selection: str):
        """Set renderer from the pre-loaded renderer map."""
        renderer_class = self.renderer_map[selection]
        try:
            self._set_renderer(renderer_class)
        except Exception as e:
            self._set_renderer_error(str(e))
            print(f"Error setting renderer {selection}: {e}")

    def _set_renderer(self, renderer_class: type[VariableRenderer]):
        """Common method to set a renderer class and update UI."""
        self.renderer = renderer_class
        self.renderer_combo.setCurrentText(_renderer_name(renderer_class))
        self.is_loaded = True
        self.renderer_changed.emit(self.name, renderer_class)
        self.load_status_changed.emit(True)

    def _set_renderer_error(self, error_message: str):
        """Common method to handle renderer loading errors."""
        self.renderer_combo.setToolTip(error_message)