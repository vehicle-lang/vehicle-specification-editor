from pathlib import Path
from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QStackedWidget, QVBoxLayout, QWidget
from vehicle_lang.verification import PropertyAddress, QueryAddress

from vehicle_gui.components.SideSplitter import SideSplitter
from vehicle_gui.verification.details.operator_meaning import meaning
from vehicle_gui.verification.details.plan_tree import Decided, Operator, PlanNode, QueryLeaf, queries
from vehicle_gui.verification.details.QueryPanel import QueryPanel
from vehicle_gui.verification.details.QueryPlans import QueryPlans
from vehicle_gui.verification.details.QueryStatus import QueryStatus, query_status
from vehicle_gui.verification.details.QueryTreeView import QueryTreeView
from vehicle_gui.verification.details.tree_items import NodeKey
from vehicle_gui.verification.PropertyResult import PropertyResult
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.VerificationResults import VerificationResults, display_name


class DetailsView(QFrame):
    """
    The Details tab: how the chosen property is checked, as a tree of the
    queries the solver is asked, and the chosen query on the right.
    """

    result_requested = pyqtSignal()  # Show the Result tab.

    def __init__(self, results: VerificationResults, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("DetailsView")
        self._results = results
        self._plans = QueryPlans()
        self._state = _State(results)
        self._tree: Optional[PlanNode] = None

        self._view = QueryTreeView()
        self._view.chosen.connect(self._choose)
        self._no_plan = QLabel()
        self._no_plan.setObjectName("ResultText")
        self._no_plan.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._no_plan.setWordWrap(True)
        self._left = QStackedWidget()
        self._left.addWidget(self._view)
        self._left.addWidget(self._no_plan)

        self._query_panel = QueryPanel()
        self._query_panel.result_requested.connect(self.result_requested)
        self._note = _NodeNote()
        self._right = QStackedWidget()
        self._right.setObjectName("DetailsSide")
        self._right.addWidget(self._query_panel)
        self._right.addWidget(self._note)

        splitter = SideSplitter(
            self._left, self._right, QueryPanel.WIDTH, side_minimum=280, main_minimum=240, handle_width=5,
        )
        splitter.setObjectName("DetailsSplitter")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(splitter)

    def set_cache(self, cache: Optional[Path]) -> None:
        """The specification's cache, where Vehicle writes the plans and queries when it compiles it."""
        self._plans.set_cache(cache)

    def show_address(self, address: PropertyAddress) -> None:
        if address != self._state.address:
            self._state.address = address
            self._state.chosen = None
        self._tree = self._plans.tree(address)
        if self._tree is None:
            self._no_plan.setText(
                f"How {display_name(address)} is checked appears here once it has been compiled, when it is verified."
            )
            self._left.setCurrentWidget(self._no_plan)
            self._right.hide()
            return
        self._left.setCurrentWidget(self._view)
        self._right.show()
        if self._state.chosen is None:
            self._state.chosen = self._default_choice(self._tree)
        self._view.show_tree(self._tree, self._state)
        self._show_chosen()

    def _choose(self, key: NodeKey) -> None:
        self._state.chosen = key
        self._view.viewport().update()
        self._show_chosen()

    def _default_choice(self, tree: PlanNode) -> NodeKey:
        """The query that decided the property, or is being solved, or else the first."""
        ids = queries(tree)
        for query in reversed(ids):
            if self._state.query_status(query).is_pinned:
                return ("query", query)
        return ("query", ids[0]) if ids else ("node", ())

    def _show_chosen(self) -> None:
        key, address = self._state.chosen, self._state.address
        assert key is not None and address is not None
        result = self._results.result(address)
        if key[0] == "query":
            query = key[1]
            run = result.queries.get(query)
            self._query_panel.show_query(
                query,
                self._state.query_status(query),
                run,
                self._plans.query_file(QueryAddress(query, address)),
                _is_counter_example(result, query),
            )
            self._right.setCurrentWidget(self._query_panel)
        else:
            self._note.show_node(_node_at(self._tree, key[1]), display_name(address), result)
            self._right.setCurrentWidget(self._note)


class _State:
    """What the tree shows: the chosen property's results, and which node is chosen."""

    def __init__(self, results: VerificationResults):
        self._results = results
        self.address: Optional[PropertyAddress] = None
        self.chosen: Optional[NodeKey] = None

    @property
    def _result(self) -> PropertyResult:
        assert self.address is not None
        return self._results.result(self.address)

    @property
    def property_label(self) -> str:
        return display_name(self.address) if self.address is not None else ""

    @property
    def property_status(self) -> Status:
        return self._result.status

    def query_status(self, query_id: int) -> QueryStatus:
        return query_status(self._result, query_id)

    def query_time(self, query_id: int) -> Optional[float]:
        run = self._result.queries.get(query_id)
        return run.elapsed() if run is not None else None


class _NodeNote(QFrame):
    """What the chosen property, or operator, means."""

    def __init__(self):
        super().__init__()
        self.setObjectName("QueryPanel")
        self._title = QLabel()
        self._title.setObjectName("QueryPanelTitle")
        self._text = QLabel()
        self._text.setObjectName("ResultText")
        self._text.setWordWrap(True)
        self._text.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 16)
        layout.setSpacing(10)
        layout.addWidget(self._title)
        layout.addWidget(self._text)
        layout.addStretch()

    def show_node(self, node: Optional[PlanNode], name: str, result: PropertyResult) -> None:
        if node is None:
            count = len(result.queries)
            self._title.setText(name)
            self._text.setText(
                f"{result.status.label}. "
                + (f"The solver was given {count} {'query' if count == 1 else 'queries'} for it." if count else "")
            )
        elif isinstance(node, Operator):
            self._title.setText(node.kind)
            self._text.setText(meaning(node))
        elif isinstance(node, Decided):
            self._title.setText("Decided while compiling")
            self._text.setText("Vehicle decided this property while compiling it, so the solver wasn't needed.")
        else:
            self._title.setText("")
            self._text.setText("")


def _node_at(tree: Optional[PlanNode], path: tuple[int, ...]) -> Optional[PlanNode]:
    """The node at the path from the property; None for the property itself."""
    if not path:
        return None
    node = tree
    for position in path[1:]:
        if not isinstance(node, Operator) or position >= len(node.children):
            return None
        node = node.children[position]
    return node if not isinstance(node, QueryLeaf) else None


def _is_counter_example(result: PropertyResult, query_id: int) -> bool:
    """Whether the query's answer is the one the Result tab shows, in the specification's variables."""
    if result.witness is None:
        return False
    satisfiable = [query for query, run in result.queries.items() if run.satisfiable]
    return bool(satisfiable) and query_id == max(satisfiable)
