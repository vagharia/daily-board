"""Airspace warnings for the region from the official sources themselves:

- EASA's Conflict Zone Information Bulletins (CZIBs; easa.europa.eu): the active bulletins, each for one airspace,
  with its issue, revision and valid-until dates.
- The FAA's "Prohibitions, Restrictions and Notices" page (faa.gov): US bans (SFARs, prohibitory KICZ NOTAMs) and
  advisories, by country.

Safe Airspace (OPSGROUP), the source until November 2026, became members-only. Raw NOTAM services (FAA NOTAM
Search, DINS) refuse requests from GitHub's servers. EASA's site sometimes answers GitHub's servers with an anti-bot
page: the last good list is kept and tried again later (bulletins change every few weeks).

Level of an airspace (1 is the worst): a US ban → 1 (do not fly); an EASA bulletin → 2 (danger exists); a US
advisory only → 3 (caution).

Israel has no official warning of either source at times, so it has an entry of its own read from what happens at
Ben Gurion airport: the airport's live flight board on Israel's open-data portal (data.gov.il), the share of flights
cancelled around now (`tlv`). It counts in the tension index only at level 2 or worse (the owner's choice) and never
lights the airspace lamp: it is no official warning."""
import re
from datetime import datetime, timezone

from bs4 import BeautifulSoup

from . import http
from .util import log, now

EASA_URL = "https://www.easa.europa.eu/en/domains/air-operations/czibs"
EASA_BASE = "https://www.easa.europa.eu"
FAA_URL = "https://www.faa.gov/air_traffic/publications/us_restrictions"
FAA_BASE = "https://www.faa.gov/air_traffic/publications/us_restrictions/"

COUNTRIES = {   # id -> (fa, en, core)
    "iran": ("ایران", "Iran", True), "iraq": ("عراق", "Iraq", True), "israel": ("اسرائیل", "Israel", True),
    "lebanon": ("لبنان", "Lebanon", True), "syria": ("سوریه", "Syria", False), "jordan": ("اردن", "Jordan", False),
    "saudi-arabia": ("عربستان", "Saudi Arabia", True), "kuwait": ("کویت", "Kuwait", True),
    "bahrain": ("بحرین", "Bahrain", True), "qatar": ("قطر", "Qatar", True),
    "united-arab-emirates": ("امارات", "UAE", True), "oman": ("عمان", "Oman", True), "yemen": ("یمن", "Yemen", True),
    "gulf": ("خلیج فارس و دریای عمان", "Persian Gulf and Gulf of Oman", True),
}
# which airspace a title names ("Gulf of Oman" is the gulf, not Oman)
_NAMES = [
    ("gulf", r"persian gulf|gulf of oman"), ("iran", r"\biran"), ("iraq", r"\biraq"), ("israel", r"\bisrael"),
    ("lebanon", r"\blebanon"), ("syria", r"\bsyria"), ("jordan", r"\bjordan"), ("saudi-arabia", r"\bsaudi"),
    ("kuwait", r"\bkuwait"), ("bahrain", r"\bbahrain"), ("qatar", r"\bqatar"),
    ("united-arab-emirates", r"united arab emirates|\buae\b"), ("yemen", r"\byemen"),
]
LEVEL_TXT = {1: ("پرواز نکنید", "Do not fly"), 2: ("خطر وجود دارد", "Danger exists"), 3: ("احتیاط", "Caution"),
             4: ("اطلاع", "Information")}
REFRESH = 55 * 60            # the combined block
EASA_EVERY = 3 * 3600        # a good EASA list is fetched again after this; a failed try is retried each REFRESH
FAA_EVERY = 6 * 3600


def places(title):
    t = (title or "").lower()
    out = []
    for pid, rx in _NAMES:
        if re.search(rx, t):
            out.append(pid)
            t = re.sub(rx, " ", t)
    return out


def _dmy(s):
    try:
        return int(datetime.strptime((s or "").strip(), "%d/%m/%Y").replace(tzinfo=timezone.utc).timestamp())
    except ValueError:
        return None


def parse_easa(html):
    """The active CZIBs: [{ref, title, issued, revised, until_t, url}]. None when the page isn't the list
    (an anti-bot page)."""
    soup = BeautifulSoup(html, "lxml")
    tables = [tb for tb in soup.find_all("table")
              if tb.find("caption") and re.search(r"\bActive\b", tb.find("caption").get_text(" ", strip=True))]
    if not tables:
        return None
    out = []
    for tr in tables[0].find_all("tr"):
        cell = lambda key: tr.find("td", class_=re.compile(key))  # noqa: E731
        title_td = cell(r"views-field-title")
        if not title_td:
            continue
        title = (title_td.select_one(".cz-title") or title_td).get_text(" ", strip=True)
        num = title_td.select_one(".czib_number")
        a = tr.find("a", href=re.compile(r"/czibs/"))
        issued = _dmy(cell(r"up-date").get_text()) if cell(r"up-date") else None
        revised = _dmy(cell(r"revdate").get_text()) if cell(r"revdate") else None
        out.append({"ref": num.get_text(" ", strip=True) if num else "", "title": title, "issued": issued,
                    "revised": revised, "until_t": _dmy(cell(r"until").get_text()) if cell(r"until") else None,
                    "url": (EASA_BASE + a["href"]) if a and a["href"].startswith("/") else (a["href"] if a else "")})
    return out


