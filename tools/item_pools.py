"""CI: what each game puts into the item pool with the recipe's default options, for the game page's
«وش يروح منك ويجيك من الشباب» list. Installs every recipe's apworld into an Archipelago checkout, generates each
game alone (tools/pool_dump.py) and writes {recipe id: pool} to a JSON file.
usage: python tools/item_pools.py <archipelago checkout> <out.json> [recipe ids...]"""
import json
import os
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path


def main(argv):
    repo = Path(__file__).resolve().parents[1]
    ap, out = Path(argv[0]).resolve(), Path(argv[1]).resolve()
    tmp = Path(tempfile.mkdtemp())
    os.environ["APPDATA"] = str(tmp / "appdata")
    os.environ["LOCALAPPDATA"] = str(tmp / "localappdata")
    sys.path.insert(0, str(repo))
    from app import recipes as rec, runner

    token = os.environ.get("GITHUB_TOKEN")
    real_json = runner.http_json

    def http_json(url):
        if token and "api.github.com" in url:
            req = urllib.request.Request(url, headers={**runner.UA, "Authorization": f"Bearer {token}"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        return real_json(url)

    runner.http_json = http_json

    class Task:
        def say(self, m):
            print("   ", m)

    all_r = rec.load_all(repo / "recipes")
    ids = argv[2:] or sorted(i for i, r in all_r.items() if not r.get("no_room"))
    cw = ap / "custom_worlds"
    cw.mkdir(exist_ok=True)
    settings = runner.load_settings()
    for i in ids:  # every apworld first: a world that fails to load can break the others' generation too
        r = all_r[i]
        ctx = {"custom_worlds": str(cw), "ap_dir": str(ap), "tools": str(tmp / "tools" / i)}
        for s in r.get("apworld", []):
            try:
                runner.run_step(s, ctx, settings, r, Task())
            except Exception as e:  # noqa: BLE001 - report and go on
                print(f"!! {i}: apworld step failed: {e}")
    result = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
    for i in ids:
        r = all_r[i]
        d = tmp / "gen" / i
        d.mkdir(parents=True, exist_ok=True)
        (d / "Me.yaml").write_text(rec.build_yaml(r, "Me", {}, True), encoding="utf-8")
        dump = d / "pool.json"
        print(f"== {i}", flush=True)
        try:
            p = subprocess.run([sys.executable, str(repo / "tools" / "pool_dump.py"), str(d), str(dump)], cwd=ap,
                               capture_output=True, text=True, timeout=600)
            if dump.exists():
                result[i] = json.loads(dump.read_text(encoding="utf-8"))
                print(f"   {result[i]['locations']} locations, {len(result[i]['progression'])} kinds of progression")
            else:
                result[i] = {"ok": False, "error": (p.stderr or p.stdout)[-1500:]}
                print("   FAILED\n" + result[i]["error"])
        except subprocess.TimeoutExpired:
            result[i] = {"ok": False, "error": "timeout"}
            print("   TIMEOUT")
        out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    bad = [i for i in ids if not result[i].get("ok")]
    print(f"done: {len(ids) - len(bad)} ok, failed: {bad}")


if __name__ == "__main__":
    main(sys.argv[1:])
