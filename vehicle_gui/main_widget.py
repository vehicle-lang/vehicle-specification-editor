import os
import traceback 
import asyncio
from PyQt6.QtWidgets import (QMainWindow, QVBoxLayout, QPushButton, QWidget,
                             QLabel, QFileDialog, QHBoxLayout, QStatusBar, QMessageBox,
                             QSizePolicy, QFrame, QSplitter,
                             QTabWidget, QProgressBar, QApplication,
                             QListWidget, QStackedWidget,
                             QDialog)
from PyQt6.QtCore import Qt, QRunnable, pyqtSlot, QObject, pyqtSignal, QThreadPool, QTimer
from PyQt6.QtGui import QFontDatabase, QIcon, QKeySequence
import functools
from typing import Callable
import json
import math

from vehicle_gui.code_editor import CodeEditor
from vehicle_gui.verifier_options_dialog import VerifierOptionsDialog
from vehicle_gui.vcl_bindings import VCLBindings
from vehicle_gui.verification_view.verification_tab import VerificationTab
from vehicle_gui.resource_view.input_view import InputView

from vehicle_gui.counter_example_view.counter_example_tab import decode_counter_examples

from vehicle_lang import VERSION 

RELEASE_VERSION = "0.1.3"

class OperationSignals(QObject):
    """
    Defines signals to communicate from worker thread to main GUI thread.
    """
    output_chunk = pyqtSignal(str, str)  # tag ('stdout'/'stderr'), chunk_text
    finished = pyqtSignal(int)           # return_code (0=success, 1=error, -1=stopped)
    error = pyqtSignal(str)              # For critical errors in worker setup itself


class OperationWorker(QRunnable):
    def __init__(self, operation: Callable, vcl_bindings: VCLBindings,
                 stop_event: asyncio.Event, signals: OperationSignals):
        super().__init__()
        self.operation = operation
        self.vcl_bindings = vcl_bindings
        self.stop_event = stop_event
        self.signals = signals

    def _callback_fn(self, tag: str, chunk: str):
        self.signals.output_chunk.emit(tag, chunk)

    def _finish_fn(self, return_code: int):
        if self.stop_event.is_set():
            self.signals.finished.emit(-1)  # -1 for user-stopped
        else:
            self.signals.finished.emit(return_code)

    @pyqtSlot()
    def run(self):
        try:
            self.operation(
                callback_fn=self._callback_fn,
                finish_fn=self._finish_fn,
                stop_event=self.stop_event
            )
        except Exception as e:
            tb_str = traceback.format_exc()
            self.signals.output_chunk.emit("stderr", f"Critical Worker Error: {e}\n{tb_str}")
            if self.stop_event.is_set(): # If stop was also requested
                self.signals.finished.emit(-1)
            else:
                self.signals.finished.emit(1)

    
