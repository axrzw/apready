"""CI: generate a real room for every value of every option a recipe offers (plus random mixes), with the game's real
apworld, and list what fails. The worlds load once; every room runs in its own fork.
usage: python tools/option_gen.py <archipelago checkout> <out.json> [--shard i/n] [--mix N] [--new-since <recipes dir>] [ids...]"""
import json
import multiprocessing as mp
import os
import random
import sys
import tempfile
import time
import traceback
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))
SKIP = {"free_deaths", "mrap_start_items", "mrap_local_items", "mrap_friend_items", "mrap_hint_items", "progression_balancing",
        "accessibility", "mrap_key_where"}
LIMIT = 150  # seconds for one room
SEEDS = 10  # rooms at default options, each on its own seed: a world that fails now and then shows here
SEED = int(os.environ.get("MRAP_MIX_SEED") or 500)


def vals(o):
    return [c["value"] if isinstance(c, dict) else c for c in o.get("choices", [])]


def values(o, q):
    """The values worth trying for one option."""
    if o.get("multi") or o.get("as_toggles"):
        v = vals(o)
        out = [v[:1], v[-1:], q.sample(v, min(len(v), 3))]
        if len(v) <= 60:
            out.append(v)
        if o.get("empty_ok") or not o["default"]:
            out.append([])
    elif o.get("choices"):
        out = vals(o)
    elif isinstance(o["default"], bool):
        out = [not o["default"]]
    else:
        out = [o.get("min", o["default"]), o.get("max", o["default"])]
    return [v for i, v in enumerate(out) if v != o["default"] and v not in out[:i]]


def full(opts, ch):
    """What the page would send: presets and sets applied first."""
    out = {}
    for o in opts:
        if o["key"] in ch and o.get("choices"):
            for c in o["choices"]:
                if isinstance(c, dict) and c["value"] == ch[o["key"]]:
                    out.update(c.get("preset") or {})
    return {**out, **ch}


def cases(r, rec, mix, old):
    q, opts, out = random.Random(1), [o for o in r["options"] if not o.get("text") and o["key"] not in SKIP], []
    out += [(f"defaults, seed {i}", {}) for i in range(SEEDS)]
    for o in opts:
        if old is not None and o["key"] in old:
            continue
        out += [(f"{o['key']}={json.dumps(v, ensure_ascii=False)[:120]}", {o["key"]: v}) for v in values(o, q)]
    run = next((o for o in opts if o["key"] == "run_type"), None)
    for t in vals(run) if run else []:  # the round types: with each challenge level, on five seeds each
        out += [(f"round {t}, level {lv}, seed {i}", {"run_type": t, "mrap_level": lv}) for lv in ("normal", "relaxed", "challenge") for i in range(5)]
    for i in range(mix):
        q, ch = random.Random(SEED + i), {}
        for o in opts:
            if q.random() < .75 or o["key"] == "mrap_level":
                continue
            v = vals(o)
            if o.get("multi") or o.get("as_toggles"):
                ch[o["key"]] = q.sample(v, q.randint(1, min(5, len(v))))
            elif v:
                ch[o["key"]] = q.choice(v)
            elif isinstance(o["default"], bool):
                ch[o["key"]] = q.random() < .5
            else:
                ch[o["key"]] = q.randint(o.get("min", o["default"]), o.get("max", o["default"]))
        out.append((f"mix {i} {json.dumps(ch, ensure_ascii=False)}", ch))
    return [(r["id"], n, rec.build_yaml(r, "Me", full(opts, c), True)) for n, c in out]


def room(text, friends, seed, conn):
    """In the child: one generation, without writing a seed."""
    try:
        sys.stdout = sys.stderr = open(os.devnull, "w")
        d = tempfile.mkdtemp()
        Path(d, "me.yaml").write_text(text, encoding="utf-8")
        if friends:  # an easy official game, as the friend whose world can hold our items
            Path(d, "f.yaml").write_text("name: Friend\ngame: Celeste (Open World)\nCeleste (Open World): {}\n", encoding="utf-8")
        sys.argv = ["Generate.py", "--player_files_path", d, "--outputpath", d, "--skip_output", "--seed", str(seed)]
        import Generate
        import Main
        import settings
        settings.Settings.save = lambda *a, **k: None  # rooms run side by side: no fighting over host.yaml
        args, s = Generate.main()
        mw = Main.main(args, s)
        conn.send((True, sum(1 for x in mw.get_locations(1) if x.address is not None)))
    except BaseException as e:  # noqa: BLE001 - reported to the parent
        t = traceback.extract_tb(e.__traceback__)[-1]
        causes, x = [], e
        while x is not None and len(causes) < 4:
            causes.append(f"{type(x).__name__}: {x}"[:400])
            x = x.__cause__ or x.__context__
        conn.send((False, f"{' <- '.join(causes)} @ {Path(t.filename).name}:{t.lineno}"))
    finally:
        conn.close()
        os._exit(0)


