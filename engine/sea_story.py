"""One incident at sea, one story, though every outlet tells it in its own words. A report's mark (`mark`) says which
particular thing it tells; two reports with marks that fit (`fits`) are one story. Three kinds:

  usv   an unmanned boat destroyed ("sea drone", "naval drone", "unmanned vessel", "drone boat", "mine-laying drone";
        «پهپاد دریایی»، «شناور / قایق بدون سرنشین»، «شمپاد»): whose boat it was (Iran's or America's) and its number
        when told («چهارمین شناور بدون سرنشین آمریکایی»).
  crew  sailors of one country killed, missing or hurt in an attack on a ship ("Indian sailor / seafarer / crew member /
        national killed"، «دریانورد / ملوان / خدمه / تبعهٔ هندی کشته شد»): the country and how many.
  proj  one ship hit by an unknown projectile (UKMTO's reports), in one sea area: only close in time, since such attacks
        follow one another in hours; a crew safe in one report and hurt in another are two attacks.

  viol  the Iranian forces telling of one "offending" tanker («یک نفتکش متخلف … آتش گرفت / با مین برخورد کرد»): one
        statement within two hours, in one sea area.

Other statements of the Iranian forces (counts, "another", "the third") are vessel.py's, never `proj`. Used by
cluster.py (Clusterer._sea_matches, _sea_conflict)."""
import re

from . import ship_event, vessel
from .util import fa_norm, to_latin_digits

H = 3600
# how long a report may come after the story's first report, and after its latest
SPAN = {"usv": (36 * H, 24 * H), "crew": (48 * H, 36 * H), "proj": (3 * H, 2 * H), "viol": (2 * H, 1.5 * H)}
NEW_SPAN = 2 * H             # a report saying "another", "second", «دیگر»: the same news only this soon after the first
PROJ_NEW = 45 * 60

I = re.I
_L = "ء-ۿ"


def _w(*ws):
    return r"(?<![" + _L + r"])(?:" + "|".join(fa_norm(x).replace(" ", r"\s*") for x in ws) + r")(?![" + _L + r"])"


# ------------------------------------------------------------------ unmanned boats
_BOAT_EN = (r"(?:(?:sea|naval|surface|maritime|explosive|suicide|kamikaze|unmanned|uncrewed|mine-?laying)[ -](?:[\w-]+\s+){0,2}?"
            r"(?:drones?|boats?|vessels?|craft|ships?)|drone (?:boats?|vessels?|ships?)|usvs?|unmanned (?:boats?|vessels?))\b")
_BOAT_IR = re.compile(r"\b(?:iran(?:ian|['’]s)|irgc(?:['’]s)?)\s+(?:[\w-]+\s+){0,2}?" + _BOAT_EN + r"|" + _BOAT_EN
                      + r"\s+(?:of|belonging to|operated by)\s+(?:the\s+)?(?:iran|irgc)\b", I)
_BOAT_US = re.compile(r"\b(?:us|u\.s\.|american|america['’]s|enemy)\s+(?:[\w-]+\s+){0,2}?" + _BOAT_EN, I)
_ACTOR_US = re.compile(r"\b(?:us|u\.s\.|american?|centcom|pentagon)\b", I)
_ACTOR_IR = re.compile(r"\b(?:iran\w*|irgc|guards?|tehran)\b", I)
_BOAT_FA = r"(?:" + "|".join(fa_norm(x).replace(" ", r"\s*") for x in (
    "پهپاد دریایی", "پهپادهای دریایی", "قایق بدون سرنشین", "قایق های بدون سرنشین", "قایق پهپادی", "شناور بدون سرنشین",
    "شناورهای بدون سرنشین", "شناور های بدون سرنشین", "شناور سطحی بدون سرنشین", "کشتی بدون سرنشین", "شمپاد")) + r")"
