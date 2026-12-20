"""
The application's look: its font and one style sheet for all widgets.

Widgets opt into a style by object name (e.g. `Sidebar`) or by a dynamic
property (e.g. `variant="primary"`). Change a property after the widget is
shown with `set_style_property`, so that the style is re-applied.
"""

import html

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont, QFontDatabase, QFontInfo
from PyQt6.QtWidgets import QApplication, QLayout, QWidget

from vehicle_gui.theme.Colors import Colors as C
from vehicle_gui.theme.icons import icon_file

UI_FONTS = ["Inter", "Segoe UI", "Helvetica Neue", "Arial"]
_MONO_FONTS = ["JetBrains Mono", "Cascadia Mono", "Menlo", "Consolas"]
# The editor's text, and code shown beside it at the same size.
CODE_FONT_SIZE = 14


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


def link(href: str, text: str) -> str:
    """Rich text for a link in a label, coloured like the theme's other links."""
    return f'<a href="{html.escape(href)}" style="color: {C.ACCENT_TEXT}; text-decoration: none;">{html.escape(text)}</a>'


def code(text: str) -> str:
    """Rich text for a name from the specification within a sentence: fixed-width, on a tint."""
    # The family Qt chose for `mono_font`: rich text doesn't fall back through a list as fonts do.
    family = QFontInfo(mono_font()).family()
    return (
        f'<span style="font-family: \'{family}\'; color: {C.TEXT}; background-color: {C.UNDECIDED_BACKGROUND};">'
        f"{html.escape(text)}</span>"
    )


def clear_layout(layout: QLayout) -> None:
    """Removes and deletes everything in the layout, so none of it is drawn again."""
    while layout.count():
        item = layout.takeAt(0)
        widget, child_layout = item.widget(), item.layout()
        if widget is not None:
            discard_widget(widget)
        elif child_layout is not None:
            clear_layout(child_layout)


def settle_layout(layout: QLayout) -> None:
    """
    Shows the widgets just added to the layout and lays out its window, or its
    scroll area's content, around them now, rather than once control returns
    to the event loop.

    Left to Qt, the new widgets are shown later, and the layout is then
    applied at the widget's old size, which squeezes them, before the
    widget's own parent makes room for them. A frame can be drawn in between,
    and on Wayland what it drew is left behind when they move.
    """
    _show_added(layout)
    widget = layout.parentWidget()
    if widget is None:
        return
    while (parent := widget.parentWidget()) is not None and parent.layout() is not None and not widget.isWindow():
        widget = parent
    outermost = widget.layout()
    if outermost is not None:
        outermost.activate()


def _show_added(layout: QLayout) -> None:
    for index in range(layout.count()):
        item = layout.itemAt(index)
        widget, child_layout = item.widget(), item.layout()
        # A widget that hasn't been shown or hidden yet is one the layout will show.
        if widget is not None and not widget.testAttribute(Qt.WidgetAttribute.WA_WState_ExplicitShowHide):
            widget.show()
        elif child_layout is not None:
            _show_added(child_layout)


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
SplitButton #SplitButtonMain {{
    font-weight: 600;
    color: {C.TEXT};
}}
SplitButton[variant="primary"] #SplitButtonMain {{
    color: {C.SURFACE};
}}
SplitButton:disabled {{
    border-color: {C.BORDER};
    background: {C.BACKGROUND};
}}
/* Qt ignores pseudo-states on ancestors, so these select the disabled children. */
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
/* A renderer that can't be chosen, with why not: lined up with the menu's items. */
#UnavailableRenderer {{
    padding: 7px 10px 7px 34px;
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
#LastResultsText {{
    color: {C.TEXT_TERTIARY};
    font-size: 12px;
}}
#RecentSpecTick {{
    color: {C.ACCENT_TEXT};
    font-weight: 700;
}}

