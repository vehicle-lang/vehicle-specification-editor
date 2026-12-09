from PyQt6.QtWidgets import QHBoxLayout, QWidget

from vehicle_gui.components.SplitButton import SplitButton


class RunButtons(QWidget):
    """Verify all and Search all, each with its settings, side by side."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.verify = SplitButton("Verify all", "Verification settings", primary=True)

        self.search = SplitButton("Search all", "Search settings")
        self.search.setEnabled(False)
        self.search.setToolTip("Searching for counter-examples isn't available yet.")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        layout.addWidget(self.verify, 1)
        layout.addWidget(self.search, 1)
