"""CI: the Geometry Dash MRAP Client against a real Archipelago server, with the Geode mod's files faked.
Run from the Archipelago folder (gd_mrap copied to worlds/): python client_e2e.py <seed.zip> <dir>
Solo seed: 3 open levels, goal 3 levels, Death Link with amnesty 1. The fake mod beats the open levels (one with
coins 1+3), which must send 3 + 2 checks and the goal; an old beat from another seed must be ignored; two deaths
must become exactly one Death Link; the inbox must say done / open / locked."""
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.getcwd())  # the Archipelago folder, for worlds.gd_mrap
seed_zip, d = sys.argv[1], Path(sys.argv[2])
d.mkdir(parents=True, exist_ok=True)
(d / "events.txt").write_text("beat 999 1 7\ndeath 999 1\n")   # another seed: ignored

server = subprocess.Popen([sys.executable, "MultiServer.py", seed_zip, "--port", "38281", "--loglevel", "info",
                           "--release_mode", "disabled", "--collect_mode", "disabled"],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(8)
client = subprocess.Popen([sys.executable, "-c",
                           "import sys; sys.argv.append('--nogui');"
                           "from worlds.gd_mrap.client import launch;"
                           f"launch('--connect', 'localhost:38281', '--name', 'Solo', '--dir', r'{d}', '--nogui')"],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
inbox = ""
for _ in range(60):
    time.sleep(0.5)
    inbox = (d / "inbox.txt").read_text() if (d / "inbox.txt").exists() else ""
    if inbox:
        break
seed = inbox.split("\n")[1].split()[1] if inbox.startswith("v 1\nseed ") else "?"
opened = [int(line.split()[1]) for line in inbox.splitlines() if line.startswith("level ") and line.split()[2] == "0"]
print("seed", seed, "open", opened)
with open(d / "events.txt", "a") as f:
    if len(opened) >= 3:
        f.write(f"beat {seed} {opened[0]} 5\nbeat {seed} {opened[1]} 0\nbeat {seed} {opened[2]} 0\n")
    f.write(f"death {seed} {opened[0] if opened else 1}\ndeath {seed} {opened[0] if opened else 1}\n")
time.sleep(6)
inbox2 = (d / "inbox.txt").read_text()
client.kill(); server.kill()
c_out, s_out = client.communicate()[0], server.communicate()[0]
print("---- client\n" + c_out[-4000:] + "\n---- server\n" + s_out[-4000:] + "\n---- inbox\n" + inbox2)
problems = []
if len(opened) != 3:
    problems.append(f"expected 3 open levels in the first inbox, got {opened}")
else:
    from worlds.gd_mrap.data import LEVELS
    a, b, c = (LEVELS[i] for i in opened)
    for loc in (a, f"{a} Coin 1", f"{a} Coin 3", b, c):
        if f"Check: {loc}\n" not in c_out:   # the client's own log (the goal's auto-release floods the server's)
            problems.append(f"client never sent {loc}")
    if f"Check: {a} Coin 2\n" in c_out:
        problems.append("coin 2 sent without being collected")
    if f"level {opened[0]} 2 5" not in inbox2:
        problems.append("the inbox doesn't show the first level done with coins 1+3")
if "Check: Stereo Madness Coin 2" in c_out and 1 not in opened:
    problems.append("the old seed's beat was counted")
if "has completed their goal" not in s_out:
    problems.append("no goal")
if c_out.count("Sending death") != 1:
    problems.append(f"expected exactly one Death Link, got {c_out.count('Sending death')}")
if "level 22 1 0 needs Dash Unlock" not in inbox2:
    problems.append("Dash should be locked")
if "Traceback" in c_out:
    problems.append("client traceback")
print("\n".join(problems) or "client e2e OK")
sys.exit(1 if problems else 0)
