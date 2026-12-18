"""CRUEL id tables. The mod gets every location as [id, kind, n] and every item as {id: kind} through slot_data,
so names and numbers live only here."""
GAME = "CRUEL"
BASE = 7_310_000
KEYS_TOTAL = 7          # floors 1-3 are open, floor N needs N-3 Floor Keys
FIRST_LOCKED = 4

# (name, kind, n, keys needed in logic)
_LOCS = []
for f in range(2, 11):
    _LOCS.append((f"Reach Floor {f}", "floor", f, max(0, f - 3)))
for f in range(1, 10):
    _LOCS.append((f"Break Room {f}: Take a Perk", "perk", f, max(0, f - 3)))
for n, k in ((25, 0), (50, 0), (100, 2), (150, 4), (200, 6)):
    _LOCS.append((f"Combo {n}", "combo", n, k))
for n, k in ((25, 0), (50, 0), (100, 0), (200, 1), (350, 2), (500, 3)):
    _LOCS.append((f"{n} Kills", "kills", n, k))
for n, k in ((25, 0), (50, 0), (100, 1), (250, 3)):
    _LOCS.append((f"{n} Headshots", "headshots", n, k))
for n, k in ((1, 0), (5, 0), (15, 1), (30, 3)):
    _LOCS.append((f"{n} Window Kills" if n > 1 else "1 Window Kill", "windows", n, k))
for n, k in ((1, 0), (2, 0), (3, 1), (5, 2)):
    _LOCS.append((f"Win the Gamble {n}x", "gamble", n, k))
for n, k in ((1, 0), (3, 0), (5, 1)):
    _LOCS.append((f"Feed the Dog {n}x", "dog", n, k))
for n, k in ((3, 1), (5, 3), (7, 5)):
    _LOCS.append((f"{n} Perks in One Run", "run_perks", n, k))

LOCATIONS = {name: (BASE + i, kind, n, keys) for i, (name, kind, n, keys) in enumerate(_LOCS)}
LOCATION_IDS = {name: v[0] for name, v in LOCATIONS.items()}

# name: (id, kind, classification)
ITEMS = {
    "Floor Key": (BASE + 1000, "key", "progression"),
    "Starting Can": (BASE + 1001, "start_can", "useful"),
    "Can of Soda": (BASE + 1002, "can", "filler"),
    "Full Heal": (BASE + 1003, "heal", "filler"),
    "Can Thief": (BASE + 1100, "trap_cans", "trap"),
    "Combo Breaker": (BASE + 1101, "trap_combo", "trap"),
    "Half Health": (BASE + 1102, "trap_health", "trap"),
}
ITEM_IDS = {name: v[0] for name, v in ITEMS.items()}
TRAPS = [n for n, v in ITEMS.items() if v[2] == "trap"]
STARTING_CANS = 3
