"""Vehicle's `list` command, given the specification's resources."""

import json
from pathlib import Path

from vehicle_lang import session
from vehicle_lang._ast._decode import decode
from vehicle_lang.error import VehicleInternalError
from vehicle_lang.list import SpecificationSummary

from vehicle_gui.project.ResourceChoices import ParameterValue


def list_with_resources(
    specification: Path,
    networks: dict[str, Path],
    datasets: dict[str, Path],
    parameters: dict[str, ParameterValue],
) -> SpecificationSummary:
    """
    The specification's declarations, as `vehicle_lang.list.list_entities`
    gives them, but with the resources passed, so that sizes that depend on
    them are known: e.g. `robust : Vector Bool n` has dimensions `[n]` once
    the dataset that `n` is the length of is given. Any of them can be left
    out. `list_entities` can't pass them yet (see the plan's wishlist), so
    this runs the command as it does. Raises `VehicleUserError` if Vehicle
    can't use one of them, e.g. a dataset file that doesn't exist.
    """
    args = ["list", "--specification", str(specification), "--json"]
    for flag, values in (("--network", networks), ("--dataset", datasets), ("--parameter", parameters)):
        for name, value in values.items():
            args.extend([flag, f"{name}:{value}"])
    out = session.execute_command(args)
    if out is None:
        raise VehicleInternalError("Vehicle did not return any output")
    try:
        return decode(SpecificationSummary, json.loads(out))
    except Exception as error:
        raise VehicleInternalError(str(error)) from error
