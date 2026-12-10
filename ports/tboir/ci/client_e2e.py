"""CI: the patched Isaac Client against a real Archipelago server with the game folder faked.
Run from the Archipelago folder (tboir copied to worlds/): python client_e2e.py <seed.zip> <fake game dir>
It must connect with --connect/--name, take the game folder from --game-dir and the save file from --save-slot,
and never ask for the slot name or the save file (what My Ready AP's Play passes)."""
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, os.getcwd())
seed_zip, game = sys.argv[1], Path(sys.argv[2])
mod = game / "mods" / "the archipelago of isaac_3640861678"
mod.mkdir(parents=True, exist_ok=True)
(game / "isaac-ng.exe").write_bytes(b"MZ")
(mod / "supported_client").write_text("2.0.0")
(game / "data" / "the archipelago of isaac").mkdir(parents=True, exist_ok=True)

server = subprocess.Popen([sys.executable, "MultiServer.py", seed_zip, "--port", "38281", "--loglevel", "info"],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(8)
client = subprocess.Popen([sys.executable, "-c",
                           "import sys; sys.argv.append('--nogui');"
                           "from worlds.tboir.client import launch;"
                           f"launch('--connect', 'localhost:38281', '--name', 'Solo', '--game-dir', r'{game}',"
                           " '--save-slot', '2', '--nogui')"],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(25)
client.kill(); server.kill()
c_out, s_out = client.communicate()[0], server.communicate()[0]
print("---- client\n" + c_out[-5000:] + "\n---- server\n" + s_out[-3000:])
problems = []
if "Connecting to save slot 2" not in c_out:
    problems.append("never connected to save slot 2")
for ask in ("Enter save file", "Enter slot name", "Invalid game directory", "Mod not found"):
    if ask in c_out:
        problems.append(f"asked / complained: {ask}")
if "Solo (Team #1) playing The Binding of Isaac Repentance has joined" not in s_out and "has joined" not in s_out:
    problems.append("the server never saw the client join")
print("\n".join(problems) or "client e2e OK")
sys.exit(1 if problems else 0)
