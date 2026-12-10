"""The Geometry Dash apworld and mod My Ready AP downloads (ports/geometrydash/release) match their source and
the recipe points at them."""
import importlib.util
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("gd_build", ROOT / "ports/geometrydash/build_release.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def test_release_matches_source():
    files = build.files()
    assert build.name().exists(), "run python ports/geometrydash/build_release.py"
    with zipfile.ZipFile(build.name()) as z:
        assert sorted(z.namelist()) == sorted(files), "rebuild it"
        for arc, src in files.items():
            assert z.read(arc) == src.read_bytes(), f"{arc} changed: bump world_version and rebuild"


def test_recipe_downloads_them():
    recipe = json.loads((ROOT / "recipes/gd.json").read_text(encoding="utf-8"))
    paths = [s.get("path") for s in recipe["apworld"] + recipe["install"] if s.get("type") == "github_file"]
    assert paths == [f"ports/geometrydash/release/{build.name().name}",
                     f"ports/geometrydash/release/{build.mod_name().name}"]
    assert build.mod_name().exists(), "copy the .geode from the gd-port CI artifact into release/"
