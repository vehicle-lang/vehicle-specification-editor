from pathlib import Path

from vehicle_gui.project.SpecProject import SpecProject
from vehicle_gui.project.VerifySettings import VerifySettings


def test_specs_with_the_same_name_get_different_folders(tmp_path: Path) -> None:
    first = SpecProject(tmp_path / "a" / "spec.vcl", root=tmp_path / "specs")
    second = SpecProject(tmp_path / "b" / "spec.vcl", root=tmp_path / "specs")
    assert first.directory != second.directory
    assert first.cache_dir != second.cache_dir


def test_the_same_spec_gets_the_same_folder(tmp_path: Path) -> None:
    spec = tmp_path / "spec.vcl"
    first = SpecProject(spec, root=tmp_path / "specs")
    second = SpecProject(tmp_path / "." / "spec.vcl", root=tmp_path / "specs")
    assert first.directory == second.directory


def test_cache_dir_is_created(tmp_path: Path) -> None:
    project = SpecProject(tmp_path / "spec.vcl", root=tmp_path / "specs")
    assert project.cache_dir.is_dir()


def test_default_settings_when_none_saved(tmp_path: Path) -> None:
    project = SpecProject(tmp_path / "spec.vcl", root=tmp_path / "specs")
    assert project.load_verify_settings() == VerifySettings()


def test_settings_are_saved_per_spec(tmp_path: Path) -> None:
    root = tmp_path / "specs"
    settings = VerifySettings(
        solver=Path("/usr/bin/Marabou"), timeout=120, solver_args=("--verbosity", "0")
    )
    SpecProject(tmp_path / "spec.vcl", root=root).save_verify_settings(settings)

    assert SpecProject(tmp_path / "spec.vcl", root=root).load_verify_settings() == settings
    assert SpecProject(tmp_path / "other.vcl", root=root).load_verify_settings() == VerifySettings()


def test_no_time_limit_round_trips(tmp_path: Path) -> None:
    project = SpecProject(tmp_path / "spec.vcl", root=tmp_path / "specs")
    project.save_verify_settings(VerifySettings(solver=Path("/bin/solver"), timeout=None))
    assert project.load_verify_settings().timeout is None


def test_copy_to_takes_settings_and_cache(tmp_path: Path) -> None:
    root = tmp_path / "specs"
    original = SpecProject(tmp_path / "spec.vcl", root=root)
    settings = VerifySettings(solver=Path("/bin/solver"), timeout=5)
    original.save_verify_settings(settings)
    (original.cache_dir / "property1.vcl-plan").write_text("plan")

    copy = original.copy_to(tmp_path / "copy.vcl")

    assert copy.load_verify_settings() == settings
    assert (copy.cache_dir / "property1.vcl-plan").read_text() == "plan"
    assert copy.directory != original.directory


def test_summary(tmp_path: Path) -> None:
    solver = tmp_path / "Marabou"
    solver.write_text("")
    assert VerifySettings().summary() == "Choose a solver"
    assert VerifySettings(solver=solver, timeout=120).summary() == "Marabou · 120 s limit"
    assert VerifySettings(solver=solver).summary() == "Marabou · no time limit"
    assert VerifySettings(solver=Path("/x/Marabou")).summary() == "Marabou isn't at /x any more: choose a solver"


def test_resource_choices_round_trip_alongside_verify_settings(tmp_path: Path) -> None:
    from vehicle_gui.project.ResourceChoices import ResourceChoices

    project = SpecProject(tmp_path / "spec.vcl", root=tmp_path / "specs")
    settings = VerifySettings(solver=Path("/bin/solver"), timeout=5)
    choices = ResourceChoices(
        networks={"acasXu": Path("/n/acasXu.onnx")},
        parameters={"epsilon": "0.0", "n": "2", "flag": "False"},
        renderers={"Image": "Grayscale Image"},
    )
    project.save_verify_settings(settings)
    project.save_resource_choices(choices)

    assert project.load_resource_choices() == choices
    assert project.load_verify_settings() == settings


def test_deleting_a_project_leaves_the_spec_alone(tmp_path: Path) -> None:
    spec = tmp_path / "spec.vcl"
    spec.write_text("")
    project = SpecProject(spec, root=tmp_path / "specs")
    project.cache_dir.mkdir(parents=True, exist_ok=True)
    project.delete()
    assert not project.directory.exists() and spec.is_file()
