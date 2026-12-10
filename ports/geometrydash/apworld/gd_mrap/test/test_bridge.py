import unittest

from .. import bridge


class TestBridge(unittest.TestCase):
    def test_lock_reason(self):
        self.assertEqual(bridge.lock_reason(1, [1], {"Ship Gamemode"}), "")
        self.assertEqual(bridge.lock_reason(9, [1], {"Ship Gamemode"}), "needs Cycles Unlock, Ball Gamemode")
        self.assertEqual(bridge.lock_reason(9, [1], {"Ship Gamemode", "Cycles Unlock"}), "needs Ball Gamemode")

    def test_inbox(self):
        sd = {"start_levels": [1, 2], "death_link": True}
        text = bridge.inbox_text("123", sd, {"Ship Gamemode"}, {"Stereo Madness", "Stereo Madness Coin 2"}, 2,
                                 (55, "Bob  died"), [(7, "Got Ball Gamemode")])
        lines = text.splitlines()
        self.assertEqual(lines[:4], ["v 1", "seed 123", "level 1 2 2", "level 2 0 0"])
        self.assertIn("level 3 1 0 needs Polargeist Unlock", lines)
        self.assertIn("kill 55 Bob died", lines)
        self.assertIn("trap 2", lines)
        self.assertEqual(lines[-1], "end")

    def test_events(self):
        ev = bridge.parse_events("beat 9 3 5\ndeath 9 3\njunk\nbeat 9 4")
        self.assertEqual(ev, [("beat", "9", 3, 5), ("death", "9", 3, 0), ("?", "", 0, 0)])
        self.assertEqual(bridge.beat_locations(3, 5, True), ["Polargeist", "Polargeist Coin 1", "Polargeist Coin 3"])
        self.assertEqual(bridge.beat_locations(3, 5, False), ["Polargeist"])

    def test_goal(self):
        self.assertTrue(bridge.goal_done({"Dash", "Jumper"}, {"goal_levels": 2}))
        self.assertFalse(bridge.goal_done({"Dash", "Dash Coin 1"}, {"goal_levels": 2}))