_FAA_REF = re.compile(r"SFAR\s*\)?\s*\d+|KICZ\s+NOTAM\s+A\d{4}/\d{2}", re.I)


def parse_faa(html):
    """{place id: [{kind: 'ban'|'advisory'|'pointer', ref, text, url}]} for the region's sections."""
    soup = BeautifulSoup(html, "lxml")
    out = {}
    for h in soup.find_all("h2"):
        ids = places(h.get_text(" ", strip=True))
        if len(ids) != 1:
            continue
        items = []
        n = h.find_next_sibling()
        while n is not None and n.name != "h2":
            for a in (n.find_all("a") if hasattr(n, "find_all") else []):
                text = re.sub(r"\s+", " ", a.get_text(" ", strip=True)).strip()
                href = a.get("href") or ""
                if not text or href.startswith("#") or "back to top" in text.lower():
                    continue
                if re.search(r"background information|routing authorization", text, re.I):
                    continue                     # explanations and US-territory rules, not warnings for the region
                m = _FAA_REF.search(text)
                if not m:
                    continue                     # letters and other papers with no SFAR or NOTAM number
                ref = re.sub(r"\s+", " ", m.group(0).replace("(", "").replace(")", ""))
                kind = ("pointer" if re.search(r"pointer", text, re.I) else
                        "ban" if re.search(r"\bSFAR\b|special federal aviation regulation|prohibit", text, re.I) else
                        "advisory")
                url = href if href.startswith("http") else (
                    "https://www.faa.gov" + href if href.startswith("/") else FAA_BASE + href)
                items.append({"kind": kind, "ref": ref.upper().replace("SFAR", "SFAR ").replace("  ", " ").strip(),
                              "text": text[:220], "url": url.replace(" ", "%20")})
            n = n.find_next_sibling()
        if items:
            out.setdefault(ids[0], []).extend(items)
    return out


def _fa_date(t):
    d = datetime.fromtimestamp(t, timezone.utc)
    months = ["ژانویه", "فوریه", "مارس", "آوریل", "مه", "ژوئن", "ژوئیه", "اوت", "سپتامبر", "اکتبر", "نوامبر", "دسامبر"]
    return f"{d.day} {months[d.month - 1]} {d.year}".translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))


def combine(easa, faa, t):
    """The public list of airspaces from the two sources."""
    by = {}
    for z in easa or []:
        if z.get("until_t") and z["until_t"] + 86400 <= t:
            continue                                                       # expired
        for pid in places(z["title"]):
            if pid in COUNTRIES:
                by.setdefault(pid, {"easa": [], "faa": []})["easa"].append(z)
    for pid, items in (faa or {}).items():
        if pid in COUNTRIES:
            by.setdefault(pid, {"easa": [], "faa": []})["faa"].extend(items)
    out = []
    for pid, src in by.items():
        fa, en, core = COUNTRIES[pid]
        ban = [i for i in src["faa"] if i["kind"] == "ban"]
        adv = [i for i in src["faa"] if i["kind"] == "advisory"]
        level = 1 if ban else 2 if src["easa"] else 3 if adv else None
        if level is None:
            continue
        warnings, s_en, s_fa = [], [], []
        for z in src["easa"]:
            when = z.get("revised") or z.get("issued")
            warnings.append({"src": "EASA", "ref": z["ref"], "issued": when, "until_t": z.get("until_t"),
                             "note": z["title"], "note_fa": f"بولتن منطقه درگیری برای {fa}", "url": z["url"]})
            until_en = datetime.fromtimestamp(z["until_t"], timezone.utc).strftime("%-d %b %Y") if z.get("until_t") else ""
            s_en.append("EASA (EU) has an active conflict zone bulletin" + (f", valid until {until_en}" if until_en else ""))
            s_fa.append("آژانس ایمنی هوانوردی اروپا (EASA) بولتن فعال «منطقه درگیری» دارد" +
                        (f"، معتبر تا {_fa_date(z['until_t'])}" if z.get("until_t") else ""))
        for i in ban + adv:
            warnings.append({"src": "FAA", "ref": i["ref"], "issued": None, "until": "ongoing", "note": i["text"],
                             "note_fa": ("ممنوعیت پرواز برای شرکت‌ها و خلبان‌های آمریکایی" if i["kind"] == "ban"
                                         else "هشدار احتیاط برای شرکت‌ها و خلبان‌های آمریکایی"), "url": i["url"]})
        if ban:
            s_en.append("the FAA bars US operators from (parts of) this airspace")
            s_fa.append("آمریکا (FAA) پرواز شرکت‌های آمریکایی را در (بخشی از) این حریم هوایی ممنوع کرده است")
        elif adv:
            s_en.append("the FAA advises US operators to use caution")
            s_fa.append("آمریکا (FAA) به شرکت‌های آمریکایی هشدار احتیاط داده است")
        summary = "; ".join(s_en)
        url = src["easa"][0]["url"] if src["easa"] else (FAA_URL + "#" + en.split()[0])
        warnings.sort(key=lambda w: -(w.get("issued") or 0))
        out.append({"id": pid, "fa": fa, "en": en, "core": core, "level": level, "url": url,
                    "summary": summary[:1].upper() + summary[1:] + ".", "summary_fa": "؛ ".join(s_fa) + ".",
                    "warnings": warnings})
    return out

