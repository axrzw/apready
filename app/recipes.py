"""Load game recipes (recipes/*.json) and build player YAML files."""
import json
import re
from pathlib import Path

from .paths import base_dir

STEP_TYPES = {
    "github_release", "workshop", "manual", "copy", "write_file",
    "steam_launch", "run", "open_url", "apworld_builtin", "json_list_add", "json_list_remove", "ini_set", "thunderstore", "github_file",
    "save_slot_json", "room_file", "minecraft_server", "host_yaml",
}
PHASES = ("apworld", "install", "connect", "launch")


class RecipeError(ValueError):
    pass


def app_at_least(need: str) -> bool:
    """True for a dev run, or when this exe's release tag is need or newer (v1.3.0 >= 1.3.0)."""
    from ._version import VERSION
    def nums(v):
        m = re.match(r"v?(\d+)\.(\d+)\.(\d+)", v.strip())
        return tuple(int(x) for x in m.groups()) if m else None
    have, want = nums(VERSION), nums(need)
    return have is None or want is None or have >= want


def validate(r: dict, source: str = "") -> dict:
    for key in ("id", "name", "game", "steam_appid"):
        if key not in r:
            raise RecipeError(f"{source}: missing '{key}'")
    if not re.fullmatch(r"[a-z0-9_]{1,40}", str(r["id"])):  # the id becomes a folder name
        raise RecipeError(f"{source}: bad id '{r['id']}'")
    for phase in PHASES:
        for i, step in enumerate(r.get(phase, [])):
            t = step.get("type")
            if t not in STEP_TYPES:
                raise RecipeError(f"{source}: {phase}[{i}] unknown type '{t}'")
            if t in ("manual",) and "id" not in step:
                raise RecipeError(f"{source}: {phase}[{i}] manual step needs an 'id'")
            if t == "github_file" and not (re.fullmatch(r"[\w.-]+/[\w.-]+", str(step.get("repo", "")))
                                          and re.fullmatch(r"[\w./ -]+", str(step.get("path", ""))) and ".." not in step["path"]):
                raise RecipeError(f"{source}: {phase}[{i}] github_file needs repo 'owner/name' and a plain path")
            if step.get("when") and phase == "apworld":  # the host installs apworlds without anyone's choices
                raise RecipeError(f"{source}: {phase}[{i}] 'when' can't be used in the apworld phase")
            for k in (step.get("when") or {}):  # a step that only runs for some choices (Terraria + Calamity)
                if k not in {o.get("key") for o in r.get("options", [])}:
                    raise RecipeError(f"{source}: {phase}[{i}] 'when' names unknown option '{k}'")
    src = r.get("death_link_on_from")  # Death Link value taken from an option (Slay the Spire's percent)
    if src is not None and not any(o.get("key") == src and o.get("app_only") and ("min" in o or o.get("choices"))
                                   for o in r.get("options", [])):
        raise RecipeError(f"{source}: death_link_on_from must name an app_only number or choice option")
    need = r.get("min_app")  # a recipe that needs a newer app: skipped here, so the shipped copy (if any) is kept
    if need and not app_at_least(str(need)):
        raise RecipeError(f"{source}: needs My Ready AP {need} or newer")
    mt = r.get("map_tracker")
    if mt is not None:  # PopTracker map pack (app/maptracker.py): only the pack's own GitHub releases/tags
        if not isinstance(mt, dict) or not isinstance(mt.get("uid"), str) or not mt["uid"] or not re.fullmatch(
                r"https://github\.com/[\w.-]+/[\w.-]+/(releases/download/\S+|archive/refs/tags/[^\s/]+)\.zip",
                str(mt.get("download", ""))):
            raise RecipeError(f"{source}: map_tracker needs a uid and a github.com release or tag zip")
    for k in ("guide_ar", "avoid_ar"):
        v = r.get(k, [])
        if not isinstance(v, list) or not all(isinstance(x, str) for x in v):
            raise RecipeError(f"{source}: {k} must be a list of strings")
    if not isinstance(r.get("checks_ar", ""), str) or not isinstance(r.get("checks_count_ar", ""), str):
        raise RecipeError(f"{source}: checks_ar must be a string")
    for opt in r.get("options", []):
        if "key" not in opt or "default" not in opt:
            raise RecipeError(f"{source}: option needs 'key' and 'default'")
        if opt.get("multi"):
            vals = {c["value"] if isinstance(c, dict) else c for c in opt.get("choices", [])}
            if not isinstance(opt["default"], list) or not set(opt["default"]) <= vals:
                raise RecipeError(f"{source}: multi option {opt['key']} needs a default list from its choices")
    return r


