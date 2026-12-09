from pathlib import Path

from vehicle_gui.project.RecentSpecs import RecentSpecs


def test_newest_first_without_duplicates(tmp_path: Path) -> None:
    a, b = tmp_path / "a.vcl", tmp_path / "b.vcl"
    a.write_text(""); b.write_text("")
    recent = RecentSpecs(tmp_path / "recent.json")
    recent.add(a); recent.add(b); recent.add(a)
    assert recent.paths() == [a, b]


def test_missing_files_are_left_out(tmp_path: Path) -> None:
    recent = RecentSpecs(tmp_path / "recent.json")
    recent.add(tmp_path / "gone.vcl")
    assert recent.paths() == []


def test_a_removed_spec_leaves_the_list(tmp_path: Path) -> None:
    recent = RecentSpecs(tmp_path / "recent.json")
    a, b = tmp_path / "a.vcl", tmp_path / "b.vcl"
    for path in (a, b):
        path.write_text("")
        recent.add(path)
    recent.remove(b)
    assert recent.paths() == [a.resolve()]
