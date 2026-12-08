from pathlib import Path
from typing import Any, List, Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QSizePolicy, QVBoxLayout, QWidget, QScrollArea
from vehicle_lang.list import PropertySummary, TypeSummary, DatasetSummary, NetworkSummary, ParameterSummary, SpecificationSummary

from vehicle_gui.VariableRenders import VariableRenderer
from vehicle_gui.components.HeaderLabel import HeaderLabel
from vehicle_gui.error_handling import show_user_error
from vehicle_gui.specification.ResourceInputWidget import DatasetInputBox, NetworkInputBox, ParameterInputBox, ResourceInputWidget, ResourceSummary, TypeRendererWidget


class ResourceInputsModel:
    types: dict[str, type[VariableRenderer]] = {}
    datasets: dict[str, Path] = {}
    networks: dict[str, Path] = {}
    parameters: dict[str, float | int | bool] = {}
    properties: List[PropertySummary]

class ResourceInputsView(QWidget):
    """Widget for managing input boxes (Networks, Datasets, Parameters)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.input_boxes: List[ResourceInputWidget] = []
        self.properties: List[PropertySummary] = []

        # Title
        title = HeaderLabel("Resources")
        title.setAlignment(Qt.AlignmentFlag.AlignLeft)
        title.setIndent(10)

        # Create scrollable area for input boxes
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        # Create a widget to hold the input boxes
        self.content_widget = QWidget()
        self.input_layout = QVBoxLayout(self.content_widget)
        self.input_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll_area.setWidget(self.content_widget)

        # Control buttons
        layout = QVBoxLayout(self)
        # ResourceInputsView is a thin wrapper around the scroll area, so avoid default
        # layout margins/spacing that add visual whitespace around it.
        layout.setContentsMargins(10, 4, 0, 0)
        layout.addWidget(title)
        layout.addWidget(self.scroll_area)
        
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMinimumWidth(200)


    def clear_input_boxes(self):
        """Remove input boxes but does not delete them."""
        for box in self.input_boxes:
            self.input_layout.removeWidget(box)
        
    def load_specification_summary(self, summary:Optional[SpecificationSummary]):
        self.clear_input_boxes()
        if not summary:
            return
        
        # Create input boxes.
        resources: List[ResourceSummary] = []
        resources.extend(summary.types)
        resources.extend(summary.networks)
        resources.extend(summary.datasets)
        resources.extend(summary.parameters)
        resources.sort(key=lambda summary: summary.provenance.lineno)
        
        self.properties = summary.properties
        self.properties.sort(key=lambda summary: summary.provenance.lineno)

        old_input_boxes = self.input_boxes

        # Update input state with new definitions, preserving loaded state where possible
        self.input_boxes = []
        for resource in resources:
            input_box = self._find_matching_box(old_input_boxes, resource)
            if input_box:
                old_input_boxes.remove(input_box)
            else:
                input_box = self._create_input_box(resource)
            
            self.input_boxes.append(input_box)
            self.input_layout.addWidget(input_box)
        
        for box in old_input_boxes:
            if box not in self.input_boxes:
                box.deleteLater()

    def _create_input_box(self, definition: ResourceSummary) -> ResourceInputWidget:
        """Create a concrete input widget from a summary definition."""
        if isinstance(definition, TypeSummary):
            return TypeRendererWidget(definition)
        if isinstance(definition, NetworkSummary):
            return NetworkInputBox(definition)
        if isinstance(definition, DatasetSummary):
            return DatasetInputBox(definition)
        if isinstance(definition, ParameterSummary):
            return ParameterInputBox(definition)
        raise ValueError(f"Unsupported input definition type: {type(definition).__name__}")

    def _find_matching_box(self, boxes: List[ResourceInputWidget], resource: ResourceSummary) -> ResourceInputWidget | None:
        """Find an existing input box matching the given resource definition."""
        for box in boxes:
            if box.name != resource.name:
                continue

            match resource:
                case NetworkSummary() if isinstance(box, NetworkInputBox):
                    return box
                case DatasetSummary() if isinstance(box, DatasetInputBox):
                    return box
                case ParameterSummary() if isinstance(box, ParameterInputBox):
                    return box
        return None
    
    def get_resource_inputs(self) -> Optional[ResourceInputsModel]:
        """Assign inputs from InputBox widgets to the VCLBindings object."""
        inputs = ResourceInputsModel()
        inputs.properties = self.properties
        missing_inputs = []
        for box in self.input_boxes:
            if isinstance(box, TypeRendererWidget) and box.renderer:
                inputs.types[box.name] = box.renderer
            elif isinstance(box, NetworkInputBox) and box.path:
                inputs.networks[box.name] = box.path
            elif isinstance(box, DatasetInputBox) and box.path:
                inputs.datasets[box.name] = box.path
            elif isinstance(box, ParameterInputBox) and box.value:
                inputs.parameters[box.name] = box.value
            else:
                missing_inputs.append(box.name)

        if missing_inputs:
            show_user_error(
                f"Please load all required resources before compilation/verification. Missing: {', '.join(missing_inputs)}",
                title="Resource Error",
                parent=self,
            )
            return None
        
        return inputs