import os
import json
from enum import Enum

import vehicle_lang
from PyQt6.QtWidgets import QTextEdit, QSizePolicy, QWidget, QVBoxLayout, QLabel, QHBoxLayout, QSplitter, QStackedWidget
from PyQt6.QtCore import pyqtSignal, Qt, QTimer
from pathlib import Path

from vehicle_gui.counter_example_view.counter_example_tab import CounterExampleTab, RendererLoader, decode_counter_examples
from vehicle_gui.verification.property_list_view import VerificationPropertyListView
from vehicle_gui.verification.verification.blocks import QueryBlock, Status
from vehicle_gui.verification.graphics.block_graphics import BlockGraphics
from vehicle_gui.verification.graphics.graphics_scene import GraphicsScene
from vehicle_gui.verification.graphics.graphics_view import GraphicsView
from vehicle_gui.verification.verification import VerificationWorkflow
from vehicle_gui.vehicle.vcl_bindings import CACHE_DIR


class PropertyRunState(Enum):
    """State of an individual property's verification run."""

    RUNNING = "running"
    VERIFIED = "verified"
    DISPROVEN = "disproven"


def _address_key(property_address: vehicle_lang.PropertyAddress) -> tuple[str, tuple[int, ...]]:
    return (
        property_address.propertyName,
        tuple(property_address.propertyIndices),
    )


class PropertyLoader:
    """Handles loading and parsing of VCL properties"""
    
    def __init__(self, workflow_generator):
        self.workflow_generator = workflow_generator
        self.global_query_id = 0
        self.property_name = None
    
    def load_property(self, property_name: str, cache_location: Path):
        """Load a property and create its workflow"""
        self.global_query_id = 0
        self.workflow_generator.clear_workflow()
        self.property_name = property_name
        plan_path = cache_location / f"{property_name}.vcl-plan"
        if plan_path.exists():
            self._create_workflow_from_plan(str(plan_path), property_name)
        else:
            raise FileNotFoundError(f"Property plan file not found: {plan_path}")
    
    def _create_workflow_from_plan(self, plan_path: str, title: str):
        """Create workflow from VCL plan file using pure JSON structure"""
        try:
            with open(plan_path, 'r') as f:
                plan_data = json.load(f)
            prop = self.workflow_generator.add_property(title=title)

            # Extract the root structure from the plan
            query_meta = plan_data.get('queryMetaData', {}).get('contents', {})
            
            # Handle flat structure with single disjunction of Queries
            if query_meta.get('tag') == 'Query':
                contents = query_meta.get('contents', {})
                queries = contents.get('queries', {}).get('unDisjunctAll', [])
                or_block = self.workflow_generator.add_or(prop)
                negated = contents.get('negated', False)
                for _ in queries:
                    self.global_query_id += 1
                    query_path = os.path.join(CACHE_DIR, f"{self.property_name}-query{self.global_query_id}.txt")
                    self.workflow_generator.add_query(self.global_query_id, or_block, query_path, is_negated=negated)

            # Handle multi-level structure
            else:
                self._parse_node(prop, query_meta)
                
            self.workflow_generator._position_children_centered(prop)

        except Exception as e:
            print(f"Error loading {title}: {e}")
            return self.workflow_generator.add_property(title=f"{title} (Error)")
    
    def _parse_node(self, parent_block, item):
        """Parse a single item from the vcl-plan structure - relies on actual JSON structure"""
        tag = item.get('tag', '')
        contents = item.get('contents', {})
        
        if tag == 'Disjunct':
            sub_items = contents.get('unDisjunctAll', [])
            or_block = self.workflow_generator.add_or(parent_block)
            for sub_item in sub_items:
                self._parse_node(or_block, sub_item)

        elif tag == 'Conjunct':
            sub_items = contents.get('unConjunctAll', [])
            and_block = self.workflow_generator.add_and(parent_block)
            for sub_item in sub_items:
                self._parse_node(and_block, sub_item)

        elif tag == 'Query':
            queries = contents.get('queries', {}).get('unDisjunctAll', [])
            negated = contents.get('negated', False)
            
            for _ in queries:
                self.global_query_id += 1
                query_path = os.path.join(CACHE_DIR, f"{self.property_name}-query{self.global_query_id}.txt")
                self.workflow_generator.add_query(self.global_query_id, parent_block, query_path, is_negated=negated)


