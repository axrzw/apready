"""The Isaac apworld My Ready AP downloads (ports/tboir/release) matches its source, and the recipe points at it."""
import importlib.util
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("tboir_build", ROOT / "ports/tboir/build_release.py")
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def test_release_matches_source():
    files = build.files()
    assert build.name().exists(), "run python ports/tboir/build_release.py"
    with zipfile.ZipFile(build.name()) as z:
        assert sorted(z.namelist()) == sorted(files), "rebuild it"
        for arc, src in files.items():
            assert z.read(arc) == src.read_bytes(), f"{arc} changed: bump MRAP and rebuild"


def test_recipe_downloads_it():
    recipe = json.loads((ROOT / "recipes/tboir.json").read_text(encoding="utf-8"))
    paths = [s.get("path") for s in recipe["apworld"] if s.get("type") == "github_file"]
    assert paths == [f"ports/tboir/release/{build.name().name}"]


def test_play_passes_room_game_folder_and_save_file():
    from app import recipes as rec
    r = rec.load_all()["tboir"]
    runs = [s for s in r["launch"] if s["type"] == "run"]
    assert [s["when"] for s in runs] == [{"save_slot": "1"}, {"save_slot": "2"}, {"save_slot": "3"}]
    for s in runs:
        a = s["args"]
        assert a[:2] == ["Isaac Client", "--"] and a[a.index("--save-slot") + 1] == s["when"]["save_slot"]
        assert {"--connect", "--name", "--game-dir"} <= set(a)
    for opt in ("save_slot", "mrap_goal"):
        assert next(o for o in r["options"] if o["key"] == opt)["app_only"]
