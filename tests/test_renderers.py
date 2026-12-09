import os
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest
from vehicle_lang._ast.common import DenseTensor
from vehicle_lang.list import list_entities

from vehicle_gui.renderers.RendererRegistry import RendererRegistry
from vehicle_gui.renderers.type_shapes import tensor_shape
from vehicle_gui.renderers.values import to_array, witness_json, witness_text
from vehicle_gui.verification.witness_types import WitnessTypes

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module", autouse=True)
def app():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_tensor_shapes_are_read_from_types_and_their_synonyms() -> None:
    synonyms = {"Image": "Tensor Real [28, 28]", "Row": "Vector Real 3"}
    assert tensor_shape("Tensor Real [28, 28]") == (28, 28)
    assert tensor_shape("Image", synonyms) == (28, 28)
    assert tensor_shape("Vector Row 2", synonyms) == (2, 3)
    assert tensor_shape("Real") == ()
    assert tensor_shape("Index 10") == ()
    assert tensor_shape("Unknown") is None


@pytest.mark.parametrize(
    "spec, property_name, variable, shape, expected",
    [
        # From the first argument of `validInput : UnnormalisedInputVector -> Bool`, though three types are [5].
        ("acasXu", "property2", "x", (5,), "UnnormalisedInputVector"),
        # Quantified in `robustAround`, and passed to `boundedByEpsilon : Image -> Bool`.
        ("mnist-robustness", "robust", "perturbation", (28, 28), "Image"),
        ("windController", "safe", "x", (2,), "InputVector"),
        # No type of the value's shape.
        ("acasXu", "property2", "x", (3,), None),
    ],
)
def test_a_witness_variables_type_is_told_from_the_specification(spec, property_name, variable, shape, expected) -> None:
    path = FIXTURES / f"{spec}.vcl"
    type_ = WitnessTypes(path.read_text(), list_entities(path)).type_of(property_name, variable, shape)
    assert (type_.name if type_ else None) == expected


def test_a_type_written_where_the_variable_is_quantified_comes_first() -> None:
    path = FIXTURES / "acasXu.vcl"
    text = path.read_text().replace("forall x . validInput x", "forall x : InputVector . validInput x", 1)
    summary = list_entities(path)
    first = summary.properties[0].name
    assert WitnessTypes(text, summary).type_of(first, "x", (5,)).name == "InputVector"


def test_user_renderers_are_loaded_and_a_broken_file_is_skipped(tmp_path: Path) -> None:
    (tmp_path / "mine.py").write_text(
        "from vehicle_gui import VariableRenderer\n"
        "class Mine(VariableRenderer):\n"
        "    @staticmethod\n"
        "    def name(): return 'Mine'\n"
        "    @staticmethod\n"
        "    def supports_variable_type(t): return None if t == 'Real' else 'no'\n"
        "    widget = None\n"
        "    def render(self, data): pass\n"
    )
    (tmp_path / "broken.py").write_text("raise ValueError('oops')\n")
    registry = RendererRegistry(tmp_path)
    assert registry.names_for("Real") == ["Text", "Mine"]
    assert registry.names_for("Tensor Real [28, 28]") == ["Text", "Grayscale Image"]
    assert len(registry.load_errors) == 1 and "broken.py" in registry.load_errors[0]
    assert type(registry.create("Missing")).__name__ == "TextRenderer"


def test_witness_values_become_arrays_text_and_json() -> None:
    tensor = DenseTensor((2, 2), (Fraction(1, 2), Fraction(0), Fraction(1), Fraction(-3, 4)))
    assert np.array_equal(to_array(tensor), np.array([[0.5, 0.0], [1.0, -0.75]]))
    witness = {"x": tensor}
    assert witness_text(witness) == "x = [[0.5 0]\n [1 -0.75]]"
    assert witness_json(witness) == {"x": [[0.5, 0.0], [1.0, -0.75]]}
