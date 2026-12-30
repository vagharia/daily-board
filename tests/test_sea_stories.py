"""Regression checks: one incident at sea, one story in whatever words (sea_story.py), and two topics every outlet words
its own way (topic_story.py). Headlines of 28-30 December 2026. Run: python3 tests/test_sea_stories.py"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from engine import alerts, sea_story, topic_story, vessel  # noqa: E402
from engine.classify import classify  # noqa: E402
from engine.cluster import Clusterer, refresh  # noqa: E402

T = 1798500000
H = 3600
n = bad = 0


def rep(s, lang, h, ti, en=None, su="", via=None):
    m = {"k": f"{s}{h}{ti[:20]}", "s": s, "sn": s, "sn_fa": s, "t": T + int(h * H), "lang": lang, "ti": ti, "su": su, "rel": 0.9}
    if via:
        m.update(via=via, rel=0.55)
    if en or lang == "en":
        m["en_ti"] = en or ti
    return classify(m)


def check(ok, what):
    global n, bad
    n += 1
    if not ok:
        bad += 1
        print("FAIL", what)


def stories(reps):
    cl = Clusterer([])
    where = []
    for m in reps:
        c, _ = cl.add(m)
        where.append(m["k"])
    ids = {m["k"]: c["id"] for c in cl.clusters for m in c["m"]}
    return cl, [ids[k] for k in where]


def one(name, reps):
    cl, ids = stories(reps)
    check(len(set(ids)) == 1, (name, "one story expected", ids))
    return cl


def apart(name, reps):
    cl, ids = stories(reps)
    check(len(set(ids)) == len(ids), (name, "separate stories expected", ids))
    return cl


one("sea drone", [
    rep("centcom", "en", 0, "CENTCOM: Forces destroyed an Iranian sea drone suspected of attempting to lay mines in the Strait of Hormuz"),
    rep("fox", "en", 1.7, "US forces take out Iranian sea drone suspected of attempting to plant mines in critical waterway", su="Strait of Hormuz"),
    rep("entekhab", "fa", 5.7, "ادعای سنتکام: یک قایق بدون سرنشین ایرانی که مظنون به تلاش برای مین‌گذاری در تنگه هرمز بود را منهدم کردیم",
        "Centcom's claim: We destroyed an Iranian unmanned boat that was suspected of trying to lay mines in the Strait of Hormuz"),
    rep("centcom", "en", 6.2, "CENTCOM Reports Destruction of Iranian Naval Drone in Strait of Hormuz"),
    rep("centcom2", "en", 7, "US Attacks Iranian Unmanned Boat"),
    rep("centcom3", "en", 9.5, "US Military Destroys Iranian Unmanned Vessel in Strait of Hormuz"),
    rep("centcom4", "en", 11.4, "American aircraft blows up Iranian drone boat in Hormuz"),
    rep("shafaq", "en", 12, "US destroys suspected Iranian mine-laying vessel in Strait of Hormuz"),
    rep("radiofarda", "fa", 13, "سنتکام از انهدام یک شناور بدون سرنشین ایرانی در تنگه هرمز خبر داد",
        "Centcom reported the destruction of an Iranian unmanned vessel in the Strait of Hormuz"),
])
apart("two sides' boats", [
    rep("centcom", "en", 0, "US destroys Iranian sea drone in Strait of Hormuz"),
    rep("fars", "fa", 2, "انهدام چهارمین شناور بدون سرنشین آمریکایی در تنگه هرمز", "Destruction of the fourth American unmanned vessel in the Strait of Hormuz"),
])
apart("another boat hours later", [
    rep("centcom", "en", 0, "US destroys Iranian sea drone in Strait of Hormuz"),
    rep("bbc", "en", 9, "US military destroys another Iranian unmanned vessel in Hormuz"),
])
cl = one("Indian sailor", [
    rep("thenational", "en", 0, "Iran war latest: Drone attack kills Indian sailor on Antigua and Barbuda-flagged ship"),
    rep("sboxxx", "fa", 0.3, "هند اعلام کرد یک تبعه هندی در حمله ایران به یک نفت‌کش کشته شد",
        "India announced that an Indian citizen was killed in Iran's attack on an oil tanker", via="tg"),
    rep("reuters", "en", 2, "Drone attack kills Indian seafarer in Strait of Hormuz"),
    rep("thenational2", "en", 2.3, "Dubai consulate pledges support after Indian sailor killed in drone strike on ship near UAE"),
    rep("entekhab", "fa", 5.7, "رویترز: حمله پهپادی به یک کشتی در تنگه هرمز، جان یک دریانورد هندی را گرفت",
        "Reuters: A drone attack on a ship in the Strait of Hormuz killed an Indian sailor"),
])
c = refresh(cl.clusters[0])
check(c["en"]["ti"].startswith("Drone attack kills") if c.get("en") else "consulate" not in next(
    m["ti"] for m in c["m"] if m["k"] == c["en_from"]), "the headline tells the death, not the consulate's help")
check(not c.get("unconf"), "no 'one channel only' label once a news outlet has the story")
c["fa"], c["en"] = {"ti": "x"}, {"ti": "x"}
check("فعلاً فقط یک کانال" not in alerts._story(c), "alert text without the label")
apart("the sailor and the ship off Iraq", [
    rep("ukmto", "en", 0, "Projectile explodes near tanker in the Persian Gulf off Iraq’s coast, UKMTO says"),
    rep("reuters", "en", 0.5, "Drone attack kills Indian seafarer in Strait of Hormuz"),
])
one("tanker, 30 December 07:43", [
    rep("khabaronline", "fa", 0, "حمله به یک نفتکش در تنگه هرمز", "Attack on an oil tanker in the Strait of Hormuz"),
    rep("mehr", "fa", 0.02, "اصابت پرتابه به یک نفتکش در تنگه هرمز", "A projectile hit an oil tanker in the Strait of Hormuz"),
    rep("nournews", "fa", 0.1, "اصابت پرتابه ناشناس به نفتکش در تنگه هرمز", "An unidentified projectile hit an oil tanker in the Strait of Hormuz"),
    rep("ukmto", "en", 0.25, "Tanker Attacked by Unknown Projectile in Strait of Hormuz"),
])
apart("two attacks six hours apart", [
    rep("ukmto", "en", 0, "Tanker hit by projectile during Strait of Hormuz transit, UKMTO says"),
    rep("ukmto2", "en", 6, "UKMTO: Tanker struck by unknown projectile in Strait of Hormuz"),
])
apart("crew safe, crew hurt", [
    rep("ukmto", "en", 0, "Tanker struck by unknown projectile near Strait of Hormuz entrance, crew safe: UK maritime agency"),
    rep("ukmto2", "en", 2.2, "Tanker struck by unidentified projectile near Oman, crew member injured during Strait of Hormuz transit"),
])
apart("Hormuz and Jazan", [
    rep("ukmto", "en", 0, "Tanker struck by unknown projectile in Strait of Hormuz"),
    rep("isna", "fa", 0.3, "اصابت پرتابه ناشناس به یک نفتکش در پالایشگاه جازان عربستان", "An unidentified projectile hit an oil tanker in Saudi Arabia's Jazan refinery"),
])
one("the Iraqi waters", [
    rep("ukmto", "en", 0, "Projectile explodes near tanker in the Persian Gulf off Iraq’s coast, UKMTO says"),
    rep("fars", "fa", 0.02, "انفجار کشتی در آب‌های عراق", "Ship explosion in Iraqi waters"),
])
one("the Qatari carrier, confirmed the day after", [
    rep("irna", "fa", 0, "قطر: به نفتکش ما در تنگه هرمز حمله شد", "Qatar: Our oil tanker was attacked in the Strait of Hormuz"),
    rep("arabnews", "en", 0.3, "Qatari Gas Transport company confirms tanker hit in Strait of Hormuz Monday"),
    rep("entekhab", "fa", 0.4, "شرکت قطری ناقلات: نفتکش حامل گاز طبیعی مایع ما، روز گذشته و هنگام عبور از تنگه هرمز، هدف قرار گرفت",
        "Qatari Nakilat Company: Our tanker carrying liquefied natural gas was targeted yesterday while passing through the Strait of Hormuz"),
    rep("aljazeera", "en", 1.2, "Qatari gas carrier struck by unidentified objects in Strait of Hormuz"),
])
one("one offending tanker and a mine", [
    rep("fars", "fa", 0, "آتش‌سوزی یک نفتکش متخلف در شرق تنگه هرمز", "The fire of a delinquent oil tanker in the east of the Strait of Hormuz"),
    rep("anadolu", "en", 0.3, "‘Non-compliant’ tanker catches fire after hitting naval mine in Strait of Hormuz: Iran"),
    rep("mee", "en", 0.7, "Iran’s navy says 'violating' oil tanker struck naval mine while transiting Hormuz"),
])
apart("one tanker, then four since last night", [
    rep("fars", "fa", 0, "آتش‌سوزی یک نفتکش متخلف در شرق تنگه هرمز", "The fire of a delinquent oil tanker in the east of the Strait of Hormuz"),
    rep("fars2", "fa", 11, "از دیشب تا حالا ۴ نفتکش متخلف در شرق تنگهٔ هرمز دچار آتش‌سوزی شده‌اند",
        "Since last night, 4 oil tankers have caught fire in the east of the Strait of Hormuz"),
])
check(not vessel.statement({"s": "nournews", "lang": "fa", "ti": "اصابت پرتابه ناشناس به نفتکش در تنگه هرمز", "t": T}), "UKMTO's words, no statement")
check(sea_story.mark(rep("x", "en", 0, "Seafarers Suffer Deadliest Month Since March as Iran Steps Up Strikes")) is None, "a tally")

renew = [rep("toi", "en", 0, "Trump ‘seriously considering renewing Iran war’ — report"),
         rep("iranintl", "fa", 1, "اکسیوس: ترامپ همچنان در حال بررسی ازسرگیری عملیات نظامی گسترده علیه جمهوری اسلامی است",
             "Axios: Trump is still considering the resumption of large-scale military operations against the Islamic Republic"),
         rep("khaleej", "en", 5, "Trump weighs fresh military action against Iran in coming weeks: Axios")]
one("renewed war weighed", renew)
for m in renew:
    check(45 <= m["sev"] < 70 and "kinetic" not in m["flags"], ("orange plan", m["sev"], m["ti"]))
for ti in ("Trump says he is not considering renewing strikes on Iran", "Trump weighs new tariffs on Iran's oil buyers",
           "Trump weighs fresh military action against Venezuela", "Why Trump is considering renewed strikes on Iran"):
    check(not topic_story.renew("en", ti), ti)
act = rep("reuters", "en", 0, "South Korean parliament approves expanded naval mission near Hormuz")
act2 = rep("isna", "fa", 1, "تمدید مأموریت دریایی کره‌جنوبی در نزدیکی تنگه هرمز", "Extension of South Korea's naval mission near the Strait of Hormuz")
re1 = rep("iribnews", "fa", 12, "بقایی به کره جنوبی درباره پیامد‌های حضور در تنگه هرمز هشدار داد", "Baghaei warned South Korea about the consequences of being in Hormuz")
re2 = rep("aljazeera", "en", 14, "Iran warns Seoul over expanding naval operations near Strait of Hormuz")
_, ids = stories([act, act2, re1, re2])
check(ids[0] == ids[1] and ids[2] == ids[3] and ids[0] != ids[2], ("Korea's mission and Iran's warning", ids))
ri = rep("isna", "fa", 0, "حمله عربستان به بندر راس عیسی", "Saudi attack on the port of Ras Isa")
check(ri["sev"] < 45 and ri.get("front") == "saudi_houthi", ("Ras Isa: a side front", ri["sev"]))
print(f"{n - bad}/{n} ok")
sys.exit(1 if bad else 0)
