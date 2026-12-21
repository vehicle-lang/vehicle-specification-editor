"""Line icons drawn from SVG in the theme's colours."""

import tempfile
from pathlib import Path

from PyQt6.QtCore import QByteArray, QRectF, Qt
from PyQt6.QtGui import QIcon, QPainter, QPixmap
from PyQt6.QtSvg import QSvgRenderer

from vehicle_gui.theme.Colors import Colors

_PATHS = {
    "chevron-down": '<path d="M6 9.5l6 6 6-6"/>',
    "chevron-right": '<path d="M9.5 6l6 6-6 6"/>',
    "warning": '<path d="M12 9v4M12 17h.01"/>'
               '<path d="M10.3 3.9L1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z"/>',
    "stop": '<rect x="6.5" y="6.5" width="11" height="11" rx="2" fill="COLOUR"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "cross": '<path d="M7 7l10 10M17 7L7 17"/>',
    "alert": '<path d="M12 6.5v7"/><path d="M12 17.5v.01"/>',
    "document": '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/>'
                '<path d="M14 3v6h6M8 13h8M8 17h5"/>',
    "verify": '<path d="M12 3l8 3v6c0 4.5-3.4 8.2-8 9-4.6-.8-8-4.5-8-9V6z"/>'
              '<path d="M8.5 12l2.5 2.5 4.5-5"/>',
    "training": '<path d="M3 3v18h18"/><path d="M6.5 6c2 5.5 4.5 9 8 10.2 1.8.6 3.6.8 5.5.8"/>',  # A falling loss curve.
    "itp": '<path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h7"/><path d="M14 3l6 6v3M14 3v6h6"/>'
           '<path d="M15 17h7M19 14l3 3-3 3"/>',  # A document with an arrow out of it: exporting.
    "settings": '<circle cx="12" cy="12" r="3"/>'
                '<path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 '
                '1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 '
                '2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 '
                '0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 '
                '0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 '
                '2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
}

# Drawn at this multiple of the display size, so they stay sharp on high-DPI screens.
_SCALE = 3


def icon(name: str, size: int = 20) -> QIcon:
    """The named icon: grey normally, and blue when its button is checked."""
    result = QIcon()
    result.addPixmap(pixmap(name, size, Colors.TEXT_SECONDARY), QIcon.Mode.Normal, QIcon.State.Off)
    result.addPixmap(pixmap(name, size, Colors.ACCENT_TEXT), QIcon.Mode.Normal, QIcon.State.On)
    result.addPixmap(pixmap(name, size, Colors.UNDECIDED), QIcon.Mode.Disabled, QIcon.State.Off)
    return result


def pixmap(name: str, size: int, colour: str, stroke_width: float = 1.8) -> QPixmap:
    """The named icon drawn in one colour, `size` pixels square."""
    svg = _svg(name, colour, stroke_width)
    result = QPixmap(size * _SCALE, size * _SCALE)
    result.fill(Qt.GlobalColor.transparent)
    painter = QPainter(result)
    QSvgRenderer(QByteArray(svg.encode("utf-8"))).render(painter, QRectF(result.rect()))
    painter.end()
    result.setDevicePixelRatio(_SCALE)
    return result


def icon_file(name: str, colour: str, stroke_width: float = 1.8) -> str:
    """
    The named icon in one colour as an SVG file, for style sheets, which can
    only take images from files. Its path uses forward slashes, as `url()` needs.
    """
    folder = Path(tempfile.gettempdir()) / "vehicle-gui-icons"
    folder.mkdir(exist_ok=True)
    path = folder / f"{name}-{colour.lstrip('#')}-{stroke_width}.svg"
    if not path.exists():
        path.write_text(_svg(name, colour, stroke_width))
    return path.as_posix()


def _svg(name: str, colour: str, stroke_width: float) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{colour}" '
        f'stroke-width="{stroke_width}" stroke-linecap="round" stroke-linejoin="round">'
        # A shape filled in the icon's colour says so with COLOUR.
        f'{_PATHS[name].replace("COLOUR", colour)}</svg>'
    )
