"""Tooltips shown as soon as the pointer is over something, for help marks."""

from html import escape

from PyQt6.QtCore import QPoint
from PyQt6.QtWidgets import QToolTip, QWidget

# Wider than this, a tooltip's text wraps.
WIDTH = 340


def show_tooltip_now(text: str, at: QPoint, widget: QWidget) -> None:
    """Shows `text` (plain, with blank lines between paragraphs) at `at`, on the screen, wrapped to `WIDTH`."""
    paragraphs = "".join(f"<p>{escape(paragraph)}</p>" for paragraph in text.split("\n\n"))
    QToolTip.showText(at, f'<div style="width:{WIDTH}px">{paragraphs}</div>', widget)


def hide_tooltip() -> None:
    QToolTip.hideText()
