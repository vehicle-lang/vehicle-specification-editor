"""
The application's look: its font and one style sheet for all widgets.

Widgets opt into a style by object name (e.g. `Sidebar`) or by a dynamic
property (e.g. `variant="primary"`). Change a property after the widget is
shown with `set_style_property`, so that the style is re-applied.
"""

from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QApplication, QWidget

from vehicle_gui.theme.Colors import Colors as C

UI_FONTS = ["Inter", "Segoe UI", "Helvetica Neue", "Arial"]
MONO_FONTS = ["JetBrains Mono", "Cascadia Mono", "Menlo", "Consolas", "monospace"]


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    font = QFont()
    font.setFamilies(UI_FONTS)
    font.setPixelSize(13)
    app.setFont(font)
    app.setStyleSheet(_STYLESHEET)


def set_style_property(widget: QWidget, name: str, value: object) -> None:
    """Sets a property that the style sheet selects on, and re-applies the style."""
    widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


_STYLESHEET = f"""
QMainWindow, #Workspace, #StartScreen, #VerifyPage {{
    background: {C.BACKGROUND};
}}

QToolTip {{
    background: {C.TEXT};
    color: {C.SURFACE};
    border: none;
    padding: 4px 6px;
}}

/* Sidebar */
#Sidebar {{
    background: {C.SURFACE};
    border-right: 1px solid {C.BORDER};
}}
#AppMark {{
    background: {C.TEXT};
    color: {C.SURFACE};
    border-radius: 8px;
    font-weight: 600;
}}
#StartScreen #AppMark {{
    border-radius: 10px;
    font-size: 20px;
}}
#SidebarButton {{
    border: none;
    border-radius: 8px;
    color: {C.TEXT_SECONDARY};
    font-size: 11px;
    font-weight: 500;
    padding: 7px 0 5px 0;
}}
#SidebarButton:hover {{
    background: {C.HOVER};
}}
#SidebarButton:checked {{
    background: {C.ACCENT_SOFT};
    color: {C.ACCENT_TEXT};
}}

/* Toolbar */
#Toolbar {{
    background: {C.SURFACE};
    border-bottom: 1px solid {C.BORDER};
}}
#SpecSwitcher {{
    border: none;
    border-radius: 6px;
    padding: 4px 6px;
}}
#SpecSwitcher:hover, #SpecSwitcher[open="true"] {{
    background: {C.HOVER};
}}
#SpecSwitcherName {{
    font-size: 14px;
    font-weight: 600;
}}
#SpecSwitcherArrow {{
    color: {C.TEXT_SECONDARY};
    font-size: 11px;
}}
#DocumentState {{
    border-radius: 9px;
    padding: 2px 8px;
    font-size: 11px;
    font-weight: 500;
    background: {C.DIVIDER};
    color: {C.TEXT_SECONDARY};
}}
#DocumentState[state="errors"] {{
    background: {C.ERROR_BACKGROUND};
    color: {C.ERROR_TEXT};
}}

/* Split buttons */
SplitButton {{
    border: 1px solid {C.BORDER_STRONG};
    border-radius: 8px;
    background: {C.SURFACE};
}}
SplitButton[variant="primary"] {{
    border-color: {C.ACCENT};
    background: {C.ACCENT};
}}
SplitButton QPushButton {{
    border: none;
    padding: 0;
    background: transparent;
    color: {C.TEXT_SECONDARY};
}}
SplitButton QPushButton:hover {{
    background: {C.HOVER};
}}
SplitButton[variant="primary"] QPushButton {{
    color: {C.SURFACE};
}}
SplitButton[variant="primary"] QPushButton:hover {{
    background: {C.ACCENT_TEXT};
}}
SplitButton #SplitButtonMain {{
    border-top-left-radius: 7px;
    border-bottom-left-radius: 7px;
}}
SplitButton #SplitButtonArrow {{
    border-left: 1px solid {C.BORDER_STRONG};
    border-top-right-radius: 7px;
    border-bottom-right-radius: 7px;
}}
SplitButton[variant="primary"] #SplitButtonArrow {{
    border-left-color: {C.ACCENT_BORDER};
}}
SplitButton #SplitButtonTitle {{
    font-weight: 600;
    color: {C.TEXT};
}}
SplitButton #SplitButtonSubtitle {{
    font-size: 11px;
    color: {C.TEXT_SECONDARY};
}}
SplitButton[variant="primary"] #SplitButtonTitle {{
    color: {C.SURFACE};
}}
SplitButton[variant="primary"] #SplitButtonSubtitle {{
    color: {C.ACCENT_SUBTITLE};
}}
SplitButton:disabled {{
    border-color: {C.BORDER};
    background: {C.BACKGROUND};
}}
/* Qt ignores pseudo-states on ancestors, so these select the disabled children. */
SplitButton #SplitButtonTitle:disabled, SplitButton #SplitButtonSubtitle:disabled,
SplitButton QPushButton:disabled {{
    color: {C.UNDECIDED};
}}
SplitButton #SplitButtonArrow:disabled {{
    border-left-color: {C.BORDER};
}}

/* Menus */
QMenu {{
    background: {C.SURFACE};
    border: 1px solid {C.BORDER_STRONG};
    border-radius: 10px;
    padding: 6px;
}}
QMenu::item {{
    padding: 7px 10px 7px 34px;
    border-radius: 6px;
    color: {C.TEXT};
}}
QMenu::item:selected {{
    background: {C.HOVER};
}}
QMenu::item:disabled {{
    color: {C.UNDECIDED};
}}
QMenu::separator {{
    height: 1px;
    background: {C.DIVIDER};
    margin: 5px 4px;
}}
#MenuHeading {{
    color: {C.TEXT_SECONDARY};
    font-size: 11.5px;
    font-weight: 600;
    padding: 6px 10px 4px 10px;
}}

/* A specification in a list of recent ones */
RecentSpecButton {{
    border: none;
    border-radius: 6px;
    background: transparent;
    text-align: left;
}}
RecentSpecButton:hover {{
    background: {C.HOVER};
}}
RecentSpecButton[current="true"] {{
    background: {C.ACCENT_SOFT};
}}
RecentSpecButton[card="true"] {{
    border: 1px solid {C.BORDER};
    border-radius: 8px;
    background: {C.SURFACE};
}}
RecentSpecButton[card="true"]:hover {{
    border-color: {C.BORDER_STRONG};
    background: {C.SURFACE};
}}
#RecentSpecName {{
    font-weight: 600;
}}
#RecentSpecFolder {{
    color: {C.TEXT_SECONDARY};
    font-size: 11.5px;
}}
#RecentSpecTick {{
    color: {C.ACCENT_TEXT};
    font-weight: 700;
}}

/* Ordinary buttons */
QPushButton[variant="primary"], QPushButton[variant="secondary"] {{
    min-height: 34px;
    padding: 0 16px;
    border-radius: 8px;
    font-weight: 500;
}}
QPushButton[variant="primary"] {{
    border: 1px solid {C.ACCENT};
    background: {C.ACCENT};
    color: {C.SURFACE};
    font-weight: 600;
}}
QPushButton[variant="primary"]:hover {{
    background: {C.ACCENT_TEXT};
}}
QPushButton[variant="secondary"] {{
    border: 1px solid {C.BORDER_STRONG};
    background: {C.SURFACE};
    color: {C.TEXT};
}}
QPushButton[variant="secondary"]:hover {{
    background: {C.HOVER};
}}

/* Start screen */
#StartTitle {{
    font-size: 22px;
    font-weight: 600;
}}
#StartSubtitle, #StartNote, #EmptyStateText {{
    color: {C.TEXT_SECONDARY};
}}
#StartNote {{
    font-size: 12px;
}}
#SectionHeading, #EmptyStateTitle {{
    font-weight: 600;
}}
#EmptyStateTitle {{
    font-size: 16px;
}}

/* Status bar */
QStatusBar {{
    background: {C.SURFACE};
    border-top: 1px solid {C.BORDER};
    color: {C.TEXT_SECONDARY};
    font-size: 11.5px;
}}
QStatusBar::item {{
    border: none;
}}
QStatusBar QLabel {{
    color: {C.TEXT_SECONDARY};
    font-size: 11.5px;
    padding: 0 6px;
}}
"""
