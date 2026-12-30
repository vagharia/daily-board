"""Escalation index (0-100), warning lights and map hotspots.

The index measures one thing above all: how close Iran, America and Israel are to war, or how deep in it they are.
Four parts, each 0-100, over the last 24 hours (newer stories weigh more, 6h half-life; each story counts once):

  acts (40%)       military action that happened: strikes, attacks at sea, Hormuz closed. A sum that saturates, so
                   two strikes count for more than one but thirty don't run off the scale.
  threats (20%)    what points towards war: ultimatums, threats, carriers and bombers sent, embassies evacuated,
                   talks breaking down.
  spread (15%)     how many fronts are hot at once (Iran, Israel, the Persian Gulf and Hormuz, Lebanon, Iraq, Yemen
                   and Saudi Arabia, Syria).
  signals (25%)    what can be measured: Hormuz traffic and incidents, airspace risk and fresh official warnings,
                   a jump in Brent.

Who is involved sets the weight: Iran against America or Israel counts in full, Iran and the Persian Gulf states
at 70%, the side fronts (the Houthis and Saudi Arabia, Hezbollah and Israel in Lebanon, Iraq's militias) at 25%,
and their everyday reports ("secondary", fronts.py) at a quarter of that. The side fronts count in "spread" only for
a big turn there. On their own they can take the index to "moderate tension" at most: above 50 only the main front
counts (Iran, America, Israel and the Persian Gulf), above 75 only Iran against America or Israel.

Not counted: one Telegram channel's unconfirmed report, denials, analysis and opinion, past events, Putin on trade.

Good news lowers it only when it is real and between the warring parties (peace_state): a ceasefire in force that has
held 6 hours (what came before it then counts at a quarter), or formal talks that took place (threats at 70% for a
day). A proposal, a mediator's visit, a phone call or "a deal is close" changes nothing. A confirmed direct strike
after either ends the effect.
"""
import math
import re

from . import deploy, evac, lamps
from .aviation import recent_warnings
from .lexicon import PLACES
from .sources import BY_ID
from .util import fa_norm, now

ZONES = [(25, "آرام نسبی", "Relative calm"), (50, "تنش متوسط", "Moderate tension"),
         (75, "تنش بالا", "High tension"), (101, "بحرانی", "Critical")]

LIGHTS = [
    ("strike", "حمله نظامی مستقیم", "Direct military strike"),
    ("hormuz", "حادثه دریایی / هرمز", "Hormuz / shipping incident"),
    ("airspace", "هشدار یا بسته شدن حریم هوایی", "Airspace warning / closure"),
    ("deploy", "اعزام ناو و هواپیماهای نظامی", "Carrier / military aircraft deployment"),
    ("evac", "تخلیه سفارت / هشدار سفر", "Embassy evacuation / travel alert"),
    ("ultimatum", "اولتیماتوم / ضرب‌الاجل", "Ultimatum / deadline"),
    ("oil", "جهش قیمت نفت", "Oil price spike"),
]
STATE_ACTORS = {"us", "il", "ir", "gulf"}


def zone(v):
    for i, (hi, fa, en) in enumerate(ZONES):
        if v < hi:
            return i, fa, en
    return 3, ZONES[-1][1], ZONES[-1][2]


def news_component(clusters, t):
    beta, half = 6.0, 6 * 3600
    num = den = 0.0
    # neutral prior so a quiet day sits low but not at zero
    w0 = 6 * math.exp(beta * 0.15)
    num += 15 * w0
    den += w0
    for c in clusters:
        age = t - c["u"]
        if age > 24 * 3600 or age < -3600:
            continue
        decay = 0.5 ** (max(0, age) / half)
        rel = max(m.get("rel", 0.6) for m in c["m"])
        s = c["sev"]
        w = math.exp(beta * s / 100) * decay * (0.6 + 0.4 * rel) * (1.0 if c.get("core", True) else 0.4)
        num += s * w
        den += w
    return round(num / den, 1) if den else 15.0


LEVEL_SCORE = {1: 85, 2: 60, 3: 35, 4: 15}


def aviation_score(av, t):
    """Mean risk level of the core countries' airspace, nudged up by official warnings of the last 3 days."""
    core = [c for c in (av or {}).get("countries", []) if c.get("core") and c.get("level")]
    if not core:
        return None
    mean = lambda cs: sum(LEVEL_SCORE.get(c["level"], 15) for c in cs) / len(cs)  # noqa: E731
    # Ben Gurion's flight board (aviation.tlv_entry, core only at level 2 or worse) may raise the mean, never lower it
    official = [c for c in core if c.get("kind") != "flights"]
    base = max(mean(core), mean(official)) if official else mean(core)
    fresh = len(recent_warnings(av, t, 3 * 86400))
    return min(100.0, base + min(20.0, 4.0 * fresh))


