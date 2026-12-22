import unittest

from ..bridge import (ACTIONS, ITEM_NAMES, LOCATIONS, block_open, goal_done, inbox_text, new_events, parse_state,
                      reached_locations, supported)
from ..data_tables import BASE, item_table

SLOT = {"goal": "tartarus_floor", "tartarus_top_floor": 120, "tartarus_floor_step": 5,
        "full_moon_checks": False, "social_link_checks": "off"}


class TestBridge(unittest.TestCase):
    def test_state_needs_the_end_line(self):
        self.assertEqual(parse_state("loaded=1\nfloor=14\n"), {})
        st = parse_state("bridge=1\nloaded=1\nfloor=14\nmajor=299\nend=1\n")
        self.assertEqual((st["loaded"], st["floor"], st["major"]), (1, 14, 299))

    def test_thebel_floors_count_without_passes(self):
        names = reached_locations(22, SLOT, set())
        self.assertEqual(names, ["Tartarus: Reach 5F", "Tartarus: Reach 10F", "Tartarus: Reach 15F",
                                 "Tartarus: Reach 20F", "Tartarus: Thebel Final Guardian"])
        for n in names:
            self.assertIn(n, LOCATIONS)

    def test_locked_block_waits_for_every_pass_below(self):
        self.assertNotIn("Tartarus: Reach 25F", reached_locations(30, SLOT, set()))
        self.assertIn("Tartarus: Reach 25F", reached_locations(30, SLOT, {"Tartarus Pass: Arqa"}))
        self.assertFalse(block_open(70, {"Tartarus Pass: Yabbashah"}))
        self.assertTrue(block_open(70, {"Tartarus Pass: Arqa", "Tartarus Pass: Yabbashah"}))

    def test_nothing_above_the_top_floor(self):
        every = {"Tartarus Pass: " + b for b in ("Arqa", "Yabbashah", "Tziah", "Harabah", "Adamah")}
        names = reached_locations(200, SLOT, every)
        self.assertIn("Tartarus: Reach 120F", names)
        self.assertNotIn("Tartarus: Reach 125F", names)
        self.assertNotIn("Tartarus: Tziah Final Guardian", names)  # its last floor (172) is above 120

    def test_goal(self):
        three = {"Tartarus Pass: Arqa", "Tartarus Pass: Yabbashah", "Tartarus Pass: Tziah"}
        self.assertFalse(goal_done(119, SLOT, three))
        self.assertFalse(goal_done(120, SLOT, three - {"Tartarus Pass: Arqa"}))
        self.assertTrue(goal_done(120, SLOT, three))
        self.assertFalse(goal_done(264, dict(SLOT, goal="full_moons"), three))
        self.assertEqual(supported(SLOT), [])
        self.assertEqual(len(supported(dict(SLOT, goal="nyx", social_link_checks="every_three"))), 2)

    def test_inbox_lines(self):
        ids = {n: BASE + v[0] for n, v in item_table().items()}
        text = inbox_text("S1", [ids["Yen x5000"], ids["Tartarus Pass: Arqa"], ids["Yen Loss Trap"]])
        self.assertEqual(text.splitlines(), ["seed S1", "1 money 5000 Yen x5000", "2 keep 0 Tartarus Pass: Arqa",
                                             "3 yenloss 10 Yen Loss Trap"])
        for name in ACTIONS:
            self.assertIn(name, ITEM_NAMES.values())

    def test_traps(self):
        from ..data_tables import TRAPS, WORKING_TRAPS
        old = {"Math Quiz Trap": 45, "Arrow Sequence Trap": 46, "Memory Trap": 47, "Reaction Trap": 48,
               "Fatigue Trap": 49, "Fear Trap": 50, "Yen Loss Trap": 51}
        table = item_table()
        for name, offset in old.items():  # the 0.1.0 ids stay
            self.assertEqual(table[name][0], offset, name)
        mod_actions = {"money", "heal", "yenloss", "status", "hpdrain", "spdrain", "partyout"}  # main.lua ACTIONS
        for name in WORKING_TRAPS:
            self.assertIn(name, TRAPS)
            self.assertIn(ACTIONS[name][0], mod_actions, name)

    def test_events(self):
        ev, n = new_events("gameover 1\nboss 2\n", 0)
        self.assertEqual((ev, n), ([["gameover", "1"], ["boss", "2"]], 2))
        self.assertEqual(new_events("gameover 1\nboss 2\ngameover 3\n", 2), ([["gameover", "3"]], 3))
