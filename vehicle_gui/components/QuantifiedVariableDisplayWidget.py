from collections import defaultdict

from vehicle_lang.list import PropertySummary

from vehicle_gui.VariableRenders import QWidget, Qt


from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QCheckBox, QFrame, QScrollArea, QSizePolicy, QVBoxLayout, QWidget


from typing import List

from vehicle_gui.components import TypeRendererWidget


# class PropertyBox(QFrame):
#     """Widget representing a single property with its variables."""

#     def __init__(self, renderer_loader=None, parent=None):
#         super().__init__(parent)
#         self.renderer_loader = renderer_loader

#         layout = QVBoxLayout()
#         self.variable_widgets = {}

#         self.setLayout(layout)

#     def add_variable(self, var_name, var_type="unknown"):
#         self.var_container = QWidget()
#         var_layout = QVBoxLayout(self.var_container)
#         var_layout.setContentsMargins(0, 0, 0, 0)

#         var_widget = TypeRendererWidget(var_name, variable_type=var_type, parent=self)
#         if self.renderer_loader:
#             var_widget.renderer_changed.connect(self.renderer_loader._on_variable_renderer_changed)
#         var_layout.addWidget(var_widget)
#         self.variable_widgets[var_name] = var_widget

#         self.layout().addWidget(self.var_container)

#     def _on_property_toggled(self, state):
#         checked = state == Qt.CheckState.Checked
#         self.property_toggled.emit(self.prop_data['name'], checked)

#     def is_checked(self):
#         return self.prop_checkbox.isChecked()

#     def set_checked(self, checked):
#         self.prop_checkbox.setChecked(checked)


# class QuantifiedVariableDisplayWidget(QWidget):
#     """
#     Widget for displaying properties and their variables with renderer selection. 
#     """
#     renderers_changed = pyqtSignal()  # emitted when any variable renderer changes

#     def __init__(self, parent, properties: List[PropertySummary]):
#         super().__init__(parent)
#         self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)

#         self.property_widgets = {}
#         self._variable_renderers = {}
#         self._is_syncing = False  # Flag to prevent recursive synchronization
        
#         # Create scrollable area for properties
#         self.scroll_area = QScrollArea()
#         self.scroll_area.setFrameShape(QFrame.Shape.NoFrame)
#         self.scroll_area.setWidgetResizable(True)
#         self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        
#         self.content_widget = QWidget()
#         self.content_layout = QVBoxLayout(self.content_widget)
#         self.content_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
#         self.content_layout.setSpacing(8)
#         self.scroll_area.setWidget(self.content_widget)

#         # Synchronization checkbox
#         self.sync_checkbox = QCheckBox("Sync variables with same name")
#         self.sync_checkbox.setToolTip("When enabled, changing a renderer for a variable will apply to all variables with the same name")

#         layout = QVBoxLayout(self)
#         layout.addWidget(self.scroll_area)
#         layout.addWidget(self.sync_checkbox)
#         layout.addStretch()

#         self.property_widgets = {}
#         prop_names = defaultdict(set)
#         prop_var_types: dict[str, dict[str, str]] = defaultdict(dict)

#         # Create property widgets
#         for property in properties:
#             prop_widget = PropertyBox(renderer_loader=self, parent=self)
#             prop_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
#             self.content_layout.addWidget(prop_widget)
#             self.property_widgets[prop_name] = prop_widget

#             prop_name = property.name
#             prop_names[prop_name].add(var_name)
#             if var_name not in prop_var_types[prop_name]:
#                 prop_var_types[prop_name][var_name] = property.typeText

#         # Add variables to each property
#         for prop_name, var_names in prop_names.items():
#             for var_name in var_names:
#                 var_type = prop_var_types[prop_name].get(var_name, "unknown")
#                 self.property_widgets[prop_name].add_variable(var_name, var_type)

#     def _on_variable_renderer_changed(self, variable_name, renderer):
#         """Handle when a variable's renderer selection changes."""
#         self._variable_renderers[variable_name] = renderer

#         # If synchronization is enabled and we're not already syncing, update all variables with the same name
#         if self.sync_checkbox.isChecked() and not self._is_syncing:
#             self._sync_variable_renderer(variable_name, renderer)

#         # Prevent recursive signal calls
#         if not self._is_syncing:
#             self.renderers_changed.emit()

#     def _sync_variable_renderer(self, variable_name, renderer):
#         """Update all variables with the same name to use the given renderer."""
#         self._is_syncing = True  # Set flag to prevent recursive calls
#         try:
#             for prop_widget in self.property_widgets.values():
#                 var_widget = prop_widget.variable_widgets.get(variable_name)
#                 var_widget._set_renderer(renderer)
#         except Exception as e:
#             print(f"Error during variable renderer synchronization: {e}")
#         finally:
#             self._is_syncing = False

#     @property
#     def property_items(self):
#         return [(name, widget) for name, widget in self.property_widgets.items()]

#     def get_variable_renderers(self):
#         """Return a dict of property_name-variable_name -> renderer for all variables."""
#         renderers = {}
#         for prop_name, prop_widget in self.property_widgets.items():
#             for var_name, var_widget in prop_widget.variable_widgets.items():
#                 key = f"{prop_name}-{var_name}"
#                 if var_widget.renderer is not None:
#                     renderers[key] = var_widget.renderer
#         return renderers