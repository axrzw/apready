"""The rules between the game mod (P3RAP, UE4SS Lua) and the client, without any network or Archipelago import,
so they can be tested anywhere. The mod writes ap_state.txt / ap_events.txt; the client writes ap_inbox.txt."""
from .data_tables import BASE, BLOCKS, block_of, item_table, location_table

BRIDGE = 1  # the file format; the mod writes bridge=<n> in ap_state.txt
ITEMS = item_table()
LOCATIONS = location_table()
ITEM_NAMES = {BASE + v[0]: n for n, v in ITEMS.items()}

# what the mod does in the game for each item (anything else is kept by the client: passes are checked here)
ACTIONS = {
    "Yen x5000": ("money", 5000),
    "Yen x10000": ("money", 10000),
    "Medicine Bundle": ("heal", 0),
    "SP Bundle": ("heal", 0),
    "Yen Loss Trap": ("yenloss", 10),
    "Heavy Yen Loss Trap": ("yenloss", 25),
    # battle traps: the mod keeps them until the next battle starts (value = the game's bad status number)
    "Fear Trap": ("status", 4),
    "Poison Trap": ("status", 8),
    "Panic Trap": ("status", 3),
    "Charm Trap": ("status", 1),
    "HP Drain Trap": ("hpdrain", 40),   # the party loses 40% of max HP, never below 1
    "SP Drain Trap": ("spdrain", 50),   # the party loses half its SP
    "Missing Member Trap": ("partyout", 5),  # a random teammate leaves for 5 minutes (only in Tartarus)
}


def parse_state(text: str) -> dict:
    """ap_state.txt -> dict, or {} while the mod is half-way through writing it (no end=1 yet)."""
    out = {}
    for line in text.splitlines():
        k, _, v = line.partition("=")
        if k:
            out[k.strip()] = v.strip()
    if out.get("end") != "1":
        return {}
    for k in ("bridge", "loaded", "floor", "major", "minor", "money", "time"):
        try:
            out[k] = int(out[k])
        except (KeyError, ValueError):
            pass
    return out


def block_open(floor: int, passes: set) -> bool:
    """The apworld's logic: a block needs its own pass and every pass below it."""
    b = block_of(floor)
    names = [n for n, _, _ in BLOCKS]
    return all(f"Tartarus Pass: {n}" in passes for n in names[1:names.index(b) + 1])


def reached_locations(max_floor: int, slot_data: dict, passes: set) -> list:
    """Names of the floor and guardian checks done at this highest floor. Floors in a block whose pass hasn't
    arrived don't count yet: they are sent the moment the pass arrives (the game can't stop the climb)."""
    top, step = slot_data.get("tartarus_top_floor", 0), slot_data.get("tartarus_floor_step", 0)
    out = []
    if step:
        out += [f"Tartarus: Reach {f}F" for f in range(step, min(top, max_floor) + 1, step)
                if f >= 2 and block_open(f, passes)]
    for name, _, last in BLOCKS:
        if last <= top and max_floor >= last and block_open(last, passes):
            out.append(f"Tartarus: {name} Final Guardian")
    return out


def goal_done(max_floor: int, slot_data: dict, passes: set) -> bool:
    if slot_data.get("goal") != "tartarus_floor":
        return False
    top = slot_data.get("tartarus_top_floor", 0)
    return max_floor >= top and block_open(top, passes)


def supported(slot_data: dict) -> list:
    """What this seed asks for that the mod can't do yet (shown to the player in the client)."""
    out = []
    if slot_data.get("goal") != "tartarus_floor":
        out.append(f"goal {slot_data.get('goal')}: only tartarus_floor can be detected for now")
    if slot_data.get("full_moon_checks"):
        out.append("Full Moon checks are not detected yet")
    if slot_data.get("social_link_checks", "off") != "off":
        out.append("Social Link checks are not detected yet")
    return out


def inbox_text(seed: str, items: list) -> str:
    """items = received item ids in order (index 0 first). Line n = item n (1-based)."""
    lines = [f"seed {seed}"]
    for n, item_id in enumerate(items, 1):
        name = ITEM_NAMES.get(item_id, f"Item {item_id}")
        action, value = ACTIONS.get(name, ("keep", 0))
        lines.append(f"{n} {action} {value} {name}")
    return "\n".join(lines) + "\n"


def new_events(text: str, seen: int) -> tuple:
    """ap_events.txt -> (events after the first `seen` lines, new count)."""
    lines = [l.split() for l in text.splitlines() if l.strip()]
    return [l for l in lines[seen:] if l], len(lines)
