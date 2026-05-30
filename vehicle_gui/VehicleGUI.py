import os
from pathlib import Path
import traceback 
import asyncio
from xml.parsers.expat import errors
from PyQt6.QtWidgets import (QMainWindow, QVBoxLayout, QPushButton, QWidget,
                             QLabel, QFileDialog, QHBoxLayout, QStatusBar, QMessageBox,
                             QSizePolicy, QFrame, QSplitter,
                             QTabWidget, QApplication,
                             QStackedWidget,
                             QDialog)
from PyQt6.QtCore import Qt, QRunnable, pyqtSlot, QObject, pyqtSignal, QThreadPool
from PyQt6.QtGui import QFontDatabase, QIcon, QKeySequence, QShortcut
import functools
from typing import Callable, List, Optional

from vehicle_lang.error import VehicleUserError
from vehicle_lang.list import SpecificationSummary

from vehicle_gui.components.HeaderLabel import HeaderLabel
from vehicle_gui.specification.code_editor import CodeEditor
from vehicle_gui.error_handling import show_user_error, show_unexpected_error
from vehicle_gui.verification.VerificationOptionsDialog import VerificationOptionsDialog, VerificationOptions
from vehicle_gui.specification.SpecificationModel import SpecificationModel, TypingResult
from vehicle_gui.verification.VerificationView import VerificationTab
from vehicle_gui.specification.ResourceInputsView import ResourceInputsView
from vehicle_gui.specification.ErrorsWidget import ErrorsWidget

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
    def __init__(
        self, operation: Callable, 
        vcl_bindings: SpecificationModel,
        stop_event: asyncio.Event, 
        signals: OperationSignals
    ):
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
        self.setWindowTitle("Vehicle GUI")
        self.setGeometry(100, 100, 1400, 800)

        self.stop_event = asyncio.Event()
        self.input_model = SpecificationModel()
        self.thread_pool = QThreadPool()

        self.verifier_options_dialog = VerificationOptionsDialog(self)

        self.build_ui()

    def build_ui(self):
        """Initialize UI"""
        specification_tab = self._setup_specification_tab()

        self.main_tab = QTabWidget()
        self.main_tab.addTab(specification_tab, "Specification")

        self.setCentralWidget(self.main_tab)
        self._create_status_bar()
        self._connect_ui_signals()

    def _setup_specification_tab(self) -> QWidget:
        """Build specification tab content."""
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self._create_editor_panel())
        splitter.addWidget(self._create_right_input_panel())
        return splitter

    def _create_editor_panel(self) -> QWidget:
        """Create the editor panel and toolbar."""
        editor_header = self._create_editor_header()

        left_layout = QVBoxLayout()
        left_layout.addLayout(editor_header)

        self.editor = CodeEditor(lang="external", theme="vse-style")
        
        left_layout.addWidget(self.editor)
        left_widget = QWidget()
        left_widget.setLayout(left_layout)
        return left_widget

    def _create_editor_header(self) -> QHBoxLayout:
        """Create editor header with file and verification controls."""
        header = HeaderLabel("Editor")

        editor_header_layout = QHBoxLayout()
        editor_header_layout.addWidget(header)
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
        editor_header_layout.addWidget(self.verify_button)
        return editor_header_layout

    def _create_right_input_panel(self) -> QWidget:
        """Create right-side input/errors panel."""
        self.resources_panel = ResourceInputsView(self)
        self.errors_panel = ErrorsWidget(self)

        self.right_panel_stack = QStackedWidget()
        self.right_panel_stack.addWidget(self.resources_panel)
        self.right_panel_stack.addWidget(self.errors_panel)
        self.right_panel_stack.setCurrentWidget(self.resources_panel)
        return self.right_panel_stack

    def _create_status_bar(self) -> None:
        """Create and populate main window status bar."""
        self.status_bar = QStatusBar()
        font = self.status_bar.font()
        font.setPointSize(12)
        self.status_bar.setFont(font)
        self.status_bar.setSizeGripEnabled(False)
        self.status_bar.setContentsMargins(0, 0, 0, 2)
        self.setStatusBar(self.status_bar)

        self.file_path_label = QLabel("No File Open")
        self.file_path_label.setContentsMargins(8, 0, 0, 0)
        self.file_path_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.file_path_label.mouseReleaseEvent = lambda event: self.open_file()
        self.status_bar.addWidget(self.file_path_label)

        sep_fd_cursor = QFrame()
        sep_fd_cursor.setFrameShape(QFrame.Shape.VLine)
        sep_fd_cursor.setFrameShadow(QFrame.Shadow.Sunken)
        self.status_bar.addWidget(sep_fd_cursor)

        self.position_label = QLabel("Ln 1, Col 1")
        self.position_label.setContentsMargins(5, 0, 5, 0)
        self.status_bar.addWidget(self.position_label)

        sep_cursor_space = QFrame()
        sep_cursor_space.setFrameShape(QFrame.Shape.VLine)
        sep_cursor_space.setFrameShadow(QFrame.Shadow.Sunken)
        self.status_bar.addWidget(sep_cursor_space)

        spacer_status = QWidget()
        spacer_status.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.status_bar.addWidget(spacer_status)

        sep_group2 = QFrame()
        sep_group2.setFrameShape(QFrame.Shape.VLine)
        sep_group2.setFrameShadow(QFrame.Shadow.Sunken)
        self.status_bar.addPermanentWidget(sep_group2)

        self.gui_version_label = QLabel(f"VSE Version: {RELEASE_VERSION}")
        self.gui_version_label.setContentsMargins(0, 0, 0, 0)
        self.status_bar.addPermanentWidget(self.gui_version_label)

        sep_vse_verifier = QFrame()
        sep_vse_verifier.setFrameShape(QFrame.Shape.VLine)
        sep_vse_verifier.setFrameShadow(QFrame.Shadow.Sunken)
        self.status_bar.addPermanentWidget(sep_vse_verifier)

        self.vehicle_version_label = QLabel(f"Vehicle Version: {VERSION}")
        self.vehicle_version_label.setContentsMargins(0, 0, 5, 0)
        self.status_bar.addPermanentWidget(self.vehicle_version_label)

    def _connect_ui_signals(self) -> None:
        """Connect cross-component UI signals."""
        self.editor.cursorPositionChanged.connect(self._on_cursor_position_changed)
        self.input_model.signals.specification_path_changed.connect(self._on_specification_path_changed)
        self.input_model.signals.specification_typing_result_changed.connect(self._on_specification_typing_result_changed)        

    ############
    # Actions ##
    ############

    def new_file(self):
        self.editor.clear()
        self.file_path_label.setText("No file opened")
        self.status_bar.showMessage("New file created", 3000)
        self.input_model.set_specification_path(None)
        self.input_model.set_specification_typing_result(None)

    def open_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Open Vehicle Specification", "", "VCL Files (*.vcl);;All Files (*)"
        )
        if not file_path:
            return
        try:
            with open(file_path, 'r', encoding='utf-8') as file:
                self.editor.setPlainText(file.read())
        except Exception as e: 
            show_unexpected_error(
                f"Could not open file: {e}",
                title="Open File Error",
                details=traceback.format_exc(),
                parent=self,
            )
            self.file_path_label.setText("Error opening file")
    
        self.status_bar.showMessage(f"Opened: {file_path}", 3000)
        self.input_model.set_specification_path(file_path)
        self.input_model.type_check()
        
    def save_file(self) -> bool:
        current_file_path = self.input_model.get_specification_path()

        # If no path, it's a "Save As"
        if not current_file_path:
            file_path, _ = QFileDialog.getSaveFileName(
                self, 
                "Save Vehicle Specification", 
                "", 
                "VCL Files (*.vcl);;All Files (*)"
            )
            if not file_path:
                return False
            self.input_model.set_specification_path(file_path)
        
        try:
            with open(current_file_path, 'w', encoding='utf-8') as file:
                file.write(self.editor.toPlainText())
            self.status_bar.showMessage(f"Saved: {current_file_path}", 3000)
            self.editor.document().setModified(False)
        except Exception as e:
            show_unexpected_error(
                f"Could not save file: {e}",
                title="Save File Error",
                details=traceback.format_exc(),
                parent=self,
            )
            self.append_to_problems(f"Error saving file: {e}")
            return False
        
        self.input_model.type_check()
        return True                            

    def _ensure_saved_before_operation(self):
        specification_path = self.input_model.get_specification_path()
        if specification_path and not self.editor.document().isModified():
            return True
    
        if not specification_path:
            msg = "The file needs to be saved before this operation. Save now?"
        else:
            msg = "The file has been modified. Save changes before this operation?"
        
        reply = QMessageBox.question(
            self, "Save File", msg,
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Yes,
        )
        
        if reply == QMessageBox.StandardButton.Cancel:
            return False
        
        return self.save_file()
        
    # --- Compilation and Verification ---
    def verify_spec(self):
        # Ensure the file is saved
        if not self._ensure_saved_before_operation():
            return
        
        # Get the specification summary
        summary = self.input_model.get_specification_summary()
        if not summary:
            show_user_error(
                "Specification has errors. Please fix them before verification.",
                title="Specification Errors",
                parent=self,
            )
            return
        
        # Get the resource inputs from the input view
        resource_inputs = self.resources_panel.get_resource_inputs()
        if not resource_inputs:
            return

        # Get the verifier options
        verification_options = self.verifier_options_dialog.get_verification_options(summary)
        if not verification_options:
            return

        # Build a new verification tab.
        verification_tab = VerificationTab(verification_options)
        tab_index = self.main_tab.addTab(verification_tab, "Verification")
        self.main_tab.setCurrentIndex(tab_index)

        operation_signals = OperationSignals()
        operation_signals.output_chunk.connect(verification_tab._gui_process_output_chunk)
        operation_signals.finished.connect(verification_tab._gui_operation_finished)

        verification_tab.status_message.connect(self.status_bar.showMessage)
        verification_tab.stop_requested.connect(
            lambda: (self.status_bar.showMessage("Attempting to stop verify...", 0), self.stop_event.set())
        )
        verification_tab.begin_verification_run()

        # Start the actual verification
        self._start_vcl_operation(
            verification_options=verification_options,
            skip_save_check=True,
            operation_signals=operation_signals
        )


    def _start_vcl_operation(
        self,
        operation_signals: OperationSignals,
        verification_options: VerificationOptions,
        skip_save_check: bool = False
    ):
        """Common logic to start a VCL verify operation."""

        if not skip_save_check and not self._ensure_saved_before_operation():
            return

        selected_properties = verification_options.selected_properties
        if not selected_properties:
            show_user_error(
                "Please select at least one property to verify.",
                title="No Properties Selected",
                parent=self,
            )
            return

        self.status_bar.showMessage(f"Performing verification... Please wait.", 0)

        self.stop_event.clear()  # Clear any previous stop signal

        # Set up the operation callback and reset progress for verify
        operation = functools.partial(
            self.vcl_bindings.verify,
            verification_options=verification_options,
            stop_event=self.stop_event,
        )
        
        # Create and start worker
        worker = OperationWorker(
            operation=operation,
            vcl_bindings=self.vcl_bindings,
            stop_event=self.stop_event,
            signals=operation_signals
        )
        self.thread_pool.start(worker)

    ####################
    ## Event Handlers ##
    ####################

    def _on_specification_path_changed(self, path: Optional[Path]):
        pathStr = os.path.basename(path) if path else "No File Open"
        self.file_path_label.setText(f"File: {pathStr}")

    def _on_specification_typing_result_changed(self, typing_result: TypingResult):
        self.editor.clear_errors()
        self.errors_panel.clear_errors()
        self.resources_panel.clear_input_boxes()

        match typing_result:
            case None:
                self.right_panel_stack.setCurrentWidget(self.resources_panel)
            case SpecificationSummary():
                summary = typing_result
                self.resources_panel.load_specification_summary(summary)
                self.right_panel_stack.setCurrentWidget(self.resources_panel)
            case _:
                errors = typing_result
                self.editor.add_errors(errors)
                self.errors_panel.set_errors(errors)
                self.right_panel_stack.setCurrentWidget(self.errors_panel)

    def _on_cursor_position_changed(self):
        cursor = self.editor.textCursor()
        line = cursor.blockNumber() + 1
        col = cursor.positionInBlock() + 1
        self.position_label.setText(f"Ln {line}, Col {col}")

    def _on_close_event(self, event):
        if self.stop_event:
            self.stop_event.set() # Signal stop
        self.thread_pool.waitForDone(3000) # Wait up to 3 seconds
        self.thread_pool.clear() # Clear the thread pool
        event.accept()

        if QApplication.instance():
            QApplication.instance().quit()
