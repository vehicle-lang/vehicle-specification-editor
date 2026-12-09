"""The application's icon: the "V" square from the sidebar, for the OS's window list and dock."""

from PyQt6.QtCore import QRectF, Qt
from PyQt6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap

from vehicle_gui.theme.Colors import Colors
from vehicle_gui.theme.stylesheet import UI_FONTS

ICON_SIZES = (16, 24, 32, 48, 64, 128, 256, 512)


def app_icon() -> QIcon:
    result = QIcon()
    for size in ICON_SIZES:
        result.addPixmap(icon_pixmap(size))
    return result


def icon_pixmap(size: int) -> QPixmap:
    """The mark as `AppMark` draws it: a white "V" on a rounded dark square."""
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(Colors.TEXT))
    square = QRectF(0, 0, size, size)
    painter.drawRoundedRect(square, size * 0.23, size * 0.23)

    font = QFont()
    font.setFamilies(UI_FONTS)
    font.setWeight(QFont.Weight.DemiBold)
    font.setPixelSize(round(size * 0.48))
    painter.setFont(font)
    painter.setPen(QColor(Colors.SURFACE))
    painter.drawText(square, Qt.AlignmentFlag.AlignCenter, "V")
    painter.end()
    return pixmap
