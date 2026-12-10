"""Builds release/tboir-<world_version>-mrap<N>.apworld from apworld/tboir (what My Ready AP downloads).
Run after any change: python ports/tboir/build_release.py  (tests/test_tboir_release.py checks it). Bump MRAP for
every change, and never delete an old file there: an app with an older recipe still downloads it."""
import json
import zipfile
from pathlib import Path

MRAP = 1
HERE = Path(__file__).resolve().parent
OUT = HERE / "release"


def files():
    root = HERE / "apworld"
    return {p.relative_to(root).as_posix(): p for p in sorted((root / "tboir").rglob("*"))
            if p.is_file() and "__pycache__" not in p.parts}


def name() -> Path:
    v = json.loads((HERE / "apworld/tboir/archipelago.json").read_text())["world_version"]
    return OUT / f"tboir-{v}-mrap{MRAP}.apworld"


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    with zipfile.ZipFile(name(), "w", zipfile.ZIP_DEFLATED) as z:
        for arc, src in files().items():
            info = zipfile.ZipInfo(arc, date_time=(2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, src.read_bytes())
    print(name().name)
