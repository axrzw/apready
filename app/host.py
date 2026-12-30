"""Host side: install every needed apworld, generate the seed, open the upload page."""
import json
import re
import shutil
import subprocess
import sys
import webbrowser

from . import recipes as rec
from .paths import ap_dir, load_settings, players_dir, save_settings
from .runner import Task, context, ensure_archipelago, run_step

UPLOAD_URL = "https://archipelago.gg/uploads"

# The room's rules, chosen on the host page. Archipelago bakes host.yaml's server_options into the seed and
# archipelago.gg runs the room with them, so they are written there just before generating.
#  - hint_cost: % of a player's locations one !hint costs (Archipelago's default 10 = 1 hint per ~100 checks in
#    Elden Ring); location_check_points: points per check.
#  - open_commands: !release / !collect / !remaining for everyone at any time (Archipelago's default: only
#    after your goal, so "the command does nothing").
#  - free_*: the app's own free hints (roomfeed.FREE_RULES), handed to the room by the host's app.
ROOM_RULES = {"hint_cost": 5, "check_points": 1, "open_commands": True,
              "free_start": 2, "free_per_boss": 1, "free_per_progress": 5, "free_stuck_minutes": 12}


def room_rules(settings: dict = None) -> dict:
    r = dict(ROOM_RULES)
    for k, v in ((settings or {}).get("room_rules") or {}).items():
        if k in r and type(v) is type(r[k]):
            r[k] = v
    r["hint_cost"] = max(0, min(100, r["hint_cost"]))
    r["check_points"] = max(1, min(10, r["check_points"]))
    for k in ("free_start", "free_per_boss", "free_per_progress"):
        r[k] = max(0, min(20, r[k]))
    r["free_stuck_minutes"] = max(0, min(50, r["free_stuck_minutes"]))
    return r


def free_rules(rules: dict) -> dict:
    return {"start": rules["free_start"], "per_boss": rules["free_per_boss"], "per_progress": rules["free_per_progress"],
            "stuck_minutes": rules["free_stuck_minutes"]}


def server_options(rules: dict) -> dict:
    mode = "auto-enabled" if rules["open_commands"] else "auto"
    return {"hint_cost": rules["hint_cost"], "location_check_points": rules["check_points"],
            "release_mode": mode, "collect_mode": mode,
            "remaining_mode": "enabled" if rules["open_commands"] else "goal"}


def write_server_options(host_yaml, opts: dict) -> None:
    """Set these keys under `server_options:` in Archipelago's host.yaml, keeping everything else (comments too).
    No file yet (Archipelago never ran): a file with just this block; Archipelago fills in the rest."""
    write_host_options(host_yaml, "server_options", opts)


def write_host_options(host_yaml, section: str, opts: dict) -> None:
    """Set keys under one top-level `section:` of host.yaml (recipe step host_yaml: hades_options.styx_scribe_path)."""
    from pathlib import Path
    host_yaml = Path(host_yaml)
    val = lambda v: str(v).lower() if isinstance(v, bool) else str(v) if isinstance(v, int) else f'"{v}"'
    lines = host_yaml.read_text(encoding="utf-8").splitlines() if host_yaml.exists() else []
    start = next((i for i, l in enumerate(lines) if re.match(rf"^{re.escape(section)}:\s*(#.*)?$", l)), None)
    if start is None:
        lines += [f"{section}:"]
        start = len(lines) - 1
    end = start + 1
    while end < len(lines) and (not lines[end].strip() or lines[end].startswith((" ", "\t", "#"))):
        end += 1
    todo = dict(opts)
    for i in range(start + 1, end):
        m = re.match(r"^(\s+)([A-Za-z_]+):", lines[i])
        if m and m.group(2) in todo:
            lines[i] = f"{m.group(1)}{m.group(2)}: {val(todo.pop(m.group(2)))}"
    while end > start + 1 and not lines[end - 1].strip():
        end -= 1
    lines[end:end] = [f"  {k}: {val(v)}" for k, v in todo.items()]
    host_yaml.write_text("\n".join(lines) + "\n", encoding="utf-8")
