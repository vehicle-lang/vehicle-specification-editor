from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QLabel, QStackedWidget, QVBoxLayout, QWidget

from vehicle_gui.project.SpecProject import SpecProject
from vehicle_gui.project.VerifySettings import VerifySettings
from vehicle_gui.specification.ResourceInputsModel import ResourceInputsModel
from vehicle_gui.verification.VerificationView import VerificationTab


class VerifyPage(QStackedWidget):
    """
    The Verify page: the results of verifying the open specification, or a
    note saying how to verify it. There is one, replacing the tab per run.
    """

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("VerifyPage")
        self._empty = _EmptyState()
        self.addWidget(self._empty)
        self._results: Optional[VerificationTab] = None

        # Don't leave a solver running when the application exits.
        app = QApplication.instance()
        if app is not None:
            app.aboutToQuit.connect(self.clear)

    @property
    def running(self) -> bool:
        return self._results is not None and self._results.model.running

    def verify_all(self, project: SpecProject, resources: ResourceInputsModel, settings: VerifySettings) -> bool:
        """Starts verifying every property. Returns False if a run is already going."""
        if self.running:
            return False
        self.clear()
        self._results = VerificationTab(project, resources)
        self.addWidget(self._results)
        self.setCurrentWidget(self._results)
        properties = [summary.name for summary in resources.properties]
        return self._results.model.run_verification(properties, settings)

    def clear(self) -> None:
        """Stops any run and forgets the results, e.g. when another specification is opened."""
        if self._results is None:
            return
        self._results.model.wait_for_stop()
        self.removeWidget(self._results)
        self._results.deleteLater()
        self._results = None
        self.setCurrentWidget(self._empty)


class _EmptyState(QWidget):
    def __init__(self):
        super().__init__()
        title = QLabel("Not checked yet")
        title.setObjectName("EmptyStateTitle")
        text = QLabel("Use Verify all to prove or disprove every property in the specification.")
        text.setObjectName("EmptyStateText")

        layout = QVBoxLayout(self)
        layout.addStretch()
        for label in (title, text):
            layout.addWidget(label, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addStretch()
