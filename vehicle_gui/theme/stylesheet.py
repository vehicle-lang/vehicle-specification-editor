"""
The application's look: its font and one style sheet for all widgets.

Widgets opt into a style by object name (e.g. `Sidebar`) or by a dynamic
property (e.g. `variant="primary"`). Change a property after the widget is
shown with `set_style_property`, so that the style is re-applied.
"""

from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import QApplication, QLayout, QWidget

from vehicle_gui.theme.Colors import Colors as C
from vehicle_gui.theme.icons import icon_file

UI_FONTS = ["Inter", "Segoe UI", "Helvetica Neue", "Arial"]
_MONO_FONTS = ["JetBrains Mono", "Cascadia Mono", "Menlo", "Consolas"]


def mono_font(pixel_size: int | None = None, base: QFont | None = None) -> QFont:
    """
    A fixed-width font for code, names and values: JetBrains Mono if it is
    installed, else the system's fixed-width font. Keeps `base`'s weight.
    """
    font = QFont(base) if base is not None else QFont()
    system = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
    font.setFamilies(_MONO_FONTS + [system.family()])
    # Makes Qt fall back to a fixed-width font if none of these is installed.
    font.setStyleHint(QFont.StyleHint.TypeWriter)
    font.setFixedPitch(True)
    if pixel_size is not None:
        font.setPixelSize(pixel_size)
    return font


def clear_layout(layout: QLayout) -> None:
    """Removes and deletes everything in the layout, so none of it is drawn again."""
    while layout.count():
        item = layout.takeAt(0)
        widget, child_layout = item.widget(), item.layout()
        if widget is not None:
            discard_widget(widget)
        elif child_layout is not None:
            clear_layout(child_layout)


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    font = QFont()
    font.setFamilies(UI_FONTS)
    font.setPixelSize(13)
    app.setFont(font)
    app.setStyleSheet(_stylesheet())


def discard_widget(widget: QWidget) -> None:
    """
    Hides a widget and deletes it once control returns to the event loop.

    Don't use `setParent(None)` to remove a widget: a widget without a parent
    is a window, and Qt may still show it if it was only just added to a
    layout, which makes it flash up as a window of its own.
    """
    widget.hide()
    widget.deleteLater()


def set_style_property(widget: QWidget, name: str, value: object) -> None:
    """Sets a property that the style sheet selects on, and re-applies the style."""
    widget.setProperty(name, value)
    widget.style().unpolish(widget)
    widget.style().polish(widget)
    widget.update()