WEBHOST = "https://archipelago.gg"


def scan_players(all_recipes: dict) -> list:
    by_game = {r["game"]: r for r in all_recipes.values() if not r.get("no_room")}  # a recon recipe shares the game name
    out = []
    for f in sorted(players_dir().glob("*.y*ml")):
        text = f.read_text(encoding="utf-8", errors="ignore")
        game = rec.game_of_yaml(text)
        r = by_game.get(game)
        out.append({"file": f.name, "game": game, "recipe": r["id"] if r else None,
                    "name": _yaml_field(text, "name"),
                    # Death Link as written for this game (our files say `true`/`false`; weights count as on if `true` is there)
                    "death_link": _dl_on(text, (r or {}).get("death_link_key", "death_link")),
                    "calamity": bool(re.search(r"^\s+calamity:\s*['\"]?(true|on)\b", text, re.M)),
                    # «خلها عند الشباب» / the challenge level: how many of this player's items must come from the others
                    "friends_items": _list_len(text, "non_local_items")})
    return out


def _list_len(text: str, key: str) -> int:
    m = re.search(rf"^\s+{re.escape(key)}:\s*(\[.*\])\s*$", text, re.M)
    if not m:
        return 0
    try:
        v = json.loads(m.group(1))
    except ValueError:
        return m.group(1).count(",") + 1
    return len(v) if isinstance(v, list) else 0


def _yaml_field(text: str, key: str):
    m = re.search(rf"^{re.escape(key)}:\s*['\"]?([^'\"\n]+?)['\"]?\s*$", text, re.M)
    return m.group(1).strip() if m else None


def _dl_on(text: str, key) -> bool:
    if not key:
        return False
    m = re.search(rf"^\s+{re.escape(key)}:\s*(.*)$", text, re.M)
    if not m:
        return False
    v = m.group(1).strip().strip("'\"").lower()
    if v in ("true", "on", "1", "yes") or (v.isdigit() and int(v) > 0):  # a percent (Slay the Spire: 50) = on
        return True
    if v and v not in ("false", "off", "0", "no", "disabled", "none", "random") and not v.startswith(("{", "[")):
        return True  # a Death Link choice by name (Ori: partial / full)
    if v == "":  # weights on the next lines: on if any truthy choice has weight
        tail = text[m.end():].splitlines()[:4]
        return any(re.match(r"\s+['\"]?(true|on)['\"]?:\s*[1-9]", t) for t in tail)
    return False


def explain_failure(output: str, players: list) -> str:
    """Generation failed: say whose file it is (Archipelago names the player or the file) and keep the tail."""
    lines = [l for l in output.splitlines() if l.strip()]
    tail = "\n".join(lines[-12:])
    text = output.lower()
    guilty = [p for p in players
              if (p.get("name") and re.search(rf"\b{re.escape(p['name'].lower())}\b", text)) or p["file"].lower() in text]
    hint = ""
    if "already registered" in text:
        hint = "لعبة مركّب لها ملف apworld مرتين (في custom_worlds وفي worlds). احذف النسخة القديمة من custom_worlds."
    elif "no world found" in text or "game" in text and "not found" in text:
        hint = "لعبة في ملفات الشباب ما لها apworld عندك. اضغط ولّد مرة ثانية (البرنامج يركّبه) أو شيك اسم اللعبة."
    elif "misplaced prog" in text:  # Elden Ring's own check on an unlucky seed; its author's advice: generate again
        hint = ("حظ التوزيع كان سيئ هالمرة. اضغط ولّد مرة ثانية. لو تكرر: خله يزيد «الأماكن المهمة» في خيارات Elden Ring "
                "(البوسات والصناديق) ويخلي «أغراض الشباب المفيدة في الأماكن المهمة» شغال.")
    elif "fillerror" in text or "no more spots to place" in text or "not enough locations" in text:
        # the place for every item could not be found: usually many items forced «عند الشباب» / «في عالمك»
        # (non_local_items / local_items) in a small room, or start_inventory/plando that cut a game's sphere 1
        hint = ("ما لقى مكان لكل الأغراض. غالباً واحد حاط «مستوى التحدي» على تحدي أو حاط أغراض كثير في «خلها عند الشباب» "
                "أو «خلها في عالمك»، والروم صغير. رجّع المستوى «عادي» لصاحب الملف وولّد مرة ثانية.")
    elif "version" in text and ("requires" in text or "newer" in text):
        hint = "نسخة Archipelago أو apworld مختلفة عن اللي سوّى الملف. خل الكل يحدّث البرنامج."
    who = ""
    if len(guilty) == 1:
        g = guilty[0]
        who = f"المشكلة في ملف {g.get('name') or g['file']} ({g.get('game') or '؟'}). خله يغيّر خياراته ويرسله مرة ثانية، أو احذفه وولّد بدونه."
    elif guilty:
        who = "المشكلة في ملفات: " + "، ".join(g.get("name") or g["file"] for g in guilty)
    head = "التوليد فشل. " + " ".join(x for x in (who, hint) if x)
    return head + "\n\n" + tail


