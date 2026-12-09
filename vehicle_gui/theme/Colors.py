class Colors:
    """The colours of the light theme (docs/design/gui-redesign.md, section 5)."""

    BACKGROUND = "#F5F6F8"
    SURFACE = "#FFFFFF"
    HOVER = "#F1F3F6"
    BORDER = "#E2E5EA"
    BORDER_STRONG = "#D5D9DF"
    DIVIDER = "#EEF0F3"

    FIELD = "#F7F8FA"
    FIELD_BORDER = "#CDD2DA"
    FIELD_BORDER_HOVER = "#AEB5C1"
    # Code, coloured by what the language server says each piece of it is.
    CODE_TYPE = "#2257E7"
    CODE_KEYWORD = "#7A3EC8"
    CODE_COMMENT = "#3A7F1A"
    CODE_NUMBER = "#C05621"
    CODE_STRING = "#A31515"

    TEXT = "#15171C"
    TEXT_SECONDARY = "#5A6170"
    TEXT_TERTIARY = "#4B5262"

    ACCENT = "#2F6FEB"
    ACCENT_BORDER = "#5B8DF0"
    ACCENT_SOFT = "#EAF1FE"
    ACCENT_TEXT = "#1F5BD0"

    # Green and red, with the green darker, so they differ in lightness too.
    # Shapes also tell them apart: ✓ and ✕ in lists, circles and squares in the margin.
    HOLDS = "#1A7F37"
    HOLDS_TEXT = "#116329"
    HOLDS_BACKGROUND = "#E6F4EA"
    FAILS = "#E5484D"
    FAILS_TEXT = "#A51D24"
    FAILS_ICON = "#CE2C31"
    FAILS_BACKGROUND = "#FDECEC"
    UNDECIDED = "#8A919E"
    UNDECIDED_TEXT = "#3A404C"
    UNDECIDED_BACKGROUND = "#EEF0F3"
    RUNNING = "#9DBBF7"
    RUNNING_TRACK = "#C9D8FA"
    NOT_CHECKED = "#B8BEC8"

    # The Details tab's query tree: a dotted canvas, with dark operators between the cards.
    CANVAS = "#F3F5F8"
    CANVAS_DOT = "#D3D8E0"
    OPERATOR = "#343A46"
    EDGE = "#A9B0BC"

    SELECTED_BACKGROUND = "#EAF1FE"
    SELECTED_BORDER = "#9DBBF7"

    WARNING_TEXT = "#9A3C00"
    WARNING_TEXT_SECONDARY = "#5A4A33"
    WARNING_BACKGROUND = "#FFF7EC"
    WARNING_BORDER = "#F3D3A8"

    ERROR_TEXT = "#A8231A"
    ERROR_BACKGROUND = "#FEECEB"
    ERROR_BORDER = "#EFA49D"
    ERROR_HOVER = "#FCDAD6"
    # Marks an error in the editor, or a check not yet passed.
    ERROR_MARKER = "#D92D20"
    # A field that still needs filling in.
    MISSING_BACKGROUND = "#FEF7F6"
