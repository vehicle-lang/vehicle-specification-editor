from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal

from vehicle_gui.project.SpecProject import SpecProject
from vehicle_gui.project.VerifySettings import VerifySettings
from vehicle_gui.specification.ResourceInputsModel import ResourceInputsModel
from vehicle_gui.verification.VerificationThread import VerificationThread


class VerificationRunner(QObject):
    """
    Runs one verification at a time in the background, and passes on its
    progress events in the GUI thread.
    """

    event_received = pyqtSignal(object)  # ProgressEvent
    failed = pyqtSignal(object)  # The exception that stopped the run
    running_changed = pyqtSignal(bool)

    def __init__(self, parent: QObject | None = None):
        super().__init__(parent)
        self._thread: Optional[VerificationThread] = None
        self._stopping = False

    @property
    def running(self) -> bool:
        return self._thread is not None

    def run(
        self,
        project: SpecProject,
        resources: ResourceInputsModel,
        settings: VerifySettings,
        properties: list[str],
    ) -> bool:
        """Starts verifying the properties. Returns False if a run is already going."""
        if self._thread is not None:
            return False
        thread = VerificationThread(
            specification=project.specification,
            properties=properties,
            solver=settings.solver,
            solver_args=settings.solver_args,
            timeout=settings.timeout,
            networks=resources.networks,
            datasets=resources.datasets,
            parameters=resources.parameters,
            cache=project.cache_dir,
        )
        # The thread's signals are queued onto this object's thread, the GUI thread.
        thread.progress.connect(self.event_received)
        thread.failed.connect(self.failed)
        thread.finished.connect(self._on_finished)
        self._thread = thread
        self._stopping = False
        self.running_changed.emit(True)
        thread.start()
        return True

    def stop(self) -> None:
        """Asks the run to stop; `running_changed(False)` follows once it has."""
        if self._thread is not None and not self._stopping:
            self._stopping = True
            self._thread.cancel()

    def wait_for_stop(self, timeout_ms: int = 3000) -> None:
        """Stops the run and waits for its thread to exit, e.g. when the application quits."""
        if self._thread is not None:
            self.stop()
            self._thread.wait(timeout_ms)

    def _on_finished(self) -> None:
        if self._thread is not None:
            self._thread.deleteLater()
            self._thread = None
        self.running_changed.emit(False)
