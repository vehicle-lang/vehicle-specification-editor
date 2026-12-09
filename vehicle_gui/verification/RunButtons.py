from PyQt6.QtWidgets import QVBoxLayout, QWidget

from vehicle_gui.components.SplitButton import SplitButton


class RunButtons(QWidget):
    """Verify all and Search all, each with its settings, one above the other to fit the property list."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.verify = SplitButton("Verify all", "Verification settings", primary=True)

        self.search = SplitButton("Search all", "Search settings")
        self.search.set_subtitle("Not available yet")
        self.search.setEnabled(False)
        self.search.setToolTip("Searching for counter-examples isn't available yet.")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        layout.addWidget(self.verify)
        layout.addWidget(self.search)
