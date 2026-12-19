import os

import pytest
from vehicle_lang.common.compiler.list import LogicParameterSummary, LogicSummary

from vehicle_gui.project.LogicChoice import LogicChoice


@pytest.fixture(scope="module", autouse=True)
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def _parameter(name: str) -> LogicParameterSummary:
    return LogicParameterSummary(name=name, typeText="Real", parameterType=None, builtin=True)  # type: ignore[arg-type]


LOGICS = [
    LogicSummary(name="VehicleLoss", builtin=True, provenance=None, parameters=[]),
    LogicSummary(name="DL2Loss", builtin=True, provenance=None, parameters=[]),
    LogicSummary(name="QLLAdditive", builtin=True, provenance=None, parameters=[_parameter("qllTemperature")]),
    LogicSummary(name="mine", builtin=False, provenance=None, parameters=[_parameter("a"), _parameter("b")]),
]


def test_the_choice_falls_back_to_the_default_then_the_first() -> None:
    assert LogicChoice().resolve(LOGICS).name == "DL2Loss"
    assert LogicChoice("mine").resolve(LOGICS).name == "mine"
    assert LogicChoice("gone").resolve(LOGICS).name == "DL2Loss"
    assert LogicChoice().resolve(LOGICS[2:]).name == "QLLAdditive"
    assert LogicChoice().resolve([]) is None


def test_values_are_kept_by_parameter_and_saved() -> None:
    choice = LogicChoice("mine").with_value("a", "1").with_value("qllTemperature", "2")
    assert choice.values_for(LOGICS[3]) == {"a": "1"}
    assert choice.values_for(LOGICS[2]) == {"qllTemperature": "2"}
    assert choice.with_value("a", None).value("a") is None
    assert LogicChoice.from_json(choice.to_json()) == choice
    assert LogicChoice("mine").with_value("b", "1").with_value("a", "2") == LogicChoice("mine").with_value("a", "2").with_value("b", "1")


def test_the_selector_shows_a_field_for_each_parameter_of_the_logic() -> None:
    from vehicle_gui.logics.LogicSelector import LogicSelector

    selector = LogicSelector(required=True)
    selector.show_logics(LOGICS)
    assert [selector._picker.itemText(i) for i in range(selector._picker.count())] == [l.name for l in LOGICS]
    assert selector._picker.currentText() == "DL2Loss" and selector._fields == {}

    changes: list[LogicChoice] = []
    selector.choice_changed.connect(changes.append)
    selector._picker.setCurrentIndex(3)
    selector._picker.activated.emit(3)
    assert changes[-1].logic == "mine" and list(selector._fields) == ["a", "b"]

    field = selector._fields["a"]
    field.setText("0.5")
    field.editingFinished.emit()
    assert changes[-1].value("a") == "0.5"
    assert field.property("missing") is False and selector._fields["b"].property("missing") is True


def test_an_optional_field_says_what_leaving_it_empty_means() -> None:
    from vehicle_gui.logics.LogicSelector import LogicSelector

    selector = LogicSelector(required=False, if_empty="An argument if left empty")
    selector.show_logics(LOGICS)
    selector.show_choice(LogicChoice("QLLAdditive"))
    field = selector._fields["qllTemperature"]
    assert field.placeholderText() == "An argument if left empty" and not field.property("missing")
