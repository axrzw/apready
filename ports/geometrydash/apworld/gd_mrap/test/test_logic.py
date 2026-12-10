from . import GDTestBase
from ..data import LEVELS, level_modes


class TestDefault(GDTestBase):
    def test_start_levels_open(self):
        start = self.world.start_levels
        self.assertEqual(len(start), 3)
        for idx in start:
            self.assertTrue(self.can_reach_location(LEVELS[idx]))

    def test_dash_needs_every_mode(self):
        self.assertEqual(len(level_modes(22)), 7)
        self.assertFalse(self.can_reach_location("Dash"))
        self.collect_by_name(["Dash Unlock", "Ball Gamemode", "UFO Gamemode", "Wave Gamemode", "Robot Gamemode",
                              "Spider Gamemode"])
        self.assertFalse(self.can_reach_location("Dash"))
        self.collect_by_name(["Swing Gamemode"])
        self.assertTrue(self.can_reach_location("Dash Coin 3"))


class TestSmallStart(GDTestBase):
    options = {"start_levels": 1, "goal_levels": 22, "trap_percentage": 100}

    def test_locations(self):
        names = {loc.name for loc in self.multiworld.get_locations(self.player) if loc.address}
        self.assertEqual(len(names), 22 * 4)
        self.assertEqual(len(self.world.start_levels), 1)