def signals_component(av, sea, clusters, t):
    parts = []
    a = aviation_score(av, t)
    if a is not None:
        parts.append(("airspace", 0.35, a))
    sea_score = None
    h = (sea or {}).get("hormuz")
    if h and h.get("pct7") is not None:
        # level: how far traffic is below the pre-crisis normal
        disruption = max(0.0, 1 - h["pct7"] / 100)
        level = 100 * min(1.0, max(0.0, (disruption - 0.15) / 0.7))
        # trend: change vs the previous week, scaled by normal traffic (a drop pushes up, a recovery pulls down)
        trend = 50.0
        if h.get("prev7") is not None and h.get("pre"):
            trend = 50 + max(-50.0, min(50.0, (h["prev7"] - h["avg7"]) / h["pre"] * 300))
        sea_score = 0.4 * level + 0.6 * trend
    incidents = [c for c in clusters if t - c["u"] <= 24 * 3600 and "maritime_incident" in c.get("flags", [])
                 and c["tier"] in ("red", "orange")]
    if incidents:
        sea_score = max(sea_score or 0, 60 if any(c["tier"] == "red" for c in incidents) else 35)
    if sea_score is not None:
        parts.append(("sea", 0.65, sea_score))
    if not parts:
        return None, {}
    tw = sum(w for _, w, _ in parts)
    val = sum(w * v for _, w, v in parts) / tw
    return round(val, 1), {k: round(v, 1) for k, _, v in parts}


W_ACTS, W_THREATS, W_SPREAD, W_SIGNALS = 0.35, 0.25, 0.15, 0.25
HALF = 6 * 3600
ACT_FLAGS = {"kinetic", "maritime_incident", "hormuz_closure", "nuclear_red"}
# the deployment lamp: the story's and the lamp report's own severity (deploy.lamp decides what the headline tells)
DEPLOY_STORY_SEV = 50
STRIKE_STORY_SEV = 66
DEPLOY_ITEM_SEV = 56
THREAT_FLAGS = {"ultimatum", "threat", "kinetic_threat", "deploy", "evac", "pullback_me", "talks_fail", "retaliation",
                "alert"}
SKIP_FLAGS = {"denial", "past", "opinion", "analysis", "powers_soft", "sport", "third", "side_note"}
IR_LAND = {"tehran", "isfahan", "natanz", "fordow", "bushehr", "bandar_abbas", "kharg", "tabriz", "shiraz", "chabahar",
           "baluchestan", "w_border", "qeshm", "kish", "abu_musa"}     # the islands are Iran's soil
IR_SEA = {"hormuz", "persian_gulf", "gulf_oman"}
NEAR_IRAN = IR_LAND | IR_SEA | {"arabian_sea"}
PROXY = {"yemen", "lebanon", "iraq", "syria"}
PROXY_GEO = {"baghdad", "erbil", "ain_asad", "sanaa", "hodeidah", "red_sea", "bab", "lebanon", "riyadh", "east_sa"}
FRONTS = {"ir": "iran", "il": "israel", "gulf": "gulf", "lebanon": "lebanon", "iraq": "iraq", "yemen": "yemen",
          "syria": "syria"}
CRITICAL = 75
MAIN_ONLY = 50          # above this only the main front counts (theatre >= 0.5)
SIDE_W = 0.25           # a side front's weight (Yemen and Saudi Arabia, Lebanon, Iraq's militias, Syria)
SIDE_SECONDARY = 0.25   # a side front's everyday report, on top of that
K_ACTS, K_THREATS, K_SPREAD = 4.0, 3.0, 3.0


def theatre(c):
    """How much a story is about the Iran-America-Israel war: 1 (Iran against America or Israel), 0.7 (Iran alone, Iran
    and the Persian Gulf states, or America and Israel in the region with no other front named), 0.5 (Iran's name
    next to another front: "US strikes Iran-backed militia in Iraq"), SIDE_W (another front)."""
    ctry, geo = set(c.get("ctry", [])), set(c.get("geo", []))
    iran = "ir" in ctry or bool(geo & (IR_LAND | IR_SEA))
    us_il = bool(ctry & {"us", "il"})
    proxy = bool(ctry & PROXY or geo & PROXY_GEO) and not geo & IR_LAND
    if iran:
        if proxy:
            return 0.5
        return 1.0 if us_il else 0.7
    if us_il and not proxy:
        return 0.7
    return SIDE_W


def _counted(c, t, pre=None):
    """(flags, weight) of a story the index counts, or None. pre = (time, factor): a story that began before that
    time (a ceasefire that has held) counts at that factor."""
    age = t - c["u"]
    if age > 24 * 3600 or age < -3600 or c.get("unconf") or not c.get("core", True):
        return None
    fl = set(c.get("flags", []))
    if fl & SKIP_FLAGS:
        return None
    w = 0.5 ** (max(0, age) / HALF)
    if pre and c.get("t", c["u"]) < pre[0]:
        w *= pre[1]
    return fl, w


def _saturate(x, k):
    return 100.0 * (1 - math.exp(-x / k))


