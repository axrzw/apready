"""CruelAP end to end: a real Archipelago MultiServer + the mod running in a fake CRUEL (same node names as the
real game, from the recon) in headless Godot. Usage: python e2e.py <seed.zip> <fake game dir> <python with AP>
Run from an Archipelago checkout (MultiServer.py). Checks what the server saw, and what the fake game reported."""
import asyncio
import json
import subprocess
import sys
import time
from pathlib import Path

import websockets

SEED, GAME_DIR = sys.argv[1], Path(sys.argv[2])
PORT = 38999


async def client(name, tags, inbox):
    ws = await websockets.connect(f"ws://localhost:{PORT}", max_size=None)
    await ws.recv()
    await ws.send(json.dumps([{"cmd": "Connect", "game": "", "name": name, "password": "", "uuid": name + tags[0],
                               "version": {"major": 0, "minor": 6, "build": 4, "class": "Version"},
                               "items_handling": 0, "tags": tags, "slot_data": False}]))

    async def reader():
        async for raw in ws:
            for m in json.loads(raw):
                inbox.append(m)
    asyncio.create_task(reader())
    return ws


async def main():
    server = subprocess.Popen([sys.executable, "MultiServer.py", "--port", str(PORT), SEED], stdin=subprocess.PIPE,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, text=True)
    await asyncio.sleep(6)
    (GAME_DIR / "CruelAP/connection.json").write_text(json.dumps(
        {"address": f"localhost:{PORT}", "slot": "Solo", "password": ""}))
    for f in ("fake_step.txt", "fake_result.json"):
        (GAME_DIR / f).unlink(missing_ok=True)
    bader_in, watch_in = [], []
    bader = await client("Bader", ["DeathLink", "Tracker"], bader_in)
    await client("Solo", ["TextOnly"], watch_in)
    game = subprocess.Popen([str(GAME_DIR / "Cruel"), "--headless"], cwd=GAME_DIR,
                            stdout=open(GAME_DIR / "game.log", "w"), stderr=subprocess.STDOUT)
    done_steps = set()
    t_end = time.time() + 150
    while time.time() < t_end and game.poll() is None:
        await asyncio.sleep(0.3)
        step = (GAME_DIR / "fake_step.txt").read_text() if (GAME_DIR / "fake_step.txt").exists() else ""
        if step == "send_items" and step not in done_steps:
            done_steps.add(step)
            for item in ["Floor Key"] * 7 + ["Can of Soda", "Combo Breaker"]:
                server.stdin.write(f"/send Solo {item}\n")
            server.stdin.flush()
        if step == "send_dl" and step not in done_steps:
            done_steps.add(step)
            await bader.send(json.dumps([{"cmd": "Bounce", "tags": ["DeathLink"], "data": {
                "time": time.time(), "source": "Bader", "cause": "test"}}]))
    await asyncio.sleep(1)
    game.kill()
    server.kill()
    res = json.loads((GAME_DIR / "fake_result.json").read_text())
    checked = set()
    for m in watch_in:
        if m.get("cmd") in ("Connected", "RoomUpdate"):
            checked |= set(m.get("checked_locations", []))
    goal = any(m.get("cmd") == "PrintJSON" and m.get("type") == "Goal" for m in watch_in)
    bounces = [m for m in bader_in if m.get("cmd") == "Bounced" and "DeathLink" in m.get("tags", [])]
    print("game:", json.dumps(res, indent=1))
    print("server checked:", len(checked), "goal:", goal, "deathlinks from Solo:",
          [b["data"].get("cause") for b in bounces])
    ok = (res["connected"] and res["locked_button"] and res["got_keys"] and res["unlocked_button"]
          and res["drinks_after_can"] >= 1 and res["combo_after_trap"] == 0 and res["dl_gentle"]
          and res["goal"] and res["cum_kills"] == 55 and goal and bounces and len(checked) >= 18)
    print("OK" if ok else "FAILED")
    sys.exit(0 if ok else 1)


asyncio.run(main())
