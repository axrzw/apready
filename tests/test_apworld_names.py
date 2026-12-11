"""An apworld's file name is its module name in Archipelago: "p3r-0.1.0.apworld" fails with
"No module named worlds.p3r-0" and the game is missing from the seed (Dec 2026, every own port was hit)."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_installed_apworld_names_are_importable():
    bad = []
    for f in sorted((ROOT / "recipes").glob("*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        for step in r.get("apworld", []) + r.get("install", []):
            if step.get("type") != "github_file" or "{custom_worlds}" not in str(step.get("to", "")):
                continue
            name = step.get("rename") or Path(step["path"]).name
            if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*\.apworld", name):
                bad.append(f"{f.stem}: {name}")
            if step.get("check") and not step["check"].endswith("/" + name):
                bad.append(f"{f.stem}: check {step['check']} is not the installed {name}")
    assert not bad, bad
