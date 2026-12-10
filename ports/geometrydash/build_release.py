"""Builds the apworld My Ready AP downloads for Geometry Dash: ports/geometrydash/release/gd_mrap-<version>.apworld.
The mod (.geode) is built on Windows by CI (gd-port.yml, artifact gd-mod) and copied into release/ as
myreadyap.archipelago-<mod version>.geode. Run after changing the world: python ports/geometrydash/build_release.py
(tests/test_gd_release.py checks it). Never delete an old file there: an older recipe still downloads it."""
import json
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "release"


def files():
    root = HERE / "apworld"
    return {p.relative_to(root).as_posix(): p for p in sorted((root / "gd_mrap").rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts}


def name():
    v = json.loads((HERE / "apworld/gd_mrap/archipelago.json").read_text())["world_version"]
    return OUT / f"gd_mrap-{v}.apworld"


def mod_name():
    v = json.loads((HERE / "mod/mod.json").read_text())["version"].lstrip("v")
    return OUT / f"myreadyap.archipelago-{v}.geode"


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    with zipfile.ZipFile(name(), "w", zipfile.ZIP_DEFLATED) as z:
        for arc, src in files().items():
            info = zipfile.ZipInfo(arc, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, src.read_bytes())
    print(name().name)
