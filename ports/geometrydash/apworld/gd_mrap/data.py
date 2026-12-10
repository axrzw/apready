"""The id tables both halves use: the 22 official levels, the gamemodes each one needs, items and locations.
Gamemodes are cumulative by level (a level needs every gamemode the levels before it introduced): that is a
superset of the portals each level really has, so logic never asks for less than the level uses."""

GAME = "Geometry Dash MRAP"
BASE = 7_150_000

LEVEL_NAMES = [
    "Stereo Madness", "Back On Track", "Polargeist", "Dry Out", "Base After Base", "Can't Let Go", "Jumper",
    "Time Machine", "Cycles", "xStep", "Clutterfunk", "Theory of Everything", "Electroman Adventures", "Clubstep",
    "Electrodynamix", "Hexagon Force", "Blast Processing", "Theory of Everything 2", "Geometrical Dominator",
    "Deadlocked", "Fingerdash", "Dash",
]
LEVELS = {i + 1: n for i, n in enumerate(LEVEL_NAMES)}          # GD's own level ID = idx (1..22)

# gamemode -> the first level that uses it
MODES = {"Ship": 1, "Ball": 9, "UFO": 12, "Wave": 17, "Robot": 19, "Spider": 21, "Swing": 22}
START_MODE = "Ship"                                               # levels 1-8 need it: given at the start
EASY_LEVELS = [i for i in LEVELS if i < MODES["Ball"]]           # Ship only: where a seed can start


def level_modes(idx: int) -> list:
    return [m for m, first in MODES.items() if first <= idx]


def mode_item(mode: str) -> str:
    return f"{mode} Gamemode"


def unlock_item(idx: int) -> str:
    return f"{LEVELS[idx]} Unlock"


def coin_location(idx: int, n: int) -> str:
    return f"{LEVELS[idx]} Coin {n}"


FILLER = "Mana Orbs"
TRAPS = {"No Practice Trap": "Your next level: no practice mode."}

ITEMS = {}                                                        # name -> (offset, kind)
for i, m in enumerate(MODES):
    ITEMS[mode_item(m)] = (1 + i, "progression")
for idx in LEVELS:
    ITEMS[unlock_item(idx)] = (100 + idx, "progression")
ITEMS[FILLER] = (200, "filler")
for i, t in enumerate(TRAPS):
    ITEMS[t] = (300 + i, "trap")

LOCATIONS = {}                                                    # name -> (offset, level idx, coin n or 0)
for idx, name in LEVELS.items():
    LOCATIONS[name] = (1000 + idx * 10, idx, 0)
    for n in (1, 2, 3):
        LOCATIONS[coin_location(idx, n)] = (1000 + idx * 10 + n, idx, n)

ITEM_IDS = {n: BASE + v[0] for n, v in ITEMS.items()}
LOCATION_IDS = {n: BASE + v[0] for n, v in LOCATIONS.items()}
