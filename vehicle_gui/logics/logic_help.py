"""What each differentiable logic built in to Vehicle is, in a sentence, for the logic selector."""

from vehicle_lang.common.compiler.list import LogicSummary

_BUILTIN = {
    "VehicleLoss": "Vehicle's own logic.",
    "DL2Loss": "The logic from the DL2 paper (Fischer et al., 2019).",
    "QLLAdditive": (
        "From Quantitative Linear Logic: conjunction and disjunction are smooth approximations of "
        "max and min, closer the larger qllTemperature is."
    ),
}


def logic_description(logic: LogicSummary) -> str:
    if not logic.builtin:
        line = f", at line {logic.provenance.lineno}" if logic.provenance is not None else ""
        return f"Declared in the specification{line}."
    return _BUILTIN.get(logic.name, "Built in to Vehicle.")
