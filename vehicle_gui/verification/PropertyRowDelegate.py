from PyQt6.QtCore import QEvent, QModelIndex, QPointF, QRect, QRectF, QSize, Qt
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QMouseEvent, QPainter
from PyQt6.QtWidgets import QStyle, QStyledItemDelegate, QStyleOptionViewItem, QTreeView

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.theme.icons import pixmap
from vehicle_gui.theme.stylesheet import mono_font
from vehicle_gui.verification.PropertyListModel import DETAIL_ROLE, IS_GROUP_ROLE, STALE_ROLE, STATUS_ROLE
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.StatusStyle import paint_status_icon


class PropertyRowDelegate(QStyledItemDelegate):
    """
    Draws a row of the property list: a chevron for a group, the status icon
    (faded if the result may be out of date), the name in monospace, and the time taken (or a group's counts) on the
    right. Clicking a group's chevron opens or closes it.
    """

    HEIGHT = 34
    INSET = 10  # From the highlight's edge to what is drawn in it.
    CHEVRON = 12
    ICON = 18
    GAP = 10
    RADIUS = 7

    def __init__(self, view: QTreeView):
        super().__init__(view)
        self._view = view
        self._name_font = mono_font(13)
        self._group_font = mono_font(13)
        self._group_font.setWeight(QFont.Weight.DemiBold)
        self._detail_font = QFont(view.font())
        self._detail_font.setPixelSize(12)
        # Times line up digit by digit, row to row.
        self._detail_font.setFeature(QFont.Tag("tnum"), 1)
        self._chevrons = {
            expanded: pixmap("chevron-down" if expanded else "chevron-right", self.CHEVRON, Colors.TEXT_SECONDARY, 2.2)
            for expanded in (False, True)
        }

    def sizeHint(self, option: QStyleOptionViewItem, index: QModelIndex) -> QSize:
        return QSize(0, self.HEIGHT)

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: QModelIndex) -> None:
        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(option.rect).adjusted(0, 1, 0, -1)
        self._paint_background(painter, option, rect)

        x = rect.left() + self.INSET
        middle = rect.center().y()
        is_group = bool(index.data(IS_GROUP_ROLE))
        if is_group:
            chevron = self._chevrons[self._view.isExpanded(index)]
            painter.drawPixmap(QPointF(x, middle - self.CHEVRON / 2), chevron)
            x += self.CHEVRON + 6
        icon = QRectF(x, middle - self.ICON / 2, self.ICON, self.ICON)
        paint_status_icon(painter, icon, index.data(STATUS_ROLE), stale=bool(index.data(STALE_ROLE)))
        x += self.ICON + self.GAP

        detail = index.data(DETAIL_ROLE) or ""
        painter.setFont(self._detail_font)
        detail_width = QFontMetrics(self._detail_font).horizontalAdvance(detail)
        right = rect.right() - self.INSET
        painter.setPen(QColor(Colors.TEXT_SECONDARY if index.data(STATUS_ROLE) is not Status.FAILS else Colors.FAILS_TEXT))
        painter.drawText(QRectF(right - detail_width, rect.top(), detail_width, rect.height()),
                         Qt.AlignmentFlag.AlignVCenter, detail)

        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        font = self._group_font if is_group or selected else self._name_font
        painter.setFont(font)
        painter.setPen(QColor(Colors.ACCENT_TEXT if selected else Colors.TEXT))
        name_width = int(right - detail_width - self.GAP - x)
        name = QFontMetrics(font).elidedText(index.data(), Qt.TextElideMode.ElideRight, name_width)
        painter.drawText(QRectF(x, rect.top(), name_width, rect.height()), Qt.AlignmentFlag.AlignVCenter, name)
        painter.restore()

    def _paint_background(self, painter: QPainter, option: QStyleOptionViewItem, rect: QRectF) -> None:
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        if not selected and not option.state & QStyle.StateFlag.State_MouseOver:
            return
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(Colors.SELECTED_BACKGROUND if selected else Colors.HOVER))
        painter.drawRoundedRect(rect, self.RADIUS, self.RADIUS)


    def editorEvent(self, event: QEvent, model, option: QStyleOptionViewItem, index: QModelIndex) -> bool:
        if (
            event.type() == QEvent.Type.MouseButtonRelease
            and index.data(IS_GROUP_ROLE)
            and isinstance(event, QMouseEvent)
            and self._chevron_area(option.rect).contains(event.position().toPoint())
        ):
            self._view.setExpanded(index, not self._view.isExpanded(index))
            return True
        return super().editorEvent(event, model, option, index)

    def _chevron_area(self, rect: QRect) -> QRect:
        return QRect(rect.left(), rect.top(), self.INSET + self.CHEVRON + 6, rect.height())
