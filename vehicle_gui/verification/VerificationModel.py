
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import List
from PyQt6.QtCore import QObject, pyqtSignal

from vehicle_gui.settings import CACHE_DIR
from vehicle_lang import VehicleInternalError
from vehicle_lang.list import PropertySummary
from vehicle_lang.verify import verify, PropertyAddress, ProgressEvent, VerificationStart, VerificationFinish, QueryStart, QueryFinish, MultiPropertyStart, MultiPropertyFinish, PropertyStart, PropertyFinish

from vehicle_gui.specification.ResourceInputsView import ResourceInputsModel
from vehicle_gui.verification.VerificationOptionsDialog import VerificationOptions

class PropertyRunState(Enum):
    """State of an individual property's verification run."""
    RUNNING = "running"
    VERIFIED = "verified"
    DISPROVEN = "disproven"

class VerificationModelSignals(QObject):
    """Verification node editor widget with property navigation."""
    property_changed = pyqtSignal(str)
    log_message = pyqtSignal(str, str)
    error_message = pyqtSignal(str)
    status_message = pyqtSignal(str, int)
    run_state_changed = pyqtSignal(bool)
    stop_requested = pyqtSignal()
    
    queryStart = pyqtSignal(QueryStart)
    queryEnd = pyqtSignal(QueryFinish)
    propertyStart = pyqtSignal(PropertyStart)
    propertyEnd = pyqtSignal(PropertyFinish)
    multiPropertyStart = pyqtSignal(MultiPropertyStart)
    multiPropertyEnd = pyqtSignal(MultiPropertyFinish)

@dataclass
class VerificationModel:
    """Holds mutable verification tab state."""

    resources: ResourceInputsModel
    
    current_property: PropertySummary | None

    property_run_state: dict[PropertyAddress, PropertyRunState]
    running_query_ids: set[int]

    property_total_queries: int = 0
    property_completed_queries: int = 0
    waiting_transition: bool = False
    running: bool = False

    
    def __init__(self, specification:Path, resources: ResourceInputsModel):
        self.signals = VerificationModelSignals()
        self.property_run_state = {}
        self.running_query_ids = set()
        self.specification = specification
        self.resources = resources

        self.current_property = None
    
    def get_properties(self) -> List[PropertySummary]:
        return self.resources.properties

    def run_verification(self, properties:List[str], options:VerificationOptions):
        """Verify a VCL specification"""	
        generator = verify(
            specification=self.specification,
            properties=properties,
            solver=options.verifier_path,
            solver_args=[],
            networks=self.resources.networks,
            datasets=self.resources.datasets,
            parameters=self.resources.parameters,
            cache=CACHE_DIR,
        )

        for event in generator:
            match event:
                case VerificationStart():
                    self.begin_verification(event)
                case VerificationFinish():
                    self.end_verification(event)
                case MultiPropertyStart():
                    self.begin_multiproperty(event)
                case MultiPropertyFinish():
                    self.end_multiproperty(event)
                case PropertyStart():
                    self.begin_property(event)
                case PropertyFinish():
                    self.finish_property(event)
                case QueryStart():
                    self.start_query(event)
                case QueryFinish():
                    self.finish_query(event)
                case _:
                    raise VehicleInternalError(f"Unknown event type: {type(event)}")

    def begin_verification(self, _event:VerificationStart) -> None:
        self.property_total_queries = 0
        self.property_completed_queries = 0
        self.waiting_transition = False
        self.property_run_state.clear()
        self.running_query_ids.clear()
        self.running = True

    def end_verification(self, _event:VerificationFinish) -> None:
        self.running = False

    def begin_multiproperty(self, event:MultiPropertyStart):
        self.signals.multiPropertyStart.emit(event)

    def end_multiproperty(self, event:MultiPropertyFinish):
        self.signals.multiPropertyEnd.emit(event)

    def begin_property(self, event: PropertyStart) -> None:
        self.property_run_state[event.propertyAddress] = PropertyRunState.RUNNING
        self.signals.propertyStart.emit(event)

    def finish_property(self, event : PropertyFinish) -> None:
        if event.verified:
            newState = PropertyRunState.VERIFIED
        else:
            newState = PropertyRunState.DISPROVEN
        self.property_run_state[event.propertyAddress] = newState
        self.signals.propertyEnd.emit(event)

    def start_query(self, event: QueryStart) -> None:
        self.signals.queryStart.emit(event)

    def finish_query(self, event: QueryFinish) -> None:
        self.signals.queryEnd.emit(event)
