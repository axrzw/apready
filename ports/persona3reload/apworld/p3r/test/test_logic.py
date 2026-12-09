from . import P3RTestBase


class TestPassesGateTartarus(P3RTestBase):
    options = {"tartarus_top_floor": 120, "tartarus_floor_step": 5}

    def test_thebel_is_open(self):
        self.assertTrue(self.can_reach_location("Tartarus: Reach 20F"))
        self.assertTrue(self.can_reach_location("Tartarus: Thebel Final Guardian"))

    def test_arqa_needs_its_pass(self):
        self.assertFalse(self.can_reach_location("Tartarus: Reach 25F"))
        self.collect_by_name("Tartarus Pass: Arqa")
        self.assertTrue(self.can_reach_location("Tartarus: Reach 25F"))

    def test_higher_blocks_need_every_pass_below(self):
        self.collect_by_name("Tartarus Pass: Yabbashah")
        self.assertFalse(self.can_reach_location("Tartarus: Reach 70F"))
        self.collect_by_name("Tartarus Pass: Arqa")
        self.assertTrue(self.can_reach_location("Tartarus: Reach 70F"))

    def test_no_checks_above_the_top_floor(self):
        names = {loc.name for loc in self.multiworld.get_locations(self.player)}
        self.assertIn("Tartarus: Reach 120F", names)
        self.assertNotIn("Tartarus: Reach 125F", names)
        self.assertNotIn("Tartarus Pass: Harabah", {i.name for i in self.multiworld.itempool})


class TestTinySeedFits(P3RTestBase):
    options = {"tartarus_top_floor": 10, "tartarus_floor_step": 0, "social_link_checks": "off", "full_moon_checks": True,
               "starting_fusion_arcana": 0}

    def test_items_equal_locations(self):
        mine = [i for i in self.multiworld.itempool if i.player == self.player]
        locs = [l for l in self.multiworld.get_locations(self.player) if l.address is not None]
        self.assertEqual(len(mine), len(locs))


class TestNyxNeedsTheWholeTower(P3RTestBase):
    options = {"goal": "nyx", "tartarus_floor_step": 10}

    def test_goal_needs_all_passes(self):
        self.assertFalse(self.can_reach_location("Goal"))
        for b in ("Arqa", "Yabbashah", "Tziah", "Harabah", "Adamah"):
            self.collect_by_name(f"Tartarus Pass: {b}")
        self.assertTrue(self.can_reach_location("Goal"))
