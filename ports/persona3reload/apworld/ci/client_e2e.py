"""CI: the Persona 3 Reload Client against a real Archipelago server, with the mod's files faked.
Run from the Archipelago folder (p3r copied to worlds/p3r): python client_e2e.py <seed.zip> <mod dir>
The fake game is loaded at floor 22 with nothing received: the client must send Reach 5/10/15/20F + the Thebel
guardian, write the mod's inbox (seed line), and a game over must reach the server as a Death Link."""
import subprocess
import sys
import time
from pathlib import Path

seed, mod = sys.argv[1], Path(sys.argv[2])
mod.mkdir(parents=True, exist_ok=True)
(mod / "ap_state.txt").write_text("bridge=1\nversion=0.1.0\nloaded=1\nfloor=22\nmajor=299\nminor=246\nend=1\n")
(mod / "ap_events.txt").write_text("gameover 1\n")  # from an earlier session: must be ignored

server = subprocess.Popen([sys.executable, "MultiServer.py", seed, "--port", "38281", "--loglevel", "info"],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(8)
client = subprocess.Popen([sys.executable, "-c",
                           "import sys; sys.argv.append('--nogui');"
                           "from worlds.p3r.client import launch;"
                           f"launch('--connect', 'localhost:38281', '--name', 'Solo', '--mod', r'{mod}', '--nogui')"],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(15)
with open(mod / "ap_events.txt", "a") as f:
    f.write("gameover 2\n")
time.sleep(5)
client.kill(); server.kill()
c_out, s_out = client.communicate()[0], server.communicate()[0]
print("---- client\n" + c_out[-4000:] + "\n---- server\n" + s_out[-4000:])
inbox = (mod / "ap_inbox.txt").read_text() if (mod / "ap_inbox.txt").exists() else ""
print("---- inbox\n" + inbox)
problems = []
for loc in ("Tartarus: Reach 5F", "Tartarus: Reach 20F", "Tartarus: Thebel Final Guardian"):
    if loc not in s_out:
        problems.append(f"server never heard {loc}")
if "Tartarus: Reach 25F" in s_out:
    problems.append("25F sent without the Arqa pass")
if not inbox.startswith("seed "):
    problems.append("no inbox for the mod")
if c_out.count("Sending death") != 1:
    problems.append("the game over did not become exactly one Death Link")
print("\n".join(problems) or "client e2e OK")
sys.exit(1 if problems else 0)