def run(jobs, workers):
    """Each job gets three tries: alone, then twice with a friend (a room of one can be unlucky, a game night isn't)."""
    todo = [(i, 0, []) for i in range(len(jobs))][::-1]
    live, res = [], [None] * len(jobs)
    while todo or live:
        while todo and len(live) < workers:
            i, n, errs = todo.pop()
            a, b = mp.Pipe(False)
            p = mp.Process(target=room, args=(jobs[i][2], n > 0, 100 + n + 1000 * i, b))
            p.start()
            b.close()
            live.append((p, a, i, n, errs, time.time()))
        time.sleep(.02)
        keep = []
        for p, a, i, n, errs, t0 in live:
            if a.poll():
                try:
                    ok, x = a.recv()
                except EOFError:
                    ok, x = False, "crashed"
            elif time.time() - t0 > LIMIT:
                p.kill()
                ok, x = False, "timeout"
            else:
                keep.append((p, a, i, n, errs, t0))
                continue
            p.join()
            a.close()
            if ok or n == 2:
                res[i] = {"id": jobs[i][0], "case": jobs[i][1], "ok": ok, "tries": n + 1, "seconds": round(time.time() - t0, 1),
                          **({"locations": x} if ok else {}), "errors": errs + ([] if ok else [x])}
            else:
                todo.append((i, n + 1, errs + [x]))
        live = keep
    return res


def main(argv):
    from app import recipes as rec
    from tools.option_audit import install
    ap, out, argv = Path(argv[0]).resolve(), Path(argv[1]).resolve(), argv[2:]
    shard, mix, since, ids = "0/1", 8, None, []
    while argv:
        a = argv.pop(0)
        if a == "--shard":
            shard = argv.pop(0)
        elif a == "--mix":
            mix = int(argv.pop(0))
        elif a == "--new-since":
            since = Path(argv.pop(0))
        else:
            ids.append(a)
    all_r = rec.load_all(REPO / "recipes")
    ids = ids or [i for i, r in all_r.items() if not r.get("no_room")]
    size = {i: sum(len(values(o, random.Random(1))) for o in all_r[i]["options"] if o["key"] not in SKIP) for i in ids}
    me, n = map(int, shard.split("/"))
    bins = [[0, []] for _ in range(n)]
    for i in sorted(ids, key=lambda i: (-size[i], i)):
        b = min(bins, key=lambda b: b[0])
        b[0] += size[i] + 10
        b[1].append(i)
    ids = bins[me][1]
    print("games:", ids, flush=True)
    if os.environ.get("MRAP_NO_INSTALL") != "1":
        install(ap, ids, Path(tempfile.mkdtemp()))
    jobs = []
    for i in ids:
        old = None
        if since and (since / f"{i}.json").exists():
            old = {o["key"] for o in json.loads((since / f"{i}.json").read_text(encoding="utf-8")).get("options", [])}
        jobs += cases(all_r[i], rec, mix, old)
    print(len(jobs), "rooms", flush=True)
    os.chdir(ap)
    sys.path.insert(0, str(ap))
    sys.argv = ["Generate.py"]
    import ModuleUpdate
    ModuleUpdate.update_ran = True
    import Generate  # noqa: F401 - loads every world once, before the forks
    import Main  # noqa: F401
    import worlds  # noqa: F401
    res = run(jobs, max(2, os.cpu_count() or 2))
    out.write_text(json.dumps(res, ensure_ascii=False, indent=0), encoding="utf-8")
    bad = [x for x in res if not x["ok"]]
    print(f"done: {len(res) - len(bad)} ok, {len(bad)} failed, {sum(x['ok'] and x['tries'] > 1 for x in res)} needed a friend or a second try")
    for x in bad:
        print(f"BAD {x['id']} | {x['case'][:200]} | {x['errors'][-1][:400]}")


if __name__ == "__main__":
    mp.set_start_method("fork")
    main(sys.argv[1:])
