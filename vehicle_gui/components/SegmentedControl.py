from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QButtonGroup, QFrame, QGridLayout, QPushButton, QWidget


class SegmentedControl(QFrame):
    """
    Options of which exactly one is chosen, e.g. a list's filters: in one
    row, or wrapped onto rows of `columns` options each.
    """

    chosen = pyqtSignal(int)  # The option's position.

    def __init__(self, labels: list[str], columns: int | None = None, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("SegmentedControl")
        columns = columns or len(labels)
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        layout = QGridLayout(self)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)
        for position, label in enumerate(labels):
            button = QPushButton(label)
            button.setObjectName("Segment")
            button.setCheckable(True)
            button.setChecked(position == 0)
            self._group.addButton(button, position)
            row, column = divmod(position, columns)
            layout.addWidget(button, row, column)
        for column in range(columns):
            layout.setColumnStretch(column, 1)
        self._group.idClicked.connect(self.chosen)

    def set_label(self, position: int, label: str) -> None:
        self._group.button(position).setText(label)
