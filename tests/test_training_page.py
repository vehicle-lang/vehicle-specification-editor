import os
import time
from fractions import Fraction
from pathlib import Path

import pytest
import vehicle_lang.common.compiler.list as vcl

from vehicle_gui.project.LogicChoice import LogicChoice
from vehicle_gui.generated.SourceCache import SourceCache, SourceResult
from vehicle_gui.generated.SourceKey import SourceKey
from vehicle_gui.training.TrainingPage import GENERATE_LOSS
from vehicle_gui.training.loss_source import loss_source, parameter_value

FIXTURES = Path(__file__).parent / "fixtures"
SPEC = FIXTURES / "mnist-robustness.vcl"


@pytest.fixture(scope="module", autouse=True)
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _wait_until(app, condition, timeout: float = 20) -> bool:
    deadline = time.monotonic() + timeout
    while not condition():
        if time.monotonic() > deadline:
            return False
        app.processEvents()
        time.sleep(0.01)
    return True


def test_the_source_defines_each_property_and_follows_the_logic() -> None:
    dl2 = loss_source(SPEC, "DL2Loss", {})
    compile(dl2, "loss.py", "exec")  # It is valid Python.
    assert "def robust(" in dl2 and "DL2Loss" in dl2
    assert "VehicleLoss" in loss_source(SPEC, "VehicleLoss", {})


def _robust_signature(source: str) -> str:
    return next(line for line in source.splitlines() if line.startswith("def robust("))


def test_a_logic_parameter_left_out_becomes_an_argument() -> None:
    assert "qllTemperature" in _robust_signature(loss_source(SPEC, "QLLAdditive", {}))
    assert "qllTemperature" not in _robust_signature(loss_source(SPEC, "QLLAdditive", {"qllTemperature": "2"}))


def test_values_are_read_as_booleans_or_exact_numbers() -> None:
    assert parameter_value("3") == 3 and isinstance(parameter_value("3"), int)
    assert parameter_value("0.25") == Fraction(1, 4) == parameter_value("1/4")
    assert parameter_value(" True ") is True
    with pytest.raises(ValueError):
        parameter_value("hot")


def test_the_key_follows_the_saved_text_logic_and_values(tmp_path) -> None:
    spec = tmp_path / "spec.vcl"
    spec.write_text("a")
    first = SourceKey.of(GENERATE_LOSS, spec, ["DL2Loss"])
    spec.write_text("b")
    assert SourceKey.of(GENERATE_LOSS, spec, ["DL2Loss"]) != first
    spec.write_text("a")
    assert SourceKey.of(GENERATE_LOSS, spec, ["DL2Loss"]) == first
    assert SourceKey.of(GENERATE_LOSS, spec, ["QLLAdditive"]) != first
    assert SourceKey.of(GENERATE_LOSS, spec, ["DL2Loss", "p=1"]) != first


def test_the_cache_forgets_the_least_recently_used(tmp_path) -> None:
    keys = [SourceKey(GENERATE_LOSS, tmp_path, str(i), ("DL2Loss",)) for i in range(3)]
    cache = SourceCache(limit=2)
    cache.put(keys[0], SourceResult(source="0"))
    cache.put(keys[1], SourceResult(source="1"))
    assert cache.get(keys[0]) is not None  # Now the most recently used.
    cache.put(keys[2], SourceResult(source="2"))
    assert cache.get(keys[1]) is None
    assert cache.get(keys[0]).source == "0" and cache.get(keys[2]).source == "2"


def _choose_logic(page, name: str) -> None:
    picker = page._logic._picker
    picker.setCurrentIndex(picker.findData(name))
    picker.activated.emit(picker.currentIndex())


def test_the_page_shows_loading_then_the_source_then_the_cached_source(app) -> None:
    from vehicle_gui.training.TrainingPage import TrainingPage

    page = TrainingPage()
    page.show_specification(SPEC, vcl.list_entities(SPEC))
    assert page._generator.generating is None  # Not generated while hidden.
    page.show()
    assert page._body.currentWidget() is page._loading
    assert _wait_until(app, lambda: page._body.currentWidget() is page._view)
    assert "def robust(" in page._view.toPlainText() and page._view.isReadOnly()

    chosen: list[LogicChoice] = []
    page.logic_choice_changed.connect(chosen.append)
    _choose_logic(page, "VehicleLoss")
    assert chosen[-1].logic == "VehicleLoss"
    assert page._body.currentWidget() is page._loading
    assert _wait_until(app, lambda: "VehicleLoss" in page._view.toPlainText())

    _choose_logic(page, "DL2Loss")
    assert page._body.currentWidget() is page._view  # From the cache, at once.
    assert "DL2Loss" in page._view.toPlainText()
    page.stop()


def test_a_value_entered_for_a_parameter_is_inlined(app) -> None:
    from vehicle_gui.training.TrainingPage import TrainingPage

    page = TrainingPage()
    page.show()
    page.show_specification(SPEC, vcl.list_entities(SPEC))
    page.show_logic_choice(LogicChoice("QLLAdditive"))
    assert list(page._logic._fields) == ["qllTemperature"]
    assert _wait_until(app, lambda: "def robust(" in page._view.toPlainText())
    assert "qllTemperature" in _robust_signature(page._view.toPlainText())

    field = page._logic._fields["qllTemperature"]
    field.setText("2")
    field.editingFinished.emit()
    assert page._logic.choice.value("qllTemperature") == "2"
    assert _wait_until(
        app,
        lambda: page._body.currentWidget() is page._view
        and "qllTemperature" not in _robust_signature(page._view.toPlainText()),
    )
    page.stop()


def test_the_page_says_why_vehicle_couldnt_generate_it(app, tmp_path) -> None:
    from vehicle_gui.training.TrainingPage import TrainingPage

    spec = tmp_path / "broken.vcl"
    spec.write_text(SPEC.read_text() + "\nnonsense")
    page = TrainingPage()
    page.show()
    page.show_specification(spec, vcl.list_entities(SPEC))  # As if it type-checked when read.
    assert _wait_until(app, lambda: page._body.currentWidget() is page._failure)
    page.stop()


def test_the_page_explains_when_there_is_nothing_to_show() -> None:
    from vehicle_gui.training.TrainingPage import TrainingPage

    page = TrainingPage()
    page.show()
    page.show_specification(SPEC, None)
    assert page.currentWidget() is page._nothing
