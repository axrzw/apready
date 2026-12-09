"""Write data/ids.json from data_tables.py: the mod (C#) reads it, so ids live in one place.
Run from this folder: python export_ids.py"""
import json
from pathlib import Path

from data_tables import BASE, BLOCKS, item_table, location_table

out = {"game": "Persona 3 Reload", "base": BASE, "blocks": BLOCKS,
       "items": {n: {"id": BASE + v[0], "kind": v[1]} for n, v in item_table().items()},
       "locations": {n: {"id": BASE + v[0], "region": v[1]} for n, v in location_table().items()}}
Path(__file__).with_name("data").mkdir(exist_ok=True)
Path(__file__).with_name("data").joinpath("ids.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(len(out["items"]), "items,", len(out["locations"]), "locations")