_FA_IR = re.compile(_BOAT_FA + r"\s*(?:\S+\s+){0,1}?" + _w("ایرانی", "ایران", "سپاه", "جمهوری اسلامی"))
_FA_US = re.compile(_BOAT_FA + r"\s*(?:\S+\s+){0,1}?" + _w("آمریکایی", "آمریکا", "امریکایی", "امریکا", "دشمن", "متجاوز"))
_FA_ACT_US = re.compile(_w("سنتکام", "آمریکا", "امریکا", "پنتاگون"))
_FA_ACT_IR = re.compile(_w("سپاه", "ارتش", "نیروی دریایی"))
_ORD_EN = {"second": 2, "third": 3, "fourth": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8}
_ORD_FA = {fa_norm(k): v for k, v in {"دومین": 2, "سومین": 3, "چهارمین": 4, "پنجمین": 5, "ششمین": 6, "هفتمین": 7,
                                      "هشتمین": 8}.items()}
_NEW_EN = re.compile(r"\b(?:another|a new|second|two more|one more|again)\b", I)
_NEW_FA = re.compile(_w("دیگر", "دیگری", "دومین", "جدید", "تازه", "بار دیگر", "مجددا", "دوباره"))

# ------------------------------------------------------------------ sailors
_NATS = {  # country -> (English, Persian) forms of its people
    "in": ("indians?", ("هندی", "هند")), "ph": ("filipin[oa]s?|philippine", ("فیلیپینی", "فیلیپین")),
    "pk": ("pakistanis?", ("پاکستانی", "پاکستان")), "bd": ("bangladeshis?", ("بنگلادشی", "بنگلادش")),
    "lk": ("sri lankans?", ("سریلانکایی",)), "np": ("nepal(?:i|ese)s?", ("نپالی",)),
    "id": ("indonesians?", ("اندونزیایی",)), "cn": ("chinese", ("چینی",)), "vn": ("vietnamese", ("ویتنامی",)),
    "mm": ("burmese|myanmar", ("میانماری",)), "kr": ("south koreans?|koreans?", ("کره ای",)),
    "ua": ("ukrainians?", ("اوکراینی",)), "ru": ("russians?", ("روس", "روسی")), "ge": ("georgians?", ("گرجی", "گرجستانی")),
    "gr": ("greeks?", ("یونانی",)), "tr": ("turkish|turks?", ("ترک", "ترکیه ای")), "eg": ("egyptians?", ("مصری",)),
    "sy": ("syrians?", ("سوری",)), "ir": ("iranians?", ("ایرانی",)), "om": ("omanis?", ("عمانی",)),
}
_SAILOR_EN = r"(?:sailors?|seafarers?|seam[ae]n|mariners?|crew ?(?:members?|m[ae]n)?|(?:ship['’]s )?captains?|(?:chief )?officers?)"
_PERSON_EN = r"(?:nationals?|citizens?|workers?)"
_SHIP_CTX_EN = re.compile(r"\b(?:ships?|vessels?|tankers?|carriers?|hormuz|at sea|off (?:the )?\w+|dhows?)\b", I)
_CREW_EN = [(k, re.compile(r"\b(?:" + en + r")\s+(?:[\w-]+\s+){0,1}?(?P<w>" + _SAILOR_EN + "|" + _PERSON_EN + r")\b", I))
            for k, (en, _) in _NATS.items()]
_SAILOR_FA = r"(?:" + "|".join(fa_norm(x).replace(" ", r"\s*") for x in ("دریانوردان", "دریانورد", "ملوانان", "ملوان", "جاشو", "ناخدای",
                                                                                 "کاپیتان", "خدمه", "عضو خدمه")) + r")"
_PERSON_FA = r"(?:" + "|".join(fa_norm(x) for x in ("تبعه", "اتباع", "شهروندان", "شهروند")) + r")"
_SHIP_CTX_FA = re.compile(fa_norm("کشتی|نفتکش|نفت کش|شناور|لنج|هرمز"))
_CREW_FA = [(k, re.compile(r"(?<![" + _L + r"])(?P<w>" + _SAILOR_FA + "|" + _PERSON_FA + r")\s*" + _w(*fa)))
            for k, (_, fa) in _NATS.items()]
_DEAD_EN = re.compile(r"\b(?:kill(?:s|ed|ing)?|dead|dies|died|deaths?|loses? (?:his |their )?li(?:fe|ves)|missing|unaccounted)\b", I)
_HURT_EN = re.compile(r"\b(?:injur(?:ed|es|ing|y|ies)|wound(?:ed|s|ing)|hurt)\b", I)
_SAFE_EN = re.compile(r"\b(?:crew|all|everyone|no one|nobody)\b[^.;]{0,25}\b(?:safe|unharmed|unhurt|uninjured|accounted for)\b"
                      r"|\bno (?:casualties|injuries|one (?:hurt|injured))\b", I)