/* Ordinary buttons */
QPushButton[variant="primary"], QPushButton[variant="secondary"], QPushButton[variant="danger"] {{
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
QPushButton[variant="danger"] {{
    border: 1px solid {C.ERROR_BORDER};
    background: {C.ERROR_BACKGROUND};
    color: {C.ERROR_TEXT};
    font-weight: 600;
}}
QPushButton[variant="danger"]:hover {{
    border-color: {C.ERROR_TEXT};
    background: {C.ERROR_HOVER};
}}
QPushButton[variant="primary"]:disabled, QPushButton[variant="secondary"]:disabled {{
    border-color: {C.DIVIDER};
    background: {C.FIELD};
    color: {C.NOT_CHECKED};
}}

/* The settings popover */
#SettingsPopover {{
    background: {C.SURFACE};
    border: 1px solid {C.BORDER_STRONG};
    border-radius: 12px;
}}
#SettingsTabRow {{
    border: none;
    border-bottom: 1px solid {C.DIVIDER};
}}
#SettingsFooter {{
    border: none;
    border-top: 1px solid {C.DIVIDER};
}}
#SettingsLabel {{
    font-weight: 500;
}}
#SettingsHint {{
    color: {C.TEXT_SECONDARY};
    font-size: 12px;
}}
#SettingsHint[problem="true"] {{
    color: {C.ERROR_TEXT};
}}
#SettingsReset {{
    font-size: 12px;
}}
#SettingsProblem {{
    color: {C.ERROR_TEXT};
    font-size: 12px;
}}
QSpinBox {{
    min-height: 30px;
    padding: 0 8px;
    border: 1px solid {C.FIELD_BORDER};
    border-radius: 8px;
    background: {C.FIELD};
}}
QSpinBox:focus {{
    border-color: {C.ACCENT};
    background: {C.SURFACE};
}}

/* Start screen */
#StartTitle {{
    font-size: 22px;
    font-weight: 600;
}}
#StartSubtitle, #EmptyStateText {{
    color: {C.TEXT_SECONDARY};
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
#CardHint, #CardNote, #CheckValue, #EditorDetails {{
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
    background: {C.HOLDS_BACKGROUND};
}}
#CardSubtitle {{
    color: {C.ERROR_TEXT};
    font-size: 12px;
    margin-left: 34px;
}}
#CardDivider {{
    background: {C.DIVIDER};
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
QLineEdit[missing="true"] {{
    border-color: {C.ERROR_BORDER};
    background: {C.MISSING_BACKGROUND};
}}
QLineEdit[invalid="true"] {{
    border-color: {C.ERROR_MARKER};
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
/* Opens the renderers' menu, looking like a drop-down. */
#RendererField {{
    min-height: 30px;
    padding: 0 30px 0 10px;
    border: 1px solid {C.FIELD_BORDER};
    border-radius: 8px;
    background: {C.FIELD};
    color: {C.TEXT};
    text-align: left;
}}
#RendererField:hover {{
    border-color: {C.FIELD_BORDER_HOVER};
}}
#RendererField:pressed {{
    border-color: {C.ACCENT};
    background: {C.SURFACE};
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
    border: 1px solid {C.ERROR_BORDER};
    background: {C.MISSING_BACKGROUND};
}}
#FileField[invalid="true"] {{
    border: 1px solid {C.ERROR_MARKER};
    background: #FEF3F2;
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
#FieldClearButton {{
    min-height: 24px;
    min-width: 24px;
    max-width: 24px;
    padding: 0;
    border: none;
    border-radius: 6px;
    background: transparent;
    color: {C.TEXT_SECONDARY};
    font-size: 16px;
}}
#FieldClearButton:hover {{
    background: {C.HOVER};
    color: {C.TEXT};
}}
#RecentSpecRemove {{
    min-height: 24px;
    min-width: 24px;
    max-width: 24px;
    padding: 0;
    border: none;
    border-radius: 6px;
    background: transparent;
    color: {C.TEXT_TERTIARY};
    font-size: 16px;
}}
#RecentSpecRemove:hover {{
    background: {C.ERROR_BACKGROUND};
    color: {C.ERROR_TEXT};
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

/* Verify page: the property list */
#PropertyList, #PropertyHeader, #PropertyBody {{
    background: {C.SURFACE};
    border: 1px solid {C.BORDER};
    border-radius: 10px;
}}
#ResultCard {{
    background: transparent;
    border: none;
}}
#PropertyListTop {{
    border-bottom: 1px solid {C.DIVIDER};
}}
#PropertyListTitle {{
    font-size: 15px;
    font-weight: 600;
}}
#PropertyCount {{
    padding: 1px 8px;
    border-radius: 9px;
    background: {C.HOVER};
    color: {C.TEXT_SECONDARY};
    font-size: 12px;
    font-weight: 600;
}}
#ProgressTitle {{
    color: {C.TEXT_SECONDARY};
    font-size: 12px;
    font-weight: 600;
}}
#ProgressChecked {{
    color: {C.TEXT_SECONDARY};
    font-size: 12px;
}}
#FilterTiles {{
    background: {C.HOVER};
    border-radius: 8px;
}}
#PropertyTree::branch, #PropertyTree::branch:selected, #PropertyTree::branch:hover {{
    background: transparent;
}}
#PropertyTree {{
    /* The row delegate draws selection; Qt would also fill the indentation beside a sub-property. */
    selection-background-color: transparent;
    show-decoration-selected: 0;
    background: transparent;
    border: none;
    padding: 0;
    outline: none;
}}

