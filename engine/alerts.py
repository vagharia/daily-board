"""Telegram alerts: new red stories, warning lights switching on, index moving up a zone.

Setup for the user: create a bot with @BotFather, save its token as the repository secret
TELEGRAM_BOT_TOKEN, then send /start to the bot. Anyone who sends /start gets the alerts (the bot answers within a
round, about five minutes) and /stop ends them; the first chat is the owner's and also gets the technical reports.
Chat ids are stored encrypted (key derived from the token), so they never appear in the public repository or logs.
"""
import base64
import hashlib
import hmac
import html
import os
import time

import re

from . import abroad_strike, deploy, evac, http, pullback, vessel
from . import fronts
from .index import zone as _zone_of
from .cluster import _NEW_EN, _NEW_FA, abroad_mark, channel, gulf_key, gulf_main
from .translate import fix_terms
from .util import clip_sentence, fa_norm, log, now, truncate

API = "https://api.telegram.org/bot{token}/{method}"


def _key(token):
    return hashlib.sha256(b"daily-board/" + token.encode()).digest()


def _xor(data: bytes, key: bytes) -> bytes:
    stream = b""
    i = 0
    while len(stream) < len(data):
        stream += hmac.new(key, i.to_bytes(4, "big"), hashlib.sha256).digest()
        i += 1
    return bytes(a ^ b for a, b in zip(data, stream))


def seal(chat_id: str, token: str) -> str:
    return base64.urlsafe_b64encode(_xor(str(chat_id).encode(), _key(token))).decode()


def unseal(blob: str, token: str):
    try:
        return _xor(base64.urlsafe_b64decode(blob.encode()), _key(token)).decode()
    except Exception:  # noqa: BLE001
        return None


def _call(token, method, **payload):
    r = http.post(API.format(token=token, method=method), json_body=payload, timeout=20, retries=1)
    d = r.json()
    if not d.get("ok"):
        raise RuntimeError(d.get("description", "telegram error"))
    return d.get("result")


WELCOME = ("✅ <b>هشدارها فعال شد.</b>\nاز این به بعد خبرهای خیلی مهم و چراغ‌های هشدار اینجا ارسال می‌شن.\n"
           "برای قطع هشدارها /stop بفرست.")
AGAIN = "✅ هشدارها برای شما فعال است. برای قطعشان /stop بفرست."
BYE = "هشدارها قطع شد. هر وقت خواستی دوباره /start بفرست."


def _subs(state, token):
    """The chat ids that get the alerts (stored sealed)."""
    out = []
    for blob in state.get("subs", []):
        cid = unseal(blob, token)
        if cid and cid not in out:
            out.append(cid)
    return out


def _set_subs(state, token, ids):
    state["subs"] = [seal(c, token) for c in ids]


def poll(state, token):
    """Read the messages sent to the bot since the last round: /start subscribes a chat (the first one is the
    owner, who also gets the technical reports), /stop unsubscribes it. Each gets a reply."""
    owner = _owner(state, token)
    subs = _subs(state, token)
    if owner and owner not in subs:
        subs.insert(0, owner)
    try:
        updates = _call(token, "getUpdates", offset=state.get("upd", 0) + 1, timeout=0, allowed_updates=["message"])
    except Exception as e:  # noqa: BLE001
        log("telegram getUpdates failed:", str(e)[:80])
        return subs
    for u in updates or []:
        state["upd"] = max(state.get("upd", 0), u.get("update_id", 0))
        msg = u.get("message") or {}
        chat = msg.get("chat") or {}
        text = (msg.get("text") or "").strip()
        if chat.get("type") != "private" or not text.startswith("/"):
            continue
        cid = str(chat.get("id"))
        reply = None
        if text.startswith("/start"):
            reply = AGAIN if cid in subs else WELCOME
            if cid not in subs:
                subs.append(cid)
            if not owner:
                owner = cid
                state["chat"] = seal(cid, token)
        elif text.startswith("/stop"):
            if cid in subs:
                subs.remove(cid)
            reply = BYE
        if reply:
            try:
                _call(token, "sendMessage", chat_id=cid, text=reply, parse_mode="HTML",
                      link_preview_options={"is_disabled": True})
            except Exception as e:  # noqa: BLE001
                log("telegram reply failed:", str(e)[:80])
    _set_subs(state, token, subs)
    return subs


def _owner(state, token):
    env = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if env:
        return env
    return unseal(state["chat"], token) if state.get("chat") else None


def _chat_id(state, token):
    """The owner's chat (technical reports go only there)."""
    return _owner(state, token)


def send_all(state, token, subs, messages):
    """Send each message to every subscriber; a chat that blocked the bot is dropped. Returns messages sent."""
    ok, gone = 0, []
    for cid in subs:
        for msg in messages:
            try:
                _call(token, "sendMessage", chat_id=cid, text=msg, parse_mode="HTML",
                      link_preview_options={"is_disabled": True})
                ok += 1
            except Exception as e:  # noqa: BLE001
                err = str(e)
                log("telegram send failed:", err[:80])
                if "blocked" in err or "chat not found" in err or "deactivated" in err:
                    gone.append(cid)
                    break
    if gone:
        _set_subs(state, token, [c for c in subs if c not in gone])
    return ok


# A story that has been in the bulletin for hours can turn red with a report of now. Its headline may still be the one of
# the morning: the alert then takes the headline of the report that brought the news (HEAD_OLD), never the old one. The
# bulletin's own headline is not affected.
HEAD_OLD = 2 * 3600          # the headline's report is this much older than the newest serious one


