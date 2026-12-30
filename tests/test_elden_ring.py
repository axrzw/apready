"""Elden Ring's full option set (Dec 2026): round types, the long goal list, pickers, and the values the mod refuses."""
import re

import pytest

from app import host, recipes as rec


@pytest.fixture(scope="module")
def er():
    return rec.load_all()["elden_ring"]


def _opt(er, key):
    return next(o for o in er["options"] if o["key"] == key)


def _line(y, key):
    return re.search(rf"^  {key}: (.*)$", y, re.M).group(1)


def _round(er, name):
    return dict(next(c for c in _opt(er, "run_type")["choices"] if c["value"] == name)["preset"], run_type=name)


def test_defaults_do_not_need_the_dlc(er):
    y = rec.build_yaml(er, "Me", {}, True)
    assert _line(y, "goal") == '["Final Boss"]' and _line(y, "enable_dlc") == "false"
    assert "dlc_start:" not in y and "add_dlc_items:" not in y and "mrap_" not in y
    assert _line(y, "early_items") == '{"Talisman Pouch": 1, "Sacred Tear": 2}'
    assert _line(y, "exclude_locations") == '["Hidden", "Rise", "Drop", "Dungeon"]'


def test_presets_name_real_options_and_values(er):
    """A preset is applied by the page as is: a typo would silently do nothing."""
    for key in ("run_type", "start_mode"):
        for c in _opt(er, key)["choices"]:
            for k, v in c["preset"].items():
                assert rec.clean_value(_opt(er, k), v) == v, (key, c["value"], k)
    touched = [set(c["preset"]) for c in _opt(er, "run_type")["choices"]]
    assert all(t == touched[0] for t in touched)   # going back to «عادية» undoes everything, the DLC switch too
    assert _round(er, "normal")["enable_dlc"] is False   # left on, a player without the DLC gets stuck


def test_dlc_round_turns_the_dlc_on_and_always_has_a_dlc_goal(er):
    y = rec.build_yaml(er, "Me", _round(er, "dlc"), True)
    assert _line(y, "enable_dlc") == "true" and _line(y, "dlc_start") == "true" and _line(y, "goal") == '["DLC Final Boss"]'
    y = rec.build_yaml(er, "Me", {"dlc_use": "only", "goal": ["Final Boss"]}, True)   # the world stops without one
    assert "DLC Final Boss" in _line(y, "goal")
    y = rec.build_yaml(er, "Me", {"dlc_use": "items", "goal": ["Belurat Boss"]}, True)
    assert '"Final Boss"' in _line(y, "goal") and _line(y, "add_dlc_items") == "true"


def test_cave_goals_count_caves(er):
    assert _line(rec.build_yaml(er, "Me", {"goal": ["Cave Boss"]}, True), "exclude_dungeon") == "false"


def test_shards_share_one_dict(er):
    y = rec.build_yaml(er, "Me", {"mrap_shards_rusty": "2/3", "mrap_shards_rold": "5/8"}, True)
    assert _line(y, "key_item_shards") == ('{"RustyKeyShards": {"Req": 2, "Max": 3}, "RoldMedallionShards": {"Req": 5, "Max": 8}, '
                                          '"MessmerKindlingShards": {"Req": 3, "Max": 5}}')


def test_pickers_feed_their_option(er):
    y = rec.build_yaml(er, "Me", {"mrap_skip_regions": ["Caelid"], "exclude_locations": [], "mrap_early_items": []}, True)
    assert _line(y, "exclude_locations") == '["Caelid"]' and _line(y, "early_items") == "{}"


def test_priority_places_never_go_below_what_the_world_accepts(er):
    y = rec.build_yaml(er, "Me", {"priority_location_groups": []}, True)
    assert _line(y, "priority_location_groups") == '["Boss Reward"]'


def test_values_the_mod_refuses_are_stopped_early(er):
    for line in ("boss_scaling_percent: 120", "random_enemy_preset: x"):
        with pytest.raises(rec.RecipeError):
            rec.build_yaml(er, "Me", {}, True, line)


def test_open_world_is_allowed_on_the_host(er, tmp_path):
    step = next(s for s in er["apworld"] if s["type"] == "host_yaml")
    f = tmp_path / "host.yaml"
    f.write_text("eldenring_options:\n  force_region_lock: true\n  goal_bosses_allowed: 150\n", encoding="utf-8")
    host.write_host_options(f, step["section"], step["values"])
    assert f.read_text(encoding="utf-8") == "eldenring_options:\n  force_region_lock: false\n  goal_bosses_allowed: 215\n"


def test_unlucky_seed_message():
    msg = host.explain_failure("OptionError: Me misplaced prog: {...}", [{"name": "Me", "file": "Me.yaml", "game": "EldenRing"}])
    assert "ولّد مرة ثانية" in msg