TLV_URL = ("https://data.gov.il/api/3/action/datastore_search?resource_id=e83f763b-b7d7-479e-b172-ae981ddc6de5"
           "&limit=5000")
TLV_BOARD = "https://www.iaa.gov.il/en/airports/ben-gurion/flight-board/"
TLV_EVERY = 30 * 60
TLV_SPAN = 6 * 3600          # flights scheduled from 6 hours ago to 6 hours ahead
TLV_FEW = 20                 # fewer flights than this in those 12 hours (normally 150+): the airport is shut
TLV_LEVELS = ((0.6, 1), (0.3, 2), (0.1, 3))     # share of flights cancelled -> level; less: 4 (normal)


def _il_time(s):
    """The board's times are Israel's local time with no zone."""
    try:
        from zoneinfo import ZoneInfo
        tz = ZoneInfo("Asia/Jerusalem")
    except Exception:  # noqa: BLE001
        from datetime import timedelta
        tz = timezone(timedelta(hours=2))
    try:
        return int(datetime.strptime(s[:16], "%Y-%m-%dT%H:%M").replace(tzinfo=tz).timestamp())
    except (TypeError, ValueError):
        return None


def tlv_count(records, t):
    """(flights, cancelled) scheduled within TLV_SPAN of t, or None when the board doesn't reach t (stale)."""
    times = [(_il_time(r.get("CHSTOL")), (r.get("CHRMINE") or "").upper()) for r in records]
    times = [(x, st) for x, st in times if x]
    if len(times) < 100 or max(x for x, _ in times) < t:
        return None
    near = [st for x, st in times if abs(x - t) <= TLV_SPAN]
    return len(near), sum(1 for st in near if st.startswith("CANCEL"))


def tlv_entry(n, c):
    share = c / n if n else 1.0
    level = 1 if n < TLV_FEW else next((lv for cut, lv in TLV_LEVELS if share >= cut), 4)
    pct = round(100 * share) if n else 100
    fa_n = lambda x: str(x).translate(str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹"))  # noqa: E731
    if n < TLV_FEW:
        s_en = f"Ben Gurion airport: only {n} flights scheduled from 6 hours ago to 6 hours ahead (normally 150+)."
        s_fa = f"فرودگاه بن گوریون: از ۶ ساعت پیش تا ۶ ساعت آینده فقط {fa_n(n)} پرواز در برنامه است (معمولاً بیش از ۱۵۰)."
    else:
        s_en = (f"Ben Gurion airport, flights from 6 hours ago to 6 hours ahead: {c} of {n} cancelled ({pct}%)."
                + (" Traffic is normal." if level == 4 else ""))
        s_fa = (f"فرودگاه بن گوریون، پروازهای ۶ ساعت گذشته تا ۶ ساعت آینده: {fa_n(c)} از {fa_n(n)} پرواز لغو شده "
                f"({fa_n(pct)}٪)." + (" تردد عادی است." if level == 4 else ""))
    return {"id": "tlv", "fa": "اسرائیل (پروازهای بن گوریون)", "en": "Israel (Ben Gurion flights)",
            "core": level <= 2, "kind": "flights", "level": level, "url": TLV_BOARD,
            "more_fa": "تابلوی پرواز فرودگاه", "more_en": "Airport flight board",
            "summary": s_en, "summary_fa": s_fa, "warnings": [], "flights": n, "cancelled": c}


def in_force(w, t):
    """A warning still valid (an end date is good through that day)."""
    until = w.get("until_t")
    return not (until and until + 86400 <= t)


def current(data, t):
    """The cached block with the warnings that have expired since it was fetched left out."""
    out = dict(data)
    out["countries"] = [dict(c, warnings=[w for w in c.get("warnings", []) if in_force(w, t)])
                        for c in data.get("countries", [])]
    return out


def _get(url):
    return http.get(url, timeout=30, retries=1,
                    headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) "
                                           "Chrome/130 Safari/537.36"})