def pillars(clusters, av, sea, markets, t, direct_only=False, pre=None, min_w=0.0):
    """The four parts of the index; direct_only leaves out everything that isn't Iran against America or Israel,
    min_w every story weighed below it (the side fronts)."""
    acts = threats = 0.0
    fronts = {}
    for c in clusters:
        got = _counted(c, t, pre)
        if not got:
            continue
        fl, decay = got
        w = theatre(c)
        if (direct_only and w < 1) or w < min_w:
            continue
        sec = SIDE_SECONDARY if "secondary" in fl and w < 0.5 else 1.0
        s = c["sev"]
        # serious events count far more than borderline ones: ((sev - floor) / 30)^2
        if fl & ACT_FLAGS and s >= 60:
            acts += ((s - 55) / 30) ** 2 * decay * w * w * sec
        elif fl & THREAT_FLAGS and s >= 50:
            threats += ((s - 45) / 30) ** 2 * decay * w * w * sec
        if s >= 60 and fl & (ACT_FLAGS | THREAT_FLAGS) and (w >= 0.5 or (s >= 70 and "secondary" not in fl)):
            # a side front is hot only for a big turn there, not for its everyday strikes
            for k in set(c.get("ctry", [])) & set(FRONTS):
                if not direct_only or k in ("ir", "il"):
                    fronts[FRONTS[k]] = max(fronts.get(FRONTS[k], 0), decay * (1.0 if s >= 70 else 0.5) * (1.0 if w >= 0.7 else 0.5))
    raw = {"acts": round(acts, 2), "threats": round(threats, 2), "spread": round(sum(fronts.values()), 2)}
    a = _saturate(acts, K_ACTS)
    th = _saturate(threats, K_THREATS)
    sp = _saturate(sum(fronts.values()), K_SPREAD)
    sig, parts = signals_component(av, sea, clusters, t)
    b = (markets or {}).get("brent") or {}
    oil = b.get("chg24Pct")
    if sig is not None and oil is not None and oil > 2:
        sig = min(100.0, sig + min(15.0, (oil - 2) * 3))           # a jump in Brent
    if direct_only:
        sig = None
    return {"acts": round(a, 1), "threats": round(th, 1), "spread": round(sp, 1),
            "signals": None if sig is None else round(sig, 1), "raw": raw}, parts


def combine(p):
    ws = [(W_ACTS, p["acts"]), (W_THREATS, p["threats"]), (W_SPREAD, p["spread"])]
    if p.get("signals") is not None:
        ws.append((W_SIGNALS, p["signals"]))
    return sum(w * v for w, v in ws) / sum(w for w, _ in ws)


_SEA_FLAGS = {"maritime_incident", "hormuz_closure"}
# America's or Israel's own forces in an incident at sea: then it is war between them and Iran, not on shipping
_MIL_SEA = re.compile(r"\b(u\.?s\.? ?navy|us navy|u\.?s\.? (warship|destroyer|carrier|vessel|forces|military|helicopters?)"
                      r"|american (warship|destroyer|carrier|forces|navy)|uss [a-z]|navy (destroyer|warship)|centcom (strikes?"
                      r"|struck|destroy\w*|sank)|israeli (navy|warship))\b|"
                      + "|".join(fa_norm(x) for x in ("ناو آمریکا", "ناوشکن آمریکا", "ناو هواپیمابر", "نیروی دریایی آمریکا",
                                                       "ناوگان آمریکا", "نیروهای آمریکایی", "ارتش آمریکا", "بالگرد آمریکا",
                                                       "ناو اسرائیل", "نیروی دریایی اسرائیل")), re.I)


def _at_sea(c):
    return bool(set(c.get("flags", [])) & _SEA_FLAGS)


# ships of commerce: America's forces firing on a cargo ship or a tanker to enforce the blockade, or a tanker on a
# mine, is shipping, not war between the forces ("US forces disabled cargo vessel in Gulf of Oman")
_COMMERCE = re.compile(r"\b(cargo|commercial|merchant|mercantile|tankers?|bulk ?carriers?|bulkers?|container ships?|(?:car|vehicle) carriers?"
                       r"|freighters?|blockade|sanctions?)\b|"
                       + "|".join(fa_norm(x) for x in ("کشتی باری", "کشتی تجاری", "نفتکش", "فله بر", "کانتینربر", "خودروبر", "کشتی حمل خودرو",
                                                        "محاصره", "تحریم")), re.I)
# a warship named is war whatever else the headline says ("IRGC boats fire on US destroyer escorting tankers")
_WARSHIP = re.compile(r"\b(warships?|destroyers?|aircraft carriers?|uss [a-z]|frigates?)\b|"
                      + "|".join(fa_norm(x) for x in ("ناو آمریکا", "ناوشکن", "ناو هواپیمابر", "ناو اسرائیل",
                                                       "ناو جنگی")), re.I)


def _sea_war(c):
    """An incident at sea between Iran and America's or Israel's own forces (not ships of commerce)."""
    for m in c.get("m", []):
        if "us_sea_op" in (m.get("flags") or []):
            continue
        text = fa_norm(m.get("ti") or "") + " " + (m.get("en_ti") or "")
        if _MIL_SEA.search(text) and (_WARSHIP.search(text) or not _COMMERCE.search(text)):
            return True
    return False


def direct_strikes(clusters, t, hours=12, since=None):
    """Confirmed military action between Iran and America or Israel (serious, reported by at least two outlets) in
    the last `hours` hours."""
    out = []
    for c in clusters:
        got = _counted(c, t)
        # from the story's first report, on land and at sea: outlets retelling a strike or an incident keep its
        # latest report fresh for many hours
        last = c.get("t", c["u"])
        if not got or t - last > hours * 3600 or (since and c.get("t", c["u"]) < since):
            continue
        fl, _ = got
        if fl & ACT_FLAGS and "secondary" not in fl and c["sev"] >= 80 and c.get("ns", 1) >= 2 \
                and not c.get("single") and theatre(c) >= 1:
            out.append(c)
    return out


# whose account a report is: Iran's own outlets, America's and Israel's, or neither (wires, the region, Persian
# outlets abroad, maritime and defence trackers); Telegram channels are no one's confirmation
_SIDE = {"iran": "ir", "us": "us_il", "il": "us_il", "official": "us_il", "tg": None}
_CLAIM = re.compile(r"\b(says?|said|claims?|claimed|according to|reportedly|state (media|tv)|alleg\w+)\b|"
                    + "|".join(fa_norm(x) for x in ("ادعا", "مدعی", "به گفته", "اعلام کرد", "اطلاعیه", "خبر داد",
                                                     "می گوید", "گفته است")), re.I)
