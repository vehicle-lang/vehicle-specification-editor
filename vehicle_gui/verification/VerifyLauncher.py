from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QWidget

from vehicle_gui.error_handling import show_user_error
from vehicle_gui.project.VerifySettings import VerifySettings
from vehicle_gui.specification.ResolvedSummary import ResolvedSummary
from vehicle_gui.specification.SpecFiles import SpecFiles
from vehicle_gui.specification.SpecificationModel import SpecificationModel
from vehicle_gui.specification.SpecResources import SpecResources
from vehicle_gui.verification.CurrentInputs import CurrentInputs
from vehicle_gui.verification.VerificationResults import VerificationResults
from vehicle_gui.verification.VerificationRunner import VerificationRunner
from vehicle_gui.verification.SettingsPopover import SettingsPopover


class VerifyLauncher(QObject):
    """
    Starts verifying the open specification's properties, checking first
    that it is saved, type-checks, has its resources and has a solver to
    verify with. Also edits the specification's verify settings.
    """

    started = pyqtSignal(bool)  # Whether every property is being verified.
    settings_changed = pyqtSignal(VerifySettings)

    def __init__(
        self,
        window: QWidget,
        settings_anchor: QWidget,
        model: SpecificationModel,
        files: SpecFiles,
        resources: SpecResources,
        resolved: ResolvedSummary,
        inputs: CurrentInputs,
        results: VerificationResults,
        runner: VerificationRunner,
    ):
        super().__init__(window)
        self._window = window
        self._settings_anchor = settings_anchor  # The settings open under it.
        self._model = model
        self._files = files
        self._resources = resources
        self._resolved = resolved
        self._inputs = inputs
        self._results = results
        self._runner = runner

    def settings(self) -> VerifySettings:
        """The open specification's verify settings; the defaults if it hasn't been saved."""
        project = self._model.get_project()
        return project.load_verify_settings() if project is not None else VerifySettings()

    def verify_all(self) -> None:
        self.verify(None)

    def verify(self, names: Optional[list[str]]) -> None:
        """Verifies the named properties, or all of them if `names` is None."""
        if self._runner.running or not self._files.ensure_saved():
            return
        if self._model.summary is None:
            return  # It doesn't type-check, which the toolbar already shows.
        missing = self._resources.missing()
        if missing:
            show_user_error(
                f"Choose something for {', '.join(missing)} on the Spec page first.",
                title="Not ready to verify",
                parent=self._window,
            )
            return
        invalid = self._resolved.invalid()
        if invalid:
            show_user_error(
                f"Vehicle can't use what is chosen for {', '.join(invalid)}: see the Spec page.",
                title="Not ready to verify",
                parent=self._window,
            )
            return
        settings = self.settings()
        if settings.solver is None:
            settings = self._edit_settings(accept_text="Verify")
            if settings is None:
                return
        self._start(names, settings)

    def verify_with_longer_limit(self, names: Optional[list[str]]) -> None:
        """Lets the time limit be changed, then verifies the properties again."""
        if self._runner.running or not self._files.ensure_saved():
            return
        if self._edit_settings(accept_text="Re-verify") is not None:
            self.verify(names)

    def edit_settings(self) -> None:
        if self._files.ensure_saved():
            self._edit_settings(accept_text="Save")

    def _start(self, names: Optional[list[str]], settings: VerifySettings) -> None:
        project = self._model.get_project()
        summary = self._model.summary
        assert project is not None and summary is not None
        all_names = [property.name for property in summary.properties]
        chosen = all_names if names is None else names
        self._results.mark_queued(chosen, settings, self._inputs.current())
        if self._runner.run(project, self._resources.snapshot(), settings, chosen):
            self.started.emit(set(chosen) == set(all_names))
        else:
            self._results.stop()

    def _edit_settings(self, accept_text: str) -> Optional[VerifySettings]:
        project = self._model.get_project()
        if project is None:
            return None
        popover = SettingsPopover(self._window, project.load_verify_settings(), project.specification.name, accept_text)
        settings = popover.edit(self._settings_anchor)
        popover.deleteLater()
        if settings is not None:
            project.save_verify_settings(settings)
            self.settings_changed.emit(settings)
        return settings
