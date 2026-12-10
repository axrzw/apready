"""Geometry Dash (official levels) for Archipelago, made by My Ready AP for GD 2.2091 + Geode 6.

Checks: beating each of the 22 official levels, and each of its 3 secret coins. Shuffled: one Unlock per level
and the gamemodes (Ship is given at the start). The game side is the MRAP Geode mod (ports/geometrydash/mod):
it locks levels you can't play yet and writes what you beat; the "Geometry Dash MRAP Client" (client.py) talks
to the room. They share small text files (bridge.py)."""
from BaseClasses import Item, ItemClassification as IC, Location, Region, Tutorial
from worlds.AutoWorld import WebWorld, World

from .data import (EASY_LEVELS, FILLER, GAME, ITEM_IDS, ITEMS, LEVELS, LOCATION_IDS, LOCATIONS, MODES, START_MODE,
                   TRAPS, coin_location, level_modes, mode_item, unlock_item)
from .options import GDOptions

try:  # the game's client, started from the Archipelago Launcher
    from worlds.LauncherComponents import Component, Type, components

    def launch_client(*args):
        from .client import launch
        try:
            from worlds.LauncherComponents import launch as launch_component
        except ImportError:  # Archipelago before 0.6.2
            from worlds.LauncherComponents import launch_subprocess as launch_component
        launch_component(launch, name="Geometry Dash MRAP Client", args=args)

    components.append(Component("Geometry Dash MRAP Client", func=launch_client, component_type=Type.CLIENT,
                                game_name=GAME, supports_uri=True))
except ImportError:
    pass

KIND = {"progression": IC.progression, "filler": IC.filler, "trap": IC.trap}


class GDItem(Item):
    game = GAME


class GDLocation(Location):
    game = GAME


class GDWeb(WebWorld):
    tutorials = [Tutorial("Setup", "Geometry Dash with Archipelago (Geode mod)", "English",
                          "setup_en.md", "setup/en", ["My Ready AP"])]


class GDWorld(World):
    """Geometry Dash: beat the official levels and collect their secret coins, while the unlocks and
    gamemodes you need arrive from the multiworld."""
    game = GAME
    web = GDWeb()
    options_dataclass = GDOptions
    options: GDOptions
    item_name_to_id = ITEM_IDS
    location_name_to_id = LOCATION_IDS
    item_name_groups = {"Gamemodes": {mode_item(m) for m in MODES}, "Unlocks": {unlock_item(i) for i in LEVELS}}
    location_name_groups = {"Levels": set(LEVELS.values()),
                            "Coins": {n for n, v in LOCATIONS.items() if v[2]}}

    def generate_early(self):
        self.start_levels = sorted(self.random.sample(EASY_LEVELS, self.options.start_levels.value))
        self.multiworld.push_precollected(self.create_item(mode_item(START_MODE)))

    def create_item(self, name: str) -> GDItem:
        return GDItem(name, KIND[ITEMS[name][1]], ITEM_IDS[name], self.player)

    def chosen_locations(self) -> list:
        return list(LOCATIONS)

    def create_regions(self):
        menu = Region("Menu", self.player, self.multiworld)
        self.multiworld.regions.append(menu)
        regions = {}
        for idx, name in LEVELS.items():
            r = Region(name, self.player, self.multiworld)
            regions[idx] = r
            self.multiworld.regions.append(r)
            menu.connect(r, f"Play {name}", lambda state, i=idx: self.can_play(state, i))
            ev = GDLocation(self.player, f"{name} Beaten", None, r)
            ev.place_locked_item(GDItem("Level Beaten", IC.progression, None, self.player))
            r.locations.append(ev)
        for loc in self.chosen_locations():
            r = regions[LOCATIONS[loc][1]]
            r.locations.append(GDLocation(self.player, loc, LOCATION_IDS[loc], r))

    def can_play(self, state, idx: int) -> bool:
        if idx not in self.start_levels and not state.has(unlock_item(idx), self.player):
            return False
        return state.has_all([mode_item(m) for m in level_modes(idx)], self.player)

    def create_items(self):
        must = [mode_item(m) for m in MODES if m != START_MODE]
        unlocks = [unlock_item(i) for i in LEVELS if i not in self.start_levels]
        pool = [self.create_item(n) for n in must + unlocks]
        while len(pool) < len(self.chosen_locations()):
            pool.append(self.create_item(self.get_filler_item_name()))
        self.multiworld.itempool += pool

    def get_filler_item_name(self) -> str:
        traps = sorted(self.options.enabled_traps.value)
        if traps and self.random.randint(1, 100) <= self.options.trap_percentage.value:
            return self.random.choice(traps)
        return FILLER

    def set_rules(self):
        goal = self.options.goal_levels.value
        self.multiworld.completion_condition[self.player] = lambda state: state.has("Level Beaten", self.player, goal)

    def fill_slot_data(self):
        o = self.options
        return {"version": 1, "goal_levels": o.goal_levels.value, "start_levels": self.start_levels,
                "coin_checks": True, "death_link": bool(o.death_link.value),
                "death_link_amnesty": o.death_link_amnesty.value}
