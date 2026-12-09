"""
Where each part of a query tree is drawn: a box per node, parents centred
above their children. The queries under an operator with many of them
share one block, rather than a card each.
"""

import math
from dataclasses import dataclass, field
from typing import Callable, Union

from PyQt6.QtCore import QRectF

from vehicle_gui.verification.details.plan_tree import Decided, Operator, PlanNode, QueryLeaf

# Above this many queries under one operator, they are drawn as a block.
BLOCK_THRESHOLD = 12

H_GAP = 16
V_GAP = 36

PROPERTY_SIZE = (220, 56)
OPERATOR_SIZE = (86, 30)  # Room for "AND" and a question mark.
QUERY_SIZE = (136, 58)
DECIDED_SIZE = (260, 48)


@dataclass(frozen=True)
class QueryBlockLayout:
    """
    The sizes in a block of queries. Its width fits what it shows (see
    `QueryBlockItem.size`), but its grid is never wider than `MAX_COLUMNS`.
    """

    MAX_COLUMNS = 28
    PADDING = 14
    SQUARE = 12
    GAP = 3
    SUMMARY = 22
    ROW = 22
    MAX_PINNED = 6
    LEGEND = 20

    @classmethod
    def columns(cls, count: int) -> int:
        return max(1, min(count, cls.MAX_COLUMNS))

    @classmethod
    def grid_width(cls, count: int) -> int:
        return cls.columns(count) * (cls.SQUARE + cls.GAP) - cls.GAP

    @classmethod
    def grid_height(cls, count: int) -> int:
        rows = math.ceil(count / cls.columns(count))
        return rows * (cls.SQUARE + cls.GAP) - cls.GAP

    @classmethod
    def height(cls, count: int, pinned: int) -> int:
        rows = min(pinned, cls.MAX_PINNED) + (1 if pinned > cls.MAX_PINNED else 0)
        return 2 * cls.PADDING + cls.SUMMARY + rows * cls.ROW + 8 + cls.grid_height(count) + 8 + cls.LEGEND


@dataclass(frozen=True)
class PropertyBox:
    pass


@dataclass(frozen=True)
class QueryBlock:
    query_ids: tuple[int, ...]


Content = Union[PropertyBox, Operator, QueryLeaf, QueryBlock, Decided]


@dataclass
class Box:
    """A node's place in the drawing."""

    content: Content
    path: tuple[int, ...]  # Child positions from the root, which identify the node.
    width: float
    height: float
    children: list["Box"] = field(default_factory=list)
    rect: QRectF = field(default_factory=QRectF)

    def all(self) -> list["Box"]:
        return [self] + [box for child in self.children for box in child.all()]


BlockSize = Callable[[tuple[int, ...]], tuple[float, float]]


def lay_out(tree: PlanNode, block_size: BlockSize) -> Box:
    """
    Boxes for the property and its plan, placed. `block_size(query_ids)` is
    the width and height of a block of those queries, which depend on what it shows.
    """
    root = Box(PropertyBox(), (), *PROPERTY_SIZE, [_box(tree, (0,), block_size)])
    _place(root, 0.0, 0.0)
    return root


def _box(node: PlanNode, path: tuple[int, ...], block_size: BlockSize) -> Box:
    if isinstance(node, QueryLeaf):
        return Box(node, path, *QUERY_SIZE)
    if isinstance(node, Decided):
        return Box(node, path, *DECIDED_SIZE)
    box = Box(node, path, *OPERATOR_SIZE)
    if len(node.children) > BLOCK_THRESHOLD and all(isinstance(child, QueryLeaf) for child in node.children):
        ids = tuple(child.query_id for child in node.children)
        box.children = [Box(QueryBlock(ids), path + (0,), *block_size(ids))]
    else:
        box.children = [_box(child, path + (i,), block_size) for i, child in enumerate(node.children)]
    return box


def _subtree_width(box: Box) -> float:
    children = sum(_subtree_width(child) for child in box.children) + H_GAP * max(len(box.children) - 1, 0)
    return max(box.width, children)


def _place(box: Box, left: float, top: float) -> None:
    width = _subtree_width(box)
    box.rect = QRectF(left + (width - box.width) / 2, top, box.width, box.height)
    children = sum(_subtree_width(child) for child in box.children) + H_GAP * max(len(box.children) - 1, 0)
    x = left + (width - children) / 2
    for child in box.children:
        _place(child, x, top + box.height + V_GAP)
        x += _subtree_width(child) + H_GAP