# Options every Archipelago world understands. Shown under "advanced".
COMMON_OPTIONS = [
    {"key": "progression_balancing", "label_ar": "توازن التقدم",
     "help_ar": "كل ما زاد، أغراضك المهمة تجيك أبكر من عوالم الشباب وتعلق أقل. 50 عادي، 0 لين 99.",
     "default": 50, "min": 0, "max": 99, "advanced": True},
    {"key": "accessibility", "label_ar": "ضمان الوصول",
     "help_ar": "full: تقدر توصل لكل الأماكن في عالمك. minimal: مضمون بس اللي يكفي تخلص، وممكن أماكن ما توصل لها أبد. خله full.",
     "default": "full", "choices": ["full", "minimal"], "advanced": True},
]


# Free deaths for every game with Death Link: the app relays the game's connection and holds back
# that many deaths before sending one (app/dlproxy.py). Never written to the YAML. Games whose mod
# already has its own setting (Cuphead: deathlink_grace_count) set "free_deaths_native": true.
FREE_DEATHS = {"key": "free_deaths", "app_only": True, "deathlink": True, "default": 0, "min": 0, "max": 25,
               "label_ar": "موتات مجانية قبل ما ترسل",
               "help_ar": "مثلاً 2: الموتة الأولى والثانية ما ترسل، والثالثة ترسل للشباب. 0 = كل موتة ترسل. "
                          "شغّل اللعبة من زر العب. لو تكتب العنوان في اللعبة بنفسك، اكتب العنوان اللي يطلع لك فوق "
                          "(127.0.0.1...) مو عنوان الروم"}


# Traps (owner: "an option for traps and their types, or all, or none"). Every apworld names its traps its own way,
# so a recipe describes them in "traps": {"amount": {"none"|"some"|"lots": {option: value}},
#   "types": [{"value", "label_ar", "set": {option: value | {"some": v, "lots": v}}, "off": {option: value},
#              "default": bool}],  (an option "a.b" is key b inside the dict option a: The Witness trap_weights)
#   "types_key": option}  (instead of set/off: the picked values are written as that option's list).
# The page gets two app-only questions: «الأفخاخ» and «أنواع الأفخاخ» (advanced); apply_traps writes the options.
TRAP_LEVELS = [{"value": "none", "label_ar": "بدون أفخاخ"}, {"value": "some", "label_ar": "شوي"},
               {"value": "lots", "label_ar": "كثير"}]


def trap_options(r: dict) -> list:
    t = r.get("traps")
    if not t:
        return []
    out = [{"key": "mrap_traps", "app_only": True, "label_ar": "الأفخاخ",
            "help_ar": t.get("help_ar") or "أغراض تجيك من الشباب وتخرّب عليك شوي (تكون مكان أغراض ما لها قيمة).",
            "default": t.get("default", "some"), "choices": [dict(c) for c in TRAP_LEVELS]}]
    if t.get("types"):
        out.append({"key": "mrap_trap_types", "app_only": True, "multi": True, "advanced": True,
                    "label_ar": "أنواع الأفخاخ", "help_ar": "علّم الأنواع اللي تبيها. ولا واحد = بدون أفخاخ.",
                    "default": [x["value"] for x in t["types"] if x.get("default", True)],
                    "choices": [{"value": x["value"], "label_ar": x["label_ar"]} for x in t["types"]]})
    return out


def _put(out: dict, key: str, val):
    if "." in key:
        k, sub = key.split(".", 1)
        d = out.get(k) if isinstance(out.get(k), dict) else {}
        out[k] = dict(d, **{sub: val})
    else:
        out[key] = val


