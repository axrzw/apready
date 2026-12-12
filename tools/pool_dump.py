"""Runs INSIDE an Archipelago checkout (cwd): generate the YAMLs in argv[1] without output and write what landed
in player 1's world, by classification, to argv[2]. Used by tools/item_pools.py (CI only)."""
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.getcwd())
yamls, out = sys.argv[1], sys.argv[2]
sys.argv = ["Generate.py", "--player_files_path", yamls, "--outputpath", yamls, "--skip_output"]
import Utils  # noqa: E402

Utils.init_logging("Generate", loglevel="warning")
import Generate  # noqa: E402
import Main  # noqa: E402
from BaseClasses import ItemClassification as IC  # noqa: E402

args, seed = Generate.main()
mw = Main.main(args, seed)
kinds = {"progression": Counter(), "useful": Counter(), "trap": Counter(), "filler": Counter()}
locations = 0
for loc in mw.get_locations(1):
    if loc.address is None or loc.item is None:  # events
        continue
    locations += 1
    it = loc.item
    if it.player != 1 or it.code is None:
        continue
    c = it.classification
    kind = "progression" if c & IC.progression else "trap" if c & IC.trap else "useful" if c & IC.useful else "filler"
    kinds[kind][it.name] += 1
start = Counter(i.name for i in mw.precollected_items[1])
json.dump({"ok": True, "locations": locations, "start": sorted(start.items()),
           **{k: sorted(v.items(), key=lambda x: (-x[1], x[0])) for k, v in kinds.items()}},
          open(out, "w", encoding="utf-8"), ensure_ascii=False)