/* Verify page: the chosen property */
#PropertySubtitle {{
    color: {C.TEXT_SECONDARY};
    font-size: 13.5px;
}}
#StatusPill {{
    padding: 3px 10px;
    border-radius: 10px;
    font-size: 12.5px;
    font-weight: 600;
    color: {C.UNDECIDED_TEXT};
    background: {C.UNDECIDED_BACKGROUND};
}}
#StatusPill[status="HOLDS"] {{
    color: {C.HOLDS_TEXT};
    background: {C.HOLDS_BACKGROUND};
}}
#StatusPill[status="FAILS"] {{
    color: {C.FAILS_TEXT};
    background: {C.FAILS_BACKGROUND};
}}
#StatusPill[status="VERIFYING"], #StatusPill[status="QUEUED"] {{
    color: {C.ACCENT_TEXT};
    background: {C.ACCENT_SOFT};
}}
#PropertySourceRow {{
    background: {C.FIELD};
    border: 1px solid {C.DIVIDER};
    border-radius: 8px;
}}
#PropertySource {{
    color: {C.TEXT_TERTIARY};
}}
#PropertyTabRow {{
    border: none;
    border-bottom: 1px solid {C.DIVIDER};
}}
#PropertyTabs::tab {{
    min-height: 34px;
    /* Room for the label in bold, which Qt doesn't allow for when the tab is chosen. */
    min-width: 60px;
    padding: 0 14px;
    border: none;
    border-bottom: 2px solid transparent;
    background: transparent;
    color: {C.TEXT_SECONDARY};
    font-size: 14px;
}}
#PropertyTabs::tab:selected {{
    border-bottom-color: {C.ACCENT};
    color: {C.TEXT};
    font-weight: 600;
}}
#PropertyTabs::tab:disabled {{
    color: {C.NOT_CHECKED};
}}
#OutOfDateBanner {{
    background: {C.WARNING_BACKGROUND};
    border: 1px solid {C.WARNING_BORDER};
    border-radius: 8px;
}}
#OutOfDateText {{
    color: {C.WARNING_TEXT};
    font-size: 13.5px;
}}

/* Verify page: results */
#ResultCardTitleBar {{
    border-bottom: 1px solid {C.DIVIDER};
}}
#ResultCardTitle {{
    font-size: 14px;
    font-weight: 600;
}}
#ResultCardCount {{
    color: {C.TEXT_SECONDARY};
    font-size: 13px;
}}
#ResultHeading {{
    font-size: 16px;
    font-weight: 600;
}}
#ResultText {{
    color: {C.TEXT_SECONDARY};
    font-size: 14px;
}}
#RunningProgress {{
    max-height: 6px;
    min-width: 220px;
    border: none;
    border-radius: 3px;
    background: {C.RUNNING_TRACK};
}}
#RunningProgress::chunk {{
    border-radius: 3px;
    background: {C.ACCENT};
}}
#FailureDetails {{
    background: {C.FIELD};
    border: 1px solid {C.DIVIDER};
    border-radius: 8px;
    color: {C.TEXT_TERTIARY};
}}
#CounterExampleList {{
    border-right: 1px solid {C.DIVIDER};
}}
#CounterExampleHeading, #GroupSectionHeading {{
    color: {C.TEXT_SECONDARY};
    font-size: 12px;
    font-weight: 600;
}}
#CounterExampleEntry {{
    border: 1px solid transparent;
    border-radius: 8px;
}}
#CounterExampleEntry[selected="true"] {{
    background: {C.SELECTED_BACKGROUND};
    border-color: {C.SELECTED_BORDER};
}}
#CounterExampleEntryTitle {{
    font-size: 13.5px;
    font-weight: 600;
}}
#CounterExampleEntrySource {{
    color: {C.TEXT_SECONDARY};
    font-size: 12.5px;
}}
#VariableBox {{
    border: 1px solid {C.BORDER};
    border-radius: 8px;
    background: {C.SURFACE};
}}
#VariableBoxHeader {{
    background: {C.FIELD};
    border-bottom: 1px solid {C.DIVIDER};
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
}}
#EvidenceSection {{
    border: 1px solid {C.DIVIDER};
    border-radius: 10px;
    background: transparent;
}}
#EvidenceQuantifier {{
    color: {C.TEXT};
    font-weight: 600;
    background: transparent;
}}
#EvidenceDescription {{
    color: {C.TEXT_SECONDARY};
    font-size: 13px;
    background: transparent;
}}
#VariableValues {{
    color: {C.TEXT};
    background: transparent;
    border: none;
}}
#RendererLabel {{
    color: {C.TEXT_SECONDARY};
    font-size: 13px;
    background: transparent;
}}
#CounterExampleScroll, #CounterExampleDetail {{
    background: transparent;
    border: none;
}}
#GroupScroll, #GroupContent {{
    background: transparent;
    border: none;
}}
#GroupLegend {{
    color: {C.TEXT_SECONDARY};
    font-size: 13px;
}}
#GroupUndecided {{
    background: {C.FIELD};
    border: 1px solid {C.DIVIDER};
    border-radius: 8px;
}}