def apply_traps(r: dict, chosen: dict) -> dict:
    """The apworld options for the trap level and types the player picked."""
    t = r.get("traps")
    if not t:
        return {}
    level = chosen.get("mrap_traps", t.get("default", "some"))
    if level not in ("none", "some", "lots"):
        level = t.get("default", "some")
    types = t.get("types") or []
    picked = chosen.get("mrap_trap_types")
    if not isinstance(picked, list):
        picked = [x["value"] for x in types if x.get("default", True)]
    picked = [v for v in picked if any(x["value"] == v for x in types)]
    if types and not picked:
        level = "none"
    out = {}
    for k, v in (t.get("amount", {}).get(level) or {}).items():
        _put(out, k, v)
    if t.get("types_key"):
        if level != "none":
            out[t["types_key"]] = picked
        return out
    for x in types:
        on = level != "none" and x["value"] in picked
        for k, v in (x.get("set", {}) if on else x.get("off", {})).items():
            _put(out, k, v.get(level, v.get("some")) if isinstance(v, dict) else v)
    # no traps at all: ULTRAKILL stops on weights that are all 0 (its trap amount is 0 anyway)
    return {k: v for k, v in out.items() if not (isinstance(v, dict) and v and not any(v.values()))}


# «مستوى التحدي» (owner, Dec 2026: "pick the difficulty quickly, or set it yourself in the advanced part; for people who
# like a challenge without wearing themselves out"). One basic question for every game with an item pool; each level is
# a preset of other options on the page (`preset`: applied by the page when the level changes, the player can still
# change them after) plus hints at start written by apply_challenge. Per game: recipe `levels` {level: {option: value}}
# (its own difficulty knobs) and `key_items` (the items that open the game; else its single progression items).
LEVELS = [
    {"value": "relaxed", "label_ar": "مرتاح"},
    {"value": "normal", "label_ar": "عادي"},
    {"value": "comfy", "label_ar": "تحدي مريح"},
    {"value": "challenge", "label_ar": "تحدي"},
]
LEVEL_PRESETS = {
    "relaxed": {"progression_balancing": 99, "mrap_traps": "none", "free_deaths": 3, "mrap_key_where": "local"},
    "normal": {},
    "comfy": {"progression_balancing": 70, "free_deaths": 1, "mrap_key_where": "local"},
    "challenge": {"progression_balancing": 50, "mrap_traps": "lots", "free_deaths": 0, "mrap_key_where": "friends"},
}
LEVEL_HINTS = {"relaxed": 3, "comfy": 1}       # key items whose place you know from the start
KEY_WHERE = [
    {"value": "random", "label_ar": "عشوائي"},
    {"value": "local", "label_ar": "في عالمك"},
    {"value": "friends", "label_ar": "عند الشباب"},
]
MAX_LOCAL, MAX_FRIENDS = 40, 15                # more than this can make the generation fail in small rooms


def item_names(r: dict) -> list:
    pool = r.get("pool") or {}
    names = [n for kind in ("progression", "useful") for n, _ in (pool.get(kind) or [])]
    return list(dict.fromkeys(names))


def key_items(r: dict) -> list:
    if r.get("key_items"):
        return list(r["key_items"])
    return [n for n, c in ((r.get("pool") or {}).get("progression") or []) if c == 1][:20]


def challenge_options(r: dict, keys: set) -> list:
    names = item_names(r)
    if not names:
        return []
    per_game = r.get("levels") or {}
    touched = {k for lv in LEVEL_PRESETS.values() for k in lv} | {k for lv in per_game.values() for k in lv}
    defaults = {o["key"]: o["default"] for o in r.get("options", [])}
    defaults["mrap_key_where"] = "random"
    defaults.update({o["key"]: o["default"] for o in (FREE_DEATHS, *COMMON_OPTIONS)})
    for o in trap_options(r):
        defaults[o["key"]] = o["default"]
    have = keys | {"mrap_key_where"}
    choices = []
    for lv in LEVELS:
        want = {k: defaults[k] for k in touched if k in defaults}   # every level starts from the defaults
        want.update(LEVEL_PRESETS[lv["value"]])
        want.update(per_game.get(lv["value"]) or {})
        choices.append(dict(lv, preset={k: v for k, v in want.items() if k in have}))
    pick = lambda key, label, help_: {"key": key, "app_only": True, "multi": True, "pick": True, "advanced": True,
                                      "label_ar": label, "help_ar": help_, "default": [], "choices": names}
    return [
        {"key": "mrap_level", "app_only": True, "label_ar": "مستوى التحدي", "default": "normal", "choices": choices,
         "help_ar": "مرتاح: أغراضك المهمة تجيك بدري وفي عالمك، تعرف مكان 3 منها من البداية، بدون أفخاخ و3 موتات مجانية. "
                    "عادي: مثل ما هي. تحدي مريح: اللعبة أصعب بس أغراضك المهمة في عالمك (ما تنتظر أحد)، تعرف مكان واحد، "
                    "وموتة مجانية. تحدي: أغراضك المهمة عند الشباب وأفخاخ كثير. تقدر تغيّر أي شي بعدها من الخيارات المتقدمة."},
        {"key": "mrap_key_where", "app_only": True, "advanced": True, "label_ar": "وين أغراضك المهمة",
         "help_ar": "في عالمك: تلقاها بنفسك وما تنتظر أحد. عند الشباب: تجيك من عوالمهم. عشوائي: مثل العادة.",
         "default": "random", "choices": [dict(c) for c in KEY_WHERE]},
        pick("mrap_start_items", "تبدأ فيها", "أغراض تكون معك من أول اللعبة (مثلاً مراحل أو أدوات). اكتب اسمها واختر."),
        pick("mrap_local_items", "خلها في عالمك", "ما تطلع لأحد: تلقاها أنت في لعبتك."),
        pick("mrap_friend_items", "خلها عند الشباب", "تجيك من عوالم الشباب، فلازم يلعبون عشان توصلك."),
        pick("mrap_hint_items", "أبي أعرف مكانها من البداية", "تلميح مجاني لها أول ما تبدأ."),
    ]


