"""The text files the MRAP Geode mod and the client share (plain Python, no Archipelago imports: tested alone).

Folder: %LOCALAPPDATA%/MyReadyAP/gd
- inbox.txt (client writes, atomically): what the mod shows and enforces
    v 1
    seed <seed>
    level <idx> <0 open|1 locked|2 done> <coin mask: bit n-1 = coin n already sent> <why locked, words>
    dl <0|1>
    trap <how many No Practice Traps this seed has received>
    kill <id> <cause words>        (latest Death Link from someone else; id grows)
    note <n> <text words>          (the last few received items; n grows)
    end
- events.txt (mod appends): "beat <seed> <idx> <coin mask>" (normal mode, level not locked),
  "death <seed> <idx>" (normal mode, in a level of the seed)."""
from .data import LEVELS, MODES, level_modes, mode_item, unlock_item

NO_PRACTICE = "No Practice Trap"


def lock_reason(idx: int, start_levels, held: set) -> str:
    """'' when the level can be played with the items in `held` (names), else what is missing."""
    parts = [] if idx in start_levels or unlock_item(idx) in held else [unlock_item(idx)]
    parts += [mode_item(m) for m in level_modes(idx) if mode_item(m) not in held]
    return "needs " + ", ".join(parts) if parts else ""


def clean(text: str) -> str:
    return " ".join(str(text).split())[:120]


def inbox_text(seed: str, slot_data: dict, held: set, checked: set, traps: int, kill=None, notes=()) -> str:
    """held: names of the items received; checked: names of the locations already sent."""
    start = slot_data.get("start_levels", [])
    lines = ["v 1", f"seed {seed}"]
    for idx, name in LEVELS.items():
        mask = sum(1 << (n - 1) for n in (1, 2, 3) if f"{name} Coin {n}" in checked)
        if name in checked:
            state, why = 2, ""
        else:
            why = lock_reason(idx, start, held)
            state = 1 if why else 0
        lines.append(f"level {idx} {state} {mask} {clean(why)}".rstrip())
    lines.append(f"dl {1 if slot_data.get('death_link') else 0}")
    lines.append(f"trap {traps}")
    if kill:
        lines.append(f"kill {kill[0]} {clean(kill[1])}")
    for n, text in notes:
        lines.append(f"note {n} {clean(text)}")
    lines.append("end")
    return "\n".join(lines) + "\n"


def parse_events(text: str):
    """[(kind, seed, idx, mask)] for every complete line (a half-written last line is left for later)."""
    out = []
    lines = text.split("\n")
    for line in lines[:-1]:
        p = line.split()
        try:
            if len(p) >= 4 and p[0] == "beat":
                out.append(("beat", p[1], int(p[2]), int(p[3]) & 7))
            elif len(p) >= 3 and p[0] == "death":
                out.append(("death", p[1], int(p[2]), 0))
            else:
                out.append(("?", "", 0, 0))
        except ValueError:
            out.append(("?", "", 0, 0))
    return out


def beat_locations(idx: int, mask: int, coin_checks: bool) -> list:
    if idx not in LEVELS:
        return []
    name = LEVELS[idx]
    out = [name]
    if coin_checks:
        out += [f"{name} Coin {n}" for n in (1, 2, 3) if mask & (1 << (n - 1))]
    return out


def goal_done(checked: set, slot_data: dict) -> bool:
    return sum(1 for n in LEVELS.values() if n in checked) >= slot_data.get("goal_levels", 22)


assert set(MODES) and all(level_modes(i) for i in LEVELS)
