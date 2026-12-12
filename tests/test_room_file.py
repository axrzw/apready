"""Minecraft: the app downloads my .apmc from the room page itself and points it at {address}."""
import io
import json
import zipfile

from app import recipes, runner

ROOM = "AbC-12_x"
PAGE = f"""<table><tbody>
<tr><td>1</td><td data-tooltip="Connect via Game Client"><a href="archipelago://Ali:None@archipelago.gg:38281?game=Minecraft&room={ROOM}">Ali</a></td>
<td>Minecraft</td><td><a href="/dl_patch/{ROOM}/501" download>Download Patch File...</a></td></tr>
<tr><td>2</td><td><a href="archipelago://S&amp;M:None@archipelago.gg:38281?game=Minecraft&room={ROOM}">S&amp;M</a></td>
<td>Minecraft</td><td><a href="/dl_patch/{ROOM}/502" download>Download Patch File...</a></td></tr>
<tr><td>3</td><td><a href="archipelago://Fahad:None@archipelago.gg:38281?game=Hades">Fahad</a></td><td>Hades</td>
<td>No file to download for this game.</td></tr>
</tbody></table>"""


def apmc(server=None) -> bytes:
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        z.writestr("archipelago.json", json.dumps({"server": server, "player": 1, "game": "Minecraft"}))
        z.writestr("AP_1_P1_Ali_json.apmcmeta", '{"seed_name": "1"}')
    return out.getvalue()


class T:
    def __init__(self):
        self.lines = []

    def say(self, m):
        self.lines.append(m)


def test_find_room_file_by_name():
    assert runner.find_room_file(PAGE, "Ali") == f"https://archipelago.gg/dl_patch/{ROOM}/501"
    assert runner.find_room_file(PAGE, "S&M") == f"https://archipelago.gg/dl_patch/{ROOM}/502"
    assert runner.find_room_file(PAGE, "Fahad") is None
    assert runner.find_room_file(PAGE, "Nobody") is None


def test_room_file_downloads_and_points_at_my_address(tmp_path):
    urls = []

    def get(u):
        urls.append(u)
        return PAGE.encode() if "/room/" in u else apmc("archipelago.gg:38281")

    ctx = {"room": ROOM, "slot": "Ali", "address": "127.0.0.1:47281"}
    path = runner.room_file({"to": str(tmp_path), "ext": ".apmc"}, ctx, T(), get=get)
    assert urls == [f"https://archipelago.gg/room/{ROOM}", f"https://archipelago.gg/dl_patch/{ROOM}/501"]
    with zipfile.ZipFile(path) as z:  # the free-deaths relay (or the room's new port) goes into the file
        assert json.loads(z.read("archipelago.json"))["server"] == "127.0.0.1:47281"
        assert z.read("AP_1_P1_Ali_json.apmcmeta") == b'{"seed_name": "1"}'

    def offline(u):
        raise OSError("offline")
    assert runner.room_file({"to": str(tmp_path), "ext": ".apmc"}, ctx, T(), get=offline) == path  # last copy


def test_room_file_without_room_link_says_what_to_do(tmp_path):
    t = T()
    assert runner.room_file({"to": str(tmp_path)}, {"room": "", "slot": "Ali", "address": "x:1"}, t) is None
    assert t.lines and "رابط الروم" in t.lines[0]


def test_minecraft_play_gives_the_file_to_the_client():
    """Minecraft Client crashes when started from the command line unless KIVY_DATA_DIR points at Archipelago's data
    folder (kvui.py sets it, but the client imports kivy first), so Play starts it through a small .cmd."""
    r = recipes.load_all()["minecraft"]
    kinds = [s["type"] for s in r["launch"]]
    assert kinds.index("room_file") < kinds.index("write_file") < kinds.index("run")
    w = next(s for s in r["launch"] if s["type"] == "write_file")
    run = next(s for s in r["launch"] if s["type"] == "run")
    assert run["exe"] == w["path"] and run["exe"].endswith(".cmd")
    ctx = {"ap_dir": "C:" + chr(92) + "ProgramData" + chr(92) + "Archipelago", "room_file": "C:/x/AbC_Ali.apmc"}
    bat = runner.fill(w["content"], ctx)
    assert "KIVY_DATA_DIR=C:" + chr(92) + "ProgramData" + chr(92) + "Archipelago" + chr(92) + "data" in bat
    assert '"Minecraft Client" -- "C:/x/AbC_Ali.apmc"' in bat
    assert "{" not in bat
