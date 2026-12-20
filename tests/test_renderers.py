import os
from fractions import Fraction
from pathlib import Path

import numpy as np
import pytest
from vehicle_lang.common.compiler._haskell.data import DenseTensor
from vehicle_lang.common.compiler.list import list_entities
from vehicle_lang.verification import QuantifiedVariableAssignment

from vehicle_gui.renderers.RendererRegistry import RendererRegistry
from vehicle_gui.renderers.type_shapes import tensor_shape
from vehicle_gui.renderers.values import to_array, witness_json, witness_text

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


def test_a_witness_variable_is_drawn_with_the_renderer_chosen_for_its_type(tmp_path: Path, monkeypatch) -> None:
    from vehicle_gui.project.SpecProject import SpecProject
    from vehicle_gui.specification.SpecificationModel import SpecificationModel
    from vehicle_gui.specification.SpecResources import SpecResources
    from vehicle_gui.verification.WitnessRendering import WitnessRendering

    monkeypatch.setattr(SpecProject.__init__, "__defaults__", (tmp_path,))
    model = SpecificationModel()
    registry = RendererRegistry()
    resources = SpecResources(model, registry)
    path = FIXTURES / "mnist-robustness.vcl"
    model.set_specification_path(path)
    model.set_summary(list_entities(path))
    rendering = WitnessRendering(resources)

    resources.set_renderer("Image", "Grayscale Image")
    image = rendering.look("Image")
    assert (image.type_name, image.type_text, image.renderer) == ("Image", "Tensor Real [28, 28]", "Grayscale Image")

    # The type of a variable without a type annotation, which has no synonym: a renderer is chosen for it all the same.
    plain = rendering.look("Tensor Real [28, 28]")
    assert (plain.type_name, plain.type_text, plain.renderer) == ("Tensor Real [28, 28]", "Tensor Real [28, 28]", "Text")
    rendering.choose_renderer(plain, "Grayscale Image")
    assert rendering.look("Tensor Real [28, 28]").renderer == "Grayscale Image"
    assert rendering.look("Image").renderer == "Grayscale Image"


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
    assert [option.custom for option in registry.options_for("Real")[:1]] == [False]
    assert [option.custom for option in registry.options_for("Real") if option.name == "Mine"] == [True]
    assert registry.names_for("Tensor Real [28, 28]") == ["Text", "Grayscale Image"]
    [error] = registry.load_errors
    assert (error.file, error.reason) == (tmp_path / "broken.py", "oops")
    assert str(error) == f"Couldn't load the renderers in {tmp_path / 'broken.py'}: oops"
    assert type(registry.create("Missing")).__name__ == "TextRenderer"


def test_witness_values_become_arrays_text_and_json() -> None:
    tensor = DenseTensor((2, 2), (Fraction(1, 2), Fraction(0), Fraction(1), Fraction(-3, 4)))
    assert np.array_equal(to_array(tensor), np.array([[0.5, 0.0], [1.0, -0.75]]))
    witness = {"x": QuantifiedVariableAssignment("Matrix", tensor)}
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
    ], "Grayscale Image")
    assert [(a.text(), a.isChecked()) for a in menu.available_actions] == [("Text", False), ("Grayscale Image", True)]
    assert menu.unavailable_menu is not None and menu.unavailable_menu.title() == f"{RendererMenu.UNAVAILABLE_TITLE} (1)"
    assert len(menu.unavailable_menu.actions()) == 1 and not menu.unavailable_menu.actions()[0].isEnabled()

    chosen = []
    menu.renderer_chosen.connect(chosen.append)
    menu.available_actions[0].trigger()
    assert chosen == ["Text"]

    # The user's own renderers, and the item to create one, in a sub-menu of their own.
    menu = RendererMenu([RendererOption("Text"), RendererOption("Pendulum", custom=True)], "Pendulum")
    assert menu.unavailable_menu is None
    assert [a.text() for a in menu.actions() if not a.isSeparator()] == ["Text", RendererMenu.CUSTOM_TITLE]
    custom = [a for a in menu.custom_menu.actions() if not a.isSeparator()]
    assert [(a.text(), a.isChecked()) for a in custom] == [
        ("Pendulum", True), (RendererMenu.CREATE_TITLE, False), (RendererMenu.MANAGE_TITLE, False)
    ]
    assert [a.text() for a in menu.available_actions] == ["Text", "Pendulum"]
    created = []
    menu.create_requested.connect(lambda: created.append(True))
    managed = []
    menu.manage_requested.connect(lambda: managed.append(True))
    custom[-2].trigger()
    custom[-1].trigger()
    assert created == [True] and managed == [True]
