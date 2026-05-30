"""
Module blocks.py

This module contains verification-specific block types for the node editor.

"""

from abc import ABC, abstractmethod
from enum import Enum
from ..styling import dimension as dim
from ..styling.palette import *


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


class Block(ABC):
    """Base block class for all verification node types."""

    def __init__(self):
        self.id = None
        self.title = "Block"
        self.scene_ref = None
        self.graphics = None
        self.inputs = []
        self.outputs = []
        self.x = 0
        self.y = 0

    @abstractmethod
    def get_block_type(self) -> BlockType:
        """Return the block type for palette lookup and UI behavior."""

    def has_parameters(self):
        return False

    def get_color_scheme(self):
        block_type = self.get_block_type()
        if block_type in PALETTE:
            return PALETTE[block_type][0]
        return ["#304153", "#34475b", "#34475b", "#304153", "#2c2c2c"]

    def get_socket_colors(self):
        block_type = self.get_block_type()
        if block_type in PALETTE:
            return PALETTE[block_type][1]
        return {"bg_color": "#FFFFFF", "outline_color": "#FFFFFF"}

    # Alias methods kept for naming consistency with UK spelling.
    def get_colour_scheme(self):
        return self.get_color_scheme()

    def get_socket_colours(self):
        return self.get_socket_colors()

    def get_block_width(self):
        return dim.BLOCK_BASE_WIDTH

    def get_graph_title(self):
        return self.title

    def update_edges(self):
        for socket in self.sockets:
            for edge in socket.edges:
                edge.update_graphics_position()

        if self.scene_ref:
            for edge in self.scene_ref.edges.values():
                if edge.start_skt.block_ref == self or edge.end_skt.block_ref == self:
                    edge.update_graphics_position()


class OrBlock(Block):
    """Block representing a disjunction (OR) in verification properties"""
    def __init__(self, parent=None):
        super().__init__()
        self.title = "OR"
        self.children = []  # List of child blocks
        self.parent_ref = parent  # Reference to parent block
        self.verification_status = Status.UNKNOWN   # Whether this proves or disproves the original property

    def get_block_type(self) -> BlockType:
        return BlockType.OR
    
class NotBlock(Block):
    """Block representing negation in verification properties"""
    def __init__(self, parent=None):
        super().__init__()
        self.title = "NOT"
        self.children = []
        self.parent_ref = parent

    def get_block_type(self) -> BlockType:
        return BlockType.NOT

class AndBlock(Block):
    """Block representing a conjunction (AND) in verification properties"""
    def __init__(self, parent=None):
        super().__init__()
        self.title = "AND"
        self.children = []  # List of child blocks
        self.parent_ref = parent  # Reference to parent block
        self.verification_status = Status.UNKNOWN       # Whether this proves or disproves the original property

    def get_block_type(self) -> BlockType:
        return BlockType.AND

class PropertyBlock(Block):
    """Block representing a high-level verification property"""
    def __init__(self, title="Property"):
        super().__init__()
        self.title = title
        self.verification_status = Status.UNKNOWN
        self.children = []  # List of child blocks
        self.queries = []   # List of associated queries

    def get_block_type(self) -> BlockType:
        return BlockType.PROPERTY

class QueryBlock(Block):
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

