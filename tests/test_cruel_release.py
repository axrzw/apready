"""The CRUEL apworld and mod My Ready AP downloads (ports/cruel/release) match their source and the recipe points
at them."""
import importlib.util
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("cruel_build", ROOT / "ports/cruel/build_release.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def _same(path, files):
    assert path.exists(), "run python ports/cruel/build_release.py"
    with zipfile.ZipFile(path) as z:
        assert sorted(z.namelist()) == sorted(files), "rebuild it"
        for arc, src in files.items():
            assert z.read(arc) == src.read_bytes(), f"{arc} changed: bump the version and rebuild"


def test_release_matches_source():
    _same(build.world_name(), build.world_files())
    _same(build.mod_name(), build.mod_files())


def test_recipe_downloads_them():
    recipe = json.loads((ROOT / "recipes/cruel.json").read_text(encoding="utf-8"))
    paths = [s.get("path") for s in recipe["apworld"] + recipe["install"] if s.get("type") == "github_file"]
    assert paths == [f"ports/cruel/release/{build.world_name().name}", f"ports/cruel/release/{build.mod_name().name}"]
    assert "override.cfg" in build.mod_files() and "CruelAP/ap.gd" in build.mod_files()
