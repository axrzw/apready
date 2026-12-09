"""Persona 3 Reload for Archipelago (draft, made with My Ready AP's archipelago-port skill).

Checks: Full Moon bosses, Tartarus floors reached and each block's final guardian, Social Link ranks.
Shuffled: Tartarus passes (each block above Thebel), fusion per arcana, party members, helpers, filler, traps
(mini-game traps included). The game side is the P3RAP mod (UE4SS Lua, ports/persona3reload/mod) plus the "Persona 3 Reload Client" in
client.py; they share text files (bridge.py)."""
from BaseClasses import Item, ItemClassification as IC, Location, Region, Tutorial
from worlds.AutoWorld import WebWorld, World

from .data_tables import (ARCANA, BASE, BLOCKS, FILLER, FULL_MOONS, PARTY, SOCIAL_LINKS, TOP_FLOOR, USEFUL,
                          block_of, item_table, location_table)
from .options import P3ROptions

try:  # the game's client, started from the Archipelago Launcher
    from worlds.LauncherComponents import Component, Type, components

    def launch_client(*args):
        from .client import launch
        try:
            from worlds.LauncherComponents import launch as launch_component
        except ImportError:  # Archipelago before 0.6.2
            from worlds.LauncherComponents import launch_subprocess as launch_component
        launch_component(launch, name="Persona 3 Reload Client", args=args)

    components.append(Component("Persona 3 Reload Client", func=launch_client, component_type=Type.CLIENT,
                                game_name="Persona 3 Reload", supports_uri=True))
except ImportError:
    pass

GAME = "Persona 3 Reload"
ITEMS = item_table()
LOCATIONS = location_table()
KIND = {"progression": IC.progression, "useful": IC.useful, "filler": IC.filler, "trap": IC.trap}


class P3RItem(Item):
    game = GAME


class P3RLocation(Location):
    game = GAME


class P3RWeb(WebWorld):
    tutorials = [Tutorial("Setup", "Persona 3 Reload with Archipelago (Reloaded-II mod)", "English",
                          "setup_en.md", "setup/en", ["My Ready AP"])]


