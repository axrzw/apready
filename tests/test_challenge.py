import re

from app import recipes as rec


def _r(rid):
    return rec.load_all()[rid]


def test_every_game_with_items_gets_the_level_first_and_the_pickers_in_advanced():
    for r in rec.load_all().values():
        if not rec.item_names(r):
            continue
        keys = [o["key"] for o in r["options"]]
        assert keys[0] == "mrap_level", r["id"]
        for k in ("mrap_key_where", "mrap_start_items", "mrap_local_items", "mrap_friend_items", "mrap_hint_items"):
            o = next(o for o in r["options"] if o["key"] == k)
            assert o["app_only"] and o["advanced"], (r["id"], k)


def test_level_presets_only_name_real_options_with_valid_values():
    for r in rec.load_all().values():
        opts = {o["key"]: o for o in r["options"]}
        lv = opts.get("mrap_level")
        if not lv:
            assert not r.get("levels"), r["id"]
            continue
        for k in (r.get("key_items") or []):
            assert k in rec.item_names(r), (r["id"], k)
        for c in lv["choices"]:
            for k, v in c["preset"].items():
                assert k in opts, (r["id"], c["value"], k)
                assert rec.clean_value(opts[k], v) == v, (r["id"], c["value"], k, v)
        for name, want in (r.get("levels") or {}).items():
            assert name in rec.LEVEL_PRESETS and set(want) <= set(opts), (r["id"], name)


def test_relaxed_writes_hints_start_key_and_keeps_keys_home():
    r = _r("sekiro")
    y = rec.build_yaml(r, "Me", {"mrap_level": "relaxed", "mrap_key_where": "local"}, True)
    assert 'start_inventory: {"Shinobi Prosthetic": 1}' in y
    assert re.search(r'local_items: \["Young Lord\'s Bell Charm"', y)
    hints = re.search(r"start_hints: (.*)", y).group(1)
    assert "Shinobi Prosthetic" not in hints and hints.count('"') == 6        # 3 hints, not the one you start with


def test_challenge_sends_keys_to_friends_and_normal_writes_nothing():
    r = _r("hollow_knight")
    y = rec.build_yaml(r, "Me", {"mrap_level": "challenge", "mrap_key_where": "friends"}, True)
    assert "non_local_items:" in y and "start_hints" not in y and "local_items: [" not in y.replace("non_local_items", "")
    y = rec.build_yaml(r, "Me", {}, True)
    assert not any(k in y for k in ("start_inventory", "local_items", "start_hints"))


def test_pickers_add_up_with_the_games_own_choices():
    r = _r("elden_ring")   # «البداية» easy already starts with Weeping Lock, «مفاتيح مناطقك» writes local_items
    y = rec.build_yaml(r, "Me", {"start_mode": "easy", "own_keys": True, "mrap_start_items": ["Rusty Key", "nonsense"],
                                 "mrap_friend_items": ["Caelid Lock", "Rold Medallion"]}, True)
    inv = re.search(r"start_inventory: (.*)", y).group(1)
    assert '"Weeping Lock": 1' in inv and '"Rusty Key": 1' in inv and "nonsense" not in inv
    assert 'non_local_items: ["Rold Medallion"]' in y                       # Caelid Lock stays home (own_keys)


def test_quick_round_writes_the_level_the_host_picked(tmp_path, monkeypatch):
    from app import server
    r = _r("sekiro")
    ch = rec.level_choices(r, "relaxed")
    assert ch["mrap_level"] == "relaxed" and ch["enemy_mode"] == "off" and ch["free_deaths"] == 3
    assert rec.level_choices(r, "nonsense") == {} and rec.level_choices(_r("p3r_recon"), "relaxed") == {}
    y = rec.build_yaml(r, "Me", ch, True)
    assert 'start_inventory: {"Shinobi Prosthetic": 1}' in y and "progression_balancing: 99" in y


def test_a_fill_error_names_the_challenge_settings():
    from app import host
    out = "Traceback...\nFillError: No more spots to place 3 items. Remaining locations: 0 (Fahad)"
    msg = host.explain_failure(out, [{"name": "Fahad", "file": "Fahad.yaml", "game": "Sekiro"}])
    assert "Fahad" in msg and "مستوى التحدي" in msg


def test_group_check_says_whose_items_wait_at_the_others(tmp_path, monkeypatch):
    from app import groupcheck, host
    R = rec.load_all()
    monkeypatch.setattr(host, "players_dir", lambda: tmp_path)
    ch = rec.level_choices(R["hollow_knight"], "challenge")
    (tmp_path / "a.yaml").write_text(rec.build_yaml(R["hollow_knight"], "Fahad", ch, True), encoding="utf-8")
    (tmp_path / "b.yaml").write_text(rec.build_yaml(R["a_short_hike"], "Mishal", {}, True), encoding="utf-8")
    players = host.scan_players(R)
    assert [p["friends_items"] for p in players] == [13, 0]
    notes = groupcheck.check(players, R)
    n = next(x for x in notes if x["title"] == "Fahad على التحدي")
    assert n["level"] == "warn" and "Mishal" in n["text"] and "!release" in n["text"]