TRIES = 4


def unlucky(output: str) -> bool:
    """A failure that another seed usually fixes (Nightreign: about 1 seed in 5), not a wrong option in a file."""
    text = output.lower()
    return any(x in text for x in ("already placed on locations", "misplaced prog", "fillerror", "no more spots to place",
                                   "entrancerandomizationerror"))


def generate(task: Task, all_recipes: dict):
    settings = load_settings()
    ensure_archipelago(task, settings)
    players = scan_players(all_recipes)
    if not players:
        raise RuntimeError("ما فيه ملفات YAML. حط ملفات الشباب في مجلد اللاعبين أول")
    unknown = [p["file"] for p in players if not p["recipe"]]
    if unknown:
        task.say("⚠ ألعاب ما عندنا لها وصفة (لازم الـ apworld حقها يكون مثبت يدوي): " + ", ".join(unknown))

    # every game in the seed needs its apworld on the host PC
    for rid in sorted({p["recipe"] for p in players if p["recipe"]}):
        r = all_recipes[rid]
        task.say(f"— apworld حق {r['name']}")
        ctx = context(r, settings)
        for step in r.get("apworld", []):
            run_step(step, ctx, settings, r, task)

    apd = ap_dir(settings)
    pdir = apd / "Players"
    pdir.mkdir(parents=True, exist_ok=True)
    for old in pdir.glob("*.y*ml"):
        old.unlink()
    for f in players_dir().glob("*.y*ml"):
        shutil.copy2(f, pdir / f.name)
    task.say(f"✔ نسخت {len(players)} ملف للاعبين")

    rules = room_rules(settings)
    try:  # the room's rules go into the seed: hint price, commands for everyone
        write_server_options(apd / "host.yaml", server_options(rules))
        task.say(f"✔ إعدادات الروم: الهنت بـ {rules['hint_cost']}%، الأوامر {'مفتوحة للكل' if rules['open_commands'] else 'بعد الهدف'}")
    except OSError as e:
        task.say(f"⚠ ما قدرت أكتب إعدادات الروم ({e}): الروم بيكون بإعدادات Archipelago العادية")

    exe = apd / ("ArchipelagoGenerate.exe" if sys.platform == "win32" else "ArchipelagoGenerate")
    out = apd / "output"
    before = set(out.glob("*.zip")) if out.exists() else set()
    task.say("… أولّد السيد")
    # output is shown in the app, so no console box; stdin closed so a "press enter" can't hang it
    for attempt in range(1, TRIES + 1):
        proc = subprocess.run([str(exe)], cwd=str(apd), capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              creationflags=0x08000000 if sys.platform == "win32" else 0)
        after = set(out.glob("*.zip")) if out.exists() else set()
        new = sorted(after - before, key=lambda p: p.stat().st_mtime)
        if (proc.returncode == 0 and new) or attempt == TRIES or not unlucky(proc.stdout + proc.stderr):
            break
        task.say(f"… التوزيع هالمرة ما ضبط (حظ)، أعيد لحالي ({attempt + 1} من {TRIES})")
    if proc.returncode != 0 or not new:
        raise RuntimeError(explain_failure(proc.stdout + proc.stderr, players))
    zipf = new[-1]
    task.say(f"✔ العالم جاهز: {zipf.name}")
    # upload it and open a room, the same two requests the website makes when you press its buttons
    try:
        task.say("… أرفعه في archipelago.gg وأفتح الروم")
        room = upload_and_open_room(zipf)
    except Exception as e:  # the website said no or is down: the old way still works
        task.say(f"⚠ ما قدرت أرفعه لحالي ({e}). ارفع الملف في الصفحة اللي انفتحت، وانسخ رابط الروم وارسله للشباب")
        if sys.platform == "win32":
            subprocess.Popen(["explorer", "/select,", str(zipf)])
        webbrowser.open(UPLOAD_URL)
        return {"zip": str(zipf), "room": ""}
    task.say(f"✔ الروم جاهز: {room}")
    remember_hosted(room)
    task.say("👉 انسخ الرابط وارسله للشباب. كل واحد يلصقه في البرنامج ويضغط يلا.")
    return {"zip": str(zipf), "room": room}


