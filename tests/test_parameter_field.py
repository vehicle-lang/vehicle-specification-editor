import pytest

from vehicle_gui.specification.ParameterField import parse_parameter


@pytest.mark.parametrize(
    "text, type_text, expected",
    [
        ("0.1", "Real", 0.1),
        ("0", "Real", 0.0),
        ("false", "Bool", False),
        ("True", "Bool", True),
        ("0", "Nat", 0),
        ("-3", "Int", -3),
        ("9", "Index 10", 9),
    ],
)
def test_reads_values(text: str, type_text: str, expected: object) -> None:
    value = parse_parameter(text, type_text)
    assert value == expected and type(value) is type(expected)


@pytest.mark.parametrize(
    "text, type_text",
    [("abc", "Real"), ("yes", "Bool"), ("-1", "Nat"), ("1.5", "Nat"), ("10", "Index 10"), ("1", "Vector Real 3")],
)
def test_rejects_values(text: str, type_text: str) -> None:
    with pytest.raises(ValueError):
        parse_parameter(text, type_text)
