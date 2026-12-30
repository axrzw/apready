"""CI: every option of every game's apworld, next to what its recipe already covers, to find settings we don't offer.
Installs the recipes' apworlds into an Archipelago checkout, then (inside it) reads each world's options.
usage: python tools/option_audit.py <archipelago checkout> <out.json> [recipe ids...]"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def dump(out, games):
    """Runs inside the checkout: {game: {"version", "groups", "options": {key: {...}}}}."""
    sys.path.insert(0, os.getcwd())
    import ModuleUpdate
    ModuleUpdate.update_ran = True
    import Options as O
    from worlds import AutoWorldRegister, failed_world_loads
    res = {"_failed": [str(x) for x in failed_world_loads]}
    common = set(O.PerGameCommonOptions.type_hints)
    plain = lambda v: sorted(v, key=str) if isinstance(v, (set, frozenset)) else dict(v) if isinstance(v, dict) else \
        v if isinstance(v, (str, int, float, bool, list, tuple, type(None))) else str(v)
    for game in games:
        w = AutoWorldRegister.world_types.get(game)
        if not w:
            res[game] = None
            continue
        groups = {o.__name__: g.name for g in getattr(w.web, "option_groups", []) for o in g.options}
        opts = {}
        for key, c in w.options_dataclass.type_hints.items():
            if key in common and c is O.PerGameCommonOptions.type_hints[key]:
                continue
            kind = next((b.__name__ for b in c.__mro__ if b.__module__ == "Options" and b.__name__ not in ("Option",)), "?")
            e = {"kind": kind, "bases": [b.__name__ for b in c.__mro__ if b.__module__ == "Options"][:4],
                 "name": getattr(c, "display_name", key), "default": plain(getattr(c, "default", None)),
                 "doc": (c.__doc__ or "").strip()[:900], "group": groups.get(c.__name__, ""),
                 "hidden": getattr(c, "visibility", O.Visibility.all) == O.Visibility.none}
            if issubclass(c, O.Range):
                e["range"] = [c.range_start, c.range_end]
                e["special"] = plain(getattr(c, "special_range_names", None))
            elif issubclass(c, O.Choice) or issubclass(c, O.Toggle):
                e["choices"] = {k: plain(v) for k, v in getattr(c, "options", {}).items()}
                e["aliases"] = {k: plain(v) for k, v in getattr(c, "aliases", {}).items()}
            vk = getattr(c, "valid_keys", None)
            if vk:
                e["valid"] = plain(vk)[:400] if not isinstance(vk, dict) else list(vk)[:400]
                e["valid_n"] = len(vk)
            opts[key] = e
        res[game] = {"options": opts, "module": w.__module__, "version": str(getattr(w, "world_version", "")),
                     "settings": [k for k in getattr(type(w).settings, "__annotations__", {})] if False else []}
    Path(out).write_text(json.dumps(res, ensure_ascii=False, indent=1, default=str), encoding="utf-8")


def install(ap, ids, tmp):
    repo = Path(__file__).resolve().parents[1]
    os.environ["APPDATA"], os.environ["LOCALAPPDATA"] = str(tmp / "appdata"), str(tmp / "localappdata")
    sys.path.insert(0, str(repo))
    import urllib.request
    from app import recipes as rec, runner
    token, real = os.environ.get("GITHUB_TOKEN"), runner.http_json

    def http_json(url):
        if token and "api.github.com" in url:
            req = urllib.request.Request(url, headers={**runner.UA, "Authorization": f"Bearer {token}"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        return real(url)

    runner.http_json = http_json
    task = type("T", (), {"say": lambda self, m: None})()
    all_r = rec.load_all(repo / "recipes")
    ids = ids or sorted(i for i, r in all_r.items() if not r.get("no_room"))
    cw = ap / "custom_worlds"
    cw.mkdir(exist_ok=True)
    settings = runner.load_settings()
    for i in ids:
        ctx = {"custom_worlds": str(cw), "ap_dir": str(ap), "tools": str(tmp / "tools" / i)}
        for s in all_r[i].get("apworld", []):
            try:
                runner.run_step(s, ctx, settings, all_r[i], task)
            except Exception as e:  # noqa: BLE001 - report and go on
                print(f"!! {i}: apworld step failed: {e}", flush=True)
    return all_r, ids


def main(argv):
    if argv[0] == "--dump":
        return dump(argv[1], argv[2:])
    ap, out = Path(argv[0]).resolve(), Path(argv[1]).resolve()
    all_r, ids = install(ap, argv[2:], Path(tempfile.mkdtemp()))
    subprocess.run([sys.executable, str(Path(__file__).resolve()), "--dump", str(out), *[all_r[i]["game"] for i in ids]],
                   cwd=ap, check=True)
    res = json.loads(out.read_text(encoding="utf-8"))
    for i in ids:
        w = res.get(all_r[i]["game"])
        print(i, "NOT LOADED" if not w else f"{len(w['options'])} options")
    print("failed worlds:", res["_failed"])


if __name__ == "__main__":
    main(sys.argv[1:])