def run(state, translate=None):  # noqa: ARG001 - the summaries are written in both languages here
    """state caches each source and the combined block; returns the public 'aviation' block for signals.json."""
    t = now()
    if state.get("data") and state.get("v") == 2 and t - state.get("fetched", 0) < REFRESH:
        return current(state["data"], t)
    if state.get("v") != 2:                                 # the Safe Airspace cache: its levels stay for `changed`
        old = state.get("data") or {}
        state.clear()
        state.update(v=2, prev_levels={c["id"]: c["level"] for c in old.get("countries", []) if c.get("level")})
    errors = []
    easa = state.setdefault("easa", {})
    if t - easa.get("t", 0) >= EASA_EVERY and t - easa.get("tried", 0) >= REFRESH - 60:
        easa["tried"] = t
        try:
            items = parse_easa(_get(EASA_URL).text)
            if items is None:
                errors.append("easa: anti-bot page, last list kept")
            else:
                easa.update(t=t, items=items)
        except Exception as e:  # noqa: BLE001
            errors.append(f"easa: {str(e)[:60]}")
    faa = state.setdefault("faa", {})
    if t - faa.get("t", 0) >= FAA_EVERY and t - faa.get("tried", 0) >= REFRESH - 60:
        faa["tried"] = t
        try:
            got = parse_faa(_get(FAA_URL).text)
            if got:
                faa.update(t=t, items=got)
            else:
                errors.append("faa: no region sections found")
        except Exception as e:  # noqa: BLE001
            errors.append(f"faa: {str(e)[:60]}")
    tlv = state.setdefault("tlv", {})
    if t - tlv.get("tried", 0) >= TLV_EVERY - 60:
        tlv["tried"] = t
        try:
            recs = _get(TLV_URL).json()["result"]["records"]
            got = tlv_count(recs, t)
            if got is None:
                errors.append("tlv: flight board stale or empty")
            else:
                tlv.update(t=t, n=got[0], c=got[1])
        except Exception as e:  # noqa: BLE001
            errors.append(f"tlv: {str(e)[:60]}")
    countries = combine(easa.get("items"), faa.get("items"), t)
    if tlv.get("t") and t - tlv["t"] <= 3 * 3600:               # older than that: left out rather than shown stale
        countries.append(tlv_entry(tlv["n"], tlv["c"]))
    prev = state.get("prev_levels") or {}
    old_changed = {c["id"]: c.get("changed") for c in (state.get("data") or {}).get("countries", [])}
    for c in countries:
        c["level_fa"], c["level_en"] = LEVEL_TXT.get(c["level"], ("", ""))
        c["changed"] = old_changed.get(c["id"])
        if prev.get(c["id"]) and prev[c["id"]] != c["level"] and state.get("data") and c.get("kind") != "flights":
            c["changed"] = {"t": t, "from": prev[c["id"]], "to": c["level"]}
        c["warnings"] = [w for w in c["warnings"] if in_force(w, t)][:6]
        c["new"] = sum(1 for w in c["warnings"] if w.get("issued") and t - w["issued"] <= 3 * 86400)
    countries.sort(key=lambda c: (c["level"], not c["core"], c["en"]))
    srcs = [s for s, d in (("EASA", easa), ("FAA", faa)) if d.get("items")] + (["data.gov.il"] if tlv.get("n") else [])
    data = {"updated": t, "status": "ok" if countries else "fail", "errors": errors[:6], "countries": countries,
            "source": " + ".join(srcs), "easa_t": easa.get("t"), "faa_t": faa.get("t")}
    if countries:
        state.update(fetched=t, data=data, prev_levels={c["id"]: c["level"] for c in countries})
    log(f"aviation: {len(countries)} airspaces, levels { {c['id']: c['level'] for c in countries} }, "
        f"easa={len(easa.get('items') or [])} faa={len(faa.get('items') or {})} errors={errors}")
    return data


def recent_warnings(av, t, window):
    """Official warnings issued within `window` seconds for core countries (for the airspace light)."""
    out = []
    for c in (av or {}).get("countries", []):
        if not c.get("core") or c.get("kind") == "flights":         # the flight board is no official warning
            continue
        for w in c.get("warnings", []):
            if w.get("issued") and t - w["issued"] <= window:
                out.append((c, w))
        ch = c.get("changed")
        if ch and t - ch["t"] <= window and ch["to"] < ch["from"]:        # risk level went up (1 is the worst)
            out.append((c, {"src": "Level", "ref": f"{ch['from']}→{ch['to']}", "issued": ch["t"]}))
    return out
