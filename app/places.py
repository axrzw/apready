"""Location names made readable for hints and the room log.

Souls-like worlds name locations "AC: Prayer Bead - Gun Fort shrine, miniboss drop": an area abbreviation, the
vanilla item, then where it is. A recipe's `places` {"areas": {abbr: area}, "spots": {"AREA/X": landmark}} (taken
from each apworld's own tables and docs) turns that into an area line, the place text with inner landmark
abbreviations spelled out ("E of CE" -> "E of CE (Church of Elleh)"), and a short Arabic gloss of the usual words.
Games without `places` keep their location name as the place.
"""
import re

PLACES: dict = {}  # game -> recipe["places"]

_PREFIX = re.compile(r"^([A-Za-z0-9/]{1,12}): (.+)$")
_WORD = re.compile(r"\b[A-Z][A-Za-z]{1,4}\b")

# order matters: the first rules eat their words, so "miniboss drop" is not also "drop"
GLOSS = [
    (r"mini-?boss drop", "يطيح من زعيم صغير"),
    (r"boss (drop|reward|soul)", "يطيح من الزعيم"),
    (r"crystal lizard( drop)?", "من سحلية الكريستال (تهرب، الحقها)"),
    (r"\bscarab\b", "من خنفساء تلمع (تهرب)"),
    (r"mini-?boss", "عند زعيم صغير"),
    (r"\bboss\b", "عند الزعيم"),
    (r"\b(enemy |mob )?drop(s|ped)?\b", "يطيح من عدو"),
    (r"\bchests?\b", "في صندوق"),
    (r"\b(shop|sold by|merchant|vendor|buy)\b", "يتشرى من تاجر"),
    (r"illusory wall|hidden wall|fake wall", "ورا جدار وهمي (اضربه)"),
    (r"behind (a |the )?wall", "ورا الجدار"),
    (r"\bcorpse\b", "على جثة"),
    (r"\b(talk to|give|gift|quest|help|questline)\b", "من شخصية (كلّمها أو كمّل مهمتها)"),
    (r"\bkill\b", "اقتل العدو المذكور"),
    (r"\b(underwater|in water|pond|lake|river)\b", "في الماء"),
    (r"\b(rooftops?|roof)\b", "فوق السطح"),
    (r"\b(ledge|cliff)\b", "على حافة"),
    (r"\b(well|pit)\b", "تحت في حفرة"),
    (r"\b(stairs|staircase|upstairs|downstairs)\b", "عند الدرج"),
    (r"\bladder\b", "عند السلم"),
    (r"\b(elevator|lift)\b", "عند المصعد"),
    (r"\bbridge\b", "عند الجسر"),
    (r"\btower\b", "في برج"),
    (r"\b(cave|tunnel)\b", "في كهف"),
    (r"\b(bonfire|grace|idol)\b", "قريب من نقطة الحفظ"),
    (r"\b(under|below|beneath)\b", "تحت"),
    (r"\b(above|on top)\b", "فوق"),
]
DIRS = {"N": "الشمال", "S": "الجنوب", "E": "الشرق", "W": "الغرب",
        "NE": "الشمال الشرقي", "NW": "الشمال الغربي", "SE": "الجنوب الشرقي", "SW": "الجنوب الغربي"}
_DIR = re.compile(r"\b(NE|NW|SE|SW|N|S|E|W)\b(?= of\b| side\b)")


def load(recipes: dict):
    PLACES.clear()
    for r in recipes.values():
        if isinstance(r.get("places"), dict) and r.get("game"):
            PLACES[r["game"]] = r["places"]


def gloss(text: str, most: int = 4) -> str:
    out, rest = [], text or ""
    m = _DIR.search(rest)
    if m:
        out.append("جهة " + DIRS[m.group(1)])
    low = rest.lower()
    for pat, ar in GLOSS:
        if re.search(pat, low):
            low = re.sub(pat, " ", low)
            if ar not in out:
                out.append(ar)
        if len(out) >= most:
            break
    return "، ".join(out)


def describe(game: str, location: str) -> dict:
    """{"area", "place", "means"}: area may be empty; place is the English text to read, search or copy."""
    location = location or ""
    out = {"area": "", "place": location}
    pl = PLACES.get(game) or {}
    m = _PREFIX.match(location)
    if m and pl:
        key, rest = m.groups()
        areas, spots = pl.get("areas") or {}, pl.get("spots") or {}
        top = key.split("/")[0]
        if key in areas or top in areas or key in spots:
            area = areas.get(key) or areas.get(top, "")
            spot = spots.get(key, "")
            out["area"] = area + (f" · {spot}" if spot and spot != area else "")
            if spots:
                rest = _WORD.sub(lambda w: f"{w.group(0)} ({spots[top + '/' + w.group(0)]})"
                                 if top + "/" + w.group(0) in spots else w.group(0), rest)
            out["place"] = rest
    out["means"] = gloss(out["place"])
    return out
