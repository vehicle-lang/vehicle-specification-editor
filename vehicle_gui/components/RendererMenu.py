from html import escape

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QActionGroup
from PyQt6.QtWidgets import QLabel, QMenu, QWidget, QWidgetAction

from vehicle_gui.renderers.RendererOption import RendererOption
from vehicle_gui.theme.Colors import Colors


class RendererMenu(QMenu):
    """
    The renderers that can draw a type, the one chosen ticked, and a
    sub-menu of those that can't, each greyed out with why not.
    """

    renderer_chosen = pyqtSignal(str)

    UNAVAILABLE_TITLE = "Not applicable"
    REASON_WIDTH = 280

    def __init__(self, options: list[RendererOption], parent: QWidget | None = None):
        super().__init__(parent)
        self._group = QActionGroup(self)
        self._group.setExclusive(True)
        self._group.triggered.connect(lambda action: self.renderer_chosen.emit(action.text()))
        for option in options:
            if option.available:
                action = self.addAction(option.name)
                action.setCheckable(True)
                self._group.addAction(action)

        unavailable = [option for option in options if not option.available]
        if unavailable:
            self.addSeparator()
            self.unavailable_menu = self.addMenu(f"{self.UNAVAILABLE_TITLE} ({len(unavailable)})")
            for option in unavailable:
                self.unavailable_menu.addAction(self._unavailable_entry(option))
        else:
            self.unavailable_menu = None

    @property
    def available_actions(self):
        return self._group.actions()

    def set_current(self, name: str) -> None:
        for action in self._group.actions():
            action.setChecked(action.text() == name)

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
