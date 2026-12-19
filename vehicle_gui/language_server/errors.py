"""Converts the server's diagnostics to the errors that the editor shows."""

from typing import Optional

from lsprotocol import types
from vehicle_lang import VehicleUserError
from vehicle_lang.common.compiler._haskell.provenance import Provenance

_FIX = "\nFix: "
_NO_LOCATION = types.Range(start=types.Position(line=0, character=0), end=types.Position(line=0, character=0))


def user_error(diagnostic: types.Diagnostic) -> VehicleUserError:
    problem, fix = _problem_and_fix(diagnostic.message)
    return VehicleUserError(provenance=_provenance(diagnostic.range), problem=problem, fix=fix)


def _problem_and_fix(message: str) -> tuple[str, Optional[str]]:
    """
    Splits a message the server printed as `Error[ in <location>]: <problem>`,
    then `Fix: <fix>` on a new line if there is one.
    """
    if message.startswith("Error"):
        _, _, message = message.partition(": ")
    problem, _, fix = message.partition(_FIX)
    return problem.strip(), fix.strip() or None


def _provenance(range_: types.Range) -> Optional[Provenance]:
    """
    The range as a provenance, whose lines and columns count from 1. The
    server gives an error with no location the empty range at the start.
    """
    if range_ == _NO_LOCATION:
        return None
    return Provenance(
        lineno=range_.start.line + 1,
        col_offset=range_.start.character + 1,
        end_lineno=range_.end.line + 1,
        end_col_offset=range_.end.character + 1,
    )