def level_choices(r: dict, level: str) -> dict:
    """The options a level sets on the page, for YAMLs written without the page (the host's quick round)."""
    lv = next((o for o in r.get("options", []) if o["key"] == "mrap_level"), None)
    c = next((c for c in (lv or {}).get("choices", []) if c["value"] == level), None)
    return dict(c["preset"], mrap_level=level) if c else {}


def run_choices(r: dict, run: str) -> dict:
    """The same for «نوع الجولة» (short / normal / long): a game without it, or a type it doesn't have, plays normal."""
    o = next((o for o in r.get("options", []) if o["key"] == "run_type"), None)
    c = next((c for c in (o or {}).get("choices", []) if c["value"] == run and c.get("preset")), None)
    return dict(c["preset"], run_type=run) if c else {}


def apply_challenge(r: dict, chosen: dict) -> dict:
    """start_inventory / local_items / non_local_items / start_hints for the level and the item pickers."""
    if not item_names(r):
        return {}
    known = set(item_names(r))
    lst = lambda k: [x for x in (chosen.get(k) or []) if x in known] if isinstance(chosen.get(k), list) else []
    level = chosen.get("mrap_level", "normal")
    where = chosen.get("mrap_key_where", "random")
    keys = key_items(r)
    start = lst("mrap_start_items")
    if level == "relaxed" and r.get("key_items") and r["key_items"][0] in known:
        start = start + [r["key_items"][0]]      # a hand-picked first key: the world opens up from the start
    start = list(dict.fromkeys(start))
    local = lst("mrap_local_items") + (keys[:MAX_LOCAL] if where == "local" else [])
    friends = lst("mrap_friend_items") + (keys[:MAX_FRIENDS] if where == "friends" else [])
    local = [x for x in dict.fromkeys(local) if x not in start]
    friends = [x for x in dict.fromkeys(friends) if x not in local and x not in start]
    hints = lst("mrap_hint_items") + [k for k in keys if k not in start][:LEVEL_HINTS.get(level, 0)]
    out = {}
    if start:
        out["start_inventory"] = {x: 1 for x in start}
    if local:
        out["local_items"] = local
    if friends:
        out["non_local_items"] = friends
    hints = [x for x in dict.fromkeys(hints) if x not in start]
    if hints:
        out["start_hints"] = hints
    return out


def merge_options(into: dict, more: dict):
    """Lists add up, dicts merge (start_inventory from a choice and from the pickers), the rest replaces."""
    for k, v in more.items():
        old = into.get(k)
        if isinstance(old, list) and isinstance(v, list):
            into[k] = list(dict.fromkeys(old + v))
        elif isinstance(old, dict) and isinstance(v, dict):
            into[k] = {**old, **v}
        else:
            into[k] = v


def death_link_live(r: dict) -> bool:
    return bool(r.get("death_link_key", "death_link")) or bool(r.get("death_link_in_mod"))


