"""The osu! apworld My Ready AP downloads (ports/osu/release) matches its source, and the recipe points at it."""
import importlib.util
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("osu_build", ROOT / "ports/osu/build_release.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def test_release_matches_source():
    files = build.files()
    assert build.name().exists(), "run python ports/osu/build_release.py"
    with zipfile.ZipFile(build.name()) as z:
        assert sorted(z.namelist()) == sorted(files), "rebuild it"
        for arc, src in files.items():
            assert z.read(arc) == src.read_bytes(), f"{arc} changed: bump MRAP and rebuild"


def test_recipe_downloads_it():
    recipe = json.loads((ROOT / "recipes/osu.json").read_text(encoding="utf-8"))
    paths = [s.get("path") for s in recipe["apworld"] if s.get("type") == "github_file"]
    assert paths == [f"ports/osu/release/{build.name().name}"]
