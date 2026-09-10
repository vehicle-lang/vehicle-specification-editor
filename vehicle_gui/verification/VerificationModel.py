
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import List
from PyQt6.QtCore import QObject, pyqtSignal

import vehicle_lang
from vehicle_lang.list import PropertySummary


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


@dataclass
class VerificationModel:
    """Holds mutable verification tab state and lightweight state transitions."""

    _properties: List[PropertySummary]
    
    current_property: PropertySummary | None

    json_buffer: str
    current_event_property_name: str = ""
    property_total_queries: int = 0
    property_completed_queries: int = 0
    property_pause_ms: int = 300
    waiting_transition: bool = False
    running: bool = False

    property_run_state: dict[tuple[str, tuple[int, ...]], PropertyRunState] = field(default_factory=dict)
    running_query_ids: set[int] = field(default_factory=set)

    def __init__(self, properties: List[PropertySummary]):
        self.signals = VerificationModelSignals()
        self._properties = properties
        self.json_buffer = ""

        self.current_property = None
    
    def get_properties(self) -> List[PropertySummary]:
        return self._properties
    
    def begin_run(self) -> None:
        self.current_event_property_name = ""
        self.property_total_queries = 0
        self.property_completed_queries = 0
        self.waiting_transition = False
        self.property_run_state.clear()
        self.running_query_ids.clear()
        self.running = True

    def finish_run(self) -> None:
        self.running = False

    def clear_runtime_state(self) -> None:
        self.json_buffer = ""
        self.property_total_queries = 0
        self.property_completed_queries = 0
        self.waiting_transition = False
        self.running = False
        self.running_query_ids.clear()
        self.query_spinner_index = 0

    def begin_property(self, property_address: vehicle_lang.PropertyAddress, key: tuple[str, tuple[int, ...]]) -> None:
        self.property_completed_queries = 0
        self.property_run_state[key] = PropertyRunState.RUNNING

    def finish_property(self, key: tuple[str, tuple[int, ...]], *, verified: bool) -> None:
        self.property_run_state[key] = PropertyRunState.VERIFIED if verified else PropertyRunState.DISPROVEN

    def start_query(self, query_id: int) -> None:
        self.running_query_ids.add(query_id)

    def finish_query(self, query_id: int) -> None:
        self.running_query_ids.discard(query_id)

    def advance_spinner(self, frame_count: int) -> int:
        if frame_count <= 0:
            return self.query_spinner_index
        self.query_spinner_index = (self.query_spinner_index + 1) % frame_count
        return self.query_spinner_index