"""Builds what My Ready AP downloads for Persona 3 Reload into ports/persona3reload/release/:
p3r-<world_version>.apworld (the world + its client) and P3RAP-<mod version>.zip (the UE4SS mod).
Run after changing either: python ports/persona3reload/build_release.py  (tests/test_p3r_release.py checks it).
Never delete an old file there: an app with an older recipe still downloads it."""
import json
import re
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "release"


def world_files():
    root = HERE / "apworld"
    return {f"p3r/{p.relative_to(root / 'p3r').as_posix()}": p for p in sorted((root / "p3r").rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts}


def mod_files():
    root = HERE / "mod"
    return {p.relative_to(root).as_posix(): p for p in sorted((root / "P3RAP").rglob("*")) if p.is_file()}


def versions():
    world = json.loads((HERE / "apworld/p3r/archipelago.json").read_text())["world_version"]
    mod = re.search(r'VERSION = "([^"]+)"', (HERE / "mod/P3RAP/Scripts/main.lua").read_text()).group(1)
    return world, mod


def names():
    world, mod = versions()
    return OUT / f"p3r-{world}.apworld", OUT / f"P3RAP-{mod}.zip"


def write(dest: Path, files: dict):
    dest.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, src in files.items():
            info = zipfile.ZipInfo(arc, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, src.read_bytes())


if __name__ == "__main__":
    apworld, mod = names()
    write(apworld, world_files())
    write(mod, mod_files())
    print(apworld.name, mod.name)
