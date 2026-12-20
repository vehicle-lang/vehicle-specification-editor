import os
from fractions import Fraction
from pathlib import Path

import pytest
from vehicle_lang.common.compiler._haskell.data import DenseTensor
from vehicle_lang.common.compiler.list import list_entities
from vehicle_lang.verification import (
    CounterexampleFound,
    NoCounterexampleExists,
    NoWitnessExists,
    QuantifiedVariableAssignment,
    QueryAddress,
    WitnessFound,
)

from vehicle_gui.verification.evidence import description, file_name, has_values, quantifier_text, values
from vehicle_gui.verification.VerificationResults import scalar_address

FIXTURES = Path(__file__).parent / "fixtures"
P = scalar_address("p")
X = {"x": QuantifiedVariableAssignment("Real", DenseTensor((), (Fraction(1, 2),)))}
FOUND_X = WitnessFound(QueryAddress(1, P), X)
PROVED_Y = NoCounterexampleExists((QueryAddress(2, P), QueryAddress(3, P)), ("y", "z"))


@pytest.fixture(scope="module", autouse=True)
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_each_part_says_which_quantifier_it_is_about_and_what_it_shows() -> None:
    assert (quantifier_text(FOUND_X), description(FOUND_X)) == ("exists x", "Values that make it true")
    assert (quantifier_text(PROVED_Y), description(PROVED_Y)) == ("forall y z", "Proved: nothing makes it false")
    assert quantifier_text(CounterexampleFound(QueryAddress(1, P), X)) == "forall x"
    assert quantifier_text(NoWitnessExists((), ("x",))) == "exists x"
    # An expression without quantifiers that needed the solver, e.g. `f 0 > 1`.
    assert quantifier_text(WitnessFound(QueryAddress(1, P), {})) == ""


def test_only_parts_the_solver_found_values_for_have_them() -> None:
    assert values(FOUND_X) == X and values(PROVED_Y) is None
    assert values(WitnessFound(QueryAddress(1, P), {})) is None
    assert has_values((PROVED_Y, FOUND_X)) and not has_values((PROVED_Y,)) and not has_values(())


def test_a_part_is_saved_under_its_variables_unless_it_is_all_the_evidence() -> None:
    assert file_name("p", FOUND_X, whole=True) == "p-witness.json"
    assert file_name("p", FOUND_X, whole=False) == "p-witness-x.json"
    assert file_name("p", CounterexampleFound(QueryAddress(1, P), X), whole=False) == "p-counter-example-x.json"


def test_one_part_is_shown_as_its_values_and_several_as_a_section_each(tmp_path: Path, monkeypatch) -> None:
    from PyQt6.QtCore import QCoreApplication, QEvent
    from PyQt6.QtWidgets import QFrame

    from vehicle_gui.project.SpecProject import SpecProject
    from vehicle_gui.renderers.RendererRegistry import RendererRegistry
    from vehicle_gui.specification.SpecificationModel import SpecificationModel
    from vehicle_gui.specification.SpecResources import SpecResources
    from vehicle_gui.verification.result.EvidenceView import EvidenceView
    from vehicle_gui.verification.result.WitnessView import WitnessView
    from vehicle_gui.verification.WitnessRendering import WitnessRendering

    monkeypatch.setattr(SpecProject.__init__, "__defaults__", (tmp_path,))
    model = SpecificationModel()
    registry = RendererRegistry()
    path = FIXTURES / "mnist-robustness.vcl"
    model.set_specification_path(path)
    model.set_summary(list_entities(path))
    view = EvidenceView(WitnessRendering(SpecResources(model, registry)))

    def sections() -> int:
        # What was shown before is deleted once control returns to the event loop.
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        return len([frame for frame in view.findChildren(QFrame) if frame.objectName() == "EvidenceSection"])

    view.show_evidence((FOUND_X,), "p")
    assert sections() == 0 and len(view.findChildren(WitnessView)) == 1

    view.show_evidence((FOUND_X, PROVED_Y), "p")
    assert sections() == 2 and len(view.findChildren(WitnessView)) == 1

    view.show_evidence((PROVED_Y,), "p")
    assert sections() == 0 and not view.findChildren(WitnessView)
