from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QWidget

from vehicle_gui.shell.SpecSwitcher import SpecSwitcher
from vehicle_gui.shell.SplitButton import SplitButton
from vehicle_gui.theme.stylesheet import set_style_property


class Toolbar(QFrame):
    """
    The bar along the top of a specification: its name and whether it is
    saved on the left; Search and Verify, with their settings, on the right.
    """

    HEIGHT = 48

    def __init__(self, switcher: SpecSwitcher, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Toolbar")
        self.setFixedHeight(self.HEIGHT)

        self.switcher = switcher
        self.document_state = DocumentState()

        self.search = SplitButton("Search all", "Search settings")
        self.search.set_subtitle("Not available yet")
        self.search.setEnabled(False)
        self.search.setToolTip("Searching for counter-examples isn't available yet.")

        self.verify = SplitButton("Verify all", "Verification settings", primary=True)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 0, 14, 0)
        layout.setSpacing(10)
        layout.addWidget(self.switcher)
        layout.addWidget(self.document_state)
        layout.addStretch()
        layout.addWidget(self.search)
        layout.addWidget(self.verify)


class DocumentState(QLabel):
    """A small pill saying whether the specification is saved, or how many errors it has."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("DocumentState")
        self.setFixedHeight(18)
        self.show_state(saved=True, untitled=False, error_count=0)

    def show_state(self, saved: bool, untitled: bool, error_count: int) -> None:
        if error_count:
            text = f"{error_count} error" + ("s" if error_count > 1 else "")
        elif untitled:
            text = "Not saved"
        elif not saved:
            text = "Unsaved changes"
        else:
            text = "Saved"
        self.setText(text)
        set_style_property(self, "state", "errors" if error_count else "")