def _prepare(r: dict) -> dict:
    keys = {o["key"] for o in r.get("options", [])}
    extra = []
    if death_link_live(r) and not r.get("free_deaths_native") and "free_deaths" not in keys:
        extra.append(dict(FREE_DEATHS))
    if r.get("traps") and "mrap_traps" not in keys:
        extra += trap_options(r)
    r["options"] = r.get("options", []) + extra + [dict(o) for o in COMMON_OPTIONS if o["key"] not in keys]
    if "mrap_level" not in keys:
        more = challenge_options(r, {o["key"] for o in r["options"]})
        level = [o for o in more if o["key"] == "mrap_level"]
        rest = [o for o in more if o["key"] != "mrap_level"]
        r["options"] = level + r["options"] + rest   # the level is the first question on the page
    return r


def load_all(folder: Path = None, extra: Path = None) -> dict:
    """Recipes shipped with the app, then the ones downloaded from the project repo (extra),
    which replace a shipped one with the same id. A downloaded recipe this version of the
    app can't read (e.g. a newer step type) is skipped and the shipped one is kept."""
    folder = folder or base_dir() / "recipes"
    out = {}
    for f in sorted(folder.glob("*.json")):
        r = validate(json.loads(f.read_text(encoding="utf-8")), f.name)
        out[r["id"]] = _prepare(r)
    if extra and extra.exists():
        for f in sorted(extra.glob("*.json")):
            try:
                r = validate(json.loads(f.read_text(encoding="utf-8")), f.name)
            except (ValueError, OSError):
                continue
            out[r["id"]] = _prepare(r)
    return out


_YAML_WORDS = {"y", "n", "yes", "no", "on", "off", "null", "nan", "inf"}  # "true"/"false" stay plain: they mean the booleans


def _yaml_value(v) -> str:
    if isinstance(v, (list, tuple, set)):  # OptionSet / OptionList: a YAML flow list
        return json.dumps(sorted(v) if isinstance(v, set) else list(v), ensure_ascii=False)
    if isinstance(v, dict):  # OptionDict (random_enemy_preset): a YAML flow mapping (JSON is valid YAML)
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return str(v)
    s = str(v)
    # plain only when YAML reads it back as the same string: "8_4" is the number 84, "0_5" is 5 and
    # "off"/"yes" are booleans in YAML 1.1 (ULTRAKILL's level names broke generation, Dec 2026)
    if re.fullmatch(r"[A-Za-z][A-Za-z0-9_\-]*", s) and s.lower() not in _YAML_WORDS:
        return s
    return json.dumps(s, ensure_ascii=False)


def safe_slot(name: str) -> str:
    """Archipelago slot names: max 16 chars, no spaces is safest."""
    name = re.sub(r"\s+", "_", name.strip())
    return name[:16] or "Player"


def parse_extra(text: str) -> dict:
    """Advanced box: one 'key: value' per line -> dict (values kept as typed)."""
    out = {}
    for line in (text or "").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        k, v = line.split(":", 1)
        k, v = k.strip(), v.strip()
        if not re.fullmatch(r"[A-Za-z0-9_]+", k):
            raise RecipeError(f"اسم خيار غلط: {k}")
        low = v.lower()
        if low in ("true", "false"):
            out[k] = low == "true"
        elif re.fullmatch(r"-?\d+", v):
            out[k] = int(v)
        else:
            out[k] = v.strip("'\"")
    return out


def effective_options(recipe: dict, chosen: dict) -> dict:
    """The player's choices with defaults filled in, plus what a choice turns on by itself
    (a choice with "sets": Terraria's Calamity goals switch Calamity on)."""
    vals = {o["key"]: (chosen or {}).get(o["key"], o["default"]) for o in recipe.get("options", [])}
    for o in recipe.get("options", []):
        for c in o.get("choices", []):
            picked = vals.get(o["key"])
            if isinstance(c, dict) and c.get("sets") and (
                    picked == c["value"] or (isinstance(picked, list) and c["value"] in picked)):
                vals.update(c["sets"])
    return vals


def step_applies(step: dict, options: dict) -> bool:
    return all(options.get(k) == v for k, v in (step.get("when") or {}).items())


