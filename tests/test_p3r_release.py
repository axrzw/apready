"""The Persona 3 Reload files My Ready AP downloads (ports/persona3reload/release) match their sources."""
import importlib.util
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("p3r_build", ROOT / "ports/persona3reload/build_release.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def _same(zip_path: Path, files: dict):
    assert zip_path.exists(), f"run python ports/persona3reload/build_release.py ({zip_path.name} missing)"
    with zipfile.ZipFile(zip_path) as z:
        assert sorted(z.namelist()) == sorted(files), f"{zip_path.name}: rebuild it"
        for arc, src in files.items():
            assert z.read(arc) == src.read_bytes(), f"{zip_path.name}: {arc} changed, rebuild it"


def test_release_matches_sources():
    apworld, mod = build.names()
    _same(apworld, build.world_files())
    _same(mod, build.mod_files())


def test_recipe_downloads_the_current_release():
    recipe = json.loads((ROOT / "recipes/p3r.json").read_text(encoding="utf-8"))
    apworld, mod = build.names()
    paths = [s.get("path") for s in recipe["apworld"] + recipe["install"] if s.get("type") == "github_file"]
    assert f"ports/persona3reload/release/{apworld.name}" in paths
    assert f"ports/persona3reload/release/{mod.name}" in paths