def remember_hosted(room: str) -> None:
    """Rooms this app opened: when the host watches one, its app hands the room the host's free hint rules."""
    m = re.search(r"/room/([A-Za-z0-9_-]+)", room or "")
    if not m:
        return
    s = load_settings()
    s["hosted_rooms"] = ([x for x in s.get("hosted_rooms", []) if x != m.group(1)] + [m.group(1)])[-20:]
    save_settings(s)


class _NoRedirect(__import__("urllib.request").request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def _multipart(field: str, path) -> tuple:
    import uuid
    boundary = "----MyReadyAP" + uuid.uuid4().hex
    data = path.read_bytes()
    body = (f"--{boundary}\r\nContent-Disposition: form-data; name=\"{field}\"; filename=\"{path.name}\"\r\n"
            "Content-Type: application/zip\r\n\r\n").encode() + data + f"\r\n--{boundary}--\r\n".encode()
    return body, f"multipart/form-data; boundary={boundary}"


def upload_and_open_room(zipf, opener=None) -> str:
    """POST the seed to archipelago.gg/uploads (-> 302 /seed/<id>), then /new_room/<id> (-> 302 /room/<id>).
    Same session cookie for both, like a browser. Returns the room link."""
    import http.cookiejar
    import urllib.error
    import urllib.request
    opener = opener or urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()), _NoRedirect)
    headers = {"User-Agent": "MyReadyAP"}

    def location(req):
        try:
            r = opener.open(req, timeout=120)
            body = r.read().decode("utf-8", "ignore")
        except urllib.error.HTTPError as e:
            if e.code in (301, 302, 303, 307, 308):
                return e.headers.get("Location", "")
            raise
        # no redirect: the page shows why (flash message), e.g. "Wrong Version detected"
        m = re.search(r'class="[^"]*flash[^"]*"[^>]*>\s*([^<]+)', body) or re.search(r"(Could not load multidata[^<]*)", body)
        raise RuntimeError(m.group(1).strip() if m else "الموقع ما قبل الملف")

    body, ctype = _multipart("file", zipf)
    seed = location(urllib.request.Request(UPLOAD_URL, data=body, headers={**headers, "Content-Type": ctype}))
    m = re.search(r"/seed/([A-Za-z0-9_\-]+)", seed)
    if not m:
        raise RuntimeError(f"رد غريب من الموقع: {seed}")
    room = location(urllib.request.Request(f"{WEBHOST}/new_room/{m.group(1)}", headers=headers))
    m = re.search(r"/room/([A-Za-z0-9_\-]+)", room)
    if not m:
        raise RuntimeError(f"رد غريب من الموقع: {room}")
    return f"{WEBHOST}/room/{m.group(1)}"