_DEAD_FA = re.compile(fa_norm("کشته|جان باخت|جان خود را از دست|مرگ|درگذشت|مفقود|ناپدید") + "|" + fa_norm("جان") + r"\s+(?:\S+\s+){1,4}?"
                      + fa_norm("را گرفت"))
_HURT_FA = re.compile(fa_norm("زخمی|مجروح|مصدوم"))
_SAFE_FA = re.compile(fa_norm("خدمه") + r"\s*(?:\S+\s+){0,3}?" + fa_norm("(?:سالم|در سلامت|ایمن|آسیب ندید)") + "|"
                      + fa_norm("بدون تلفات|تلفات جانی نداشت"))
# words about the deaths, not the news of them
_REACT_EN = re.compile(r"\b(?:condemn\w*|denounc\w*|summon\w*|protest\w*|outrage|slams?|lawsuit|stories of|anguish|toll|deadliest"
                       r"|month|since|worst)\b", I)
_REACT_FA = re.compile(fa_norm("محکوم|احضار|اعتراض|تجمع|واکنش|مرگبارترین|از آغاز جنگ|در ماه"))
_NUM = {"one": 1, "a": 1, "an": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "یک": 1, "دو": 2, "سه": 3, "چهار": 4,
        "پنج": 5, "شش": 6}

# ------------------------------------------------------------------ one ship hit by an unknown projectile
_PROJ_EN = re.compile(r"\b(?:projectiles?|ukmto|unknown objects?|unidentified objects?|uk maritime|british maritime)\b", I)
_PROJ_FA = re.compile(fa_norm("پرتابه|ناشناس|تجارت دریایی|دریایی انگلیس|دریایی بریتانیا|سازمان دریانوردی انگلیس|یو کی ام تی او|ukmto"))
_NOT_PROJ_EN = re.compile(r"\bclaims?\b|\bunconfirmed\b|\bnot (?:struck|hit|attacked)\b|\bmines?\b", I)
_NOT_PROJ_FA = re.compile(fa_norm("ادعا|تایید نشده|تأیید نشده|متخلف"))
_ANOTHER_EN = re.compile(r"\b(?:another|second|third|fourth|new|fresh)\b", I)


# "India says sailor killed in drone attack on ship": the country speaking of its own
_SAYS_EN = [(k, re.compile(r"^(?:" + c + r")\s+(?:says?|said|confirms?|confirmed|reports?)\s+(?:[\w-]+\s+){0,2}?(?P<w>" + _SAILOR_EN
                           + r")\b", I)) for k, c in (("in", "india"), ("ph", "(?:the )?philippines"), ("pk", "pakistan"),
                                                     ("bd", "bangladesh"), ("lk", "sri lanka"), ("np", "nepal"),
                                                     ("id", "indonesia"), ("cn", "china"), ("kr", "(?:south )?korea"))]


def _crew(m, en, fa):
    if (en and _REACT_EN.search(en)) or (fa and _REACT_FA.search(fa)):
        return None
    for txt, rxs, ctx, person, dead, hurt, pat in (
            (fa, _CREW_FA, _SHIP_CTX_FA, _PERSON_FA, _DEAD_FA, _HURT_FA, r"(\d+|یک|دو|سه|چهار|پنج|شش)\s*(?:\S+\s*)?$"),
            (en, _CREW_EN + _SAYS_EN, _SHIP_CTX_EN, _PERSON_EN, _DEAD_EN, _HURT_EN, r"\b(\d+|one|an?|two|three|four|five|six)\s+(?:\w+\s+)?$")):
        if not txt:
            continue
        state = "dead" if dead.search(txt) else "hurt" if hurt.search(txt) else None
        if not state:
            continue
        both = bool(dead.search(txt) and hurt.search(txt))       # "two missing, three injured": no one count
        for nat, rx in rxs:
            x = rx.search(txt)
            if not x or (re.fullmatch(person, x.group("w"), I) and not ctx.search(txt)):
                continue
            c = re.search(pat, txt[:x.start()], I)
            n = (int(c.group(1)) if c.group(1).isdigit() else _NUM.get(c.group(1).lower())) if c else None
            if n is None and re.search(r"(?:s|men|ان|اتباع)$", x.group("w")) is None:
                n = 1
            return {"k": "crew", "who": nat, "n": n if n and n <= 40 and not both else None, "state": state}
    return None


