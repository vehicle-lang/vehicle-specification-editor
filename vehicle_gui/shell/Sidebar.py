from enum import Enum

from PyQt6.QtCore import QSize, Qt, pyqtSignal
from PyQt6.QtWidgets import QButtonGroup, QFrame, QLabel, QToolButton, QVBoxLayout, QWidget

from vehicle_gui.theme.icons import icon


class Page(Enum):
    """The views of a specification that the sidebar switches between."""

    SPEC = "Spec"
    TRAINING = "Training"
    VERIFY = "Verify"
    ITP = "ITP"


_PAGE_ICONS = {Page.SPEC: "document", Page.VERIFY: "verify", Page.TRAINING: "training", Page.ITP: "itp"}


class Sidebar(QFrame):
    """The narrow bar on the left: the app mark, the views, and Settings."""

    page_selected = pyqtSignal(Page)
    settings_clicked = pyqtSignal()

    WIDTH = 64

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("Sidebar")
        self.setFixedWidth(self.WIDTH)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 10, 6, 10)
        layout.setSpacing(6)
        layout.addWidget(AppMark(32), alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addSpacing(10)

        self._buttons: dict[Page, QToolButton] = {}
        group = QButtonGroup(self)
        for page in Page:
            button = _page_button(page)
            button.clicked.connect(lambda _checked, page=page: self.page_selected.emit(page))
            group.addButton(button)
            layout.addWidget(button)
            self._buttons[page] = button

        layout.addStretch()
        settings = QToolButton()
        settings.setObjectName("SidebarButton")
        settings.setIcon(icon("settings"))
        settings.setIconSize(QSize(20, 20))
        settings.setFixedSize(40, 40)
        settings.setToolTip("Settings")
        settings.clicked.connect(self.settings_clicked)
        layout.addWidget(settings, alignment=Qt.AlignmentFlag.AlignHCenter)

    def set_current_page(self, page: Page) -> None:
        self._buttons[page].setChecked(True)


class AppMark(QLabel):
    """The "V" square that stands for the application."""

    def __init__(self, size: int):
        super().__init__("V")
        self.setObjectName("AppMark")
        self.setFixedSize(size, size)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)


def _page_button(page: Page) -> QToolButton:
    button = QToolButton()
    button.setObjectName("SidebarButton")
    button.setText(page.value)
    button.setIcon(icon(_PAGE_ICONS[page]))
    button.setIconSize(QSize(20, 20))
    button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
    button.setCheckable(True)
    button.setFixedWidth(52)
    return button