_CONFIRM = re.compile(r"\b(ukmto|centcom|pentagon|ambrey|confirm\w*|satellite|witness\w*)\b|"
                      + "|".join(fa_norm(x) for x in ("مرکز عملیات تجارت دریایی", "سنتکام", "پنتاگون", "تایید کرد",
                                                       "تایید شد", "آمبری", "تصاویر ماهواره", "شاهدان")), re.I)


def _side(m):
    g = (BY_ID.get(m.get("s")) or {}).get("group")
    return _SIDE.get(g, "neutral")


def independent(c):
    """A strike told by someone other than the side that announced it: an IRGC statement carried by every Iranian
    outlet is still one account. A report counts if it comes from another side (or from neither) and doesn't only
    relay the claim ("Iran says…", "ادعای سپاه…"), unless it names its own confirmation (UKMTO, CENTCOM…)."""
    ms = sorted((m for m in c.get("m", []) if _side(m)), key=lambda m: m.get("t", 0))
    if not ms:
        return False
    first = _side(ms[0])
    claimant = first if first != "neutral" else None
    for m in ms:
        sd = _side(m)
        if sd == claimant:
            continue
        ti, su = fa_norm(m.get("ti") or ""), fa_norm((m.get("su") or "")[:400])
        if not _CLAIM.search(ti) or _CONFIRM.search(ti + " " + su):
            return True
    return False


# a report of a strike as it comes (blasts heard, air defence firing, "now"), or one that says it is another strike
_LIVE = re.compile(r"\b(explosions?|blasts?) (were |was |are )?(heard|rock\w*|reported)|sounds? of (explosions?|blasts?)"
                   r"|heard (explosions?|blasts?)|air defen[cs]es? (activated|fired|active)|sirens?|right now|just now"
                   r"|(new|fresh|another|second|renewed) (wave of )?(strikes?|attacks?|wave)|\bagain\b|"
                   + "|".join(fa_norm(x) for x in ("صدای انفجار", "صدای چند انفجار", "شنیده شدن", "شنیده شد",
                                                    "شنیده‌شدن", "پدافند", "هم اکنون", "هم‌اکنون", "همین الان",
                                                    "دقایقی پیش", "لحظاتی پیش", "آژیر", "موج جدید", "حمله جدید",
                                                    "حملات جدید", "دوباره", "مجدد", "بار دیگر")), re.I)
RETOLD_SPAN = 24 * 3600     # a story without a report as it comes joins a strike at the same place this long after it


def _live(c):
    """A story that tells a strike as it happens (or a new one), not only what followed one."""
    if "witness" in c.get("flags", []):
        return True
    return any(_LIVE.search(fa_norm(m.get("ti") or "") + " " + (m.get("en_ti") or "")) for m in c.get("m", []))


def distinct(cs):
    """Strikes counted once per incident: stories of the same kind (ships, or anything else) at the same place within
    six hours are one incident told twice ("UKMTO: a ship on fire in Hormuz" and "IRGC: three tankers exploded").
    A later story at the same place with no report as it comes ("official: no damage from the US strike on Qeshm",
    "Trump confirms strikes on Qeshm", an analysis) is what followed the strike, up to 24 hours after it."""
    out = []
    for c in sorted(cs, key=lambda c: c.get("t", c["u"])):
        where = set(c.get("geo", [])) or set(c.get("ctry", []))
        ship = "maritime_incident" in c.get("flags", [])
        span = 6 * 3600 if _live(c) else RETOLD_SPAN
        if not any(abs(c.get("t", c["u"]) - o.get("t", o["u"])) <= span and ship == ("maritime_incident" in o.get("flags", []))
                   and where & (set(o.get("geo", [])) or set(o.get("ctry", []))) for o in out):
            out.append(c)
    return out


def iran_side(c):
    """An attack in Hormuz or the Persian Gulf, or on Iran's soil (its border regions included), named by place;
    a story that only mentions Tehran next to places abroad isn't one."""
    g, ctry = set(c.get("geo", [])), set(c.get("ctry", []))
    if g & IR_SEA:
        return True
    if g & IR_LAND:
        return not (g - IR_LAND - {"arabian_sea"})
    return not g and "ir" in ctry and not ctry & PROXY


def _confirmed(c):
    return c.get("ns", 1) >= 2 and not c.get("single")


