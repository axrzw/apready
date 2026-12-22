"""The 📡 room watcher: WebSocket client, Archipelago protocol handling, progress, room links."""
import base64
import hashlib
import json
import socket
import struct
import threading

from app import roomfeed
from app.server import parse_room


# ---------- a real local WebSocket server (stdlib) for the client ----------

def _ws_server(script):
    """Accept one client, do the handshake, run script(conn), return (host, port)."""
    srv = socket.socket()
    srv.bind(("127.0.0.1", 0))
    srv.listen(1)

    def run():
        conn, _ = srv.accept()
        req = b""
        while b"\r\n\r\n" not in req:
            req += conn.recv(4096)
        key = [l.split(b": ", 1)[1] for l in req.split(b"\r\n") if l.lower().startswith(b"sec-websocket-key")][0]
        accept = base64.b64encode(hashlib.sha1(key + b"258EAFA5-E914-47DA-95CA-C5AB0DC85B11").digest())
        conn.sendall(b"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                     b"Sec-WebSocket-Accept: " + accept + b"\r\n\r\n")
        script(conn)
        conn.close()
        srv.close()
    threading.Thread(target=run, daemon=True).start()
    return srv.getsockname()


def _frame(opcode, data: bytes, fin=True):
    n = len(data)
    head = bytes([(0x80 if fin else 0) | opcode])
    head += bytes([n]) if n < 126 else bytes([126]) + struct.pack(">H", n) if n < 65536 else bytes([127]) + struct.pack(">Q", n)
    return head + data


def _read_client_frame(conn):
    b1, b2 = conn.recv(1)[0], conn.recv(1)[0]
    n = b2 & 0x7F
    if n == 126:
        n = struct.unpack(">H", conn.recv(2))[0]
    mask = conn.recv(4)
    data = b""
    while len(data) < n:
        data += conn.recv(n - len(data))
    return b1 & 0x0F, bytes(b ^ mask[i % 4] for i, b in enumerate(data))


def test_websocket_client_against_a_real_server():
    got = {}

    def script(conn):
        conn.sendall(_frame(0x9, b"hi"))                                   # ping -> client must pong
        big = json.dumps([{"cmd": "X", "pad": "a" * 70000}]).encode()      # 64-bit length
        conn.sendall(_frame(0x1, b'[{"cmd":"Room', fin=False) + _frame(0x0, b'Info"}]'))  # fragmented
        conn.sendall(_frame(0x1, big))
        got["pong"] = _read_client_frame(conn)
        got["text"] = _read_client_frame(conn)
    host, port = _ws_server(script)
    ws = roomfeed.WebSocket(host, port, secure=False)
    assert json.loads(ws.recv_text()) == [{"cmd": "RoomInfo"}]
    assert len(ws.recv_text()) > 70000
    ws.send_text('[{"cmd":"Connect"}]')
    import time
    for _ in range(50):
        if "text" in got:
            break
        time.sleep(0.05)
    assert got["pong"] == (0xA, b"hi") and got["text"] == (0x1, b'[{"cmd":"Connect"}]')
    ws.close()


# ---------- Archipelago protocol, with packets as the server sends them ----------

class FakeWS:
    def __init__(self, packets):
        self.inbox = [json.dumps(p) for p in packets]
        self.sent = []

    def send_text(self, t):
        self.sent.extend(json.loads(t))

    def recv_text(self):
        if not self.inbox:
            raise ConnectionError("done")
        return self.inbox.pop(0)

    def close(self):
        pass


ROOM = [
    [{"cmd": "RoomInfo", "games": ["Clique"], "version": {"major": 0, "minor": 6, "build": 0}}],
    [{"cmd": "DataPackage", "data": {"games": {"Clique": {
        "item_name_to_id": {"Feeling of Satisfaction": 69696969, "Button Activation": 69696968},
        "location_name_to_id": {"The Big Red Button": 69696969, "The Item on the Desk": 69696968}}}}}],
    [{"cmd": "Connected", "slot": 1, "team": 0,
      "players": [{"team": 0, "slot": 1, "alias": "Mishal", "name": "Mishal"}, {"team": 0, "slot": 2, "alias": "Fahad", "name": "Fahad"}],
      "slot_info": {"1": {"name": "Mishal", "game": "Clique"}, "2": {"name": "Fahad", "game": "Clique"}},
      "checked_locations": [], "missing_locations": [69696968, 69696969]}],
    [{"cmd": "PrintJSON", "type": "ItemSend", "receiving": 1, "item": {"item": 69696968, "location": 69696968, "player": 2, "flags": 1},
      "data": [{"type": "player_id", "text": "2"}, {"text": " sent "}, {"type": "item_id", "text": "69696968", "player": 1, "flags": 1},
               {"text": " to "}, {"type": "player_id", "text": "1"}, {"text": " ("}, {"type": "location_id", "text": "69696968", "player": 2}, {"text": ")"}]}],
    [{"cmd": "Bounced", "tags": ["DeathLink"], "data": {"time": 1.0, "source": "Fahad", "cause": "Fahad fell"}}],
    [{"cmd": "RoomUpdate", "checked_locations": [69696968]}],
    [{"cmd": "PrintJSON", "type": "Goal", "data": [{"type": "player_id", "text": "2"}, {"text": " has completed their goal."}]}],
]


def _feed(packets, **kw):
    ws = FakeWS(packets)
    f = roomfeed.RoomFeed("archipelago.gg", 38281, "Mishal", connect=lambda: ws, **kw)
    f.stop_flag.set()  # one pass, no reconnect loop
    f.ws = ws
    try:
        while True:
            for p in json.loads(ws.recv_text()):
                f._handle(p)
    except ConnectionError:
        pass
    return f, ws


def test_feed_reads_items_deaths_and_my_progress():
    f, ws = _feed(ROOM)
    connect = next(p for p in ws.sent if p["cmd"] == "Connect")
    assert connect["tags"] == ["TextOnly", "DeathLink", "MyReadyAP"] and connect["items_handling"] == 0 and connect["name"] == "Mishal"
    snap = f.snapshot()
    texts = [e["text"] for e in snap["events"]]
    assert "Fahad sent Button Activation to Mishal (The Item on the Desk)" in texts
    item = next(e for e in snap["events"] if e["kind"] == "item")
    assert item["to_me"] and not item["from_me"] and item["sender"] == "Fahad"
    assert any(e["kind"] == "death" and e["text"] == "☠ Fahad مات: Fahad fell" for e in snap["events"])
    assert snap["deaths"] == {"Fahad": 1}
    assert snap["progress"] == {"Mishal": {"done": 1, "total": 2, "goal": False}}
    assert any(e["kind"] == "goal" for e in snap["events"])
    assert [e["i"] for e in f.snapshot(since=2)["events"]] == list(range(2, len(snap["events"])))


def test_refused_login_is_reported():
    f, _ = _feed(ROOM[:2] + [[{"cmd": "ConnectionRefused", "errors": ["InvalidSlot"]}]])
    assert f.status == "refused" and "InvalidSlot" in f.error


def test_progress_for_everyone_from_the_archipelago_tracker():
    api = {
        "https://archipelago.gg/api/static_tracker/TRK": {"player_locations_total": [
            {"team": 0, "player": 1, "total_locations": 20}, {"team": 0, "player": 2, "total_locations": 10}]},
        "https://archipelago.gg/api/tracker/TRK": {
            "aliases": [{"team": 0, "player": 1, "alias": "Mishal"}, {"team": 0, "player": 2, "alias": "Fahad"}],
            "player_checks_done": [{"team": 0, "player": 1, "locations": [1, 2, 3, 4, 5]},
                                   {"team": 0, "player": 2, "locations": list(range(10))}],
            "player_status": [{"team": 0, "player": 1, "status": 20}, {"team": 0, "player": 2, "status": 30}]},
    }
    f = roomfeed.RoomFeed("archipelago.gg", 1, "Mishal", tracker="TRK", get_json=api.__getitem__)
    f.stop_flag.wait = lambda t: True  # one round
    f._track()
    assert f.snapshot()["progress"] == {"Mishal": {"done": 5, "total": 20, "goal": False},
                                        "Fahad": {"done": 10, "total": 10, "goal": True}}


def test_player_view_shows_checks_and_items_that_came_back():
    api = {
        "https://archipelago.gg/api/static_tracker/TRK": {"player_locations_total": [
            {"team": 0, "player": 1, "total_locations": 20}, {"team": 0, "player": 2, "total_locations": 10}]},
        "https://archipelago.gg/api/tracker/TRK": {
            "aliases": [{"team": 0, "player": 1, "alias": "Mishal"}, {"team": 0, "player": 2, "alias": "Fahad"}],
            "player_checks_done": [{"team": 0, "player": 2, "locations": [101, 102]}],
            "player_items_received": [{"team": 0, "player": 2, "items": [[7, 5, 1, 1], [8, 101, 2, 0], [7, 9, 1, 1]]}],
            "player_status": []},
    }
    f = roomfeed.RoomFeed("archipelago.gg", 1, "Mishal", tracker="TRK", get_json=api.__getitem__)
    f.players = {1: "Mishal", 2: "Fahad"}
    f.games = {1: "Clique", 2: "Sekiro"}
    f.items = {"Sekiro": {7: "Prosthetic Tool", 8: "Gatehouse Key"}}
    f.locations = {"Sekiro": {101: "AR: Gatehouse Key", 102: "HE: Chest"}}
    f.stop_flag.wait = lambda t: True
    f._track()
    v = f.player_view("Fahad")
    assert v["game"] == "Sekiro" and v["done"] == 2 and v["total"] == 10 and v["full"] and not v["me"]
    assert v["received"] == {"Prosthetic Tool": 2, "Gatehouse Key": 1}
    assert sorted(c["name"] for c in v["checked"]) == ["AR: Gatehouse Key", "HE: Chest"]
    # an item line heard in the room counts even before the website catches up
    f._print({"type": "ItemSend", "receiving": 2, "item": {"item": 8, "location": 5, "player": 1, "flags": 1},
              "data": [{"text": "x"}]})
    assert f.player_view("Fahad")["received"]["Gatehouse Key"] == 1
    f._print({"type": "ItemSend", "receiving": 2, "item": {"item": 8, "location": 6, "player": 1, "flags": 1},
              "data": [{"text": "x"}]})
    assert f.player_view("Fahad")["received"]["Gatehouse Key"] == 2


def test_room_link_finds_the_port_and_wakes_the_room():
    woke = []
    api = {"https://archipelago.gg/api/room_status/AbC-123": {"last_port": 51234, "tracker": "/tracker/TrK9",
                                                              "players": [["Mishal", "Celeste (Open World)"], ["Fahad", "DOOM 1993"]]}}
    room = roomfeed.resolve_room_link("https://archipelago.gg/room/AbC-123", api.__getitem__, woke.append)
    assert room == {"host": "archipelago.gg", "port": "51234", "room": "AbC-123", "tracker": "TrK9",
                    "players": [{"name": "Mishal", "game": "Celeste (Open World)"}, {"name": "Fahad", "game": "DOOM 1993"}]}
    assert woke == ["https://archipelago.gg/room/AbC-123"]
    assert parse_room("  https://archipelago.gg/room/AbC-123 ", resolve=lambda t: {"host": "h", "port": "1"}) == {"host": "h", "port": "1"}
    assert parse_room("archipelago.gg:38281") == {"host": "archipelago.gg", "port": "38281"}


# ---------- death counter: shared real totals (free deaths included), kept per multiworld ----------

def test_death_counter_merges_shared_totals_and_survives_restarts(tmp_path):
    store = tmp_path / "deaths.json"
    room = [[{"cmd": "RoomInfo", "games": ["Clique"], "seed_name": "SEED1"}]] + ROOM[1:3] + [
        [{"cmd": "Bounced", "tags": ["DeathLink"], "data": {"source": "Fahad"}}],
        [{"cmd": "Bounced", "tags": ["MyReadyAP"], "data": {"kind": "deaths", "source": "Fahad", "deaths": 5}}],
        [{"cmd": "Bounced", "tags": ["MyReadyAP"], "data": {"kind": "deaths", "source": "Mishal", "deaths": 99}}],  # nobody speaks for me
        [{"cmd": "Bounced", "tags": ["MyReadyAP"], "data": {"kind": "deaths", "source": "X", "deaths": "lots"}}],  # junk
    ]
    f, ws = _feed(room, store=store)
    assert f.death_counts() == {"Fahad": 5}
    f.status, f.ws = "connected", ws
    f.record_my_death(); f.record_my_death()  # two free deaths the relay kept home
    assert f.death_counts() == {"Fahad": 5, "Mishal": 2}
    shared = [p for p in ws.sent if p.get("cmd") == "Bounce" and p["data"].get("kind") == "deaths"]
    assert shared[-1]["data"] == {"kind": "deaths", "source": "Mishal", "deaths": 2} and shared[-1]["tags"] == ["MyReadyAP"]
    assert any(p.get("cmd") == "Bounce" and p["data"].get("kind") == "deaths?" for p in ws.sent)  # asked the others
    # the app restarts: same seed, the counts come back
    f2, _ = _feed([[{"cmd": "RoomInfo", "games": [], "seed_name": "SEED1"}]], store=store)
    assert f2.death_counts() == {"Fahad": 5, "Mishal": 2}
    f3, _ = _feed([[{"cmd": "RoomInfo", "games": [], "seed_name": "OTHER"}]], store=store)
    assert f3.death_counts() == {}  # a new multiworld starts at zero


def test_free_deaths_show_in_everyones_log():
    """A free death never reaches the room as Death Link: my log shows it, and the other apps get it."""
    room = ROOM[:3] + [
        [{"cmd": "Bounced", "tags": ["MyReadyAP"], "data": {"kind": "death", "source": "Fahad", "cause": "Fahad  was\nshot", "free": True}}],
        [{"cmd": "Bounced", "tags": ["MyReadyAP"], "data": {"kind": "death", "source": "Mishal", "cause": "fake"}}],  # not about me
        [{"cmd": "Bounced", "tags": ["DeathLink"], "data": {"source": "Sara"}}],  # no cause given
    ]
    f, ws = _feed(room)
    texts = [e["text"] for e in f.snapshot()["events"] if e["kind"] == "death"]
    assert texts == ["🛟 Fahad مات (موتة مجانية، ما انرسلت للشباب): Fahad was shot", "☠ Sara مات"]
    f.status, f.ws = "connected", ws
    f.record_my_death(sent=False, cause="Mishal fell into lava")
    assert f.snapshot()["events"][-1]["text"] == "🛟 Mishal مات (موتة مجانية، ما انرسلت للشباب): Mishal fell into lava"
    shared = [p["data"] for p in ws.sent if p.get("cmd") == "Bounce" and p["data"].get("kind") == "death"]
    assert shared == [{"kind": "death", "source": "Mishal", "cause": "Mishal fell into lava", "free": True}]
    f.record_my_death(sent=True, cause="sent one")  # the room hears this one as Death Link: no extra log line
    assert len([p for p in ws.sent if p.get("cmd") == "Bounce" and p["data"].get("kind") == "death"]) == 1


def test_server_chatter_stays_out_of_the_log():
    """Join/Part (every client and app reconnect), tag changes and the tutorial line are noise."""
    noise = [[{"cmd": "PrintJSON", "type": t, "data": [{"text": t}]}] for t in ("Join", "Part", "TagsChanged", "Tutorial")]
    f, _ = _feed(ROOM[:3] + noise + ROOM[3:4])
    kinds = [e["kind"] for e in f.snapshot()["events"]]
    texts = " ".join(e["text"] for e in f.snapshot()["events"])
    assert not any(t in texts for t in ("Join", "Part", "TagsChanged", "Tutorial"))
    assert kinds.count("item") == 1
    # a reconnect doesn't add another "connected" line
    f._handle(ROOM[2][0])
    assert [e["text"] for e in f.snapshot()["events"]].count("✔ متصل بالروم") == 1


def test_hints_from_the_rooms_data_storage():
    """The room keeps every hint in _read_hints_<team>_<slot>; the feed reads and follows it."""
    hints = [
        {"receiving_player": 1, "finding_player": 2, "item": 69696968, "location": 69696969, "found": False, "item_flags": 1, "entrance": ""},
        {"receiving_player": 2, "finding_player": 1, "item": 69696969, "location": 69696968, "found": True, "item_flags": 0, "entrance": ""},
    ]
    room = [[{"cmd": "RoomInfo", "games": ["Clique"], "hint_cost": 50}]] + ROOM[1:2] + [
        [dict(ROOM[2][0], hint_points=3)],
        [{"cmd": "Retrieved", "keys": {"_read_hints_0_1": hints[:1]}}],
        [{"cmd": "SetReply", "key": "_read_hints_0_1", "value": hints}],
        [{"cmd": "RoomUpdate", "hint_points": 4, "checked_locations": [69696968]}],
    ]
    f, ws = _feed(room)
    asked = [p for p in ws.sent if p["cmd"] in ("Get", "SetNotify") and "_read_hints_0_1" in p["keys"]]
    assert [p["keys"] for p in asked] == [["_read_hints_0_1"], ["_read_hints_0_1"]]
    h = f.snapshot()["hints"]
    assert h["mine"] == [{"item": "Button Activation", "location": "The Big Red Button", "found": False, "finder": "Fahad",
                          "receiver": "Mishal", "entrance": "", "important": True, "game": "Clique",
                          "place": {"area": "", "place": "The Big Red Button", "means": ""}}]
    assert h["theirs"][0]["item"] == "Feeling of Satisfaction" and h["theirs"][0]["receiver"] == "Fahad" and h["theirs"][0]["found"]
    assert h["points"] == 4 and h["cost"] == 1   # 50% of my 2 locations
    assert f.hint_items() == ["Button Activation", "Feeling of Satisfaction"]
    assert f.my_checked == {69696968}             # a RoomUpdate with points still updates checks


def _pj(t, slot, text, tags=None):
    p = {"cmd": "PrintJSON", "type": t, "team": 0, "slot": slot, "data": [{"text": text}]}
    if tags is not None:
        p["tags"] = tags
    return [p]


def test_my_game_connecting_and_dropping_is_noticed():
    """The server's Join/Part lines for my slot say when MY GAME (not this watcher) comes and goes."""
    room = ROOM[:3] + [
        _pj("Join", 1, "Mishal (Team #1) viewing Clique has joined. Client(0.6.0), ['TextOnly'].", ["TextOnly"]),
        _pj("Join", 2, "Fahad (Team #1) playing Clique has joined. Client(0.6.0), ['AP'].", ["AP"]),
    ]
    f, _ = _feed(room)
    assert f.snapshot()["game_link"]["state"] == "unknown"       # only the watcher and somebody else so far
    f._handle(_pj("Join", 1, "Mishal (Team #1) playing Clique has joined. Client(0.6.0), ['AP', 'DeathLink'].", ["AP", "DeathLink"])[0])
    assert f.snapshot()["game_link"]["state"] == "playing"
    f._handle(_pj("Part", 1, "Mishal (Team #1) has stopped viewing the game. Client(0.6.0), ['TextOnly'].")[0])
    assert f.snapshot()["game_link"]["state"] == "playing"       # a viewer leaving is not the game
    f._handle(_pj("Part", 1, "Mishal (Team #1) has left the game. Client(0.6.0), ['AP'].")[0])
    snap = f.snapshot()
    assert snap["game_link"]["state"] == "lost" and snap["game_link"]["since"] > 0
    conn = [e for e in snap["events"] if e["kind"] == "conn"]
    assert [e["state"] for e in conn] == ["playing", "lost"]
    assert not any("has joined" in e["text"] or "has left" in e["text"] for e in snap["events"])  # still no chatter


def test_hints_and_command_results_are_marked():
    hint = [{"cmd": "PrintJSON", "type": "Hint", "receiving": 1, "found": False,
             "item": {"item": 69696968, "location": 69696969, "player": 2, "flags": 1},
             "data": [{"text": "[Hint]: Mishal's Button Activation is at The Big Red Button in Fahad's World."}]}]
    res = [{"cmd": "PrintJSON", "type": "CommandResult", "data": [{"text": "You have 2 missing locations."}]}]
    f, _ = _feed(ROOM[:3] + [hint, res])
    ev = f.snapshot()["events"]
    h = next(e for e in ev if e["kind"] == "hint")
    assert h["to_me"] and not h["from_me"] and h["found"] is False
    assert any(e["kind"] == "cmd" and "missing" in e["text"] for e in ev)


def test_progress_keeps_players_with_no_checks_and_my_live_numbers():
    api = {
        "https://archipelago.gg/api/static_tracker/TRK": {"player_locations_total": [
            {"team": 0, "player": 1, "total_locations": 2}, {"team": 0, "player": 2, "total_locations": 10}]},
        "https://archipelago.gg/api/tracker/TRK": {
            "aliases": [{"team": 0, "player": 1, "alias": "Mishal"}, {"team": 0, "player": 2, "alias": None}],
            "player_checks_done": [{"team": 0, "player": 1, "locations": []}],   # Fahad has none: not listed
            "player_status": []},
    }
    f, _ = _feed(ROOM[:3] + [[{"cmd": "RoomUpdate", "checked_locations": [69696968]}]],
                 tracker="TRK", get_json=api.__getitem__)
    f.stop_flag.clear()                    # _feed stops the reconnect loop; the tracker loop runs one round
    f.stop_flag.wait = lambda t: True
    f._track()
    snap = f.snapshot()
    assert snap["progress"]["Fahad"] == {"done": 0, "total": 10, "goal": False}       # still shown, by slot name
    assert snap["progress"]["Mishal"] == {"done": 1, "total": 2, "goal": False}       # live from the room, not 0
    assert snap["progress_why"] == ""


def test_progress_says_why_it_is_empty():
    f, _ = _feed(ROOM[:2])
    assert f.snapshot()["progress_why"] == "no_link"
    def boom(url):
        raise OSError("timed out")
    g = roomfeed.RoomFeed("archipelago.gg", 1, "Mishal", tracker="TRK", get_json=boom)
    g.stop_flag.wait = lambda t: True
    g._track()
    assert g.snapshot()["progress_why"] == "error"


def test_each_feed_has_its_own_id():
    """Play on another room starts a new feed whose events start at 0 again: the page must notice."""
    a, _ = _feed(ROOM[:3])
    b, _ = _feed(ROOM[:3])
    assert a.snapshot()["id"] and a.snapshot()["id"] != b.snapshot()["id"]


def test_first_check_after_the_game_connects_is_noticed():
    """'Connected but not randomized' (the Cuphead bug) shows as: playing, 0 checks. The first check says all is well."""
    f, _ = _feed(ROOM[:3])
    f._handle(_pj("Join", 1, "Mishal (Team #1) playing Clique has joined. Client(0.6.0), ['AP'].", ["AP"])[0])
    assert f.snapshot()["game_link"]["checks"] == 0
    f._handle({"cmd": "RoomUpdate", "checked_locations": [69696968]})
    f._handle({"cmd": "RoomUpdate", "checked_locations": [69696969]})
    snap = f.snapshot()
    assert snap["game_link"]["checks"] == 2
    assert [e["text"] for e in snap["events"] if e.get("state") == "checked"] == ["أول تشيك من لعبتك وصل: كل شي تمام"]


def test_checks_reveal_a_game_that_connected_before_the_watcher():
    f, _ = _feed(ROOM[:3])
    assert f.snapshot()["game_link"]["state"] == "unknown"
    f._handle({"cmd": "RoomUpdate", "checked_locations": [69696968]})
    gl = f.snapshot()["game_link"]
    assert gl["state"] == "playing" and gl["checks"] == 1


def test_a_room_that_slept_is_followed_to_its_new_port():
    tried, moved = [], []
    f = None

    def connect():
        tried.append(f.port)
        if len(tried) >= 4:
            f.stop_flag.set()
        raise ConnectionError("refused")
    f = roomfeed.RoomFeed("archipelago.gg", 40000, "Mishal", connect=connect, room_id="AbC",
                          resolve=lambda link: {"host": "archipelago.gg", "port": "50001"},
                          on_port=lambda old, new: moved.append((old, new)))
    f.stop_flag.wait = lambda t: f.stop_flag.is_set()
    f._run()
    assert tried[:2] == [40000, 40000] and 50001 in tried[2:]   # after two misses it asks the room link
    assert moved == [(40000, 50001)]
    assert any("بورت جديد" in e["text"] for e in f.snapshot()["events"])


def test_free_hints_at_start_per_boss_and_every_few_important_checks():
    """Each app gives its own slot free hints: the room's rules (data storage, default set by the first app),
    a LocationScouts of my important unfound locations with create_as_hint=2 (no points), and the count kept
    in the room so a restart gives nothing twice."""
    names = {"Boss: Big Bad - boss drop": 1, "Chest A": 2, "Chest B": 3, "Chest C": 4, "Chest D": 5, "Chest E": 6}
    room = [[{"cmd": "RoomInfo", "games": ["G"], "seed_name": "S1"}],
            [{"cmd": "DataPackage", "data": {"games": {"G": {"item_name_to_id": {"Key": 10}, "location_name_to_id": names}}}}],
            [{"cmd": "Connected", "team": 0, "slot": 1, "players": [{"slot": 1, "name": "Mishal"}],
              "slot_info": {"1": {"name": "Mishal", "game": "G"}}, "checked_locations": [],
              "missing_locations": [1, 2, 3, 4, 5, 6]}],
            [{"cmd": "Retrieved", "keys": {"_read_hints_0_1": [], "MyReadyAP_rules_0": {"start": 2, "per_boss": 1, "per_progress": 5},
                                           "MyReadyAP_free_0_1": None}}],
            [{"cmd": "LocationInfo", "locations": [{"item": 10, "location": l, "player": 1, "flags": 1 if l != 6 else 0}
                                                    for l in names.values()]}]]
    f, ws = _feed(room)
    sent = ws.sent
    rules_set = next(p for p in sent if p["cmd"] == "Set" and p["key"] == "MyReadyAP_rules_0")
    assert rules_set["operations"] == [{"operation": "default", "value": None}]
    scout_all = next(p for p in sent if p["cmd"] == "LocationScouts")
    assert scout_all["create_as_hint"] == 0 and scout_all["locations"] == [1, 2, 3, 4, 5, 6]
    free = [p for p in sent if p["cmd"] == "LocationScouts" and p["create_as_hint"] == 2]
    assert len(free) == 1 and len(free[0]["locations"]) == 2 and 6 not in free[0]["locations"]  # 2 at start, important only
    add = next(p for p in sent if p["cmd"] == "Set" and p["key"] == "MyReadyAP_free_0_1")
    assert add["operations"] == [{"operation": "add", "value": 2}] and f.free_given == 2
    f._handle({"cmd": "LocationInfo", "locations": []})  # nothing more owed: nothing more sent
    assert len([p for p in ws.sent if p["cmd"] == "LocationScouts" and p["create_as_hint"] == 2]) == 1
    # beating the boss earns one more
    f._handle({"cmd": "RoomUpdate", "checked_locations": [1]})
    free = [p for p in ws.sent if p["cmd"] == "LocationScouts" and p["create_as_hint"] == 2]
    assert len(free) == 2 and len(free[1]["locations"]) == 1 and 1 not in free[1]["locations"]
    view = f.hint_view()["free"]
    assert view["given"] == 3 and view["bosses"] == 1 and view["progress"] == 1 and view["next_progress"] == 4
    # a restart: the room says 3 were given already, so nothing new
    g, ws2 = _feed(room[:3] + [[{"cmd": "Retrieved", "keys": {"MyReadyAP_rules_0": {"start": 2, "per_boss": 1, "per_progress": 5},
                                                             "MyReadyAP_free_0_1": 3}}]] + room[4:])
    assert not [p for p in ws2.sent if p["cmd"] == "LocationScouts" and p["create_as_hint"] == 2]


def test_the_hosts_app_writes_its_free_hint_rules():
    f = roomfeed.RoomFeed("archipelago.gg", 38281, "Mishal", connect=lambda: None)
    f.host_rules = {"start": 5, "per_boss": 0, "per_progress": 0}
    ws = FakeWS(ROOM[:3])
    f.ws, f.stop_flag = ws, f.stop_flag
    f.stop_flag.set()
    try:
        while True:
            for p in json.loads(ws.recv_text()):
                f._handle(p)
    except ConnectionError:
        pass
    sets = [p for p in ws.sent if p["cmd"] == "Set" and p["key"] == "MyReadyAP_rules_0"]
    assert sets[-1]["operations"] == [{"operation": "replace", "value": {"start": 5, "per_boss": 0, "per_progress": 0}}]


def test_a_stuck_player_gets_a_free_hint():
    f = roomfeed.RoomFeed("archipelago.gg", 38281, "Mishal", connect=lambda: None)
    f.rules = {"start": 0, "per_boss": 0, "per_progress": 0, "stuck_minutes": 10}
    f.game_state, f.game_since, f.last_progress = "playing", 1000.0, 1000.0
    called = []
    f._free_hints = lambda: called.append(1)
    f._stuck_tick(now=1000 + 9 * 60)
    assert f.stuck_bonus == 0
    f._stuck_tick(now=1000 + 10 * 60)
    assert f.stuck_bonus == 1 and called and f.free_earned()["earned"] == 1
    f.game_state = "lost"  # the game is off: no clock
    f._stuck_tick(now=1000 + 60 * 60)
    assert f.stuck_bonus == 1


# ---------- «ليش أنا عالق؟» and «وزّع أغراضه» ----------

def _stuck_feed():
    f = roomfeed.RoomFeed("h", 1, "Mishal")
    f.status, f.my_slot, f.team = "connected", 1, 0
    f.players = {1: "Mishal", 2: "Fahad"}
    f.games = {1: "Sekiro", 2: "Cuphead"}
    f.items = {"Sekiro": {7: "Gatehouse Key", 8: "Mortal Blade"}}
    f.locations = {"Cuphead": {50: "Isle 1: Coin"}, "Sekiro": {60: "AR: Chest"}}
    f.my_checked, f.my_missing = {60}, {61, 62, 63}
    f.hint_cost, f.hint_points = 10, 5
    f.said = []
    f.say = f.said.append
    return f


def test_stuck_says_who_has_my_hinted_item():
    f = _stuck_feed()
    f.hints = [{"receiving_player": 1, "finding_player": 2, "item": 7, "location": 50, "found": False, "item_flags": 1}]
    r = f.stuck_help(["Gatehouse Key"])
    assert r["who"] == "Fahad" and r["item"] == "Gatehouse Key" and r["place"] == "Isle 1: Coin" and not f.said
    assert "Fahad" not in r["text"]  # the sentence stays Arabic; names go in their own rows


def test_stuck_asks_a_hint_for_the_next_missing_key_item():
    f = _stuck_feed()
    f.seen_items = {"Mishal": {"Gatehouse Key": 1}}  # already got this one
    r = f.stuck_help(["Gatehouse Key", "Mortal Blade"])
    assert r["asked"] and f.said == ["!hint Mortal Blade"]
    f.hint_points = 0
    r = f.stuck_help(["Mortal Blade"])
    assert not r.get("asked") and "نقاط" in r["text"]
    f.game_state = "lost"
    assert f.stuck_help(["Mortal Blade"])["kind"] == "bad"


def test_other_players_leaving_is_followed():
    f = _stuck_feed()
    f._print({"type": "Join", "slot": 2, "tags": ["AP"], "data": [{"text": "Fahad (Team #1) playing Cuphead has joined."}]})
    assert f.player_view("Fahad")["link"]["state"] == "playing"
    f._print({"type": "Part", "slot": 2, "data": [{"text": "Fahad (Team #1) has left the game."}]})
    assert f.player_view("Fahad")["link"]["state"] == "lost"
    f._print({"type": "Release", "slot": 2, "data": [{"text": "Fahad has released all remaining items."}]})
    assert f.player_view("Fahad")["released"]


def test_release_for_signs_in_as_the_friend_and_says_release():
    sent = []

    def script(conn):
        conn.sendall(_frame(0x1, json.dumps([{"cmd": "RoomInfo", "games": []}]).encode()))
        sent.append(json.loads(_read_client_frame(conn)[1]))
        conn.sendall(_frame(0x1, json.dumps([{"cmd": "Connected", "slot": 2, "team": 0, "players": []}]).encode()))
        sent.append(json.loads(_read_client_frame(conn)[1]))
        conn.sendall(_frame(0x1, json.dumps([{"cmd": "PrintJSON", "type": "Release", "slot": 2,
                                              "data": [{"text": "Fahad released"}]}]).encode()))
    host, port = _ws_server(script)
    f = _stuck_feed()
    f._connect = lambda: roomfeed.WebSocket(host, port, False)
    r = f.release_for("Fahad")
    assert r["ok"] and sent[0][0]["name"] == "Fahad" and sent[0][0]["tags"] == ["TextOnly"]
    assert sent[1] == [{"cmd": "Say", "text": "!release"}]
    import pytest
    with pytest.raises(ValueError):
        f.release_for("Mishal")