def _stylesheet() -> str:
    chevron = icon_file("chevron-down", C.TEXT_SECONDARY, 2.2)
    chevron_disabled = icon_file("chevron-down", C.UNDECIDED, 2.2)
    return f"""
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

/* Cards */
#Card {{
    background: {C.SURFACE};
    border: 1px solid {C.BORDER};
    border-radius: 10px;
}}
#CardTitle {{
    font-weight: 600;
}}
#ReadinessTitle {{
    font-weight: 600;
    font-size: 14px;
}}
#CardHint, #CardNote, #CheckValue, #DeclarationType, #EditorDetails {{
    color: {C.TEXT_SECONDARY};
    font-size: 12px;
}}
#DeclarationName {{
    color: {C.TEXT};
    font-weight: 600;
}}
#DeclarationType {{
    color: {C.CODE_TYPE};
}}
#DeclarationColon {{
    color: {C.TEXT_SECONDARY};
}}
#SidePanel, #SidePanelContent {{
    background: transparent;
    border: none;
}}

/* Readiness checklist */
#ReadinessBadge {{
    border-radius: 12px;
    background: {C.ERROR_BACKGROUND};
}}
#ReadinessBadge[ready="true"] {{
    background: #E7EEFC;
}}
#CardSubtitle {{
    color: {C.ERROR_TEXT};
    font-size: 12px;
    margin-left: 34px;
}}
#CardDivider {{
    background: {C.DIVIDER};
}}
#CheckDot {{
    border-radius: 4px;
    border: 1.5px solid #D92D20;
}}
#CheckDot[ok="true"] {{
    border: none;
    background: {C.HOLDS};
}}
#CheckValue {{
    color: {C.TEXT_SECONDARY};
}}
#CheckValue[ok="false"] {{
    color: {C.ERROR_TEXT};
    font-weight: 600;
}}

/* Errors */
#ErrorBadge {{
    border-radius: 11px;
    background: {C.ERROR_BACKGROUND};
    color: {C.ERROR_TEXT};
    font-weight: 700;
}}
#ErrorCard {{
    border: 1px solid #F5C2BE;
    border-radius: 8px;
    background: #FEF3F2;
}}
#ErrorCard:hover {{
    border-color: #E9A39D;
}}
#ErrorKind {{
    color: {C.ERROR_TEXT};
    font-weight: 600;
    font-size: 12px;
}}
#ErrorFix {{
    color: {C.TEXT_TERTIARY};
}}

/* Fields */
QLineEdit, QComboBox {{
    min-height: 30px;
    padding: 0 10px;
    border: 1px solid {C.FIELD_BORDER};
    border-radius: 8px;
    background: {C.FIELD};
    selection-background-color: {C.ACCENT_SOFT};
    selection-color: {C.TEXT};
}}
QLineEdit:hover, QComboBox:hover {{
    border-color: {C.FIELD_BORDER_HOVER};
}}
QLineEdit:focus, QComboBox:focus, QComboBox:on {{
    border-color: {C.ACCENT};
    background: {C.SURFACE};
}}
QLineEdit::placeholder {{
    color: {C.UNDECIDED};
}}
QLineEdit[invalid="true"] {{
    border-color: #D92D20;
    background: #FEF3F2;
}}
QComboBox {{
    padding-right: 28px;
}}
QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: center right;
    width: 26px;
    border: none;
}}
QComboBox::down-arrow {{
    image: url({chevron});
    width: 14px;
    height: 14px;
}}
QComboBox::down-arrow:disabled {{
    image: url({chevron_disabled});
}}
QComboBox QAbstractItemView {{
    border: 1px solid {C.BORDER_STRONG};
    background: {C.SURFACE};
    selection-background-color: {C.HOVER};
    selection-color: {C.TEXT};
    outline: none;
}}
#FileField {{
    border: 1px solid {C.FIELD_BORDER};
    border-radius: 8px;
    background: {C.FIELD};
}}
#FileFieldName {{
    color: {C.TEXT};
    font-weight: 500;
}}
#FileField[missing="true"] {{
    border: 1px dashed #E9A39D;
    background: #FEF7F6;
}}
#FileFieldName[missing="true"] {{
    color: {C.ERROR_TEXT};
    font-weight: 400;
}}
#FieldButton {{
    min-height: 24px;
    padding: 0 10px;
    border: 1px solid {C.FIELD_BORDER};
    border-radius: 6px;
    background: {C.SURFACE};
    color: {C.ACCENT_TEXT};
    font-size: 12px;
    font-weight: 600;
}}
#FieldButton:hover {{
    border-color: {C.ACCENT_BORDER};
    background: {C.ACCENT_SOFT};
}}
#LinkButton {{
    border: none;
    background: transparent;
    padding: 0;
    color: {C.ACCENT_TEXT};
}}
#LinkButton:hover {{
    color: #163F94;
}}

/* Editor */
#EditorPane {{
    background: {C.SURFACE};
    border: 1px solid {C.BORDER};
    border-radius: 10px;
}}
#EditorHeader {{
    border-bottom: 1px solid {C.BORDER};
}}
#EditorTitle {{
    font-weight: 600;
    font-size: 12px;
}}
#CodeEditor {{
    background: {C.SURFACE};
    border: none;
    border-bottom-left-radius: 10px;
    border-bottom-right-radius: 10px;
}}

/* Scroll bars: a thin rounded handle on no track, like the rest of the theme */
QScrollBar:vertical {{
    background: transparent;
    width: 12px;
    margin: 2px 2px 2px 2px;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 12px;
    margin: 2px 2px 2px 2px;
}}
QScrollBar::handle:vertical {{
    background: {C.BORDER_STRONG};
    border-radius: 4px;
    min-height: 32px;
    margin: 0 1px;
}}
QScrollBar::handle:horizontal {{
    background: {C.BORDER_STRONG};
    border-radius: 4px;
    min-width: 32px;
    margin: 1px 0;
}}
QScrollBar::handle:hover {{
    background: #B8BEC8;
}}
QScrollBar::handle:pressed {{
    background: {C.UNDECIDED};
}}
QScrollBar::add-line, QScrollBar::sub-line {{
    width: 0;
    height: 0;
}}
QScrollBar::add-page, QScrollBar::sub-page {{
    background: none;
}}
QAbstractScrollArea::corner {{
    background: transparent;
    border: none;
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
