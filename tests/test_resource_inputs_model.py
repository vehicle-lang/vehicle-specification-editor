from pathlib import Path

from vehicle_gui.specification.ResourceInputsModel import ResourceInputsModel


def test_instances_do_not_share_resources() -> None:
    first = ResourceInputsModel()
    first.networks["acasXu"] = Path("a.onnx")
    first.parameters["epsilon"] = 0.1

    second = ResourceInputsModel()
    assert second.networks == {}
    assert second.parameters == {}
