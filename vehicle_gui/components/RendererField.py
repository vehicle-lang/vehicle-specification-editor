from typing import Optional

import numpy as np
from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QPushButton, QWidget

from vehicle_gui.components.CreateRendererDialog import CreateRendererDialog
from vehicle_gui.components.CustomRenderersDialog import CustomRenderersDialog
from vehicle_gui.components.RendererMenu import RendererMenu
from vehicle_gui.renderers.RendererRegistry import RendererRegistry
from vehicle_gui.theme import icons
from vehicle_gui.theme.Colors import Colors


class RendererField(QPushButton):
    """
    Chooses the renderer for a type: looks like a drop-down and opens the
    renderers' menu, with those that can't draw the type in a sub-menu, and
    items to create a new one, which is chosen once it is created, and to
    manage the user's own.
    """

    renderer_chosen = pyqtSignal(str)

    CHEVRON_SIZE = 14
    CHEVRON_RIGHT = 10  # From the right edge to the chevron.

    def __init__(
        self,
        registry: RendererRegistry,
        type_name: str,
        type_text: str,
        example: Optional[np.ndarray] = None,
        parent: QWidget | None = None,
    ):
        """`example` is a value of the type, e.g. a counter-example, to try a new renderer on."""
        super().__init__(parent)
        self.setObjectName("RendererField")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._registry = registry
        self._type_name = type_name
        self._type_text = type_text
        self._example = example
        # Opened here rather than with setMenu, which makes Qt ignore the
        # field's padding.
        self.clicked.connect(self._open)

    def set_current(self, name: str) -> None:
        self.setText(name)

    def _open(self) -> None:
        # Made afresh each time, as renderers may have been created since.
        menu = RendererMenu(self._registry.options_for(self._type_text), self.text(), self)
        menu.renderer_chosen.connect(self.renderer_chosen)
        requested = []
        menu.create_requested.connect(lambda: requested.append(self._create))
        menu.manage_requested.connect(lambda: requested.append(self._manage))
        # As wide as the field, like a drop-down's list.
        menu.setMinimumWidth(self.width())
        menu.exec(self.mapToGlobal(QPoint(0, self.height())))
        menu.deleteLater()
        # Once the menu has closed, rather than from inside it.
        for dialog in requested:
            dialog()

    def _create(self) -> None:
        dialog = CreateRendererDialog(self._registry, self._type_name, self._type_text, self._example, self.window())
        if dialog.exec() and dialog.created is not None:
            self.renderer_chosen.emit(dialog.created)

    def _manage(self) -> None:
        CustomRenderersDialog(self._registry, self.window()).exec()

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        size = self.CHEVRON_SIZE
        chevron = icons.pixmap("chevron-down", size, Colors.TEXT_SECONDARY, 2.2)
        x = self.width() - self.CHEVRON_RIGHT - size
        QPainter(self).drawPixmap(x, (self.height() - size) // 2, chevron)
