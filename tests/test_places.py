from app import places, recipes as rec


def _load():
    places.load(rec.load_all())


def test_souls_locations_get_area_place_and_arabic():
    _load()
    d = places.describe("Sekiro: Shadows Die Twice", "SV: Prayer Bead - Gun Fort shrine, miniboss drop")
    assert d == {"area": "Sunken Valley", "place": "Prayer Bead - Gun Fort shrine, miniboss drop",
                 "means": "يطيح من زعيم صغير"}
    d = places.describe("EldenRing", "LG/CE: Golden Rune [1] - E of CE")
    assert d["area"] == "Limgrave · Church of Elleh" and d["place"] == "Golden Rune [1] - E of CE (Church of Elleh)"
    assert d["means"] == "جهة الشرق"
    assert places.describe("Dark Souls III", "HWL: Broadsword - x")["area"] == "High Wall of Lothric"
    assert places.describe("Dark Souls Remastered", "UB: Soul - Window Corpse")["means"] == "على جثة"


def test_other_games_keep_their_name():
    _load()
    d = places.describe("Cuphead", "Level Complete: Botanic Panic")
    assert d["area"] == "" and d["place"] == "Level Complete: Botanic Panic"
    assert places.describe("", "")["place"] == ""


def test_every_place_map_matches_its_recipe():
    for r in rec.load_all().values():
        pl = r.get("places")
        if pl:
            assert set(pl) <= {"areas", "spots"} and pl["areas"]
            assert all(isinstance(k, str) and isinstance(v, str) and v for k, v in {**pl["areas"], **pl.get("spots", {})}.items())
