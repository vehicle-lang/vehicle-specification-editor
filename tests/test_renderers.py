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


def test_every_renderer_is_offered_with_why_it_cannot_draw_a_type() -> None:
    from vehicle_gui.renderers.RendererOption import RendererOption

    registry = RendererRegistry()
    options = registry.options_for("Tensor Real [5]")
    assert options[0] == RendererOption("Text")
    [image] = [option for option in options if option.name == "Grayscale Image"]
    assert not image.available and "two dimensions" in image.unavailable


@pytest.mark.parametrize(
    ("type_text", "offered"),
    [
        ("Tensor Real [28, 28]", {"Text", "Grayscale Image"}),
        ("Tensor Real [3, 32, 32]", {"Text", "RGB Image"}),
        ("Tensor Real [32, 32, 3]", {"Text", "RGB Image"}),
        ("Tensor Real [10]", {"Text", "Logits", "Probability Distribution"}),
        ("Tensor Real [5]", {"Text", "Logits", "Probability Distribution", "ACAS Xu Encounter"}),
        ("Real", {"Text"}),
    ],
)
def test_each_renderer_offers_itself_for_the_shapes_it_draws(type_text: str, offered: set[str]) -> None:
    assert set(RendererRegistry().names_for(type_text)) == offered


def test_the_new_renderers_draw_without_failing() -> None:
    from vehicle_gui.renderers.AcasXuRenderer import AcasXuRenderer
    from vehicle_gui.renderers.LogitsRenderer import LogitsRenderer, softmax
    from vehicle_gui.renderers.ProbabilityRenderer import ProbabilityRenderer
    from vehicle_gui.renderers.RGBImageRenderer import RGBImageRenderer

    for renderer, data in (
        (RGBImageRenderer(), np.random.default_rng(0).random((3, 8, 8))),
        (LogitsRenderer(), np.array([1.0, -2.0, 3.5])),
        (ProbabilityRenderer(), np.array([0.2, 0.5, 0.3])),
        (AcasXuRenderer(), np.array([1799.99, 0.06, 3.1, 980, 1089.05])),
    ):
        renderer.render(data)
        renderer.widget.grab()
    assert np.isclose(softmax(np.array([1.0, 2.0, 3.0])).sum(), 1.0)


def test_the_renderer_menu_puts_those_that_cannot_draw_the_type_in_a_sub_menu() -> None:
    from vehicle_gui.components.RendererMenu import RendererMenu
    from vehicle_gui.renderers.RendererOption import RendererOption

    menu = RendererMenu([
        RendererOption("Text"),
        RendererOption("Grayscale Image"),
        RendererOption("Logits", unavailable="Needs a vector"),
    ])
    menu.set_current("Grayscale Image")
    assert [(a.text(), a.isChecked()) for a in menu.available_actions] == [("Text", False), ("Grayscale Image", True)]
    assert menu.unavailable_menu is not None and menu.unavailable_menu.title() == f"{RendererMenu.UNAVAILABLE_TITLE} (1)"
    assert len(menu.unavailable_menu.actions()) == 1 and not menu.unavailable_menu.actions()[0].isEnabled()

    chosen = []
    menu.renderer_chosen.connect(chosen.append)
    menu.available_actions[0].trigger()
    assert chosen == ["Text"]
    assert RendererMenu([RendererOption("Text")]).unavailable_menu is None
