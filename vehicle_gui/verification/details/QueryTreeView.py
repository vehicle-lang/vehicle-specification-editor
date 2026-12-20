from typing import Optional

from PyQt6.QtCore import QPoint, QPointF, QRectF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QMouseEvent, QPainter, QResizeEvent, QWheelEvent
from PyQt6.QtWidgets import QFrame, QGraphicsItem, QGraphicsScene, QGraphicsView, QHBoxLayout, QPushButton, QWidget

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.verification.details.plan_tree import PlanNode
from vehicle_gui.verification.details.tree_items import BoxItem, EdgesItem, NodeKey, QueryBlockItem, TreeState, items_for
from vehicle_gui.verification.details.tree_layout import QueryBlock, lay_out
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.StatusStyle import SPIN_FRAME_MS


class QueryTreeView(QGraphicsView):
    """
    A property's plan drawn as a tree on a canvas, recoloured as its queries
    are run. Drag to move around and scroll to zoom; clicking a node chooses it.
    """

    chosen = pyqtSignal(object)  # NodeKey

    MARGIN = 24
    MIN_SCALE, MAX_SCALE = 0.2, 3.0
    ZOOM_STEP = 1.15
    # Room to drag the tree about in, beyond its edges.
    ROOM = 4000
    DOT_SPACING = 20

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("QueryTree")
        self.setScene(QGraphicsScene(self))
        self.setRenderHints(QPainter.RenderHint.Antialiasing | QPainter.RenderHint.TextAntialiasing)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setViewportUpdateMode(QGraphicsView.ViewportUpdateMode.FullViewportUpdate)
        self._tree: Optional[PlanNode] = None
        self._state: Optional[TreeState] = None
        self._block_sizes: tuple[tuple[float, float], ...] = ()
        self._press: Optional[QPoint] = None
        self._bounds = QRectF()
        # Whether the tree is still as zoomed to fit, so is fitted again when the view is resized.
        self._fitted = False
        # Turns the property's verifying ring.
        self._ticker = QTimer(self)
        self._ticker.setInterval(SPIN_FRAME_MS)
        self._ticker.timeout.connect(self._tick)

        self._zoom = _ZoomButtons(self)
        self._zoom.zoom_in.clicked.connect(lambda: self._zoom_by(self.ZOOM_STEP, centred=True))
        self._zoom.zoom_out.clicked.connect(lambda: self._zoom_by(1 / self.ZOOM_STEP, centred=True))
        self._zoom.fit.clicked.connect(self.zoom_to_fit)

    def show_tree(self, tree: Optional[PlanNode], state: TreeState) -> None:
        """Draws the tree, unless it is already drawn, in which case it is only repainted."""
        if self._is_verifying(state) and not self._ticker.isActive():
            self._ticker.start()
        if tree == self._tree and state is self._state and self._block_sizes == self._measure_blocks():
            self.viewport().update()
            return
        is_new = tree != self._tree
        self._tree, self._state = tree, state
        self._block_sizes = self._measure_blocks()
        self._build()
        if is_new:
            self.zoom_to_fit()

    def zoom_to_fit(self) -> None:
        """Shows the whole tree, in the middle, no bigger than its own size."""
        rect = self._bounds.adjusted(-self.MARGIN, -self.MARGIN, self.MARGIN, self.MARGIN)
        if rect.isEmpty():
            return
        self.resetTransform()
        scale = min(1.0, self.viewport().width() / rect.width(), self.viewport().height() / rect.height())
        scale = max(scale, self.MIN_SCALE)
        self.scale(scale, scale)
        self._fitted = True
        if scale > self.MIN_SCALE:
            self.centerOn(rect.center())
        else:
            # Too big to fit even at the smallest size: show its top, where the property is.
            self.centerOn(rect.center().x(), rect.top() + self.viewport().height() / 2 / scale)

    # Drawing

    def _measure_blocks(self) -> tuple[tuple[float, float], ...]:
        """The size of each block of queries, which changes with what the block shows."""
        if self._tree is None or self._state is None:
            return ()
        state = self._state
        root = lay_out(self._tree, lambda ids: (0, 0))
        return tuple(
            QueryBlockItem.size(box.content.query_ids, state) for box in root.all() if isinstance(box.content, QueryBlock)
        )

    def _build(self) -> None:
        scene = self.scene()
        scene.clear()
        self._bounds = QRectF()
        if self._tree is None or self._state is None:
            return
        state = self._state
        root = lay_out(self._tree, lambda ids: QueryBlockItem.size(ids, state))
        scene.addItem(EdgesItem(root))
        for box in root.all():
            for item in items_for(box, state):
                scene.addItem(item)
        self._bounds = scene.itemsBoundingRect()
        scene.setSceneRect(self._bounds.adjusted(-self.ROOM, -self.ROOM, self.ROOM, self.ROOM))

    def drawBackground(self, painter: QPainter, rect: QRectF) -> None:
        painter.fillRect(rect, QColor(Colors.CANVAS))
        # Dots a fixed distance apart on the screen, whatever the zoom.
        spacing = self.DOT_SPACING / self.transform().m11()
        radius = 0.9 / self.transform().m11()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(Colors.CANVAS_DOT))
        x0 = rect.left() - rect.left() % spacing
        y0 = rect.top() - rect.top() % spacing
        y = y0
        while y < rect.bottom():
            x = x0
            while x < rect.right():
                painter.drawEllipse(QPointF(x, y), radius, radius)
                x += spacing
            y += spacing

    def _tick(self) -> None:
        if self._is_verifying(self._state):
            self.viewport().update()
        else:
            self._ticker.stop()

    @staticmethod
    def _is_verifying(state: Optional[TreeState]) -> bool:
        return state is not None and state.property_status is Status.VERIFYING

    # Zooming

    def _zoom_by(self, factor: float, centred: bool = False) -> None:
        self._fitted = False
        scale = self.transform().m11() * factor
        if not self.MIN_SCALE <= scale <= self.MAX_SCALE:
            factor = max(self.MIN_SCALE, min(self.MAX_SCALE, scale)) / self.transform().m11()
        if centred:
            anchor = self.transformationAnchor()
            self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorViewCenter)
            self.scale(factor, factor)
            self.setTransformationAnchor(anchor)
        else:
            self.scale(factor, factor)

    def wheelEvent(self, event: QWheelEvent) -> None:
        steps = event.angleDelta().y() / 120
        if steps:
            self._zoom_by(self.ZOOM_STEP**steps)
        event.accept()

    # Choosing

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self._press = event.position().toPoint()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        super().mouseReleaseEvent(event)
        point = event.position().toPoint()
        if self._press is None:
            return
        if (point - self._press).manhattanLength() >= 4:
            self._fitted = False  # It was dragged.
        else:
            # A click.
            item = _box_item(self.itemAt(point))
            if item is not None:
                key: Optional[NodeKey] = item.key_at(item.mapFromScene(self.mapToScene(point)))
                if key is not None:
                    self.chosen.emit(key)
        self._press = None

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        hint = self._zoom.sizeHint()
        self._zoom.setGeometry(self.viewport().width() - hint.width() - 12, 12, hint.width(), hint.height())
        if self._fitted:
            self.zoom_to_fit()


def _box_item(item: Optional[QGraphicsItem]) -> Optional[BoxItem]:
    """The node an item is part of, e.g. the operator a question mark is on."""
    while item is not None and not isinstance(item, BoxItem):
        item = item.parentItem()
    return item


class _ZoomButtons(QFrame):
    """Zoom out, zoom in, and zoom to fit, in the corner of the canvas."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName("ZoomButtons")
        self.zoom_out = self._button("−", "Zoom out")
        self.zoom_in = self._button("+", "Zoom in")
        self.fit = self._button("Fit", "Zoom to fit the whole tree")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        for button in (self.zoom_out, self.zoom_in, self.fit):
            layout.addWidget(button)

    @staticmethod
    def _button(text: str, tooltip: str) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName("ZoomButton")
        button.setToolTip(tooltip)
        button.setCursor(Qt.CursorShape.PointingHandCursor)
        return button
