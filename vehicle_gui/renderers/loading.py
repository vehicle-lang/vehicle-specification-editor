"""Renderers from Python source: the user's files, and code pasted in to make a new one."""

import inspect
import itertools
import linecache
import sys
import traceback
import types

from vehicle_gui.renderers.VariableRenderer import VariableRenderer

_modules = itertools.count()


def load_renderers(source: str, filename: str) -> list[type[VariableRenderer]]:
    """
    The renderers the source defines, run as a module of its own; renderers
    it only imports don't count. `filename` names the code in tracebacks.
    Raises whatever compiling or running the code raises.
    """
    name = f"vehicle_gui_renderers.module_{next(_modules)}"
    code = compile(source, filename, "exec")
    # So that tracebacks show the lines of code that isn't in a file.
    linecache.cache[filename] = (len(source), None, source.splitlines(keepends=True), filename)
    module = types.ModuleType(name)
    module.__file__ = filename
    # Registered, as an imported module would be, for what looks its module up, e.g. dataclasses.
    sys.modules[name] = module
    try:
        exec(code, module.__dict__)
    except BaseException:
        del sys.modules[name]
        raise
    return [
        member
        for _, member in inspect.getmembers(module, inspect.isclass)
        if issubclass(member, VariableRenderer) and not inspect.isabstract(member) and member.__module__ == name
    ]


def traceback_in(filename: str, error: BaseException) -> str:
    """The error's traceback, with only the frames of the code in `filename`: the rest is the application's."""
    report = traceback.TracebackException.from_exception(error)
    report.stack = traceback.StackSummary.from_list([frame for frame in report.stack if frame.filename == filename])
    return "".join(report.format()).rstrip()
