"""Persona 3 Reload tables. The mod reads the same names and ids from data/ids.json (written by export_ids.py),
so ids are defined once, here.

Tartarus block floors are P3R's as best known before flag discovery (phase 2 checks them in the game)."""
BASE = 3_303_000_000

# block, first floor, last floor (the last floor holds the block's final guardian)
BLOCKS = [
    ("Thebel", 2, 22),
    ("Arqa", 23, 68),
    ("Yabbashah", 69, 118),
    ("Tziah", 119, 172),
    ("Harabah", 173, 226),
    ("Adamah", 227, 264),
]
TOP_FLOOR = BLOCKS[-1][2]

FULL_MOONS = ["Magician", "Priestess", "Empress & Emperor", "Hierophant", "Lovers", "Chariot & Justice",
              "Hermit", "Fortune & Strength", "Hanged Man"]

# social links that rank up through play (Fool, Death and Judgement rise with the story by themselves)
SOCIAL_LINKS = ["Magician", "Priestess", "Empress", "Emperor", "Hierophant", "Lovers", "Chariot", "Justice",
                "Hermit", "Fortune", "Strength", "Hanged Man", "Temperance", "Devil", "Tower", "Star", "Moon",
                "Sun", "Aeon"]

ARCANA = ["Fool", "Magician", "Priestess", "Empress", "Emperor", "Hierophant", "Lovers", "Chariot", "Justice",
          "Hermit", "Fortune", "Strength", "Hanged Man", "Death", "Temperance", "Devil", "Tower", "Star", "Moon",
          "Sun", "Judgement", "Aeon"]

PARTY = ["Yukari", "Junpei", "Akihiko", "Mitsuru", "Aigis", "Ken", "Koromaru", "Shinjiro"]

USEFUL = ["Random Skill Card", "Random Accessory", "Twilight Fragments x3", "Weapon Upgrade", "Armor Upgrade"]
FILLER = ["Yen x5000", "Yen x10000", "Medicine Bundle", "SP Bundle"]

# traps: the mini-game ones open a short game over the screen (Sonic Adventure 2 AP style), the rest hit the party
MINIGAME_TRAPS = ["Math Quiz Trap", "Arrow Sequence Trap", "Memory Trap", "Reaction Trap"]
PARTY_TRAPS = ["Fatigue Trap", "Fear Trap", "Yen Loss Trap"]
# added in 0.2.0 (at the end, so the ids above keep their numbers)
MORE_TRAPS = ["Heavy Yen Loss Trap", "Poison Trap", "Panic Trap", "Charm Trap", "HP Drain Trap", "SP Drain Trap",
              "Missing Member Trap"]
TRAPS = MINIGAME_TRAPS + PARTY_TRAPS + MORE_TRAPS
# what the P3RAP mod (0.2.0) can do: the battle ones wait for the next battle, Missing Member waits for Tartarus
WORKING_TRAPS = ["Yen Loss Trap", "Heavy Yen Loss Trap", "Fear Trap", "Poison Trap", "Panic Trap", "Charm Trap",
                 "HP Drain Trap", "SP Drain Trap", "Missing Member Trap"]


def block_of(floor: int) -> str:
    for name, first, last in BLOCKS:
        if first <= floor <= last:
            return name
    return BLOCKS[-1][0]


def item_table() -> dict:
    """name -> (offset, kind) with kind progression | useful | filler | trap"""
    names = ([(f"Tartarus Pass: {b[0]}", "progression") for b in BLOCKS[1:]]
             + [(f"Fusion: {a}", "useful") for a in ARCANA]
             + [(f"Party: {p}", "useful") for p in PARTY]
             + [(n, "useful") for n in USEFUL] + [(n, "filler") for n in FILLER] + [(n, "trap") for n in TRAPS])
    return {n: (i + 1, k) for i, (n, k) in enumerate(names)}


def location_table() -> dict:
    """name -> (offset, region). Every possible location; options pick which exist in a seed."""
    out, i = {}, 1000
    for m in FULL_MOONS:
        out[f"Full Moon: {m}"] = (i, "Story"); i += 1
    i = 2000
    for floor in range(2, TOP_FLOOR + 1):
        out[f"Tartarus: Reach {floor}F"] = (i + floor, block_of(floor))
    i = 3000
    for b, _, _ in BLOCKS:
        out[f"Tartarus: {b} Final Guardian"] = (i, b); i += 1
    i = 4000
    for s in SOCIAL_LINKS:
        for rank in range(2, 11):
            out[f"Social Link: {s} Rank {rank}"] = (i, "Social Links"); i += 1
    return out