class P3RWorld(World):
    """Persona 3 Reload: climb Tartarus, beat the Full Moon shadows and rank up Social Links while
    your passes, fusions and party arrive from the multiworld."""
    game = GAME
    web = P3RWeb()
    options_dataclass = P3ROptions
    options: P3ROptions
    item_name_to_id = {n: BASE + v[0] for n, v in ITEMS.items()}
    location_name_to_id = {n: BASE + v[0] for n, v in LOCATIONS.items()}
    item_name_groups = {"Passes": {n for n in ITEMS if n.startswith("Tartarus Pass")},
                        "Fusion": {n for n in ITEMS if n.startswith("Fusion")},
                        "Party": {n for n in ITEMS if n.startswith("Party")},
                        "Traps": {n for n, v in ITEMS.items() if v[1] == "trap"}}
    location_name_groups = {"Full Moons": {n for n in LOCATIONS if n.startswith("Full Moon")},
                            "Tartarus": {n for n in LOCATIONS if n.startswith("Tartarus")},
                            "Social Links": {n for n in LOCATIONS if n.startswith("Social Link")}}

    # -- which locations and passes this seed has
    def top_floor(self) -> int:
        return TOP_FLOOR if self.options.goal == "nyx" else self.options.tartarus_top_floor.value

    def blocks_in_play(self) -> list:
        return [b for b in BLOCKS if b[1] <= self.top_floor()]

    def chosen_locations(self) -> list:
        top, step = self.top_floor(), self.options.tartarus_floor_step.value
        out = []
        if self.options.full_moon_checks or self.options.goal == "full_moons":
            out += [f"Full Moon: {m}" for m in FULL_MOONS]
        if step:
            out += [f"Tartarus: Reach {f}F" for f in range(step, top + 1, step) if f >= 2]
        out += [f"Tartarus: {b} Final Guardian" for b, _, last in BLOCKS if last <= top]
        ranks = {0: [], 1: [4, 7, 10], 2: list(range(2, 11))}[self.options.social_link_checks.value]
        out += [f"Social Link: {s} Rank {r}" for s in SOCIAL_LINKS for r in ranks]
        return out

    def generate_early(self):
        arcana = list(ARCANA)
        self.random.shuffle(arcana)
        n = self.options.starting_fusion_arcana.value
        self.start_arcana = sorted(arcana[:n])
        for a in self.start_arcana:
            self.multiworld.push_precollected(self.create_item(f"Fusion: {a}"))

    def create_item(self, name: str) -> P3RItem:
        return P3RItem(name, KIND[ITEMS[name][1]], self.item_name_to_id[name], self.player)

    def create_regions(self):
        names = ["Menu", "Story", "Social Links"] + [b[0] for b in self.blocks_in_play()]
        regions = {n: Region(n, self.player, self.multiworld) for n in names}
        for loc in self.chosen_locations():
            region = regions[LOCATIONS[loc][1]]
            region.locations.append(P3RLocation(self.player, loc, self.location_name_to_id[loc], region))
        menu = regions["Menu"]
        menu.connect(regions["Story"])
        menu.connect(regions["Social Links"])
        menu.connect(regions["Thebel"])
        blocks = self.blocks_in_play()
        for (prev, _, _), (nxt, _, _) in zip(blocks, blocks[1:]):
            regions[prev].connect(regions[nxt], f"{prev} -> {nxt}",
                                  lambda state, b=nxt: state.has(f"Tartarus Pass: {b}", self.player))
        self.multiworld.regions += regions.values()
        # the goal: an event the mod reports when it happens
        goal = self.options.goal.value
        where = regions["Story"] if goal == 0 else regions[blocks[-1][0]]
        ev = P3RLocation(self.player, "Goal", None, where)
        ev.place_locked_item(P3RItem("Victory", IC.progression, None, self.player))
        where.locations.append(ev)

    def create_items(self):
        n_locs = len(self.chosen_locations())
        must = [f"Tartarus Pass: {b[0]}" for b in self.blocks_in_play()[1:]]
        nice = [f"Fusion: {a}" for a in ARCANA if a not in self.start_arcana]
        if self.options.party_locks:
            nice += [f"Party: {p}" for p in PARTY]
        room = n_locs - len(must)
        self.random.shuffle(nice)
        for extra in nice[room:]:  # a tiny seed: what doesn't fit is given at the start
            self.multiworld.push_precollected(self.create_item(extra))
        pool = [self.create_item(n) for n in must + nice[:room]]
        while len(pool) < n_locs:
            pool.append(self.create_item(self.get_filler_item_name()))
        self.multiworld.itempool += pool

    def get_filler_item_name(self) -> str:
        traps = sorted(self.options.enabled_traps.value)
        if traps and self.random.randint(1, 100) <= self.options.trap_percentage.value:
            return self.random.choice(traps)
        return self.random.choice(FILLER)  # USEFUL items come back when the mod can give them

    def set_rules(self):
        self.multiworld.completion_condition[self.player] = lambda state: state.has("Victory", self.player)

    def fill_slot_data(self):
        o = self.options
        return {"version": 1, "goal": o.goal.current_key, "full_moon_count": o.full_moon_count.value,
                "full_moon_checks": bool(o.full_moon_checks.value) or o.goal.current_key == "full_moons",
                "tartarus_top_floor": self.top_floor(), "tartarus_floor_step": o.tartarus_floor_step.value,
                "social_link_checks": o.social_link_checks.current_key, "party_locks": bool(o.party_locks.value),
                "check_markers": bool(o.check_markers.value), "start_arcana": self.start_arcana,
                "blocks": [list(b) for b in BLOCKS],
                "death_link": bool(o.death_link.value), "death_link_mode": o.death_link_mode.current_key,
                "death_link_damage": o.death_link_damage.value, "death_link_amnesty": o.death_link_amnesty.value}
