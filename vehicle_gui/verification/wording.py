"""How results are described, so that every screen says the same thing the same way."""

from collections import Counter

from vehicle_lang.verification import SolverTimedOut

from vehicle_gui.verification.PropertyResult import PropertyResult
from vehicle_gui.verification.Status import Status
from vehicle_gui.verification.StatusStyle import format_duration


def subtitle(result: PropertyResult) -> str:
    """
    One line under a property's name saying what was found, e.g. "Proved by
    Marabou in 2.5 s"; empty when its status says all there is to say.
    """
    duration = format_duration(result.elapsed())
    match result.status:
        case Status.NOT_CHECKED:
            return ""
        case Status.QUEUED:
            return "Waiting for the properties before it"
        case Status.VERIFYING:
            return f"{result.solver} · {format_seconds(result.elapsed())} so far"
        case Status.HOLDS:
            return f"Proved by {result.solver} in {duration}"
        case Status.FAILS:
            return f"{result.solver} found a counter-example in {duration}"
        case Status.UNDECIDED:
            return f"{result.solver} ran out of time" if timed_out(result) else f"{result.solver} couldn't decide it"


def group_subtitle(counts: Counter[Status], status: Status) -> str:
    """E.g. "37 of 500 sub-properties fail"; empty when its status says all there is to say."""
    total = sum(counts.values())
    if total == 0:
        return "" if status is Status.NOT_CHECKED else "Finding its sub-properties"
    if counts[Status.FAILS]:
        return f"{counts[Status.FAILS]} of {total} sub-properties fail"
    if counts[Status.HOLDS] == total:
        return f"All {total} sub-properties hold"
    if status.is_active:
        done = counts[Status.HOLDS] + counts[Status.UNDECIDED]
        return f"{done} of {total} sub-properties checked"
    if counts[Status.UNDECIDED]:
        return f"{counts[Status.UNDECIDED]} of {total} sub-properties undecided"
    if counts[Status.HOLDS]:
        return f"{counts[Status.HOLDS]} of {total} sub-properties hold"
    return f"{total} sub-properties"


def undecided_reason(result: PropertyResult, name: str) -> str:
    if timed_out(result):
        limit = f"the {result.timeout} second time limit" if result.timeout is not None else "its time limit"
        return f"{result.solver} didn't finish within {limit}, so it couldn't prove or disprove {name}."
    return f"{result.solver} stopped without proving or disproving {name}."


def timed_out(result: PropertyResult) -> bool:
    return isinstance(result.failure, SolverTimedOut)


def format_seconds(seconds: float | None) -> str:
    """Whole seconds, for times that are still going up: "13 s"."""
    return f"{int(seconds or 0)} s"


def plural(count: int, singular: str, plural_form: str | None = None) -> str:
    return f"{count} {singular if count == 1 else plural_form or singular + 's'}"


def results_summary(counts: Counter[Status]) -> str:
    """What was found, e.g. "3 hold · 5 fail · 2 undecided"; "Not checked yet" if nothing was."""
    parts = []
    for status, singular, plural_form in (
        (Status.HOLDS, "holds", "hold"),
        (Status.FAILS, "fails", "fail"),
        (Status.UNDECIDED, "undecided", "undecided"),
    ):
        count = counts[status]
        if count:
            parts.append(f"{count} {singular if count == 1 else plural_form}")
    return " · ".join(parts) if parts else "Not checked yet"
