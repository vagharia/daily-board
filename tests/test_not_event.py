"""Regression checks: headlines that name an attack but tell something else (not_event.py), and reports that reach the
bulletin many hours late (cluster.refresh). Headlines of 27-30 December 2026. Run: python3 tests/test_not_event.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from engine import flash, lamps, not_event  # noqa: E402
from engine.classify import HARD_EVENTS, classify  # noqa: E402
from engine.cluster import Clusterer, features, refresh  # noqa: E402

T = 1798500000
n = bad = 0


def rep(lang, ti, s="reuters", t=T, **k):
    return classify({"k": s + ti[:30] + str(t), "s": s, "sn": s, "t": t, "lang": lang, "ti": ti, "en_ti": "" if lang == "fa" else ti,
                     "su": "", "rel": 0.9, **k})


def check(ok, what):
    global n, bad
    n += 1
    if not ok:
        bad += 1
        print("FAIL", what)


for kind, lang, ti in (
    ("smuggled", "en", "Iran says it seized 2 foreign vessels carrying 60,000 liters of smuggled fuel in Gulf of Oman"),
    ("smuggled", "fa", "توقیف ۲ شناور خارجی حامل ۶۰ هزار لیتر سوخت قاچاق در دریای عمان"),
    ("market", "fa", "قیمت نفت در پی حمله به نفتکش‌ها در تنگه هرمز افزایش یافت"),
    ("market", "en", "Oil jumps 3% after Iran attacks tankers in Hormuz"),
    ("verdict", "en", "Iraqi court sentences 2 persons to jail for attacking US embassy"),
    ("verdict", "fa", "دادگاه عراق دو نفر را به اتهام حمله به سفارت آمریکا به حبس محکوم کرد"),
    ("complaint", "en", "Kuwait files second ICAO complaint over Iranian attacks on airport, airspace"),
    ("complaint", "en", "Iran builds legal case against US and Israel over attacks on civilians"),
    ("complaint", "fa", "قطر در نامه به شورای امنیت، ایران را به حمله به کشتی حامل گاز مایع متهم کرد"),
    ("complaint", "fa", "شکایت کویت از ایران در ایکائو به دلیل حملات به فرودگاه"),
    ("protest", "en", "Iraqis to protest outside Iran embassy over attacks on tankers"),
    ("protest", "fa", "تجمع مردم بغداد در اعتراض به حملات به نفتکش‌ها"),
    ("parts", "en", "Iranian drones targeting US forces in Middle East contained Nvidia chips: Report"),
    ("documents", "en", "Assassinated Iranian chemist worked on covert nuclear, missile programs, documents show"),
    ("history", "en", "Lieutenant Colonel Hector Gullan, leader of the SAS team whose bold attack ended the Iranian embassy siege"),
    ("inspect", "en", "Iran says clear protocol must for bombed nuclear sites inspection"),
    ("weapon", "en", "Israel deploys driverless car tech to destroy drones for first time"),
    ("crime", "en", "Arab taxi driver attacked with tear gas in Haifa: 'We live in fear'"),
    ("wreck", "fa", "کشف پهپاد سرنگون‌شده دشمن در ساحل قشم"),
    ("wreck", "fa", "کشف یک فروند پهپاد ساقط شده دشمن در سواحل قشم"),
    ("recap", "en", "Deadly Christmas Attacks on Shipping Push Gulf Maritime Crisis Past 250 Incidents"),
    ("profile", "en", "'The Iranians fold, Shalom never does': Meet the Jewish architect behind Trump's ballroom"),
    ("blame", "en", "Iran accuses Israel of assassinating scientist killed in truck explosion near Tehran"),
    ("blame", "en", "Iran blames Israel for killing chemical weapons scientist in strike earlier this month"),
    ("blame", "en", "Tehran blames Mossad for assassination of nuclear scientist"),
    ("blame", "fa", "ایران اسرائیل را به ترور دانشمند کشته شده در انفجار کامیون در نزدیکی تهران متهم کرد"),
    ("blame", "fa", "تسنیم اسرائیل را مسئول کشته شدن دانشمند ایرانی دانست"),
    ("blame", "fa", "برای ترور دانشمند ایرانی، تهران اسرائیل را مسئول این اقدام دانست"),
    ("blame", "fa", "ایران، اسرائیل را به ترور یک دانشمند متهم می‌کند"),
):
    m = rep(lang, ti)
    w = not_event.which(lang, ti)
    check(w and w[0] == kind, (kind, w, ti))
    check(m["sev"] < 70 and not set(m["flags"]) & HARD_EVENTS, ("no event", m["sev"], m["flags"], ti))
    check(not lamps.strike(m) and not lamps.sea(m) and not flash.events(m), ("no lamp, no panel line", ti))
# real events stay events
for lang, ti in (
    ("en", "Tanker hit by projectile in Strait of Hormuz"), ("en", "Israel strikes Tehran, explosions heard"),
    ("en", "Iran strikes US base in Kuwait with missiles"), ("en", "US strikes Iranian nuclear sites"),
    ("en", "US deploys B-2 bombers to strike Iran's Natanz"), ("en", "Israeli drone shot down over Isfahan"),
    ("en", "Two tankers blown up while smuggling oil through Hormuz: IRGC"),
    ("fa", "سپاه: ۲ نفتکش متخلف در حال قاچاق نفت از تنگه هرمز منفجر شدند"), ("fa", "حمله موشکی اسرائیل به تهران"),
    ("fa", "اصابت پرتابه به یک نفتکش در تنگه هرمز"), ("fa", "سرنگونی یک فروند پهپاد دشمن در آسمان قشم"),
    ("en", "Iran accuses Israel of assassinating scientist in Tehran blast today"),
    ("en", "Qatar accuses Iran of attacking LNG tanker in Gulf"), ("en", "Kuwait accuses armed groups in Iraq of launching drone attack on Thursday"),
    ("en", "Israel assassinates Iranian scientist in Tehran"), ("en", "Truck explosion near Tehran kills Iranian scientist"),
    ("fa", "ایران اسرائیل را به ترور دانشمند در انفجار امروز تهران متهم کرد"), ("fa", "ترور یک دانشمند در تهران"),
    ("fa", "حمله پهپادی آمریکا به بندرعباس"), ("fa", "انفجار در بندرعباس"),
):
    check(not_event.which(lang, ti) is None, (not_event.which(lang, ti), ti))
check(not_event.which("en", "Protesters storm US embassy in Baghdad after strikes; dozens killed") is None, "violent protest")

LATE = "Israeli occupation strikes inactive nuclear reactor in Iran"


def story(ms):
    return refresh({"id": "c1", "t": min(m["t"] for m in ms), "u": max(m["t"] for m in ms), "m": ms})


a, b = rep("en", LATE), rep("en", LATE, s="bbc", t=T + 60)
check(story([dict(a), dict(b)])["tier"] == "red", "on time: red")
check(story([dict(a, late=1)])["tier"] == "orange", "33 hours late: not red")
check(story([dict(a, late=1), dict(b)])["tier"] == "red", "one report on time keeps it red")
q = [rep("fa", "شرکت قطری آسیب‌دیدن یک نفتکش گاز طبیعی خود را در تنگه هرمز تأیید کرد", s="isna"),
     rep("fa", "قطر: به نفتکش ما در تنگه هرمز حمله شد", s="irna", t=T + 720),
     rep("fa", "قیمت نفت در پی حمله به نفتکش‌ها در تنگه هرمز افزایش یافت", s="iranintl", t=T + 12000)]
cl = Clusterer([])
at = [cl.add(m)[0] for m in q]
check(at[0] is at[1] and at[2] is not at[1], "the oil price is no report of the attack")
at[0].pop("flags", None)                               # as while the stories are rebuilt (recluster)
check(cl._topic_conflict(features(q[2]), at[0]["id"]), "the same with no flags on the story yet")
# an assassination of days ago (T30: 30 December 2026)
T30 = 1798633780
for lang, ti, su, old in (
    ("en", "Israel assassinated Iranian scientist in Tehran car explosion: Report",
     "Ali-Asghar Abhari, a scientist affiliated with Basij paramilitary force, killed in car explosion on Dec. 20, Iranian media says", True),
    ("en", "Iran names second scientist killed in December 20 car bombing near Tehran", "", True),
    ("fa", "ترور دانشمند ایرانی در انفجار خودرو", "علی‌اصغر ابهری روز ۲۹ آذر در ملارد کشته شد.", True),
    ("en", "Israel assassinated Iranian scientist in Tehran car explosion: Report", "", False),
    ("en", "Israel assassinates Iranian scientist in Tehran", "The scientist was killed on Dec. 30, media says", False),
    ("en", "Israel assassinates Iranian scientist in Tehran", "He was killed on Dec. 29", False),
    ("en", "Israel assassinates Iranian commander in Tehran", "The killing comes days after the December 20 blast", False),
    ("en", "Another Iranian scientist assassinated in Tehran", "A colleague was killed on Dec. 20", False),
    ("en", "IDF says it killed Hamas commander who helped abduct troops from base on October 7", "", False),
    ("fa", "ترور فرمانده حماس از عاملان حمله در ۷ اکتبر", "", False),
    ("en", "Israel assassinates Iranian general who led the attack on December 1", "", False),
    ("en", "Israel assassinated Iranian scientist who was killed on December 20: report", "", True),
    ("en", "Israel strikes Tehran, explosions heard", "The war began on Dec. 1", False),
):
    m = rep(lang, ti, t=T30, su=su)
    check(bool(not_event.retold(m)) == old, ("retold", old, ti, su))
    if old:
        check(m["sev"] < 70 and not lamps.strike(m) and not flash.events(m), ("retold: no red, no lamp", m["sev"], ti))
print(f"{n - bad}/{n} ok")
sys.exit(1 if bad else 0)