def pressure(clusters, t, pre=None):
    """How much is going on, counted: separate confirmed serious attacks of the last day (missiles, drones, ships,
    border clashes; those on Iran's side, in Hormuz or by Iran count 1.5, the rest 1; attacks on the same place
    within six hours count once), threats and hostile statements about
    Iran of the last day, and military build-ups of the last three days (carriers, bombers, tankers; 1.5 when they
    are near Iran). Each story counts once however many outlets carry it."""
    acts = threats = build = 0.0
    seen_acts = []                              # (latest, first report, place) of attacks counted, so one attack told in several
    for c in sorted(clusters, key=lambda c: c["u"]):          # stories counts once

        age = t - c["u"]
        if age > 72 * 3600 or age < -3600 or c.get("unconf") or not c.get("core", True):
            continue
        fl = set(c.get("flags", []))
        if fl & SKIP_FLAGS:
            continue
        w, s = theatre(c), c["sev"]
        k = pre[1] if pre and c.get("t", c["u"]) < pre[0] else 1.0
        near = bool(set(c.get("geo", [])) & NEAR_IRAN or "ir" in c.get("ctry", []))
        if age <= 24 * 3600 and fl & ACT_FLAGS and s >= 70 and "secondary" not in fl and _confirmed(c):
            where = frozenset(c.get("geo", [])) or frozenset(c.get("ctry", []))
            # what followed a strike (no report as it comes) is that strike, up to a day after it began
            retold = not _live(c)
            if not any(where & pl and (abs(c["u"] - u) <= 6 * 3600
                                       or retold and abs(c.get("t", c["u"]) - t0) <= RETOLD_SPAN)
                       for u, t0, pl in seen_acts):
                seen_acts.append((c["u"], c.get("t", c["u"]), where))
                # a big turn on a side front counts as half an attack
                acts += (1.5 if iran_side(c) else 1.0 if w >= 0.5 else 0.5) * k
        elif age <= 24 * 3600 and fl & (THREAT_FLAGS - {"deploy"}) and s >= 55 and w >= 0.7:
            threats += (1.5 if w >= 1 else 1.0) * k
        elif age <= 24 * 3600 and "statement" in c.get("topics", []) and s >= 55 and w >= 0.7:
            threats += 0.5 * k
        if "deploy" in fl and s >= 50:
            build += (1.5 if near else 1.0) * k
    return {"acts": acts, "threats": threats, "build": build}


def floor_for(n, start, base, top, k):
    """A level that rises with each extra event, by less each time: base at `start` events, approaching top."""
    if n < start:
        return 0.0
    return base + (top - base) * (1 - math.exp(-(n - start + 1) / k))


def pressure_floor(pr):
    """The least the counts say, never above high tension (only Iran against America or Israel is critical):
    attacks: 1 -> 35 (40 on Iran's side), 2 -> 55, 3 -> 59, 5 -> 64, 10 -> 71, 20 -> 74; threats: 3 -> 33, 10 -> 47, 20 -> 54, 35 -> 58;
    build-ups: 2 -> 42, 4 -> 51, 6 -> 55, 10 -> 59."""
    one = 0.0 if pr["acts"] < 1 else 35.0 if pr["acts"] < 1.5 else 40.0     # a single attack: moderate tension
    f = max(floor_for(pr["acts"], 2, 50, CRITICAL - 1, 4.3) if pr["acts"] >= 2 else one,
            floor_for(pr["threats"], 3, 30, 60, 12),
            floor_for(pr["build"], 2, 35, 60, 3))
    return min(f, CRITICAL - 1)


CEASEFIRE_PROBATION = 6 * 3600
CEASEFIRE_PRE = 0.25
TALKS_WINDOW = 24 * 3600
TALKS_THREATS = 0.7


def peace_state(clusters, t):
    """What lowers the index, and nothing else does (deesc.py sets the flags, cluster.py the times):
    - a ceasefire between Iran and America or Israel in force, confirmed by one of their senior officials, not denied,
      that has held 6 hours: everything from before it counts at a quarter;
    - formal talks between their senior people that took place in the last 24 hours: threats count at 70%.
    The first confirmed direct strike after either ends it."""
    out = {}
    cease = max((c["cease_t"] for c in clusters if c.get("cease_t") and t - c["cease_t"] <= 7 * 86400), default=None)
    if cease:
        broken = any(c.get("t", c["u"]) > cease + 600 for c in direct_strikes(clusters, t, hours=24 * 7))
        denied = any(c.get("deny_t") and c["deny_t"] >= cease - 3600 for c in clusters)
        if not broken and not denied:
            out["ceasefire"] = {"since": cease, "active": t - cease >= CEASEFIRE_PROBATION}
    talks = max((c["talks_t"] for c in clusters if c.get("talks_t") and 0 <= t - c["talks_t"] <= TALKS_WINDOW),
                default=None)
    if talks and not any(c.get("t", c["u"]) > talks + 600 for c in direct_strikes(clusters, t, hours=24)):
        out["talks"] = talks
    return out


