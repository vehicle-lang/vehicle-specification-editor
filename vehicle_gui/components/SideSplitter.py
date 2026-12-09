from typing import Optional

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QResizeEvent, QShowEvent
from PyQt6.QtWidgets import QSplitter, QWidget


class SideSplitter(QSplitter):
    """
    A main area with a panel at its right, and a handle between them that
    can be dragged to share the width differently. The main area takes any
    width gained or lost when the window is resized; neither can be dragged
    shut.

    The panel starts `side_width` wide or, given `side_share`, at that share
    of the whole width once it is known, if that is wider.
    """

    def __init__(
        self,
        main: QWidget,
        side: QWidget,
        side_width: int,
        side_minimum: int,
        main_minimum: int,
        handle_width: int,
        side_share: Optional[float] = None,
        parent: QWidget | None = None,
    ):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setHandleWidth(handle_width)
        self.setChildrenCollapsible(False)
        main.setMinimumWidth(main_minimum)
        side.setMinimumWidth(side_minimum)
        self.addWidget(main)
        self.addWidget(side)
        self.setStretchFactor(0, 1)
        self.setStretchFactor(1, 0)
        # The main area's share is a placeholder; it gets whatever is left.
        self.setSizes([10_000, side_width])
        self._side_width = side_width
        self._side_share = side_share

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._balance()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self._balance()

    def _balance(self) -> None:
        """The first time it is shown at its real width; after that, a width the user dragged to is kept."""
        if self._side_share is None or not self.isVisible() or self.width() <= 0:
            return
        share, self._side_share = self._side_share, None
        whole = self.width() - self.handleWidth()
        side = max(self._side_width, round(whole * share))
        side = max(min(side, whole - self.widget(0).minimumWidth()), self.widget(1).minimumWidth())
        self.setSizes([whole - side, side])
