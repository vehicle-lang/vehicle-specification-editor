from collections import Counter
from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QCloseEvent, QKeySequence
from PyQt6.QtWidgets import QHBoxLayout, QMainWindow, QMessageBox, QStackedWidget, QVBoxLayout, QWidget

from vehicle_gui.language_server.LanguageClient import LanguageClient
from vehicle_gui.project.RecentSpecs import RecentSpecs
from vehicle_gui.renderers.RendererRegistry import RendererRegistry
from vehicle_gui.settings import RENDERERS_DIR
from vehicle_gui.project.VerifySettings import VerifySettings
from vehicle_gui.shell.Sidebar import Page, Sidebar
from vehicle_gui.shell.SpecSwitcher import SpecSwitcher
from vehicle_gui.shell.StartScreen import StartScreen
from vehicle_gui.shell.StatusBar import StatusBar
from vehicle_gui.shell.Toolbar import Toolbar
from vehicle_gui.specification.SpecFiles import SpecFiles
from vehicle_gui.specification.SpecificationModel import SpecificationModel
from vehicle_gui.specification.SpecificationView import SpecificationView
from vehicle_gui.specification.ServerDocument import ServerDocument
from vehicle_gui.specification.ResolvedSummary import ResolvedSummary
from vehicle_gui.specification.SpecResources import SpecResources
from vehicle_gui.error_handling import show_failure
from vehicle_gui.itp.ItpPage import ItpPage
from vehicle_gui.training.TrainingPage import TrainingPage
from vehicle_gui.verification.CurrentInputs import CurrentInputs
from vehicle_gui.verification.ResultMarkers import ResultMarkers
from vehicle_gui.verification.ResultsStore import ResultsStore, last_counts
from vehicle_gui.verification.Status import Status
from vehicle_gui.project.LogicChoice import LogicChoice
from vehicle_gui.project.SpecProject import SpecProject
from vehicle_gui.verification.VerificationResults import VerificationResults, scalar_address
from vehicle_gui.verification.VerificationRunner import VerificationRunner
from vehicle_gui.verification.VerifyLauncher import VerifyLauncher
from vehicle_gui.verification.WitnessRendering import WitnessRendering
from vehicle_gui.verification.VerifyPage import VerifyPage


