"""CRUEL (James Dornan, Steam 2689470) for Archipelago, made by My Ready AP.

The building is locked: floors 1-3 are open, every floor above needs one more Floor Key (floor N needs N-3).
Checks: reaching floors, taking a perk in each break room, and lifetime stats (combo, kills, headshots, window
kills, gambling wins, feeding the dog, perks in one run). Goal: escape the building (finish floor 10).
The game side is a GDScript mod loaded by Godot's override.cfg (ports/cruel/mod), with its own Archipelago
client inside the game: it reads everything it needs from slot_data."""
from BaseClasses import Item, ItemClassification as IC, Location, Region, Tutorial
from worlds.AutoWorld import WebWorld, World

from .data import GAME, ITEM_IDS, ITEMS, KEYS_TOTAL, LOCATION_IDS, LOCATIONS, STARTING_CANS
from .options import CruelOptions

KIND = {"progression": IC.progression, "useful": IC.useful, "filler": IC.filler, "trap": IC.trap}


class CruelItem(Item):
    game = GAME


class CruelLocation(Location):
    game = GAME


class CruelWeb(WebWorld):
    tutorials = [Tutorial("Setup", "CRUEL with Archipelago (CruelAP mod)", "English",
                          "setup_en.md", "setup/en", ["My Ready AP"])]


class CruelWorld(World):
    """CRUEL: a roguelite boomer shooter in a burning building. Floors above your Floor Keys stay sealed."""
    game = GAME
    web = CruelWeb()
    options_dataclass = CruelOptions
    options: CruelOptions
    item_name_to_id = ITEM_IDS
    location_name_to_id = LOCATION_IDS
    location_name_groups = {
        "Floors": {n for n, v in LOCATIONS.items() if v[1] == "floor"},
        "Break Rooms": {n for n, v in LOCATIONS.items() if v[1] == "perk"},
        "Stats": {n for n, v in LOCATIONS.items() if v[1] not in ("floor", "perk")},
    }

    def create_item(self, name: str) -> CruelItem:
        return CruelItem(name, KIND[ITEMS[name][2]], ITEM_IDS[name], self.player)

    def create_regions(self):
        menu = Region("Menu", self.player, self.multiworld)
        self.multiworld.regions.append(menu)
        by_keys = {}
        for keys in range(KEYS_TOTAL + 1):
            r = Region(f"Building ({keys} keys)", self.player, self.multiworld)
            self.multiworld.regions.append(r)
            by_keys[keys] = r
            src = menu if keys == 0 else by_keys[keys - 1]
            src.connect(r, f"Floor Keys {keys}", lambda state, k=keys: state.has("Floor Key", self.player, k))
        for name, (lid, _kind, _n, keys) in LOCATIONS.items():
            r = by_keys[keys]
            r.locations.append(CruelLocation(self.player, name, lid, r))
        top = by_keys[KEYS_TOTAL]
        ev = CruelLocation(self.player, "Escape the Building", None, top)
        ev.place_locked_item(CruelItem("Escaped", IC.progression, None, self.player))
        top.locations.append(ev)

    def create_items(self):
        pool = [self.create_item("Floor Key") for _ in range(KEYS_TOTAL)]
        pool += [self.create_item("Starting Can") for _ in range(STARTING_CANS)]
        while len(pool) < len(LOCATIONS):
            pool.append(self.create_item(self.get_filler_item_name()))
        self.multiworld.itempool += pool

    def get_filler_item_name(self) -> str:
        traps = sorted(self.options.enabled_traps.value)
        if traps and self.random.randint(1, 100) <= self.options.trap_percentage.value:
            return self.random.choice(traps)
        return "Can of Soda" if self.random.randint(1, 100) <= 60 else "Full Heal"

    def set_rules(self):
        self.multiworld.completion_condition[self.player] = lambda state: state.has("Escaped", self.player)

    def fill_slot_data(self):
        return {
            "version": 1,
            "keys_total": KEYS_TOTAL,
            "death_link": bool(self.options.death_link.value),
            "death_link_mode": self.options.death_link_mode.current_key,
            "locations": [[lid, kind, n] for (lid, kind, n, _k) in LOCATIONS.values()],
            "items": {str(v[0]): v[1] for v in ITEMS.values()},
        }
