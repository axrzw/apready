from . import CruelTestBase
from ..data import LOCATIONS


class TestDefault(CruelTestBase):
    def test_counts(self):
        names = {loc.name for loc in self.multiworld.get_locations(self.player) if loc.address}
        self.assertEqual(len(names), len(LOCATIONS))
        keys = [i for i in self.multiworld.itempool if i.name == "Floor Key"]
        self.assertEqual(len(keys), 7)

    def test_floors_need_keys(self):
        self.assertTrue(self.can_reach_location("Reach Floor 3"))
        self.assertTrue(self.can_reach_location("Break Room 3: Take a Perk"))
        self.assertFalse(self.can_reach_location("Reach Floor 4"))
        self.collect(self.get_item_by_name("Floor Key"))
        self.assertTrue(self.can_reach_location("Reach Floor 4"))
        self.assertFalse(self.can_reach_location("Reach Floor 10"))

    def test_slot_data(self):
        data = self.world.fill_slot_data()
        self.assertEqual(len(data["locations"]), len(LOCATIONS))
        self.assertEqual(data["death_link_mode"], "gentle")


class TestNoTraps(CruelTestBase):
    options = {"trap_percentage": 100, "enabled_traps": [], "death_link": True, "death_link_mode": "die"}

    def test_no_traps(self):
        self.assertFalse([i for i in self.multiworld.itempool if i.classification & 0b100])
