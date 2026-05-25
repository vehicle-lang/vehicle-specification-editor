import os
import json

from PyQt6.QtWidgets import QTabWidget, QTextEdit, QSizePolicy, QWidget, QVBoxLayout, QComboBox, QLabel, QHBoxLayout, QSplitter
from PyQt6.QtCore import pyqtSignal, Qt
from pathlib import Path

from vehicle_gui.counter_example_view.counter_example_tab import CounterExampleTab
from vehicle_gui.query_view.verification.blocks import Status, PropertyQuantifier
from vehicle_gui.query_view.graphics.block_graphics import BlockGraphics
from vehicle_gui.query_view.graphics.graphics_scene import GraphicsScene
from vehicle_gui.query_view.graphics.graphics_view import GraphicsView
from vehicle_gui.query_view.verification import VerificationWorkflow
from vehicle_gui.vcl_bindings import CACHE_DIR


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


class QueryTab(QTabWidget):
    """Verification node editor widget with property dropdown navigation"""
    property_changed = pyqtSignal(str)
    
    def __init__(self, parent=None, cache_location=CACHE_DIR):
        super().__init__(parent)
        self.cache_location = Path(cache_location)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        # Setup tab behavior
        self.setMovable(True)
        
        # Create workflow components
        self.graphics_scene = GraphicsScene()
        self.graphics_view = GraphicsView(self.graphics_scene)
        self.workflow_generator = VerificationWorkflow(self.graphics_scene, self.graphics_view)
        self.property_loader = PropertyLoader(self.workflow_generator)
        
        # Create and add workflow tab
        self._workflow_widget = self._create_workflow_widget()
        self.addTab(self._workflow_widget, "Queries")
        
        # Create counterexample tab and set as results widget for workflow
        self.counter_example_tab = CounterExampleTab()
        self.addTab(self.counter_example_tab, "Results")

          # Ensure the workflow tab is selected
        self.setCurrentIndex(0)

        # Connect signals and load initial property
        BlockGraphics.signals.query_double_clicked.connect(self._on_query_double_clicked)
        self._populate_property_dropdown()
        self._load_current_property()

        
    def _create_workflow_widget(self):
        """Create workflow widget with property dropdown + split editor pane."""
        widget = QWidget()
        layout = QVBoxLayout(widget)

        # Property selection header
        header = QHBoxLayout()
        header.addWidget(QLabel("Property:"))

        self.property_dropdown = QComboBox()
        self.property_dropdown.setMinimumWidth(150)
        self.property_dropdown.currentTextChanged.connect(self._on_property_changed)
        header.addWidget(self.property_dropdown)
        header.addStretch()

        layout.addLayout(header)

        self._splitter = QSplitter(Qt.Orientation.Horizontal)
        self._splitter.setChildrenCollapsible(False)

        # Left side: the existing graphics view (tree/workflow)
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(self.graphics_view)
        left.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)

        # Right side: editor tabs for opened query files
        self._editor_tabs = QTabWidget()
        self._editor_tabs.hide() 
        self._editor_tabs.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)

        self._splitter.addWidget(left)
        self._splitter.addWidget(self._editor_tabs)

        self._splitter.setSizes([800, 0])

        layout.addWidget(self._splitter)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)

        return widget
        
    def _populate_property_dropdown(self):
        """Populate dropdown with available properties"""
        properties = []
        self.property_dropdown.clear()

        if self.cache_location.exists():
            pattern = "*.vcl-plan"
            plan_files = list(self.cache_location.glob(pattern))
            properties.extend([f.stem for f in plan_files])

        self.property_dropdown.addItems(properties if properties else ["No properties found"])
    
    def _on_property_changed(self, property_name: str):
        """Handle property selection change"""
        if property_name and property_name != "No properties found":
            self._load_current_property()
            self.property_changed.emit(property_name)
    
    def _load_current_property(self):
        """Load the currently selected property"""
        property_name = self.property_dropdown.currentText()
        if property_name and property_name != "No properties found":
            self.property_loader.load_property(property_name, self.cache_location)
    
    def _on_query_double_clicked(self, file_path: str, tab_title: str):
        """Handle query double-click by opening file in new tab"""
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                content = file.read()
            self.add_text_tab(tab_title, content)
        except Exception as e:
            error_content = f"Error reading query file: {file_path}\n\nError: {str(e)}"
            self.add_text_tab(f"Error - {tab_title}", error_content)
    
    def add_text_tab(self, title: str, text: str) -> int:
        """Add a new text tab"""
        for i in range(self._editor_tabs.count()):
            if self._editor_tabs.tabText(i) == title:
                self._editor_tabs.setCurrentIndex(i)
                self._ensure_editor_visible()
                return i

        editor = QTextEdit()
        editor.setReadOnly(True)
        editor.setPlainText(text)
        idx = self._editor_tabs.addTab(editor, title)
        self._editor_tabs.setCurrentIndex(idx)
        self._ensure_editor_visible()
        return idx
    
    def clear(self):
        """Clear workflow and text tabs"""
        self.workflow_generator.clear_workflow()
        self._clear_text_tabs()
    
    def refresh_properties(self):
        """Refresh available properties list"""
        current = self.property_dropdown.currentText()
        self._populate_property_dropdown()
        self.property_dropdown.setCurrentIndex(0)
        self._load_current_property()
    
    def _clear_text_tabs(self):
        """Remove all right-pane editor tabs."""
        for i in range(self._editor_tabs.count() - 1, -1, -1):
            w = self._editor_tabs.widget(i)
            self._editor_tabs.removeTab(i)
            if w:
                w.deleteLater()
        self._collapse_editor_if_needed()
    
    def _ensure_editor_visible(self):
        """Show the right editor pane and give it space."""
        if self._editor_tabs.isHidden():
            self._editor_tabs.show()
        self._splitter.setSizes([400, 400])

    def _collapse_editor_if_needed(self):
        """Hide the right editor pane when no tabs remain."""
        if self._editor_tabs.count() == 0:
            self._editor_tabs.hide()
            # Collapse everything to the left again
            self._splitter.setSizes([800, 0])
