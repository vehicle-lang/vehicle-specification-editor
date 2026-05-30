import idx2numpy
import os
import time
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QFileDialog, QHBoxLayout
)
from PyQt6.QtCore import Qt
from typing import Dict

from vehicle_gui.settings import CACHE_DIR
from vehicle_gui.counter_example_view.variable_renderer import *



from PyQt6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QStackedWidget
from PyQt6.QtCore import Qt


def _wait_until_stable_size(path: str, checks: int = 3, interval: float = 0.05) -> bool:
    """
    Return True if the file's size is stable over a series of checks.
    """
    try:
        last = os.path.getsize(path)
        if last <= 4:
            return False
        for _ in range(checks - 1):
            time.sleep(interval)
            now = os.path.getsize(path)
            if now != last:
                last = now
        time.sleep(interval)
        return os.path.getsize(path) == last and last > 4
    except FileNotFoundError:
        return False


def decode_counter_examples(cache_dir: str = CACHE_DIR) -> dict:
    """Decode counterexamples from IDX files in assignment directories."""
    subdirs = [
        d for d in os.listdir(cache_dir)
        if os.path.isdir(os.path.join(cache_dir, d)) and d.endswith("-assignments")
    ]

    counter_examples = {}
    for subdir in subdirs:
        subdir_path = os.path.join(cache_dir, subdir)
        for filename in os.listdir(subdir_path):
            full_path = os.path.join(subdir_path, filename)
            if not os.path.isfile(full_path):
                continue

            if not _wait_until_stable_size(full_path, checks=4, interval=0.05):
                continue

            var_name = filename.strip('\"')
            key = f"{subdir}-{var_name}" # e.g. prop1-assignments-varA
            try:
                tensors = idx2numpy.convert_from_file(full_path)
                counter_examples[key] = tensors
            except Exception as e:
                print(f"Error decoding {full_path}: {e}")

    return counter_examples


class CounterExampleWidget(QWidget):
    """Widget for displaying individual counterexamples with navigation."""

    def __init__(self, parent=None):
        """Initialize the counterexample widget. Modes is a dict of variable names to lists of renderers supported for that variable."""
        super().__init__(parent)
        self.data_map = {}
        self.renderers = {}
        self.var_index = {}
        self.ce_paths = []
        self.ce_current_index = 0
        self.parent_ref = parent

        # Main layout
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(6)

        self.name_label = QLabel("")
        self.name_label.setWordWrap(True)
        main_layout.addWidget(self.name_label)

        self.stack = QStackedWidget(self)
        main_layout.addWidget(self.stack, 1)
        self.setLayout(main_layout)

    def set_modes(self, modes: Dict[str, VariableRenderer]):
        """Set the rendering modes."""
        # Rebuild stack
        while self.stack.count():
            widget = self.stack.widget(0)
            self.stack.removeWidget(widget)
            widget.setParent(None)

        self.var_index = {}
        self.renderers = {}

        if len(modes) == 0:
            return

        ind = 0
        for var_name, renderer in modes.items():
            self.stack.addWidget(renderer.widget)
            self.var_index[var_name] = ind
            self.renderers[var_name] = renderer
            ind += 1
        
        # If we have data and just got renderers, update the display
        if len(modes) > 0 and self.ce_paths:
            self.update_display()

    def set_data(self, data: dict):
        """Set the counterexample data."""
        self.data_map = data
        self.ce_paths = list(data.keys())
        self.ce_current_index = 0
        if self.ce_paths:
            self._update_current_names()
        
        # Only update display if we have data, otherwise wait for renderers
        if self.ce_paths and len(self.renderers) > 0:
            self.update_display()
        elif not self.ce_paths:
            self.update_display()  # Clear display when no data

    def update_display(self):
        """Update the display based on current data and mode."""
        if not self.ce_paths:
            self.name_label.setText("")
            return

        key = self.ce_paths[self.ce_current_index]
        content = self.data_map.get(key, [])
        self.name_label.setText(f"{key}")

        # Render the data for the current variable if it has a renderer
        compound_key = f"{self.current_prop_name}-{self.current_var_name}"
        
        if compound_key in self.renderers:
            renderer = self.renderers[compound_key]
            try:
                renderer.render(content)
                self.stack.setCurrentIndex(self.var_index[compound_key])
            except Exception as e:
                print(f"Error during rendering: {e}")
        else:
            # No renderer available for this variable
            print(f"No renderer available for {compound_key}")

    def _go_previous(self):
        """Navigate to previous counterexample."""
        if self.ce_current_index > 0:
            self.ce_current_index -= 1
        else:
            self.ce_current_index = len(self.ce_paths) - 1

        # Update property and variable names
        self._update_current_names()
        self.update_display()

    def _go_next(self):
        """Navigate to next counterexample."""
        if self.ce_current_index < len(self.ce_paths) - 1:
            self.ce_current_index += 1
        else:
            self.ce_current_index = 0
        
        # Update property and variable names
        self._update_current_names()
        self.update_display()

    def _update_current_names(self):
        """Update current property and variable names based on current counterexample."""
        key = self.ce_paths[self.ce_current_index]
        key_parts = key.split('-')

        # Find the assignments part and extract property and variable
        assignments_idx = key_parts.index('assignments')
        self.current_prop_name = '-'.join(key_parts[:assignments_idx])
        self.current_var_name = '-'.join(key_parts[assignments_idx + 1:])


