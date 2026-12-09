from pathlib import Path

from vehicle_gui.verification.property_source import property_source

FIXTURES = Path(__file__).parent / "fixtures"


def test_joins_the_lines_of_a_definition() -> None:
    text = (FIXTURES / "acasXu.vcl").read_text()
    assert property_source(text, "property3", 172) == (
        "forall x . validInput x and directlyAhead x and movingTowards x => not (minimalScore clearOfConflict x)"
    )


def test_reads_a_definition_on_one_line() -> None:
    text = (FIXTURES / "mnist-robustness.vcl").read_text()
    assert property_source(text, "robust", 92) == "foreach i . robustAround (trainingImages ! i) (trainingLabels ! i)"


def test_skips_names_that_only_start_the_same() -> None:
    text = "p : Bool\npx = True\np = False\n"
    assert property_source(text, "p", 1) == "False"


def test_none_without_a_definition() -> None:
    assert property_source("p : Bool\n", "p", 1) is None