def _usv(m, en, fa):
    lang = m.get("lang") or "en"
    if not ship_event.sea_drone(lang, m.get("ti") if lang == "fa" else en, m.get("su") or "") and not (
            lang == "fa" and en and ship_event.sea_drone("en", en, m.get("en_su") or "")):
        return None
    side = None
    if fa:
        side = "ir" if _FA_IR.search(fa) else "us" if _FA_US.search(fa) else None
        side = side or ("ir" if _FA_ACT_US.search(fa) and not _FA_ACT_IR.search(fa) else None)
    if not side and en:
        side = "ir" if _BOAT_IR.search(en) else "us" if _BOAT_US.search(en) else None
        side = side or ("ir" if _ACTOR_US.search(en) and not _ACTOR_IR.search(en) else None)
    n = next((v for k, v in _ORD_FA.items() if fa and k in fa), None) or next(
        (v for k, v in _ORD_EN.items() if re.search(r"\b" + k + r"\b", en or "", I)), None)
    return {"k": "usv", "who": side, "n": n} if side else None


def _viol(m, en, fa):
    s = vessel.signature(m)
    if not s or s["nums"] or s["ano"] or s["ord"] or s["super"] or s["stop"] or s["smug"] or vessel.plural(m) or not s["area"] \
            or "maritime_incident" not in (m.get("flags") or []):
        return None
    if not (vessel._IR_WORDS_EN.search(en) or _VIOL_EN.search(en) or (fa and vessel._IR_WORDS_FA.search(fa))):
        return None
    return {"k": "viol", "who": s["area"], "n": None}


_VIOL_EN = re.compile(r"\b(?:non-?compliant|delinquent|violating|offending|rogue)\b", I)
# an explosion on a ship told with no weapon ("Ship explosion in Iraqi waters", «حمله به یک نفتکش در تنگه هرمز»): only at the same moment
_WEAK_EN = re.compile(r"\b(?:explosion|explod\w+|blast|attack(?:ed)?|struck|hit|fire|ablaze)\b", I)
_WEAK_FA = re.compile(fa_norm("انفجار|منفجر|حمله|آتش|هدف قرار"))


def _weak(m, en, fa):
    ar = vessel.area(m, head=True)
    if not ar or vessel.statement(m) or two_areas(m) or vessel.plural(m) or vessel.counts(m) or vessel.owner(m) \
            or vessel._MINE_EN.search(en) or (fa and vessel._MINE_FA.search(fa)) or "maritime_incident" not in (m.get("flags") or []) \
            or vessel._IR_WORDS_EN.search(en) or (fa and vessel._IR_WORDS_FA.search(fa)) \
            or set(m.get("flags") or []) & {"past", "denial", "analysis", "third"} \
            or vessel._SMUGGLE_EN.search(en) or (fa and vessel._SMUGGLE_FA.search(fa)) or "توقیف" in fa or re.search(r"\bseiz", en, I) \
            or not (_WEAK_EN.search(en) or (fa and _WEAK_FA.search(fa))):
        return None
    return {"k": "proj", "who": ar, "n": None, "state": None, "weak": True}


def _proj(m, en, fa):
    if vessel.statement(m) or vessel.plural(m) or "maritime_incident" not in (m.get("flags") or []) \
            or set(m.get("flags") or []) & {"past", "denial", "analysis", "third"}:
        return None
    ar = vessel.area(m, head=True)
    if not ar or two_areas(m) or vessel.owner(m) or not ((en and _PROJ_EN.search(en)) or (fa and _PROJ_FA.search(fa))
                                      or (m.get("s") or "") == "ukmto"):
        return None
    if (en and _NOT_PROJ_EN.search(en)) or (fa and _NOT_PROJ_FA.search(fa)):
        return None
    dead = (en and _DEAD_EN.search(en)) or (fa and _DEAD_FA.search(fa))
    hurt = (en and _HURT_EN.search(en)) or (fa and _HURT_FA.search(fa))
    safe = (en and _SAFE_EN.search(en)) or (fa and _SAFE_FA.search(fa))
    return {"k": "proj", "who": ar, "n": None, "state": "safe" if safe else "dead" if dead else "hurt" if hurt else None}


