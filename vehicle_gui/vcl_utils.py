import sys
from pathlib import Path
from typing import TypeAlias, Union

from vehicle_lang.error import VehicleError
from vehicle_lang.list import (
    Dataset,
    ListableEntity,
    MultiProperty,
    MultiPropertyTree,
    Network,
    Parameter,
    Property,
    QuantifiedVariableSummary,
    SingleProperty,
    list as list_entities,
)

ResourceEntity: TypeAlias = Network | Dataset | Parameter


def list_resources(specification: Union[str, Path]) -> list[ResourceEntity]:
    """
    List all networks, datasets, and non-inferable parameters in the specification.
    :param specification: The path to the Vehicle specification file to list resources for.
    :return: list of structured entities.
    """
    try:
        entities: list[ListableEntity] = list_entities(specification)
        filtered_items: list[ResourceEntity] = []
        for entity in entities:
            if isinstance(entity, (Network, Dataset)):
                filtered_items.append(entity)
            elif isinstance(entity, Parameter) and not entity.summary.inferable:
                filtered_items.append(entity)
        return filtered_items
    except VehicleError as e:
        raise VehicleError(f"Error listing resources: {e}")


def list_properties(specification: Union[str, Path]) -> list[Property]:
    """
    List all properties in specification.
    :param specification: The path to the Vehicle specification file to list resources for.
    :return: list of structured property entities.
    """
    try:
        entities: list[ListableEntity] = list_entities(specification)
        return [entity for entity in entities if isinstance(entity, Property)]
    except VehicleError as e:
        raise VehicleError(f"Error listing resources: {e}")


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
        return [variable.sharedData.name for variable in tree.value]
    if isinstance(tree, MultiProperty):
        names: list[str] = []
        for child_tree in tree.values:
            names.extend(_collect_quantified_variable_names(child_tree))
        return names
    return []