def clean_value(o: dict, v):
    """A value the apworld will accept: numbers inside min/max (an empty or broken one takes the default),
    choices from the list, on/off as a bool. Archipelago checks every option, even unused ones, so one bad
    number (an emptied field sent as 0) stops the whole generation."""
    d = o["default"]
    if o.get("text"):  # a free text box (osu! favourite song links): plain text, kept short
        return str(v if v is not None else d)[:20000]
    if o.get("multi") or o.get("as_toggles"):
        allowed = {c["value"] if isinstance(c, dict) else c for c in o.get("choices", [])}
        kept = [x for x in v if x in allowed] if isinstance(v, list) else []
        if v == [] and o.get("empty_ok"):  # the player unticked everything and the apworld accepts an empty list
            return []
        if o.get("max_picks"):
            kept = kept[:o["max_picks"]]
        return kept if kept or not d else list(d)  # nothing valid left (a removed choice): the default
    if isinstance(d, bool):
        return v if isinstance(v, bool) else d
    if o.get("choices"):
        allowed = [c["value"] if isinstance(c, dict) else c for c in o["choices"]]
        return v if v in allowed else (next((a for a in allowed if str(a) == str(v)), d))
    if "min" in o or "max" in o or (isinstance(d, int) and not isinstance(d, bool)):
        try:
            n = int(v)
        except (TypeError, ValueError):
            return d
        if v is None or v == "":
            return d
        if "min" in o:
            n = max(o["min"], n)
        if "max" in o:
            n = min(o["max"], n)
        return n
    return v


def ids_from_text(recipe: dict, o: dict, text: str) -> tuple:
    """A text option with "ids" {re, to, valid | valid_from}: the ids in the pasted links (or bare numbers), in
    order, without repeats -> (known, unknown). Only known ones may reach the apworld: osu!'s include_songs refuses
    any beatmapset outside its own list, and one refused id stops the whole generation."""
    spec = o["ids"]
    valid = spec.get("valid")
    if valid is None and spec.get("valid_from"):
        src = next((x for x in recipe.get("options", []) if x["key"] == spec["valid_from"]), {})
        valid = (src.get("ids") or {}).get("valid")
    found = []
    for token in re.split(r"[\s,]+", text or ""):
        m = re.search(spec["re"], token)
        n = m.group(1) if m else (token if token.isdigit() else None)
        if n and n not in found:
            found.append(n)
    if valid is None:
        return found, []
    ok = {str(x) for x in valid}
    return [n for n in found if n in ok], [n for n in found if n not in ok]


def death_link_value(recipe: dict, chosen: dict, death_link: bool):
    """What the Death Link key gets. Normally true/false; a recipe whose apworld takes a number instead
    ("death_link_on_from": an app_only option, Slay the Spire: % of health lost; Ori: partial / full) writes that
    option's value when the toggle is on and `death_link_off` (default 0) when it's off, so `true` never reaches a
    Range or Choice that refuses it."""
    src = recipe.get("death_link_on_from")
    if not src:
        return death_link
    if not death_link:
        return recipe.get("death_link_off", 0)
    o = next(x for x in recipe.get("options", []) if x["key"] == src)
    return clean_value(o, chosen.get(src, o["default"]))


