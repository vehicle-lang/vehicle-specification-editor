
from __future__ import annotations

import asyncio
import threading
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, List
from PyQt6.QtCore import QObject, QThread, pyqtSignal

from vehicle_lang import VehicleInternalError
from vehicle_lang.list import PropertySummary
from vehicle_lang.verify import verify_async, PropertyAddress, ProgressEvent, VerificationStart, VerificationFinish, QueryStart, QueryFinish, QueryError, MultiPropertyStart, MultiPropertyFinish, PropertyStart, PropertyFinish

from vehicle_gui.specification.ResourceInputsModel import ResourceInputsModel
from vehicle_gui.project.SpecProject import SpecProject
from vehicle_gui.project.VerifySettings import VerifySettings

class PropertyRunState(Enum):
    """State of an individual property's verification run."""
    RUNNING = "running"
    VERIFIED = "verified"
    DISPROVEN = "disproven"
    UNDECIDED = "undecided"


class VerificationThread(QThread):
    """
    Runs `verify_async` on an asyncio event loop of its own, so that the GUI
    thread never blocks on compilation or the solver. Events are emitted as
    signals, which Qt queues onto the GUI thread.
    """

    progress = pyqtSignal(object)  # ProgressEvent
    failed = pyqtSignal(object)   # Exception raised before or during verification

    def __init__(self, **verify_kwargs: Any):
        super().__init__()
        self._verify_kwargs = verify_kwargs
        self._lock = threading.Lock()
        self._loop: asyncio.AbstractEventLoop | None = None
        self._task: asyncio.Task | None = None
        self._cancel_requested = False

    def run(self) -> None:
        try:
            asyncio.run(self._verify())
        except asyncio.CancelledError:
            pass

    async def _verify(self) -> None:
        with self._lock:
            if self._cancel_requested:
                return
            self._loop = asyncio.get_running_loop()
            self._task = asyncio.current_task()
        try:
            async for event in verify_async(**self._verify_kwargs):
                self.progress.emit(event)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            self.failed.emit(e)
        finally:
            with self._lock:
                self._loop = None
                self._task = None

    def cancel(self) -> None:
        """Stop verifying, killing the solver if it is running. Thread-safe."""
        with self._lock:
            self._cancel_requested = True
            if self._loop is not None and self._task is not None:
                self._loop.call_soon_threadsafe(self._task.cancel)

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
    queryError = pyqtSignal(QueryError)
    verification_failed = pyqtSignal(object)

    # Internal: receives events from the verification thread. As this object
    # lives in the GUI thread, the connection is queued onto the GUI thread.
    _event_received = pyqtSignal(object)
    _thread_finished = pyqtSignal()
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

    
    def __init__(self, project: SpecProject, resources: ResourceInputsModel):
        self.signals = VerificationModelSignals()
        self.property_run_state = {}
        self.running_query_ids = set()
        self.project = project
        self.resources = resources

        self.current_property = None
        self.running = False
        self.stopping = False
        self._thread: VerificationThread | None = None
        self.signals._event_received.connect(self._handle_event)
        self.signals._thread_finished.connect(self._on_thread_finished)
    
    def get_properties(self) -> List[PropertySummary]:
        return self.resources.properties

    def run_verification(self, properties: List[str], settings: VerifySettings) -> bool:
        """
        Start verifying a VCL specification in the background. Progress is
        reported through `self.signals`. Returns False if a run is already in
        progress.
        """
        if self._thread is not None:
            return False

        thread = VerificationThread(
            specification=self.project.specification,
            properties=properties,
            solver=settings.solver,
            solver_args=settings.solver_args,
            timeout=settings.timeout,
            networks=self.resources.networks,
            datasets=self.resources.datasets,
            parameters=self.resources.parameters,
            cache=self.project.cache_dir,
        )
        thread.progress.connect(self.signals._event_received)
        thread.failed.connect(self.signals.verification_failed)
        thread.finished.connect(self.signals._thread_finished)
        self._thread = thread
        self.stopping = False
        self._set_running(True)
        thread.start()
        return True

    def stop_verification(self) -> None:
        """Request that the current run stops. `run_state_changed(False)` follows once it has."""
        if self._thread is not None and not self.stopping:
            self.stopping = True
            self._thread.cancel()

    def wait_for_stop(self, timeout_ms: int = 3000) -> None:
        """Stop the current run and block until its thread has exited, e.g. on shutdown."""
        if self._thread is not None:
            self.stop_verification()
            self._thread.wait(timeout_ms)

    def _on_thread_finished(self) -> None:
        if self._thread is not None:
            self._thread.deleteLater()
            self._thread = None
        self._set_running(False)

    def _set_running(self, running: bool) -> None:
        self.running = running
        self.signals.run_state_changed.emit(running)

    def _handle_event(self, event: ProgressEvent) -> None:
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
            case QueryError():
                self.query_error(event)
            case _:
                raise VehicleInternalError(f"Unknown event type: {type(event)}")

    def begin_verification(self, _event:VerificationStart) -> None:
        self.property_total_queries = 0
        self.property_completed_queries = 0
        self.waiting_transition = False
        self.property_run_state.clear()
        self.running_query_ids.clear()

    def end_verification(self, _event:VerificationFinish) -> None:
        pass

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

    def query_error(self, event: QueryError) -> None:
        # The property that the query belongs to cannot be decided.
        self.property_run_state[event.queryAddress.property] = PropertyRunState.UNDECIDED
        self.signals.queryError.emit(event)
