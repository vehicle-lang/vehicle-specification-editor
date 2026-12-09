from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QWidget

from vehicle_gui.project.VerifySettings import VerifySettings
from vehicle_gui.error_handling import show_user_error
from vehicle_gui.specification.SpecResources import SpecResources
from vehicle_gui.specification.SpecFiles import SpecFiles
from vehicle_gui.specification.SpecificationModel import SpecificationModel
from vehicle_gui.verification.VerifyPage import VerifyPage
from vehicle_gui.verification.VerifySettingsDialog import VerifySettingsDialog


class VerifyLauncher(QObject):
    """
    Starts verifying the open specification, checking first that it is
    saved, type-checks, has its resources and has a solver to verify with.
    Also edits the specification's verify settings.
    """

    started = pyqtSignal()
    settings_changed = pyqtSignal(VerifySettings)

    def __init__(
        self,
        window: QWidget,
        model: SpecificationModel,
        files: SpecFiles,
        resources: SpecResources,
        page: VerifyPage,
    ):
        super().__init__(window)
        self._window = window
        self._model = model
        self._files = files
        self._resources = resources
        self._page = page

    def settings(self) -> VerifySettings:
        """The open specification's verify settings; the defaults if it hasn't been saved."""
        project = self._model.get_project()
        return project.load_verify_settings() if project is not None else VerifySettings()

    def verify_all(self) -> None:
        if not self._files.ensure_saved():
            return
        if self._model.get_specification_summary() is None:
            return  # It doesn't type-check, which the toolbar already shows.
        missing = self._resources.missing()
        if missing:
            show_user_error(
                f"Choose something for {', '.join(missing)} on the Spec page first.",
                title="Not ready to verify",
                parent=self._window,
            )
            return
        resources = self._resources.snapshot()
        settings = self.settings()
        if settings.solver is None:
            settings = self._edit_settings(accept_text="Verify")
            if settings is None:
                return
        if self._page.verify_all(self._model.get_project(), resources, settings):
            self.started.emit()

    def edit_settings(self) -> None:
        if self._files.ensure_saved():
            self._edit_settings(accept_text="Save")

    def _edit_settings(self, accept_text: str) -> Optional[VerifySettings]:
        project = self._model.get_project()
        if project is None:
            return None
        settings = VerifySettingsDialog(self._window, project.load_verify_settings(), accept_text).edit()
        if settings is not None:
            project.save_verify_settings(settings)
            self.settings_changed.emit(settings)
        return settings
