"""
Results as JSON, to keep them between sessions: each property's status, how
it was found, its witness, and what the solver did with each of its queries.
"""

import dataclasses
from fractions import Fraction
from typing import Any, Optional

from vehicle_lang.common.compiler._haskell.data import DenseTensor
from vehicle_lang.verification import (
    PropertyAddress,
    QueryFailure,
    SolverAssignmentInvalid,
    SolverFailed,
    SolverReturnedUnknown,
    SolverTimedOut,
    WitnessValue,
    QuantifiedVariableAssignment,
)

from vehicle_gui.verification.PropertyResult import PropertyResult
from vehicle_gui.verification.QueryRun import QueryRun
from vehicle_gui.verification.RunInputs import RunInputs
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.witness import Witness

_FAILURES = {cls.__name__: cls for cls in (SolverFailed, SolverTimedOut, SolverReturnedUnknown, SolverAssignmentInvalid)}


def result_to_json(address: PropertyAddress, result: PropertyResult) -> dict[str, Any]:
    return {
        "property": address.propertyName,
        "indices": list(address.propertyIndices),
        "status": result.status.name,
        "solver": result.solver,
        "timeout": result.timeout,
        "duration": result.duration,
        "witness": _witness_to_json(result.witness),
        "failure": _failure_to_json(result.failure),
        "total_queries": result.total_queries,
        "queries": {str(query): _query_to_json(run) for query, run in result.queries.items()},
        "skipped": sorted(result.skipped),
        "inputs": result.inputs.to_json() if result.inputs is not None else None,
    }


def result_from_json(data: dict[str, Any]) -> tuple[PropertyAddress, PropertyResult]:
    """
    :raises KeyError, ValueError, TypeError: if the data isn't a result written by `result_to_json`.
    """
    address = PropertyAddress(str(data["property"]), tuple(int(index) for index in data["indices"]))
    result = PropertyResult(
        status=Status[data["status"]],
        solver=str(data["solver"]),
        timeout=data["timeout"],
        duration=data["duration"],
        witness=_witness_from_json(data["witness"]),
        failure=_failure_from_json(data["failure"]),
        # Not in results saved by earlier versions.
        total_queries=data.get("total_queries"),
        queries={int(query): _query_from_json(run) for query, run in data["queries"].items()},
        skipped={int(query) for query in data.get("skipped", [])},
        inputs=RunInputs.from_json(data["inputs"]) if data["inputs"] is not None else None,
    )
    return address, result


# Witnesses

def _witness_to_json(witness: Optional[Witness]) -> Optional[dict[str, Any]]:
    if witness is None:
        return None
    return {
        name: {"type": variable.type_name, "value": _value_to_json(variable.value)} for name, variable in witness.items()
    }


def _witness_from_json(data: Optional[dict[str, Any]]) -> Optional[Witness]:
    if data is None:
        return None
    return {name: _variable_from_json(variable) for name, variable in data.items()}


def _variable_from_json(data: dict[str, Any]) -> QuantifiedVariableAssignment:
    if "type" in data:
        return QuantifiedVariableAssignment(str(data["type"]), _value_from_json(data["value"]))
    # Saved by an earlier version, without the type: the type of its shape will do.
    value = _value_from_json(data)
    return QuantifiedVariableAssignment(_type_of_shape(value), value)


def _type_of_shape(value: WitnessValue) -> str:
    if isinstance(value, dict):
        return "record"
    if not value.shape:
        return "Real"
    return f"Tensor Real [{', '.join(str(size) for size in value.shape)}]"


def _value_to_json(value: WitnessValue) -> dict[str, Any]:
    if isinstance(value, dict):
        return {"record": {field: _tensor_to_json(tensor) for field, tensor in value.items()}}
    return _tensor_to_json(value)


def _value_from_json(data: dict[str, Any]) -> WitnessValue:
    if "record" in data:
        return {field: _tensor_from_json(tensor) for field, tensor in data["record"].items()}
    return _tensor_from_json(data)


def _tensor_to_json(tensor: DenseTensor) -> dict[str, Any]:
    return {"shape": list(tensor.shape), "values": [str(value) for value in tensor.values]}


def _tensor_from_json(data: dict[str, Any]) -> DenseTensor:
    return DenseTensor(tuple(int(size) for size in data["shape"]), tuple(Fraction(value) for value in data["values"]))


# Failures

def _failure_to_json(failure: Optional[QueryFailure]) -> Optional[dict[str, Any]]:
    if failure is None:
        return None
    return {"type": type(failure).__name__, **dataclasses.asdict(failure)}


def _failure_from_json(data: Optional[dict[str, Any]]) -> Optional[QueryFailure]:
    if data is None:
        return None
    fields = dict(data)
    kind = _FAILURES.get(fields.pop("type"))
    command = tuple(fields.pop("command", ()))
    if kind is None:
        # Written by a version of Vehicle with a failure this one doesn't know.
        return SolverFailed(command=command, kind="other", reason=str(fields.get("reason", "unknown")))
    return kind(command=command, **fields)


# Queries

def _query_to_json(run: QueryRun) -> dict[str, Any]:
    return {
        "duration": run.duration,
        "satisfiable": run.satisfiable,
        "assignment": {name: str(value) for name, value in run.assignment.items()} if run.assignment else None,
        "failure": _failure_to_json(run.failure),
    }


def _query_from_json(data: dict[str, Any]) -> QueryRun:
    assignment = data["assignment"]
    return QueryRun(
        duration=data["duration"],
        satisfiable=data["satisfiable"],
        assignment={name: Fraction(value) for name, value in assignment.items()} if assignment else None,
        failure=_failure_from_json(data["failure"]),
    )
