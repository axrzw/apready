import json
from pathlib import Path
from unittest import TestCase

from ..data_tables import BASE, item_table, location_table


class TestIdsFileMatches(TestCase):
    def test_ids_json_is_current(self):
        data = json.loads(Path(__file__).parent.parent.joinpath("data", "ids.json").read_text(encoding="utf-8"))
        self.assertEqual({n: v["id"] for n, v in data["items"].items()}, {n: BASE + v[0] for n, v in item_table().items()})
        self.assertEqual({n: v["id"] for n, v in data["locations"].items()}, {n: BASE + v[0] for n, v in location_table().items()})
