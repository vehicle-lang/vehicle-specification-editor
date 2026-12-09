from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QPushButton, QWidget


class SegmentedControl(QFrame):
    """A row of options of which exactly one is chosen, e.g. a list's filters."""

    chosen = pyqtSignal(int)  # The option's position.

    def __init__(self, labels: list[str], parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("SegmentedControl")
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(0)
        for position, label in enumerate(labels):
            button = QPushButton(label)
            button.setObjectName("Segment")
            button.setCheckable(True)
            button.setChecked(position == 0)
            self._group.addButton(button, position)
            layout.addWidget(button, 1)
        self._group.idClicked.connect(self.chosen)

    def set_label(self, position: int, label: str) -> None:
        self._group.button(position).setText(label)