class CounterExampleTab(QWidget):
    """Main tab widget for counterexample visualization."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.layout = QVBoxLayout()
        self._all_counter_examples = {}
        self._active_property_name = None
        self._active_message = "In progress"

        self.status_label = QLabel("In progress")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet("font-size: 16px; color: #666666;")
        self.layout.addWidget(self.status_label, 1)

        # Main horizontal layout for content only.
        self.results_container = QWidget(self)
        self.main_horizontal_layout = QHBoxLayout(self.results_container)

        # Content widget on the right side
        self.content_widget = CounterExampleWidget(parent=self)
        self.main_horizontal_layout.addWidget(self.content_widget, 1)  # Give it stretch factor to take remaining space

        # Add the horizontal layout to main layout
        self.layout.addWidget(self.results_container, 1)
        self.setLayout(self.layout)

        self.refresh_from_cache()
        self.show_message("In progress")

    def refresh_from_cache(self):
        """Re-read counter examples from the cache directory."""
        if os.path.exists(CACHE_DIR):
            self._all_counter_examples = decode_counter_examples(CACHE_DIR)
            self._refresh_visible_content()
        else:
            print(f"Cache directory {CACHE_DIR} does not exist")

    def show_message(self, message: str) -> None:
        """Show a status message instead of results."""
        self._active_message = message
        self.status_label.setText(message)
        self.status_label.show()
        self.results_container.hide()

    def show_property(self, property_name: str | None, in_progress: bool = False) -> None:
        """Show results for a selected property, or a status message when unavailable."""
        self._active_property_name = property_name
        if property_name is None:
            self.show_message("No properties available")
            return

        if in_progress:
            self.show_message("In progress")
            return

        self._refresh_visible_content()

    def _refresh_visible_content(self) -> None:
        """Refresh the currently visible property-specific results content."""
        if self._active_property_name is None:
            self.show_message(self._active_message)
            return

        filtered_examples = self._filter_counter_examples(self._active_property_name)
        if not filtered_examples:
            self.show_message("No results available")
            return

        self.content_widget.set_data(filtered_examples)
        self.status_label.hide()
        self.results_container.show()

    def get_property_counter_examples(self, property_name: str) -> dict:
        """Return counterexample entries for a specific property."""
        return self._filter_counter_examples(property_name)

    def _filter_counter_examples(self, property_name: str) -> dict:
        """Return only counterexample entries for a single property."""
        prefix = f"{property_name}-assignments-"
        return {
            key: value
            for key, value in self._all_counter_examples.items()
            if key.startswith(prefix)
        }

    def set_modes(self, modes: Dict[str, VariableRenderer]):
        """Set the rendering modes for variables."""
        self.content_widget.set_modes(modes)
