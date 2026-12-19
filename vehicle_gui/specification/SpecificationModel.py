from pathlib import Path
from typing import Optional

from PyQt6.QtCore import QObject, pyqtSignal

import vehicle_lang.common.compiler.list as vcl
from vehicle_lang import VehicleInternalError, VehicleUserError
from vehicle_lang.common.compiler.list import SpecificationSummary

from vehicle_gui.project.SpecProject import SpecProject


class SpecificationStateSignals(QObject):
    """
    Signals emitted by the SpecificationModel when its state changes.
    """
    specification_path_changed = pyqtSignal(object)  # Optional[Path]
    summary_changed = pyqtSignal(object)  # Optional[SpecificationSummary]
    errors_changed = pyqtSignal(list)  # list[VehicleUserError]
    reading_crashed = pyqtSignal(object)  # VehicleInternalError: Vehicle crashed reading the saved file


class SpecificationModel:
    """
    The specification being edited: its path, the cache and settings kept
    for it, its declarations as of when it was last saved, and its errors as
    of its latest text.
    """

    signals: SpecificationStateSignals
    _specification_path: Optional[Path]
    _project: Optional[SpecProject]
    _summary: Optional[SpecificationSummary]
    _errors: list[VehicleUserError]

    def __init__(self):
        self.signals = SpecificationStateSignals()
        self._specification_path = None
        self._project = None
        self._summary = None
        self._errors = []

    def get_specification_path(self) -> Optional[Path]:
        """Get the path to the VCL specification file."""
        return self._specification_path

    def set_specification_path(self, path: Optional[Path | str]) -> None:
        """Set the path to the VCL specification file."""
        self._specification_path = Path(path) if path else None
        self._project = SpecProject(self._specification_path) if self._specification_path else None
        self.signals.specification_path_changed.emit(self._specification_path)

    def get_project(self) -> Optional[SpecProject]:
        """The cache and settings kept for the specification, if it has been saved."""
        return self._project

    # Declarations

    @property
    def summary(self) -> Optional[SpecificationSummary]:
        """
        The declarations in the saved file, which is what verification reads.
        None if it hasn't been saved or doesn't type-check.
        """
        return self._summary

    def set_summary(self, summary: Optional[SpecificationSummary]) -> None:
        self._summary = summary
        self.signals.summary_changed.emit(summary)

    def read_summary(self) -> None:
        """
        Reads the declarations from the saved file. A crash in Vehicle leaves
        none, and is announced rather than raised, so that the file still opens.
        """
        try:
            summary = vcl.list_entities(self._specification_path) if self._specification_path else None
        except VehicleUserError:
            # The language server reports the error, for the text as it is being edited.
            summary = None
        except VehicleInternalError as error:
            summary = None
            self.signals.reading_crashed.emit(error)
        self.set_summary(summary)

    # Errors

    @property
    def errors(self) -> list[VehicleUserError]:
        """The errors in the text being edited, as the language server last found them."""
        return self._errors

    def set_errors(self, errors: list[VehicleUserError]) -> None:
        self._errors = errors
        self.signals.errors_changed.emit(errors)