def index_value(clusters, av, sea, markets, t):
    peace = peace_state(clusters, t)
    cf = peace.get("ceasefire")
    pre = (cf["since"], CEASEFIRE_PRE) if cf and cf["active"] else None
    p, parts = pillars(clusters, av, sea, markets, t, pre=pre)
    if peace.get("talks"):
        p["threats"] = round(p["threats"] * TALKS_THREATS, 1)
    v = combine(p)
    if v >= MAIN_ONLY:
        # the side fronts can make it "moderate tension", only the main front more
        m, _ = pillars(clusters, av, sea, markets, t, pre=pre, min_w=0.5)
        if peace.get("talks"):
            m["threats"] = round(m["threats"] * TALKS_THREATS, 1)
        m["signals"] = p["signals"]
        v = max(MAIN_ONLY - 1, min(v, combine(m)))
    if v >= CRITICAL:
        # the other fronts can make it "high tension", only Iran, America and Israel "critical"
        d, _ = pillars(clusters, av, sea, markets, t, direct_only=True, pre=pre)
        direct = (W_ACTS * d["acts"] + W_THREATS * d["threats"] + W_SPREAD * d["spread"]
                  + W_SIGNALS * (p["signals"] or 0)) / (W_ACTS + W_THREATS + W_SPREAD + W_SIGNALS)
        v = max(CRITICAL - 1, min(v, direct))
    # anything that is war between Iran and America or Israel lifts the index however quiet the rest is: one confirmed
    # strike to "high tension", two separate ones (or one very large) to "critical"
    # "critical" counts only strikes told by someone other than the side that announced it
    allds = direct_strikes(clusters, t, since=pre[0] if pre else None)
    # attacks on tankers and other ships of commerce raise the index through the count of attacks, but only war
    # between Iran and America's or Israel's own forces makes it critical
    crit = [c for c in allds if not _at_sea(c) or _sea_war(c)]
    ind = distinct([c for c in crit if independent(c)])
    ds = distinct(ind + [c for c in allds if c not in ind])        # an incident confirmed somewhere counts as that
    # (one very large strike counts like two; one ship hit or on fire never is one)
    if len(ind) >= 2 or any(c["sev"] >= 90 and c.get("ns", 1) >= 3 and "maritime_incident" not in c.get("flags", [])
                            for c in ind):
        v = max(v, CRITICAL + min(15, 4 * (len(ind) - 1)))
    elif ds:
        v = max(v, 65)
    # more attacks, more threats, a bigger build-up: a higher level (one attack alone is moderate tension)
    pr = pressure(clusters, t, pre=pre)
    v = max(v, pressure_floor(pr))
    p["direct"] = len(ds)
    p["direct_ind"] = len(ind)
    if peace:
        p["peace"] = {"ceasefire": bool(pre), "ceasefire_probation": bool(cf and not cf["active"]),
                      "talks": bool(peace.get("talks"))}
    p["counts"] = {k: round(x, 1) for k, x in pr.items()}
    return int(max(0, min(100, round(v)))), p, parts


