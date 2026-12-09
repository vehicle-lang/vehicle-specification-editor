from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QPushButton, QSizePolicy, QWidget


class SplitButton(QFrame):
    """
    A button for an action, e.g. "Verify all", with a ▾ beside it that opens
    its settings. Its tooltip can summarise them.
    """

    triggered = pyqtSignal()
    settings_requested = pyqtSignal()

    HEIGHT = 34

    def __init__(self, title: str, settings_tooltip: str, primary: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self.setProperty("variant", "primary" if primary else "secondary")
        self.setFixedHeight(self.HEIGHT)

        main = QPushButton(title)
        main.setObjectName("SplitButtonMain")
        main.setCursor(Qt.CursorShape.PointingHandCursor)
        main.clicked.connect(self.triggered)

        arrow = QPushButton("▾")
        arrow.setObjectName("SplitButtonArrow")
        arrow.setFixedWidth(28)
        arrow.setToolTip(settings_tooltip)
        arrow.setCursor(Qt.CursorShape.PointingHandCursor)
        arrow.clicked.connect(self.settings_requested)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        for button in (main, arrow):
            # Fill the frame's height, rather than a push button's usual height.
            button.setSizePolicy(button.sizePolicy().horizontalPolicy(), QSizePolicy.Policy.Expanding)
            layout.addWidget(button)
        self.settings_anchor = self  # What its settings open under.