class VerificationTab(QWidget):
    """Verification node editor widget with property navigation."""
    property_changed = pyqtSignal(str)
    log_message = pyqtSignal(str, str)
    error_message = pyqtSignal(str)
    status_message = pyqtSignal(str, int)
    run_state_changed = pyqtSignal(bool)
    
    def __init__(self, parent=None, cache_location=CACHE_DIR):
        super().__init__(parent)
        self.cache_location = Path(cache_location)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(10, 10, 10, 10)
        root_layout.setSpacing(10)
        self.current_property_name: str | None = None
        self.current_property_address: vehicle_lang.PropertyAddress | None = None
        self._allowed_properties: set[str] | None = None
        self._current_operation: str | None = None
        self._json_buffer = ""
        self._current_property_name = ""
        self._property_total_queries = 0
        self._property_completed_queries = 0
        self._property_pause_ms = 300
        self._waiting_transition = False
        self._error_seen = False
        self._running = False
        self._property_run_state: dict[tuple[str, tuple[int, ...]], PropertyRunState] = {}
        self._running_query_ids: set[int] = set()
        self._query_spinner_frames = ["|", "/", "-", "\\"]
        self._query_spinner_index = 0
        self._query_spinner_timer = QTimer(self)
        self._query_spinner_timer.setInterval(120)
        self._query_spinner_timer.timeout.connect(self._advance_query_spinner)
        
        # Create workflow components
        self.graphics_scene = GraphicsScene()
        self.graphics_view = GraphicsView(self.graphics_scene)
        self.workflow_generator = VerificationWorkflow(self.graphics_scene, self.graphics_view)
        self.property_loader = PropertyLoader(self.workflow_generator)

        # Shared header above the Query/Results tabbed pane.
        header = QHBoxLayout()
        header.addStretch()
        root_layout.addLayout(header)
        
        # Content row: existing query/results tabs on the left, property chooser on the right.
        content_row = QHBoxLayout()
        content_row.setSpacing(10)

        # Create property selection to the left.
        property_panel = QWidget()
        property_panel_layout = QVBoxLayout(property_panel)
        property_panel_layout.setContentsMargins(0, 0, 0, 0)
        property_panel_layout.addWidget(QLabel("Properties"))
        self.property_list_view = VerificationPropertyListView(self)
        self.property_list_view.property_activated.connect(self._on_property_activated)
        property_panel_layout.addWidget(self.property_list_view)

        property_panel.setMinimumWidth(280)
        property_panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        content_row.addWidget(property_panel, 1)

        self._renderer_panel = RendererLoader(parent=self)

        # Results widget is now displayed on the RHS of the graph when no query is selected.
        self.counter_example_tab = CounterExampleTab()
        self._workflow_widget = self._create_query_widget()

        self._renderer_panel.renderers_changed.connect(self._on_renderer_panel_changed)

        property_panel_layout.addWidget(QLabel("Variables"))
        self._renderer_panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        self._renderer_panel.setMinimumHeight(0)
        property_panel_layout.addWidget(self._renderer_panel)
        self._update_renderer_panel_height_cap()

        content_row.addWidget(self._workflow_widget, 4)
        root_layout.addLayout(content_row)

        # Connect signals and load initial property
        self.graphics_scene.selectionChanged.connect(self._on_selection_changed)
        BlockGraphics.signals.query_double_clicked.connect(self._on_query_double_clicked)
        properties = self._populate_property_list()
        if properties:
            self._set_active_property(properties[0])
            self._load_property(properties[0])
            self._update_results_tab_state(properties[0])
        else:
            self.counter_example_tab.show_property(None)
            self._show_results_panel()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_renderer_panel_height_cap()

    def _update_renderer_panel_height_cap(self) -> None:
        """Keep the variable renderer panel compact and capped to half the tab height."""
        if hasattr(self, "_renderer_panel") and self._renderer_panel is not None:
            self._renderer_panel.setMaximumHeight(max(120, self.height() // 2))

        
    def _create_query_widget(self):
        """Create workflow widget with split editor pane."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        self._splitter = QSplitter(Qt.Orientation.Horizontal)
        self._splitter.setChildrenCollapsible(False)

        # Left side: the existing graphics view (tree/workflow)
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(self.graphics_view)
        left.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)

        # Right side: vertically split query and witness panes
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(6)

        self._right_content_stack = QStackedWidget()

        self._query_details_panel = QWidget()
        query_details_layout = QVBoxLayout(self._query_details_panel)
        query_details_layout.setContentsMargins(0, 0, 0, 0)

        self._right_splitter = QSplitter(Qt.Orientation.Vertical)
        self._right_splitter.setChildrenCollapsible(False)

        query_panel = QWidget()
        query_panel_layout = QVBoxLayout(query_panel)
        query_panel_layout.setContentsMargins(0, 0, 0, 0)
        query_panel_layout.setSpacing(4)
        self._query_title_label = QLabel("Query")
        query_panel_layout.addWidget(self._query_title_label)
        self._query_editor = QTextEdit()
        self._query_editor.setReadOnly(True)
        self._query_editor.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        query_panel_layout.addWidget(self._query_editor)

        witness_panel = QWidget()
        witness_panel_layout = QVBoxLayout(witness_panel)
        witness_panel_layout.setContentsMargins(0, 0, 0, 0)
        witness_panel_layout.setSpacing(4)
        self._witness_title_label = QLabel("Witness")
        witness_panel_layout.addWidget(self._witness_title_label)
        self._witness_editor = QTextEdit()
        self._witness_editor.setReadOnly(True)
        self._witness_editor.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        witness_panel_layout.addWidget(self._witness_editor)

        self._right_splitter.addWidget(query_panel)
        self._right_splitter.addWidget(witness_panel)
        self._right_splitter.setSizes([200, 200])

        query_details_layout.addWidget(self._right_splitter)
        self._right_content_stack.addWidget(self._query_details_panel)
        self._right_content_stack.addWidget(self.counter_example_tab)
        right_layout.addWidget(self._right_content_stack)

        self._splitter.addWidget(left)
        self._splitter.addWidget(right)

        self._splitter.setSizes([800, 400])

        layout.addWidget(self._splitter)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        self._show_results_panel()

        return widget
        
    @staticmethod
    def _property_address_from_name(property_name: str) -> vehicle_lang.PropertyAddress:
        return vehicle_lang.PropertyAddress(propertyName=property_name, propertyIndices=[])

    @staticmethod
    def _property_plan_stem(property_address: vehicle_lang.PropertyAddress) -> str:
        return property_address.propertyName

    def _populate_property_list(self) -> list[vehicle_lang.PropertyAddress]:
        """Populate the verification property list with available property names."""
        properties = []

        if self.cache_location.exists():
            pattern = "*.vcl-plan"
            plan_files = list(self.cache_location.glob(pattern))
            properties.extend([f.stem for f in plan_files])

        properties.sort()
        if self._allowed_properties is not None:
            properties = [name for name in properties if name in self._allowed_properties]

        property_addresses = [self._property_address_from_name(name) for name in properties]
        self.property_list_view.load_properties(property_addresses, selected=self.current_property_address)
        for key, state in self._property_run_state.items():
            property_address = vehicle_lang.PropertyAddress(
                propertyName=key[0],
                propertyIndices=list(key[1]),
            )
            if state == PropertyRunState.RUNNING:
                self.property_list_view.set_property_running(property_address)
            elif state == PropertyRunState.VERIFIED:
                self.property_list_view.set_property_result(property_address, True)
            elif state == PropertyRunState.DISPROVEN:
                self.property_list_view.set_property_result(property_address, False)
        return property_addresses

    def set_allowed_properties(self, property_names: list[str] | None) -> None:
        """Restrict displayed properties to those chosen in Verification Options."""
        if property_names is None:
            self._allowed_properties = None
        else:
            self._allowed_properties = set(property_names)
        self.refresh_properties()

    @property
    def is_running(self) -> bool:
        return self._running

    def begin_verification_run(self) -> None:
        """Reset verification-run state before a new verification starts."""
        self._current_operation = "verify"
        self._json_buffer = ""
        self._current_property_name = ""
        self._property_total_queries = 0
        self._property_completed_queries = 0
        self._waiting_transition = False
        self._error_seen = False
        self._property_run_state.clear()
        self._running_query_ids.clear()
        self._query_spinner_timer.stop()
        self._query_spinner_index = 0
        self._reset_query_block_displays()
        self.property_list_view.reset_statuses()
        self._running = True
        self.run_state_changed.emit(True)

    def handle_output_chunk(self, tag: str, chunk: str) -> None:
        """Process streamed verification output from the worker thread."""
        if tag == "stderr":
            text = chunk.strip()
            if text.lower().startswith("warning") or "warning" in text.lower():
                self.log_message.emit(chunk, "yellow")
            else:
                self._error_seen = True
                self.error_message.emit(chunk)
            return

        if self._current_operation == "verify" and tag == "stdout":
            self._process_json_chunk(chunk)
            return

        self.log_message.emit(chunk, "")

    def handle_operation_finished(self, return_code: int) -> None:
        """Finalize the verification run after the worker exits."""
        if self._error_seen:
            self._finish_run_state()
            return

        if return_code == 0:
            self.status_message.emit("Verify completed successfully.", 5000)
            self.log_message.emit("\n--- Verify finished successfully. ---", "")
            try:
                failures = decode_counter_examples()
                if failures:
                    groups: dict[str, list[tuple[str, object]]] = {}
                    for key, tensor in failures.items():
                        prop = key.split("-assignments-")[0]
                        groups.setdefault(prop, []).append((key, tensor))
                    for prop, items in groups.items():
                        self.log_message.emit(f"  {prop}", "red")
                        self.log_message.emit("    Verifier found a counterexample", "red")
                        for _, tensor in items:
                            try:
                                flat = tensor.flatten()
                                sample = flat[:5].tolist()
                                self.log_message.emit(f"      x: {sample}", "red")
                            except Exception:
                                self.log_message.emit(f"      x: {tensor}", "red")
                else:
                    self.log_message.emit("All properties hold - Verifier found no counterexamples", "green")
            except Exception:
                pass
        elif return_code == -1:
            self.status_message.emit("Verify stopped by user.", 5000)
            self.log_message.emit("\n--- Verify stopped by user. ---", "")
        else:
            self.error_message.emit("\n--- Verify failed. ---")

        if self.current_property_address is not None:
            self._update_results_tab_state(self.current_property_address)
        QTimer.singleShot(500, self.counter_example_tab.refresh_from_cache)
        self._finish_run_state()

    def _finish_run_state(self) -> None:
        self._running = False
        self._current_operation = None
        self.run_state_changed.emit(False)
    
    def _set_active_property(self, property_address: vehicle_lang.PropertyAddress) -> None:
        self.current_property_address = property_address
        self.current_property_name = property_address.propertyName
        self.property_list_view.set_selected_property(property_address)
    
    def _on_property_activated(self, property_address: vehicle_lang.PropertyAddress):
        """Handle property row activation from the property view."""
        if property_address:
            self._set_active_property(property_address)
            self._load_property(property_address)
            self._update_results_tab_state(property_address)
            self.property_changed.emit(property_address.propertyName)

    def _load_property(self, property_address: vehicle_lang.PropertyAddress):
        """Load the selected property into the workflow and query viewer."""
        if property_address:
            property_name = self._property_plan_stem(property_address)
            self.graphics_view.setVisible(False)
            self.graphics_view.setUpdatesEnabled(False)
            try:
                self.property_loader.load_property(property_name, self.cache_location)
                self._show_first_query()
                self._fit_graph_view()
            finally:
                self.graphics_view.setUpdatesEnabled(True)
                self.graphics_view.setVisible(True)
                self.graphics_view.viewport().update()

    def _fit_graph_view(self):
        """Fit and center the workflow graph so all nodes are visible."""
        bounds = self.graphics_scene.itemsBoundingRect()
        if not bounds.isValid() or bounds.isEmpty():
            return

        margin = 80
        target = bounds.adjusted(-margin, -margin, margin, margin)
        self.graphics_scene.setSceneRect(target)

        old_transform_anchor = self.graphics_view.transformationAnchor()
        old_resize_anchor = self.graphics_view.resizeAnchor()
        self.graphics_view.setTransformationAnchor(self.graphics_view.ViewportAnchor.AnchorViewCenter)
        self.graphics_view.setResizeAnchor(self.graphics_view.ViewportAnchor.AnchorViewCenter)
        self.graphics_view.fitInView(target, Qt.AspectRatioMode.KeepAspectRatio)
        self.graphics_view.centerOn(target.center())
        self.graphics_view.setTransformationAnchor(old_transform_anchor)
        self.graphics_view.setResizeAnchor(old_resize_anchor)
    
    def _on_query_double_clicked(self, file_path: str, tab_title: str):
        """Handle query double-click by showing the query text"""
        selected_query = self._selected_query_block()
        if selected_query:
            self._show_query_details(selected_query.block_ref, tab_title)
        else:
            self._show_query_from_file(file_path, tab_title)
            self._show_query_panel()

    def _on_selection_changed(self):
        """Show the selected query when a query block is single-clicked."""
        selected_query = self._selected_query_block()
        if selected_query:
            tab_title = f"{selected_query.block_ref.title} - {selected_query.block_ref.path.split('/')[-1]}"
            self._show_query_details(selected_query.block_ref, tab_title)
        else:
            self._set_query_text("Query", "")
            self._set_witness_text("Witness", "")
            self._show_results_panel()

    def _selected_query_block(self):
        """Return the selected query block, if any."""
        for item in self.graphics_scene.selectedItems():
            block = getattr(item, "block_ref", None)
            if isinstance(block, QueryBlock):
                return item
        return None

    def _show_query_from_file(self, file_path: str, tab_title: str):
        """Load query text from file into the persistent RHS editor."""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            self._set_query_text(tab_title, content)
        except Exception as e:
            error_content = f"Error reading query file: {file_path}\n\nError: {str(e)}"
            self._set_query_text(f"Error - {tab_title}", error_content)

    def _show_first_query(self):
        """Display the first query in the current workflow, if one exists."""
        query_blocks = [block for block in self.workflow_generator.scene.blocks.values() if isinstance(block, QueryBlock)]
        if not query_blocks:
            self._set_query_text("Query", "No queries available")
            self._set_witness_text("Witness", "")
            return

        query_block = query_blocks[0]
        tab_title = f"{query_block.title} - {query_block.path.split('/')[-1]}"
        self._show_query_details(query_block, tab_title)

    def _show_query_details(self, query_block: QueryBlock, tab_title: str) -> None:
        """Show query text and witness panel content for a selected query."""
        self._show_query_from_file(query_block.path, tab_title)
        self._set_witness_text("Witness", self._witness_text_for_query(query_block))
        self._show_query_panel()

    def _show_query_panel(self) -> None:
        """Display the query details panel on the RHS."""
        self._right_content_stack.setCurrentWidget(self._query_details_panel)

    def _show_results_panel(self) -> None:
        """Display the results widget on the RHS."""
        self._right_content_stack.setCurrentWidget(self.counter_example_tab)

    def _query_property_name(self, query_block: QueryBlock) -> str:
        """Extract the property stem from a query file path."""
        query_file = os.path.basename(query_block.path)
        marker = "-query"
        if marker in query_file:
            return query_file.split(marker, 1)[0]
        return self.current_property_name or ""

    def _query_is_solved(self, query_block: QueryBlock) -> bool:
        """Return True when a query has reached a final SAT/UNSAT state."""
        if query_block.id in self._running_query_ids:
            return False
        return query_block.verification_status in {Status.VERIFIED, Status.DISPROVEN}

    def _witness_text_for_query(self, query_block: QueryBlock) -> str:
        """Build witness pane text for a query's current solver result."""
        if not self._query_is_solved(query_block):
            return "Not yet solved"

        # Query shown as "is UNSAT": DISPROVEN corresponds to UNSAT for the query.
        if query_block.verification_status == Status.DISPROVEN:
            return "Unsat"

        property_name = self._query_property_name(query_block)
        if not property_name:
            return "Unsat"

        prefix = f"{property_name}-assignments-"
        try:
            decoded = decode_counter_examples()
        except Exception:
            decoded = {}

        matches = [(key, value) for key, value in decoded.items() if key.startswith(prefix)]
        if not matches:
            return "Unsat"

        lines: list[str] = []
        for key, tensor in sorted(matches, key=lambda item: item[0]):
            variable = key[len(prefix):]
            try:
                shape = getattr(tensor, "shape", None)
                flat = tensor.flatten()
                sample = flat[:10].tolist()
                if shape is not None:
                    lines.append(f"{variable} shape={tuple(shape)}")
                else:
                    lines.append(variable)
                lines.append(f"sample={sample}")
            except Exception:
                lines.append(f"{variable} = {tensor}")

        return "\n\n".join(lines)

    def _set_query_text(self, title: str, text: str):
        """Update the query title label and persistent text editor."""
        self._query_editor.setPlainText(text)
        self._query_title_label.setText(title)

    def _set_witness_text(self, title: str, text: str):
        """Update the witness title label and persistent text editor."""
        self._witness_editor.setPlainText(text)
        self._witness_title_label.setText(title)
    
    def add_text_tab(self, title: str, text: str) -> int:
        """Update the persistent text tab."""
        self._set_query_text(title, text)
        self._ensure_editor_visible()
        return 0
    
    def clear(self):
        """Clear workflow and text tabs"""
        self.workflow_generator.clear_workflow()
        self._clear_text_tabs()
        self._current_operation = None
        self._json_buffer = ""
        self._current_property_name = ""
        self._property_total_queries = 0
        self._property_completed_queries = 0
        self._waiting_transition = False
        self._error_seen = False
        self._running = False
        self._running_query_ids.clear()
        self._query_spinner_timer.stop()
        self._query_spinner_index = 0
        self.run_state_changed.emit(False)

    def refresh_properties(self):
        """Refresh available properties list"""
        properties = self._populate_property_list()
        if not properties:
            self.current_property_name = None
            self.current_property_address = None
            self.workflow_generator.clear_workflow()
            self._set_query_text("Query", "No properties available")
            self.counter_example_tab.show_property(None)
            self._show_results_panel()
            return

        target = (
            self.current_property_address
            if self.current_property_address in properties
            else properties[0]
        )
        self._set_active_property(target)
        self._load_property(target)
        self._update_results_tab_state(target)

    def _update_results_tab_state(self, property_address: vehicle_lang.PropertyAddress) -> None:
        """Update results content for the selected property."""
        key = _address_key(property_address)
        state = self._property_run_state.get(key)
        in_progress = state not in (PropertyRunState.VERIFIED, PropertyRunState.DISPROVEN)
        if not in_progress:
            self.counter_example_tab.refresh_from_cache()
        self._sync_renderer_panel_for_property(property_address, in_progress=in_progress)
        self.counter_example_tab.show_property(property_address.propertyName, in_progress=in_progress)

    def _sync_renderer_panel_for_property(
        self,
        property_address: vehicle_lang.PropertyAddress,
        *,
        in_progress: bool,
    ) -> None:
        """Load renderer controls for the selected property's available counterexamples."""
        if in_progress:
            self._renderer_panel.load_properties({})
            self.counter_example_tab.set_modes({})
            return

        filtered_examples = self.counter_example_tab.get_property_counter_examples(property_address.propertyName)
        self._renderer_panel.load_properties(filtered_examples)
        self.counter_example_tab.set_modes(self._renderer_panel.get_variable_renderers())

    def _on_renderer_panel_changed(self) -> None:
        """Apply the latest variable renderer choices to the results content."""
        self.counter_example_tab.set_modes(self._renderer_panel.get_variable_renderers())

    def _property_has_assignments(self, property_address: vehicle_lang.PropertyAddress) -> bool:
        """Return True when assignment artifacts exist for the given property."""
        property_name = self._property_plan_stem(property_address)
        assignments_dir = os.path.join(CACHE_DIR, f"{property_name}-assignments")
        if not os.path.isdir(assignments_dir):
            return False

        for filename in os.listdir(assignments_dir):
            full_path = os.path.join(assignments_dir, filename)
            if os.path.isfile(full_path) and os.path.getsize(full_path) > 0:
                return True
        return False

    def _property_is_negated(self, property_address: vehicle_lang.PropertyAddress) -> bool:
        """Return True when a property's plan marks query checks as negated."""
        property_name = self._property_plan_stem(property_address)
        plan_path = self.cache_location / f"{property_name}.vcl-plan"
        if not plan_path.exists():
            return False

        try:
            with open(plan_path, "r", encoding="utf-8") as plan_file:
                plan_data = json.load(plan_file)
        except Exception:
            return False

        query_meta = plan_data.get("queryMetaData", {}).get("contents", {})
        result = self._find_negated_flag(query_meta)
        return bool(result)

    def _find_negated_flag(self, node) -> bool | None:
        """Search a plan node recursively for a Query.negated flag."""
        if isinstance(node, dict):
            if node.get("tag") == "Query":
                return bool(node.get("contents", {}).get("negated", False))
            for value in node.values():
                nested = self._find_negated_flag(value)
                if nested is not None:
                    return nested
        elif isinstance(node, list):
            for value in node:
                nested = self._find_negated_flag(value)
                if nested is not None:
                    return nested
        return None
    
    def _clear_text_tabs(self):
        """Reset the right-pane editor tab to an empty state."""
        self._set_query_text("Query", "")
        self._set_witness_text("Witness", "")
        self._ensure_editor_visible()
    
    def _ensure_editor_visible(self):
        """Show the right editor pane and give it space."""
        self._splitter.setSizes([400, 400])

    def _process_json_chunk(self, chunk: str):
        """Accumulate and parse complete JSON objects from chunked output."""
        self._json_buffer += chunk
        buf = self._json_buffer
        pos = 0
        length = len(buf)
        start = buf.find("{", pos)
        while start != -1 and pos < length:
            brace_count = 0
            end = start
            for index in range(start, length):
                if buf[index] == "{":
                    brace_count += 1
                elif buf[index] == "}":
                    brace_count -= 1
                if brace_count == 0:
                    end = index
                    candidate = buf[start:end + 1]
                    try:
                        obj = json.loads(candidate)
                        self._handle_json_event(obj)
                    except ValueError:
                        pass
                    pos = end + 1
                    break
            else:
                break
            start = buf.find("{", pos)
        self._json_buffer = buf[pos:]

    def _init_property(self, property_address: vehicle_lang.PropertyAddress):
        """Initialize progress state for a new property."""
        self._current_property_name = property_address.propertyName
        self._property_completed_queries = 0
        key = _address_key(property_address)
        self._property_run_state[key] = PropertyRunState.RUNNING
        self.property_list_view.set_property_running(property_address)

    def _event_property_address(self, property_address) -> vehicle_lang.PropertyAddress:
        """Resolve progress-event property address to a PropertyAddress instance."""
        if isinstance(property_address, vehicle_lang.PropertyAddress):
            return property_address

        property_name = getattr(property_address, "propertyName", str(property_address))
        property_indices = list(getattr(property_address, "propertyIndices", []))
        return vehicle_lang.PropertyAddress(
            propertyName=str(property_name),
            propertyIndices=property_indices,
        )

    def _end_property_transition(self):
        """End transition pause and allow next property start."""
        self._waiting_transition = False

    def _event_query_address(self, query_address):
        """Resolve progress-event query address to a QueryAddress instance."""
        if isinstance(query_address, vehicle_lang.QueryAddress):
            return query_address

        return vehicle_lang.QueryAddress(
            queryID=int(getattr(query_address, "queryID")),
            property=self._event_property_address(getattr(query_address, "property")),
        )

    def _set_query_block_display(
        self,
        query_id: int,
        display_status: str,
        verification_status: Status = Status.UNKNOWN,
    ) -> None:
        """Update a query node's label and color in the currently displayed graph."""
        query_block = self.workflow_generator.get_query_block(query_id)
        if query_block is None:
            return

        query_block.display_status = display_status
        self.workflow_generator.update_status(query_block, verification_status)

        selected_query = self._selected_query_block()
        if selected_query is not None and selected_query.block_ref.id == query_id:
            tab_title = f"{selected_query.block_ref.title} - {selected_query.block_ref.path.split('/')[-1]}"
            self._show_query_details(selected_query.block_ref, tab_title)

    def _start_query_spinner(self, query_id: int) -> None:
        """Mark a query node as running and begin animating its spinner."""
        self._running_query_ids.add(query_id)
        self._set_query_block_display(
            query_id,
            self._query_spinner_frames[self._query_spinner_index],
            Status.UNKNOWN,
        )
        if not self._query_spinner_timer.isActive():
            self._query_spinner_timer.start()

    def _finish_query_spinner(self, query_id: int, satisfied: bool) -> None:
        """Replace a running query spinner with a final SAT/UNSAT state."""
        self._running_query_ids.discard(query_id)
        self._set_query_block_display(
            query_id,
            "SAT" if satisfied else "UNSAT",
            Status.VERIFIED if satisfied else Status.DISPROVEN,
        )
        if not self._running_query_ids:
            self._query_spinner_timer.stop()

    def _advance_query_spinner(self) -> None:
        """Advance the spinner frame for all currently running query nodes."""
        if not self._running_query_ids:
            self._query_spinner_timer.stop()
            return

        self._query_spinner_index = (self._query_spinner_index + 1) % len(self._query_spinner_frames)
        frame = self._query_spinner_frames[self._query_spinner_index]
        for query_id in self._running_query_ids:
            self._set_query_block_display(query_id, frame, Status.UNKNOWN)

    def _reset_query_block_displays(self) -> None:
        """Clear all query-node execution labels in the currently loaded graph."""
        for query_id in list(self.workflow_generator.query_blocks_by_id):
            self._set_query_block_display(query_id, "", Status.UNKNOWN)

    def _handle_json_event(self, event_json):
        """Update verification progress based on decoded JSON events."""
        if isinstance(event_json, list):
            for ev in event_json:
                self._handle_json_event(ev)
            return

        event = vehicle_lang.decode_progress_event(event_json)
        match event:
            case vehicle_lang.VerificationStart():
                self.log_message.emit("Verification started", "blue")
            case vehicle_lang.VerificationFinish():
                self.log_message.emit("Verification finished successfully", "blue")
            case vehicle_lang.MultiPropertyStart():
                pname = event.propertyName
                self.log_message.emit(f"Batch start for '{pname}'", "blue")
            case vehicle_lang.MultiPropertyFinish():
                pname = event.propertyName
                self.log_message.emit(f"Batch finish for '{pname}'", "blue")
            case vehicle_lang.PropertyStart():
                property_address = self._event_property_address(event.propertyAddress)
                self.log_message.emit(
                    f"Property '{property_address.propertyName}' started",
                    "green",
                )

                def init_prop():
                    self._init_property(property_address)

                if self._waiting_transition:
                    QTimer.singleShot(self._property_pause_ms, init_prop)
                else:
                    init_prop()
            case vehicle_lang.PropertyFinish():
                property_address = self._event_property_address(event.propertyAddress)
                self.log_message.emit(
                    f"Property '{property_address.propertyName}' finished",
                    "green",
                )
                self._property_run_state[_address_key(property_address)] = (
                    PropertyRunState.VERIFIED if event.verified else PropertyRunState.DISPROVEN
                )
                self.property_list_view.set_property_result(property_address, event.verified)
                self._waiting_transition = True
                QTimer.singleShot(self._property_pause_ms, self._end_property_transition)
            case vehicle_lang.QueryStart():
                query_address = self._event_query_address(event.queryAddress)
                qid = query_address.queryID
                self.log_message.emit(f"Query {qid} started", "black")
                if self.current_property_address == query_address.property:
                    self._start_query_spinner(qid)
            case vehicle_lang.QueryFinish():
                query_address = self._event_query_address(event.queryAddress)
                qid = query_address.queryID
                self._property_completed_queries += 1
                self.log_message.emit(f"Query {qid} finished", "black")
                if self.current_property_address == query_address.property:
                    self._finish_query_spinner(qid, event.satisfied)
            case _:
                raise vehicle_lang.VehicleInternalError(f"Unknown event type: {type(event)}")