class VehicleGUI(QMainWindow):
    """Vehicle GUI"""
    def __init__(self):
        super().__init__()
        self.stop_event = asyncio.Event()
        self.vcl_bindings = VCLBindings()
        self.vcl_path = None
        self.selected_verifier_path: str | None = None
        self.setWindowTitle("Vehicle GUI")
        self.setGeometry(100, 100, 1400, 800)
        self.current_operation = None  # Tracks 'verify'
        # Buffer for incoming JSON chunks and per-property progress tracking
        self._json_buffer = ""
        self.current_property_name = ""
        self.property_total_queries = 0
        self.property_completed_queries = 0
        # Pause duration before starting next property (ms)
        self.property_pause_ms = 300
         
        # Track if error dialog has been displayed
        self._error_shown = False

        self._waiting_transition = False

        self.thread_pool = QThreadPool()
        self.operation_signals = OperationSignals()
        self.operation_signals.output_chunk.connect(self._gui_process_output_chunk)
        self.operation_signals.finished.connect(self._gui_operation_finished)
        self.verifier_options_dialog = VerifierOptionsDialog(
            current_verifier=self.selected_verifier_path,
            properties=[],
            selected_properties=[],
            parent=self,
        )

        self.show_ui()

    def show_ui(self):
        """Initialize UI"""
        # Create main window widget 
        main_widget = QSplitter(Qt.Orientation.Vertical)
        # Create top tabbed section
        self.main_tab = QTabWidget()
        main_widget.addWidget(self.main_tab)
        # Create each of the tabs
        input_tab = QWidget()
        output_tab = QWidget()
        self.main_tab.addTab(input_tab, "Specification")
        self.verification_tab_index = self.main_tab.addTab(output_tab, "Verification")
        self._set_verification_tab_visible(False)

        # Define the splitter as the main widget
        self.setCentralWidget(main_widget)
        
        # Define layouts for each tab
        input_layout = QVBoxLayout(input_tab)
        output_layout = QVBoxLayout(output_tab)

        # Create main edit area 
        input_edit_layout = QHBoxLayout()

        # Create left area, containing the editor and the console
        left_layout = QVBoxLayout()
        left_label = QLabel("Editor")
        left_label.setAlignment(Qt.AlignmentFlag.AlignLeft)
        font = left_label.font()
        font.setPointSize(14)
        left_label.setFont(font)

        editor_header_layout = QHBoxLayout()
        editor_header_layout.addWidget(left_label)
        editor_header_layout.addStretch()

        self.new_button = QPushButton(QIcon.fromTheme("document-new"), "New")
        self.new_button.clicked.connect(self.new_file)
        editor_header_layout.addWidget(self.new_button)

        self.open_button = QPushButton(QIcon.fromTheme("document-open"), "Open")
        self.open_button.clicked.connect(self.open_file)
        editor_header_layout.addWidget(self.open_button)

        self.save_button = QPushButton(QIcon.fromTheme("document-save"), "Save")
        self.save_button.setShortcut(QKeySequence.StandardKey.Save)
        self.save_button.clicked.connect(self.save_file)
        editor_header_layout.addWidget(self.save_button)

        self.verify_button = QPushButton(QIcon.fromTheme("media-playback-start"), "Verify")
        self.verify_button.clicked.connect(self.verify_spec)
        self.verify_button.setEnabled(False)
        editor_header_layout.addWidget(self.verify_button)

        self.stop_button = QPushButton(QIcon.fromTheme("process-stop", QIcon.fromTheme("media-playback-stop")), "Stop")
        self.stop_button.setToolTip("Stop the current operation")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self.stop_current_operation)
        editor_header_layout.addWidget(self.stop_button)

        left_layout.addLayout(editor_header_layout)

        # Create left editor 
        self.editor = CodeEditor(lang="external", theme="vse-style")
        mono = QFontDatabase.systemFont(QFontDatabase.FixedFont)
        mono.setPointSize(14)
        self.editor.setFont(mono)
        self.editor.setPlaceholderText("Enter your Vehicle specification here...")

        # Add the splitter
        left_layout.addWidget(self.editor) 

        # Add the left layout to the main layout
        input_edit_layout.addLayout(left_layout, 3)

        # Create right area for resource boxes and output
        right_layout = QVBoxLayout()
        self.right_panel_title = QLabel("Input")
        self.right_panel_title.setAlignment(Qt.AlignmentFlag.AlignLeft)
        self.right_panel_title.setIndent(10)
        font = self.right_panel_title.font()
        font.setPointSize(14)
        self.right_panel_title.setFont(font)
        right_layout.addWidget(self.right_panel_title)

        # Create resource view widget
        self.input_view = InputView(error_callback=self._show_error)
        self.input_view.inputs_complete_changed.connect(self._update_verify_button_state)

        # Build stacked right panel so we can swap Input and Errors views.
        self.right_panel_stack = QStackedWidget()

        self.input_panel = QWidget()
        input_panel_layout = QVBoxLayout(self.input_panel)
        input_panel_layout.setContentsMargins(0, 0, 0, 0)
        input_panel_layout.addWidget(self.input_view)

        self.errors_panel = QWidget()
        errors_panel_layout = QVBoxLayout(self.errors_panel)
        errors_panel_layout.setContentsMargins(0, 0, 0, 0)
        self.errors_list = QListWidget()
        self.errors_list.setWordWrap(True)
        self.errors_list.setAlternatingRowColors(True)
        self.errors_list.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        self.errors_list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.errors_list.setStyleSheet(
            "QListWidget {"
            "  border: 1px solid #d9a3a3;"
            "  border-radius: 6px;"
            "  background: #fff7f7;"
            "}"
            "QListWidget::item {"
            "  border-bottom: 1px solid #efd3d3;"
            "  padding: 8px;"
            "}"
        )
        errors_panel_layout.addWidget(self.errors_list)

        self.right_panel_stack.addWidget(self.input_panel)
        self.right_panel_stack.addWidget(self.errors_panel)
        self.right_panel_stack.setCurrentWidget(self.input_panel)
        right_layout.addWidget(self.right_panel_stack)

        # Create output box
        self.query_tab = VerificationTab()
        output_layout.addWidget(self.query_tab)

        # Set size policy for output box
        self.input_view.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.query_tab.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.input_view.setMinimumWidth(200)
        input_edit_layout.addLayout(right_layout, 2)
        input_layout.addLayout(input_edit_layout)

        # Create status bar
        self.status_bar = QStatusBar()
        font = self.status_bar.font()
        font.setPointSize(12)
        self.status_bar.setFont(font)
        self.status_bar.setSizeGripEnabled(False)
        self.status_bar.setContentsMargins(0, 0, 0, 2)
        self.setStatusBar(self.status_bar)

        # File path label
        self.file_path_label = QLabel("No File Open")
        self.file_path_label.setContentsMargins(8, 0, 0, 0)
        self.file_path_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.file_path_label.mouseReleaseEvent = lambda event: self.open_file()
        self.status_bar.addWidget(self.file_path_label)

        # Separator between file display and cursor position
        sep_fd_cursor = QFrame()
        sep_fd_cursor.setFrameShape(QFrame.Shape.VLine)
        sep_fd_cursor.setFrameShadow(QFrame.Shadow.Sunken)
        self.status_bar.addWidget(sep_fd_cursor)

        # Cursor position label
        self.position_label = QLabel("Ln 1, Col 1")
        self.position_label.setContentsMargins(5, 0, 5, 0)
        self.status_bar.addWidget(self.position_label)

        # Spacer between cursor position and spacer
        sep_cursor_space = QFrame()
        sep_cursor_space.setFrameShape(QFrame.Shape.VLine)
        sep_cursor_space.setFrameShadow(QFrame.Shadow.Sunken)
        self.status_bar.addWidget(sep_cursor_space)

        # Big expanding spacer
        spacer_status = QWidget()
        spacer_status.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.status_bar.addWidget(spacer_status)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.progress_bar.setVisible(False)
        self.status_bar.addPermanentWidget(self.progress_bar)

        # Separator before version and verifier
        sep_group2 = QFrame()
        sep_group2.setFrameShape(QFrame.Shape.VLine)
        sep_group2.setFrameShadow(QFrame.Shadow.Sunken)
        self.status_bar.addPermanentWidget(sep_group2)
        
        # Version label
        self.gui_version_label = QLabel(f"VSE Version: {RELEASE_VERSION}")
        self.gui_version_label.setContentsMargins(0, 0, 0, 0)
        self.status_bar.addPermanentWidget(self.gui_version_label)

        # Separator between VSE version and vehicle version
        sep_vse_verifier = QFrame()
        sep_vse_verifier.setFrameShape(QFrame.Shape.VLine)
        sep_vse_verifier.setFrameShadow(QFrame.Shadow.Sunken)
        self.status_bar.addPermanentWidget(sep_vse_verifier)
        
        self.vehicle_version_label = QLabel(f"Vehicle Version: {VERSION}")
        self.vehicle_version_label.setContentsMargins(0, 0, 5, 0)
        self.status_bar.addPermanentWidget(self.vehicle_version_label)

        # Connect cursor movements to update the position indicator
        self.editor.cursorPositionChanged.connect(self.update_cursor_position)

    # --- File Operations ---

    def new_file(self):
        self.editor.clear()
        self.query_tab.clear()
        self.file_path_label.setText("No file opened")
        self.status_bar.showMessage("New file created", 3000)
        self.vcl_path = None
        self.vcl_bindings.clear()
        self.verifier_options_dialog.reset_selected_properties_state()
        self._set_verification_tab_visible(False)
        self.input_view.clear_input_boxes()
        self._update_verify_button_state()

    def open_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Vehicle Specification", "", "VCL Files (*.vcl);;All Files (*)"
        )
        if not file_path:
            return
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                self.editor.setPlainText(file.read())
            self.status_bar.showMessage(f"Opened: {file_path}", 3000)
            self.set_vcl_path(file_path)

            if not self.is_valid_vcl():
                return
            # Regenerate resource inputs and properties
            self.input_view.load_inputs(self.vcl_bindings)               
            self._update_verify_button_state()

        except Exception as e: 
            QMessageBox.critical(self, "Open File Error", f"Could not open file: {e}")
            self.file_path_label.setText("Error opening file")
            # Clear resources if file fails to load
            self.input_view.clear_input_boxes()         
            self._update_verify_button_state()

        # Load available properties and preserve current selection where possible
        properties = self.vcl_bindings.properties()
        self.verifier_options_dialog.set_properties(properties)
    
    def save_file(self):
        current_file_path = self.vcl_path

        # If no path, it's a "Save As"
        if not current_file_path:      
            file_path, _ = QFileDialog.getSaveFileName(
                self, "Save Vehicle Specification", "", "VCL Files (*.vcl);;All Files (*)"
            )
            if not file_path:
                return False
            current_file_path = file_path
        try:
            with open(current_file_path, 'w', encoding='utf-8') as file:
                file.write(self.editor.toPlainText())
            self.status_bar.showMessage(f"Saved: {current_file_path}", 3000)
            self.set_vcl_path(current_file_path)
            self.editor.document().setModified(False) 
        
        except Exception as e:
            QMessageBox.critical(self, "Save File Error", f"Could not save file: {e}")
            self.append_to_problems(f"Error saving file: {e}")
            self.input_view.clear_input_boxes()
            return False   
        
        if not self.is_valid_vcl():
            self.input_view.clear_input_boxes()
            return False
        
        # Regenerate input boxes and properties
        self.regenerate_input_boxes()
        properties = self.vcl_bindings.properties()
        self.verifier_options_dialog.set_properties(properties)
        self._update_verify_button_state()
        
        return True                            

    def save_before_operation(self):
        if not self.vcl_path or self.editor.document().isModified():
            if not self.vcl_path:
                 msg = "The file needs to be saved before this operation. Save now?"
            else:
                 msg = "The file has been modified. Save changes before this operation?"
            
            reply = QMessageBox.question(
                self, "Save File", msg,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Yes,
            )
            return reply == QMessageBox.StandardButton.Yes and self.save_file()
        return self.save_file()
    
    # --- Verifier Management ---

    def _choose_verifier_for_verification(self) -> tuple[str, list[str]] | None:
        """Open the verifier picker popup and return verifier path and selected properties."""
        properties = self.vcl_bindings.properties()
        self.verifier_options_dialog.sync_state(self.selected_verifier_path, properties)

        if self.verifier_options_dialog.exec() != int(QDialog.DialogCode.Accepted):
            return None

        self.selected_verifier_path = self.verifier_options_dialog.selected_verifier_path()
        return self.selected_verifier_path, self.verifier_options_dialog.selected_properties()

    # --- Compilation and Verification ---

    @pyqtSlot(str, str)
    def _gui_process_output_chunk(self, tag: str, chunk: str):
        """Processes output chunks received from the worker thread."""
        if tag == "stderr":
            # Distinguish warnings vs errors on stderr
            text = chunk.strip()
            if text.lower().startswith("warning") or "warning" in text.lower():
                # Log warnings in yellow without interrupting flow
                self.append_to_log(chunk, color='yellow')
            else:
                # Handle errors via common error handler
                self._show_error(chunk)
            return

        if self.current_operation == 'verify' and tag == 'stdout':
            # Parse JSON chunks for verify operations
            self._process_json_chunk(chunk)
            return
        # Normal stdout: timestamped output
        self.append_to_log(chunk)

    @pyqtSlot(int)
    def _gui_operation_finished(self, return_code: int):
        """Handles the completion of a VCL operation from the worker thread."""
        self.progress_bar.setVisible(False)  # Hide progress bar when operation completes
        # If an error dialog was shown during this operation, suppress success/failure logs and clear status
        if self._error_shown:
            self.status_bar.clearMessage()
            self.current_operation = None
            return
        self.stop_button.setVisible(False)
        self.stop_button.setEnabled(False)

        if return_code == 0: # Success
            msg = f"{self.current_operation.capitalize()} completed successfully."
            self.status_bar.showMessage(msg, 5000)
            self.append_to_log(f"\n--- {self.current_operation.capitalize()} finished successfully. ---")
            # If verify, list any failed properties and their queries
            if self.current_operation == 'verify':
                try:
                    failures = decode_counter_examples()
                    if failures:
                        # Group failures by property name
                        groups = {}
                        for key, tensor in failures.items():
                            # key format: '<property>-assignments-<var>'
                            prop = key.split('-assignments-')[0]
                            groups.setdefault(prop, []).append((key, tensor))
                        # Log each property's result
                        for prop, items in groups.items():
                            # Property header
                            self.append_to_log(f"  {prop}", color='red')
                            # Result line
                            self.append_to_log(f"    Verifier found a counterexample", color='red')
                            # Show sample vector for each counterexample variable
                            for _, tensor in items:
                                try:
                                    flat = tensor.flatten()
                                    sample = flat[:5].tolist()
                                    self.append_to_log(f"      x: {sample}", color='red')
                                except Exception:
                                    self.append_to_log(f"      x: {tensor}", color='red')
                    else:
                        # All passed
                        self.append_to_log("All properties hold - Verifier found no counterexamples", color='green')
                except Exception:
                    pass
        elif return_code == -1: # Stopped by user
            self.status_bar.showMessage(f"{self.current_operation.capitalize()} stopped by user.", 5000)
            self.append_to_log(f"\n--- {self.current_operation.capitalize()} stopped by user. ---")
        else: # Error
            # Handle error using common error handler
            self._show_error(f"\n--- {self.current_operation.capitalize()} failed. ---")
        
        self.query_tab.refresh_properties()
        if self.current_operation == "verify":
            # Wait a moment to ensure all files are written
            QTimer.singleShot(500, self.query_tab.counter_example_tab.refresh_from_cache)
        self.current_operation = None
        self._update_verify_button_state()

    def stop_current_operation(self):
        # Only stop if an operation is active
        if not self.current_operation:
            return
        self.status_bar.showMessage(f"Attempting to stop {self.current_operation}...", 0)
        self.stop_event.set()
        self.stop_button.setEnabled(False)
    
    def _start_vcl_operation(
        self,
        operation_name: str,
        verifier_path: str | None = None,
        selected_properties: list[str] | None = None,
        skip_save_check: bool = False,
    ):
        """Common logic to start a VCL verify operation."""
        # Reset error state for new operation
        self._error_shown = False

        if not skip_save_check and not self.save_before_operation():
            return

        self.input_view.assign_inputs(self.vcl_bindings)
        loaded_resources = self.input_view.get_loaded_inputs()
        if not all(loaded_resources):
            QMessageBox.warning(self, "Resource Error", "Please load all required resources (networks, datasets, parameters) before compilation/verification")
            return
        
        if operation_name == "verify":
            selected_properties = selected_properties or []
            if not selected_properties:
                QMessageBox.warning(self, "No Properties Selected", "Please select at least one property to verify.")
                return
            # Reset progress tracking
            self._json_buffer = ""
            self.verify_total_queries = 0
            self.verify_completed_queries = 0
            self.progress_bar.setValue(0)
            self.progress_bar.setMaximum(0)

        self.status_bar.showMessage(f"Performing {operation_name.capitalize()}... Please wait.", 0)
        self.verify_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.current_operation = operation_name
        # Show and reset progress bar for operation
        self.progress_bar.reset()
        self.progress_bar.setVisible(True)

        self.stop_event.clear()  # Clear any previous stop signal

        # Set up the operation callback and reset progress for verify
        if operation_name == "verify":
            # Reset per-property progress tracking
            self._json_buffer = ""
            self.current_property_name = ""
            self.property_total_queries = 0
            self.property_completed_queries = 0
            self.progress_bar.reset()
            operation = functools.partial(
                self.vcl_bindings.verify,
                verifier_path=verifier_path,
                properties=selected_properties,
                stop_event=self.stop_event,
            )
        else:
            return
        # Create and start worker
        worker = OperationWorker(
            operation=operation,
            vcl_bindings=self.vcl_bindings,
            stop_event=self.stop_event,
            signals=self.operation_signals
        )
        self.thread_pool.start(worker)

    def verify_spec(self):
        if not self.save_before_operation():
            return
        verify_options = self._choose_verifier_for_verification()
        if not verify_options:
            return
        verifier_path, selected_properties = verify_options
        self._set_verification_tab_visible(True)
        self.main_tab.setCurrentIndex(self.verification_tab_index)
        self.query_tab.set_allowed_properties(selected_properties)
        self._start_vcl_operation(
            "verify",
            verifier_path=verifier_path,
            selected_properties=selected_properties,
            skip_save_check=True,
        )

    # --- Resource Management ---

    def regenerate_input_boxes(self):
        """Regenerate input boxes, preserving any already-set values."""
        self.input_view.load_inputs(self.vcl_bindings)

    def _update_verify_button_state(self):
        """Enable Verify only when all inputs are loaded and no operation is running."""
        can_verify = (
            self.current_operation is None
            and self.vcl_path is not None
            and self.input_view.all_inputs_loaded()
        )
        self.verify_button.setEnabled(can_verify)

    # --- Type Checking ---

    def is_valid_vcl(self):
        # Reset per-check dialog guard so repeated saves can surface errors again.
        self._error_shown = False
        # Clear previous editor errors
        self.editor.clear_errors()
        errors = self.vcl_bindings.type_check()

        if errors:
            errors_list = []
            for idx, error in enumerate(errors, start=1):
                lines = [
                    f"Error {idx}",
                    f"Problem: {error.get('problem', 'Unknown problem')}",
                    f"Fix: {error.get('fix', 'No suggested fix available')}",
                ]
                provenance = error.get('provenance')
                if provenance:
                    lines.append(f"Location: {provenance.get('contents')}")
                errors_list.append("\n".join(lines))

            self._show_errors_panel(errors_list)

            # Keep type-check errors in the Errors panel and editor highlights.
            self.status_bar.showMessage("Type errors found. See the Errors panel.", 5000)
            self.append_to_log("Type Check Errors\n" + "\n".join(errors_list))
            self.editor.add_errors(errors)
            return False
        
        self._show_input_panel()
        return True

    def _show_input_panel(self):
        self.right_panel_title.setText("Input")
        self.right_panel_stack.setCurrentWidget(self.input_panel)

    def _show_errors_panel(self, errors_list: list[dict]):
        self.right_panel_title.setText("Errors")
        self.errors_list.clear()
        for error in errors_list:
            self.errors_list.addItem(error)
        self.right_panel_stack.setCurrentWidget(self.errors_panel)

    # --- Utility Methods ---

    def set_vcl_path(self, path):
        self.vcl_bindings.clear() # Clear any old bindings/data
        self.vcl_bindings.vcl_path = path
        self.vcl_path = path
        self.verifier_options_dialog.reset_selected_properties_state()
        self._set_verification_tab_visible(False)
        self.query_tab.set_allowed_properties(None)
        self.file_path_label.setText(f"File: {os.path.basename(path)}")
        self.query_tab.clear() # Clear previous output for new file
        self._update_verify_button_state()

    def _set_verification_tab_visible(self, visible: bool) -> None:
        """Show/hide the top-level Verification tab."""
        self.main_tab.setTabVisible(self.verification_tab_index, visible)

    def update_cursor_position(self):
        cursor = self.editor.textCursor()
        line = cursor.blockNumber() + 1
        col = cursor.positionInBlock() + 1
        self.position_label.setText(f"Ln {line}, Col {col}")

    def closeEvent(self, event):
        if self.current_operation:
            reply = QMessageBox.question(self, "Confirm Exit",
                                         f"A '{self.current_operation}' operation is in progress. "
                                         "Stopping it and exiting might take a moment. Exit anyway?",
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                         QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                if self.stop_event:
                    self.stop_event.set() # Signal stop
                self.thread_pool.waitForDone(3000) # Wait up to 3 seconds
                self.thread_pool.clear() # Clear the thread pool
                event.accept()
            else:
                event.ignore()
                return
        else:
            event.accept()

        if QApplication.instance():
            QApplication.instance().quit()

    def append_to_log(self, message: str, color: str = None):
        """Log to stdout now that the Output panel has been removed."""
        del color
        print(message)
    
    def _show_error(self, message: str):
        """Display an error message in a pop-up dialog."""
        first_error = not self._error_shown
        if not first_error:
            return

        QMessageBox.critical(self, "Vehicle Error", message)
        self.status_bar.clearMessage()
        self._error_shown = True
        self.stop_current_operation()
        self.stop_button.setVisible(False)
        self.stop_button.setEnabled(False)
        self.progress_bar.setVisible(False)
        self.current_operation = None
        self._update_verify_button_state()

    def _process_json_chunk(self, chunk: str):
        """Accumulate and parse complete JSON objects from chunked output."""
        # Append new data to buffer
        self._json_buffer += chunk
        """
        Accumulate and parse complete JSON objects from chunked output using brace matching.
        """
        buf = self._json_buffer
        pos = 0
        length = len(buf)
        # Find JSON objects by matching braces
        start = buf.find('{', pos)
        while start != -1 and pos < length:
            brace_count = 0
            end = start
            for i in range(start, length):
                if buf[i] == '{':
                    brace_count += 1
                elif buf[i] == '}':
                    brace_count -= 1
                if brace_count == 0:
                    end = i
                    candidate = buf[start:end+1]
                    try:
                        obj = json.loads(candidate)
                        self._handle_json_event(obj)
                    except ValueError:
                        # Incomplete or invalid JSON
                        pass
                    pos = end + 1
                    break
            else:
                # No complete JSON object found
                break
            start = buf.find('{', pos)
        # Retain unprocessed part of buffer
        self._json_buffer = buf[pos:]

    def _init_property(self, prop: str, total: int):
        """Initialize progress bar for a new property."""
        self.current_property_name = prop
        self.property_total_queries = total
        self.property_completed_queries = 0
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(0)
        self.progress_bar.setFormat(f"{prop}: %v/%m (%p%)")

    def _end_property_transition(self):
        """End transition pause and allow next property start."""
        self._waiting_transition = False

    def _handle_json_event(self, event):
        """Update progress bar based on JSON verification events."""
        # Some JSON chunks may be lists of events
        if isinstance(event, list):
            for ev in event:
                self._handle_json_event(ev)
            return
        tag = event.get('tag')
        # Human-readable logging for JSON events
        if tag == 'VerificationStart':
            self.append_to_log('Verification started', color='blue')
        elif tag == 'VerificationFinish':
            self.append_to_log('Verification finished successfully', color='blue')
        elif tag == 'MultiPropertyStart':
            contents = event.get('contents')
            if not isinstance(contents, dict):
                contents = {}
            pname = contents.get('propertyName', '')
            self.append_to_log(f"Batch start for '{pname}'", color='blue')
        elif tag == 'MultiPropertyFinish':
            contents = event.get('contents')
            if not isinstance(contents, dict):
                contents = {}
            pname = contents.get('propertyName', '')
            self.append_to_log(f"Batch finish for '{pname}'", color='blue')
        # Handle per-property progress
        if tag == 'PropertyStart':
            contents = event.get('contents')
            if not isinstance(contents, dict):
                contents = {}
            prop = contents.get('propertyName', '')
            total = contents.get('numberOfQueries', 0)
            # Log property start
            self.append_to_log(f"Property '{prop}' started ({total} queries)", color='green')
            # Schedule or perform initialization based on transition state
            def init_prop():
                self._init_property(prop, total)
            if self._waiting_transition:
                QTimer.singleShot(self.property_pause_ms, init_prop)
            else:
                init_prop()
        elif tag == 'QueryStart':
            contents = event.get('contents')
            if not isinstance(contents, dict):
                contents = {}
            qid = contents.get('queryID', '')
            self.append_to_log(f"Query {qid} started", color='black')
            # Show halfway progress if available
            if self.property_total_queries > 0:
                half_value = math.ceil(self.property_completed_queries + 0.5)
                self.progress_bar.setValue(half_value)
        elif tag == 'QueryFinish':
            contents = event.get('contents')
            if not isinstance(contents, dict):
                contents = {}
            qid = contents.get('queryID', '')
            # Increment completed queries
            self.property_completed_queries += 1
            self.progress_bar.setValue(self.property_completed_queries)
            self.append_to_log(f"Query {qid} finished", color='black')
        elif tag == 'PropertyFinish':
            # Ensure progress is complete for this property
            self.progress_bar.setValue(self.property_total_queries)
            self.append_to_log(f"Property '{self.current_property_name}' finished", color='green')
            # Enter transition pause before next property
            self._waiting_transition = True
            QTimer.singleShot(self.property_pause_ms, self._end_property_transition)