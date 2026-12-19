from pathlib import Path

import pytest
from vehicle_lang.common.compiler.list import SpecificationSummary, list_entities

from vehicle_gui.project.SpecProject import SpecProject
from vehicle_gui.specification.ResolvedSummary import ResolvedSummary
from vehicle_gui.specification.SpecificationModel import SpecificationModel
from vehicle_gui.renderers.RendererRegistry import RendererRegistry
from vehicle_gui.specification.SpecResources import SpecResources

# Copies of specifications from Vehicle's examples.
FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def projects(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "specs"
    monkeypatch.setattr(SpecProject.__init__, "__defaults__", (root,))
    return root


def _open(model: SpecificationModel, path: Path | None) -> None:
    model.set_specification_path(path)
    model.set_summary(list_entities(path) if path else None)


def test_choices_are_kept_per_specification(projects: Path) -> None:
    model = SpecificationModel()
    resources = SpecResources(model, RendererRegistry())
    acas = FIXTURES / "acasXu.vcl"
    wind = FIXTURES / "windController.vcl"

    _open(model, acas)
    assert resources.missing() == ["acasXu"]
    resources.set_network("acasXu", Path("/n/acas.onnx"))
    assert resources.missing() == []

    _open(model, wind)
    assert resources.network("acasXu") is None

    _open(model, acas)
    assert resources.network("acasXu") == Path("/n/acas.onnx")

    resources.set_network("acasXu", None)
    assert resources.missing() == ["acasXu"]


def test_a_new_specification_keeps_its_choices_when_first_saved(projects: Path) -> None:
    model = SpecificationModel()
    resources = SpecResources(model, RendererRegistry())
    _open(model, None)
    resources.set_network("acasXu", Path("/n/acas.onnx"))

    _open(model, FIXTURES / "acasXu.vcl")

    assert resources.network("acasXu") == Path("/n/acas.onnx")
    assert SpecProject(FIXTURES / "acasXu.vcl").load_resource_choices().networks


def test_inferable_parameters_are_not_missing(projects: Path) -> None:
    model = SpecificationModel()
    resources = SpecResources(model, RendererRegistry())
    _open(model, FIXTURES / "mnist-robustness.vcl")
    assert isinstance(resources.summary, SpecificationSummary)
    assert "n" not in resources.missing()
    assert "epsilon" in resources.missing()

    resources.set_parameter("epsilon", "0.0")
    assert "epsilon" not in resources.missing()
    assert resources.snapshot().parameters == {"epsilon": "0.0"}


def test_renderers_default_to_one_that_can_draw_the_type(projects: Path) -> None:
    model = SpecificationModel()
    resources = SpecResources(model, RendererRegistry())
    _open(model, FIXTURES / "mnist-robustness.vcl")
    assert resources.renderers_for("Tensor Real [28, 28]") == ["Text", "Grayscale Image"]
    assert resources.renderer("Image", "Tensor Real [28, 28]") == "Text"
    assert resources.renderers_for("Index 10") == ["Text"]


def test_sizes_that_depend_on_a_dataset_are_worked_out_from_the_one_chosen(projects: Path) -> None:
    model = SpecificationModel()
    resources = SpecResources(model, RendererRegistry())
    properties = ResolvedSummary(model, resources)
    spec = FIXTURES / "mnist-robustness.vcl"
    _open(model, spec)
    [robust] = properties.properties
    assert robust.dimensions is None  # `Vector Bool n`, where n is the number of images.

    resources.set_dataset("trainingImages", FIXTURES / "t2-images.idx")
    resources.set_dataset("trainingLabels", FIXTURES / "t2-labels.idx")
    properties._update()  # As the timer would, once the choices stop changing.
    [robust] = properties.properties
    assert robust.dimensions == [2]

    # Either dataset is enough to tell n; without both, it is unknown again.
    resources.set_dataset("trainingImages", None)
    properties._update()
    assert properties.properties[0].dimensions == [2]
    resources.set_dataset("trainingLabels", None)
    properties._update()
    assert properties.properties[0].dimensions is None


def test_vehicle_says_what_is_wrong_with_a_choice(projects: Path) -> None:
    model = SpecificationModel()
    resources = SpecResources(model, RendererRegistry())
    resolved = ResolvedSummary(model, resources)
    _open(model, FIXTURES / "mnist-robustness.vcl")
    assert resolved.invalid() == []

    resources.set_parameter("epsilon", "abc")
    resources.set_dataset("trainingLabels", FIXTURES / "missing.idx")
    resolved._update()
    assert resolved.invalid() == ["trainingLabels", "epsilon"]
    [problem] = resolved.problems("epsilon")
    assert "could not be parsed" in problem.problem

    # Vehicle reads fractions, which the GUI's own reading didn't.
    resources.set_parameter("epsilon", "1/255")
    resources.set_dataset("trainingLabels", None)
    resolved._update()
    assert resolved.invalid() == [] and resolved.problems("epsilon") == ()


def test_parameter_values_saved_as_numbers_are_read_as_text() -> None:
    from vehicle_gui.project.ResourceChoices import ResourceChoices

    choices = ResourceChoices.from_json({"parameters": {"epsilon": 0.1, "flag": True, "n": 3}})
    assert choices.parameters == {"epsilon": "0.1", "flag": "True", "n": "3"}
