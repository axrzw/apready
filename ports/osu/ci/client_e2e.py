"""CI: the osu! client against a real Archipelago server, with the osu! website faked.
Run from the Archipelago folder (osu copied to worlds/osu): python client_e2e.py <seed.zip>
Keys are already saved; the fake API returns one passed score on a starting song: the server must get both of
its checks, and the next song must be downloaded by itself."""
import subprocess
import sys
import time

seed = sys.argv[1]
server = subprocess.Popen([sys.executable, "MultiServer.py", seed, "--port", "38281"],
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
time.sleep(8)
DRIVER = r'''
import json, os, sys, tempfile, webbrowser
sys.argv.append("--nogui")
os.environ["LOCALAPPDATA"] = tempfile.mkdtemp()
os.environ["localappdata"] = os.environ["LOCALAPPDATA"]
from worlds.osu import Client as C
keys = os.path.expandvars(r"%localappdata%/APosu") + " config"  # what the client computes (Windows expands it)
os.makedirs(keys, exist_ok=True)
open(os.path.join(keys, "config"), "w").write("secret 123 456 ")
webbrowser.open = lambda *a, **k: print("OPEN", a[0])
async def token(ctx, out=print):
    ctx.token = "t"; return "t"
C.get_token = token
state = {}
class Fake:
    def __init__(self, method, url, headers=None, data=None): self.url = url
    async def __aenter__(self):
        from worlds.osu._http import _Response
        if "/scores/recent" in self.url:
            ctx = state["ctx"]
            ids = C.get_available_ids(ctx)
            if not ids:
                return _Response(200, {}, b"[]")
            song = list(ctx.pairs.keys())[ids[0]]
            b = ctx.pairs[song]
            score = {"ended_at": "t-" + str(b["id"]), "passed": True, "mods": [], "accuracy": 0.99, "ruleset_id": 0,
                     "legacy_score_id": None, "rank": "S", "statistics": {},
                     "beatmapset": {"id": b["id"], "title": b["title"]}, "beatmap": {"version": "x"},
                     "beatmap_id": (b.get("diffs") or [0])[0]}
            print("FAKE SCORE", song)
            return _Response(200, {}, json.dumps([score]).encode())
        if "beatconnect" in self.url:
            print("FAKE DOWNLOAD", self.url)
            return _Response(200, {"Content-Length": "4"}, b"osz!")
        return _Response(404, {}, b"{}")
    async def __aexit__(self, *a): return False
C.aiohttp.request = Fake
orig = C.APosuContext.__init__
def init(self, *a, **k):
    orig(self, *a, **k); state["ctx"] = self
C.APosuContext.__init__ = init
C.main("--connect", "localhost:38281", "--name", "Ali", "--nogui")
'''
client = subprocess.Popen([sys.executable, "-c", DRIVER], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True)
time.sleep(25)
client.kill(); server.kill()
c_out, s_out = client.communicate()[0], server.communicate()[0]
print("---- client\n" + c_out[-5000:] + "\n---- server\n" + s_out[-3000:])
problems = []
if "osu! keys loaded" not in c_out:
    problems.append("saved keys not loaded")
if "FAKE SCORE" not in c_out:
    problems.append("scores never asked for")
if s_out.count("found their") + s_out.count(" sent ") < 2:
    problems.append("the server got fewer than 2 checks")
if "FAKE DOWNLOAD" not in c_out:
    problems.append("no song downloaded by itself")
if "Traceback" in c_out:
    problems.append("client error")
print("\n".join(problems) or "osu client e2e OK")
sys.exit(1 if problems else 0)