def _fresh_head(c, translate=None):
    """{"ti", "su"} in Persian from the newest serious report when the story's headline comes from a report over two
    hours older, else None (also when an English one can't be translated)."""
    red = [m for m in c["m"] if m.get("sev", 0) >= 70 and not {"denial", "past"} & set(m.get("flags") or [])]
    red = [m for m in red if not channel(m)] or (red if all(channel(m) for m in c["m"]) else [])
    if not red or (c.get("fixed") or {}).get("fa") or c.get("manual"):
        return None
    head = next((m for m in c["m"] if m["k"] == (c.get("fa_from") or c.get("en_from"))), None)
    last = max(m["t"] for m in red)
    if not head or last - head["t"] <= HEAD_OLD:
        return None
    new = sorted((m for m in red if last - m["t"] <= HEAD_OLD // 2), key=lambda m: (-m.get("rel", 0.6), m["t"]))
    m = next((m for m in new if m.get("lang") == "fa"), None)
    if m:
        return {"ti": m["ti"], "su": m.get("su") or ""}
    m = new[0]
    en = [m.get("en_ti") or m["ti"], m.get("en_su") or m.get("su") or ""]
    try:
        out = translate([x for x in en if x]) if translate else {}
    except Exception as e:  # noqa: BLE001
        log("alert headline not translated:", str(e)[:80])
        return None
    if not out.get(en[0]):
        return None
    return {"ti": fix_terms(en[0], out[en[0]], "fa"), "su": fix_terms(en[1], out.get(en[1]) or "", "fa") if en[1] else ""}


def _story(c, translate=None):
    fa = _fresh_head(c, translate) or c.get("fa") or {}
    title = html.escape(fa.get("ti") or c.get("en", {}).get("ti", ""))
    summ = html.escape(clip_sentence(fa.get("su") or "", 230, 420))
    names = []
    for m in c["m"]:
        n = m.get("sn_fa") or m.get("sn")
        if n and n not in names:
            names.append(n)
    src = "، ".join(html.escape(n) for n in names[:3])
    more = f" و {_fa_num(len(names) - 3)} منبع دیگر" if len(names) > 3 else ""
    label = "منبع" if len(names) == 1 else "منابع"
    body = (f"✅ <b>{title}</b>\n🟢 کاهش تنش" if c.get("green") and not c.get("unconf") else f"🔴 <b>{title}</b>")
    if c.get("unconf"):
        body += "\n⚠️ " + {"cited": "در انتظار تأیید منبع", "quote": "منبع ذکر نشده", "analysis": "تحلیل کانال"}.get(c["unconf"],
                                                                                                  "گزارش تأییدنشده") \
            + "؛ فعلاً فقط یک کانال تلگرامی گزارشش کرده"
    if summ:
        body += f"\n{summ}"
    if names:
        body += f"\n\n<i>{label}: {src}{more}</i>"       # the sources, one blank line below the story
    return body


def _fa_num(n):
    return "یک" if n == 1 else str(n).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


# ------------------------------------------------------------------ incidents at sea: one alert each
# Reports of one incident at sea come from many outlets over many hours and form many stories; an Iranian claim
# about tankers is published again and again. Telegram gets: one alert per incident (and at most one update when a
# report adds something important: a sinking, people hurt, who did it, a seizure), no alert for a claim already
# announced, none for live pages and recaps. The bulletin is not affected.
# An incident is told apart by where (distance and bearing from a port or headland, else the sea area: the strait,
# the Persian Gulf, the Arabian Sea, the Red Sea), when (the time the reports give) and which ship (its kind, flag
# and name, vessel.ship_id): a report of a container ship is never the tanker's incident announced before.
SEA_KEEP = 24 * 3600         # an incident placed by distance and bearing is remembered this long
SEA_VAGUE = 6 * 3600         # a report that gives no place counts as the incident announced in that sea area this soon
CLAIM_KEEP = 24 * 3600       # an Iranian claim with a count of ships already announced is not announced again within this
CLAIM_VAGUE = 12 * 3600      # nor one with no count ("a tanker caught fire") after a claim about that sea within this
CLAIM_MORE = 6 * 3600        # nor "another tanker" after a claim of another ship within this
CLAIM_OTHER = 12 * 3600      # the army and the IRGC giving the same count within this: one claim told twice
CLAIM_FRESH = 6 * 3600       # a new statement (_fresh) is a repeat only of a claim announced this soon: the same statement
FRESH_WIN = 3600             # split in two stories. The IRGC says "two tankers" day after day; a statement Iranian
FRESH_OUTLETS = 2            # agencies all publish within an hour is the day's new one, not yesterday's retold
SEA_UPDATES = 1
SEA_NEWS = {"sank", "hurt", "who", "seized"}   # what makes an update: not how it was hit (a mine, a drone, a projectile)
_RECAP_EN = re.compile(r"\blive\b|\bmore on\b|\blatest:|\bwhat we know\b|\bexplainer\b|\brecap\b|\bround-?up\b"
                       r"|\bwatch:|\bday \d+\b|\bas (?:\w+ ){0,3}(?:attacks?|tensions?|incidents?|strikes?) "
                       r"(?:escalate|mount|intensify|persist|grow|rise)"
                       r"|\band other (?:\w+ ){0,2}news\b|\bnews (?:digest|briefing|summary)\b|\bmorning brief\b"
                       r"|\bwhat to know\b|\bkey (?:events|developments)\b|\btakeaways\b|\bfactbox\b|\btimeline\b"
                       r"|\bin pictures\b|\bat a glance\b", re.I)
_RECAP_FA = re.compile(fa_norm("لحظه به لحظه|جمع بندی|مروری بر|گزارش زنده|پخش زنده|اطلاعات بیشتر در مورد|جزئیات بیشتر"
                               "|و دیگر اخبار|و سایر اخبار|و اخبار دیگر|مهم ترین اخبار|مهمترین اخبار|خلاصه اخبار"
                               "|گزیده اخبار|اخبار مهم|تیتر اخبار|تیترهای|گاهشمار|روزشمار"))


def _heads(c):
    return (c.get("en") or {}).get("ti") or "", fa_norm((c.get("fa") or {}).get("ti") or "")


def _at_sea(c):
    en, fa = _heads(c)
    return bool(vessel.SHIP_EN.search(en) or vessel.SHIP_FA.search(fa)
                or any("maritime_incident" in (m.get("flags") or []) for m in c["m"]))


def _recap(c):
    en, fa = _heads(c)
    return bool(_RECAP_EN.search(en) or _RECAP_FA.search(fa))


def _claim_key(x):
    return "|".join([x["who"], ",".join(str(n) for n in x["nums"]), "S" if x["super"] else "", "T" if x["stop"] else "",
                     str(x["ord"] or ""), ",".join(x.get("kd") or ()), "A" if x.get("ano") else "", x.get("area") or ""])


def _claim_of(k):
    p = (k.split("|") + [""] * 8)[:8]
    return {"who": p[0], "nums": [int(n) for n in p[1].split(",") if n], "super": p[2] == "S", "stop": p[3] == "T",
            "ord": int(p[4]) if p[4] else None, "kd": [x for x in p[5].split(",") if x], "ano": p[6] == "A",
            "area": p[7] or None}


def _claims(c):
    """Keys of the Iranian statements about ships a story's reports tell: who, how many, a super tanker, ships stopped,
    "the third", the kinds of ship, "another", the sea area (see _claim_key)."""
    out = set()
    for m in c["m"]:
        x = vessel.signature(m)
        if x:
            out.add(_claim_key(x))
    return out


def _fresh(c):
    """A new statement: at least two Iranian agencies published it within an hour of the story's first report (a
    statement retold the next day comes from one or two outlets abroad, hours later)."""
    t0 = min(m["t"] for m in c["m"])
    outs = {m["s"].split(":")[0] for m in c["m"] if m["t"] - t0 <= FRESH_WIN}
    return len(outs & vessel._IR_OUTLETS) >= FRESH_OUTLETS


def _claim_told(x, said, first, w=None, fresh=False):
    """True if the claim x (a signature) was already announced: a claim told again by other outlets or other words.
    said: key -> when announced. With a count of ships: the same count from the same body (or "Iran") within 24 hours,
    or from the other body within 12; "the third": the same; "another ship": another ship already told within 6 hours;
    with neither: any claim about that sea and that kind of ship within 12 hours. Counts must be the same: "two
    tankers" is not the "two stopped, four destroyed" of the day before. A super tanker or ships stopped
    never told before is new; so is a claim whose report places what it tells (w: when, vessel.when) after the
    earlier claim was announced. "Two more tankers" is new unless "two more" was told within 6 hours. fresh (the
    story is a new statement, _fresh): only a claim announced within 6 hours is the same."""
    cap = CLAIM_FRESH if fresh else None
    lim = (lambda d: min(d, cap)) if cap else (lambda d: d)
    for k, t0 in said.items():
        if w and w[0] > t0 + 3600:
            continue                                 # it tells of what happened after that claim: another one
        y = _claim_of(k)
        dt = abs(first - t0)                         # a claim announced a little before or after this story began
        if x.get("area") and y.get("area") and not vessel.area_fits(x["area"], y["area"]):
            continue
        if not vessel.kinds_fit(frozenset(x.get("kd") or ()), frozenset(y.get("kd") or ())):
            continue
        who = x["who"] == y["who"] or "iran" in (x["who"], y["who"])
        if (x["super"] and not y["super"]) or (x["stop"] and not y["stop"]):
            continue
        if x.get("ord"):
            if y.get("ord") == x["ord"] and who and dt <= lim(CLAIM_KEEP):
                return True
            continue
        if x["nums"]:
            if x.get("ano"):                         # "two more tankers": a repeat only of "two more" just told
                if y.get("ano") and set(x["nums"]) == set(y["nums"]) and dt <= CLAIM_MORE:
                    return True
                continue
            if set(x["nums"]) == set(y["nums"]) and dt <= lim(CLAIM_KEEP if who else CLAIM_OTHER):
                return True
            continue
        if x.get("ano"):
            if y.get("ano") and dt <= CLAIM_MORE:
                return True
            continue
        if dt <= lim(CLAIM_VAGUE):
            return True
    return False


def _head_claim(c):
    """A story of an Iranian statement about ships: some of its reports are such statements, none an incident told
    independently."""
    sts = [m for m in c["m"] if vessel.signature(m)]
    return bool(sts) and not any(vessel.mark(m) or ("maritime_incident" in (m.get("flags") or [])
                                                     and not vessel.statement(m)) for m in c["m"])


SEA_FRESH = 9 * 3600         # an incident the reports place in time earlier than this is not announced


def _old(c, t):
    """True if the reports say when it happened and that is more than nine hours ago."""
    ws = [w for w in (vessel.when(m, fine=True) for m in c["m"]) if w]
    return bool(ws) and max(w[1] for w in ws) < t - SEA_FRESH


def _ships(c):
    """The kinds, flags, names and owners of ship a story's reports tell of: {"kd": [...], "fl": [...],
    "nm": [[lang, name]], "ow": [...]}."""
    kd, fl, nm, ow = set(), set(), set(), set()
    for m in c["m"]:
        if not vessel.SHIP_EN.search(vessel._head(m)[0]) and not vessel.SHIP_FA.search(vessel._head(m)[1] or ""):
            continue
        x = vessel.ship_id(m)
        kd |= x["kd"]
        if x["fl"]:
            fl.add(x["fl"])
        if x["nm"]:
            nm.add(x["nm"])
        if x["ow"]:
            ow.add(x["ow"])
    return {"kd": sorted(kd), "fl": sorted(fl), "nm": sorted(list(n) for n in nm), "ow": sorted(ow)}


def _ships_fit(a, b):
    """An incident's ships (_ships) and a story's can be the same ship."""
    if a.get("kd") and b.get("kd") and not vessel.kinds_fit(frozenset(a["kd"]), frozenset(b["kd"])):
        return False
    if a.get("fl") and b.get("fl") and not set(a["fl"]) & set(b["fl"]):
        return False
    if a.get("ow") and b.get("ow") and not set(a["ow"]) & set(b["ow"]):
        return False
    na = {tuple(n) for n in a.get("nm") or []}
    nb = {tuple(n) for n in b.get("nm") or []}
    for lang in ("en", "fa"):
        xa, xb = {n for n in na if n[0] == lang}, {n for n in nb if n[0] == lang}
        if xa and xb and not xa & xb:
            return False
    return True


def _incident(c):
    """(place, sea area, facts, tells of another ship, time of its latest report giving the place) of a story."""
    ms = sorted(c["m"], key=lambda m: m["t"])
    marked = [(m, vessel.mark(m)) for m in ms]
    marked = [(m, x) for m, x in marked if x]
    mk = marked[0][1] if marked else None
    mt = marked[-1][0]["t"] if marked else None
    ar = mk["area"] if mk else next((a for a in (vessel.area(m, head=True) for m in ms) if a), None)
    if not ar:
        ar = next((a for a in (vessel.area(m) for m in ms) if a), None)     # the sea named only in the text
    fx = set().union(*(vessel.facts(m) for m in ms)) if ms else set()
    another = vessel.another({"en_ti": _heads(c)[0], "ti": (c.get("fa") or {}).get("ti") or "", "lang": "fa"})
    return mk, ar, fx, another, mt


SEA_ADOPT = 3 * 3600          # a placed report gives its place to a vague incident announced this soon before it


def _sea_pick(sea, c, t, quiet=False, first=None):
    how = _sea_pick1(sea, c, t, quiet, first)
    inc = sea.pop("_inc", None)
    if inc is not None:
        ids = inc.setdefault("ids", [])
        if c["id"] not in ids:
            ids.append(c["id"])                      # the stories of the incident: an update in any is its one update
    return how


def _sea_pick1(sea, c, t, quiet=False, first=None):
    """'send', 'update' or None (not announced) for a red story about ships; records what was announced.
    t: now (or, for a story already announced, its latest report); first: when the story was first reported.
    A report that gives no place counts as an incident in that sea area if it comes within six hours of the latest
    report that placed the incident (or of its first report), and within a day of its first report; never if it tells
    of another kind of ship, another flag or another name."""
    first = t if first is None else first
    claims = sea.setdefault("claims", {})
    incs = sea.setdefault("inc", [])
    if _recap(c):
        return None
    if _old(c, t):
        return None                                  # the reports place it hours ago: told again, not new
    sigs = [(x, m) for x, m in ((vessel.signature(m), m) for m in c["m"]) if x]
    if _head_claim(c) and sigs:
        fresh = _fresh(c)
        new = [x for x, m in sigs if not _claim_told(x, claims, first, vessel.when(m, fine=True), fresh)]
        for x, _ in sigs:
            k = _claim_key(x)
            claims[k] = max(claims.get(k, 0), t)
        return "send" if new and not quiet else None
    mk, ar, fx, another, mt = _incident(c)
    sh = _ships(c)
    en, fa = _heads(c)
    if not mk and ar and (vessel._PLURAL_EN.search(en) or vessel._PLURAL_FA.search(fa)) and not another \
            and any((not _claim_of(k).get("area") or vessel.area_fits(_claim_of(k)["area"], ar)) and abs(first - t0) <= CLAIM_VAGUE for k, t0 in claims.items()):
        return None                                  # "Tankers hit in Hormuz as Iran keeps up pressure": the claims retold
    inc = None
    if mk:
        inc = next((i for i in incs if i.get("mk") and vessel.same(i["mk"], mk) and first - i["t"] <= SEA_KEEP
                    and _ships_fit(i.get("sh") or {}, sh)), None)
        if not inc:
            inc = next((i for i in reversed(incs) if not i.get("mk") and ar and vessel.area_fits(i.get("area"), ar)
                        and 0 <= first - i["t0"] <= SEA_ADOPT and _ships_fit(i.get("sh") or {}, sh)), None)
            if inc:
                inc["mk"] = mk                       # the place the first, vague report didn't give
    elif ar and not another:
        inc = next((i for i in reversed(incs) if vessel.area_fits(i.get("area"), ar) and first - i.get("tm", i["t0"]) <= SEA_VAGUE
                    and first - i["t0"] <= SEA_KEEP and _ships_fit(i.get("sh") or {}, sh)), None)
    if inc:
        sea["_inc"] = inc
        inc["t"] = max(inc["t"], t)
        if mt:
            inc["tm"] = max(inc.get("tm", inc["t0"]), mt)
        old = inc.get("sh") or {}
        inc["sh"] = {"kd": sorted(set(old.get("kd") or []) | set(sh["kd"])),
                     "fl": sorted(set(old.get("fl") or []) | set(sh["fl"])),
                     "ow": sorted(set(old.get("ow") or []) | set(sh["ow"])),
                     "nm": sorted({tuple(n) for n in (old.get("nm") or [])} | {tuple(n) for n in sh["nm"]})}
        inc["sh"]["nm"] = [list(n) for n in inc["sh"]["nm"]]
        new = (fx - set(inc.get("fx", []))) & SEA_NEWS
        inc["fx"] = sorted(set(inc.get("fx", [])) | fx)
        if new and inc.get("upd", 0) < SEA_UPDATES and not quiet:
            inc["upd"] = inc.get("upd", 0) + 1
            return "update"
        return None
    incs.append({"t0": first, "t": t, "tm": mt or first, "mk": mk, "area": ar, "fx": sorted(fx), "upd": 0, "sh": sh})
    sea["_inc"] = incs[-1]
    return None if quiet else "send"


def _sea_state(state, clusters, sent, t):
    """The memory of incidents and claims at sea; the first time, made from the red stories about ships already
    announced in the last day."""
    sea = state.setdefault("sea", {})
    if sea.get("v") != 2:                            # claims kept in the older form: rebuilt below from the stories
        sea["claims"] = {}
        sea["v"] = 2
    sea["inc"] = [i for i in sea.get("inc", []) if t - i["t"] <= SEA_KEEP]
    for i in sea["inc"]:
        if i.get("mk"):
            i["mk"] = {**i["mk"], "nm": frozenset(i["mk"]["nm"])}
    sea["claims"] = {k: v for k, v in sea.get("claims", {}).items() if t - v <= CLAIM_KEEP}
    seen = sea["seen"] = {k: v for k, v in sea.get("seen", {}).items() if t - v <= SEA_KEEP}
    sent = set(sent)
    for c in sorted(clusters, key=lambda c: c["t"]):
        # stories already announced: what they tell is known, including the reports that joined them since
        if c["tier"] != "red" or c.get("trump") or c["id"] not in sent or t - c["u"] > SEA_KEEP or not _at_sea(c):
            continue
        if _head_claim(c):
            for k in _claims(c):
                sea["claims"].setdefault(k, c["u"])
        if c["id"] not in seen:
            _sea_pick(sea, c, c["u"], quiet=True, first=c["t"])
            seen[c["id"]] = c["u"]
    return sea


def _sea_save(sea):
    for i in sea.get("inc", []):
        if i.get("mk"):
            i["mk"] = {**i["mk"], "nm": sorted(i["mk"]["nm"])}


# ------------------------------------------------------------------ the Arab front: one alert per attack
# An attack in an Arab country of the Middle East (the Gulf states, Jordan, Iraq; not when a headline names Iran,
# Israel or America) is told all day long and can make more than one red story before the bulletin joins them:
# "Houthis claim attack on Riyadh financial district, Aramco skyscraper damaged" in the morning, «خسارت به برج آرامکو
# در ریاض بر اثر سقوط بقایای موشک» in the evening. Telegram gets one alert per attack: a red story is not announced
# when an alert already told of the same attack, strictly matched by what (an attack, sirens, the Houthis' statement),
# where (the country, the city, the named target: cluster.gulf_key) and when (the reports' first times, the event's
# time label). It is announced when it tells of anything new: a target or city the alert didn't name, a report that
# says it is a new attack ("another", «موج جدید»; not one naming the target the alert told of while its story is
# still being told, with nothing happening now), an attack told as it happens (sirens, interceptions) hours after,
# an event time that doesn't meet the alert's. When it adds people killed or hurt and the alert told of none, it goes
# out as an update (🔄). The bulletin is not affected.
ARAB_TARGET = 24 * 3600      # the same named target (the Aramco tower in Riyadh): one attack within this
ARAB_CITY = 6 * 3600         # the same city, later reports only (damage, debris, a video, a confirmation): within this
ARAB_NOW = 2 * 3600          # the same city, anything: within this; and how long after the alert's story was last
                             # told it counts as still being told
ARAB_CLAIM = 16 * 3600       # the Houthis' statement of the same day (same count of operations): within this
ARAB_SIREN = 2 * 3600        # sirens in the same city: within this
ARAB_KEEP = 36 * 3600
_HURT_EN = re.compile(r"\b(killed|kills|dead|deaths?|died|dies|injur\w*|wounded|casualt\w*|hurt)\b", re.I)
_HURT_FA = re.compile(fa_norm("کشته|زخمی|مجروح|جان باخت|جان باختن|شهید|تلفات|مصدوم|قربانی"))


def _arab_print(c):
    """What, where and when of a story on the Arab front (see above), or None: no such report, or a headline naming
    the main front."""
    marks, news, fresh, new, hurt = [], [], False, False, False
    for m in c["m"]:
        if gulf_main(m):
            return None
        fa = m.get("lang") == "fa"
        en = m.get("en_ti") or ("" if fa else m.get("ti")) or ""
        fat = fa_norm(m.get("ti") or "") if fa else ""
        if _NEW_EN.search(en) or (fa and _NEW_FA.search(fat)):
            new = True                               # "another attack", «موج جدید»: maybe a new one
        if _HURT_EN.search(en) or (fa and _HURT_FA.search(fat)):
            hurt = True
        g = gulf_key(m, chan_ok=True)
        if not g:
            continue
        marks.append(g)
        if not channel(m):
            news.append(g)
        if g[0] == "attack" and (fronts._FRESH_EN.search(en) or (fa and fronts._FRESH_FA.search(fat))):
            fresh = True                             # told as it happens: sirens, interceptions, explosions heard
    if not marks:
        return None
    ev = c.get("ev")
    seen = [g for g in marks if g[0] != "claim"]
    return {"kinds": {g[0] for g in marks}, "ctry": set().union(*(g[2] for g in marks)),
            "cities": set().union(*(g[1] for g in seen)) if seen else set().union(*(g[1] for g in marks)),
            "targets": set().union(*(g[3] for g in marks)),
            "seen": set().union(*(g[3] for g in seen)) if seen else set(),   # targets reports saw hit, not only claimed
            "counts": {g[5] for g in marks if g[5]}, "fresh": fresh, "new": new, "hurt": hurt, "t0": c["t"],
            "u": c["u"], "later": any(g[0] == "attack" for g in news)
                                 and all(g[4] for g in news if g[0] == "attack"),      # a channel's post doesn't decide
            "ev": ev if ev and ev[2] >= 1 else None}


def _arab_same(n, a):
    """True if story print n tells of the attack (or sirens, or statement) alert print a already told of, and of
    nothing new beyond people hurt (strict: see above)."""
    if not n["ctry"] or not n["ctry"] <= a["ctry"]:
        return False
    if n["new"] and not (n["seen"] and not n["fresh"] and n["seen"] <= a["targets"] and n["t0"] <= a["u"] + ARAB_NOW):
        return False                                 # "another attack": a new one, unless it names the target the
                                                     # alert told of, while its story is still told, nothing as it happens
    if n["ev"] and a["ev"] and not vessel.overlap(n["ev"], a["ev"], 2 * 3600):
        return False                                 # their events happened at different times
    dt = abs(n["t0"] - a["t0"])
    active = n["t0"] <= a["u"] + ARAB_NOW            # the alert's story was still being told when this one began
    a_places = a["cities"] | {c for c in fronts._target_cities(a["targets"])}
    if n["kinds"] == {"alert"}:
        return "alert" in a["kinds"] and bool(n["cities"]) and n["cities"] <= a["cities"] and dt <= ARAB_SIREN
    if "alert" in n["kinds"]:
        return False
    if n["seen"]:
        # a named target seen hit (a target only the Houthis' claim names adds nothing): the same, within a day
        # while the alert's story is still told, or only later reports (damage, a video) once it has gone quiet: a
        # report of the same target hours after a quiet spell may be of a new attack
        return n["seen"] <= a["targets"] and n["cities"] <= a_places and dt <= ARAB_TARGET \
            and (active or n["later"])
    if n["kinds"] == {"claim"}:
        if n["targets"] and n["targets"] <= a["targets"] and dt <= ARAB_TARGET:
            return True                              # the Houthis claiming the attack already announced
        return "claim" in a["kinds"] and (not n["counts"] or not a["counts"] or n["counts"] <= a["counts"]) \
            and n["cities"] <= a_places and dt <= ARAB_CLAIM
    if not n["cities"] or not n["cities"] <= a_places:
        return False
    # the same city: within two hours; while the alert's story is still told, unless this one tells of the attack as
    # it happens (sirens, interceptions, explosions heard); or later reports only, within six hours
    return dt <= ARAB_NOW or (active and not n["fresh"]) or (n["later"] and dt <= ARAB_CITY)


def _arab_pick(state, clusters, red, sent, t):
    """Of the new red stories `red`, those to announce on Telegram, as (story, "send" or "update"); the others are
    held (not marked sent, so a later report of people hurt can still make an update). Announced stories are known by
    `sent` (their own id or one merged into them); state["arab"] remembers whether each told of people hurt."""
    ar = state.setdefault("arab", {})
    told = ar["told"] = {k: v for k, v in ar.get("told", {}).items() if t - v.get("t", 0) <= ARAB_KEEP}
    held = ar["held"] = {k: v for k, v in ar.get("held", {}).items() if t - v <= ARAB_KEEP}
    sent = set(sent)
    known = []
    for c in clusters:
        ids = [c["id"]] + list(c.get("merged", []))
        # announced, or held as the attack announced: its reports tell that attack is still being told
        if c["tier"] == "red" and not c.get("trump") and t - c["u"] <= ARAB_KEEP and any(x in sent or x in held for x in ids):
            p = _arab_print(c)
            if p:
                p["hurt"] = any(told.get(x, {}).get("hurt") for x in ids)   # what the alert told, not what came since
                known.append((c, p))
    out = []
    for c in sorted(red, key=lambda c: c["t"]):
        p = _arab_print(c)
        if not p:
            out.append((c, "send"))
            continue
        same = [(a, q) for a, q in known if _arab_same(p, q)]
        if not same:
            how = "send"
        elif p["hurt"] and not any(q["hurt"] for _, q in same):
            how = "update"                           # people killed or hurt: the alert told of none
        else:
            how = None
        if how:
            out.append((c, how))
            told[c["id"]] = {"t": t, "hurt": p["hurt"] or any(q["hurt"] for _, q in same)}
            for a, q in same:
                q["hurt"] = q["hurt"] or p["hurt"]
                told.setdefault(a["id"], {"t": t})["hurt"] = q["hurt"]
            held.pop(c["id"], None)
            known.append((c, p))
        else:
            if c["id"] not in held:
                log("telegram: red story", c["id"], "is the attack announced in", same[0][0]["id"], "- not sent")
            held[c["id"]] = t
    return out


LATE = 2 * 3600            # a report seen this long after it was published is old news by then: no alert
LATER_FRESH = 6 * 3600     # a report joining a story already announced gives an update only this soon after it came out
_NEWS_FA = {"sank": "غرق شدن کشتی", "hurt": "کشته یا زخمی شدن افراد", "who": "معلوم شدن عامل حمله", "seized": "توقیف کشتی"}


def _news(c):
    return set().union(*(vessel.facts(m) for m in c["m"])) & SEA_NEWS if c["m"] else set()


def _head_news(m):
    """What important a report's headline tells (not its summary, which often recalls earlier events)."""
    return vessel.facts({**m, "su": "", "en_su": ""}) & SEA_NEWS


def _same_ships(m, kd):
    """The report is about a ship (in its headline) of a kind that fits the story's when it was announced."""
    en, fa = vessel._head(m)
    if not (vessel.SHIP_EN.search(en) or vessel.SHIP_FA.search(fa or "")):
        return False
    x = vessel.ship_id(m)["kd"]
    return not (x and kd and not vessel.kinds_fit(frozenset(x), frozenset(kd)))


def _later(sea, clusters, sent, t, seen, quiet):
    """Stories about ships already announced (an incident or an Iranian claim): a report that joined since and tells
    in its headline something important the story didn't tell before (SEA_NEWS: a sinking, people hurt, who did it,
    a seizure) gives one update, the only one of its incident. The report: from a news organisation (not a channel),
    about a ship of the kind announced (not the fishing boats that joined a tanker's story), out within six hours.
    Returns [(story, report, new facts)]."""
    known = sea.setdefault("fx", {})
    for k in [k for k, v in known.items() if t - v["t"] > SEA_KEEP]:
        del known[k]
    out = []
    sent = set(sent)
    for c in clusters:
        if c["id"] not in sent or c["tier"] != "red" or c.get("trump") or not _at_sea(c):
            continue
        fx = _news(c)
        k = known.get(c["id"])
        if k is None:                                # first seen announced: what it tells is known
            known[c["id"]] = {"fx": sorted(fx), "t": t, "kd": _ships(c)["kd"]}
            continue
        k["t"] = t
        new = fx - set(k["fx"])
        if not new:
            continue
        k["fx"] = sorted(set(k["fx"]) | fx)
        reps = [m for m in c["m"] if _head_news(m) & new and t - m["t"] <= LATER_FRESH and not channel(m)
                and _same_ships(m, k.get("kd")) and not (seen and seen.get(m["k"], m["t"]) - m["t"] > LATE)]
        reps = [m for m in reps if not (_RECAP_EN.search(m.get("en_ti") or m.get("ti") or "")
                                        or _RECAP_FA.search(fa_norm(m.get("ti") or "")))]
        if quiet or k.get("upd") or not reps or "denial" in c.get("flags", []) or "past" in c.get("flags", []):
            continue
        inc = next((i for i in sea.get("inc", []) if c["id"] in i.get("ids", [])), None)
        if inc is not None:
            if inc.get("upd", 0) >= SEA_UPDATES:
                continue
            inc["upd"] = inc.get("upd", 0) + 1
            inc["fx"] = sorted(set(inc.get("fx", [])) | new)
        k["upd"] = 1
        m = next((m for m in reps if m.get("lang") == "fa"), reps[0])
        out.append((c, m, new))
    return out


# An attack abroad (cluster.abroad_when: one attack on one place, one story; on the Gulf front: fronts.gulf_mark) is
# announced once. A news report joining its story later gives one update (🔄) for each of: people killed or hurt
# told for the first time; Iran named as the one striking (abroad_strike.iran_named) when the alert told of an attack
# with no one named («انفجار در بندر خلیفه بحرین», then «سپاه: رادار آمریکا در بحرین هدف قرار گرفت»). The report: out
# within LATER_FRESH, not seen late.
ABROAD_KEEP = 36 * 3600
_NO_HURT_EN = re.compile(r"\b(?:no|without) (?:casualt\w*|injur\w*|deaths?|one (?:was )?(?:hurt|injured|killed))\b", re.I)
_NO_HURT_FA = re.compile(fa_norm("بدون تلفات|تلفات جانی نداشت|تلفاتی نداشت|کسی کشته نشد|کسی زخمی نشد|آسیبی ندید"))


def _hurt(m):
    en = m.get("en_ti") or ("" if m.get("lang") == "fa" else m.get("ti")) or ""
    fa = fa_norm(m.get("ti") or "") if m.get("lang") == "fa" else ""
    if _NO_HURT_EN.search(en) or (fa and _NO_HURT_FA.search(fa)):
        return False
    return bool(_HURT_EN.search(en) or (fa and _HURT_FA.search(fa)))


def _abroad_story(c):
    """A story of an attack abroad: Iran's (abroad_mark), or one on the Gulf front (gulf_key)."""
    return any(abroad_mark(m) or ((gulf_key(m) or ("",))[0] == "attack") for m in c["m"])


def _abroad_later(state, clusters, sent, now_sent, t, seen, quiet):
    """Stories of an attack abroad already announced (or announced now: now_sent): a news report joining since that
    first tells of people hurt, or first names Iran as the one striking, gives one update for it.
    Returns [(story, report, {"hurt"} or {"who"})]."""
    ab = state.setdefault("abroad", {})
    for k in [k for k, v in ab.items() if t - v.get("t", 0) > ABROAD_KEEP]:
        del ab[k]
    sent = set(sent) | set(now_sent)
    out = []
    for c in clusters:
        ids = [c["id"]] + list(c.get("merged", []))
        if c["tier"] != "red" or c.get("trump") or not any(x in sent for x in ids) or t - c["u"] > ABROAD_KEEP:
            continue
        if not _abroad_story(c):
            continue
        news = [m for m in c["m"] if not channel(m)]
        found = {"hurt": [m for m in news if _hurt(m)], "who": [m for m in news if abroad_strike.iran_named(m)]}
        k = next((ab[x] for x in ids if x in ab), None)
        if k is None:                                    # first seen announced: what it tells is known
            ab[c["id"]] = {"t": t, **{x: bool(v) for x, v in found.items()}}
            continue
        k["t"] = t
        for what, reps in found.items():
            if k.get(what) or not reps:
                continue
            k[what] = True
            reps = [m for m in reps if t - m["t"] <= LATER_FRESH and not (seen and seen.get(m["k"], m["t"]) - m["t"] > LATE)
                    and "denial" not in (m.get("flags") or []) and "past" not in (m.get("flags") or [])]
            if quiet or not reps or c["id"] in now_sent:
                continue
            m = next((m for m in reps if m.get("lang") == "fa"), reps[0])
            out.append((c, m, {what}))
    return out


def _later_msg(c, m, new):
    fa = c.get("fa") or {}
    title = html.escape(fa.get("ti") or c.get("en", {}).get("ti", ""))
    what = "، ".join(_NEWS_FA[x] for x in ("sank", "hurt", "who", "seized") if x in new)
    body = f"🔄 <b>به‌روزرسانی: {title}</b>\nخبر تازه: {what}"
    if m.get("lang") == "fa" and m.get("ti"):
        body += f"\n{html.escape(m['ti'])}"
    src = m.get("sn_fa") or m.get("sn")
    if src:
        body += f"\n\n<i>منبع: {html.escape(src)}</i>"
    return body


def _late(c, seen):
    """Every report of the story reached the bulletin over two hours after it was published (a search feed showing
    it late): announced now it would be old news."""
    return bool(seen) and all(seen.get(m["k"], m["t"]) - m["t"] > LATE for m in c["m"])


def _dated(c):
    """Every news report of the story names an earlier day as the day of what it tells ("on Sunday, November 8" in
    a report of Monday afternoon; vessel.past_day): yesterday's news retold, no alert."""
    news = [m for m in c["m"] if not channel(m)]
    return bool(news) and all(vessel.past_day(m) for m in news)


# one event, one alert: a red story telling of the same forces taken out of the same place (pullback.mark), the same
# order to leave a country (evac.mark) or the same deployment (deploy.mark) as a story already announced, whose first
# report came out within this of its own, is not announced again. The bulletin's clustering joins such reports into
# one story; this keeps a story it left apart from sending a second alert.
SAME_EVENT = 12 * 3600


def _event_marks(c):
    out = set()
    for m in c["m"]:
        x = pullback.mark(m)
        if x and x[1]:                                  # a report naming no country stands for no event
            out.add(("p", x))
        for k, f in (("e", evac.mark), ("d", deploy.mark)):
            x = f(m)
            if x:
                out.add((k, x))
    return out


def _same_event(a, b):
    return any(ka == kb and (pullback.fits(x, y) if ka == "p" else x == y) for ka, x in a for kb, y in b)


def _told_event(red, clusters, sent):
    """The red stories (oldest first) to announce, and those left out: the same event as a story announced (or
    announced just before in this round) whose first report is within SAME_EVENT of theirs."""
    told = set(sent)
    marks = {}
    past = []
    for c in clusters:
        if c["id"] in told or any(x in told for x in c.get("merged", [])):
            mk = _event_marks(c)
            if mk:
                past.append((c["t"], mk))
    keep, drop = [], []
    for c in sorted(red, key=lambda c: c["t"]):
        mk = marks.setdefault(c["id"], _event_marks(c))
        if mk and any(abs(c["t"] - t) <= SAME_EVENT and _same_event(mk, x) for t, x in past):
            drop.append(c)
            continue
        keep.append(c)
        if mk:
            past.append((c["t"], mk))
    return keep, drop


# a lamp switching on is announced at most once in this span (a lamp going off and on again in a few hours)
LIGHT_QUIET = 12 * 3600
# tension index message: a zone is left only once the value is ZONE_MARGIN below its boundary (no message for a
# one-point swing around 75), and each zone is announced at most once in ZONE_QUIET
ZONE_MARGIN = 5
ZONE_QUIET = 6 * 3600


def _held_zone(state, index):
    """The zone kept for the next round: up at once, down only when value + ZONE_MARGIN is below the boundary."""
    z, prev = index["zone"], state.get("zone")
    if prev is None or z >= prev:
        return z
    return max(z, min(prev, _zone_of(index["value"] + ZONE_MARGIN)[0]))


def _zone_msg(state, index, t):
    """True when the index entered a higher zone not announced in the last ZONE_QUIET."""
    if not index or state.get("zone") is None or index["zone"] <= state["zone"]:
        return False
    at = state.setdefault("zone_at", {})
    if t - at.get(str(index["zone"]), 0) < ZONE_QUIET:
        return False
    at[str(index["zone"])] = t
    return True


def run(state, clusters, lights, index, first_run=False, flash_msgs=None, flash_keys=None, seen=None, translate=None):
    """flash_msgs: the main front's instant alerts (flash.py), sent first; flash_keys: reports they cover, whose
    stories don't also get the red-story alert."""
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    sent = state.setdefault("sent", [])
    prev_lights = state.setdefault("lights", {})
    t = now()
    # a story red only for Trump's words on Iran (cluster.py, `trump`) is red in the bulletin, not an alert
    red_new = [c for c in clusters if c["tier"] == "red" and not c.get("trump") and c["id"] not in sent
               and not any(x in sent for x in c.get("merged", [])) and t - c["u"] <= 6 * 3600
               and "denial" not in c.get("flags", []) and "past" not in c.get("flags", [])
               and not any(evac.stale(m) for m in c["m"]) and not _late(c, seen)        # an order to leave retold days after it took effect
               and not _dated(c)]
    lights_on = [l for l in lights if l["state"] == "on" and prev_lights.get(l["id"]) != "on"]
    zone_up = _zone_msg(state, index, t) if not first_run else False
    messages = []
    fk = flash_keys or set()
    red_msg = [c for c in red_new if not any(m["k"] in fk for m in c["m"])]
    sea = _sea_state(state, clusters, sent, t)
    upd = set()
    keep = []
    for c in sorted(red_msg, key=lambda c: c["t"]):     # stories about ships: one alert per incident (see above)
        if not _at_sea(c):
            keep.append(c)
            continue
        how = _sea_pick(sea, c, t, quiet=first_run, first=c["t"])
        sea["seen"][c["id"]] = t
        if how:
            keep.append(c)
            if how == "update":
                upd.add(c["id"])
    later = _later(sea, clusters, sent, t, seen, first_run)
    for c in red_new:                                # announced now: what they tell is known
        if _at_sea(c):
            sea["fx"][c["id"]] = {"fx": sorted(_news(c)), "t": t, "kd": _ships(c)["kd"]}
    _sea_save(sea)
    red_msg = keep
    # the Arab front: one alert per attack (see ARAB_TARGET); a story held back stays out of `sent`
    picked = _arab_pick(state, clusters, red_msg, sent, t)
    held = {c["id"] for c in red_msg} - {c["id"] for c, _ in picked}
    upd |= {c["id"] for c, how in picked if how == "update"}
    red_msg = [c for c, _ in picked]
    red_msg, _ = _told_event(red_msg, clusters, sent)
    later += _abroad_later(state, clusters, sent, [c["id"] for c in red_new if c["id"] not in held], t, seen, first_run)
    if not first_run:
        red_msg.sort(key=lambda c: -c["sev"])
        for c in red_msg[:4]:
            msg = _story(c, translate)
            if c["id"] in upd:
                msg = msg.replace("🔴 <b>", "🔄 <b>به‌روزرسانی: ", 1)
            messages.append(msg)
        if len(red_msg) > 4:
            messages.append(f"🔴 و {_fa_num(len(red_msg) - 4)} خبر قرمز دیگر در بولتن.")
        for c, m, new in later[:2]:
            messages.append(_later_msg(c, m, new))
        lit_at = state.setdefault("light_at", {})
        for l in lights_on:
            if t - lit_at.get(l["id"], 0) < LIGHT_QUIET:
                continue                       # this lamp was announced a short while ago: once in LIGHT_QUIET
            lit_at[l["id"]] = t
            ev = l["evidence"][0] if l["evidence"] else None
            line = html.escape(ev.get("fa", "")) if ev else ""
            messages.append(f"⚠️ <b>چراغ هشدار روشن شد: {html.escape(l['fa'])}</b>" + (f"\n{line}" if line else ""))
        if zone_up:
            messages.append(f"📈 <b>شاخص تنش: {index['value']}</b> ({html.escape(index['label_fa'])})")
    # remember state even without a token so enabling alerts later doesn't flood
    for c in red_new:
        if c["id"] not in held:
            sent.append(c["id"])
    state["sent"] = sent[-800:]
    state["lights"] = {l["id"]: l["state"] for l in lights}
    if index:
        state["zone"] = _held_zone(state, index)
    if not token:
        return {"enabled": False, "queued": len(messages) + len(flash_msgs or [])}
    subs = poll(state, token)
    if not subs:
        return {"enabled": True, "chat": False, "queued": len(messages)}
    messages = list(flash_msgs or []) + messages[:7]
    ok = send_all(state, token, subs, messages) if messages else 0
    return {"enabled": True, "chat": True, "subscribers": len(subs), "sent": ok}


# ------------------------------------------------------------------ engine self-check
def _names(hs):
    names = "، ".join(html.escape(h.get("fa") or h["id"]) for h in hs[:8])
    return names + (f" و {len(hs) - 8} منبع دیگر" if len(hs) > 8 else "")


def system(state, sources, ticker, tr_stats, full):
    """Tell the owner, with a silent message, when sources stay down for hours, the dollar channel stops
    yielding trades during trading hours, or translation breaks. One message per problem and one when it
    recovers. Returns the number of messages."""
    t = now()
    first = "sys" not in state
    sysst = state.setdefault("sys", {"down": {}, "told": {}})
    down, told = sysst.setdefault("down", {}), sysst.setdefault("told", {})
    msgs = []
    if full and sources:
        newly, back = [], []
        for h in sources:
            sid = h["id"]
            if not h.get("ok"):
                if sid not in down:
                    down[sid] = t
                    if first:
                        told[sid] = t          # already failing when the check started: not news
                elif t - down[sid] >= 3 * 3600 and sid not in told:
                    told[sid] = t
                    newly.append(h)
            elif sid in down:
                if sid in told and t - down[sid] >= 3 * 3600:
                    back.append(h)
                down.pop(sid, None)
                told.pop(sid, None)
        ok_n = sum(1 for h in sources if h.get("ok"))
        if ok_n < 0.6 * len(sources):
            if t - sysst.get("mass", 0) > 6 * 3600:
                sysst["mass"] = t
                msgs.append(f"⚙️ <b>گزارش فنی بولتن:</b> فقط {ok_n} از {len(sources)} منبع جواب دادند. احتمالاً مشکل از "
                            "شبکه سرور است و خودش برطرف می‌شود؛ اگر چند ساعت ادامه داشت، به Claude بگو بررسی کند.")
        elif newly:
            msgs.append(f"⚙️ <b>گزارش فنی بولتن:</b> این منابع بیش از ۳ ساعت است جواب نمی‌دهند: {_names(newly)}. "
                        "بقیه منابع کار می‌کنند؛ اگر برایت مهم است، به Claude بگو بررسی کند.")
        if back:
            msgs.append(f"✅ <b>گزارش فنی بولتن:</b> این منابع دوباره جواب می‌دهند: {_names(back)}")
    # the dollar channel going quiet is not reported: the market is closed on Fridays and holidays, and the bulletin
    # shows the time of the latest trade anyway
    sysst.pop("usd", None)
    # translation
    done = sum(v for k, v in (tr_stats or {}).items() if k in ("single", "multi", "clients5"))
    failed = (tr_stats or {}).get("failed", 0)
    if failed >= 20 and failed > 0.3 * (failed + done) and t - sysst.get("tr", 0) > 12 * 3600:
        sysst["tr"] = t
        msgs.append(f"⚙️ <b>گزارش فنی بولتن:</b> ترجمه خودکار در آخرین دور برای {failed} متن خطا داد؛ این خبرها "
                    "فعلاً به زبان اصلی نمایش داده می‌شوند و دور بعد دوباره ترجمه می‌شوند.")
    token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not msgs or not token:
        return len(msgs)
    cid = _chat_id(state, token)
    if not cid:
        return len(msgs)
    for m in msgs[:3]:
        try:
            _call(token, "sendMessage", chat_id=cid, text=m, parse_mode="HTML", disable_notification=True,
                  link_preview_options={"is_disabled": True})
        except Exception as e:  # noqa: BLE001
            log("telegram system message failed:", str(e)[:80])
    return len(msgs)