class MainWindow(QMainWindow):
    """
    The application window: the start screen until a specification is open,
    then the workspace of sidebar, toolbar and the Spec, Training, Verify and ITP pages.
    It only puts the parts together; each part does its own work.
    """

    DEFAULT_WIDTH, DEFAULT_HEIGHT = 1366, 768

    def __init__(self, recent: RecentSpecs | None = None):
        super().__init__()
        self.setWindowTitle("Vehicle")
        self.resize(self.DEFAULT_WIDTH, self.DEFAULT_HEIGHT)

        self._recent = recent or RecentSpecs()
        self._model = SpecificationModel()
        self._renderers = RendererRegistry(RENDERERS_DIR, self)
        self.resources = SpecResources(self._model, self._renderers, self)
        self._resolved = ResolvedSummary(self._model, self.resources, self)
        self.spec_view = SpecificationView(self._model, self.resources, self._resolved)
        self._results = VerificationResults(self)
        self._store = ResultsStore(self._results, self)
        self._runner = VerificationRunner(self)
        self._markers = ResultMarkers(self._results, self.spec_view, self)
        self._verify_page = VerifyPage(self._results, WitnessRendering(self.resources, self))
        self._run_buttons = self._verify_page.run_buttons
        self.files = SpecFiles(self, self.spec_view.editor, self._model, self._recent)
        self._language_client = LanguageClient(parent=self)
        self._server_document = ServerDocument(self._language_client, self.files.document, self._model, self)
        self._inputs = CurrentInputs(self.files.document, self.resources, self)
        self._file_actions = self._create_file_actions()
        self._switcher = SpecSwitcher(self._recent.paths, self._file_actions, self._last_results)
        self._toolbar = Toolbar(self._switcher)
        self._launcher = VerifyLauncher(
            self, self._run_buttons.verify.settings_anchor,
            self._model, self.files, self.resources, self._resolved, self._inputs, self._results, self._runner,
        )

        self._sidebar = Sidebar()
        self._start = StartScreen()
        self._status = StatusBar()

        self._training_page = TrainingPage()
        self._itp_page = ItpPage()
        self._page_widgets: dict[Page, QWidget] = {
            Page.SPEC: self.spec_view,
            Page.TRAINING: self._training_page,
            Page.VERIFY: self._verify_page,
            Page.ITP: self._itp_page,
        }
        self._pages = QStackedWidget()
        for widget in self._page_widgets.values():
            self._pages.addWidget(widget)

        self._screens = QStackedWidget()
        self._screens.addWidget(self._start)
        self._screens.addWidget(self._build_workspace())
        self.setCentralWidget(self._screens)
        self.setStatusBar(self._status)

        self._connect()
        self._show_start_screen()
        self._language_client.start()
        if self._renderers.load_errors:
            self._status.showMessage(str(self._renderers.load_errors[0]))

    # Layout

    def _build_workspace(self) -> QWidget:
        content = QVBoxLayout()
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(0)
        content.addWidget(self._toolbar)
        content.addWidget(self._pages, 1)

        workspace = QWidget()
        workspace.setObjectName("Workspace")
        row = QHBoxLayout(workspace)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self._sidebar)
        row.addLayout(content, 1)
        self._workspace = workspace
        return workspace

    def _create_file_actions(self) -> list[QAction]:
        def action(text: str, shortcut: QKeySequence.StandardKey | str, slot) -> QAction:
            result = QAction(text, self)
            result.setShortcut(QKeySequence(shortcut))
            result.triggered.connect(slot)
            self.addAction(result)  # So the shortcut works anywhere in the window.
            return result

        new = action("New specification", QKeySequence.StandardKey.New, self.files.new)
        open_ = action("Open…", QKeySequence.StandardKey.Open, lambda: self.files.open())
        save_as = action("Save as…", "Ctrl+Shift+S", self.files.save_as)
        action("Save", QKeySequence.StandardKey.Save, self.files.save)
        close = action("Close", "Ctrl+W", self.files.close)
        close.setToolTip("Back to the start screen")
        return [new, open_, save_as, close]

    # Wiring

    def _connect(self) -> None:
        self._start.new_requested.connect(self.files.new)
        self._start.open_requested.connect(lambda: self.files.open())
        self._start.recent_spec_chosen.connect(self.files.open)
        self._start.recent_spec_removal_requested.connect(self._remove_recent_spec)
        self._switcher.recent_spec_chosen.connect(self.files.open)
        self.files.spec_opened.connect(self._show_workspace)
        self.files.spec_closed.connect(self._show_start_screen)

        self._sidebar.page_selected.connect(self._show_page)
        self._training_page.logic_choice_changed.connect(self._save_training_logic)
        self._itp_page.target_changed.connect(self._save_itp_target)
        self._sidebar.settings_clicked.connect(self._edit_settings_from_sidebar)
        self._run_buttons.verify.triggered.connect(self._launcher.verify_all)
        self._run_buttons.verify.settings_requested.connect(self._launcher.edit_settings)
        self._launcher.started.connect(self._on_verification_started)
        self._launcher.settings_changed.connect(self._show_verify_settings)

        self._verify_page.verify_requested.connect(self._launcher.verify)
        self._verify_page.longer_limit_requested.connect(self._launcher.verify_with_longer_limit)
        self._verify_page.stop_requested.connect(self._runner.stop)
        self._verify_page.line_requested.connect(self._show_line)
        self.spec_view.editor.marker_clicked.connect(self._show_property)
        self._runner.event_received.connect(self._results.handle_event)
        self._results.changed.connect(lambda: self._status.show_results(self._results.counts()))
        self._inputs.changed.connect(self._results.set_current_inputs)
        self._runner.failed.connect(lambda error: show_failure(error, title="Verification failed", parent=self))
        self._runner.running_changed.connect(self._on_running_changed)

        self._model.signals.specification_path_changed.connect(self._on_spec_path_changed)
        self._model.signals.errors_changed.connect(self._on_errors_changed)
        self._model.signals.summary_changed.connect(self._on_summary_changed)
        self._resolved.properties_changed.connect(self._on_properties_changed)
        # Queued, so that the file has finished opening behind the popup.
        self._model.signals.reading_crashed.connect(self._on_reading_crashed, Qt.ConnectionType.QueuedConnection)
        self.files.document.modificationChanged.connect(lambda _modified: self._show_document_state())
        self.spec_view.cursor_moved.connect(self._status.show_cursor)
        self._server_document.tokens_changed.connect(self.spec_view.editor.show_tokens)
        self._language_client.unavailable.connect(self._status.showMessage)

    # Reactions

    def _show_start_screen(self) -> None:
        self._start.show_recent(self._recent.paths(), self._last_results)
        self._screens.setCurrentWidget(self._start)
        self._status.show_no_specification()

    def _remove_recent_spec(self, path: Path) -> None:
        reply = QMessageBox.question(
            self, "Remove specification",
            f"Remove {path.name} from the list? Its saved settings and results are deleted too. "
            "The file itself isn't changed.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self._recent.remove(path)
        SpecProject(path).delete()
        self._show_start_screen()

    def _show_workspace(self) -> None:
        self._screens.setCurrentWidget(self._workspace)
        self._show_page(Page.SPEC)
        self._status.show_cursor(1, 1)

    def _show_page(self, page: Page) -> None:
        self._sidebar.set_current_page(page)
        self._pages.setCurrentWidget(self._page_widgets[page])

    def _on_spec_path_changed(self, path: Optional[Path]) -> None:
        # Results and settings belong to a specification.
        self._runner.wait_for_stop()
        project = self._model.get_project()
        self._store.open(project)
        self._results.set_current_inputs(self._inputs.current())
        self._verify_page.set_cache(project.cache_dir if project is not None else None)
        self._training_page.show_logic_choice(project.load_training_logic() if project is not None else LogicChoice())
        self._itp_page.show_target(project.load_itp_target() if project is not None else None)
        self._switcher.set_current_spec(path)
        self.setWindowTitle(f"{path.name} – Vehicle" if path else "Vehicle")
        self._show_verify_settings(self._launcher.settings())
        self._show_document_state()

    def _save_training_logic(self, choice: LogicChoice) -> None:
        project = self._model.get_project()
        if project is not None:
            project.save_training_logic(choice)

    def _save_itp_target(self, name: str) -> None:
        project = self._model.get_project()
        if project is not None:
            project.save_itp_target(name)

    def _on_summary_changed(self, summary) -> None:
        self._verify_page.show_specification(self._model.get_specification_path(), summary)
        self._training_page.show_specification(self._model.get_specification_path(), summary)
        self._itp_page.show_specification(self._model.get_specification_path(), summary)

    def _on_properties_changed(self, properties: list) -> None:
        if self._model.summary is not None:
            self._results.set_properties(properties)

    def _edit_settings_from_sidebar(self) -> None:
        # They open under Verify all, which is on the Verify page.
        self._show_page(Page.VERIFY)
        self._launcher.edit_settings()

    def _on_reading_crashed(self, error) -> None:
        show_failure(error, title="Vehicle couldn't read the specification", parent=self)

    def _on_verification_started(self, _all: bool) -> None:
        self._show_page(Page.VERIFY)

    def _on_running_changed(self, running: bool) -> None:
        if not running:
            self._results.stop()
        self._verify_page.set_running(running)
        self._update_verify_action()

    def _last_results(self, path: Path) -> Optional[Counter[Status]]:
        """A specification's last results; the open one's as they are now, as they may not be saved yet."""
        if path.resolve() == (self._model.get_specification_path() or Path()).resolve() and self._results.properties:
            return self._results.counts(finished_only=True)
        return last_counts(SpecProject(path))

    def _show_property(self, name: str) -> None:
        self._show_page(Page.VERIFY)
        self._verify_page.list.choose(scalar_address(name))

    def _show_line(self, line: int) -> None:
        self._show_page(Page.SPEC)
        self.spec_view.editor.show_line(line)

    def _update_verify_action(self) -> None:
        self._run_buttons.verify.setEnabled(self._error_count() == 0 and not self._runner.running)

    def _on_errors_changed(self, _errors: list) -> None:
        self._show_document_state()
        has_errors = self._error_count() > 0
        self._update_verify_action()
        if has_errors:
            self._run_buttons.verify.setToolTip("Fix the errors in the specification first.")
        else:
            self._show_verify_settings(self._launcher.settings())

    def _show_verify_settings(self, settings: VerifySettings) -> None:
        if self._error_count() == 0:
            self._run_buttons.verify.setToolTip(settings.summary())

    def _show_document_state(self) -> None:
        self._toolbar.document_state.show_state(
            saved=not self.files.document.isModified(),
            untitled=self._model.get_specification_path() is None,
            error_count=self._error_count(),
        )

    def _error_count(self) -> int:
        return len(self._model.errors)

    def closeEvent(self, event: QCloseEvent) -> None:
        if self.files.confirm_discard():
            self._runner.wait_for_stop()
            self._training_page.stop()
            self._itp_page.stop()
            self._store.save()
            self._language_client.stop()
            event.accept()
        else:
            event.ignore()
