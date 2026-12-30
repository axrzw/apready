"""Every option the worlds offer (Dec 2026): ranges, weights and combinations the worlds refuse."""
from pathlib import Path

from app import recipes

RECIPES = Path(__file__).resolve().parents[1] / "recipes"


def _y(rid, **chosen):
    text = recipes.build_yaml(recipes.load_all(RECIPES)[rid], "Me", chosen, True)
    out = {}
    for ln in text.splitlines():
        if ln.startswith("  ") and ": " in ln:
            k, v = ln.strip().split(": ", 1)
            out[k] = v
    return out


def test_low_high_pairs_never_cross():
    y = _y("hollow_knight", MinimumGeoPrice=250, MaximumGeoPrice=20)
    assert int(y["MinimumGeoPrice"]) <= int(y["MaximumGeoPrice"])
    for rid, r in recipes.load_all(RECIPES).items():
        keys = {o["key"] for o in r["options"]}
        for low, high in r.get("pairs", []):
            assert {low, high} <= keys, (rid, low, high)


def test_unpicked_weights_are_written_as_zero():
    r = recipes.load_all(RECIPES)["pvz_replanted"]
    o = next(o for o in r["options"] if o.get("zeros"))
    first = o["choices"][0]["value"] if isinstance(o["choices"][0], dict) else o["choices"][0]
    line = _y("pvz_replanted", **{o["key"]: [first]})[o["into"]]
    assert line.count(": 0") == len(o["choices"]) - 1 and f'"{first}": 0' not in line


def test_combinations_the_worlds_refuse_are_fixed():
    y = _y("ultrakill", goal_level=33, start_level=1, skipped_levels=["0-1", "8-4", "0-2"])
    assert y["skipped_levels"] == '["0-2"]'
    assert _y("blasphemous", dash_shuffle=True)["starting_location"] == "albero"
    assert _y("blasphemous", starting_location="rooftops")["difficulty"] == "hard"
    y = _y("re7", oops_all_chainsaw=True, oops_all_knives=True)
    assert (y["oops_all_chainsaw"], y["oops_all_knives"]) == ("true", "false")
    assert _y("slime_rancher", goal_type="7Zee")["include_7z"] == "true"


def test_minecraft_uses_the_new_world_names():
    y = _y("minecraft", required_bosses=["Wither", "Warden"], mrap_level="challenge")
    assert y["required_bosses"] == '["Wither", "Warden"]' and "combat_difficulty" not in y
    assert _y("minecraft", required_bosses="ender_dragon")["required_bosses"] == '["Ender Dragon"]'  # saved by an older app


def test_option_rules_name_real_options():
    for rid, r in recipes.load_all(RECIPES).items():
        keys = {o["key"] for o in r["options"]} | {o.get("into") for o in r["options"]}
        for rule in r.get("fix_if", []) + r.get("need_one", []):
            used = set(rule["if"]) | set(rule.get("set") or {}) | set(rule.get("drop") or {}) | ({rule["key"]} if "key" in rule else set())
            assert used <= keys, (rid, used - keys)
        for o in r["options"]:
            for c in o.get("choices", []):
                if isinstance(c, dict):
                    assert set(c.get("sets") or {}) <= keys, (rid, o["key"])


def test_no_traps_never_writes_all_zero_weights():
    y = _y("ultrakill", mrap_traps="none")
    assert y["trap_percent"] == "0" and "trap_weights" not in y
    assert '"Hard Damage": 0' in _y("ultrakill", mrap_trap_types=["Radiant Aura"])["trap_weights"]


def test_an_unlucky_seed_is_generated_again(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from app import host
    (tmp_path / "output").mkdir()
    (tmp_path / "in").mkdir()
    runs, said = [], []
    errors = ["AssertionError: there are items in the multiworld itempool that are already placed on locations"]

    def fake_run(*a, **k):
        runs.append(1)
        if errors:
            return SimpleNamespace(returncode=1, stdout="", stderr=errors.pop())
        (tmp_path / "output" / "AP_1.zip").write_text("x")
        return SimpleNamespace(returncode=0, stdout="", stderr="")
    for name, val in {"load_settings": dict, "ensure_archipelago": lambda *a: None, "ap_dir": lambda s: tmp_path,
                      "players_dir": lambda: tmp_path / "in", "scan_players": lambda r: [{"file": "a.yaml", "recipe": None}],
                      "upload_and_open_room": lambda z: "https://archipelago.gg/room/x", "remember_hosted": lambda r: None}.items():
        monkeypatch.setattr(host, name, val)
    monkeypatch.setattr(host.subprocess, "run", fake_run)
    task = SimpleNamespace(say=said.append)
    assert host.generate(task, {})["room"] and len(runs) == 2
    errors.append("OptionError: Player Me picked something the game refuses")  # a real mistake: said at once, not repeated
    (tmp_path / "output" / "AP_1.zip").unlink()
    runs.clear()
    try:
        host.generate(task, {})
        assert False
    except RuntimeError:
        assert len(runs) == 1


def test_round_types_only_set_values_the_game_offers_and_go_back():
    n = 0
    for rid, r in recipes.load_all(RECIPES).items():
        run = next((o for o in r["options"] if o["key"] == "run_type"), None)
        if not run or rid == "elden_ring":
            continue
        n += 1
        opts = {o["key"]: o for o in r["options"]}
        presets = {c["value"]: c["preset"] for c in run["choices"]}
        for name, p in presets.items():
            assert set(p) == set(presets["normal"]), (rid, name)  # changing the type leaves nothing behind
            for k, v in p.items():
                assert recipes.clean_value(opts[k], v) == v, (rid, name, k)
                assert name != "normal" or v == opts[k]["default"], (rid, k)
        level_keys = {k for v in (r.get("levels") or {}).values() for k in v}
        assert not level_keys & set(presets["normal"]), rid  # the challenge level and the round type don't fight
    assert n > 40
