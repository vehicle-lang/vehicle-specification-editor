from pathlib import Path
from typing import Optional

from PyQt6.QtGui import QAction, QCloseEvent, QKeySequence
from PyQt6.QtWidgets import QHBoxLayout, QMainWindow, QStackedWidget, QVBoxLayout, QWidget

from vehicle_gui.language_server.LanguageClient import LanguageClient
from vehicle_gui.project.RecentSpecs import RecentSpecs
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
from vehicle_gui.specification.SpecResources import SpecResources
from vehicle_gui.verification.VerifyLauncher import VerifyLauncher
from vehicle_gui.verification.VerifyPage import VerifyPage


class MainWindow(QMainWindow):
    """
    The application window: the start screen until a specification is open,
    then the workspace of sidebar, toolbar and the Spec and Verify pages.
    It only puts the parts together; each part does its own work.
    """

    def __init__(self, recent: RecentSpecs | None = None):
        super().__init__()
        self.setWindowTitle("Vehicle")
        self.resize(1366, 768)

        self._recent = recent or RecentSpecs()
        self._model = SpecificationModel()
        self.resources = SpecResources(self._model, self)
        self.spec_view = SpecificationView(self._model, self.resources)
        self._verify_page = VerifyPage()
        self.files = SpecFiles(self, self.spec_view.editor, self._model, self._recent)
        self._language_client = LanguageClient(parent=self)
        self._server_document = ServerDocument(self._language_client, self.files.document, self._model, self)
        self._launcher = VerifyLauncher(
            self, self._model, self.files, self.resources, self._verify_page
        )

        self._file_actions = self._create_file_actions()
        self._switcher = SpecSwitcher(self._recent.paths, self._file_actions)
        self._toolbar = Toolbar(self._switcher)
        self._sidebar = Sidebar()
        self._start = StartScreen()
        self._status = StatusBar()

        self._pages = QStackedWidget()
        self._pages.addWidget(self.spec_view)
        self._pages.addWidget(self._verify_page)

        self._screens = QStackedWidget()
        self._screens.addWidget(self._start)
        self._screens.addWidget(self._build_workspace())
        self.setCentralWidget(self._screens)
        self.setStatusBar(self._status)

        self._connect()
        self._show_start_screen()
        self._language_client.start()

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
        return [new, open_, save_as]

    # Wiring

    def _connect(self) -> None:
        self._start.new_requested.connect(self.files.new)
        self._start.open_requested.connect(lambda: self.files.open())
        self._start.recent_spec_chosen.connect(self.files.open)
        self._switcher.recent_spec_chosen.connect(self.files.open)
        self.files.spec_opened.connect(self._show_workspace)

        self._sidebar.page_selected.connect(self._show_page)
        self._sidebar.settings_clicked.connect(self._launcher.edit_settings)
        self._toolbar.verify.triggered.connect(self._launcher.verify_all)
        self._toolbar.verify.settings_requested.connect(self._launcher.edit_settings)
        self._launcher.started.connect(lambda: self._show_page(Page.VERIFY))
        self._launcher.settings_changed.connect(self._show_verify_settings)

        self._model.signals.specification_path_changed.connect(self._on_spec_path_changed)
        self._model.signals.errors_changed.connect(self._on_errors_changed)
        self.files.document.modificationChanged.connect(lambda _modified: self._show_document_state())
        self.spec_view.cursor_moved.connect(self._status.show_cursor)
        self._server_document.tokens_changed.connect(self.spec_view.editor.show_tokens)
        self._language_client.unavailable.connect(self._status.showMessage)

    # Reactions

    def _show_start_screen(self) -> None:
        self._start.show_recent(self._recent.paths())
        self._screens.setCurrentWidget(self._start)
        self._status.show_no_specification()

    def _show_workspace(self) -> None:
        self._screens.setCurrentWidget(self._workspace)
        self._show_page(Page.SPEC)
        self._status.show_cursor(1, 1)

    def _show_page(self, page: Page) -> None:
        self._sidebar.set_current_page(page)
        self._pages.setCurrentWidget(self.spec_view if page is Page.SPEC else self._verify_page)

    def _on_spec_path_changed(self, path: Optional[Path]) -> None:
        # Results and settings belong to a specification.
        self._verify_page.clear()
        self._switcher.set_current_spec(path)
        self.setWindowTitle(f"{path.name} – Vehicle" if path else "Vehicle")
        self._show_verify_settings(self._launcher.settings())
        self._show_document_state()

    def _on_errors_changed(self, _errors: list) -> None:
        self._show_document_state()
        has_errors = self._error_count() > 0
        self._toolbar.verify.setEnabled(not has_errors)
        if has_errors:
            self._toolbar.verify.set_subtitle("Fix errors first")
        else:
            self._show_verify_settings(self._launcher.settings())

    def _show_verify_settings(self, settings: VerifySettings) -> None:
        if self._error_count() == 0:
            self._toolbar.verify.set_subtitle(settings.summary())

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
            self._language_client.stop()
            event.accept()
        else:
            event.ignore()
