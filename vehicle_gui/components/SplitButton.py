from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QSizePolicy, QVBoxLayout, QWidget


class SplitButton(QFrame):
    """
    A button for an action, e.g. "Verify all", with a one-line summary of its
    settings under the label, and a ▾ beside it that opens those settings.
    """

    triggered = pyqtSignal()
    settings_requested = pyqtSignal()

    HEIGHT = 38

    def __init__(self, title: str, settings_tooltip: str, primary: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self.setProperty("variant", "primary" if primary else "secondary")
        self.setFixedHeight(self.HEIGHT)

        self._title = QLabel(title)
        self._title.setObjectName("SplitButtonTitle")
        self._subtitle = QLabel()
        self._subtitle.setObjectName("SplitButtonSubtitle")

        main = QPushButton()
        main.setObjectName("SplitButtonMain")
        main.setCursor(Qt.CursorShape.PointingHandCursor)
        labels = QVBoxLayout(main)
        labels.setContentsMargins(12, 0, 12, 0)
        labels.setSpacing(0)
        for label in (self._title, self._subtitle):
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            labels.addWidget(label)
        main.setMinimumWidth(labels.sizeHint().width())
        main.clicked.connect(self.triggered)

        arrow = QPushButton("▾")
        arrow.setObjectName("SplitButtonArrow")
        arrow.setFixedWidth(30)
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
        self._main = main
        self.settings_anchor = self  # What its settings open under.

    def set_subtitle(self, text: str) -> None:
        self._subtitle.setText(text)
        self._main.setMinimumWidth(self._main.layout().sizeHint().width())
