"""
Module blocks.py

This module contains verification-specific block types for the node editor.

"""

from abc import abstractmethod
from enum import Enum

from vehicle_gui.utils.graph.block import Block
from ..utils.graph.palette import *


class BlockType(Enum):
    """Block type enumeration"""
    PROPERTY = 0
    QUERY = 1
    AND = 2
    OR = 3
    NOT = 4


class Status(Enum):
    """Verification status enumeration"""
    VERIFIED = 0
    DISPROVEN = 1
    UNKNOWN = 2


PALETTE = {
    # [_pen_default, _pen_hovered, _pen_selected, _brush_title, _brush_background]
    BlockType.AND:             ([VIOLET,      VIOLET_1,    BLUE,       VIOLET,      DARK_GREY], {"bg_color": VIOLET_1,   "outline_color": VIOLET}),
    BlockType.OR:              ([VIOLET,      VIOLET_1,    BLUE,       VIOLET,      DARK_GREY], {"bg_color": VIOLET_1,   "outline_color": VIOLET}),
    BlockType.NOT:             ([VIOLET,      VIOLET_1,    BLUE,       VIOLET,      DARK_GREY], {"bg_color": VIOLET_1,   "outline_color": VIOLET}),
    BlockType.PROPERTY:        ([DARK_ORANGE, ORANGE_1,    ORANGE_0,   DARK_ORANGE, DARK_GREY], {"bg_color": ORANGE_1,   "outline_color": DARK_ORANGE}),
    BlockType.QUERY:           ([DARK_ORANGE, ORANGE_1,    ORANGE_0,   DARK_ORANGE, DARK_GREY], {"bg_color": ORANGE_1,   "outline_color": DARK_ORANGE}),
}


class VerificationBlock(Block):
    @abstractmethod
    def get_block_type(self) -> BlockType:
        ...

    def get_color_scheme(self):
        return PALETTE[self.get_block_type()][0]

    def get_socket_colors(self):
        return PALETTE[self.get_block_type()][1]

    def is_movable(self) -> bool:
        return True

class OrBlock(VerificationBlock):
    """Block representing a disjunction (OR) in verification properties"""
    def __init__(self, parent=None):
        super().__init__()
        self.title = "OR"
        self.children = []  # List of child blocks
        self.parent_ref = parent  # Reference to parent block
        self.verification_status = Status.UNKNOWN   # Whether this proves or disproves the original property

    def get_block_type(self) -> BlockType:
        return BlockType.OR
    
class NotBlock(VerificationBlock):
    """Block representing negation in verification properties"""
    def __init__(self, parent=None):
        super().__init__()
        self.title = "NOT"
        self.children = []
        self.parent_ref = parent

    def get_block_type(self) -> BlockType:
        return BlockType.NOT

class AndBlock(VerificationBlock):
    """Block representing a conjunction (AND) in verification properties"""
    def __init__(self, parent=None):
        super().__init__()
        self.title = "AND"
        self.children = []  # List of child blocks
        self.parent_ref = parent  # Reference to parent block
        self.verification_status = Status.UNKNOWN       # Whether this proves or disproves the original property

    def get_block_type(self) -> BlockType:
        return BlockType.AND

class PropertyBlock(VerificationBlock):
    """Block representing a high-level verification property"""
    def __init__(self, title="Property"):
        super().__init__()
        self.title = title
        self.verification_status = Status.UNKNOWN
        self.children = []  # List of child blocks
        self.queries = []   # List of associated queries

    def get_block_type(self) -> BlockType:
        return BlockType.PROPERTY

class QueryBlock(VerificationBlock):
    """Block representing a verification query"""
    def __init__(self, id, parent, path, is_negated=False):
        super().__init__()
        self.id = id
        self.parent_ref = parent
        self.path = path
        self.title = f"Query {id}"
        self.is_negated = is_negated 
        self.verification_status = Status.UNKNOWN
        self.display_status = ""

    def get_block_type(self) -> BlockType:
        return BlockType.QUERY
    
    def get_graph_title(self):
        """Return the graph title with a fixed UNSAT statement."""
        base_title = f"{self.title} is UNSAT"
        if self.display_status in {"|", "/", "-", "\\"}:
            return f"{base_title} {self.display_status}"
        return base_title

    def get_graph_status_icon(self) -> str | None:
        """Return a status icon key for graph rendering when query is complete."""
        if self.display_status == "UNSAT":
            return "apply"
        if self.display_status == "SAT":
            return "cancel"
        return None

