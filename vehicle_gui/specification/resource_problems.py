from vehicle_lang.error import VehicleUserError


def problems_text(problems: tuple[VehicleUserError, ...]) -> str:
    """What Vehicle found wrong with a network, dataset or parameter, with how to fix it, to show in a tool tip."""
    return "\n\n".join(
        problem.problem + (f"\nFix: {problem.fix}" if problem.fix else "") for problem in problems
    )
