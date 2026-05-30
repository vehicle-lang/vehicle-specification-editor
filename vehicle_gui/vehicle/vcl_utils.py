
from vehicle_lang.list import (
    MultiProperty,
    MultiPropertyTree,
    QuantifiedVariableSummary,
    SingleProperty,
)


def list_quantified_variables(
    tree: MultiPropertyTree[list[QuantifiedVariableSummary]] | None,
) -> list[QuantifiedVariableSummary]:
    """Collect quantified variable summaries from property subcomponents."""
    if tree is None:
        return []
    if isinstance(tree, SingleProperty):
        return tree.value
    if isinstance(tree, MultiProperty):
        variables: list[QuantifiedVariableSummary] = []
        for child_tree in tree.values:
            variables.extend(list_quantified_variables(child_tree))
        return variables
    return []


def _collect_quantified_variable_names(
    tree: MultiPropertyTree[list[QuantifiedVariableSummary]] | None,
) -> list[str]:
    """Collect quantified variable names from property subcomponents."""
    if tree is None:
        return []
    if isinstance(tree, SingleProperty):
        return [variable.name for variable in tree.value]
    if isinstance(tree, MultiProperty):
        names: list[str] = []
        for child_tree in tree.values:
            names.extend(_collect_quantified_variable_names(child_tree))
        return names
    return []