def two_areas(m):
    """A headline telling of ships in two sea areas ("Tanker attacked off Iraq, another in Hormuz")."""
    en, fa = vessel._head(m)
    got = set()
    for rxs, txt in ((vessel._AREA_EN, en), (vessel._AREA_FA, fa)):
        got |= {k for k, rx in rxs if txt and rx.search(txt)}
    if "off_oman" in got and got & {"hormuz", "oman"}:
        got.discard("off_oman")
    return len(got - {"hormuz", "oman"}) + bool(got & {"hormuz", "oman"}) > 1


def mark(m):
    """What incident at sea a report tells: {"k": "usv"|"crew"|"proj", "who", "n", "state", "new"}, or None."""
    if set(m.get("flags") or []) & {"past", "analysis", "opinion"} and m.get("sev", 0) < 40:
        return None
    en, fa = vessel._head(m)
    x = _usv(m, en, fa) or _crew(m, en, fa) or _viol(m, en, fa) or _proj(m, en, fa) or _weak(m, en, fa)
    if x:
        x["new"] = bool((en and _NEW_EN.search(en)) or (fa and _NEW_FA.search(fa))) if x["k"] != "proj" else \
            bool((en and _ANOTHER_EN.search(en)) or (fa and _NEW_FA.search(fa)))
    return x


def fits(a, b):
    """Two marks can be one incident (time aside)."""
    if a["k"] != b["k"]:
        return False
    if a["k"] == "proj":
        return vessel.area_fits(a["who"], b["who"]) and not (a["state"] and b["state"] and a["state"] != b["state"])
    if a["k"] == "viol":
        return vessel.area_fits(a["who"], b["who"])
    if a["who"] != b["who"]:
        return False
    if a["n"] and b["n"] and a["n"] != b["n"] and a.get("state") == b.get("state"):
        return False
    return True


def in_time(x, t, first, last):
    """A report with the mark x, out at t, comes soon enough after a story's first and latest reports."""
    span, quiet = SPAN[x["k"]]
    if x.get("weak"):
        return abs(t - first) <= PROJ_NEW
    if x.get("new") and not x.get("n"):
        return abs(t - first) <= (PROJ_NEW if x["k"] == "proj" else NEW_SPAN)
    return -NEW_SPAN <= t - first <= span and t - last <= quiet


# a headline about what followed ("Dubai consulate pledges support after Indian sailor killed…", «پس از کشته شدن…»), a
# live page: never the headline of the story while another report tells the attack itself
_FOLLOW_EN = re.compile(r"\b(?:after|following|over|in wake of|days after)\b[^.;]*\b(?:killed|dead|died|deaths?|killing|hit|struck|attack\w*|strikes?)\b"
                        r"|\b(?:war|live)\s+(?:latest|updates?)\b|\blive\b\s*[:—–-]", I)
_FOLLOW_FA = re.compile(r"(?:" + fa_norm("پس از|بعد از|در پی|به دنبال") + r")\s*(?:\S+\s+){0,2}?(?:" + fa_norm("کشته شدن|جان باختن|مرگ|حمله|اصابت")
                        + r")")
_ATTACK_EN = re.compile(r"\b(?:kill(?:s|ed)|hit|struck|strikes?|attack(?:s|ed)?|dies|died)\b", I)


def told_first(ms):
    """Keys of the reports telling the incident itself, when the story of a sailor killed or hurt also has reports telling
    only what followed; else an empty set. The story's headline is taken from them (cluster._pick)."""
    if not any((mark(m) or {}).get("k") == "crew" for m in ms):
        return set()
    told = set()
    for m in ms:
        x = mark(m)
        if not x or x["k"] != "crew":
            continue
        fa = to_latin_digits(fa_norm(m.get("ti") or "")) if m.get("lang") == "fa" else ""
        en = "" if fa else m.get("en_ti") or m.get("ti") or ""
        if (fa and not _FOLLOW_FA.search(fa)) or (en and not _FOLLOW_EN.search(en) and _ATTACK_EN.search(en)):
            told.add(m["k"])
    return told if told and len(told) < len(ms) else set()
