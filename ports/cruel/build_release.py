"""Builds what My Ready AP downloads for CRUEL: ports/cruel/release/cruel-<world version>.apworld and
CruelAP-<mod version>.zip (override.cfg + CruelAP/*.gd, extracted into the game folder).
Run after changing the world or the mod: python ports/cruel/build_release.py (tests/test_cruel_release.py checks it).
Never delete an old file there: an older recipe still downloads it."""
import json
import re
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "release"
STAMP = (2026, 1, 1, 0, 0, 0)


def world_files():
    root = HERE / "apworld"
    return {p.relative_to(root).as_posix(): p for p in sorted((root / "cruel").rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts}


def mod_files():
    root = HERE / "mod"
    return {p.relative_to(root).as_posix(): p for p in sorted(root.rglob("*"))
            if p.is_file() and p.suffix in (".gd", ".cfg")}


def world_name():
    v = json.loads((HERE / "apworld/cruel/archipelago.json").read_text())["world_version"]
    return OUT / f"cruel-{v}.apworld"


def mod_name():
    v = re.search(r'const VERSION := "([^"]+)"', (HERE / "mod/CruelAP/ap.gd").read_text()).group(1)
    return OUT / f"CruelAP-{v}.zip"


def _zip(path, files):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, src in files.items():
            info = zipfile.ZipInfo(arc, date_time=STAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, src.read_bytes())


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    _zip(world_name(), world_files())
    _zip(mod_name(), mod_files())
    print(world_name().name, mod_name().name)