def build_yaml(recipe: dict, player_name: str, chosen: dict, death_link: bool,
               extra_text: str = "") -> str:
    game = recipe["game"]
    lines = [
        f"# made by APReady for {recipe['name']}",
        f"name: {_yaml_value(safe_slot(player_name))}",
        f"game: {_yaml_value(game)}",
        "",
        f"{_yaml_value(game)}:",
    ]
    values, added, into = {}, {}, []
    chosen = effective_options(recipe, chosen)
    for o in recipe.get("options", []):
        v = clean_value(o, chosen[o["key"]])
        # if_off / if_on: written when that option is off / on (lists add up). "I own this DLC" off -> exclude the
        # DLC's locations; Sekiro "skip the nasty minibosses" on -> exclude their drops
        for k, x in ((o.get("if_on") if v else o.get("if_off")) or {}).items():
            added[k] = added.get(k, []) + x if isinstance(x, list) else x
        # a picked choice can write several apworld options at once ("yaml"): Sekiro/DS3 «خلط الأعداء» safe mode
        for c in o.get("choices") or []:
            if isinstance(c, dict) and c.get("yaml") and c["value"] == v:
                for k, x in c["yaml"].items():  # two choices can fill one dict (Elden Ring's key_item_shards)
                    added[k] = {**added[k], **x} if isinstance(x, dict) and isinstance(added.get(k), dict) else x
        if o.get("ids"):  # pasted links -> a list option (osu! include_songs / exclude_songs)
            known, _ = ids_from_text(recipe, o, v)
            if known:
                added[o["ids"]["to"]] = added.get(o["ids"]["to"], []) + known
        if o.get("into"):  # an item/region picker that feeds another option (Elden Ring early_items, exclude_locations)
            into.append((o, v))
        if o.get("app_only"):  # a question for the player, not an apworld option
            continue
        if o.get("as_toggles"):  # one tick list in the UI, one on/off option per choice in the apworld (BO3 maps)
            picked = set(v if isinstance(v, list) else [])
            for c in o["choices"]:
                values[c["value"]] = c["value"] in picked
        else:
            values[o["key"]] = v
    for o, v in into:
        if o.get("counts") is not None:  # {item: how many}: 1 unless the recipe says otherwise
            # zeros: a weights option (Hitman's complications, PvZ's zombies) wants the unpicked ones written as 0
            values[o["into"]] = {**({x["value"] if isinstance(x, dict) else x: 0 for x in o["choices"]} if o.get("zeros") else {}),
                                 **{x: o["counts"].get(x, 1) for x in v}}
        else:
            values[o["into"]] = list(dict.fromkeys(list(values.get(o["into"]) or []) + v))
    # a list that must keep at least one of some values, or the apworld stops (Elden Ring: "DLC only" needs a DLC goal)
    for rule in recipe.get("need_one", []):
        have = values.get(rule["key"]) or []
        if all({**chosen, **values}.get(k) in v for k, v in rule["if"].items()) and not set(have) & set(rule["of"]):
            values[rule["key"]] = have + rule["add"]
    # [lowest, highest] pairs: a lowest above its highest is pulled down to it (many apworlds stop or act odd on it)
    for low, high in recipe.get("pairs", []):
        a, b = values.get(low), values.get(high)
        if isinstance(a, int) and isinstance(b, int) and a > b:
            o = next(x for x in recipe["options"] if x["key"] == low)
            values[low] = max(b, o.get("min", b))
            values[high] = max(b, values[low])
    # options the apworld refuses to see equal (Hitman: goal level = starting level): move the first one
    for first, second in recipe.get("not_equal", []):
        if first in values and values.get(first) == values.get(second):
            o = next(x for x in recipe["options"] if x["key"] == first)
            allowed = [c["value"] if isinstance(c, dict) else c for c in o.get("choices", [])]
            values[first] = next((a for a in [o["default"]] + allowed if a != values[second]), values[first])
    # combinations the apworld refuses: {"if": {key: [values]}, "set": {key: value}} (DST: a boss goal with
    # caves off fails because the bosses live in the caves)
    for rule in recipe.get("fix_if", []):
        if all(values.get(k) in v for k, v in rule["if"].items()):
            values.update(rule.get("set") or {})
            for k, out in (rule.get("drop") or {}).items():  # ULTRAKILL: the goal level can't be a skipped one
                values[k] = [x for x in values.get(k) or [] if x not in out]
    dl_key = recipe.get("death_link_key", "death_link")
    dl_value = death_link_value(recipe, chosen, death_link)
    if dl_key:
        values[dl_key] = dl_value
    values.update(recipe.get("fixed_options", {}))
    values.update(apply_traps(recipe, chosen))
    merge_options(added, apply_challenge(recipe, chosen))
    if isinstance(added.get("non_local_items"), list) and isinstance(added.get("local_items"), list):
        added["non_local_items"] = [x for x in added["non_local_items"] if x not in added["local_items"]]  # local wins
        if not added["non_local_items"]:
            del added["non_local_items"]
    values.update(added)
    extra = parse_extra(extra_text)
    for k, why in (recipe.get("refused") or {}).items():  # the game's own program stops on these: say so before the room exists
        if k in extra:
            raise RecipeError(f"{k}: {why}")
    for k, x in added.items():  # a list typed in the advanced box adds to ours, never drops it
        typed = extra.get(k)
        if isinstance(x, list) and isinstance(typed, str) and typed.startswith("[") and typed.endswith("]"):
            typed = [t.strip().strip("'\"") for t in typed[1:-1].split(",") if t.strip()]
        if isinstance(x, list) and isinstance(typed, list):
            extra[k] = list(dict.fromkeys(x + typed))
    values.update(extra)  # advanced overrides win
    if dl_key:
        values[dl_key] = dl_value  # Death Link toggle always wins
    for k, v in values.items():
        lines.append(f"  {k}: {_yaml_value(v)}")
    return "\n".join(lines) + "\n"


def game_of_yaml(text: str):
    m = re.search(r"^game:\s*['\"]?([^'\"\n]+?)['\"]?\s*$", text, re.M)
    return m.group(1).strip() if m else None