def compute_index(clusters, av, sea, hist, markets=None):
    t = now()
    v, p, parts = index_value(clusters, av, sea, markets, t)
    n = news_component(clusters, t)          # the old measure, kept alongside for comparison
    zi, zfa, zen = zone(v)
    # points of the earlier formula (no version mark) aren't comparable: the history restarts with this one
    hist = [h for h in hist if h[0] >= t - 30 * 86400 and len(h) > 4 and h[4] == 2]
    if hist and int(hist[-1][0] // 600) == int(t // 600):
        hist[-1] = [t, v, n, p["signals"], 2]   # rounds run every 5 minutes; keep one point per 10-minute slot
    else:
        hist.append([t, v, n, p["signals"], 2])
    past = [h for h in hist if h[0] <= t - 23.5 * 3600]
    delta = v - past[-1][1] if past else None
    week = [[h[0], h[1]] for h in hist if h[0] >= t - 7 * 86400]
    # thin the weekly series to <= 1 point per hour for the sparkline
    thin, last = [], 0
    for q in week:
        if q[0] - last >= 3500 or q is week[-1]:
            thin.append(q)
            last = q[0]
    return {"value": v, "zone": zi, "label_fa": zfa, "label_en": zen, "pillars": p, "news": n,
            "signals": p["signals"], "parts": parts, "delta24": delta, "history": thin}, hist


# Saudi Arabia is fighting the Houthis, and part of its sky is already closed: its flights suspended or airports shut
# (or flights to them cancelled) say nothing new about the war with Iran, so they don't light the airspace lamp. Iraq,
# the Emirates, Jordan... closing theirs is a sign, and so is a report naming one of them next to Saudi Arabia.
_SAUDI_AIR = re.compile(r"\b(saudi|riyadh|jeddah|jiddah|dammam|abha|jizan|jazan|najran|khamis mushait|taif|medina"
                        r"|mecca|tabuk|aramco)\b|عربستان|سعودی|ریاض|جده|دمام|ابها|جیزان|جازان|نجران|خمیس|طائف|مدینه"
                        r"|مکه|تبوک|آرامکو", re.I)
_OTHER_AIR = re.compile(r"\b(iran\w*|iraq\w*|jordan\w*|israel\w*|qatar\w*|kuwait\w*|bahrain\w*|oman\w*|syria\w*"
                        r"|lebanon|tehran|baghdad|amman|doha|manama|muscat)\b|ایران|عراق|اردن|اسرائیل|قطر|کویت|بحرین"
                        r"|عمان|سوریه|لبنان|تهران|بغداد|دوحه|منامه|مسقط", re.I)
_UAE_AIR = re.compile(r"\b(uae|emirat\w*|dubai|abu dhabi|sharjah)\b|امارات|دبی|ابوظبی|شارجه", re.I)
_TO_SAUDI = re.compile(r"\bto (saudi|riyadh|jeddah|dammam)|به (عربستان|ریاض|جده|دمام)", re.I)


def saudi_air(m):
    """An airspace report about Saudi Arabia alone: its airports, its sky, flights to it (lamp: not counted)."""
    if m.get("front") == "saudi_houthi":
        return True
    head = " ".join(x for x in (m.get("ti"), m.get("en_ti")) if x)
    if not _SAUDI_AIR.search(head) or _OTHER_AIR.search(head):
        return False
    return not (_UAE_AIR.search(head) and not _TO_SAUDI.search(head))


def _air_lamp(m):
    return lamps.air(m) and not saudi_air(m)


def _gate(flags):
    """The headline check of a lamp (lamps.py): a strike told as done in the war itself, an incident at sea or the
    strait closed told as done, an airspace closure (not a reopening, not Saudi Arabia's own sky)."""
    return {frozenset({"kinetic"}): lamps.strike, frozenset({"maritime_incident", "hormuz_closure"}): lamps.sea,
            frozenset({"airspace"}): _air_lamp}.get(frozenset(flags))


def _ev_cluster(c, flags=()):
    """A story as a lamp's evidence line. Its headline is the story's own when the item it comes from carries the
    lamp's flag; otherwise the headline of the item that lit the lamp ("flights suspended at Riyadh airport" under a
    story titled with the Houthis' claim), so the line says why the lamp is on."""
    line = {"type": "cluster", "id": c["id"], "fa": c.get("fa", {}).get("ti", ""), "en": c.get("en", {}).get("ti", ""),
            "tier": c["tier"], "t": c["u"]}
    flags = set(flags)
    if not flags:
        return line
    told = flags & {"deploy", "ultimatum"}

    def lit(m):
        if flags == {"deploy"}:
            return deploy.lamp(m)
        if _gate(flags):
            return _gate(flags)(m) and "digest" not in (m.get("flags") or [])
        if told:
            return bool(set(m.get("tf") or []) & told) and "digest" not in (m.get("flags") or [])
        if flags == {"airspace"} and saudi_air(m):
            return False
        return bool(set(m.get("flags") or []) & flags)

    byk = {m["k"]: m for m in c.get("m", [])}
    if any(lit(byk[k]) for k in (c.get("en_from"), c.get("fa_from")) if k in byk):
        return line
    ms = sorted((m for m in c.get("m", []) if lit(m)), key=lambda m: (m.get("lang") != "fa", -m.get("sev", 0),
                                                                      -m.get("rel", 0)))
    if not ms:
        return line
    m = ms[0]
    if m.get("lang") == "fa":
        line["fa"], line["en"] = m["ti"], m.get("en_ti") or m["ti"]
    else:
        line["fa"] = line["en"] = m["ti"]
        line["_tr"] = m["ti"]                  # an English headline: compute_lights translates it for the Persian line
    return line


def _event_keys(c):
    """What a story tells, to spot two stories about one event: deployments (count, kind, destination), places of
    incidents at sea, and its headlines' words."""
    from . import deploy, vessel
    from .cluster import tokens
    deps = {d for d in (deploy.mark(m) for m in c["m"]) if d}
    ships = [x for x in (vessel.mark(m) for m in c["m"]) if x]
    heads = [tokens(m.get("en_ti") or m.get("ti") or "") for m in c["m"][:8]]
    return deps, ships, heads


def _same_event(a, b):
    from . import vessel
    if a[0] & b[0]:
        return True
    if any(vessel.same(x, y) for x in a[1] for y in b[1]):
        return True
    for x in a[2]:
        for y in b[2]:
            if x and y and len(x & y) >= 4 and len(x & y) / len(x | y) >= 0.6:
                return True
    return False


def _distinct(cs, n):
    """The first n stories that are not about an event already listed."""
    out, keys = [], []
    for c in cs:
        k = _event_keys(c)
        if any(_same_event(k, x) for x in keys):
            continue
        out.append(c)
        keys.append(k)
        if len(out) == n:
            break
    return out


def compute_lights(clusters, av, sea, markets, t=None, translate=None):
    t = t or now()
    recent = [c for c in clusters if t - c["u"] <= 72 * 3600]

    def by_flag(flags, min_sev=60, need_state_actor=False, exclude=()):
        on, watch = [], []
        for c in recent:
            if flags == {"deploy"}:
                # the deployment lamp: a report whose own headline tells of forces of the war's sides sent toward the
                # Middle East or Iran (deploy.lamp: what, on the way, where to; not a plan, a denial, another country's
                # forces); its destination stands for the core check
                if "deploy" not in c.get("flags", []) or c["sev"] < DEPLOY_STORY_SEV \
                        or set(c.get("flags", [])) & {"kinetic", "denial", "past"} or c.get("unconf"):
                    continue
                if not any(deploy.lamp(m) and m.get("sev", 0) >= DEPLOY_ITEM_SEV for m in c["m"]):
                    continue
                (on if t - c["u"] <= 24 * 3600 else watch).append(c)
                continue
            at_sea = flags == {"maritime_incident", "hormuz_closure"} and any(lamps.sea(m) for m in c["m"])
            if not (set(c.get("flags", [])) & flags or at_sea) or c["sev"] < min_sev or not c.get("core", True):
                continue
            if set(c.get("flags", [])) & set(exclude):
                continue
            if "denial" in c.get("flags", []) or "past" in c.get("flags", []):
                continue
            if c.get("unconf"):
                continue                       # one Telegram channel's report doesn't light a lamp
            air = [m for m in c["m"] if "airspace" in (m.get("flags") or [])]
            if flags == {"airspace"} and air and all(saudi_air(m) for m in air):
                continue                       # Saudi Arabia's own sky, closed in its war with the Houthis (saudi_air)
            gate = _gate(flags)
            if gate and not any(gate(m) for m in c["m"]):
                continue                       # nothing in a headline tells what the lamp is for (lamps.py)
            told = flags & {"deploy", "ultimatum", "evac"}
            if told and not any(set(m.get("tf") or []) & told and "digest" not in (m.get("flags") or [])
                                for m in c["m"]):
                continue                       # a deployment or an ultimatum only in the text, not in a headline
            if need_state_actor and not gate and not (set(c.get("ctry", [])) & STATE_ACTORS):
                continue                       # (the strike lamp's own check names the sides or a city of Iran)
            if "evac" in flags and not any("evac" in (m.get("tf") or []) and evac.mark(m) for m in c["m"]):
                continue                       # an order to leave: who orders, which country, told in a headline
            if "evac" in flags and any(evac.stale(m) for m in c["m"]):
                continue                       # an order retold days after it took effect
            # an order to leave a country: from when it was first reported, not from outlets retelling it later
            last = c["t"] if flags == {"evac"} else c["u"]
            (on if t - last <= 24 * 3600 else watch).append(c)
        return on, watch

    res = {}
    # the headline check (lamps.strike) is strict, so one outlet's "Explosions heard in Shiraz" (70) is enough
    on, watch = by_flag({"kinetic"}, STRIKE_STORY_SEV, need_state_actor=True, exclude=("maritime_incident",))
    res["strike"] = (on, watch, [])
    on, watch = by_flag({"maritime_incident", "hormuz_closure"}, 60)
    res["hormuz"] = (on, watch, [])
    on, watch = by_flag({"airspace"}, 66)
    data, watch_data = [], []
    for c, w in recent_warnings(av, t, 3 * 86400):
        line = {"type": "data", "fa": f"{c['fa']}: {w.get('src', '')} {w.get('ref', '')}".strip(),
                "en": f"{c['en']}: {w.get('src', '')} {w.get('ref', '')}".strip()}
        (data if t - (w.get("issued") or 0) <= 86400 else watch_data).append(line)
    res["airspace"] = (on, watch + ([{"_data": d} for d in watch_data] if not on and not data else []), data[:3])
    # an attack story is evidence for the strike light, not for a build-up, even when it names a carrier or a base
    on, watch = by_flag({"deploy"}, 62, exclude=("kinetic",))
    res["deploy"] = (on, watch, [])
    on, watch = by_flag({"evac"}, 66)
    res["evac"] = (on, watch, [])
    on, watch = by_flag({"ultimatum"}, 66)
    res["ultimatum"] = (on, watch, [])
    data = []
    b = (markets or {}).get("brent") or {}
    if b.get("chg24Pct") is not None and b["chg24Pct"] >= 5:
        data.append({"type": "data", "fa": f"نفت برنت {b['chg24Pct']}+٪ در ۲۴ ساعت", "en": f"Brent +{b['chg24Pct']}% in 24h"})
    on_c, watch_c = by_flag({"oil_spike"}, 50)
    res["oil"] = (on_c if data else [], watch_c + (on_c if not data else []), data)

    lamp_flags = {"strike": {"kinetic"}, "hormuz": {"maritime_incident", "hormuz_closure"}, "airspace": {"airspace"},
                  "deploy": {"deploy"}, "evac": {"evac"}, "ultimatum": {"ultimatum"}, "oil": {"oil_spike"}}
    out = []
    for key, fa, en in LIGHTS:
        on, watch, data = res[key]
        lf = lamp_flags[key]
        state = "on" if (on or data) else ("watch" if watch else "off")
        ev = [{"type": "data", **d} if "type" not in d else d for d in data]
        # one line per event: two stories of one event (the same deployment, the same incident at sea, nearly the
        # same headline) show once
        ev += [_ev_cluster(c, lf) for c in _distinct(sorted(on, key=lambda c: -c["sev"]), 4)]
        if state != "on":
            ws = sorted(watch, key=lambda c: -c.get("sev", 0))
            ev += ([_ev_cluster(c, lf) for c in _distinct([c for c in ws if "_data" not in c], 3)]
                   + [c["_data"] for c in ws if "_data" in c])[:3]
        out.append({"id": key, "fa": fa, "en": en, "state": state, "evidence": ev})
    src = [e["_tr"] for o in out for e in o["evidence"] if e.get("_tr")]
    if src:
        try:
            res_tr = translate(src) if translate else {}
        except Exception:  # noqa: BLE001 - an untranslated line keeps its English headline
            res_tr = {}
        for o in out:
            for e in o["evidence"]:
                if "_tr" in e:
                    e["fa"] = res_tr.get(e.pop("_tr")) or e["fa"]
    return out


def hotspots(clusters, t, window):
    from .cluster import REGION             # cluster builds on classify; imported here, where it is used
    acc = {}
    rank = {"yellow": 0, "orange": 1, "red": 2}
    for c in clusters:
        if t - c["u"] > window:
            continue
        # on the map an island in the strait is drawn as the strait: Qeshm's dot would sit under Hormuz's
        geos = []
        for g in c.get("geo", [])[:3]:
            g = REGION.get(g, g)
            if g not in geos:
                geos.append(g)
        for g in geos:
            if g not in PLACES:
                continue
            fa, en, lat, lon = PLACES[g][:4]
            h = acc.setdefault(g, {"id": g, "fa": fa, "en": en, "lat": lat, "lon": lon, "n": 0, "tier": "yellow",
                                   "ids": []})
            h["n"] += 1
            if rank[c["tier"]] > rank[h["tier"]]:
                h["tier"] = c["tier"]
            if len(h["ids"]) < 30:
                h["ids"].append(c["id"])
    return sorted(acc.values(), key=lambda h: (-rank[h["tier"]], -h["n"]))