/* Verify page: the Details tab */
#DetailsView {{
    background: transparent;
    border: none;
}}
#QueryTree {{
    border: none;
    border-bottom-left-radius: 10px;
}}
#ZoomButton {{
    min-height: 26px;
    min-width: 26px;
    padding: 0 8px;
    border: 1px solid {C.BORDER_STRONG};
    border-radius: 6px;
    background: {C.SURFACE};
    color: {C.TEXT};
    font-size: 13px;
    font-weight: 600;
}}
#ZoomButton:hover {{
    background: {C.HOVER};
}}
#DetailsSide, #QueryPanel {{
    background: {C.SURFACE};
    border: none;
    border-bottom-right-radius: 10px;
}}
#DetailsSide {{
    border-left: 1px solid {C.BORDER};
}}
/* Dividers that can be dragged: the gap between the Spec page's columns, and the edge of the canvas. */
#SpecSplitter::handle {{
    background: transparent;
}}
#DetailsSplitter::handle {{
    background: {C.CANVAS};
}}
#QueryPanelTitle {{
    font-size: 16px;
    font-weight: 600;
}}
#QueryPanelTime {{
    color: {C.TEXT_SECONDARY};
    font-size: 13px;
}}
#QueryPill {{
    padding: 2px 8px;
    border-radius: 9px;
    font-size: 12.5px;
    font-weight: 600;
    color: {C.TEXT_SECONDARY};
    background: {C.UNDECIDED_BACKGROUND};
}}
#QueryPill[status="UNSATISFIABLE"] {{
    color: {C.HOLDS_TEXT};
    background: {C.HOLDS_BACKGROUND};
}}
#QueryPill[status="SATISFIABLE"] {{
    color: {C.FAILS_TEXT};
    background: {C.FAILS_BACKGROUND};
}}
#QueryPill[status="SOLVING"], #QueryPill[status="QUEUED"] {{
    color: {C.ACCENT_TEXT};
    background: {C.ACCENT_SOFT};
}}
#QueryPill[status="TIMED_OUT"], #QueryPill[status="FAILED"] {{
    color: {C.UNDECIDED_TEXT};
}}
#QueryText, #AnswerValues {{
    background: {C.FIELD};
    border: 1px solid {C.DIVIDER};
    border-radius: 8px;
}}
#AnswerValues::item {{
    min-height: 22px;
}}
#AnswerFilter {{
    min-height: 28px;
    padding: 0 8px;
    border: 1px solid {C.FIELD_BORDER};
    border-radius: 6px;
    background: {C.SURFACE};
}}
#AnswerFilter:focus {{
    border-color: {C.ACCENT_BORDER};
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

/* The dialog that creates a renderer */
#CreateRendererDialog, #CustomRenderersDialog {{
    background: {C.SURFACE};
}}
#CustomRendererRow {{
    border: 1px solid {C.BORDER};
    border-radius: 8px;
}}
#CustomRendererName {{
    font-weight: 600;
}}
#DialogTitle {{
    font-size: 17px;
    font-weight: 600;
}}
#DialogStep {{
    font-weight: 600;
}}
QPlainTextEdit#DialogText {{
    padding: 6px;
    border: 1px solid {C.FIELD_BORDER};
    border-radius: 8px;
    background: {C.FIELD};
    selection-background-color: {C.ACCENT_SOFT};
    selection-color: {C.TEXT};
}}
QPlainTextEdit#DialogText:focus {{
    border-color: {C.ACCENT};
    background: {C.SURFACE};
}}
#CandidateOutcome[outcome="passed"] {{
    color: {C.HOLDS_TEXT};
    font-weight: 500;
}}
#CandidateOutcome[outcome="failed"] {{
    color: {C.ERROR_TEXT};
    font-weight: 500;
}}
#CandidateBreaches {{
    color: {C.WARNING_TEXT};
}}
#RendererPreview {{
    border: 1px solid {C.BORDER};
    border-radius: 8px;
    background: {C.SURFACE};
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
