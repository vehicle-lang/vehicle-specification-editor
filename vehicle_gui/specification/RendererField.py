from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QPushButton, QWidget

from vehicle_gui.components.RendererMenu import RendererMenu
from vehicle_gui.renderers.RendererOption import RendererOption
from vehicle_gui.theme import icons
from vehicle_gui.theme.Colors import Colors


class RendererField(QPushButton):
    """
    Chooses the renderer for a type: looks like a drop-down and opens the
    renderers' menu, with those that can't draw the type in a sub-menu.
    """

    renderer_chosen = pyqtSignal(str)

    CHEVRON_SIZE = 14
    CHEVRON_RIGHT = 10  # From the right edge to the chevron.

    def __init__(self, options: list[RendererOption], parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("RendererField")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._menu = RendererMenu(options, self)
        self._menu.renderer_chosen.connect(self.renderer_chosen)
        # Opened here rather than with setMenu, which makes Qt ignore the
        # field's padding.
        self.clicked.connect(self._open)

    def set_current(self, name: str) -> None:
        self.setText(name)
        self._menu.set_current(name)

    def _open(self) -> None:
        # As wide as the field, like a drop-down's list.
        self._menu.setMinimumWidth(self.width())
        self._menu.exec(self.mapToGlobal(QPoint(0, self.height())))

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        size = self.CHEVRON_SIZE
        chevron = icons.pixmap("chevron-down", size, Colors.TEXT_SECONDARY, 2.2)
        x = self.width() - self.CHEVRON_RIGHT - size
        QPainter(self).drawPixmap(x, (self.height() - size) // 2, chevron)
