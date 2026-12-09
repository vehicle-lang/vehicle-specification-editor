from collections import Counter

from PyQt6.QtWidgets import QHBoxLayout, QLabel, QVBoxLayout, QWidget

from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.SummaryBar import SummaryBar


class ProgressSummary(QWidget):
    """How many properties have been checked, over a bar split by how they came out."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        title = QLabel("Progress", self)
        title.setObjectName("ProgressTitle")
        self._checked = QLabel(self)
        self._checked.setObjectName("ProgressChecked")
        self._bar = SummaryBar(self)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(title)
        row.addStretch(1)
        row.addWidget(self._checked)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        layout.addLayout(row)
        layout.addWidget(self._bar)

    def show_counts(self, counts: Counter[Status]) -> None:
        total = sum(counts.values())
        checked = sum(counts[status] for status in (Status.HOLDS, Status.FAILS, Status.UNDECIDED))
        self._checked.setText(f"{checked:,} of {total:,} checked")
        self._bar.show_counts(counts)
