from html import escape

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QActionGroup
from PyQt6.QtWidgets import QLabel, QMenu, QWidget, QWidgetAction

from vehicle_gui.renderers.RendererOption import RendererOption
from vehicle_gui.theme.Colors import Colors


class RendererMenu(QMenu):
    """
    The built-in renderers that can draw a type, then a sub-menu of the
    user's own that can, with items to create a new one and to manage them, and a sub-menu
    of those that can't, each greyed out with why not. The one chosen is ticked.
    """

    renderer_chosen = pyqtSignal(str)
    create_requested = pyqtSignal()
    manage_requested = pyqtSignal()

    CUSTOM_TITLE = "Custom renderers"
    UNAVAILABLE_TITLE = "Not applicable"
    CREATE_TITLE = "Create a renderer…"
    MANAGE_TITLE = "Manage custom renderers…"
    REASON_WIDTH = 280

    def __init__(self, options: list[RendererOption], current: str, parent: QWidget | None = None):
        super().__init__(parent)
        self._group = QActionGroup(self)
        self._group.setExclusive(True)
        self._group.triggered.connect(lambda action: self.renderer_chosen.emit(action.text()))
        self.unavailable_menu: QMenu | None = None

        available = [option for option in options if option.available]
        for option in available:
            if not option.custom:
                self._add_choice(self, option, current)

        self.addSeparator()
        self.custom_menu = self.addMenu(self.CUSTOM_TITLE)
        for option in available:
            if option.custom:
                self._add_choice(self.custom_menu, option, current)
        self.custom_menu.addSeparator()
        self.custom_menu.addAction(self.CREATE_TITLE).triggered.connect(lambda: self.create_requested.emit())
        self.custom_menu.addAction(self.MANAGE_TITLE).triggered.connect(lambda: self.manage_requested.emit())

        unavailable = [option for option in options if not option.available]
        if unavailable:
            self.unavailable_menu = self.addMenu(f"{self.UNAVAILABLE_TITLE} ({len(unavailable)})")
            for option in unavailable:
                self.unavailable_menu.addAction(self._unavailable_entry(option))

    @property
    def available_actions(self):
        return self._group.actions()

    def _add_choice(self, menu: QMenu, option: RendererOption, current: str) -> None:
        action = menu.addAction(option.name)
        action.setCheckable(True)
        action.setChecked(option.name == current)
        self._group.addAction(action)

    def _unavailable_entry(self, option: RendererOption) -> QWidgetAction:
        """A renderer that can't be chosen, greyed out, with why not under it."""
        label = QLabel(
            f'<span style="color:{Colors.UNDECIDED}">{escape(option.name)}</span><br>'
            f'<span style="color:{Colors.TEXT_SECONDARY}; font-size:12px">{escape(option.unavailable or "")}</span>'
        )
        label.setObjectName("UnavailableRenderer")
        label.setWordWrap(True)
        label.setFixedWidth(self.REASON_WIDTH)
        action = QWidgetAction(self)
        action.setDefaultWidget(label)
        action.setEnabled(False)
        return action
